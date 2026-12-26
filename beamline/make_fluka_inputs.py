#!/usr/bin/env python3
"""make_fluka_inputs.py <lattice_v_0p8_EU_BIB_.inp>

Rebuilds the FLUKA inputs of the beamline studies from Daniele Calzolari's
production input (mucoll-mdi-simulation-lattice-0.8, fluka_inputs/). That
package is not public, so neither its input nor these copies of it are in
this repo; only the edits are:

  fluka_bib_timing/bibtime.inp : START 25 (timing runs)
  fluka_src_ref/bibsrc.inp     : source-only reference: USRDUMP off, SOURCE
                                 WHAT(1,2)=1, e+-/gamma stopped at creation
                                 (10 TeV EMFCUT), START 2000
then runs yieldgap/make_inputs.py for list_sr{on,off}.inp and fh_sr{on,off}.inp.
"""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) != 2:
    sys.exit(__doc__)
src = open(sys.argv[1]).read().split("\n")


def edit(lines, rules):
    out, hits = [], {k: 0 for k in rules}
    for l in lines:
        for key, new in rules.items():
            if key(l):
                hits[key] += 1
                out += new
                break
        else:
            out.append(l)
    assert all(n == 1 for n in hits.values()), "input does not match the expected cards"
    return "\n".join(out)


is_start = lambda l: l.startswith("START ")
timing = edit(src, {is_start: ["START          25.0"]})
srcref = edit(src, {
    lambda l: l == "#define USRDUMP ": ["!#define USRDUMP"],
    lambda l: l.startswith("SOURCE ") and l.endswith("TRAJb"):
        ["SOURCE           1.0       1.0                         25E-6     25E-6TRAJb"],
    is_start: ["* source-only reference: e+-/gamma stop at creation (10 TeV thresholds)",
               "EMFCUT       -10000.    10000.                      @LASTREG",
               "EMFCUT       -10000.    10000.        1.  BLCKHOLE  @LASTMAT          PROD-CUT",
               "START        2000."],
})
for rel, text in (("fluka_bib_timing/bibtime.inp", timing), ("fluka_src_ref/bibsrc.inp", srcref)):
    open(os.path.join(here, rel), "w").write(text)
    print(rel)
subprocess.run([sys.executable, os.path.join(here, "yieldgap/make_inputs.py")], check=True)
