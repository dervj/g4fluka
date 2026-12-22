#!/usr/bin/env bash
# run_fluka.sh <mode list|fh|org> <sr sron|sroff> <offset> <n> <tag> [primaries=prim_hot.csv]
# FLUKA production BIB input (make_inputs.py variants) with source_list.f replaying the same
# primaries list as run_g4.sh, from data line <offset>. list: mgdraw_detlat.f (DET_LAT entries);
# fh: mgdraw_firsthit.f + EMFCUT kill in material. Template: ../fluka_bib_timing/run_one.sh.
set -euo pipefail
mode=$1 sr=$2 off=$3 n=$4 tag=$5 prim=${6:-prim_hot.csv}
here=$(dirname "$(readlink -f "$0")")
d=$here/runs/$tag; mkdir -p "$d" && cd "$d"
ln -sf "$here/../fluka_bib_timing/TRAJb.dat" .
ln -sf "$(readlink -f "$here/$prim")" primaries.csv
exe=$here/fluka_list.x; [ "$mode" = fh ] && exe=$here/fluka_list_fh.x
# org: list + DET_LAT_origin.txt (stuprf_origin.f + mgdraw_origin.f); no extra random numbers
inp=$mode; [ "$mode" = org ] && { exe=$here/fluka_list_org.x; inp=list; }
sed -e "s/^START .*/START     $(printf '%10.1f' "$n")/" \
    -e "s/^RANDOMIZ .*/RANDOMIZ         1.0$(printf '%10.1f' $((5000 + off)))/" \
    -e "s/^SOURCE        OFFSET/SOURCE    $(printf '%10.1f' "$off")/" \
    "$here/${inp}_${sr}.inp" > bib.inp
grep -E "^(START|RANDOMIZ|SOURCE|SYRASTEP)" bib.inp
export PATH=/scratch/jdervan/flukastudy/fluka4-5.2/bin:$PATH
{ time rfluka -e "$exe" -N0 -M1 bib > rfluka.log 2>&1; } 2> time.txt
grep -E "Total time used for initialization|Total CPU time used to follow|Average CPU time used to follow" bib001.out | sed "s/^/$tag: /"
