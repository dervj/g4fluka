#!/usr/bin/env python3
"""
analyze_eloff.py -- R4 elastic-off A/B (W_ELASTIC.md). W exiting neutrons
G4+interface / FLUKA with hadron elastic on (the paper arms: v114p vs the
pooled wave2+wave2_ext fluka_none reference) and off in both codes (campaign
eloff: allhad_c0h0_v114p_eloff from build_eloff, fluka_eloff = THRESHOLd 0 0 2.0;
neutrons below 20 MeV keep their elastic in both). If the residual is
Geant4's >=20 MeV elastic, the elastic-off ratio is ~1 and its depth ramp flat.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_eloff.py
Writes results/eloff/analysis.txt.
"""
import math
import sys
from collections import defaultdict

import numpy as np

import analyze_wave2 as aw

ENERGIES = (50., 100., 200.)
OUT = aw.RESULTS / "eloff" / "analysis.txt"


def arms():
    g_on, _ = aw.collect("v114p")
    f_on = defaultdict(list)
    for c in ("wave2", "wave2_ext"):
        d, _ = aw.collect(c)
        for k, v in d.items():
            if k[2] == "fluka_none":
                f_on[k].extend(v)
    off, missing = aw.collect("eloff")
    if missing:
        print("missing:", missing)
    A = {}
    for E in ENERGIES:
        A[("on", E)] = (g_on[("W", E, "allhad_c0h0_v114p")], f_on[("W", E, "fluka_none")])
        A[("off", E)] = (off[("W", E, "allhad_c0h0_v114p_eloff")], off[("W", E, "fluka_eloff")])
    return A


def ratio(g, f):
    g, f = np.asarray(g, float), np.asarray(f, float)
    mg, mf = g.mean(), f.mean()
    eg, ef = g.std(ddof=1) / math.sqrt(len(g)), f.std(ddof=1) / math.sqrt(len(f))
    r = mg / mf
    return r, r * math.hypot(eg / mg, ef / mf), mg, eg, mf, ef


def bands_of(E):
    return [(1e-3, 0.1), (0.1, 1), (1, 5), (5, 20), (20, 0.8 * E), (0.8 * E, E + 1)]


def band_counts(samples, E):
    out = []
    for _, p in samples:
        lo, hi, y = p["spec:BdxNeut"]
        lo, hi = lo * 1e3, hi * 1e3
        n = y * (hi - lo) / 1e3
        out.append([n[(lo >= a) & (lo < b)].sum() for a, b in bands_of(E)] + [n.sum()])
    return np.array(out)


def depth(samples, key="NeutFlux"):
    a = np.array([p[key][2] for _, p in samples])
    z = samples[0][1][key][0] + 50.
    edges = np.arange(0, 55, 5.)
    return np.array([[row[(z >= edges[i] - 1e-6) & (z < edges[i + 1] - 1e-6)].sum() for i in range(10)] for row in a])


def main():
    A = arms()
    lines = []
    P = lambda s="": (print(s), lines.append(s))
    P("R4 elastic-off A/B: W 50 cm, exiting neutrons (downstream face, fluence), G4+interface / FLUKA")
    P("on  = paper arms (v114p, 10 seeds x 100k; FLUKA wave2+wave2_ext pooled, 10 cycles x 100k)")
    P("off = hadron elastic off in both (neutrons below 20 MeV keep theirs), 10 x 100k each")
    P()
    for E in ENERGIES:
        P(f"== W {E:.0f} MeV")
        for arm in ("on", "off"):
            g, f = A[(arm, E)]
            if not g or not f:
                P(f"  {arm}: no samples (G4 {len(g)}, FLUKA {len(f)})")
                continue
            r, er, mg, eg, mf, ef = ratio([s["BdxNeut"] for s, _ in g], [s["BdxNeut"] for s, _ in f])
            P(f"  {arm:3s} exiting n: G4 {mg:.4e} ± {eg:.1e}  FLUKA {mf:.4e} ± {ef:.1e}  ratio {r:.4f} ± {er:.4f}  (n {len(g)}/{len(f)})")
        for arm in ("on", "off"):
            g, f = A[(arm, E)]
            if not g or not f:
                continue
            gb, fb = band_counts(g, E), band_counts(f, E)
            tot = fb[:, -1].mean()
            row = []
            for i, (a, b) in enumerate(bands_of(E)):
                r, er, mg, _, mf, _ = ratio(gb[:, i], fb[:, i])
                row.append(f"{a:g}-{b:g} MeV {r:.3f}±{er:.3f} (share {mf / tot:.3f}, d {(mg - mf) / tot:+.4f})")
            P(f"  {arm:3s} bands: " + "; ".join(row))
        for arm in ("on", "off"):
            g, f = A[(arm, E)]
            if not g or not f:
                continue
            dg, df = depth(g), depth(f)
            rr = [ratio(dg[:, i], df[:, i])[:2] for i in range(10)]
            P(f"  {arm:3s} n flux by depth (5 cm slices 0-50): " + " ".join(f"{r:.3f}±{e:.3f}" for r, e in rr))
        for arm in ("on", "off"):
            g, f = A[(arm, E)]
            if not g or not f:
                continue
            r, er, *_ = ratio([s["NeutTL_total"] for s, _ in g], [s["NeutTL_total"] for s, _ in f])
            r2, er2, *_ = ratio([s["Edep_total"] for s, _ in g], [s["Edep_total"] for s, _ in f])
            P(f"  {arm:3s} neutron track length {r:.4f} ± {er:.4f}; Edep {r2:.4f} ± {er2:.4f}")
        # what elastic itself does to each code
        for code, idx in (("G4", 0), ("FLUKA", 1)):
            on, off = A[("on", E)][idx], A[("off", E)][idx]
            if on and off:
                r, er, *_ = ratio([s["BdxNeut"] for s, _ in on], [s["BdxNeut"] for s, _ in off])
                P(f"  {code} exiting n elastic on/off {r:.4f} ± {er:.4f}")
        P()
    OUT.write_text("\n".join(lines) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    sys.exit(main())
