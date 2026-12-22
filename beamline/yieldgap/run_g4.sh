#!/usr/bin/env bash
# run_g4.sh <mode full|fh> <sr 0|1> <offset> <n> <tag> [primaries=prim_hot.csv] [extra env...]
# G4 + interface beamline mode (unified config, FLUKA 100 keV cuts, fields), replaying the
# primaries list (G4FLUKA_BEAMLINE_PRIMARIES) from line <offset>. Per-step timers OFF.
# Template: ../runs/budget/run_one.sh (arm cut). CELERITAS_BIB_LOG.md Q25+.
set -euo pipefail
mode=$1 sr=$2 off=$3 n=$4 tag=$5 prim=${6:-prim_hot.csv}; shift 6 2>/dev/null || shift $#
extra="$*"
here=$(dirname "$(readlink -f "$0")")
bin=${G4BIN:-/scratch/jdervan/flukastudy/g4fluka/build_g4v114u_celer_syn/g4fluka}  # G4BIN overrides
d=$here/runs/$tag; mkdir -p "$d" && cd "$d"
prim=$(readlink -f "$here/$prim")
fh=""; [ "$mode" = fh ] && fh="G4FLUKA_BEAMLINE_FIRSTHIT=1"
syn=""; [ "$sr" = 1 ] && syn="G4FLUKA_BEAMLINE_SYNRAD=1"
cat > run.mac <<MAC
/control/verbose 2
/process/em/UseGeneralProcess false
/cuts/setLowEdge 100 keV
/process/em/lowestElectronEnergy 100 keV
/celer/maxNumTracks ${CELER_SLOTS:-64}
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/run/setCutForAGivenParticle gamma 1 nm
/run/setCutForAGivenParticle e- 1 nm
/run/setCutForAGivenParticle e+ 1 nm
/process/em/deexcitationIgnoreCut false
/random/setSeeds $((12345 + off)) $((67890 + 7 * off))
/run/beamOn $n
MAC
apptainer exec -B /cvmfs -B /scratch/jdervan/flukastudy /cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest bash -c '
  source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1
  export FLUKA_PATH=/scratch/jdervan/flukastudy/fluka4-5.2 FLUKADATA=/scratch/jdervan/flukastudy/fluka4-5.2/data PATH=/scratch/jdervan/flukastudy/fluka4-5.2/bin:$PATH
  export G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119 G4FLUKA_PHOTONUC=fluka
  export CELER_DISABLE=1 G4FLUKA_GAMMACUT_KEV=100 G4FLUKA_BEAMLINE_DUMP_S=120 '"$fh $syn $extra"'
  export G4FLUKA_BEAMLINE_PRIMARIES='"$prim"' G4FLUKA_BEAMLINE_PRIM_OFFSET='"$off"'
  export G4FLUKA_BEAMLINE_GDML=/scratch/jdervan/flukastudy/g4_neutrinocomparison/lattice_fix/mucoll_mdi_lattice_v0p8.gdml
  export G4FLUKA_BEAMLINE_FIELD=/scratch/jdervan/flukastudy/g4fluka/beamline/field_table.txt
  export G4FLUKA_BEAMLINE_TRAJ=/scratch/jdervan/flukastudy/bib_daniele/mucoll-mdi-simulation-lattice-0.8/fluka_inputs/run/TRAJb.dat
  { time '"$bin"' run.mac > g4.log 2> g4.err; } 2> time.txt
'
grep -E "^[0-9]" RunTiming_BIB_mu+.csv | sed "s/^/$tag: /"
