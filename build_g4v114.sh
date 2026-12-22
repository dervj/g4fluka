#!/usr/bin/env bash
# build_g4v114.sh -- batch-only, native-only g4fluka (and gnxsprobe) against
# Geant4 11.4.2 from LCG_110a, for the G4-version pilot (phase0 campaign
# g4v114). Output: build_g4v114/{g4fluka,gnxsprobe}.
#
# Why not CMake: LCG's Geant4Config.cmake requires X11 and Motif development
# files, which neither this login node nor the OSPool EL9 image has. Batch
# running needs neither, so this links geant4-config's GUI-free library set
# minus G4interfaces (the only one that needs libXm) and compiles out the
# interactive branch of g4fluka.cc (-DG4FLUKA_BATCH).
#
# Runs inside the OSPool EL9 image -- the same one the jobs run in:
#   bash build_g4v114.sh
set -euo pipefail
cd "$(dirname "$0")"
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
mkdir -p build_g4v114

apptainer exec -B /cvmfs -B "$PWD" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1   # not nounset-clean
  set -euo pipefail
  [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
  CXXFLAGS=\"\$(geant4-config --cflags) -std=c++17 -O2 -DG4FLUKA_BATCH -Iinclude\"
  LIBS=\"\$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \$(ls \$(dirname \$(command -v geant4-config))/../lib/libxerces-c-3*.so | head -1)\"  # xerces: GDML (beamline mode)
  for f in src/*.cc g4fluka.cc probe/gnxsprobe.cc; do
    o=build_g4v114/\$(basename \${f%.cc}).o
    g++ \$CXXFLAGS -c \$f -o \$o &
  done
  wait
  objs=\$(ls build_g4v114/*.o | grep -v -e /g4fluka.o -e /gnxsprobe.o)
  g++ -o build_g4v114/g4fluka build_g4v114/g4fluka.o \$objs \$LIBS -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
  g++ -o build_g4v114/gnxsprobe build_g4v114/gnxsprobe.o \$objs \$LIBS
"
ls -l build_g4v114/g4fluka build_g4v114/gnxsprobe
