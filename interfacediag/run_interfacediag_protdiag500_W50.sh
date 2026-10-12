#!/usr/bin/env bash
# Runs interfacediag_protdiag500_W50.mac (500 MeV only, 50000 events)
# against the G4_USE_FLUKA=1 build, writing CSVs into
# interfacediag/W50_protdiag500/ (cwd) -- separate from interfacediag/W50/
# so the existing full-500k-event published numbers there stay untouched.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export PATH="/scratch/jdervan/flukastudy/fluka4-5.2/bin:$PATH"
source /scratch/jdervan/flukastudy/FlukaInterface/env_FLUKA_G4_interface.sh > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export G4FLUKA_PHYSLIST=interface

cd /scratch/jdervan/flukastudy/g4fluka/interfacediag/W50_protdiag500
/scratch/jdervan/flukastudy/g4fluka/build_fluka/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/interfacediag/interfacediag_protdiag500_W50.mac \
    > interfacediag_protdiag500_W50.out 2> interfacediag_protdiag500_W50.err
echo "DONE exit=$?"
