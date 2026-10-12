#!/usr/bin/env bash
# Resumes procdiag_W50.mac's native run for the 200/500 MeV points that
# never finished (session teardown killed the original mid-run -- see
# procdiag_W50_resume200_500.mac header). Writes into procdiag/W50/ (cwd),
# alongside the already-completed 10/50 MeV output from the original run.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd /scratch/jdervan/flukastudy/g4fluka/procdiag/W50
/scratch/jdervan/flukastudy/g4fluka/build/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/procdiag/procdiag_W50_resume200_500.mac \
    > procdiag_W50_resume200_500.out 2> procdiag_W50_resume200_500.err
echo "DONE exit=$?"
