#!/usr/bin/env python3
"""
analyze_dirfix.py -- size the FLUKA interface's projectile-direction bug.

Our interface (the Geant4 11.2.0 copy, FlukaCern-V11-01-00) passes the
projectile's lab direction to FLUKA, and G4HadronicProcess rotates the final
state to the lab again, so every interface interaction of a projectile not
moving along +z is rotated twice. Campaign dirfix reruns the interface with
the fix backported (build_dirfix.sh); wave2 allhad_c0h0 is the old arm and
wave2 fluka_none the reference.

Per grid point: fixed/old, old/FLUKA and fixed/FLUKA for the wave2
observables, plus neutrons exiting above 20 MeV and the fixed/old ratio of
the energy-deposition and neutron-fluence depth profiles in five equal
depth bands (front to back), where a change in the angular spread of the
cascade would show first.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_dirfix.py
Writes results/dirfix/analysis.txt.
"""
import math
import sys

import numpy as np

import analyze_wave2 as aw

NBANDS = 5
E_HARD = 0.02   # GeV: "fast" exit neutrons, above the interface's 20 MeV floor


def hard_neutrons(prof):
    lo, hi, v = prof["spec:BdxNeut"]
    m = lo >= E_HARD
    return float(np.sum(v[m] * (hi[m] - lo[m])))


def scalars(samples, obs):
    if obs == "BdxNeut>20MeV":
        return aw.mean_err([hard_neutrons(p) for _, p in samples])
    if obs == "BdxCHad":
        return aw.mean_err([float(np.sum(p["spec:BdxCHad"][2] * (p["spec:BdxCHad"][1] - p["spec:BdxCHad"][0])))
                            for _, p in samples])
    return aw.mean_err([s[obs] for s, _ in samples])


def bands(samples, key):
    """Per-sample sums of a depth profile over NBANDS equal depth bands."""
    zlo, zhi, _ = samples[0][1][key]
    frac = ((zlo + zhi) / 2 - zlo.min()) / (zhi.max() - zlo.min())
    idx = np.minimum((frac * NBANDS).astype(int), NBANDS - 1)
    return np.array([np.bincount(idx, weights=p[key][2] * (p[key][1] - p[key][0]) if key == "NeutFlux"
                                 else p[key][2], minlength=NBANDS) for _, p in samples])


def compare(new, old, ref, lines):
    obs_list = aw.OBSERVABLES + ["BdxCHad", "BdxNeut>20MeV"]
    lines.append(f"{'point':12s} {'observable':14s} {'fix/old':>15s} {'old/FLUKA':>15s} {'fix/FLUKA':>15s}")
    for (mat, e) in sorted({(k[0], k[1]) for k in new}):
        n, o, f = new[(mat, e)], old.get((mat, e)), ref.get((mat, e))
        if not o or not f:
            lines.append(f"{mat} {e:g} MeV: missing old or FLUKA arm")
            continue
        for obs in obs_list:
            sn, so, sf = scalars(n, obs), scalars(o, obs), scalars(f, obs)
            cells = [aw.ratio(sn, so), aw.ratio(so, sf), aw.ratio(sn, sf)]
            txt = " ".join(f"{r:8.4f}±{er:.4f}" if not math.isnan(r) else f"{'-':>15s}" for r, er in cells)
            lines.append(f"{mat:3s} {e:6g} MeV {obs:14s} {txt}")
        for key in ("Edep", "NeutFlux"):
            bn, bo = bands(n, key), bands(o, key)
            cells = [aw.ratio(aw.mean_err(bn[:, i]), aw.mean_err(bo[:, i])) for i in range(NBANDS)]
            lines.append(f"{mat:3s} {e:6g} MeV {key + ' bands':14s} fix/old front->back: "
                         + "  ".join(f"{r:.3f}±{er:.3f}" for r, er in cells))
        lines.append("")


def main():
    fix, missing = aw.collect("dirfix")
    if missing:
        print(f"dirfix: {len(missing)} jobs without output: {missing}", file=sys.stderr)
    w2 = aw.collect("wave2")[0]
    new = {(k[0], k[1]): v for k, v in fix.items() if k[2] == "allhad_c0h0_dirfix"}
    old = {(k[0], k[1]): v for k, v in w2.items() if k[2] == "allhad_c0h0"}
    ref = {(k[0], k[1]): v for k, v in w2.items() if k[2] == "fluka_none"}
    lines = ["Interface direction fix (dirfix) vs old interface (wave2 allhad_c0h0) vs FLUKA (wave2 fluka_none)",
             "G4: samples = seeds; FLUKA: samples = cycles. Errors are standard errors.", ""]
    compare(new, old, ref, lines)
    out = aw.RESULTS / "dirfix" / "analysis.txt"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
