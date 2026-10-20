#!/usr/bin/env bash
# run_g4_job.sh -- Phase 0 HTCondor worker wrapper for one G4 job.
#
# Usage: run_g4_job.sh <tag> <mode> <coalesce 0|1> <heavyfrag 0|1> \
#                      <material W|BPE> <energy_MeV> <nevents> <seed1> <seed2> \
#                      [photevap 0|1]
#
#   photevap=1: ParticleHP capture gammas from G4PhotonEvaporation
#   (/process/had/particle_hp/use_photo_evaporation true), which conserves
#   energy per capture; the default G4NDL-data final states do not (W:
#   4.88 vs 6.25 MeV per capture, FLUKA 6.29).
#
#   mode: native | interface | interface_allhad (G4FLUKA_PHYSLIST values;
#         native = stock FTFP_BERT_HP from the same build_fluka binary).
#
# Inputs transferred by the submit file: g4fluka (build_fluka binary) and,
# for interface modes, fluka_runtime_*_core.tar.gz (FLUKA data the
# interface reads at run time). Output: out_<tag>.tar.gz with every CSV,
# the G4 log, timing and a provenance record. A failed job still returns
# out_<tag>.tar.gz with whatever logs exist, so failures can be diagnosed.
#
# The job FAILS (non-zero exit) unless the log proves the requested
# physics was actually active -- the interface build silently falls back
# to stock FTFP_BERT_HP when misconfigured, so this is checked, not assumed.
set -euo pipefail

TAG=$1 MODE=$2 COAL=$3 HEAVY=$4 MAT=$5 E_MEV=$6 NEV=$7 SEED1=$8 SEED2=$9 PHOTEVAP=${10:-0}

# Exit 99 = worker/site problem (e.g. CVMFS I/O error): the submit file
# retries these on a different machine. A note is still returned so the
# job isn't held for a missing output file.
site_fail() { echo "$1" | tee site_fail.txt >&2; tar czf "out_${TAG}.tar.gz" site_fail.txt; exit 99; }

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null 2>&1 || site_fail "cannot source Geant4 from CVMFS on $(hostname)"
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

case "$MAT" in
  W)   G4MAT=Tungsten; THICK="50 cm" ;;
  BPE) G4MAT=BPE;      THICK="10.5 cm" ;;
  *) echo "unknown material $MAT" >&2; exit 2 ;;
esac

if [[ "$MODE" == native ]]; then
  unset G4FLUKA_PHYSLIST
else
  tar xzf fluka_runtime_*_core.tar.gz || site_fail "cannot unpack FLUKA runtime on $(hostname)"
  export PATH="$PWD/fluka/bin:$PATH" FLUKA_PATH="$PWD/fluka" FLUKADATA="$PWD/fluka/data"
  export G4FLUKA_PHYSLIST=$MODE G4FLUKA_COALESCE=$COAL G4FLUKA_HEAVYFRAG=$HEAVY
fi

mkdir -p work && cd work
PE_CMD=""
[[ "$PHOTEVAP" == 1 ]] && PE_CMD="/process/had/particle_hp/use_photo_evaporation true"
# /control/verbose 2 echoes each command into g4.log, so the photon-
# evaporation setting can be checked from the log below.
cat > run.mac <<EOF
/control/verbose 2
/det/setMaterial $G4MAT
/det/setThickness $THICK
/random/setSeeds $SEED1 $SEED2
/run/initialize
$PE_CMD
/beam/energy $E_MEV MeV
/run/beamOn $NEV
EOF

# Return logs even on failure (HTCondor otherwise holds the job with nothing).
fail() { echo "$1" >&2; tar czf "../out_${TAG}.tar.gz" --ignore-failed-read g4.log g4.err time.txt run.mac 2>/dev/null; exit "$2"; }

# bash's time builtin: /usr/bin/time is missing on some OSPool workers.
TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
# The binary arrives as g4fluka_<md5> (OSDF name); normalise it.
[[ -e ../g4fluka ]] || mv ../g4fluka_* ../g4fluka
chmod +x ../g4fluka
rc=0
{ time ../g4fluka run.mac > g4.log 2> g4.err ; } 2> time.txt || rc=$?
[[ $rc == 0 ]] || { tail -50 g4.log g4.err; fail "g4fluka exited $rc" 3; }

# Prove the physics configuration from the log itself.
if [[ "$PHOTEVAP" == 1 ]]; then
  grep -q "^/process/had/particle_hp/use_photo_evaporation true" g4.log || fail "photevap check failed" 4
else
  ! grep -q "use_photo_evaporation" g4.log || fail "photevap unexpectedly set" 4
fi
if [[ "$MODE" == native ]]; then
  grep -q "running STOCK FTFP_BERT_HP" g4.log || fail "native check failed" 4
else
  want_c=$([[ $COAL == 1 ]] && echo ON || echo OFF)
  want_h=$([[ $HEAVY == 1 ]] && echo ON || echo OFF)
  grep -q "FLUKA coalescence $want_c, heavy-fragment evaporation $want_h" g4.log \
    || fail "interface flag check failed" 4
  if [[ "$MODE" == interface_allhad ]]; then
    grep -q "FLUKA inelastic swapped in for" g4.log || fail "allhad check failed" 4
  fi
fi

{
  echo "tag=$TAG mode=$MODE coalesce=$COAL heavyfrag=$HEAVY photevap=$PHOTEVAP"
  echo "material=$MAT energy_MeV=$E_MEV nevents=$NEV seeds=$SEED1,$SEED2"
  echo "g4fluka_commit=${G4FLUKA_COMMIT:-unknown} binary_md5=$(md5sum ../g4fluka | cut -d' ' -f1)"
  echo "host=$(hostname) date=$(date -Is)"
  cat time.txt
} > provenance.txt

tar czf "../out_${TAG}.tar.gz" ./*.csv g4.log g4.err time.txt provenance.txt run.mac
cd .. && rm -rf work fluka fluka_runtime_*.tar.gz
