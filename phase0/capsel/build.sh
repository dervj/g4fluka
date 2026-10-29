#!/usr/bin/env bash
# build.sh -- build capsel against Geant4 11.4.2 (LCG_110a), in the OSPool EL9 image
#   build.sh         stock only (no project code)
#   build.sh pr119   also compiles in the PR #119 copy, enabling "capsel ... pr119"
set -euo pipefail
cd "$(dirname "$0")"
EXTRA=""
[[ "${1:-}" == pr119 ]] && EXTRA="-DCAPSEL_PR119 -I../../include ../../src/NeutronHPCaptureDataPR119.cc"
apptainer exec -B /cvmfs -B "$(cd ../.. && pwd)" /cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest bash -c "
  source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
  set -euo pipefail
  g++ \$(geant4-config --cflags) -O2 -o capsel capsel.cc $EXTRA \$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \
      -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
"
ls -l capsel
