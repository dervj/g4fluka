#!/usr/bin/env bash
# run_bench_job.sh -- CPU-timing benchmark (phase0/CPU_TIMING_HANDOFF.md):
# every configuration for one grid point, back to back on ONE worker slot,
# so per-event costs are directly comparable.
#
# Usage: run_bench_job.sh <tag> <material W|BPE> <energy_MeV> <nevents> <nreps> <seed>
#
# Configurations (one run each per repetition; the order rotates with the
# repetition so slow drifts of the node don't bias one configuration):
#   native        lean G4, stock FTFP_BERT_HP
#   interface     lean G4, interface_allhad, coalescence/heavy-frag off
#   fluka         standalone FLUKA, plain PRECISIO, `fluka` executable
#   native_tb     native    + G4FLUKA_TIMEBREAKDOWN=1 (per-particle split)
#   interface_tb  interface + G4FLUKA_TIMEBREAKDOWN=1
# The *_tb runs give the EM fraction; comparing them with the plain runs
# measures the instrumentation overhead.
#
# Inputs (submit file): g4fluka_lean_<md5> (build_lean, -DG4FLUKA_LEAN=ON,
# Release), fluka_runtime_*_full.tar.gz, fluka_reference scripts/ + input/.
# Output: out_<tag>.tar.gz with bench.csv (one row per run), host.txt,
# every RunTiming/TimeBreakdown CSV, and repetition-1 logs + scorer CSVs.
#
# G4 init = process CPU (user+sys) - event-loop CPU; FLUKA init and
# event-loop CPU are FLUKA's own .out figures.
set -euo pipefail

TAG=$1 MAT=$2 E_MEV=$3 NEV=$4 NREPS=$5 SEED=$6

site_fail() { echo "$1" | tee site_fail.txt >&2; tar czf "out_${TAG}.tar.gz" site_fail.txt; exit 99; }

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null 2>&1 || site_fail "cannot source Geant4 from CVMFS on $(hostname)"
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
tar xzf fluka_runtime_*_full.tar.gz || site_fail "cannot unpack FLUKA runtime on $(hostname)"
TOP=$PWD
export FLUKA_DIR="$TOP/fluka"
chmod +x scripts/*.sh "$FLUKA_DIR"/bin/*
# rfluka refuses to start unless `gfortran -dumpversion` matches the
# compiler FLUKA was built with, although the prebuilt executable never
# calls it (libgfortran ships in rtlib/). Workers without gfortran get a
# shim that answers only that query, with FLUKA's own compiler version.
GFORTRAN_SHIM=0
if ! command -v gfortran > /dev/null; then
  mkdir -p "$TOP/shim"
  printf '#!/bin/sh\n[ "$1" = -dumpversion ] && exec "%s/bin/fluka-config" --compver\nexit 1\n' "$FLUKA_DIR" \
    > "$TOP/shim/gfortran"
  chmod +x "$TOP/shim/gfortran"
  export PATH="$TOP/shim:$PATH"
  GFORTRAN_SHIM=1
fi
[[ -e g4fluka_lean ]] || mv g4fluka_lean_* g4fluka_lean
chmod +x g4fluka_lean
G4BIN="$TOP/g4fluka_lean"

case "$MAT" in
  W)   G4MAT=Tungsten; THICK="50 cm";   FMAT=TUNGSTEN ;;
  BPE) G4MAT=BPE;      THICK="10.5 cm"; FMAT=BPE ;;
  *) echo "unknown material $MAT" >&2; exit 2 ;;
esac
E_GEV=$(awk -v e="$E_MEV" 'BEGIN{printf "%g", e/1000}')

OUT="$TOP/bench"
mkdir -p "$OUT"
fail() { echo "$1" >&2; tar czf "$TOP/out_${TAG}.tar.gz" -C "$TOP" bench; exit "$2"; }

{
  echo "host=$(hostname) date=$(date -Is)"
  echo "cpu_model=$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2- | sed 's/^ *//')"
  echo "cpu_mhz=$(grep -m1 'cpu MHz' /proc/cpuinfo | cut -d: -f2- | sed 's/^ *//')"
  echo "cache=$(grep -m1 'cache size' /proc/cpuinfo | cut -d: -f2- | sed 's/^ *//')"
  echo "nproc_visible=$(nproc) nproc_node=$(grep -c ^processor /proc/cpuinfo)"
  echo "cgroup_cpu_max=$(cat /sys/fs/cgroup/cpu.max 2>/dev/null || echo n/a)"
  echo "mem_total=$(awk '/MemTotal/{print $2" "$3}' /proc/meminfo)"
  echo "loadavg_start=$(cut -d' ' -f1-3 /proc/loadavg)"
  echo "gfortran_shim=$GFORTRAN_SHIM"
  echo "glidein_site=${GLIDEIN_Site:-${OSG_SITE_NAME:-unknown}}"
  echo "g4fluka_commit=${G4FLUKA_COMMIT:-unknown} fluka_reference_commit=${FLUKAREF_COMMIT:-unknown}"
  echo "g4_binary_md5=$(md5sum "$G4BIN" | cut -d' ' -f1)"
  echo "fluka_version=$(awk '/^Version:/{print $2}' "$FLUKA_DIR/Version.tag") fluka_md5=$(md5sum "$FLUKA_DIR/bin/fluka" | cut -d' ' -f1)"
  echo "tag=$TAG material=$MAT energy_MeV=$E_MEV nevents=$NEV nreps=$NREPS seed=$SEED"
} > "$OUT/host.txt"

