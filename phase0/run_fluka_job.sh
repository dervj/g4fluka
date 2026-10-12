#!/usr/bin/env bash
# run_fluka_job.sh -- Phase 0 HTCondor worker wrapper for one standalone
# FLUKA job (one seed, one cycle).
#
# Usage: run_fluka_job.sh <tag> <material TUNGSTEN|BPE> <energy_GeV> \
#                         <nprimaries> <seed> <physopt none|coal|heavy|both> \
#                         <exe fluka|flukadpm>
#
# Inputs transferred by the submit file: fluka_runtime_*_full.tar.gz and
# the fluka_reference scripts/ + input/ directories (template + run_case.sh,
# so the deck is rendered exactly as on the AP). Output: out_<tag>.tar.gz
# with the rendered .inp, .out/.err and every fort.* scoring file, ready to
# be merged across seeds with fluka_reference/scripts/postprocess.py.
set -euo pipefail

TAG=$1 MAT=$2 E_GEV=$3 NPRIM=$4 SEED=$5 PHYSOPT=$6 EXE=$7

tar xzf fluka_runtime_*_full.tar.gz
export FLUKA_DIR="$PWD/fluka"
export LD_LIBRARY_PATH="$FLUKA_DIR/rtlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
chmod +x scripts/*.sh "$FLUKA_DIR"/bin/*

/usr/bin/time -v scripts/run_case.sh -m "$MAT" -e "$E_GEV" -t "$TAG" -n "$NPRIM" -c 1 \
    -o "$PWD/runs" -p "$PHYSOPT" -s "$SEED" -x "$EXE" > run_case.log 2> time.txt \
  || { tail -50 run_case.log; cat time.txt; exit 3; }

RUN="runs/$TAG"
# rfluka exits 0 even when FLUKA aborts; require the scoring output.
nfort=$(ls "$RUN"/"${TAG}"001_fort.* 2>/dev/null | wc -l)
[[ $nfort -ge 8 ]] || { echo "only $nfort fort files -- FLUKA failed" >&2; tail -30 "$RUN"/*.err; exit 4; }

{
  echo "tag=$TAG material=$MAT energy_GeV=$E_GEV nprimaries=$NPRIM seed=$SEED physics=$PHYSOPT exe=$EXE"
  echo "fluka_version=$(awk '/^Version:/{print $2}' "$FLUKA_DIR/Version.tag") fluka_md5=$(md5sum "$FLUKA_DIR/bin/$EXE" | cut -d' ' -f1)"
  echo "fluka_reference_commit=${FLUKAREF_COMMIT:-unknown}"
  echo "host=$(hostname) date=$(date -Is)"
  grep -E "User time|System time|Elapsed|Maximum resident" time.txt
} > "$RUN/provenance.txt"
cp run_case.log time.txt "$RUN/"

tar czf "out_${TAG}.tar.gz" -C runs "$TAG"
rm -rf fluka runs
