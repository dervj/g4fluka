#!/usr/bin/env bash
# Runs procdiag_W50.mac (10/50/200/500 MeV, 500k events each) against the
# NATIVE (non-FLUKA) build/ binary, writing CSVs into procdiag/W50/ (cwd),
# mirroring how procdiag_BPE.mac / kesplit_BPE.mac were run.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd /scratch/jdervan/flukastudy/g4fluka/procdiag/W50
/scratch/jdervan/flukastudy/g4fluka/build/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/procdiag/procdiag_W50.mac \
    > procdiag_W50.out 2> procdiag_W50.err
echo "DONE exit=$?"
