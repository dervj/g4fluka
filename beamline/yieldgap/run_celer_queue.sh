#!/usr/bin/env bash
# run_celer_queue.sh <queue file> [max=4] -- runs each line of the queue file
#   "<arm> <primaries csv> <offset> <n> [G4BIN=<binary>] [extra env...]"  as
#   run_g4.sh full 1 <offset> <n> full_<arm>_o<offset>_n<n> <primaries> ...
# launching a job only while fewer than <max> g4fluka processes run on the node
# (counts jobs from anywhere, for the local 4-core cap). Arms whose name contains
# "celer" run with Celeritas on (CELER_DISABLE=0). Matched config: SR on,
# STUCKKILL=15 (run_g4.sh). Done jobs (RunTiming present) are skipped.
# CELERITAS_BIB_LOG.md Q30+.
set -uo pipefail
here=$(dirname "$(readlink -f "$0")")
q=$1 max=${2:-4}
run_one() {
  local arm=$1 prim=$2 off=$3 n=$4; shift 4
  local bin=${G4BIN:-} extra=()
  for t in "$@"; do case $t in G4BIN=*) bin=${t#G4BIN=};; *) extra+=("$t");; esac; done
  local cel=""; case $arm in *celer*) cel="CELER_DISABLE=0";; esac
  local tag=${arm}_o${off}_n${n}
  if G4BIN=$bin bash "$here/run_g4.sh" full 1 "$off" "$n" "full_$tag" "$prim" G4FLUKA_BEAMLINE_STUCKKILL=15 $cel "${extra[@]}" > /dev/null 2>&1; then
    echo "done $tag: $(grep -E '^[0-9]' "$here/runs/full_$tag/RunTiming_BIB_mu+.csv" | cut -d, -f1-3)"
  else
    echo "FAILED $tag"
  fi
}
grep -v '^#' "$q" | grep -v '^\s*$' | while read -r line; do
  set -- $line
  [ -s "$here/runs/full_${1}_o${3}_n${4}/RunTiming_BIB_mu+.csv" ] && { echo "skip ${1}_o${3}_n${4} (done)"; continue; }
  while [ "$(pgrep -xc g4fluka)" -ge "$max" ]; do sleep 20; done
  echo "start ${1}_o${3}_n${4} $(date +%T)"
  run_one $line &
  sleep 45   # let g4fluka start before counting again
done
wait
