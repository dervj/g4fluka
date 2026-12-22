#!/usr/bin/env python3
"""analyze_d438.py -- decay 438 (near-decay list index; the photon burst of bibval1 G4) replayed 20x with
Celeritas off (d438g4) and on (d438celer): DET_LAT photons and neutrons entering, per replay
(CELERITAS_BIB_LOG.md Q34). Original single runs: FLUKA 170 γ, G4 3824 γ, G4 + Celeritas 305 γ."""
import csv, glob, os, re
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
for arm in ("d438g4", "d438celer"):
    rows = []
    for d in sorted(glob.glob(f"{here}/runs/full_{arm}_o*_n*")):
        if not os.path.exists(f"{d}/RunTiming_BIB_mu+.csv"): continue
        n = int(re.search(r"_n(\d+)$", d).group(1))
        per = {e: {"g": 0, "gE": 0., "n": 0, "nE": 0., "gin": 0} for e in range(n)}
        for r in csv.DictReader(open(f"{d}/BIB_hits_BIB_mu+.csv")):
            e, p, E, t = int(r["event"]), int(r["pdg"]), float(r["ekin_GeV"]) * 1e3, float(r["t_ns"])
            if p == 22: per[e]["g"] += 1; per[e]["gE"] += E; per[e]["gin"] += -5 <= t <= 15
            elif p == 2112: per[e]["n"] += 1; per[e]["nE"] += E
        rows += list(per.values())
    if not rows: print(arm, "no complete runs"); continue
    g = np.array([r["g"] for r in rows]); nn = np.array([r["n"] for r in rows])
    print(f"== {arm}: {len(rows)} replays")
    print("   photons per replay:", sorted(g.tolist()))
    print(f"   photons: mean {g.mean():.0f}, median {np.median(g):.0f}, max {g.max()}; replays with > 1000: {(g > 1000).sum()}")
    print(f"   neutrons: mean {nn.mean():.0f}, median {np.median(nn):.0f}")
