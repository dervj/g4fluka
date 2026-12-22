#!/usr/bin/env bash
# build_g4v114u_celer_syn.sh -- build_g4v114u_celer_rec (budget objects + event
# recorder) plus the BIB yield-gap tools (CELERITAS_BIB_LOG.md Q25+):
#   G4FLUKA_BEAMLINE_SYNRAD=1      synchrotron radiation (src/BeamlineSynRad.cc)
#   G4FLUKA_BEAMLINE_PRIMARIES=..  replay a primaries list (paired with FLUKA)
#   G4FLUKA_BEAMLINE_FIRSTHIT=1    showers-off first-hit diagnostic
#   G4FLUKA_BEAMLINE_ORIGIN=1      creation vertex of every DET_LAT entry
# OUT=<dir> builds elsewhere (e.g. while the default binary is running).
# Only BeamlineMode.o, BeamlineSynRad.o and g4fluka.o are recompiled; every
# other object is copied from build_g4v114u_celer_gcut, so with the new
# variables unset the physics and RNG use are those of the budget runs.
# Same flags/link line as build_g4v114u_celer_rec.sh.
set -euo pipefail
cd "$(dirname "$0")"
TOP=$(cd .. && pwd)
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
FI=$TOP/FlukaInterface_v114
CEL=$TOP/celeritas/install-0.7.0-g4v1142-cpu
VG=/cvmfs/sft.cern.ch/lcg/releases/LCG_108a/VecGeom/1.2.9/x86_64-el9-gcc13-opt
SRC=build_g4v114u_celer_gcut
OUT=${OUT:-build_g4v114u_celer_syn}
mkdir -p $OUT
cp $SRC/*.o $OUT/
CELDEFS="-DG4FLUKA_CELERITAS -DG4FLUKA_BOUNDARY_SD -DG4FLUKA_LEAN -I$CEL/include"
CELLIBS="-laccel -lceleritas -lorange -lgeocel -lg4vg -lcorecel"
apptainer exec -B /cvmfs -B "$TOP" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1
  set -euo pipefail
  export PATH=$TOP/fluka4-5.2/bin:\$PATH
  set +u; source $FI/env_FLUKA_G4_interface.sh > /dev/null; set -u
  INC=\$(for d in \$FLUKAInterface_INCLUDE_DIR; do printf -- ' -I%s' \$d; done)
  CXXFLAGS=\"\$(geant4-config --cflags) -std=c++17 -O2 -DG4FLUKA_BATCH -DG4_USE_FLUKA $CELDEFS -Iinclude \$INC\"
  LIBS=\"\$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \$(ls \$(dirname \$(command -v geant4-config))/../lib/libxerces-c-3*.so | head -1)\"
  g++ \$CXXFLAGS -c src/BeamlineMode.cc -o $OUT/BeamlineMode.o
  g++ \$CXXFLAGS -c src/BeamlineSynRad.cc -o $OUT/BeamlineSynRad.o
  g++ \$CXXFLAGS -c g4fluka.cc -o $OUT/g4fluka.o
  g++ -o $OUT/g4fluka $OUT/*.o -L$CEL/lib64 $CELLIBS \
      -Wl,-rpath,$CEL/lib64 -Wl,-rpath,$VG/lib64 -Wl,-rpath-link,$VG/lib64 \
      \$FLUKAInterface_LIBRARIES \$LIBS -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
"
ls -l $OUT/g4fluka
