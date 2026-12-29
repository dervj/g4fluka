#!/usr/bin/env bash
# build_g4v114u_celer_bl.sh -- build_g4v114u_celer_syn2 (matched BIB config: SR,
# STUCKKILL, origin tags) plus Celeritas in the beamline (CelerBeamline.hh;
# CELERITAS_BIB_LOG.md Q30+): black-hole kill action, DET_LAT entry SD, solenoid
# as a volume-restricted uniform field, and the plain-Geant4 diagnostic
# G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV. With CELER_DISABLE=1 and that variable
# unset the run is the syn2 run.
# Recompiles BeamlineMode.o, BeamlineField.o, BeamlineCuts.o, CelerBeamline.o and g4fluka.o; every
# other object is copied from build_g4v114u_celer_syn2 (none of them includes Celeritas
# headers). OUT=<dir> builds elsewhere; CEL=<install> picks the Celeritas install.
# The bibval1c binary is OUT=build_g4v114u_celer_bls2 CEL=<..>/install-0.7.0-g4v1142-cpu-safety2.
#
# KIND=cuda (2026-12-27): GPU build. Links the CUDA Celeritas (default
# ../celeritas/install-0.7.0-g4v1142-cuda-safety2, build_celeritas_v114_cuda_safety2.sh:
# ORANGE only, no G4VG) inside the htc/rocky:9-cuda-12.6.0 image, defines
# G4FLUKA_CELERITAS_CUDA and compiles src/CelerBeamline.cu (device black-hole kill)
# with nvcc for sm_70/80/90 (V100, A100, H100). Default OUT build_g4v114u_celer_blcuda.
# GPU jobs run in that image. Superseded 2026-12-29 by beamline/framework/build.sh (CMake).
set -euo pipefail
cd "$(dirname "$0")"
TOP=$(cd .. && pwd)
KIND=${KIND:-cpu}
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
[[ $KIND == cuda ]] && IMAGE=/cvmfs/singularity.opensciencegrid.org/htc/rocky:9-cuda-12.6.0
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
FI=$TOP/FlukaInterface_v114
CEL=${CEL:-$TOP/celeritas/install-0.7.0-g4v1142-cpu}  # CEL=<install> links another Celeritas (e.g. -cpu-safety)
[[ $KIND == cuda ]] && CEL=${CEL_CUDA:-$TOP/celeritas/install-0.7.0-g4v1142-cuda-safety2}
VG=/cvmfs/sft.cern.ch/lcg/releases/LCG_108a/VecGeom/1.2.9/x86_64-el9-gcc13-opt
SRC=build_g4v114u_celer_syn2
OUT=${OUT:-build_g4v114u_celer_bl}
[[ $KIND == cuda && $OUT == build_g4v114u_celer_bl ]] && OUT=build_g4v114u_celer_blcuda
[[ -f $CEL/include/accel/TrackingManagerIntegration.hh ]] || { echo "no Celeritas install at $CEL" >&2; exit 1; }
mkdir -p $OUT
cp $SRC/*.o $OUT/
CELDEFS="-DG4FLUKA_CELERITAS -DG4FLUKA_BOUNDARY_SD -DG4FLUKA_LEAN -I$CEL/include"
CELLIBS="-laccel -lceleritas -lorange -lgeocel -lg4vg -lcorecel"
CUDA=/usr/local/cuda-12.6
NVCC=""; CUDALIBS=""
if [[ $KIND == cuda ]]; then
  CELDEFS+=" -DG4FLUKA_CELERITAS_CUDA -I$CUDA/include"
  CELLIBS="-laccel -lceleritas -lorange -lgeocel -lcorecel"  # no VecGeom/G4VG
  NVCC="$CUDA/bin/nvcc -std=c++17 -O2 -DNDEBUG -DG4FLUKA_CELERITAS -DG4FLUKA_CELERITAS_CUDA -Iinclude -I$CEL/include \
    -gencode arch=compute_70,code=sm_70 -gencode arch=compute_80,code=sm_80 \
    -gencode arch=compute_90,code=[sm_90,compute_90] -Xcompiler -fPIC"
  CUDALIBS="-L$CUDA/lib64 -lcudart_static -lrt -ldl -lpthread"
fi
apptainer exec -B /cvmfs -B "$TOP" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1
  set -euo pipefail
  export PATH=$TOP/fluka4-5.2/bin:\$PATH
  set +u; source $FI/env_FLUKA_G4_interface.sh > /dev/null; set -u
  INC=\$(for d in \$FLUKAInterface_INCLUDE_DIR; do printf -- ' -I%s' \$d; done)
  CXXFLAGS=\"\$(geant4-config --cflags) -std=c++17 -O2 -DG4FLUKA_BATCH -DG4_USE_FLUKA $CELDEFS -Iinclude \$INC\"
  LIBS=\"\$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \$(ls \$(dirname \$(command -v geant4-config))/../lib/libxerces-c-3*.so | head -1)\"
  for f in src/BeamlineMode.cc src/BeamlineField.cc src/BeamlineCuts.cc src/CelerBeamline.cc g4fluka.cc; do
    g++ \$CXXFLAGS -c \$f -o $OUT/\$(basename \${f%.cc}).o &
  done
  wait
  if [[ -n \"$NVCC\" ]]; then
    $NVCC -ccbin \$(which g++) -c src/CelerBeamline.cu -o $OUT/CelerBeamlineCuda.o
  fi
  g++ -o $OUT/g4fluka $OUT/*.o -L$CEL/lib64 $CELLIBS \
      -Wl,-rpath,$CEL/lib64 -Wl,-rpath,$VG/lib64 -Wl,-rpath-link,$VG/lib64 \
      \$FLUKAInterface_LIBRARIES \$LIBS $CUDALIBS -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
"
ls -l $OUT/g4fluka
