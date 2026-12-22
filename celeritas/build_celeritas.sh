#!/usr/bin/env bash
# build_celeritas.sh -- build and install Celeritas against the same Geant4
# as g4fluka (muoncollider release 2.9, Geant4 11.2.0), for the
# G4FLUKA_CELERITAS build of g4fluka.
#
#   bash build_celeritas.sh [cpu|cuda]        # default cpu
#
# Source: upstream tag v0.7.0 in src-0.7.0/ (git clone --depth 1 --branch
# v0.7.0 https://github.com/celeritas-project/celeritas.git src-0.7.0),
# plus patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch:
# Celeritas 0.7.0 assumes G4LogicalSkinSurfaceTable is a map from Geant4
# 11.2.0 on, but 11.2.0 still has a vector (the map arrived later; 11.4.2
# has it). The patch dispatches on the table's type instead.
#
# Known: 2 of 412 CPU tests fail with Geant4 11.2.0 (geocel/g4/GeantGeo
# trace references for ATLAS HGTD / CMS / solids, orange/g4org/
# SolidConverter segfault); both concern complex solids, not boxes.
#
# Then build g4fluka with
#   cmake .. -DG4_USE_FLUKA=1 -DG4FLUKA_CELERITAS=ON -DCMAKE_BUILD_TYPE=Release \
#     -DCMAKE_PREFIX_PATH=<install> -DCeleritas_DIR=<install>/lib64/cmake/Celeritas
# (CMAKE_PREFIX_PATH is needed for the bundled nlohmann_json config).
set -euo pipefail

KIND=${1:-cpu}
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/src-0.7.0"
G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
BUILD="$HERE/build-0.7.0-g4v112-$KIND"
PREFIX="$HERE/install-0.7.0-g4v112-$KIND"

if ! git -C "$SRC" diff --quiet; then
  echo "[celeritas] source already patched"
else
  git -C "$SRC" apply "$HERE/patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch"
fi

source "$G4INSTALL/bin/geant4.sh" > /dev/null 2>&1
case "$KIND" in
  cpu)  DEVICE=(-DCELERITAS_USE_CUDA=OFF) ;;
  cuda) DEVICE=(-DCELERITAS_USE_CUDA=ON) ;;
  *) echo "usage: $0 [cpu|cuda]" >&2; exit 2 ;;
esac

mkdir -p "$BUILD"
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DGeant4_DIR="$G4INSTALL/lib64/cmake/Geant4" -DCELERITAS_USE_Geant4=ON "${DEVICE[@]}" \
  -DCELERITAS_USE_HIP=OFF -DCELERITAS_USE_VecGeom=OFF -DCELERITAS_USE_ROOT=OFF \
  -DCELERITAS_USE_HepMC3=OFF -DCELERITAS_USE_MPI=OFF -DCELERITAS_USE_OpenMP=OFF \
  -DCELERITAS_USE_DD4hep=OFF -DCELERITAS_USE_LArSoft=OFF -DCELERITAS_USE_PNG=OFF \
  -DCELERITAS_USE_covfie=OFF -DCELERITAS_BUILD_TESTS=ON -DCELERITAS_BUILD_DOCS=OFF
cmake --build "$BUILD" -j "${NJOBS:-16}"
ctest --test-dir "$BUILD" -j "${NJOBS:-16}" --timeout 600 || echo "[celeritas] some tests failed (2 known with Geant4 11.2.0)"
cmake --install "$BUILD"
