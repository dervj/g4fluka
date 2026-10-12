#!/bin/bash
# Standalone-FLUKA neutron-production tally on W50 (per neutron-inelastic collision, parent KE>=20 MeV).
# Usage: run_prodtally_W.sh <E_MeV> <njobs> <events_per_job>
set -e
E=$1; NJ=${2:-10}; NEV=${3:-20000}
HERE=$(cd "$(dirname "$0")" && pwd)
export FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2
T=/scratch/jdervan/flukastudy/fluka_reference/input/slab_neutron.inp.template
EGEV=$(python3 -c "print($E/1000)")
for s in $(seq 1 $NJ); do
  D=$HERE/runs_W/${E}MeV/s$s; mkdir -p $D
  sed -e 's/@THICK@/50/g' -e "s/@BEAM_E@/$(printf '%10s' -$EGEV)/" -e "s/@MATERIAL@/$(printf '%10s' TUNGSTEN)/" \
      -e "s/@NPRIMARY@/$(printf '%10s' $NEV)/" $T \
   | sed "s/^START /USERDUMP         100        49         7         1                   \nRANDOMIZ         1.0 $(printf '%9s' $((E*1000+s)))\nSTART /" > $D/p.inp
  ( cd $D; export FLUKAPATH=$D PRODTALLY_PREFIX=$D/pt; $FLUKA_DIR/bin/rfluka -e $HERE/build_W/flukaprodW -M 1 p.inp > rf.out 2>&1 ) &
done
wait
echo "done $E MeV"
