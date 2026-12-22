#!/usr/bin/env bash
# VARIANT (2026-12-02): src-0.7.0-safety = src-0.7.0 + patches/0002 v2 (ORANGE safety for
# aligned cylinders/cones + quadric lower bound for GQ/SQ; g4fluka phase0/CELERITAS_BIB_LOG.md Q31); tests off; separate build/install dirs.
# build_celeritas_v114.sh -- build and install Celeritas 0.7.0 against the
# Geant4 11.4.2 of the unified configuration (LCG_110a, x86_64-el9-gcc13-opt),
# inside the OSPool EL9 image the jobs run in. Companion of
# ../g4fluka/build_g4v114u.sh; the 11.2.0 build is build_celeritas.sh.
#
#   bash build_celeritas_v114.sh [cpu]      # only cpu for now (no GPU here)
#
# Choices (see g4fluka/phase0/CELERITAS.md):
# - Source: the same src-0.7.0 tree (upstream v0.7.0). It carries
#   patches/0001-*, which dispatches on the G4LogicalSkinSurfaceTable type,
#   so it is valid for both 11.2.0 (vector) and 11.4.2 (map).
# - Core runtime geometry ORANGE (as in the 11.2.0 build). VecGeom is also
#   enabled so celer-geo can trace the same GDML with ORANGE, VecGeom and
#   Geant4 navigation (geometry check of the MDI lattice). LCG_110a's own
#   VecGeom is 2.1.1, which Celeritas 0.7 rejects (needs 1.2.x or >= 2.2),
#   so VecGeom 1.2.9 is taken from LCG_108a (same platform; scalar backend,
#   double precision, CPU only).
# - LCG_110a's Geant4Config.cmake requires Motif, which LCG ships only for
#   macOS and the image lacks: cmake-stubs/FindMotif.cmake defines an empty
#   Motif::Xm. Only G4interfaces (used by celer-g4) really needs libXm, so
#   celer-g4 links with --allow-shlib-undefined and won't run; nothing we
#   use depends on it.
# - Its Geant4 also links the system libexpat.so.1 (EL9 expat 2.5.0) but the
#   image has no expat headers: cmake-stubs/FindEXPAT.cmake points at the
#   library only (nothing here includes expat.h).
# - LCG's GTest is a non-PIC static libgtest.a, which can't go into
#   Celeritas's shared test harness: the builtin (fetched) GTest is used.
#   The builtin G4VG inherits CELERITAS_BUILD_TESTS and its tests want
#   find_package(GTest) / GTest::GTest, which clash with the builtin GTest:
#   cmake-stubs/g4vg-no-tests.cmake switches G4VG's own tests off.
# - CONFIGURE_ONLY=1 stops after cmake configure.
set -euo pipefail

KIND=${1:-cpu}
[[ $KIND == cpu ]] || { echo "only cpu is set up" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/src-0.7.0-safety"
BUILD="$HERE/build-0.7.0-g4v1142-$KIND-safety"
PREFIX="$HERE/install-0.7.0-g4v1142-$KIND-safety2"
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
VECGEOM=/cvmfs/sft.cern.ch/lcg/releases/LCG_108a/VecGeom/1.2.9/x86_64-el9-gcc13-opt

git -C "$SRC" diff --quiet && { echo "[celeritas] expected patched source (patches/0001)" >&2; exit 1; }
mkdir -p "$BUILD"

apptainer exec -B /cvmfs -B "$HERE" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1   # not nounset-clean
  set -euo pipefail
  [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
  VGDIR=\$(ls -d $VECGEOM/lib*/cmake/VecGeom)
  cmake -S $SRC -B $BUILD -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PREFIX \
    -DCMAKE_MODULE_PATH=$HERE/cmake-stubs \
    -DGeant4_DIR=$VIEW/lib64/cmake/Geant4 -DVecGeom_DIR=\$VGDIR \
    -DCELERITAS_USE_Geant4=ON -DCELERITAS_USE_VecGeom=ON -DCELERITAS_CORE_GEO=ORANGE \
    -DCELERITAS_USE_CUDA=OFF -DCELERITAS_USE_HIP=OFF -DCELERITAS_USE_ROOT=OFF \
    -DCELERITAS_USE_HepMC3=OFF -DCELERITAS_USE_MPI=OFF -DCELERITAS_USE_OpenMP=OFF \
    -DCELERITAS_USE_DD4hep=OFF -DCELERITAS_USE_LArSoft=OFF -DCELERITAS_USE_PNG=OFF \
    -DCELERITAS_USE_covfie=OFF -DCELERITAS_BUILD_TESTS=OFF -DFETCHCONTENT_SOURCE_DIR_G4VG=$HERE/build-0.7.0-g4v1142-cpu/_deps/g4vg-src -DCELERITAS_BUILD_DOCS=OFF \
    -DCELERITAS_BUILTIN_GTest=ON -DCMAKE_PROJECT_G4VG_INCLUDE=$HERE/cmake-stubs/g4vg-no-tests.cmake \
    -DCMAKE_EXE_LINKER_FLAGS=-Wl,--allow-shlib-undefined \
    -DCMAKE_INSTALL_RPATH=\"$PREFIX/lib64;\$VGDIR/../..\"
  [[ \${CONFIGURE_ONLY:-0} == 1 ]] && exit 0
  cmake --build $BUILD -j \${NJOBS:-32}
  cmake --install $BUILD > /dev/null
"
ls "$PREFIX/bin"
