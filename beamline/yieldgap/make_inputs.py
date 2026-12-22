#!/usr/bin/env python3
"""make_inputs.py -- FLUKA inputs for the BIB yield-gap study from fluka_bib_timing/bibtime.inp
(= Daniele's production input with START changed). Changes only:
  * SOURCE_DECAY cards -> 'SOURCE OFFSET' for source_list.f (WHAT(1) = lines to skip, set per run)
  * sroff : SYRASTEP WHAT(3) = -1 (SR disabled in all vacuum regions)
  * fh    : EMFCUT 10 TeV (e+- and gamma transport) in every region, then back to the production
            1e-4 GeV in the 84 vacuum regions (vacuum_regions.txt) -> e+-/gamma die on entering
            material; used with mgdraw_firsthit.f (single-particle SR test)."""
import os
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "../fluka_bib_timing/bibtime.inp")).read().split("\n")
vac = [l.split()[0] for l in open(os.path.join(here, "vacuum_regions.txt")) if not l.startswith("#")]
def card(kw, w=(), sdum=""):
    w = list(w) + [""] * (6 - len(w))
    return f"{kw:<10s}" + "".join(f"{x:>10s}" for x in w) + sdum
def build(sr_on, fh):
    out = []; nsrc = nsyr = 0
    for i, l in enumerate(src):
        if l.startswith("SOURCE ") and ("TRAJb" in l or (l.rstrip().endswith("&") and "1E-3" in l and "TRAJh" not in src[i-1])):
            if "TRAJb" in l: out.append(card("SOURCE", ["OFFSET"])); nsrc += 1
            continue
        if l.startswith("SYRASTEP        1E-4") and nsyr == 0:
            nsyr += 1
            out.append(l if sr_on else card("SYRASTEP", ["1E-4", "", "-1.0"]))
            if fh:
                out.append(card("EMFCUT", ["-1.0E+4", "1.0E+4", "", "OUTERr", "@LASTREG"]))
                out += [card("EMFCUT", ["-1E-4", "1E-4", "", r]) for r in vac]
            continue
        out.append(l)
    assert nsrc == 1 and nsyr == 1, (nsrc, nsyr)
    return "\n".join(out)
for sr in (True, False):
    for fh in (False, True):
        name = f"{'fh' if fh else 'list'}_{'sron' if sr else 'sroff'}.inp"
        open(os.path.join(here, name), "w").write(build(sr, fh))
        print(name)
