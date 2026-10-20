#!/usr/bin/env python3
"""
make_jobs.py -- write Phase 0 HTCondor job lists for a named campaign.

    python3 make_jobs.py <campaign>        # writes jobs/<campaign>_{g4,fluka}.txt
    condor_submit g4.sub    JOBLIST=jobs/<campaign>_g4.txt
    condor_submit g4.sub    JOBLIST=jobs/<campaign>_g4native.txt NATIVE=1
    condor_submit fluka.sub JOBLIST=jobs/<campaign>_fluka.txt

Also freezes build_fluka/g4fluka into binaries/ (all G4 modes use this one
binary; "native" = stock FTFP_BERT_HP from it) and stamps every job line
with the g4fluka / fluka_reference commits, refusing to run if either
repo has uncommitted changes to tracked code -- results must be traceable
to a commit.

Seeds are derived from the job tag, so regenerating a campaign gives the
same seeds, and different tags (configs, energies, seed indices) never
share one.
"""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G4REPO = HERE.parent
FLUKAREF = G4REPO.parent / "fluka_reference"
BINARY_SRC = G4REPO / "build_fluka" / "g4fluka"
OSDF_DIR = Path("/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy")

# G4 configs: name -> (G4FLUKA_PHYSLIST mode, coalescence, heavy-fragment evap)
# G4 configs: name -> (G4FLUKA_PHYSLIST mode, coalescence, heavy-fragment evap,
# ParticleHP photon-evaporation capture gammas)
G4_CONFIGS = {
    "native":          ("native", 0, 0, 0),
    "allhad_c0h0":     ("interface_allhad", 0, 0, 0),   # matched to plain-PRECISIO FLUKA
    "allhad_c1h1":     ("interface_allhad", 1, 1, 0),   # interface's shipped default
    "native_pe":       ("native", 0, 0, 1),             # + energy-conserving capture gammas
    "allhad_c0h0_pe":  ("interface_allhad", 0, 0, 1),
}
# FLUKA configs: name -> (physics option, executable)
FLUKA_CONFIGS = {
    "fluka_none":    ("none", "fluka"),      # MAIA BIB / Mac reference convention
    "flukadpm_none": ("none", "flukadpm"),   # isolates the executable change
    "flukadpm_both": ("both", "flukadpm"),   # coalescence + heavy-frag evaporation
}

WAVE2_ENERGIES = (0.1, 1, 10, 50, 100, 200, 500, 1000)   # MeV

# campaign -> list of (code, config, material, energy_MeV, n_jobs, events_per_cycle, n_cycles)
# G4 jobs are one seed each (n_cycles is always 1); a FLUKA job runs
# n_cycles chained cycles, FLUKA's usual way of getting an error estimate.
CAMPAIGNS = {
    # Pipeline test on real workers: a few hundred events per config; the
    # FLUKA jobs run 2 cycles to exercise the multi-cycle path.
    "smoke": [
        ("g4", "native", "W", 200, 1, 500, 1),
        ("g4", "allhad_c0h0", "W", 200, 1, 500, 1),
        ("g4", "allhad_c1h1", "W", 200, 1, 500, 1),
        ("fluka", "fluka_none", "W", 200, 1, 300, 2),
        ("fluka", "flukadpm_both", "W", 200, 1, 300, 2),
    ],
    # Same 5 jobs, inputs fetched via OSDF instead of from ap23.
    "smoke_osdf": None,
    # Wave 1: does coalescence / heavy-fragment evaporation matter? Matched
    # pairs on both sides at W 200 and 500 MeV, 500k events per config.
    # Native G4 is left out (it is in the wave 2 grid regardless).
    "wave1": [
        *[("g4", cfg, "W", e, 5, 100000, 1)
          for e in (200, 500) for cfg in ("allhad_c0h0", "allhad_c1h1")],
        *[("fluka", cfg, "W", e, 1, 100000, 5)
          for e in (200, 500) for cfg in FLUKA_CONFIGS],
    ],
    # Wave 2: the full grid in the muon-collider convention (FLUKA plain
    # PRECISIO, interface flags off) plus native G4, 500k events per point.
    # Job sizes are from wave 1 worker timings (W 500 MeV G4 ~0.14 s/event,
    # FLUKA ~25-60 ms/primary); W 1 GeV is split further to keep jobs <~5 h.
    "wave2": [
        *[("g4", cfg, mat, e, *((10, 50000) if (mat, e) == ("W", 1000) else (5, 100000)), 1)
          for mat in ("W", "BPE") for e in WAVE2_ENERGIES for cfg in ("native", "allhad_c0h0")],
        *[("fluka", "fluka_none", mat, e, *((2, 50000) if (mat, e) == ("W", 1000) else (1, 100000)), 5)
          for mat in ("W", "BPE") for e in WAVE2_ENERGIES],
    ],
    # Optional: flags-on matched pair for BPE (carbon) at 200/500 MeV, to
    # pair with wave2's flags-off BPE points.
    "wave2_bpeflags": [
        *[("g4", "allhad_c1h1", "BPE", e, 5, 100000, 1) for e in (200, 500)],
        *[("fluka", "flukadpm_both", "BPE", e, 1, 100000, 5) for e in (200, 500)],
    ],
    # Smoke test for the rebuilt binary and the photon-evaporation switch.
    "smoke_pe": [
        ("g4", "allhad_c0h0_pe", "W", 10, 1, 500, 1),
        ("g4", "native", "W", 10, 1, 500, 1),
    ],
    # Wave 3 (sensitivity variant, not production): W grid, G4 + interface,
    # with photon-evaporation capture gammas. Fixes the W capture-energy
    # shortfall (6.25 vs default 4.88 MeV/capture; FLUKA 6.29) but emits
    # 2.75 gammas/capture vs FLUKA 5.90 (default 4.60), so it trades energy
    # for cascade shape. The muon-collider baseline uses the default.
    # FLUKA is unchanged: wave 2's FLUKA runs are the reference.
    "wave3": [
        ("g4", "allhad_c0h0_pe", "W", e, *((10, 50000) if e == 1000 else (5, 100000)), 1)
        for e in WAVE2_ENERGIES
    ],
}


