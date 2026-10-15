#!/bin/bash
# Standalone-FLUKA production-side gamma tally (per neutron-inelastic collision on C, parent KE>=20 MeV).
# Usage: [RUNS=<subdir>] run_prodtally.sh <E_MeV> <njobs> <events_per_job>
# The template default is plain PRECISIO (no PHYSICS cards) since fluka_reference a4f70d5;
# runs/ predates that and had PHYSICS EVAPORAT 3. runs_matched/ is the matched rerun.
set -e
E=$1; NJ=${2:-20}; NEV=${3:-500000}
HERE=$(cd "$(dirname "$0")" && pwd)
export FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2
T=/scratch/jdervan/flukastudy/fluka_reference/input/slab_neutron.inp.template
EGEV=$(python3 -c "print($E/1000)")
for s in $(seq 1 $NJ); do
  D=$HERE/${RUNS:-runs}/${E}MeV/s$s; mkdir -p $D
  sed -e 's/@THICK@/10.5/g' -e "s/@BEAM_E@/$(printf '%10s' -$EGEV)/" -e "s/@MATERIAL@/$(printf '%10s' BPE)/" \
      -e "s/@NPRIMARY@/$(printf '%10s' $NEV)/" $T \
   | sed "s/^START /USERDUMP         100        49         7         1                   \nRANDOMIZ         1.0 $(printf '%9s' $((E*1000+s)))\nSTART /" > $D/p.inp
  ( cd $D; export FLUKAPATH=$D PRODTALLY_PREFIX=$D/pt; $FLUKA_DIR/bin/rfluka -e $HERE/build/flukaprod -M 1 p.inp > rf.out 2>&1 ) &
done
wait
echo "done $E MeV"
