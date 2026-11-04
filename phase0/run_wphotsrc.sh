#!/usr/bin/env bash
# run_wphotsrc.sh -- W exiting-photon spectrum attribution (W_PHOTON_SPECTRUM.md). Local, EL9 login node.
#   prod: G4 (../build_gsrc/g4fluka = production source + src_* GammaProdFine keys + PhotVertexByEnergy;
#         v114p physics: interface_allhad, G4FLUKA_CAPXS=pr119, NRESP71, decay on) and FLUKA captally3
#         (../fluka_prodtally/run_captally3.sh), W 0.1/50/200/1000 MeV, 10 seeds each
#   vtx:  G4 only, boundary photons by source x production energy, W 50/200/1000 MeV, 30 seeds each
# Build: sed -e s/build_wdecay/build_gsrc/g ../build_wdecay.sh (run from g4fluka/). Usage: run_wphotsrc.sh prod|vtx
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
S=$HERE/results/wphotsrc
MODE=${1:?prod|vtx}
if [[ $MODE == prod ]]; then
G4=/scratch/jdervan/flukastudy/g4fluka
FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2
set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1; set -u
export PATH="$FLUKA_DIR/bin:$PATH" FLUKA_PATH="$FLUKA_DIR" FLUKADATA="$FLUKA_DIR/data"
export G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119
declare -A NG=( [0.1]=50000 [50]=20000 [200]=5000 [1000]=3000 )
declare -A NF=( [0.1]=50000 [50]=20000 [200]=10000 [1000]=4000 )
for E in 0.1 50 200 1000; do
  for s in $(seq 1 10); do
    D=$S/g4/W_${E}_s$s; mkdir -p $D
    cat > $D/run.mac <<EOM
/control/verbose 2
/det/setMaterial Tungsten
/det/setThickness 50 cm
/random/setSeeds $((1000+s*7919)) $((2000+s*104729))
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/beam/particle neutron
/beam/energy $E MeV
/run/beamOn ${NG[$E]}
EOM
    ( cd $D && $G4/build_gsrc/g4fluka run.mac > g4.log 2> g4.err ) &
    ( $G4/fluka_prodtally/run_captally3.sh TUNGSTEN $E ${NF[$E]} $((s*137+11)) $S/fl/W_${E}_s$s > /dev/null 2>&1 ) &
  done
  wait
  echo "done $E $(date)"
done
else
G4=/scratch/jdervan/flukastudy/g4fluka
FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2
set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1; set -u
export PATH="$FLUKA_DIR/bin:$PATH" FLUKA_PATH="$FLUKA_DIR" FLUKADATA="$FLUKA_DIR/data"
export G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119
declare -A NG=( [50]=30000 [200]=8000 [1000]=4000 )
for E in 50 200 1000; do
  for s in $(seq 1 30); do
    D=$S/vtx/W_${E}_s$s; mkdir -p $D
    cat > $D/run.mac <<EOM
/control/verbose 2
/det/setMaterial Tungsten
/det/setThickness 50 cm
/random/setSeeds $((5000+s*7919)) $((9000+s*104729))
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/beam/particle neutron
/beam/energy $E MeV
/run/beamOn ${NG[$E]}
EOM
    ( cd $D && $G4/build_gsrc/g4fluka run.mac > g4.log 2> g4.err ) &
  done
  wait
  echo "done $E $(date)"
done
fi
