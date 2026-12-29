#!/usr/bin/env bash
# VARIANT (2026-12-27): CUDA build of src-0.7.0-safety (patches 0001 + 0002 v2, the ORANGE
# safety fix the beamline needs; CELERITAS_BIB_LOG.md Q31) for the GPU beamline runs. Tests off;
# separate build/install dirs; NJOBS defaults to 4 (local 4-core cap).
# build_celeritas_v114_cuda.sh -- Celeritas 0.7.0 with CUDA, against the
# Geant4 11.4.2 of the unified configuration (LCG_110a,
# x86_64-el9-gcc13-opt). GPU companion of build_celeritas_v114.sh.
#
#   bash build_celeritas_v114_cuda.sh        # CONFIGURE_ONLY=1 stops after cmake
#
# Choices:
# - Image htc/rocky:9-cuda-12.6.0 (EL9 + CUDA 12.6 toolkit, on OSG CVMFS).
#   LCG's own CUDA (LCG_110a_cuda) only links into /cvmfs/projects.cern.ch,
#   which is CERN-restricted and not mounted here or on OSPool workers. The
#   GPU jobs must run in this same image.
# - Host compiler: LCG_110a's gcc 13.1 (CUDA 12.6 supports gcc <= 13), so
#   Celeritas is ABI-compatible with the LCG Geant4 and the g4fluka build.
# - CUDA architectures 70;80;90 (V100, A100, H100: the FP64-capable OSPool
#   GPUs; Celeritas runs in double precision), plus PTX for 90.
# - ORANGE only (no VecGeom: G4VG can't convert the lattice GDML's
#   G4MultiUnion, and ORANGE is Celeritas's own GPU geometry).
# - Same CMake workarounds as the CPU build: cmake-stubs/ (Motif, EXPAT),
#   builtin GTest (LCG's libgtest.a is not PIC).
# - Tests run on the CPU here (no GPU on the build node): CELER_DISABLE_DEVICE=1.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/src-0.7.0-safety"
BUILD="$HERE/build-0.7.0-g4v1142-cuda-safety2"
PREFIX="$HERE/install-0.7.0-g4v1142-cuda-safety2"
IMAGE=/cvmfs/singularity.opensciencegrid.org/htc/rocky:9-cuda-12.6.0
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt

git -C "$SRC" diff --quiet && { echo "[celeritas] expected patched source (patches/0001)" >&2; exit 1; }
mkdir -p "$BUILD"

apptainer exec -B /cvmfs -B "$HERE" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1   # not nounset-clean
  set -euo pipefail
  export PATH=/usr/local/cuda-12.6/bin:\$PATH
  [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
  nvcc --version | tail -1
  cmake -S $SRC -B $BUILD -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PREFIX \
    -DCMAKE_MODULE_PATH=$HERE/cmake-stubs \
    -DGeant4_DIR=$VIEW/lib64/cmake/Geant4 \
    -DCELERITAS_USE_Geant4=ON -DCELERITAS_USE_VecGeom=OFF -DCELERITAS_CORE_GEO=ORANGE \
    -DCELERITAS_USE_CUDA=ON -DCMAKE_CUDA_COMPILER=/usr/local/cuda-12.6/bin/nvcc \
    -DCMAKE_CUDA_HOST_COMPILER=\$(which g++) -DCMAKE_CUDA_ARCHITECTURES='70-real;80-real;90' \
    -DCELERITAS_USE_HIP=OFF -DCELERITAS_USE_ROOT=OFF \
    -DCELERITAS_USE_HepMC3=OFF -DCELERITAS_USE_MPI=OFF -DCELERITAS_USE_OpenMP=OFF \
    -DCELERITAS_USE_DD4hep=OFF -DCELERITAS_USE_LArSoft=OFF -DCELERITAS_USE_PNG=OFF \
    -DCELERITAS_USE_covfie=OFF -DCELERITAS_BUILD_TESTS=OFF -DCELERITAS_BUILD_DOCS=OFF \
    -DCELERITAS_BUILTIN_GTest=ON \
    -DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-shlib-undefined \
    -DCMAKE_INSTALL_RPATH=$PREFIX/lib64
  [[ \${CONFIGURE_ONLY:-0} == 1 ]] && exit 0
  cmake --build $BUILD -j \${NJOBS:-4}
  cmake --install $BUILD > /dev/null
"
ls "$PREFIX/bin" 2>/dev/null || true
