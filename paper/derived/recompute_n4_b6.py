#!/usr/bin/env python3
"""
recompute_n4_b6.py -- read-only recomputation of two register numbers on the
paper's current arms (user decision 2026-11-17, D18; precedent D12). Nothing
is run and nothing is written under phase0/.

N4  W exiting-photon band ratios G4/FLUKA at 0.5-1 / 1-2 / 2-4 / 4-8 MeV,
    W 50 / 200 / 1000 MeV. Same definition as phase0/analyze_wphotsrc.py
    measured(): prompt BdxPhot spectrum, a bin belongs to a band when its
    geometric centre is inside it, band value = sum of mean x width, error =
    quadrature sum of (stderr x width); ratio error from both sides.
    Pairs:
      new:   v114f allhad_c0h0_v114f  vs  flukapn_ref fluka_pn   (paper arms)
      check: v114p allhad_c0h0_v114p  vs  wave2 fluka_none        (must equal
             phase0/results/wphotsrc/analysis.txt "measured G4/FLUKA")
B6  Baseline photon beams (photonuc_v114b) vs the Geant4-photonuclear
    mechanism arm (photonuc_v114p): photonuclear interactions (int) and
    vertex neutrons (vn) per primary, G4 rows of analysis/pn_source.csv;
    pull = (baseline - mechanism) / hypot(err_baseline, err_mechanism).

Output: n4_b6_recomputed.{csv,txt} next to this script.

    python3 recompute_n4_b6.py
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PHASE0 = HERE.parent.parent / "phase0"
RESULTS = PHASE0 / "results"
sys.path.insert(0, str(PHASE0))
import analyze_wave2 as aw  # noqa: E402  (collect() reads only)
import plot_wave2 as pw  # noqa: E402  (stats() is pure)

BANDS = [(0.5, 1), (1, 2), (2, 4), (4, 8)]
ENERGIES = [50.0, 200.0, 1000.0]
PAIRS = {
    "new": (("v114f", "allhad_c0h0_v114f"), ("flukapn_ref", "fluka_pn")),
    "check": (("v114p", "allhad_c0h0_v114p"), ("wave2", "fluka_none")),
}


def band_of(lo, hi):
    mid = math.sqrt(lo * hi) * 1e3
    for i, (a, b) in enumerate(BANDS):
        if a < mid < b:
            return i
    return None


def band_sums(samples):
    lo, hi, m, e = pw.stats(samples, "spec:BdxPhot", rebin=1)
    v, v2 = np.zeros(len(BANDS)), np.zeros(len(BANDS))
    for l, h, x, ee in zip(lo, hi, m, e):
        i = band_of(l, h)
        if i is not None:
            v[i] += x * (h - l)
            v2[i] += (ee * (h - l)) ** 2
    return v, np.sqrt(v2), len(samples)


def n4(rows, txt):
    data = {}
    for (gc, _), (fc, _) in PAIRS.values():
        for c in (gc, fc):
            if c not in data:
                data[c] = aw.collect(c)[0]
    for tag, ((gc, gcfg), (fc, fcfg)) in PAIRS.items():
        txt.append(f"\nN4 [{tag}] {gc} {gcfg} vs {fc} {fcfg}; bands MeV {BANDS}")
        for E in ENERGIES:
            g, ge, ng = band_sums(data[gc][("W", E, gcfg)])
            f, fe, nf = band_sums(data[fc][("W", E, fcfg)])
            r = g / f
            re_ = r * np.hypot(ge / g, fe / f)
            txt.append(f"  W {E:g} MeV (G4 {ng} samples, FLUKA {nf}): "
                       + "  ".join(f"{x:.3f}±{y:.3f}" for x, y in zip(r, re_)))
            for (a, b), x, y in zip(BANDS, r, re_):
                rows.append(["N4", tag, "W", E, f"{a}-{b} MeV", gc, fc, repr(float(x)), repr(float(y)), ""])


def b6(rows, txt):
    def load(camp):
        out = {}
        with open(RESULTS / camp / "analysis" / "pn_source.csv") as fh:
            for r in csv.DictReader(fh):
                if r["sample"] == "G4 11.4.2" and r["quantity"] in ("int", "vn"):
                    out[(r["material"], float(r["E_MeV"]), r["quantity"])] = (float(r["mean"]), float(r["err"]))
        return out

    base, mech = load("photonuc_v114b"), load("photonuc_v114p")
    txt.append("\nB6 photonuc_v114b (baseline) vs photonuc_v114p (mechanism arm), G4 rows, per primary")
    pulls = []
    for key in sorted(base):
        if key not in mech:
            continue
        (a, ea), (b, eb) = base[key], mech[key]
        p = (a - b) / math.hypot(ea, eb) if math.hypot(ea, eb) > 0 else math.nan
        pulls.append(p)
        mat, E, q = key
        txt.append(f"  {mat:3s} {E:6g} MeV {q:3s}  baseline {a:.6g}±{ea:.2g}  mechanism {b:.6g}±{eb:.2g}"
                   f"  ratio {a / b:.4f}  pull {p:+.2f}")
        rows.append(["B6", "baseline-vs-mechanism", mat, E, q, "photonuc_v114b", "photonuc_v114p",
                     repr(a / b), "", repr(p)])
    ps = np.array([p for p in pulls if not math.isnan(p)])
    txt.append(f"  {len(ps)} pairs, |pull| > 1: {int((abs(ps) > 1).sum())}, > 2: {int((abs(ps) > 2).sum())},"
               f" > 3: {int((abs(ps) > 3).sum())}; rms pull {math.sqrt((ps ** 2).mean()):.2f};"
               f" largest |pull| {abs(ps).max():.2f}")


def main():
    rows, txt = [], ["# recompute_n4_b6.py (paper/derived; read-only on phase0/results)"]
    n4(rows, txt)
    b6(rows, txt)
    with open(HERE / "n4_b6_recomputed.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "pair", "material", "E_MeV", "band_or_quantity", "g4_campaign", "ref_campaign",
                    "ratio", "ratio_err", "pull"])
        w.writerows(rows)
    (HERE / "n4_b6_recomputed.txt").write_text("\n".join(txt) + "\n")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
