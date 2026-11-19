#!/usr/bin/env python3
"""
make_jobs.py -- write Phase 0 HTCondor job lists for a named campaign.

    python3 make_jobs.py <campaign>        # writes jobs/<campaign>_{g4,fluka}.txt
    condor_submit g4.sub    JOBLIST=jobs/<campaign>_g4.txt
    condor_submit g4.sub    JOBLIST=jobs/<campaign>_g4native.txt NATIVE=1
    condor_submit fluka.sub JOBLIST=jobs/<campaign>_fluka.txt
    condor_submit fluka.sub JOBLIST=jobs/<campaign>_flukapn.txt PNEXE=1
    condor_submit bench.sub JOBLIST=jobs/<campaign>_bench.txt

Also freezes build_fluka/g4fluka into binaries/ (all G4 modes use this one
binary; "native" = stock FTFP_BERT_HP from it) and stamps every job line
with the g4fluka / fluka_reference commits, refusing to run if either
repo has uncommitted changes to tracked code -- results must be traceable
to a commit.

Seeds are derived from the job tag, so regenerating a campaign gives the
same seeds, and different tags (configs, energies, seed indices) never
share one.

"bench" jobs (CPU-timing benchmark, CPU_TIMING_HANDOFF.md) run every
configuration of one grid point back to back on one slot (run_bench_job.sh,
bench.sub) with the lean binary build_lean/g4fluka (-DG4FLUKA_LEAN=ON),
staged as g4fluka_lean_<md5>. Their job list is jobs/<campaign>_bench.txt.

FLUKA "flukapn" jobs (photonuclear study) run the user-routine build
fluka_reference/user/photonuc/flukapn, staged on OSDF under its md5 name
like the G4 binary, and go to their own job list (submitted with PNEXE=1).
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
LEAN_SRC = G4REPO / "build_lean" / "g4fluka"
V114_SRC = G4REPO / "build_g4v114_fluka" / "g4fluka"   # build_g4v114_fluka.sh (Geant4 11.4.2)
V114U_SRC = G4REPO / "build_g4v114u" / "g4fluka"   # build_g4v114u.sh (11.4.2 + prompt tagging + CAPXS)
DIRFIX_SRC = G4REPO / "build_dirfix" / "g4fluka"  # build_dirfix.sh (interface direction fix)
NOHP_SRC = G4REPO / "build_nohp" / "g4fluka"   # build_nohp.sh (v114u sources + G4FLUKA_NOHP)
ELOFF_SRC = G4REPO / "build_eloff" / "g4fluka"   # build_eloff.sh (v114u sources + G4FLUKA_ELASTIC_OFF)
FLUKAPN_SRC = FLUKAREF / "user" / "photonuc" / "flukapn"
OSDF_DIR = Path("/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy")

# G4 configs: name -> (G4FLUKA_PHYSLIST mode, coalescence, heavy-fragment evap,
# ParticleHP photon-evaporation capture gammas, pre-init switches (run_g4_job.sh g4opts))
G4_CONFIGS = {
    "native":          ("native", 0, 0, 0, "-"),
    "allhad_c0h0":     ("interface_allhad", 0, 0, 0, "-"),   # matched to plain-PRECISIO FLUKA
    "allhad_c1h1":     ("interface_allhad", 1, 1, 0, "-"),   # interface's shipped default
    "native_pe":       ("native", 0, 0, 1, "-"),             # + energy-conserving capture gammas
    "allhad_c0h0_pe":  ("interface_allhad", 0, 0, 1, "-"),
    # photonuclear sensitivity variants: no G4GammaGeneralProcess (which drops
    # photonNuclear above 100 MeV), and additionally G4PhotoNuclearCrossSection
    # instead of GammaNuclearXS (G4PARTICLEXS4.0; W GDR peak ~2x FLUKA's)
    "native_nogp":      ("native", 0, 0, 0, "nogp"),
    "native_nogp_pnxs": ("native", 0, 0, 0, "nogp,pnxs"),
    # Geant4 11.4.2 (LCG_110a): version pilot (native) and production grid
    "native_v114":      ("native", 0, 0, 0, "g4v114"),
    "native_pe_v114":   ("native", 0, 0, 1, "g4v114"),
    # 11.4.2 with its own FLUKA interface (direction fix included)
    "allhad_c0h0_v114": ("interface_allhad", 0, 0, 0, "g4v114"),
    # ... matched to the FLUKA reference outside the hadronic swap: NRESP71
    # carbon break-up and prompt-only scoring (BPE_SHARED_EXCESS.md)
    "allhad_c0h0_v114m": ("interface_allhad", 0, 0, 0, "g4v114,nresp71,nordm"),
    # The unified matched configuration (W_DECAY_EDEP.md), one for every
    # material and energy: NRESP71, per-isotope capture cross section,
    # RadioactiveDecay ON; prompt-only observables from the *Prompt_*.csv
    # scorers (decay-type tagging), totals from the usual ones.
    "allhad_c0h0_v114u": ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs"),
    # the unified configuration with the upstream capture fix (Geant4 PR #119)
    # in place of CaptureIsoSelectXS; same binary family (build_g4v114u.sh)
    "allhad_c0h0_v114p": ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119"),
    # The unified configuration for every beam (user, 2026-11-16): the above
    # plus gamma photonNuclear from the FLUKA interface (pnfluka, implies
    # UseGeneralProcess false), as pnfluka_v114p ran locally for photon beams.
    "allhad_c0h0_v114f": ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,pnfluka"),
    # R4 diagnostic (W_ELASTIC.md): the paper arm with hadron elastic off
    # (neutrons above 20 MeV only), build_eloff.sh's binary
    "allhad_c0h0_v114p_eloff": ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,eloff"),
    # R4 thin-W elastic angular test (W_ELASTIC.md): 2 mm W, YldNFwd tally;
    # paper arm, elastic off, and the >=19.5 MeV neutron elastic model
    # swapped from hElasticCHIPS to G4DiffuseElastic / G4HadronElastic.
    # All on build_eloff.sh's binary (the only one with YldNFwd).
    "thin_v114p":        ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,thin,yfwd"),
    "thin_v114p_eloff":  ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,thin,yfwd,eloff"),
    "thin_v114p_eldiff": ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,thin,yfwd,eldiff"),
    "thin_v114p_ellhep": ("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,thin,yfwd,ellhep"),
    # Stock FTFP_BERT_HP run on the unified binary, for its prompt scorers:
    # the paper's G4-default arm, scored like FLUKA and the unified config
    "native_v114u":      ("native", 0, 0, 0, "g4v114,v114u"),
    # Paper baseline (D15): stock FTFP_BERT_HP with everything outside the
    # hadronic/photonuclear swap matched to the unified arm: NRESP71, PR #119
    # capture fix, prompt scorers. Baseline -> allhad_c0h0_v114p = the swap only.
    "native_v114p":      ("native", 0, 0, 0, "g4v114,v114u,nresp71,capxs119"),
    # Paper-1 illustration (2026-11-19): stock FTFP_BERT, no NeutronHP, so
    # no NRESP71 / capture fix (HP-only); all-time scorers are used for it.
    # build_nohp.sh binary; run locally (run_v114m_local.py), not staged.
    "native_v114_nohp":  ("native", 0, 0, 0, "g4v114,v114u,nohp"),
    # 11.2.0 with the FLUKA interface's projectile-direction fix
    # (FlukaCern-V11-02-01) backported; compare with wave2 allhad_c0h0
    "allhad_c0h0_dirfix": ("interface_allhad", 0, 0, 0, "dirfix"),
}
# FLUKA configs: name -> (physics option, executable, MAIA photonuclear cards)
FLUKA_CONFIGS = {
    "fluka_none":    ("none", "fluka", 0),      # MAIA BIB / Mac reference convention
    "fluka_eloff":   ("eloff", "fluka", 0),     # + THRESHOLd 0 0 2.0: hadron elastic off (R4)
    # fluka_none + the MAIA photonuclear cards (run_case.sh -P: PHOTONUC all
    # mechanisms, ELECTNUC, MUMUPAIR, all materials), plain executable; the
    # neutron-beam reference from 2026-11-16 (fluka_none's bare PHOTONUC 1
    # reaches HYDROGEN only, register G8)
    "fluka_pn":      ("none", "fluka", 1),
    "fluka_thin":       ("none+thin+yfwd", "fluka", 0),    # R4 thin-W angular test
    "fluka_thin_eloff": ("eloff+thin+yfwd", "fluka", 0),
    "flukadpm_none": ("none", "flukadpm", 0),   # isolates the executable change
    "flukadpm_both": ("both", "flukadpm", 0),   # coalescence + heavy-frag evaporation
    # photonuclear study: tally build, PHOTONUC/ELECTNUC/MUMUPAIR in all materials
    "flukapn":       ("none", "flukapn", 1),
}
# G4 beam particle -> FLUKA BEAM SDUM
FLUKA_BEAM = {"neutron": "NEUTRON", "gamma": "PHOTON", "e-": "ELECTRON", "e+": "POSITRON"}

WAVE2_ENERGIES = (0.1, 1, 10, 50, 100, 200, 500, 1000)   # MeV

# campaign -> list of (code, config, material, energy_MeV, n_jobs, events_per_cycle, n_cycles
# [, beam particle (G4 name; default neutron)])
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
    # More FLUKA reference cycles (2026-11-09): the 1/cosθ-weighted photon
    # fluence is heavy-tailed, so 5 cycles estimate its error poorly (BPE
    # 500 MeV has one cycle at 1.14 of the mean). Same deck, new seeds; pooled
    # with wave2 as the reference ("wave2+wave2_ext"): BPE 20 cycles, W 10
    # (W 1 GeV 20 x 50k), at least the Geant4 arm's 10 seeds.
    "wave2_ext": [
        *[("fluka", "fluka_none", mat, e,
           *((3, 100000) if mat == "BPE" else (2, 50000) if e == 1000 else (1, 100000)), 5)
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
    # Photonuclear study (PHOTONUCLEAR_HANDOFF.md): wrapper / tally pipeline
    # test on real workers, one job per job type.
    "smoke_pn": [
        ("g4", "native", "W", 50, 1, 2000, 1, "gamma"),
        ("g4", "native_nogp_pnxs", "W", 200, 1, 500, 1, "gamma"),
        ("g4", "allhad_c0h0", "W", 2000, 1, 100, 1, "e-"),
        ("fluka", "flukapn", "W", 50, 1, 1000, 2, "gamma"),
        ("fluka", "flukapn", "BPE", 2000, 1, 1000, 1, "e-"),
    ],
    # Photonuclear source term: gamma 15 (GDR) / 50 / 200 / 1000 MeV and e-
    # 2 / 5 GeV on the W and BPE slabs. G4: default FTFP_BERT_HP, the two
    # photonuclear sensitivity variants, and the interface; FLUKA: tally
    # build with MAIA photonuclear cards. Sizes from AP timings (W: G4
    # 1.8 / 51 ms per 50 MeV / 1 GeV photon, 0.26 s per 5 GeV e-; FLUKA
    # ~1.4x; BPE < 1.2 ms everywhere), jobs ~<1 h.
    "photonuc": None,
    # CPU-timing benchmark: native / interface / FLUKA (+ per-particle time
    # breakdown) for each grid point in one job on one slot; 3 repetitions.
    # Two jobs per point per platform (different machines, as a hardware-
    # spread check). Platforms: "haswell" = Intel family 6 model 63, 40 MB
    # L3 (SU-ITS, the largest homogeneous OSPool block), "zen2" = AMD
    # family 23 model 49 (EPYC Rome). Events sized for ~45 s for the slower
    # G4 config on ap23 (lean build), ~1.5-2x that on the workers.
    "cputime": None,
}

PN_G4 = ("native", "native_nogp", "native_nogp_pnxs", "allhad_c0h0")
# (material, particle, energy_MeV) -> (G4 jobs, G4 events/job, FLUKA jobs, FLUKA primaries/cycle); 5 cycles
PN_GRID = {
    **{("W", "gamma", e): n for e, n in ((15, (1, 500000, 1, 100000)), (50, (1, 500000, 1, 100000)),
                                         (200, (2, 250000, 2, 50000)), (1000, (4, 50000, 4, 10000)))},
    ("W", "e-", 2000): (10, 20000, 10, 4000),
    ("W", "e-", 5000): (10, 10000, 10, 2000),
    **{("BPE", "gamma", e): (4, 5000000, 4, 1000000) for e in (15, 50, 200, 1000)},
    **{("BPE", "e-", e): (4, 2500000, 4, 500000) for e in (2000, 5000)},
}
# G4-version pilot: stock 11.4.2 vs the 11.2.0 results already in hand, at
# the points with known residuals -- W/BPE neutrons below and above 20 MeV
# (wave2 native: same events per point), the W 50 MeV Z-profile, W 10 MeV
# photon-evaporation capture gammas (vs wave3 allhad_c0h0_pe: identical
# physics below 20 MeV), and W gamma 15/50 MeV (vs photonuc
# native_nogp_pnxs, the 11.2.0 settings meant to reproduce 11.3+).
CAMPAIGNS["g4v114"] = [
    *[("g4", "native_v114", mat, e, 5, 100000, 1)
      for mat, e in (("W", 1), ("W", 10), ("W", 50), ("W", 200), ("BPE", 10), ("BPE", 200))],
    ("g4", "native_pe_v114", "W", 10, 5, 100000, 1),
    *[("g4", "native_v114", "W", e, 1, 500000, 1, "gamma") for e in (15, 50)],
]
# Interface direction-fix A/B: our interface (the Geant4 11.2.0 copy)
# rotates the final state of every non-+z projectile twice. The fixed
# interface at the wave2 points where interface interactions of secondary
# hadrons matter most, wave2 job sizes; wave2 allhad_c0h0 is the old arm.
CAMPAIGNS["dirfix"] = [
    ("g4", "allhad_c0h0_dirfix", mat, e, *((10, 50000) if (mat, e) == ("W", 1000) else (5, 100000)), 1)
    for mat, e in (("W", 200), ("W", 500), ("W", 1000), ("BPE", 200), ("BPE", 1000))
]
# Geant4 11.4.2 (the version MAIA runs): native and interface over the
# wave2 grid, wave2 job sizes. FLUKA is unchanged: wave2's FLUKA runs are
# the reference. The 11.4 default HP capture model is the photon-
# evaporation one, so no separate capture variant is needed.
CAMPAIGNS["v114"] = [
    ("g4", cfg, mat, e, *((10, 50000) if (mat, e) == ("W", 1000) else (5, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES for cfg in ("native_v114", "allhad_c0h0_v114")
]
# The interface with the FLUKA-matched settings over the same grid
# (paper Part B step 1). BPE was run locally (run_v114m_local.py); W on OSPool.
CAMPAIGNS["v114m"] = [
    ("g4", "allhad_c0h0_v114m", mat, e, *((10, 50000) if (mat, e) == ("W", 1000) else (5, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
# Unified configuration: local validation subset (run_v114m_local.py), then
# the full grid. W 200 MeV validation jobs are 20k events (local wall time).
CAMPAIGNS["v114u_val"] = [
    ("g4", "allhad_c0h0_v114u", mat, e, 5, 20000 if (mat, e) == ("W", 200) else 100000, 1)
    for mat, e in (("BPE", 10), ("BPE", 200), ("W", 0.1), ("W", 200))
]
CAMPAIGNS["v114u"] = [
    ("g4", "allhad_c0h0_v114u", mat, e, *((10, 50000) if (mat, e) == ("W", 1000) else (5, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
# Paper statistics (PAPER_SPLIT_ROADMAP.md): 10 seeds per point. v114u_ext
# adds 5 seeds to v114u (seeds hash the campaign name, so they are new);
# analyses pool the two. v114n is the prompt-scored G4-default arm, 10 seeds.
CAMPAIGNS["v114u_ext"] = CAMPAIGNS["v114u"]
CAMPAIGNS["v114n"] = [
    ("g4", "native_v114u", mat, e, *((20, 50000) if (mat, e) == ("W", 1000) else (10, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
# The paper's unified arm with the PR #119 capture fix: the v114u + v114u_ext
# grid (10 seeds per point in one campaign) and photonuc_v114u's grid.
CAMPAIGNS["v114p"] = [
    ("g4", "allhad_c0h0_v114p", mat, e, *((20, 50000) if (mat, e) == ("W", 1000) else (10, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
# R4 elastic-off A/B (W_ELASTIC.md): W exiting-neutron residual vs hadron
# elastic. Both codes with elastic off at the R4 points; the elastic-on arms
# are v114p and the pooled wave2+wave2_ext reference (same sizes: G4 10 x
# 100k, FLUKA 10 cycles x 100k).
CAMPAIGNS["eloff"] = [
    *[("g4", "allhad_c0h0_v114p_eloff", "W", e, 10, 100000, 1) for e in (50, 100, 200)],
    *[("fluka", "fluka_eloff", "W", e, 2, 100000, 5) for e in (50, 100, 200)],
]
# R4 thin-W elastic angular test (W_ELASTIC.md): 2 mm W, 1e7 neutrons per
# arm and energy in both codes; elastic angular distribution = on - off.
CAMPAIGNS["wthin"] = [
    *[("g4", c, "W", e, 5, 2000000, 1) for c in ("thin_v114p", "thin_v114p_eloff", "thin_v114p_eldiff",
                                                  "thin_v114p_ellhep") for e in (50, 100, 200)],
    *[("fluka", c, "W", e, 1, 2000000, 5) for c in ("fluka_thin", "fluka_thin_eloff") for e in (50, 100, 200)],
]
CAMPAIGNS["smoke_wthin"] = [
    *[("g4", c, "W", 50, 1, 5000, 1) for c in ("thin_v114p", "thin_v114p_eloff", "thin_v114p_eldiff", "thin_v114p_ellhep")],
    *[("fluka", c, "W", 50, 1, 5000, 2) for c in ("fluka_thin", "fluka_thin_eloff")],
]
# Large-angle elastic vs measured data (W_ELASTIC.md section 5): pure 208Pb,
# 2 mm, 96 MeV = EXFOR 22987004 (Ohrn et al. 2008). Same arms as wthin;
# 2e7 neutrons per arm (Pb elastic beyond 30 deg is ~1% of ~2% scattered).
CAMPAIGNS["pbthin"] = [
    *[("g4", c, "Pb208", 96, 10, 2000000, 1) for c in ("thin_v114p", "thin_v114p_eloff", "thin_v114p_eldiff",
                                                        "thin_v114p_ellhep")],
    *[("fluka", c, "Pb208", 96, 2, 2000000, 5) for c in ("fluka_thin", "fluka_thin_eloff")],
]
CAMPAIGNS["smoke_pbthin"] = [("g4", "thin_v114p", "Pb208", 96, 1, 5000, 1),
                             ("fluka", "fluka_thin", "Pb208", 96, 1, 5000, 2)]
# Same elastic-off A/B in the BPE slab (W_ELASTIC.md section 6): is the BPE
# 100 MeV +7% protons / +8% photons / +2% Edep the CHIPS n-p elastic, as the
# liquid-H2 test (results/htest) implies? Sizes as eloff.
CAMPAIGNS["eloff_bpe"] = [
    *[("g4", "allhad_c0h0_v114p_eloff", "BPE", e, 10, 100000, 1) for e in (50, 100, 200)],
    *[("fluka", "fluka_eloff", "BPE", e, 2, 100000, 5) for e in (50, 100, 200)],
]
CAMPAIGNS["smoke_eloff"] = [("g4", "allhad_c0h0_v114p_eloff", "W", 50, 1, 500, 1),
                            ("fluka", "fluka_eloff", "W", 50, 1, 300, 2)]
CAMPAIGNS["smoke_v114p"] = [("g4", "allhad_c0h0_v114p", "W", 0.1, 1, 2000, 1)]
# Paper-1 auxiliary figure (2026-11-19): why the baseline is FTFP_BERT_HP +
# NRESP71 + prompt scoring. One point, chosen before running: BPE 10 MeV
# exiting photons (below the interface threshold, so baseline = unified there;
# NRESP71 alone moves it 1.19 -> 0.98 of FLUKA). Same size as v114b.
CAMPAIGNS["nohp_illus"] = [("g4", "native_v114_nohp", "BPE", 10, 10, 100000, 1)]
CAMPAIGNS["smoke_v114b"] = [("g4", "native_v114p", "W", 0.1, 1, 2000, 1),
                            ("g4", "native_v114p", "W", 50, 1, 2000, 1, "gamma"),
                            ("g4", "native_v114p", "BPE", 200, 1, 2000, 1, "gamma")]
CAMPAIGNS["smoke_v114"] =[("g4", cfg, "W", 200, 1, 500, 1) for cfg in ("native_v114", "allhad_c0h0_v114")]
CAMPAIGNS["smoke_dirfix"] = [("g4", "allhad_c0h0_dirfix", "W", 200, 1, 500, 1)]
CAMPAIGNS["photonuc"] = [
    job for (mat, part, e), (ng, nevg, nf, nevf) in PN_GRID.items()
    for job in ([("g4", cfg, mat, e, ng, nevg, 1, part) for cfg in PN_G4]
                + [("fluka", "flukapn", mat, e, nf, nevf, 5, part)])
]
# EM-shower study (EM_SHOWER_HANDOFF.md): the photonuclear grid with the
# unified configuration only. photonuc's job sizes, but >= 10 seeds per
# point (photon exit tallies vary 2-3% seed to seed). FLUKA: photonuc's
# flukapn jobs are the reference (analyze_photonuc.py --ref=photonuc).
CAMPAIGNS["photonuc_v114u"] = [
    ("g4", "allhad_c0h0_v114u", mat, e, max(ng, 10), nevg, 1, part)
    for (mat, part, e), (ng, nevg, nf, nevf) in PN_GRID.items()
]
CAMPAIGNS["photonuc_v114p"] = [
    ("g4", "allhad_c0h0_v114p", mat, e, max(ng, 10), nevg, 1, part)
    for (mat, part, e), (ng, nevg, nf, nevf) in PN_GRID.items()
]
# FLUKA photonuclear everywhere (user, 2026-11-16): the unified neutron grid
# with the photonuclear swap (v114p's sizes), and the FLUKA neutron reference
# with photonuclear in all materials (wave2 + wave2_ext pooled sizes in one
# campaign: BPE 20 cycles x 100k, W 10 x 100k, W 1 GeV 20 x 50k).
CAMPAIGNS["v114f"] = [
    ("g4", "allhad_c0h0_v114f", mat, e, *((20, 50000) if (mat, e) == ("W", 1000) else (10, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
CAMPAIGNS["flukapn_ref"] = [
    ("fluka", "fluka_pn", mat, e, *((4, 100000) if mat == "BPE" else (4, 50000) if e == 1000 else (2, 100000)), 5)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
CAMPAIGNS["smoke_v114f"] = [("g4", "allhad_c0h0_v114f", "W", 0.1, 1, 2000, 1),
                            ("g4", "allhad_c0h0_v114f", "W", 1000, 1, 200, 1),
                            ("g4", "allhad_c0h0_v114f", "BPE", 1000, 1, 2000, 1),
                            ("fluka", "fluka_pn", "W", 1000, 1, 100, 2),
                            ("fluka", "fluka_pn", "BPE", 0.1, 1, 2000, 2)]
# Paper baseline (D15, paper/BASELINE_ARM_HANDOFF.md): native_v114p over the
# v114p neutron grid and the photonuc_v114p photon grid (gamma only; the e-
# beams are supporting material), same sizes so the statistics match.
CAMPAIGNS["v114b"] = [
    ("g4", "native_v114p", mat, e, *((20, 50000) if (mat, e) == ("W", 1000) else (10, 100000)), 1)
    for mat in ("W", "BPE") for e in WAVE2_ENERGIES
]
CAMPAIGNS["photonuc_v114b"] = [
    ("g4", "native_v114p", mat, e, max(ng, 10), nevg, 1, part)
    for (mat, part, e), (ng, nevg, nf, nevf) in PN_GRID.items() if part == "gamma"
]


# (material, energy_MeV) -> events per run
CPUTIME_NEV = {
    ("W", 0.1): 98000, ("W", 1): 49000, ("W", 10): 20000, ("W", 50): 6300,
    ("W", 100): 3000, ("W", 200): 1700, ("W", 500): 850, ("W", 1000): 530,
    ("BPE", 0.1): 90000, ("BPE", 1): 65000, ("BPE", 10): 100000, ("BPE", 50): 410000,
    ("BPE", 100): 610000, ("BPE", 200): 800000, ("BPE", 500): 790000, ("BPE", 1000): 620000,
}
BENCH_PLATFORMS = ("haswell", "zen2")
BENCH_REPS = 3
# bench entries: ("bench", platform, material, energy_MeV, n_jobs, events, repetitions)
CAMPAIGNS["cputime"] = [("bench", plat, mat, e, 2, nev, BENCH_REPS)
                        for plat in BENCH_PLATFORMS for (mat, e), nev in CPUTIME_NEV.items()]
CAMPAIGNS["smoke_bench"] = [("bench", "haswell", "W", 50, 1, 300, 2),
                            ("bench", "zen2", "BPE", 200, 1, 20000, 2)]

CAMPAIGNS["smoke_osdf"] = CAMPAIGNS["smoke"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def require_clean(repo):
    dirty = [l for l in git(repo, "status", "--porcelain", "--untracked-files=no").splitlines()
             if not l.endswith((".csv", ".md"))]   # data and docs cannot change a job
    if dirty:
        sys.exit(f"{repo} has uncommitted tracked changes -- commit first:\n" + "\n".join(dirty))
    return git(repo, "rev-parse", "--short=10", "HEAD")


def seeds_for(tag):
    h = hashlib.sha256(tag.encode()).digest()
    s1 = int.from_bytes(h[0:4], "big") % 900_000_000 + 1
    s2 = int.from_bytes(h[4:8], "big") % 900_000_000 + 1
    return s1, s2


def freeze_binary(src, name, subfile, var):
    """Copy src to binaries/<name> and check it is staged on OSDF as
    <name>_<md5[:12]> and referenced by the submit file."""
    bindir = HERE / "binaries"
    bindir.mkdir(exist_ok=True)
    shutil.copy2(src, bindir / name)
    md5 = hashlib.md5((bindir / name).read_bytes()).hexdigest()
    staged = OSDF_DIR / f"{name}_{md5[:12]}"
    if not staged.exists() or f"{name}_{md5[:12]}" not in (HERE / subfile).read_text():
        sys.exit(f"binary md5 {md5[:12]} is not staged for OSDF: copy binaries/{name} to\n"
                 f"  {staged}\nand set {var} in {subfile} to that name (OSDF caches by name;\n"
                 f"never overwrite an existing staged file).")
    return md5


def eloff_bin(g4opts):
    """g4opts as a list, with "eloff" added when an option exists only in
    build_eloff.sh's binary (G4FLUKA_ELASTIC_OFF, YldNFwd, NELMODEL)."""
    opts = g4opts.split(",")
    return opts + ["eloff"] if {"yfwd", "eldiff", "ellhep"} & set(opts) else opts


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CAMPAIGNS:
        sys.exit(f"usage: make_jobs.py <{'|'.join(CAMPAIGNS)}>")
    campaign = sys.argv[1]
    if any(job[0] == "g4" and "nohp" in G4_CONFIGS[job[1]][4].split(",") for job in CAMPAIGNS[campaign]):
        sys.exit("nohp configs run locally only (run_v114m_local.py, build_nohp.sh binary)")
    g4_commit = require_clean(G4REPO)
    fr_commit = require_clean(FLUKAREF)

    codes = {job[0] for job in CAMPAIGNS[campaign]}
    # which G4 binary each job needs: build_fluka (""), 11.4.2 or direction fix
    variants = {next((v for v in ("eloff", "v114u", "g4v114", "dirfix") if v in eloff_bin(G4_CONFIGS[job[1]][4])), "")
                for job in CAMPAIGNS[campaign] if job[0] == "g4"}
    md5 = None
    if "" in variants:
        md5 = freeze_binary(BINARY_SRC, "g4fluka", "g4.sub", "G4BIN")
    if "g4v114" in variants:
        md5 = freeze_binary(V114_SRC, "g4fluka114", "g4.sub", "G4BIN (G4V114 branch)")
    if "v114u" in variants:
        md5 = freeze_binary(V114U_SRC, "g4fluka114u", "g4.sub", "G4BIN (G4V114U branch)")
    if "eloff" in variants:
        md5 = freeze_binary(ELOFF_SRC, "g4fluka_eloff", "g4.sub", "G4BIN (ELOFF branch)")
    if "dirfix" in variants:
        md5 = freeze_binary(DIRFIX_SRC, "g4fluka_dirfix", "g4.sub", "G4BIN (DIRFIX branch)")
    if "bench" in codes:
        md5 = freeze_binary(LEAN_SRC, "g4fluka_lean", "bench.sub", "LEANBIN")

    if any(job[0] == "fluka" and FLUKA_CONFIGS[job[1]][1] == "flukapn" for job in CAMPAIGNS[campaign]):
        pn_md5 = hashlib.md5(FLUKAPN_SRC.read_bytes()).hexdigest()
        pn_staged = OSDF_DIR / f"flukapn_{pn_md5[:12]}"
        if not pn_staged.exists() or f"flukapn_{pn_md5[:12]}" not in (HERE / "fluka.sub").read_text():
            sys.exit(f"flukapn md5 {pn_md5[:12]} is not staged for OSDF: copy {FLUKAPN_SRC} to\n"
                     f"  {pn_staged}\nand set FLUKAPN in fluka.sub to that name.")
        print(f"flukapn md5 {pn_md5}")

    g4v114u_lines, g4eloff_lines = [], []
    g4_lines, g4native_lines, g4v114_lines, g4v114native_lines, g4dirfix_lines, fluka_lines, flukapn_lines, bench_lines = [], [], [], [], [], [], [], []
    for code, cfg, mat, e_mev, njobs, nev, ncyc, *rest in CAMPAIGNS[campaign]:
        part = rest[0] if rest else "neutron"
        for i in range(1, njobs + 1):
            # neutron tags (and so seeds) are unchanged from before particles existed
            ptag = "" if part == "neutron" else f"{part.replace('-', 'm').replace('+', 'p')}_"
            tag = f"{code}_{cfg}_{ptag}{mat}_{e_mev:g}MeV_s{i:02d}"
            s1, s2 = seeds_for(f"{campaign}/{tag}")
            (HERE / "results" / campaign / tag).mkdir(parents=True, exist_ok=True)
            if code == "bench":
                # cfg = platform, ncyc = repetitions; seeds: s1 + rep (run_bench_job.sh)
                bench_lines.append(f"{campaign} {tag} {cfg} {mat} {e_mev:g} {nev} {ncyc} {s1} "
                                   f"{g4_commit} {fr_commit}")
            elif code == "g4":
                mode, coal, heavy, pe, g4opts = G4_CONFIGS[cfg]
                line = (f"{campaign} {tag} {mode} {coal} {heavy} {mat} {e_mev:g} {nev} {s1} {s2} {pe} "
                        f"{g4_commit} {part} {g4opts}")
                if "eloff" in eloff_bin(g4opts):
                    g4eloff_lines.append(line)
                elif "v114u" in g4opts.split(","):
                    g4v114u_lines.append(line)
                elif "g4v114" in g4opts:
                    (g4v114native_lines if mode == "native" else g4v114_lines).append(line)
                elif "dirfix" in g4opts:
                    g4dirfix_lines.append(line)
                else:
                    (g4native_lines if mode == "native" else g4_lines).append(line)
            else:
                phys, exe, pnuc = FLUKA_CONFIGS[cfg]
                fmat = {"W": "TUNGSTEN", "BPE": "BPE", "Pb208": "PB208"}[mat]
                (flukapn_lines if exe == "flukapn" else fluka_lines).append(
                    f"{campaign} {tag} {fmat} {e_mev / 1000:g} {nev} {ncyc} {s1} {phys} {exe} {fr_commit} "
                    f"{FLUKA_BEAM[part]} {pnuc}")

    jobdir = HERE / "jobs"
    jobdir.mkdir(exist_ok=True)
    for kind, lines in (("g4", g4_lines), ("g4native", g4native_lines), ("g4v114", g4v114_lines),
                        ("g4v114native", g4v114native_lines), ("g4v114u", g4v114u_lines),
                        ("g4dirfix", g4dirfix_lines), ("g4eloff", g4eloff_lines),
                        ("fluka", fluka_lines), ("flukapn", flukapn_lines), ("bench", bench_lines)):
        if lines:
            (jobdir / f"{campaign}_{kind}.txt").write_text("\n".join(lines) + "\n")
            print(f"wrote jobs/{campaign}_{kind}.txt ({len(lines)} jobs)")
    print(f"g4fluka {g4_commit}, fluka_reference {fr_commit}, binary md5 {md5}")


if __name__ == "__main__":
    main()
