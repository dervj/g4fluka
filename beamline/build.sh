#!/usr/bin/env bash
# build.sh -- beamline tools (orbit_test, source_test, solid_probe) against LCG_110a Geant4 11.4.2,
# inside the OSPool EL9 image (same toolchain as the g4fluka builds).
set -euo pipefail
cd "$(dirname "$0")"
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
apptainer exec -B /cvmfs -B /scratch/jdervan/flukastudy "$IMAGE" bash -c '
  source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
  set -euo pipefail
  LIBS="$(geant4-config --libs-without-gui | sed "s/ -lG4interfaces//") -L/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/lib -lxerces-c-3.3"
  g++ -O2 -std=c++17 $(geant4-config --cflags) -I. -I../include source_test.cc ../src/BibSource.cc -o source_test $LIBS
  g++ -O2 -std=c++17 $(geant4-config --cflags) -I. -I../include orbit_test.cc ../src/BeamlineField.cc -o orbit_test \
      $(geant4-config --libs-without-gui | sed "s/ -lG4interfaces//")  -L/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/lib -lxerces-c-3.3
  g++ -O2 -std=c++17 $(geant4-config --cflags) solid_probe.cc -o solid_probe $LIBS
'
ls -l orbit_test solid_probe