CAMPAIGNS["smoke_osdf"] = CAMPAIGNS["smoke"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def require_clean(repo):
    dirty = [l for l in git(repo, "status", "--porcelain", "--untracked-files=no").splitlines()
             if not l.endswith(".csv")]
    if dirty:
        sys.exit(f"{repo} has uncommitted tracked changes -- commit first:\n" + "\n".join(dirty))
    return git(repo, "rev-parse", "--short=10", "HEAD")


def seeds_for(tag):
    h = hashlib.sha256(tag.encode()).digest()
    s1 = int.from_bytes(h[0:4], "big") % 900_000_000 + 1
    s2 = int.from_bytes(h[4:8], "big") % 900_000_000 + 1
    return s1, s2


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CAMPAIGNS:
        sys.exit(f"usage: make_jobs.py <{'|'.join(CAMPAIGNS)}>")
    campaign = sys.argv[1]
    g4_commit = require_clean(G4REPO)
    fr_commit = require_clean(FLUKAREF)

    bindir = HERE / "binaries"
    bindir.mkdir(exist_ok=True)
    shutil.copy2(BINARY_SRC, bindir / "g4fluka")
    md5 = hashlib.md5((bindir / "g4fluka").read_bytes()).hexdigest()
    sub = (HERE / "g4.sub").read_text()
    staged = OSDF_DIR / f"g4fluka_{md5[:12]}"
    if not staged.exists() or f"g4fluka_{md5[:12]}" not in sub:
        sys.exit(f"binary md5 {md5[:12]} is not staged for OSDF: copy binaries/g4fluka to\n"
                 f"  {staged}\nand set G4BIN in g4.sub to that name (OSDF caches by name;\n"
                 f"never overwrite an existing staged file).")

    g4_lines, g4native_lines, fluka_lines = [], [], []
    for code, cfg, mat, e_mev, njobs, nev, ncyc in CAMPAIGNS[campaign]:
        for i in range(1, njobs + 1):
            tag = f"{code}_{cfg}_{mat}_{e_mev:g}MeV_s{i:02d}"
            s1, s2 = seeds_for(f"{campaign}/{tag}")
            (HERE / "results" / campaign / tag).mkdir(parents=True, exist_ok=True)
            if code == "g4":
                mode, coal, heavy, pe = G4_CONFIGS[cfg]
                line = f"{campaign} {tag} {mode} {coal} {heavy} {mat} {e_mev:g} {nev} {s1} {s2} {pe} {g4_commit}"
                (g4native_lines if mode == "native" else g4_lines).append(line)
            else:
                phys, exe = FLUKA_CONFIGS[cfg]
                fmat = {"W": "TUNGSTEN", "BPE": "BPE"}[mat]
                fluka_lines.append(f"{campaign} {tag} {fmat} {e_mev / 1000:g} {nev} {ncyc} {s1} {phys} {exe} {fr_commit}")

    jobdir = HERE / "jobs"
    jobdir.mkdir(exist_ok=True)
    for kind, lines in (("g4", g4_lines), ("g4native", g4native_lines), ("fluka", fluka_lines)):
        if lines:
            (jobdir / f"{campaign}_{kind}.txt").write_text("\n".join(lines) + "\n")
            print(f"wrote jobs/{campaign}_{kind}.txt ({len(lines)} jobs)")
    print(f"g4fluka {g4_commit}, fluka_reference {fr_commit}, binary md5 {md5}")


if __name__ == "__main__":
    main()