echo "rep,config,nevents,init_s,loop_cpu_s,loop_wall_s,warm_nevents,warm_cpu_s,warm_wall_s,proc_user_s,proc_sys_s,proc_wall_s,load1_before,load1_after" \
  > "$OUT/bench.csv"

TIMEFORMAT=$'%R %U %S'
load1() { cut -d' ' -f1 /proc/loadavg; }

# run_g4 <config> <rep>
run_g4() {
  local cfg=$1 rep=$2 dir="$OUT/$1_r$2" mode=native tb=0
  [[ $cfg == interface* ]] && mode=interface_allhad
  [[ $cfg == *_tb ]] && tb=1
  mkdir -p "$dir"
  cat > "$dir/run.mac" <<EOF
/control/verbose 2
/det/setMaterial $G4MAT
/det/setThickness $THICK
/random/setSeeds $((SEED + rep)) $((SEED + 1000 + rep))
/run/initialize
/beam/particle neutron
/beam/energy $E_MEV MeV
/run/beamOn $NEV
EOF
  local lb la t rc=0
  lb=$(load1)
  t=$( cd "$dir" && (
      if [[ $mode == native ]]; then
        unset G4FLUKA_PHYSLIST
      else
        export PATH="$FLUKA_DIR/bin:$PATH" FLUKA_PATH="$FLUKA_DIR" FLUKADATA="$FLUKA_DIR/data"
        export G4FLUKA_PHYSLIST=$mode G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0
      fi
      if [[ $tb == 1 ]]; then export G4FLUKA_TIMEBREAKDOWN=1; else unset G4FLUKA_TIMEBREAKDOWN; fi
      { time "$G4BIN" run.mac > g4.log 2> g4.err ; } 2>&1 ) ) || rc=$?
  la=$(load1)
  [[ $rc == 0 ]] || { tail -n 30 "$dir/g4.log" "$dir/g4.err" || true; fail "$cfg rep $rep: g4fluka exited $rc" 3; }

  # Prove the physics configuration from the log (as run_g4_job.sh does):
  # the interface build silently falls back to FTFP_BERT_HP if misconfigured.
  local log="$dir/g4.log"
  if [[ $mode == native ]]; then
    grep -q "running STOCK FTFP_BERT_HP" "$log" || fail "$cfg rep $rep: native check failed" 4
  else
    grep -q "FLUKA coalescence OFF, heavy-fragment evaporation OFF" "$log" || fail "$cfg rep $rep: interface flag check failed" 4
    grep -q "FLUKA inelastic swapped in for" "$log" || fail "$cfg rep $rep: allhad check failed" 4
  fi
  if [[ $tb == 1 ]]; then
    ls "$dir"/TimeBreakdown_*.csv > /dev/null 2>&1 || fail "$cfg rep $rep: no TimeBreakdown CSV" 4
  else
    ! ls "$dir"/TimeBreakdown_*.csv > /dev/null 2>&1 || fail "$cfg rep $rep: breakdown unexpectedly on" 4
  fi

  local tl; tl=$(grep "^\[timing\] event_loop" "$log") || fail "$cfg rep $rep: no [timing] line" 4
  kv() { sed -E "s/.* $1=([^ ]+).*/\1/" <<< "$tl"; }
  local wall user sys; read -r wall user sys <<< "$t"
  local init; init=$(awk -v u="$user" -v s="$sys" -v c="$(kv cpu_s)" 'BEGIN{printf "%.4f", u+s-c}')
  echo "$rep,$cfg,$(kv nevents),$init,$(kv cpu_s),$(kv wall_s),$(kv warm_nevents),$(kv warm_cpu_s),$(kv warm_wall_s),$user,$sys,$wall,$lb,$la" \
    >> "$OUT/bench.csv"

  # keep timing CSVs always; logs and scorer CSVs only from repetition 1
  if [[ $rep != 1 ]]; then
    find "$dir" -type f ! -name 'RunTiming_*' ! -name 'TimeBreakdown_*' -delete
  else
    gzip -f "$dir/g4.log"
  fi
}

