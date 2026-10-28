#!/usr/bin/env bash
# run_one.sh <tag> <W|BPE> <particle> <E_MeV> <nev> <seed1> <seed2> <photonuc: fluka|stock> <outroot>
# Unified configuration (interface allhad c0h0, NRESP71, capxs, decay on) with
# the general gamma process off; photonuc=fluka swaps photonNuclear to FLUKA.
set -eo pipefail
TAG=$1 MAT=$2 PART=$3 E=$4 NEV=$5 S1=$6 S2=$7 PN=$8 OUTROOT=$9
BIN=/scratch/jdervan/flukastudy/g4fluka/build_pnfluka/g4fluka
source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
export FLUKA_PATH=/scratch/jdervan/flukastudy/fluka4-5.2 FLUKADATA=/scratch/jdervan/flukastudy/fluka4-5.2/data
export PATH=$FLUKA_PATH/bin:$PATH G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=hp
[[ $PN == fluka ]] && export G4FLUKA_PHOTONUC=fluka || unset G4FLUKA_PHOTONUC
case $MAT in W) M=Tungsten; T="50 cm";; BPE) M=BPE; T="10.5 cm";; esac
D=$OUTROOT/$TAG; W=$D/work; mkdir -p $W; cd $W
cat > run.mac <<MAC
/control/verbose 2
/process/em/UseGeneralProcess false
/det/setMaterial $M
/det/setThickness $T
/random/setSeeds $S1 $S2
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/beam/particle $PART
/beam/energy $E MeV
/run/beamOn $NEV
MAC
{ time $BIN run.mac > g4.log 2> g4.err; } 2> time.txt
tar czf ../out_$TAG.tar.gz ./*.csv g4.log g4.err time.txt run.mac
cd $D && rm -rf work
