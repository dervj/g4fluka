#!/usr/bin/env bash
# run_g4_job.sh -- Phase 0 HTCondor worker wrapper for one G4 job.
#
# Usage: run_g4_job.sh <tag> <mode> <coalesce 0|1> <heavyfrag 0|1> \
#                      <material W|BPE> <energy_MeV> <nevents> <seed1> <seed2>
#
#   mode: native | interface | interface_allhad (G4FLUKA_PHYSLIST values;
#         native = stock FTFP_BERT_HP from the same build_fluka binary).
#
# Inputs transferred by the submit file: g4fluka (build_fluka binary) and,
# for interface modes, fluka_runtime_*_core.tar.gz (FLUKA data the
# interface reads at run time). Output: out_<tag>.tar.gz with every CSV,
# the G4 log, /usr/bin/time stats and a provenance record.
#
# The job FAILS (non-zero exit) unless the log proves the requested
# physics was actually active -- the interface build silently falls back
# to stock FTFP_BERT_HP when misconfigured, so this is checked, not assumed.
set -euo pipefail

TAG=$1 MODE=$2 COAL=$3 HEAVY=$4 MAT=$5 E_MEV=$6 NEV=$7 SEED1=$8 SEED2=$9

G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
source "${G4INSTALL}/bin/geant4.sh" > /dev/null
export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

case "$MAT" in
  W)   G4MAT=Tungsten; THICK="50 cm" ;;
  BPE) G4MAT=BPE;      THICK="10.5 cm" ;;
  *) echo "unknown material $MAT" >&2; exit 2 ;;
esac

if [[ "$MODE" == native ]]; then
  unset G4FLUKA_PHYSLIST
else
  tar xzf fluka_runtime_*_core.tar.gz
  export PATH="$PWD/fluka/bin:$PATH" FLUKA_PATH="$PWD/fluka" FLUKADATA="$PWD/fluka/data"
  export G4FLUKA_PHYSLIST=$MODE G4FLUKA_COALESCE=$COAL G4FLUKA_HEAVYFRAG=$HEAVY
fi

mkdir -p work && cd work
cat > run.mac <<EOF
/det/setMaterial $G4MAT
/det/setThickness $THICK
/random/setSeeds $SEED1 $SEED2
/run/initialize
/beam/energy $E_MEV MeV
/run/beamOn $NEV
EOF

chmod +x ../g4fluka
/usr/bin/time -v ../g4fluka run.mac > g4.log 2> time.txt || { tail -50 g4.log; cat time.txt; exit 3; }

# Prove the physics configuration from the log itself.
if [[ "$MODE" == native ]]; then
  grep -q "running STOCK FTFP_BERT_HP" g4.log || { echo "native check failed" >&2; exit 4; }
else
  want_c=$([[ $COAL == 1 ]] && echo ON || echo OFF)
  want_h=$([[ $HEAVY == 1 ]] && echo ON || echo OFF)
  grep -q "FLUKA coalescence $want_c, heavy-fragment evaporation $want_h" g4.log \
    || { echo "interface flag check failed" >&2; exit 4; }
  if [[ "$MODE" == interface_allhad ]]; then
    grep -q "FLUKA inelastic swapped in for" g4.log || { echo "allhad check failed" >&2; exit 4; }
  fi
fi

{
  echo "tag=$TAG mode=$MODE coalesce=$COAL heavyfrag=$HEAVY"
  echo "material=$MAT energy_MeV=$E_MEV nevents=$NEV seeds=$SEED1,$SEED2"
  echo "g4fluka_commit=${G4FLUKA_COMMIT:-unknown} binary_md5=$(md5sum ../g4fluka | cut -d' ' -f1)"
  echo "host=$(hostname) date=$(date -Is)"
  grep -E "User time|System time|Elapsed|Maximum resident" time.txt
} > provenance.txt

tar czf "../out_${TAG}.tar.gz" ./*.csv g4.log time.txt provenance.txt run.mac
cd .. && rm -rf work fluka