# run_fluka <rep>
run_fluka() {
  local rep=$1 ftag="fluka_r$1" lb la t rc=0
  lb=$(load1)
  t=$( { time LD_LIBRARY_PATH="$FLUKA_DIR/rtlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
          "$TOP/scripts/run_case.sh" -m "$FMAT" -e "$E_GEV" -t "$ftag" -n "$NEV" -c 1 \
          -o "$OUT" -p none -s "$((SEED + rep))" -x fluka > "$OUT/${ftag}_run_case.log" 2>&1 ; } 2>&1 ) || rc=$?
  la=$(load1)
  local dir="$OUT/$ftag" o="$OUT/$ftag/${ftag}001.out"
  [[ $rc == 0 ]] || { tail -n 30 "$OUT/${ftag}_run_case.log" || true; fail "fluka rep $rep: run_case.sh exited $rc" 3; }
  # rfluka exits 0 even when FLUKA aborts: require the scoring output
  local nfort; nfort=$(ls "$dir/${ftag}001_fort."* 2>/dev/null | wc -l)
  [[ $nfort -ge 8 ]] || fail "fluka rep $rep: only $nfort fort files -- FLUKA failed" 4
  grep -a -q "Next control card \*\*\*\*\*   BEAM .*NEUTRON" "$o" || fail "fluka rep $rep: beam check failed" 4

  local init loop nprim
  init=$(grep -a "Total time used for initialization:" "$o" | awk '{print $(NF-1)}')
  loop=$(grep -a "Total CPU time used to follow all primary particles:" "$o" | awk '{print $10}')
  nprim=$(grep -a -m1 -E "^ +Total number of primaries run: " "$o" | awk '{print $6}' || true)
  [[ -n $init && -n $loop ]] || fail "fluka rep $rep: cannot parse timing from .out" 4
  local wall user sys; read -r wall user sys <<< "$t"
  echo "$rep,fluka,${nprim:-$NEV},$init,$loop,,,,,$user,$sys,$wall,$lb,$la" >> "$OUT/bench.csv"

  find "$dir" -type f -name '*fort.*' -delete
  [[ $rep == 1 ]] || find "$dir" -type f ! -name '*.out' -delete
}

CONFIGS=(native interface fluka native_tb interface_tb)
for rep in $(seq 1 "$NREPS"); do
  n=${#CONFIGS[@]}
  for i in $(seq 0 $((n - 1))); do
    cfg=${CONFIGS[$(( (i + rep - 1) % n ))]}
    if [[ $cfg == fluka ]]; then run_fluka "$rep"; else run_g4 "$cfg" "$rep"; fi
  done
done
echo "loadavg_end=$(cut -d' ' -f1-3 /proc/loadavg)" >> "$OUT/host.txt"

tar czf "$TOP/out_${TAG}.tar.gz" -C "$TOP" bench
rm -rf "$TOP/fluka" "$TOP"/fluka_runtime_*.tar.gz "$OUT"
