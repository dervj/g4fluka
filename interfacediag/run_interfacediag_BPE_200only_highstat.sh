#!/usr/bin/env bash
# Runs interfacediag_BPE_200only_highstat.mac (200 MeV, 5M events) against
# the G4_USE_FLUKA=1 build, writing CSVs into interfacediag/BPE105/ (cwd) --
# overwrites the thin-statistics 500k-event 200 MeV outputs from
# run_interfacediag_BPE_200_500only.sh with the higher-stat version.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export PATH="/scratch/jdervan/flukastudy/fluka4-5.2/bin:$PATH"
source /scratch/jdervan/flukastudy/FlukaInterface/env_FLUKA_G4_interface.sh > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export G4FLUKA_PHYSLIST=interface

cd /scratch/jdervan/flukastudy/g4fluka/interfacediag/BPE105
/scratch/jdervan/flukastudy/g4fluka/build_fluka/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/interfacediag/interfacediag_BPE_200only_highstat.mac \
    > interfacediag_BPE105_200only_highstat.out 2> interfacediag_BPE105_200only_highstat.err
echo "DONE exit=$?"
