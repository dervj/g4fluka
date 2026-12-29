#!/usr/bin/env python3
"""analyze_bibval.py <campaign> [--include-local] [--arm NAME] -- FLUKA vs matched G4 + interface
at DET_LAT, unbiased per muon decay, from the stratified OSPool campaign (README.md).

Per stratum (hot: decay z >= -50 m; cold: z < -50 m) the decays common to all codes are
paired. The unbiased per-decay mean is W_HOT * mean_hot + (1 - W_HOT) * mean_cold with
W_HOT = 0.2291 (fraction of hot decays in the 200,000-decay sample, src_all.csv). 68% and
95% intervals: bootstrap over decays within each stratum, resampled jointly for all codes.
--include-local adds the local hot decays 0..79 (fl_sron + g4_sr1sk15, Q26/Q27 runs) to
FLUKA and G4.
--arm NAME adds a third code read from runs/full_NAME_{hot,cold}_o*_n* (e.g. bibval1c_celer,
the Celeritas arm), and prints NAME/FLUKA and NAME/G4 for the decays all three share, then
the same per stratum."""
import os, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
from analyze_paired import load, QTY
W_HOT = 0.2291
LABEL = {"all": "all times, total", "all_n": "all times, n", "all_g": "all times, γ",
         "in": "in time, total", "in_n": "in time, n", "in_g": "in time, γ",
         "in_n_fast": "in time, n > 1 MeV", "late_n_fast": "late n > 1 MeV",
         "late_n_slow": "late n < 1 MeV", "N_n": "n count", "N_g": "γ count"}


def stratum(camp, s, local, arm):
    fl, cf = load(f"{camp}_fluka_{s}"); g4, cg = load(f"{camp}_g4_{s}")
    if local and s == "hot":
        f2, c2 = load("fl_sron"); g2, d2 = load("g4_sr1sk15")
        for i in c2: fl[i] = f2[i]
        for i in d2: g4[i] = g2[i]
        cf |= c2; cg |= d2
    codes = [fl, g4]; dec = cf & cg
    if arm:
        a, ca = load(f"{arm}_{s}"); codes.append(a); dec &= ca
    dec = sorted(dec)
    X = {q: [np.array([c[i][q] for i in dec]) for c in codes] for q in QTY}
    return dec, X


def table(S, weights, names, pairs, title):
    """S: {stratum: (decays, X)}; weights: {stratum: w}; pairs: [(num, den)] code indices."""
    rng = np.random.default_rng(11); B = 4000
    idx = {s: rng.integers(0, len(S[s][0]), size=(B, len(S[s][0]))) for s in weights}
    head = "".join(f"{n:>10s}" for n in names)
    for a, b in pairs:
        head += f"{names[a] + '/' + names[b]:>14s}{'68%':>16s}"
    print(f"\n{title}\n{'':22s}{head}")
    for q in QTY:
        unit = 1.0 if q.startswith("N_") else 1e3
        m = [sum(w * S[s][1][q][k].mean() for s, w in weights.items()) * unit for k in range(len(names))]
        boot = [sum(w * S[s][1][q][k][idx[s]].mean(1) for s, w in weights.items()) for k in range(len(names))]
        line = f"{LABEL[q]:22s}" + "".join(f"{x:10.3f}" for x in m)
        for a, b in pairs:
            ok = boot[b] > 0
            if m[b] <= 0 or not ok.any():
                line += f"{'-':>14s}{'':16s}"; continue
            r = boot[a][ok] / boot[b][ok]
            l68, h68 = np.percentile(r, [16, 84])
            line += f"{m[a] / m[b]:14.2f}   [{l68:5.2f},{h68:5.2f}]"
        print(line)


def main():
    camp = sys.argv[1]; local = "--include-local" in sys.argv
    arm = sys.argv[sys.argv.index("--arm") + 1] if "--arm" in sys.argv else None
    S = {s: stratum(camp, s, local, arm) for s in ("hot", "cold")}
    for s, (dec, _) in S.items():
        print(f"{s}: {len(dec)} paired decays")
    if not all(len(S[s][0]) for s in S):
        print("need both strata"); return
    if not arm:
        # original two-code table with 95% intervals and hot share (bibval1, Q28)
        rng = np.random.default_rng(11); B = 4000
        idx = {s: rng.integers(0, len(S[s][0]), size=(B, len(S[s][0]))) for s in S}
        print(f"\nPer muon decay (unbiased, W_hot = {W_HOT}); energies MeV, counts per decay")
        print(f"{'':22s}{'FLUKA':>10s}{'G4+int':>10s}{'G4/FLUKA':>10s}{'68%':>16s}{'95%':>16s}   hot share F/G")
        for q in QTY:
            unit = 1.0 if q.startswith("N_") else 1e3
            mf = {s: S[s][1][q][0].mean() * unit for s in S}; mg = {s: S[s][1][q][1].mean() * unit for s in S}
            F = W_HOT * mf["hot"] + (1 - W_HOT) * mf["cold"]; G = W_HOT * mg["hot"] + (1 - W_HOT) * mg["cold"]
            bf = sum(w * S[s][1][q][0][idx[s]].mean(1) for s, w in (("hot", W_HOT), ("cold", 1 - W_HOT)))
            bg = sum(w * S[s][1][q][1][idx[s]].mean(1) for s, w in (("hot", W_HOT), ("cold", 1 - W_HOT)))
            ok = bf > 0; r = bg[ok] / bf[ok]
            if r.size == 0 or F <= 0:
                print(f"{LABEL[q]:22s}{F:10.3f}{G:10.3f}{'-':>10s}   (no FLUKA entries)"); continue
            l68, h68 = np.percentile(r, [16, 84]); l95, h95 = np.percentile(r, [2.5, 97.5])
            hs = f"{W_HOT * mf['hot'] / F:.2f}/{W_HOT * mg['hot'] / G:.2f}" if F > 0 and G > 0 else "-"
            print(f"{LABEL[q]:22s}{F:10.3f}{G:10.3f}{(G / F if F else float('nan')):10.2f}"
                  f"   [{l68:5.2f},{h68:5.2f}]   [{l95:5.2f},{h95:5.2f}]   {hs}")
        return
    names = ["FLUKA", "G4", "Celer" if "celer" in arm else arm]
    pairs = [(2, 0), (2, 1), (1, 0)]
    table(S, {"hot": W_HOT, "cold": 1 - W_HOT}, names, pairs,
          f"Per muon decay (unbiased, W_hot = {W_HOT}); energies MeV, counts per decay")
    for s, w in (("hot", "near, z >= -50 m"), ("cold", "far, z < -50 m")):
        table(S, {s: 1.0}, names, pairs, f"Stratum {s} ({w}), {len(S[s][0])} decays")


if __name__ == "__main__":
    main()
