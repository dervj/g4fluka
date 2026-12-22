#!/usr/bin/env bash
# build_eloff.sh -- diagnostic build for the R4 elastic-off A/B (G4FLUKA_ELASTIC_OFF;
# phase0/W_ELASTIC.md). Same link line and sources as build_g4v114u.sh.
# From build_g4v114u.sh: batch-only g4fluka WITH the FLUKA.CERN interface
# against Geant4 11.4.2 (LCG_110a), for the 11.4.2 production grid. Output:
# build_eloff/g4fluka (native and interface modes, like build_fluka).
#
# The interface is the one shipped with Geant4 11.4.2 (FlukaCern-V11-03-04:
# projectile-direction fix V11-02-01, FLUKA 4-5.x COMMON blocks V11-03-02),
# copied from CVMFS to ../FlukaInterface_v114 and built there against
# ../fluka4-5.2. The shared FLUKA library is only checked, not rebuilt.
# Same geant4-config route as build_g4v114.sh (LCG's Geant4Config.cmake
# needs X11/Motif headers that neither this node nor the image has).
#
# Runs inside the OSPool EL9 image -- the same one the jobs run in:
#   bash build_eloff.sh
set -euo pipefail
cd "$(dirname "$0")"
TOP=$(cd .. && pwd)
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
G4EX=/cvmfs/sft.cern.ch/lcg/releases/Geant4/11.4.2-3e5c4/x86_64-el9-gcc13-opt/share/Geant4/examples/extended/hadronic/FlukaCern/FlukaInterface
FI=$TOP/FlukaInterface_v114
[[ -f $FI/env_FLUKA_G4_interface.sh ]] || { echo "no built FlukaInterface_v114" >&2; exit 1; }
mkdir -p build_eloff

apptainer exec -B /cvmfs -B "$TOP" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1   # not nounset-clean
  set -euo pipefail
  [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
  export PATH=$TOP/fluka4-5.2/bin:\$PATH
  set +u; source $FI/env_FLUKA_G4_interface.sh > /dev/null; set -u
  [[ \"\$FLUKAInterface_LIBRARIES\" == *FlukaInterface_v114/* ]] || { echo 'interface env not from FlukaInterface_v114' >&2; exit 1; }
  INC=\$(for d in \$FLUKAInterface_INCLUDE_DIR; do printf -- ' -I%s' \$d; done)
  CXXFLAGS=\"\$(geant4-config --cflags) -std=c++17 -O2 -DG4FLUKA_BATCH -DG4_USE_FLUKA -Iinclude \$INC\"
  LIBS=\"\$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \$(ls \$(dirname \$(command -v geant4-config))/../lib/libxerces-c-3*.so | head -1)\"  # xerces: GDML (beamline mode)
  for f in src/*.cc g4fluka.cc; do
    o=build_eloff/\$(basename \${f%.cc}).o
    g++ \$CXXFLAGS -c \$f -o \$o &
  done
  wait
  g++ -o build_eloff/g4fluka build_eloff/*.o \$FLUKAInterface_LIBRARIES \$LIBS \
      -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
"
ls -l build_eloff/g4fluka
md5sum build_eloff/g4fluka
