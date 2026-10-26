#!/usr/bin/env bash
# build_dirfix.sh -- g4fluka (Geant4 11.2.0, FLUKA interface) with the
# interface's projectile-direction fix backported, for the phase0 campaign
# dirfix. Output: build_dirfix/g4fluka.
#
# Our FlukaInterface is the copy shipped with Geant4 11.2.0
# (FlukaCern-V11-01-00). It passes the projectile's lab direction to FLUKA,
# and G4HadronicProcess::FillResult then rotates the final state to the lab
# again, so every interface interaction of a projectile not moving along +z
# is rotated twice. FlukaCern-V11-02-01 (Geant4 11.3) fixed this;
# phase0/patches/fluka_interface_dirfix.patch is that change.
#
# The patched interface is a copy (../FlukaInterface_dirfix); the original
# and build_fluka are untouched. The shared FLUKA library is only checked,
# not rebuilt (libfluka_no_random.a is newer than libfluka.a).
#   bash build_dirfix.sh
set -euo pipefail
cd "$(dirname "$0")"
TOP=$(cd .. && pwd)
G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
export PATH="$TOP/fluka4-5.2/bin:$G4INSTALL/bin:$PATH"
set +u
source "$G4INSTALL/bin/geant4.sh" > /dev/null
set -u

if [[ ! -d "$TOP/FlukaInterface_dirfix" ]]; then
  cp -a "$TOP/FlukaInterface" "$TOP/FlukaInterface_dirfix"
  rm "$TOP/FlukaInterface_dirfix/env_FLUKA.sh" "$TOP/FlukaInterface_dirfix/env_FLUKA_G4_interface.sh"
  patch -d "$TOP/FlukaInterface_dirfix" -p1 < phase0/patches/fluka_interface_dirfix.patch
fi
make -C "$TOP/FlukaInterface_dirfix" env interface
set +u
source "$TOP/FlukaInterface_dirfix/env_FLUKA_G4_interface.sh" > /dev/null
set -u
[[ "$FLUKAInterface_LIBRARIES" == *FlukaInterface_dirfix/obj/interface/fluka_interface.o* ]] \
  || { echo "env does not point at FlukaInterface_dirfix" >&2; exit 1; }

mkdir -p build_dirfix
cd build_dirfix
cmake .. -DGeant4_DIR="$G4INSTALL/lib64/cmake/Geant4" -DG4_USE_FLUKA=1
make -j16
md5sum g4fluka
