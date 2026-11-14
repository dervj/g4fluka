#!/usr/bin/env bash
# run_fluka_job.sh -- Phase 0 HTCondor worker wrapper for one standalone
# FLUKA job: <ncycles> chained cycles from one starting seed, FLUKA's own
# convention (rfluka carries the RNG state from cycle to cycle, so cycles
# are independent and their spread gives the statistical error).
#
# Usage: run_fluka_job.sh <tag> <material TUNGSTEN|BPE> <energy_GeV> \
#                         <nprimaries_per_cycle> <ncycles> <seed> \
#                         <physopt none|coal|heavy|both|eloff> <exe fluka|flukadpm|flukapn>
#                         [beam particle] [photonuc 0|1]
#
# physopt may carry '+'-joined extras (R4 thin-W elastic angular test,
# W_ELASTIC.md): thin = 2 mm slab (run_case.sh -T 0.2, TUNGSTEN only),
# yfwd = YldNFwd USRYIELD tally (-Y, unit 42); e.g. eloff+thin+yfwd.
#
# Photonuclear study (phase0/PHOTONUCLEAR_HANDOFF.md): exe=flukapn is the
# fluka_reference/user/photonuc build (vertex / leakage / track-length
# tallies), transferred as flukapn_<md5> and run with USERDUMP (-U);
# photonuc=1 renders the MAIA PHOTONUC/ELECTNUC/MUMUPAIR cards (-P).
#
# Inputs transferred by the submit file: fluka_runtime_*_full.tar.gz and
# the fluka_reference scripts/ + input/ directories (template + run_case.sh,
# so the deck is rendered exactly as on the AP). Output: out_<tag>.tar.gz
# with the rendered .inp, .out/.err and every fort.* scoring file, ready to
# be merged across cycles with fluka_reference/scripts/postprocess.py.
set -euo pipefail

TAG=$1 MAT=$2 E_GEV=$3 NPRIM=$4 NCYC=$5 SEED=$6 PHYSOPT=$7 EXE=$8
BEAMPART=${9:-NEUTRON} PNUC=${10:-0}

