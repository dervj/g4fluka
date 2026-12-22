#!/usr/bin/env bash
# run_one.sh <seed> [ndecays=25] -- FLUKA BIB CPU time per decay with Daniele's production
# input (lattice_v_0p8_EU_BIB_.inp, mu+, PHYSICS_DECAY: 100 keV e+-/gamma cuts, PHOTONUC
# incl. ELECTNUC/MUMUPAIR, fields, no time cut). Only changes: START, RANDOMIZ seed, and
# MGDRAW dumping DET_LAT entries (production MGDRAW targets the absent DET_BH).
# Compare with Geant4+interface budget runs (../runs/budget, CELERITAS_BIB_LOG.md Q21).
set -euo pipefail
seed=$1 n=${2:-25}
here=$(dirname "$(readlink -f "$0")")
d=$here/runs/s${seed}_n${n}
mkdir -p "$d" && cd "$d"
ln -sf "$here/TRAJb.dat" .
sed -e "s/^START .*/START     $(printf '%10.1f' "$n")/" \
    -e "s/^RANDOMIZ .*/RANDOMIZ         1.0$(printf '%10.1f' $((1000 + seed)))/" \
    "$here/bibtime.inp" > bib.inp
grep -E "^(START|RANDOMIZ)" bib.inp
export PATH=/scratch/jdervan/flukastudy/fluka4-5.2/bin:$PATH
{ time rfluka -e "$here/fluka_bibtime.x" -N0 -M1 bib > rfluka.log 2>&1; } 2> time.txt
grep -E "Total time used for initialization|Total CPU time used to follow|Average CPU time used to follow" bib001.out | sed "s/^/s$seed: /"
