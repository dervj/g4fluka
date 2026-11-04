#!/usr/bin/env bash
# run_one.sh <tag> <W|BPE> <particle> <E_MeV> <nev> <seed1> <seed2> <photonuc: fluka|stock> <outroot>
# Unified configuration (interface allhad c0h0, NRESP71, capxs, decay on) with
# the general gamma process off; photonuc=fluka swaps photonNuclear to FLUKA.
set -eo pipefail
TAG=$1 MAT=$2 PART=$3 E=$4 NEV=$5 S1=$6 S2=$7 PN=$8 OUTROOT=$9
# BIN / CAPXS may be overridden from the environment. Defaults = the original
# R1' test (build_pnfluka, CaptureIsoSelectXS). Paper set (pnfluka_v114p):
# BIN=phase0/binaries/g4fluka114u (md5 14f3acd99cf4) CAPXS=pr119.
BIN=${BIN:-/scratch/jdervan/flukastudy/g4fluka/build_pnfluka/g4fluka}
CAPXS=${CAPXS:-hp}
source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
export FLUKA_PATH=/scratch/jdervan/flukastudy/fluka4-5.2 FLUKADATA=/scratch/jdervan/flukastudy/fluka4-5.2/data
export PATH=$FLUKA_PATH/bin:$PATH G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=$CAPXS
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
# physics checks from the log (as run_g4_job.sh); a failure is recorded in CHECK_FAILED
chk() { grep -q "$1" g4.log || echo "$2" >> CHECK_FAILED; }
chk "Geant4 version Name: geant4-11-04-patch-02" "G4 version"
chk "^Use general process  *0\$" "general process not off"
chk "Use NRESP71Model  *1\$" "NRESP71"
chk "FLUKA coalescence OFF, heavy-fragment evaporation OFF" "interface flags"
chk "FLUKA inelastic swapped in for" "allhad"
chk "G4FLUKA_CAPXS=$CAPXS -- capture isotope by cross section" "capxs $CAPXS"
want_cap=$([[ $CAPXS == pr119 ]] && echo NeutronHPCaptureXS_PR119: || echo CaptureIsoSelectXS:)
[[ $(grep -A6 "Process: nCapture" g4.log | grep -m1 "Cr_sctns:" | awk '{print $2}') == "$want_cap" ]] || echo "first nCapture XS" >> CHECK_FAILED
if [[ $PN == fluka ]]; then chk "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface" "photonuc swap"; fi
tar czf ../out_$TAG.tar.gz ./*.csv g4.log g4.err time.txt run.mac $( [[ -f CHECK_FAILED ]] && echo CHECK_FAILED )
cd $D && rm -rf work
