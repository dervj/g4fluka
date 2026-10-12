#!/usr/bin/env bash
# Runs interfacediag_BPE_200_500only.mac (200/500 MeV, 500k events each)
# against the G4_USE_FLUKA=1 build, writing CSVs into interfacediag/BPE105/
# (cwd). See interfacediag_BPE_200_500only.mac header.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export PATH="/scratch/jdervan/flukastudy/fluka4-5.2/bin:$PATH"
source /scratch/jdervan/flukastudy/FlukaInterface/env_FLUKA_G4_interface.sh > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export G4FLUKA_PHYSLIST=interface

cd /scratch/jdervan/flukastudy/g4fluka/interfacediag/BPE105
/scratch/jdervan/flukastudy/g4fluka/build_fluka/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/interfacediag/interfacediag_BPE_200_500only.mac \
    > interfacediag_BPE105_200_500only.out 2> interfacediag_BPE105_200_500only.err
echo "DONE exit=$?"
