#!/usr/bin/env bash
# run_one.sh <tag> <W|BPE> <E_MeV> <nev> <seed1> <seed2> <outroot>
# The interface's shipped example list (flags off) + NRESP71 macro; neutron beam.
# SHIPPED_PE=1 adds /process/had/particle_hp/use_photo_evaporation true.
set -eo pipefail
TAG=$1 MAT=$2 E=$3 NEV=$4 S1=$5 S2=$6 OUTROOT=$7
BIN=/scratch/jdervan/flukastudy/g4fluka/build_shipped/g4fluka
source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
export FLUKA_PATH=/scratch/jdervan/flukastudy/fluka4-5.2 FLUKADATA=/scratch/jdervan/flukastudy/fluka4-5.2/data
export PATH=$FLUKA_PATH/bin:$PATH G4FLUKA_PHYSLIST=interface_shipped
unset G4FLUKA_CAPXS G4FLUKA_PHOTONUC
case $MAT in W) M=Tungsten; T="50 cm";; BPE) M=BPE; T="10.5 cm";; esac
D=$OUTROOT/$TAG; W=$D/work; mkdir -p $W; cd $W
cat > run.mac <<MAC
/control/verbose 2
/det/setMaterial $M
/det/setThickness $T
/random/setSeeds $S1 $S2
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
$([[ ${SHIPPED_PE:-0} == 1 ]] && echo /process/had/particle_hp/use_photo_evaporation true)
/beam/particle neutron
/beam/energy $E MeV
/run/beamOn $NEV
MAC
{ time $BIN run.mac > g4.log 2> g4.err; } 2> time.txt
tar czf ../out_$TAG.tar.gz ./*.csv g4.log g4.err time.txt run.mac
cd $D && rm -rf work
