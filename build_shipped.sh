#!/usr/bin/env bash
# build_shipped.sh -- diagnostic build: the FLUKA interface's own example physics
# list (G4_HP_CernFLUKAHadronInelastic_PhysicsList) as shipped with Geant4 11.4.2,
# generated into build_shipped/gen/ with only the class renamed (ShippedFlukaList)
# and its two flag constants (coalescence, heavy-fragment evaporation) set false.
# Run with G4FLUKA_PHYSLIST=interface_shipped (PAPER_SPLIT_ROADMAP.md). From the
# build_g4v114u.sh original:
# FLUKA interface + prompt/delayed tagging + G4FLUKA_CAPXS; config
# allhad_c0h0_v114u, phase0/W_DECAY_EDEP.md). Same link line as
# build_g4v114_fluka.sh, but never runs make in the shared FlukaInterface_v114
# (only sources its env). From the original: batch-only g4fluka WITH the FLUKA.CERN interface
# against Geant4 11.4.2 (LCG_110a), for the 11.4.2 production grid. Output:
# build_shipped/g4fluka (native and interface modes, like build_fluka).
#
# The interface is the one shipped with Geant4 11.4.2 (FlukaCern-V11-03-04:
# projectile-direction fix V11-02-01, FLUKA 4-5.x COMMON blocks V11-03-02),
# copied from CVMFS to ../FlukaInterface_v114 and built there against
# ../fluka4-5.2. The shared FLUKA library is only checked, not rebuilt.
# Same geant4-config route as build_g4v114.sh (LCG's Geant4Config.cmake
# needs X11/Motif headers that neither this node nor the image has).
#
# Runs inside the OSPool EL9 image -- the same one the jobs run in:
#   bash build_shipped.sh
set -euo pipefail
cd "$(dirname "$0")"
TOP=$(cd .. && pwd)
IMAGE=/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest
VIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
G4EX=/cvmfs/sft.cern.ch/lcg/releases/Geant4/11.4.2-3e5c4/x86_64-el9-gcc13-opt/share/Geant4/examples/extended/hadronic/FlukaCern/FlukaInterface
FI=$TOP/FlukaInterface_v114
[[ -f $FI/env_FLUKA_G4_interface.sh ]] || { echo "no built FlukaInterface_v114" >&2; exit 1; }
mkdir -p build_shipped
mkdir -p build_shipped/gen
SRC=$FI/source/fluka_G4_physics_list/G4_HP_CernFLUKAHadronInelastic_PhysicsList
for ext in hh cc; do
  sed -e 's/G4_HP_CernFLUKAHadronInelastic_PhysicsList/ShippedFlukaList/g' \
      -e 's/G4_HP_CERNFLUKAHADRONINELASTIC_PHYSICSLIST_HH/SHIPPEDFLUKALIST_HH/' \
      -e 's/activateCoalescence = true;/activateCoalescence = false;/' \
      -e 's/activateHeavyFragmentsEvaporation = true;/activateHeavyFragmentsEvaporation = false;/' \
      $SRC.$ext > build_shipped/gen/ShippedFlukaList.$ext
done
diff $SRC.cc build_shipped/gen/ShippedFlukaList.cc || true   # the only changes

apptainer exec -B /cvmfs -B "$TOP" "$IMAGE" bash -c "
  source $VIEW/setup.sh > /dev/null 2>&1   # not nounset-clean
  set -euo pipefail
  [[ \$(geant4-config --version) == 11.4.2 ]] || { echo 'not Geant4 11.4.2' >&2; exit 1; }
  export PATH=$TOP/fluka4-5.2/bin:\$PATH
  set +u; source $FI/env_FLUKA_G4_interface.sh > /dev/null; set -u
  [[ \"\$FLUKAInterface_LIBRARIES\" == *FlukaInterface_v114/* ]] || { echo 'interface env not from FlukaInterface_v114' >&2; exit 1; }
  INC=\$(for d in \$FLUKAInterface_INCLUDE_DIR; do printf -- ' -I%s' \$d; done)
  CXXFLAGS=\"\$(geant4-config --cflags) -std=c++17 -O2 -DG4FLUKA_BATCH -DG4_USE_FLUKA -DG4FLUKA_SHIPPED -Iinclude -Ibuild_shipped/gen \$INC\"
  LIBS=\"\$(geant4-config --libs-without-gui | sed 's/ -lG4interfaces//') \$(ls \$(dirname \$(command -v geant4-config))/../lib/libxerces-c-3*.so | head -1)\"  # xerces: GDML (beamline mode)
  for f in src/*.cc g4fluka.cc build_shipped/gen/ShippedFlukaList.cc; do
    o=build_shipped/\$(basename \${f%.cc}).o
    g++ \$CXXFLAGS -c \$f -o \$o &
  done
  wait
  g++ -o build_shipped/g4fluka build_shipped/*.o \$FLUKAInterface_LIBRARIES \$LIBS \
      -Wl,-rpath-link,\$(geant4-config --prefix)/lib64
"
ls -l build_shipped/g4fluka
md5sum build_shipped/g4fluka
