#!/usr/bin/env bash
# build.sh -- build the BIB beamline framework's software from this repository
# (README.md). Steps, in order, any subset:
#   interface  the FLUKA.CERN interface: Geant4 11.4.2's own example
#              (examples/extended/hadronic/FlukaCern/FlukaInterface, unmodified),
#              built against $FLUKA_PATH (writes libfluka_no_random.a into it)
#   celeritas  Celeritas 0.7.0 from GitHub + celeritas/patches/0001, 0002,
#              ORANGE geometry, no VecGeom; CUDA for --kind gpu
#   g4fluka    g4fluka (CMake: batch, FLUKA interface, Celeritas unless
#              CELERITAS_DIR=none)
#
#   build.sh [--site S] [--kind cpu|gpu] [--prefix DIR] [-j N] [step ...]   (default: g4fluka)
#
# Environment:
#   FLUKA_PATH       FLUKA 4-5.x install (bin/, lib/, data/); required by interface, g4fluka
#   FLUKA_INTERFACE  built interface dir (default <prefix>/FlukaInterface)
#   CELERITAS_DIR    Celeritas install prefix (default <prefix>/celeritas-<kind>); none = no Celeritas
#   CELERITAS_SRC    patched source tree (default <prefix>/celeritas-src)
#   CUDA_ARCHS       Celeritas CUDA architectures (default "70-real;80-real;90": V100, A100, H100)
# Output: <prefix>/g4fluka-<kind>/g4fluka. <prefix> defaults to <repo>/build_bib.
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/lib.sh"

SITE=${BIB_SITE:-local} KIND=cpu PREFIX=$BIB_REPO/build_bib JOBS=4 STEPS=()
while (($#)); do
  case $1 in
    --site) SITE=$2; shift 2 ;;
    --kind) KIND=$2; shift 2 ;;
    --prefix) PREFIX=$2; shift 2 ;;
    -j) JOBS=$2; shift 2 ;;
    -h|--help) sed -n '2,24p' "$0"; exit 0 ;;
    interface|celeritas|g4fluka) STEPS+=("$1"); shift ;;
    *) echo "build.sh: unknown argument $1" >&2; exit 2 ;;
  esac
