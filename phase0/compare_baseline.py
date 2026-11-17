#!/usr/bin/env python3
"""
compare_baseline.py -- the paper's swap-ready Geant4 baseline (D15,
paper/BASELINE_ARM_HANDOFF.md): campaign v114b, config native_v114p = stock
FTFP_BERT_HP with NRESP71, the PR #119 capture fix and prompt scorers, on the
frozen g4fluka114u binary. Neutron beams, paper observables (paper_figures.OBS).

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 compare_baseline.py

Sections (stdout and results/v114b/compare_baseline.txt):
  A  validation: baseline vs unified (paper_figures.UNIFIED), Geant4/Geant4,
     every point. Below 20 MeV (0.1, 1, 10 MeV) the swap has nothing to act
     on, so the two must agree within statistics.
  B  Geant4-side corrections on the native arm: baseline vs the stock arm
     (v114n, native_v114u), Geant4/Geant4, every point.
  C  ratios to FLUKA (paper_figures.REF) of baseline, unified and stock, and
     the BIB energy-weighted ratios (fold_bib, as compare_capfix.py).
Errors are standard errors of the mean over seeds (FLUKA: cycles); a pull is
the difference of two means over their combined error, with independent
samples (A and B never involve FLUKA, so no shared error).
"""
import math
import os
import sys

import numpy as np

import analyze_wave2 as aw
import fold_bib as fb
import paper_figures as pf

BASE = ("v114b", "native_v114p")
UNI = pf.UNIFIED                     # ("v114f", "allhad_c0h0_v114f") since 2026-11-17
STOCK = ("v114n", "native_v114u")
THRESH = 20.0                        # MeV, interface threshold


def me(data, arm, mat, e, obs):
    s = data.get(arm, mat, e)
    return aw.mean_err([x[obs] for x, _ in s]) if s else (math.nan, math.nan)


def g4_vs_g4(data, a, b, la, lb, title):
    out = [title, f"{'point':>13s} {'observable':13s} {la + '/' + lb:>18s} {'pull':>6s}"]
    pulls = []
    for mat in ("W", "BPE"):
        for o, _ in pf.OBS:
            for e in data.grid(mat):
                (ma, ea), (mb, eb) = me(data, a, mat, e, o), me(data, b, mat, e, o)
                if not (math.isfinite(ma) and math.isfinite(mb)) or mb == 0:
                    continue
                r, re_ = aw.ratio((ma, ea), (mb, eb))
                s = math.hypot(ea, eb)
                p = (ma - mb) / s if s > 0 else 0.0
                pulls.append((abs(p), mat, e, o, p))
                out.append(f"{mat + ' ' + format(e, 'g') + ' MeV':>13s} {o:13s} {r:9.4f}+-{re_:<7.4f} {p:6.2f}"
                           + ("   <20 MeV" if e < THRESH else ""))
    for lab, sel in (("all points", lambda t: True), ("< 20 MeV", lambda t: t[2] < THRESH),
                     (">= 20 MeV", lambda t: t[2] >= THRESH)):
        sub = [t for t in pulls if sel(t)]
        if not sub:
            continue
        a_ = np.array([t[0] for t in sub])
        out.append(f"{lab}: {len(a_)} point x observable pairs, |pull| > 2: {np.sum(a_ > 2)}, > 3: {np.sum(a_ > 3)}; "
                   f"rms pull {math.sqrt(np.mean(a_ ** 2)):.2f}; largest: "
                   + "; ".join(f"{m} {e:g} MeV {o} {p:.2f}" for _, m, e, o, p in sorted(sub, reverse=True)[:4]))
    return out


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    data = pf.Data([pf.REF, BASE, UNI, STOCK])
    out = g4_vs_g4(data, BASE, UNI, "base", "unified",
                   f"A  baseline (v114b native_v114p) vs unified ({UNI[0]} {UNI[1]})")
    out += [""] + g4_vs_g4(data, BASE, STOCK, "base", "stock",
                           "B  baseline (v114b native_v114p) vs stock (v114n native_v114u)")

    arms = (("baseline", BASE), ("unified", UNI), ("stock", STOCK))
    out += ["", f"C  ratio to FLUKA ({pf.REF[0]} {pf.REF[1]})",
            f"{'point':>13s} {'observable':13s} " + " ".join(f"{n:>18s}" for n, _ in arms)]
    for mat in ("W", "BPE"):
        for o, _ in pf.OBS:
            pts = [{p[0]: p[1:] for p in pf.ratio_points(data, arm, mat, o)} for _, arm in arms]
            for e in data.grid(mat):
                if e not in pts[0]:
                    continue
                cells = [f"{p[e][0]:9.4f}+-{p[e][1]:<7.4f}" if e in p else f"{'-':>18s}" for p in pts]
                out.append(f"{mat + ' ' + format(e, 'g') + ' MeV':>13s} {o:13s} " + " ".join(cells))
    spec = fb.load_spectrum(fb.DEFAULT_SPECTRUM)
    out.append("\nBIB energy-weighted ratio to FLUKA: " + " / ".join(n for n, _ in arms))
    for mat in ("W", "BPE"):
        g = data.grid(mat)
        w = fb.weights(g, spec, True)
        w = w / w.sum()
        cells = []
        for o, _ in pf.OBS:
            v = []
            for _, arm in arms:
                pts = {p[0]: p[1] for p in pf.ratio_points(data, arm, mat, o)}
                v.append(np.sum(w * np.array([pts[e] for e in g])) if len(pts) == len(g) else float("nan"))
            cells.append(f"{o} " + "/".join(f"{x:.3f}" for x in v))
        out.append(f"  {mat}: " + ", ".join(cells))
    text = "\n".join(out)
    print(text)
    dst = aw.RESULTS / "v114b" / "compare_baseline.txt"
    dst.write_text(text + "\n")
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
