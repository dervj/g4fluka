#!/usr/bin/env bash
# run_gpu_job.sh -- GPU test job for the Celeritas build of the unified
# configuration (phase0/CELERITAS.md). Runs in htc/rocky:9-cuda-12.6.0 (gpu.sub).
#
# Usage: run_gpu_job.sh <tag> <particle> <E_MeV> <nevents> <seed1> <seed2> <gpu_slots> <passes>
#   passes: list joined by "+" (HTCondor job lists split on commas), of
#     g4    plain Geant4 (CELER_DISABLE=1)
#     host  Celeritas on this node's CPU (CELER_DISABLE_DEVICE=1, 64 track slots)
#     gpu   Celeritas on the GPU (<gpu_slots> track slots)
#   Every pass: W 50 cm, unified config v114f (interface_allhad c0h0,
#   NRESP71, capture XS pr119, FLUKA photonuclear, general gamma process
#   off), CelerRouter on (default thresholds), same seeds. Passes run back to
#   back on the same node so their timings compare.
#
# Inputs (gpu.sub): g4fluka binary (build_g4v114u_celer_cuda), the Celeritas
# CUDA libraries tarball, fluka_runtime_*_core.tar.gz.
# Output: out_<tag>.tar.gz with one directory per pass (CSVs, logs, timing,
# celeritas.out.json) plus nvidia-smi output and a provenance record.
set -uo pipefail

TAG=$1 PART=$2 E=$3 NEV=$4 S1=$5 S2=$6 GSLOTS=$7 PASSES=$8
TOP=$PWD
LCGVIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt

site_fail() { echo "$1" | tee site_fail.txt >&2; tar czf "out_${TAG}.tar.gz" site_fail.txt; exit 99; }
fail() { echo "$1" >&2; tar czf "$TOP/out_${TAG}.tar.gz" -C "$TOP" --ignore-failed-read work provenance.txt nvidia-smi.txt 2>/dev/null; exit "$2"; }

nvidia-smi > nvidia-smi.txt 2>&1 || site_fail "nvidia-smi failed on $(hostname)"
set +u; source "$LCGVIEW/setup.sh" > /dev/null 2>&1 || site_fail "cannot source LCG_110a on $(hostname)"; set -u
tar xzf fluka_runtime_*_core.tar.gz || site_fail "cannot unpack FLUKA runtime"
tar xzf celeritas_*.tar.gz || site_fail "cannot unpack Celeritas libraries"
[[ -e g4fluka ]] || mv g4fluka*_* g4fluka
chmod +x g4fluka
export LD_LIBRARY_PATH="$TOP/celeritas/lib64:$LD_LIBRARY_PATH"
export PATH="$TOP/fluka/bin:$PATH" FLUKA_PATH="$TOP/fluka" FLUKADATA="$TOP/fluka/data"
export G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0
export G4FLUKA_CAPXS=pr119 G4FLUKA_PHOTONUC=fluka
{ echo "host $(hostname)"; echo "date $(date -Is)"; echo "commit ${G4FLUKA_COMMIT:-unknown}";
  echo "binary_md5 $(md5sum g4fluka | cut -c1-12)"; echo "args $*";
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; } > provenance.txt 2>&1

TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
for pass in ${PASSES//[,+]/ }; do
  D=$TOP/work/$pass; mkdir -p "$D"; cd "$D"
  case $pass in
    g4)   ENV=(CELER_DISABLE=1); SLOTS=64 ;;
    host) ENV=(CELER_DISABLE_DEVICE=1); SLOTS=64 ;;
    gpu)  ENV=(); SLOTS=$GSLOTS ;;
    *) fail "unknown pass $pass" 2 ;;
  esac
  cat > run.mac <<MAC
/control/verbose 2
/process/em/UseGeneralProcess false
/det/setMaterial Tungsten
/det/setThickness 50 cm
/random/setSeeds $S1 $S2
/celer/maxNumTracks $SLOTS
/celer/maxInitializers $((SLOTS*8))
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/beam/particle $PART
/beam/energy $E MeV
/run/beamOn $NEV
MAC
  rc=0
  { time env "${ENV[@]}" "$TOP/g4fluka" run.mac > g4.log 2> g4.err ; } 2> time.txt || rc=$?
  [[ $rc == 0 ]] || { tail -n 40 g4.log g4.err; fail "pass $pass: g4fluka exited $rc" 3; }
  # Prove the configuration from the logs.
  grep -q "Geant4 version Name: geant4-11-04-patch-02" g4.log || fail "pass $pass: G4 version" 4
  grep -q "FLUKA inelastic swapped in for" g4.log || fail "pass $pass: interface not active" 4
  grep -q "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface" g4.log || fail "pass $pass: photonuc" 4
  case $pass in
    g4)   grep -q "Disabling Celeritas offloading" g4.err || fail "pass g4: Celeritas not disabled" 4 ;;
    host) grep -q "Activating Celeritas version .* on CPU" g4.err || fail "pass host: not on CPU" 4
          grep -q "celer-router active" g4.log || fail "pass host: router not active" 4 ;;
    gpu)  grep -q "Activating Celeritas version .* on GPU" g4.err \
            || { grep -i activating g4.err; fail "pass gpu: Celeritas not on the GPU" 4; }
          grep -q "celer-router active" g4.log || fail "pass gpu: router not active" 4 ;;
  esac
  cd "$TOP"
done
tar czf "out_${TAG}.tar.gz" work provenance.txt nvidia-smi.txt
