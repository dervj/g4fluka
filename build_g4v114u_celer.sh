#!/usr/bin/env bash
# build_g4v114u_celer.sh -- the unified matched configuration binary
# (build_g4v114u.sh: Geant4 11.4.2 + FLUKA interface + prompt/delayed tagging
# + capture XS options) with the optional Celeritas EM offload compiled in
# (commit 607847f: G4FLUKA_CELERITAS, which implies G4FLUKA_LEAN and
# G4FLUKA_BOUNDARY_SD). Celeritas 0.7.0 built against the same Geant4 by
# ../celeritas/build_celeritas_v114.sh. Output: build_g4v114u_celer/g4fluka.
#
# CELER_DISABLE=1 at run time gives plain Geant4 from the same binary. Same
# compile flags as build_g4v114u.sh (-O2), so its scorer CSVs can be compared
# directly with build_g4v114u at the same seed (lean drops only diagnostic
# CSVs; it doesn't change RNG use).
#
# CELER=0 builds the matching reference instead: same sources and flags,
# G4FLUKA_LEAN, no Celeritas, into build_g4v114u_lean/ (for the CELER_DISABLE=1
# identity check).
#
# KIND=cuda links the CUDA build of Celeritas (../celeritas/
# build_celeritas_v114_cuda.sh: ORANGE only, no VecGeom/G4VG) inside the
# htc/rocky:9-cuda-12.6.0 image, into build_g4v114u_celer_cuda/. GPU jobs must
# run in that image. The CUDA runtime is linked statically into Celeritas.
#
# Runs inside the OSPool EL9 image -- the same one the jobs run in:
#   bash build_g4v114u_celer.sh          # or CELER=0 / KIND=cuda bash build_g4v114u_celer.sh
set -euo pipefail
cd "$(dirname "$0")"
TOP=$(cd .. && pwd)
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
FI=$TOP/FlukaInterface_v114
KIND=${KIND:-cpu}
CEL=$TOP/celeritas/install-0.7.0-g4v1142-$KIND
if [[ $KIND == cuda ]]; then
  IMAGE=/cvmfs/singularity.opensciencegrid.org/htc/rocky:9-cuda-12.6.0
  [[ ${CELER:-1} == 1 ]] || { echo "KIND=cuda needs CELER=1" >&2; exit 2; }
fi
VG=/cvmfs/sft.cern.ch/lcg/releases/LCG_108a/VecGeom/1.2.9/x86_64-el9-gcc13-opt
[[ -f $FI/env_FLUKA_G4_interface.sh ]] || { echo "no built FlukaInterface_v114" >&2; exit 1; }
[[ -f $CEL/include/accel/TrackingManagerIntegration.hh ]] || { echo "no Celeritas install at $CEL" >&2; exit 1; }
if [[ ${CELER:-1} == 1 ]]; then
  OUT=build_g4v114u_celer; [[ $KIND == cuda ]] && OUT+=_cuda
  CELDEFS="-DG4FLUKA_CELERITAS -DG4FLUKA_BOUNDARY_SD -DG4FLUKA_LEAN -I$CEL/include"
  [[ $KIND == cuda ]] && CELDEFS+=" -I/usr/local/cuda-12.6/include"
else
  OUT=build_g4v114u_lean
  CELDEFS="-DG4FLUKA_LEAN"
fi
mkdir -p $OUT

# Celeritas shared libraries, dependency order (accel on top)
CELLIBS="-laccel -lceleritas -lorange -lgeocel -lg4vg -lcorecel"
[[ $KIND == cuda ]] && CELLIBS="-laccel -lceleritas -lorange -lgeocel -lcorecel"  # no VecGeom/G4VG
for l in $CELLIBS; do
  [[ -f $CEL/lib64/lib${l#-l}.so ]] || { echo "missing $CEL/lib64/lib${l#-l}.so" >&2; exit 1; }
done
# VecGeom-side libraries are pulled in through the Celeritas DT_NEEDED entries
# (rpath set below); they are only needed at link time for symbol resolution.

apptainer exec -B /cvmfs -B "$TOP" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1   # not nounset-clean
  set -euo pipefail
  [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
  export PATH=$TOP/fluka4-5.2/bin:\$PATH
  set +u; source $FI/env_FLUKA_G4_interface.sh > /dev/null; set -u
  [[ \"\$FLUKAInterface_LIBRARIES\" == *FlukaInterface_v114/* ]] || { echo 'interface env not from FlukaInterface_v114' >&2; exit 1; }
  INC=\$(for d in \$FLUKAInterface_INCLUDE_DIR; do printf -- ' -I%s' \$d; done)
  CXXFLAGS=\"\$(geant4-config --cflags) -std=c++17 -O2 -DG4FLUKA_BATCH -DG4_USE_FLUKA \
    $CELDEFS -Iinclude \$INC\"
  LIBS=\"\$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \$(ls \$(dirname \$(command -v geant4-config))/../lib/libxerces-c-3*.so | head -1)\"  # xerces: GDML (beamline mode)
  for f in src/*.cc g4fluka.cc; do
    o=$OUT/\$(basename \${f%.cc}).o
    g++ \$CXXFLAGS -c \$f -o \$o &
  done
  wait
  CL=''; [[ ${CELER:-1} == 1 ]] && CL=\"-L$CEL/lib64 $CELLIBS\"
  g++ -o $OUT/g4fluka $OUT/*.o \$CL \
      -Wl,-rpath,$CEL/lib64 -Wl,-rpath,$VG/lib64 -Wl,-rpath-link,$VG/lib64 \
      \$FLUKAInterface_LIBRARIES \$LIBS \
      -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
"
ls -l $OUT/g4fluka
md5sum $OUT/g4fluka
