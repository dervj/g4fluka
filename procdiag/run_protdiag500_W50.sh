#!/usr/bin/env bash
# Runs protdiag500_W50.mac (500 MeV only, 50000 events) against the
# NATIVE (non-FLUKA) build/ binary, writing CSVs into
# procdiag/W50_protdiag500/ (cwd) -- separate from procdiag/W50/ so the
# existing full-500k-event published numbers there stay untouched.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd /scratch/jdervan/flukastudy/g4fluka/procdiag/W50_protdiag500
/scratch/jdervan/flukastudy/g4fluka/build/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/procdiag/protdiag500_W50.mac \
    > protdiag500_W50.out 2> protdiag500_W50.err
echo "DONE exit=$?"
