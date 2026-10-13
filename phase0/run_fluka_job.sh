#!/usr/bin/env bash
# run_fluka_job.sh -- Phase 0 HTCondor worker wrapper for one standalone
# FLUKA job: <ncycles> chained cycles from one starting seed, FLUKA's own
# convention (rfluka carries the RNG state from cycle to cycle, so cycles
# are independent and their spread gives the statistical error).
#
# Usage: run_fluka_job.sh <tag> <material TUNGSTEN|BPE> <energy_GeV> \
#                         <nprimaries_per_cycle> <ncycles> <seed> \
#                         <physopt none|coal|heavy|both> <exe fluka|flukadpm>
#
# Inputs transferred by the submit file: fluka_runtime_*_full.tar.gz and
# the fluka_reference scripts/ + input/ directories (template + run_case.sh,
# so the deck is rendered exactly as on the AP). Output: out_<tag>.tar.gz
# with the rendered .inp, .out/.err and every fort.* scoring file, ready to
# be merged across cycles with fluka_reference/scripts/postprocess.py.
set -euo pipefail

TAG=$1 MAT=$2 E_GEV=$3 NPRIM=$4 NCYC=$5 SEED=$6 PHYSOPT=$7 EXE=$8

# Exit 99 = worker/site problem: the submit file retries on another machine.
site_fail() { echo "$1" | tee site_fail.txt >&2; tar czf "out_${TAG}.tar.gz" site_fail.txt; exit 99; }
tar xzf fluka_runtime_*_full.tar.gz || site_fail "cannot unpack FLUKA runtime on $(hostname)"
export FLUKA_DIR="$PWD/fluka"
export LD_LIBRARY_PATH="$FLUKA_DIR/rtlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
chmod +x scripts/*.sh "$FLUKA_DIR"/bin/*

RUN="runs/$TAG"
# Return logs even on failure (HTCondor otherwise holds the job with nothing).
fail() {
  echo "$1" >&2; mkdir -p "$RUN"; cp run_case.log time.txt "$RUN/" 2>/dev/null || true
  tar czf "out_${TAG}.tar.gz" -C runs "$TAG"; exit "$2"; }

# bash's time builtin: /usr/bin/time is missing on some OSPool workers.
TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
rc=0
{ time scripts/run_case.sh -m "$MAT" -e "$E_GEV" -t "$TAG" -n "$NPRIM" -c "$NCYC" \
    -o "$PWD/runs" -p "$PHYSOPT" -s "$SEED" -x "$EXE" > run_case.log 2>&1 ; } 2> time.txt || rc=$?
[[ $rc == 0 ]] || { tail -50 run_case.log; fail "run_case.sh exited $rc" 3; }

# rfluka exits 0 even when FLUKA aborts; require every cycle's scoring output.
for c in $(seq -f '%03g' 1 "$NCYC"); do
  nfort=$(ls "$RUN"/"${TAG}${c}"_fort.* 2>/dev/null | wc -l)
  [[ $nfort -ge 8 ]] || { tail -30 "$RUN"/*.err; fail "cycle $c: only $nfort fort files -- FLUKA failed" 4; }
done

{
  echo "tag=$TAG material=$MAT energy_GeV=$E_GEV nprimaries_per_cycle=$NPRIM cycles=$NCYC seed=$SEED physics=$PHYSOPT exe=$EXE"
  echo "fluka_version=$(awk '/^Version:/{print $2}' "$FLUKA_DIR/Version.tag") fluka_md5=$(md5sum "$FLUKA_DIR/bin/$EXE" | cut -d' ' -f1)"
  echo "fluka_reference_commit=${FLUKAREF_COMMIT:-unknown}"
  echo "host=$(hostname) date=$(date -Is)"
  cat time.txt
} > "$RUN/provenance.txt"
cp run_case.log time.txt "$RUN/"

tar czf "out_${TAG}.tar.gz" -C runs "$TAG"
rm -rf fluka runs fluka_runtime_*.tar.gz
