#!/usr/bin/env python3
"""
run_fluka_current.py -- local FLUKA reruns that add e± and photon *current*
USRBDX (one-way, raw crossings, no 1/cos weight; units 36/37) to the
photonuc campaign's flukapn decks, for the EM-shower study
(EM_SHOWER_HANDOFF.md goal 3). The photonuc FLUKA jobs scored fluence only
(WHAT(1)=99), and the Geant4 e± fluence is not comparable at grazing angles
(1/cos floor kMinCos); the e± current is (results/elec_current/).

The deck is photonuc's rendered input for the point (fluka_flukapn_*_s01),
unchanged except: USERDUMP removed (the photonuclear tally lives in
flukapn's mgdraw.f / pntally.f; physics is identical, so plain `fluka` runs
it), the two current USRBDX added, and RANDOMIZ / START per run. The
fluence USRBDX stay in, so each point checks itself against photonuc.

    python3 run_fluka_current.py [n_parallel]      # all BPE points
Runs NRUN independent single-cycle runs per point into
results/photonuc_v114u/fluka_current/<point>/r<NN>/, in a clean environment
(the Geant4/interface environment breaks rfluka). Skips finished runs.
"""
import hashlib
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLUKA_DIR = HERE.parent.parent / "fluka4-5.2"
SRC = HERE / "results" / "photonuc"
OUT = HERE / "results" / "photonuc_v114u" / "fluka_current"
# point -> primaries per run (~2 min each); NRUN runs per point
POINTS = {**{f"gamma_BPE_{e}MeV": 400000 for e in (15, 50, 200, 1000)},
          **{f"em_BPE_{e}MeV": 200000 for e in (2000, 5000)}}
NRUN = 10
CURRENT_CARDS = (
    "USRBDX          -1.0     E+&E-       -36   SLABREG    DSTREG     40000ElecCur\n"
    "USRBDX           0.5    1.0E-4       100                              &\n"
    "USRBDX          -1.0    PHOTON       -37   SLABREG    DSTREG     40000PhotCur\n"
    "USRBDX           0.5    1.0E-4       100                              &\n")


def deck(point, seed, nprim):
    tag = f"fluka_flukapn_{point}_s01"
    src = next((SRC / tag).rglob(f"{tag}.inp"), None)
    if src is None:
        sys.exit(f"{tag}: unpack its out_*.tar.gz first (analyze_photonuc.py --campaign=photonuc)")
    out, prev = [], ""
    for line in src.read_text().splitlines(keepends=True):
        if line.startswith(("USERDUMP", "RANDOMIZ", "START")):
            continue
        if line.startswith("STOP"):
            out.append(f"RANDOMIZ         1.0{seed:>10d}\n")
            out.append(f"START     {nprim:>10d}\n")
        out.append(line)
        if line.startswith("USRBDX") and line.rstrip().endswith("&") and "BdxElec" in prev:
            out.append(CURRENT_CARDS)
        prev = line
    text = "".join(out)
    assert text.count("ElecCur") == 1 and "USERDUMP" not in text, f"{point}: deck edit failed"
    return text


def run(point, i):
    d = OUT / point / f"r{i:02d}"
    if list(d.glob("p001_fort.36")):
        return f"{point} r{i:02d} exists"
    d.mkdir(parents=True, exist_ok=True)
    seed = int.from_bytes(hashlib.sha256(f"fluka_current/{point}/{i}".encode()).digest()[:4], "big") % 900_000_000 + 1
    (d / "p.inp").write_text(deck(point, seed, POINTS[point]))
    env = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "FLUKA_DIR": str(FLUKA_DIR)}
    with open(d / "rf.out", "w") as f:
        rc = subprocess.run([str(FLUKA_DIR / "bin" / "rfluka"), "-e", str(FLUKA_DIR / "bin" / "fluka"),
                             "-N0", "-M1", "p.inp"], cwd=d, env=env, stdout=f, stderr=subprocess.STDOUT).returncode
    ok = (d / "p001_fort.36").exists()
    return f"{point} r{i:02d} rc={rc} {'ok' if ok else 'NO fort.36'}"


def main():
    npar = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    jobs = [(p, i) for p in POINTS for i in range(1, NRUN + 1)]
    with ThreadPoolExecutor(npar) as pool:
        for msg in pool.map(lambda j: run(*j), jobs):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