# Exit 99 = worker/site problem: the submit file retries on another machine.
site_fail() { echo "$1" | tee site_fail.txt >&2; tar czf "out_${TAG}.tar.gz" site_fail.txt; exit 99; }
tar xzf fluka_runtime_*_full.tar.gz || site_fail "cannot unpack FLUKA runtime on $(hostname)"
export FLUKA_DIR="$PWD/fluka"
export LD_LIBRARY_PATH="$FLUKA_DIR/rtlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
chmod +x scripts/*.sh "$FLUKA_DIR"/bin/*

EXTRA=(-b "$BEAMPART")
IFS=+ read -r -a POPTS <<< "$PHYSOPT"
PHYSOPT=${POPTS[0]} THIN=0 YFWD=0
for o in "${POPTS[@]:1}"; do
  case "$o" in
    thin) [[ "$MAT" == TUNGSTEN || "$MAT" == PB208 ]] || { echo "thin is TUNGSTEN or PB208 only" >&2; exit 2; }; THIN=1; EXTRA+=(-T 0.2) ;;
    yfwd) YFWD=1; EXTRA+=(-Y) ;;
    *) echo "unknown physopt extra $o" >&2; exit 2 ;;
  esac
done
[[ "$PNUC" == 1 ]] && EXTRA+=(-P)
EXE_ARG=$EXE EXE_FILE="$FLUKA_DIR/bin/$EXE"
if [[ "$EXE" == flukapn ]]; then
  # arrives as flukapn_<md5> (OSDF name); normalise it
  [[ -e flukapn ]] || mv flukapn_* flukapn
  chmod +x flukapn
  EXE_ARG="$PWD/flukapn" EXE_FILE="$PWD/flukapn"
  EXTRA+=(-U)
fi

RUN="runs/$TAG"
# Return logs even on failure (HTCondor otherwise holds the job with nothing).
fail() {
  echo "$1" >&2; mkdir -p "$RUN"; cp run_case.log time.txt "$RUN/" 2>/dev/null || true
  tar czf "out_${TAG}.tar.gz" -C runs "$TAG"; exit "$2"; }

# bash's time builtin: /usr/bin/time is missing on some OSPool workers.
TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
rc=0
{ time scripts/run_case.sh -m "$MAT" -e "$E_GEV" -t "$TAG" -n "$NPRIM" -c "$NCYC" \
    -o "$PWD/runs" -p "$PHYSOPT" -s "$SEED" -x "$EXE_ARG" "${EXTRA[@]}" > run_case.log 2>&1 ; } 2> time.txt || rc=$?
[[ $rc == 0 ]] || { tail -n 50 run_case.log || true; fail "run_case.sh exited $rc" 3; }

# rfluka exits 0 even when FLUKA aborts; require every cycle's scoring output.
for c in $(seq -f '%03g' 1 "$NCYC"); do
  nfort=$(ls "$RUN"/"${TAG}${c}"_fort.* 2>/dev/null | wc -l)
  [[ $nfort -ge 8 ]] || { tail -n 30 "$RUN"/*.err || true; fail "cycle $c: only $nfort fort files -- FLUKA failed" 4; }
  if [[ "$YFWD" == 1 ]]; then
    [[ -s "$RUN/${TAG}${c}_fort.42" ]] || fail "cycle $c: no fort.42 -- YldNFwd not written" 4
  fi
  if [[ "$EXE" == flukapn ]]; then
    [[ -s "$RUN/${TAG}${c}_pn_vertex.csv" ]] || fail "cycle $c: no pn_vertex.csv -- tally not written" 4
  fi
done
# Prove the physics from the output: beam particle, and (photonuc=1)
# photonuclear active in the slab's own material, not just HYDROGEN.
OUT1="$RUN/${TAG}001.out"
grep -a -q "Next control card \*\*\*\*\*   BEAM .*$BEAMPART" "$OUT1" || fail "beam particle check failed" 4
if [[ "$PHYSOPT" == eloff ]]; then
  grep -a -q "Threshold kinetic energy for elastic   interactions: 2.000E+00GeV" "$OUT1" \
    || fail "eloff (THRESHOLd) check failed" 4
fi
want_thick=$([[ "$THIN" == 1 ]] && echo 0.2 || { [[ "$MAT" == TUNGSTEN ]] && echo 50 || echo 10.5; })
if [[ "$MAT" == PB208 ]]; then
  grep -a -q -E '^ +[0-9]+ SLABREG +[0-9]+ +PB208 ' "$OUT1" || fail "PB208 slab material check failed" 4
fi
grep -q "^#define THICK $want_thick\$" "$RUN/$TAG.inp" || fail "thickness check failed (want $want_thick cm)" 4
if [[ "$YFWD" == 1 ]]; then
  grep -a -q '"YldNFwd   " , generalized particle n.    8' "$OUT1" || fail "yfwd (USRYIELD) check failed" 4
fi
if [[ "$PNUC" == 1 ]]; then
  # region table row: "<n> SLABREG <emf#> <name> <fluka material#> <name>"
  slabmat=$(grep -a -m1 -E '^ +[0-9]+ SLABREG +[0-9]+ ' "$OUT1" | awk '{print $5}')
  grep -a -q "Gamma Photo-nuclear int. activated for media # *$slabmat " "$OUT1" \
    || fail "photonuclear not active for slab material #$slabmat" 4
fi

{
  echo "tag=$TAG material=$MAT energy_GeV=$E_GEV nprimaries_per_cycle=$NPRIM cycles=$NCYC seed=$SEED physics=$PHYSOPT thin=$THIN yfwd=$YFWD exe=$EXE beam=$BEAMPART photonuc=$PNUC"
  echo "fluka_version=$(awk '/^Version:/{print $2}' "$FLUKA_DIR/Version.tag") fluka_md5=$(md5sum "$EXE_FILE" | cut -d' ' -f1)"
  echo "fluka_reference_commit=${FLUKAREF_COMMIT:-unknown}"
  echo "host=$(hostname) date=$(date -Is)"
  cat time.txt
} > "$RUN/provenance.txt"
cp run_case.log time.txt "$RUN/"

tar czf "out_${TAG}.tar.gz" -C runs "$TAG"
rm -rf fluka runs fluka_runtime_*.tar.gz flukapn
