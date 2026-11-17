#!/usr/bin/env python3
"""
compare_pnfluka.py -- FLUKA photonuclear everywhere (user, 2026-11-16).
The unified neutron grid with gamma photonNuclear swapped to the FLUKA
interface (v114f, allhad_c0h0_v114f) against the same grid without the swap
(v114p, allhad_c0h0_v114p), and the FLUKA neutron reference with the MAIA
photonuclear cards in all materials (flukapn_ref, fluka_pn) against the one
whose bare PHOTONUC 1 reaches HYDROGEN only (wave2+wave2_ext, fluka_none).
Register G8 predicts no visible change: photonuclear neutrons are <= 0.07% of
the neutrons leaving the slab in neutron beams.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 compare_pnfluka.py

Sections (stdout and results/v114f/compare_pnfluka.txt):
  A  unified with vs without the photonuclear swap, Geant4/Geant4
  B  FLUKA reference with vs without photonuclear, FLUKA/FLUKA
  C  ratio to FLUKA, new pair (v114f / flukapn_ref) vs old pair
     (v114p / wave2+wave2_ext), and the BIB energy-weighted ratios
Pulls as compare_baseline.py (independent samples, standard errors of the
mean over seeds or cycles).
"""
import math
import os
import sys

import numpy as np

import analyze_wave2 as aw
import compare_baseline as cb
import fold_bib as fb
import paper_figures as pf

OLD_G4, NEW_G4 = ("v114p", "allhad_c0h0_v114p"), ("v114f", "allhad_c0h0_v114f")
OLD_FL, NEW_FL = ("wave2+wave2_ext", "fluka_none"), ("flukapn_ref", "fluka_pn")


def ratio_pts(data, arm, ref, mat, o):
    out = {}
    for e in data.grid(mat):
        num, den = data.get(arm, mat, e), data.get(ref, mat, e)
        if num and den:
            r, err = aw.ratio(aw.mean_err([s[o] for s, _ in num]), aw.mean_err([s[o] for s, _ in den]))
            if math.isfinite(r):
                out[e] = (r, err if math.isfinite(err) else 0.0)
    return out


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    data = pf.Data([OLD_FL, NEW_FL, OLD_G4, NEW_G4])
    out = cb.g4_vs_g4(data, NEW_G4, OLD_G4, "swap", "noswap",
                      "A  unified with FLUKA photonuclear (v114f) vs without (v114p)")
    out += [""] + cb.g4_vs_g4(data, NEW_FL, OLD_FL, "pn", "nopn",
                              "B  FLUKA with photonuclear everywhere (flukapn_ref fluka_pn) vs "
                              "without (wave2+wave2_ext fluka_none)")
    out += ["", "C  ratio to FLUKA: new pair (v114f / flukapn_ref) vs old pair (v114p / wave2+wave2_ext)",
            f"{'point':>13s} {'observable':13s} {'new':>18s} {'old':>18s}"]
    for mat in ("W", "BPE"):
        for o, _ in pf.OBS:
            new, old = ratio_pts(data, NEW_G4, NEW_FL, mat, o), ratio_pts(data, OLD_G4, OLD_FL, mat, o)
            for e in data.grid(mat):
                if e in new or e in old:
                    c = [f"{d[e][0]:9.4f}+-{d[e][1]:<7.4f}" if e in d else f"{'-':>18s}" for d in (new, old)]
                    out.append(f"{mat + ' ' + format(e, 'g') + ' MeV':>13s} {o:13s} " + " ".join(c))
    spec = fb.load_spectrum(fb.DEFAULT_SPECTRUM)
    out.append("\nBIB energy-weighted ratio to FLUKA: new pair / old pair")
    for mat in ("W", "BPE"):
        g = data.grid(mat)
        w = fb.weights(g, spec, True)
        w = w / w.sum()
        cells = []
        for o, _ in pf.OBS:
            v = []
            for arm, ref in ((NEW_G4, NEW_FL), (OLD_G4, OLD_FL)):
                d = ratio_pts(data, arm, ref, mat, o)
                v.append(np.sum(w * np.array([d[e][0] for e in g])) if len(d) == len(g) else float("nan"))
            cells.append(f"{o} {v[0]:.3f}/{v[1]:.3f}")
        out.append(f"  {mat}: " + ", ".join(cells))
    text = "\n".join(out)
    print(text)
    dst = aw.RESULTS / "v114f" / "compare_pnfluka.txt"
    dst.write_text(text + "\n")
    print(f"wrote {dst}")


if __name__ == "__main__":
    main()
