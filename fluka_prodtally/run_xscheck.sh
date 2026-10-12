#!/bin/bash
# FLUKA total (elastic+inelastic+capture) neutron macroscopic cross section on W50,
# via the standard USRCOLL/USRTRACK collision-estimator identity (Sigma_tot(E) =
# collision-density-fluence / track-length-fluence). Stock 'fluka' executable --
# no custom mgdraw/prodtally hooks needed. Usage: run_xscheck.sh <E_MeV> <njobs> <events_per_job>
set -e
E=$1; NJ=${2:-10}; NEV=${3:-20000}
HERE=$(cd "$(dirname "$0")" && pwd)
export FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2
for s in $(seq 1 $NJ); do
  D=$HERE/runs_xscheck/${E}MeV/s$s; mkdir -p $D
  python3 $HERE/make_xscheck_input.py $E 50 TUNGSTEN $NEV $((E*1000+s)) $D/p.inp
  ( cd $D; export FLUKAPATH=$D; $FLUKA_DIR/bin/rfluka -e $FLUKA_DIR/bin/fluka -M 1 p.inp > rf.out 2>&1 ) &
done
wait
echo "done $E MeV"
