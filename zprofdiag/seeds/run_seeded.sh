#!/bin/bash
# Multi-seed G4 runs for native-vs-interface statistical error bars.
# Usage: run_seeded.sh <build:native|interface> <E_MeV> <nevents> <n_seeds> <outdir>
set -e
BUILD=$1; E=$2; NEV=$3; NSEEDS=$4; OUTDIR=$5
HERE=$(cd "$(dirname "$0")" && pwd)
if [ "$BUILD" = native ]; then BIN=$HERE/../../build/g4fluka; PL=""; else BIN=$HERE/../../build_fluka/g4fluka; PL=interface; fi
mkdir -p "$OUTDIR"
for i in $(seq 1 $NSEEDS); do
  D="$OUTDIR/seed$i"; mkdir -p "$D"
  S1=$((E*1000 + i*2 + 1)); S2=$((E*1000 + i*2 + 2))
  printf "/det/setMaterial Tungsten\n/det/setThickness 50 cm\n/random/setSeeds %d %d\n/run/initialize\n/beam/energy %d MeV\n/run/beamOn %d\n" $S1 $S2 $E $NEV > "$D/run.mac"
  ( cd "$D" && G4FLUKA_PHYSLIST=$PL "$BIN" run.mac > run.log 2>&1 ) &
done
wait
echo "done $BUILD $E MeV x$NSEEDS"
