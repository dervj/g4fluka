#!/usr/bin/env python3
"""
compare_capfix.py -- the unified neutron grid with the upstream capture fix
(v114p, allhad_c0h0_v114p: Geant4 PR #119) against the same configuration
with our CaptureIsoSelectXS (v114u + v114u_ext, allhad_c0h0_v114u): ratio to
FLUKA (paper_figures.REF) per point and paper observable for both, and the pull of the
difference. Also the BIB energy-weighted ratios of both arms.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 compare_capfix.py
Output: stdout and results/v114p/compare_v114u.txt
"""
import math
import os
import sys

import numpy as np

import analyze_wave2 as aw
import fold_bib as fb
import paper_figures as pf

OLD = ("v114u+v114u_ext", "allhad_c0h0_v114u")
NEW = ("v114p", "allhad_c0h0_v114p")


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    data = pf.Data([pf.REF, OLD, NEW])
    out = [f"{'point':>13s} {'observable':13s} {'CaptureIsoSelectXS':>18s} {'PR #119':>18s} {'pull':>6s}"]
    pulls = []
    for mat in ("W", "BPE"):
        for o, _ in pf.OBS:
            old = {p[0]: p[1:] for p in pf.ratio_points(data, OLD, mat, o)}
            new = {p[0]: p[1:] for p in pf.ratio_points(data, NEW, mat, o)}
            for e in data.grid(mat):
                if e not in old or e not in new:
                    continue
                (ro, eo), (rn, en) = old[e], new[e]
                s = math.hypot(eo, en)
                p = (rn - ro) / s if s > 0 else 0.0
                pulls.append((abs(p), mat, e, o))
                out.append(f"{mat + ' ' + format(e, 'g') + ' MeV':>13s} {o:13s} {ro:9.4f}+-{eo:<7.4f} "
                           f"{rn:9.4f}+-{en:<7.4f} {p:6.2f}")
    a = np.array([p[0] for p in pulls])
    out.append(f"\n{len(a)} point x observable pairs: |pull| > 2: {np.sum(a > 2)}, > 3: {np.sum(a > 3)}; "
               f"rms pull {math.sqrt(np.mean(a ** 2)):.2f}")
    out.append("largest: " + "; ".join(f"{m} {e:g} MeV {o} {p:.2f}" for p, m, e, o in sorted(pulls, reverse=True)[:5]))

    spec = fb.load_spectrum(fb.DEFAULT_SPECTRUM)
    out.append("\nBIB energy-weighted ratio to FLUKA: CaptureIsoSelectXS / PR #119")
    for mat in ("W", "BPE"):
        g = data.grid(mat)
        w = fb.weights(g, spec, True)
        w = w / w.sum()
        cells = []
        for o, _ in pf.OBS:
            v = []
            for arm in (OLD, NEW):
                pts = {p[0]: p[1] for p in pf.ratio_points(data, arm, mat, o)}
                v.append(np.sum(w * np.array([pts[e] for e in g])) if len(pts) == len(g) else float("nan"))
            cells.append(f"{o} {v[0]:.3f}/{v[1]:.3f}")
        out.append(f"  {mat}: " + ", ".join(cells))
    text = "\n".join(out)
    print(text)
    dst = aw.RESULTS / "v114p" / "compare_v114u.txt"
    dst.write_text(text + "\n")
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
