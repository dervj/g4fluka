#!/usr/bin/env bash
# Runs procdiag_BPE_lowE.mac (0.1/1/10 MeV, 500k events each) against the
# NATIVE (non-FLUKA) build/ binary, writing CSVs into procdiag/BPE105/
# (cwd), mirroring how procdiag_BPE.mac (50/200/500 MeV) was run. No
# interface (build_fluka/) run -- out of scope for this backfill, see
# interfacediag/analyze_photon_energy_integral.py docstring.
set -euo pipefail

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

cd /scratch/jdervan/flukastudy/g4fluka/procdiag/BPE105
/scratch/jdervan/flukastudy/g4fluka/build/g4fluka \
    /scratch/jdervan/flukastudy/g4fluka/procdiag/procdiag_BPE_lowE.mac \
    > procdiag_BPE105_lowE.out 2> procdiag_BPE105_lowE.err
echo "DONE exit=$?"
