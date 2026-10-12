#!/usr/bin/env bash
# Runs procdiag_BPE_200_500only.mac (200/500 MeV, 500k events each) against
# the NATIVE (non-FLUKA) build/ binary, writing CSVs into procdiag/BPE105/
# (cwd). See procdiag_BPE_200_500only.mac header.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd /scratch/jdervan/flukastudy/g4fluka/procdiag/BPE105
/scratch/jdervan/flukastudy/g4fluka/build/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/procdiag/procdiag_BPE_200_500only.mac \
    > procdiag_BPE105_200_500only.out 2> procdiag_BPE105_200_500only.err
echo "DONE exit=$?"
