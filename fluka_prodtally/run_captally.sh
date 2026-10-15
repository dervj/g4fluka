#!/bin/bash
# Standalone-FLUKA neutron-capture energetics tally (Phase 1 W energy-deposition
# check): captures, and gamma energy released per capture at creation.
# Plain PRECISIO deck (no PHYSICS cards), as in the Phase 0 FLUKA reference.
# Usage: run_captally.sh <material TUNGSTEN|BPE> <E_MeV> <primaries> <seed> <outdir>
# Build once: cd build_cap && fff mgdraw.f && fff captally.f && lfluka -m fluka -o flukacap mgdraw.o captally.o
set -euo pipefail
MAT=$1 E=$2 N=$3 SEED=$4 D=$5
HERE=$(cd "$(dirname "$0")" && pwd)
export FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2
T=/scratch/jdervan/flukastudy/fluka_reference/input/slab_neutron.inp.template
THICK=$([[ $MAT == TUNGSTEN ]] && echo 50 || echo 10.5)
EGEV=$(python3 -c "print($E/1000)")
mkdir -p "$D"
sed -e "s/@THICK@/$THICK/g" -e "s/@BEAM_E@/$(printf '%10s' -$EGEV)/" -e "s/@MATERIAL@/$(printf '%10s' $MAT)/" \
    -e "s/@NPRIMARY@/$(printf '%10s' $N)/" $T \
 | sed "s/^START /USERDUMP         100        49         7         1                   \nRANDOMIZ         1.0 $(printf '%9s' $SEED)\nSTART /" > "$D/p.inp"
cd "$D" && FLUKAPATH="$D" CAPTALLY_PREFIX="$D/cap" "$FLUKA_DIR/bin/rfluka" -e "$HERE/build_cap/flukacap" -M 1 p.inp > rf.out 2>&1
cat "$D/cap.dat"