done
((${#STEPS[@]})) || STEPS=(g4fluka)
[[ $KIND == cpu || $KIND == gpu ]] || { echo "build.sh: --kind cpu|gpu" >&2; exit 2; }
bib_site "$SITE"
mkdir -p "$PREFIX"
PREFIX=$(readlink -f "$PREFIX")
FI=${FLUKA_INTERFACE:-$PREFIX/FlukaInterface}
CEL=${CELERITAS_DIR:-$PREFIX/celeritas-$KIND}
CSRC=${CELERITAS_SRC:-$PREFIX/celeritas-src}
need_fluka() { [[ -n ${FLUKA_PATH:-} && -x $FLUKA_PATH/bin/fluka-config ]] || { echo "build.sh: FLUKA_PATH must be a FLUKA install (bin/fluka-config)" >&2; exit 1; }; FLUKA_PATH=$(readlink -f "$FLUKA_PATH"); }
log() { echo "[build $(date +%H:%M:%S)] $*"; }

for step in "${STEPS[@]}"; do
case $step in
interface)
  need_fluka
  log "FLUKA interface -> $FI (FLUKA $FLUKA_PATH)"
  bib_exec cpu "$PREFIX $FLUKA_PATH $(dirname "$FI")" "
    [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
    UP=\$(geant4-config --prefix)/share/Geant4/examples/extended/hadronic/FlukaCern/FlukaInterface
    [[ -d \$UP ]] || { echo \"no FlukaInterface example at \$UP\" >&2; exit 1; }
    if [[ ! -f $FI/GNUmakefile ]]; then mkdir -p $FI; cp -a \$UP/. $FI/; fi
    export PATH=$FLUKA_PATH/bin:\$PATH
    cd $FI && make -j $JOBS interface > make_interface.log 2>&1 || { tail -30 make_interface.log; exit 1; }
    make env > /dev/null
    echo 'interface built'"
  ;;
celeritas)
  log "Celeritas 0.7.0 ($KIND) -> $CEL"
  if [[ ! -d $CSRC/.git ]]; then
    git clone --quiet --branch v0.7.0 https://github.com/celeritas-project/celeritas "$CSRC"
    git -C "$CSRC" apply "$BIB_REPO/celeritas/patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch"
    (cd "$CSRC" && patch -p1 -s < "$BIB_REPO/celeritas/patches/0002-g4fluka-orange-aligned-cyl-cone-safety.patch")
  fi
  git -C "$CSRC" diff --quiet && { echo "build.sh: $CSRC is not patched" >&2; exit 1; }
  CUDAOPT="-DCELERITAS_USE_CUDA=OFF"
  if [[ $KIND == gpu ]]; then
    CUDAOPT="-DCELERITAS_USE_CUDA=ON -DCMAKE_CUDA_HOST_COMPILER=\$(which g++) -DCMAKE_CUDA_ARCHITECTURES='${CUDA_ARCHS:-70-real;80-real;90}'"
  fi
  MODS=""; [[ -n $BIB_CMAKE_MODULES ]] && MODS="-DCMAKE_MODULE_PATH=$BIB_CMAKE_MODULES"
  bib_exec "$KIND" "$PREFIX $CSRC $(dirname "$CEL") $BIB_REPO" "
    [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
    cmake -S $CSRC -B $PREFIX/celeritas-build-$KIND -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$CEL $MODS \
      -DCELERITAS_USE_Geant4=ON -DCELERITAS_USE_VecGeom=OFF -DCELERITAS_CORE_GEO=ORANGE $CUDAOPT \
      -DCELERITAS_USE_HIP=OFF -DCELERITAS_USE_ROOT=OFF -DCELERITAS_USE_HepMC3=OFF -DCELERITAS_USE_MPI=OFF \
      -DCELERITAS_USE_OpenMP=OFF -DCELERITAS_USE_DD4hep=OFF -DCELERITAS_USE_LArSoft=OFF -DCELERITAS_USE_PNG=OFF \
      -DCELERITAS_USE_covfie=OFF -DCELERITAS_BUILD_TESTS=OFF -DCELERITAS_BUILD_DOCS=OFF \
      -DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-shlib-undefined -DCMAKE_INSTALL_RPATH=$CEL/lib64 \
      > $PREFIX/celeritas-cmake-$KIND.log 2>&1 || { tail -30 $PREFIX/celeritas-cmake-$KIND.log; exit 1; }
    cmake --build $PREFIX/celeritas-build-$KIND -j $JOBS > $PREFIX/celeritas-build-$KIND.log 2>&1 \
      || { tail -30 $PREFIX/celeritas-build-$KIND.log; exit 1; }
    cmake --install $PREFIX/celeritas-build-$KIND > /dev/null
    echo 'celeritas installed'"
  ;;
g4fluka)
  need_fluka
  [[ -f $FI/env_FLUKA_G4_interface.sh ]] || { echo "build.sh: no built interface at $FI (step interface)" >&2; exit 1; }
  CELOPT="-DG4FLUKA_CELERITAS=OFF"
  if [[ $CEL != none ]]; then
    [[ -f $CEL/include/accel/TrackingManagerIntegration.hh ]] || { echo "build.sh: no Celeritas install at $CEL (step celeritas, or CELERITAS_DIR=none)" >&2; exit 1; }
    CELOPT="-DG4FLUKA_CELERITAS=ON -DCeleritas_DIR=$CEL/lib64/cmake/Celeritas"
    [[ $KIND == gpu ]] && CELOPT+=" -DCMAKE_CUDA_HOST_COMPILER=\$(which g++)"
  fi
  MODS=""; [[ -n $BIB_CMAKE_MODULES ]] && MODS="-DCMAKE_MODULE_PATH=$BIB_CMAKE_MODULES"
  OUT=$PREFIX/g4fluka-$KIND
  log "g4fluka ($KIND, Celeritas ${CEL}) -> $OUT"
  bib_exec "$KIND" "$PREFIX $FLUKA_PATH $FI $BIB_REPO $([[ $CEL != none ]] && dirname "$CEL")" "
    [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
    export PATH=$FLUKA_PATH/bin:\$PATH
    source $FI/env_FLUKA_G4_interface.sh > /dev/null
    cmake -S $BIB_REPO -B $OUT -DCMAKE_BUILD_TYPE=None -DCMAKE_CXX_FLAGS=-O2 -DCMAKE_CUDA_FLAGS='-O2 -DNDEBUG' \
      -DG4FLUKA_BATCH=ON -DG4_USE_FLUKA=ON -DG4FLUKA_PROBES=OFF $CELOPT $MODS \
      > $OUT.cmake.log 2>&1 || { tail -30 $OUT.cmake.log; exit 1; }
    cmake --build $OUT -j $JOBS --target g4fluka > $OUT.build.log 2>&1 || { grep -m20 -B2 -A8 'error' $OUT.build.log; exit 1; }
    ls -l $OUT/g4fluka"
  ;;
esac
done
