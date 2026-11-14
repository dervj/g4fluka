#!/usr/bin/env python3
"""
analyze_eloff.py -- R4 elastic-off A/B (W_ELASTIC.md). W exiting neutrons
G4+interface / FLUKA with hadron elastic on (the paper arms: v114p vs the
pooled wave2+wave2_ext fluka_none reference) and off in both codes (campaign
eloff: allhad_c0h0_v114p_eloff from build_eloff, fluka_eloff = THRESHOLd 0 0 2.0;
neutrons below 20 MeV keep their elastic in both). If the residual is
Geant4's >=20 MeV elastic, the elastic-off ratio is ~1 and its depth ramp flat.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_eloff.py [W|BPE]
W: off arm from campaign eloff -> results/eloff/analysis.txt.
BPE (section 6): off arm from eloff_bpe -> results/eloff_bpe/analysis.txt; adds
exiting protons by T/E (the liquid-H2 test's binning) and photons.
"""
import math
import sys
from collections import defaultdict

import numpy as np

import analyze_wave2 as aw

ENERGIES = (50., 100., 200.)
MAT = sys.argv[1] if len(sys.argv) > 1 else "W"
OFF_CAMPAIGN = {"W": "eloff", "BPE": "eloff_bpe"}[MAT]
OUT = aw.RESULTS / OFF_CAMPAIGN / "analysis.txt"


def arms():
    g_on, _ = aw.collect("v114p")
    f_on = defaultdict(list)
    for c in ("wave2", "wave2_ext"):
        d, _ = aw.collect(c)
        for k, v in d.items():
            if k[2] == "fluka_none":
                f_on[k].extend(v)
    off, missing = aw.collect(OFF_CAMPAIGN)
    if missing:
        print("missing:", missing)
    A = {}
    for E in ENERGIES:
        A[("on", E)] = (g_on[(MAT, E, "allhad_c0h0_v114p")], f_on[(MAT, E, "fluka_none")])
        A[("off", E)] = (off[(MAT, E, "allhad_c0h0_v114p_eloff")], off[(MAT, E, "fluka_eloff")])
    return A


def ratio(g, f):
    g, f = np.asarray(g, float), np.asarray(f, float)
    mg, mf = g.mean(), f.mean()
    eg, ef = g.std(ddof=1) / math.sqrt(len(g)), f.std(ddof=1) / math.sqrt(len(f))
    r = mg / mf
    return r, r * math.hypot(eg / mg, ef / mf), mg, eg, mf, ef


def bands_of(E):
    return [(1e-3, 0.1), (0.1, 1), (1, 5), (5, 20), (20, 0.8 * E), (0.8 * E, E + 1)]


def band_counts(samples, E, key="spec:BdxNeut", bands=None):
    bands = bands or bands_of(E)
    out = []
    for _, p in samples:
        lo, hi, y = p[key]
        lo, hi = lo * 1e3, hi * 1e3
        n = y * (hi - lo) / 1e3
        out.append([n[(lo >= a) & (lo < b)].sum() for a, b in bands] + [n.sum()])
    return np.array(out)


def depth(samples, key="NeutFlux"):
    a = np.array([p[key][2] for _, p in samples])
    T = 50. if MAT == "W" else 10.5
    z = samples[0][1][key][0] + T
    edges = np.linspace(0., T, 11)
    return np.array([[row[(z >= edges[i] - 1e-6) & (z < edges[i + 1] - 1e-6)].sum() for i in range(10)] for row in a])


def main():
    A = arms()
    lines = []
    P = lambda s="": (print(s), lines.append(s))
    P(f"Elastic-off A/B: {MAT} slab ({'50' if MAT == 'W' else '10.5'} cm), downstream-face fluence, G4+interface / FLUKA")
    P("on  = paper arms (v114p, 10 seeds x 100k; FLUKA wave2+wave2_ext fluka_none pooled, 100k per cycle)")
    P("off = hadron elastic off in both (neutrons below 20 MeV keep theirs); 100k per seed/cycle; n = G4/FLUKA samples")
    P()
    for E in ENERGIES:
        P(f"== {MAT} {E:.0f} MeV")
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
            P(f"  {arm:3s} n flux by depth (10 equal slices, front to back): " + " ".join(f"{r:.3f}±{e:.3f}" for r, e in rr))
        if MAT == "BPE":
            pb = [(f * E, t * E) for f, t in ((0, .2), (.2, .4), (.4, .6), (.6, .8), (.8, 1.01))]
            for arm in ("on", "off"):
                g, f = A[(arm, E)]
                if not g or not f:
                    continue
                for key in ("BdxProt", "BdxPhot"):
                    r, er, *_ = ratio([s[key] for s, _ in g], [s[key] for s, _ in f])
                    P(f"  {arm:3s} {key}: {r:.4f} ± {er:.4f}")
                gb, fb = band_counts(g, E, "spec:BdxProt", pb), band_counts(f, E, "spec:BdxProt", pb)
                row = [f"{a / E:.1f}-{min(b / E, 1):.1f} {ratio(gb[:, i], fb[:, i])[0]:.3f}±{ratio(gb[:, i], fb[:, i])[1]:.3f}"
                       for i, (a, b) in enumerate(pb)]
                P(f"  {arm:3s} protons by T/E: " + "; ".join(row))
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
                for key in (("BdxNeut", "BdxProt", "BdxPhot", "Edep_total") if MAT == "BPE" else ("BdxNeut",)):
                    r, er, *_ = ratio([s[key] for s, _ in on], [s[key] for s, _ in off])
                    P(f"  {code} {key} elastic on/off {r:.4f} ± {er:.4f}")
        P()
    OUT.write_text("\n".join(lines) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    sys.exit(main())
