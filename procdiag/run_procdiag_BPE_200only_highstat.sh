#!/usr/bin/env bash
# Runs procdiag_BPE_200only_highstat.mac (200 MeV, 5M events) against the
# NATIVE (non-FLUKA) build/ binary, writing CSVs into procdiag/BPE105/
# (cwd) -- overwrites the thin-statistics 500k-event 200 MeV outputs from
# run_procdiag_BPE_200_500only.sh with the higher-stat version (same tag,
# since the tag is material/thickness/energy-based, not event-count-based).
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd /scratch/jdervan/flukastudy/g4fluka/procdiag/BPE105
/scratch/jdervan/flukastudy/g4fluka/build/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/procdiag/procdiag_BPE_200only_highstat.mac \
    > procdiag_BPE105_200only_highstat.out 2> procdiag_BPE105_200only_highstat.err
echo "DONE exit=$?"
