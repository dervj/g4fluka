#!/usr/bin/env bash
# run_eloff_local.sh <tag> <W|BPE> <E_MeV> <nev> <seed1> <seed2> <eloff 0|1> <outroot>
# R4 elastic-off A/B (phase0/W_ELASTIC.md): the paper's unified arm
# (allhad_c0h0_v114p: interface allhad c0h0, NRESP71, CAPXS=pr119, decay on,
# prompt scorers) from build_eloff, with G4FLUKA_ELASTIC_OFF=<eloff>.
set -eo pipefail
TAG=$1 MAT=$2 E=$3 NEV=$4 S1=$5 S2=$6 ELOFF=$7 OUTROOT=$8
BIN=${BIN:-/scratch/jdervan/flukastudy/g4fluka/build_eloff/g4fluka}
source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
export FLUKA_PATH=/scratch/jdervan/flukastudy/fluka4-5.2 FLUKADATA=/scratch/jdervan/flukastudy/fluka4-5.2/data
export PATH=$FLUKA_PATH/bin:$PATH G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119
[[ $ELOFF == 1 ]] && export G4FLUKA_ELASTIC_OFF=1 || unset G4FLUKA_ELASTIC_OFF
case $MAT in W) M=Tungsten; T="50 cm";; BPE) M=BPE; T="10.5 cm";; esac
D=$OUTROOT/$TAG; W=$D/work; mkdir -p $W; cd $W
cat > run.mac <<MAC
/control/verbose 2
/det/setMaterial $M
/det/setThickness $T
/random/setSeeds $S1 $S2
/run/initialize

/process/had/particle_hp/use_NRESP71_model true
/beam/particle neutron
/beam/energy $E MeV
/run/beamOn $NEV
MAC
{ time $BIN run.mac > g4.log 2> g4.err; } 2> time.txt
chk() { grep -q "$1" g4.log || echo "$2" >> CHECK_FAILED; }
chk "Geant4 version Name: geant4-11-04-patch-02" "G4 version"
chk "Use NRESP71Model  *1\$" "NRESP71"
chk "FLUKA coalescence OFF, heavy-fragment evaporation OFF" "interface flags"
chk "FLUKA inelastic swapped in for" "allhad"
chk "G4FLUKA_CAPXS=pr119 -- capture isotope by cross section" "capxs pr119"
if [[ $ELOFF == 1 ]]; then chk "ElasticOff: neutron hadElastic zero above 20 MeV" "elastic off"
else grep -q "ElasticOff" g4.log && echo "elastic off unexpectedly active" >> CHECK_FAILED; fi
tar czf ../out_$TAG.tar.gz ./*.csv g4.log g4.err time.txt run.mac $( [[ -f CHECK_FAILED ]] && echo CHECK_FAILED )
cd $D && rm -rf work
