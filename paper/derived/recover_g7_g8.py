#!/usr/bin/env python3
"""
recover_g7_g8.py -- read-only recovery of two memory-only methods numbers
(paper/DECISIONS.md D12), from the unified neutron-beam campaign v114p
(10 seeds per point, already-extracted outputs; nothing is written under phase0/).

G7  Exit-spectrum cut at 0.5 GeV: neutrons leaving the downstream face above
    the cut, per primary and as a share of all downstream-leaving neutrons
    (LeakNeut_*.csv: neutron counts per face, 1e-14..10 GeV). Geant4 arm only:
    the FLUKA reference does not score above 0.5 GeV.
G8  Photonuclear in neutron beams: Geant4's photonuclear neutrons per primary
    (PNVertex_*.csv class 0 = gamma photonNuclear) against all neutrons leaving
    the slab per primary (LeakNeut, all faces). The FLUKA reference has
    photonuclear off in the slabs (bare PHOTONUC 1 -> HYDROGEN only), so this
    bounds that mismatch.

Per point: mean over seeds +- standard error. Output: g7_g8_recovered.{csv,txt}.

    python3 recover_g7_g8.py
"""
import csv
import math
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CAMP = HERE.parent.parent / "phase0" / "results" / "v114p"
CUT_GEV = 0.5
TAG = re.compile(r"^g4_allhad_c0h0_v114p_(W|BPE)_([\d.]+)MeV_s(\d\d)$")


def load(path):
    with open(path) as f:
        ev = float(next(f).split()[-1])          # "# events N"
    return ev, np.loadtxt(path, delimiter=",", comments="#")


def one(ex, stem):
    hits = sorted(ex.rglob(f"{stem}_*.csv"))
    if len(hits) != 1:
        raise FileNotFoundError(f"{ex}: {len(hits)} {stem} files")
    return hits[0]


def mean_err(xs):
    xs = np.asarray(xs, float)
    return xs.mean(), (xs.std(ddof=1) / math.sqrt(len(xs)) if len(xs) > 1 else math.nan)


def main():
    per = {}
    edge_used = None
    for jd in sorted(CAMP.iterdir()):
        m = TAG.match(jd.name)
        if not m or not (jd / "extract").is_dir():
            continue
        mat, e = m[1], float(m[2])
        ex = jd / "extract"
        ev, leak = load(one(ex, "LeakNeut"))
        evp, pn = load(one(ex, "PNVertex"))
        assert ev == evp
        face, lo, hi, n = leak.T
        # split at the bin edge closest to the cut (edges are log-spaced; report the one used)
        edges = np.unique(lo)
        cut = edges[edges > CUT_GEV].min()        # first edge above the cut
        cut_lo = edges[edges <= CUT_GEV].max()    # last edge at or below it
        edge_used = (cut_lo, cut)
        down = face == 1
        above = n[down & (lo >= cut)].sum() / ev
        above_lo = n[down & (lo >= cut_lo)].sum() / ev
        total_down = n[down].sum() / ev
        leak_all = n.sum() / ev
        pn_g = pn[pn[:, 0] == 0]
        pn_int = pn_g[:, 3].sum() / ev
        pn_neut = pn_g[:, 4].sum() / ev
        per.setdefault((mat, e), []).append(dict(
            down_above=above, down_below=total_down - above, down_frac_above=above / total_down if total_down else math.nan,
            down_frac_above_lo=above_lo / total_down if total_down else math.nan,
            above_over_below=above / (total_down - above) if total_down > above else math.nan,
            leak_all=leak_all, pn_int=pn_int, pn_neut=pn_neut, pn_neut_over_leak=pn_neut / leak_all))

    keys = ["down_above", "down_below", "down_frac_above", "down_frac_above_lo", "above_over_below",
            "leak_all", "pn_int", "pn_neut", "pn_neut_over_leak"]
    rows = []
    for (mat, e), samples in sorted(per.items(), key=lambda kv: (kv[0][0] != "W", kv[0][1])):
        row = dict(material=mat, energy_MeV=e, n_seeds=len(samples))
        for k in keys:
            row[k], row[k + "_err"] = mean_err([s[k] for s in samples])
        rows.append(row)
    with open(HERE / "g7_g8_recovered.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    def f(r, k, p=4):
        return f"{r[k]:.{p}g} ± {r[k + '_err']:.2g}"
    out = ["G7/G8 recovery from v114p (Geant4 + interface, unified configuration), per primary.",
           f"LeakNeut has no edge at {CUT_GEV} GeV: 'above cut' counts E >= {edge_used[1]:.6g} GeV; the share is also",
           f"given above {edge_used[0]:.6g} GeV, so the true share above {CUT_GEV} GeV lies between the two.", "",
           "G7: neutrons leaving the downstream face",
           f"{'point':>14} {'above cut':>20} {'below cut':>20} {'share above':>22} {'above/below':>20}"]
    for r in rows:
        out.append(f"{r['material']:>4} {r['energy_MeV']:>6g} MeV {f(r,'down_above'):>20} {f(r,'down_below'):>20} "
                   f"{f(r,'down_frac_above'):>22} {f(r,'down_frac_above_lo'):>24} {f(r,'above_over_below'):>20}")
    out += ["", "G8: Geant4 gamma photonuclear in neutron beams",
            f"{'point':>14} {'PN interactions':>20} {'PN neutrons':>20} {'leaking n (all faces)':>22} {'PN n / leaking n':>20}"]
    for r in rows:
        out.append(f"{r['material']:>4} {r['energy_MeV']:>6g} MeV {f(r,'pn_int'):>20} {f(r,'pn_neut'):>20} "
                   f"{f(r,'leak_all'):>22} {f(r,'pn_neut_over_leak'):>20}")
    (HERE / "g7_g8_recovered.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
