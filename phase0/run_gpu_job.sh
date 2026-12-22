#!/usr/bin/env bash
# run_gpu_job.sh -- GPU test job for the Celeritas build of the unified
# configuration (phase0/CELERITAS.md). Runs in htc/rocky:9-cuda-12.6.0 (gpu.sub).
#
# Usage: run_gpu_job.sh <tag> <particle> <E_MeV> <seed1> <seed2> <passes> [material [thick_cm]]
#   material/thick: slab (default Tungsten 50).
#   passes: list joined by "+" (HTCondor job lists split on commas) of
#     KIND:PEREVENT:NEVENTS[:SLOTS[:ROUTE[:FLAGS]]], KIND one of
#       g4    plain Geant4 (CELER_DISABLE=1)
#       host  Celeritas on this node's CPU (CELER_DISABLE_DEVICE=1; default 2024 slots)
#       gpu   Celeritas on the GPU (default 65536 slots)
#     PEREVENT = /beam/perEvent (primaries per event; tallies stay per primary).
#     ROUTE = CelerRouter threshold T in MeV (gamma and e- below T, e+ below
#     T-1, to Celeritas; "inf" = no energy rule); empty = router default (6 MeV).
#     SLOTS may be empty to keep the default, e.g. gpu:1000:100::6.
#     FLAGS = dot-separated list (e.g. c100.at.nomesh), each one of:
#       at      /celer/device/actionTimes true (per-action GPU timers in
#               celeritas.out.json; adds synchronisation)
#       nosd    /celer/detector/enabled false (Celeritas returns no hits to
#               Geant4 scoring: upper bound on the cost of hit callbacks)
#       nomesh  G4FLUKA_NOMESH=1 (no slab mesh scorer, for Geant4 and
#               Celeritas alike; only the exit scorer remains, as in the
#               beamline run; needs a binary with that opt-in)
#       k6      G4FLUKA_KILLBELOW_MEV=6,6,5 (router mimic: sub-threshold e+-/gamma
#               killed; on a g4 pass its time over the plain g4 pass = 1 - f,
#               so the speed-up ceiling is measured on the same node)
#       c100    FLUKA BIB-production e+-/gamma thresholds (LineBuilder
#     lattice_v_0p8_EU_BIB_.inp, EMFCUT 100 keV): production cuts 100 keV
#     (set after /run/initialize; before it the physics list resets them),
#     /process/em/lowestElectronEnergy 100 keV, de-excitation respecting cuts,
#     and G4FLUKA_GAMMACUT_KEV=100 (needs a binary with that opt-in; photons
#     handed to Celeritas are not killed below 100 keV). E.g. gpu:1000:100::6:c100.
#     e.g. g4:1:2000+host:100:20+gpu:1:2000+gpu:1000:10:262144+gpu:1000:100::6
#   Every pass: unified config v114f (interface_allhad c0h0, NRESP71, capture
#   XS pr119, FLUKA photonuclear, general gamma process off), CelerRouter on,
#   same seeds. Passes run back to back on the same node so their timings
#   compare. Output directory per pass:
#   work/<KIND>_pe<PEREVENT>[_s<SLOTS>][_r<ROUTE>].
#
# Inputs (gpu.sub): g4fluka binary (build_g4v114u_celer_cuda), the Celeritas
# CUDA libraries tarball, fluka_runtime_*_core.tar.gz.
# Output: out_<tag>.tar.gz with one directory per pass (CSVs, logs, timing,
# celeritas.out.json) plus nvidia-smi output and a provenance record.
set -uo pipefail

TAG=$1 PART=$2 E=$3 S1=$4 S2=$5 PASSES=$6 MAT=${7:-Tungsten} THICK=${8:-50}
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
  grep -m1 "model name" /proc/cpuinfo; echo "nproc $(nproc)";
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader; } > provenance.txt 2>&1

TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
for spec in ${PASSES//[,+]/ }; do
  IFS=: read -r kind pe nev slots route cut <<< "$spec"
  [[ -n $pe && -n $nev ]] || fail "bad pass spec $spec" 2
  slotset=$slots
  case $kind in
    g4)   ENV=(CELER_DISABLE=1); slots=${slots:-64} ;;
    host) ENV=(CELER_DISABLE_DEVICE=1); slots=${slots:-2024} ;;
    gpu)  ENV=(); slots=${slots:-65536} ;;
    *) fail "unknown pass kind $kind" 2 ;;
  esac
  name=${kind}_pe${pe}; [[ -n $slotset ]] && name+=_s${slots}
  if [[ -n $route ]]; then
    name+=_r${route}
    [[ $route == inf ]] && rmev="1e+09,1e+09,1e+09" \
      || rmev=$(awk -v t="$route" 'BEGIN{e=t-1; if (e<0) e=0; printf "%g,%g,%g", t, t, e}')
    ENV+=(G4FLUKA_CELER_ROUTE_MEV=$rmev)
  fi
  PRE=""; POST=""
  for flag in ${cut//./ }; do
    name+=_$flag
    case $flag in
      c100)
        PRE+=$'/cuts/setLowEdge 100 keV\n/process/em/lowestElectronEnergy 100 keV\n'
        POST+=$'/run/setCutForAGivenParticle gamma 1 nm\n/run/setCutForAGivenParticle e- 1 nm\n/run/setCutForAGivenParticle e+ 1 nm\n/process/em/deexcitationIgnoreCut false\n'
        ENV+=(G4FLUKA_GAMMACUT_KEV=100) ;;
      at)     PRE+=$'/celer/device/actionTimes true\n' ;;
      nosd)   PRE+=$'/celer/detector/enabled false\n' ;;
      nomesh) ENV+=(G4FLUKA_NOMESH=1) ;;
      k6)     ENV+=(G4FLUKA_KILLBELOW_MEV=6,6,5) ;;  # router mimic: kill sub-threshold e+-/gamma (g4 passes; ceiling)
      *) fail "unknown flag $flag in $spec" 2 ;;
    esac
  done
  [[ -d $TOP/work/$name ]] && name+=_n${nev}   # same KIND/PEREVENT/SLOTS twice
  D=$TOP/work/$name; mkdir -p "$D"; cd "$D"
  cat > run.mac <<MAC
/control/verbose 2
/process/em/UseGeneralProcess false
/det/setMaterial $MAT
/det/setThickness $THICK cm
/random/setSeeds $S1 $S2
/celer/maxNumTracks $slots
/celer/maxInitializers $((slots*8))
$PRE
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
$POST
/beam/particle $PART
/beam/energy $E MeV
/beam/perEvent $pe
/run/beamOn $nev
MAC
  echo "[pass] $name $(date -Is)"
  rc=0
  { time env "${ENV[@]}" "$TOP/g4fluka" run.mac > g4.log 2> g4.err ; } 2> time.txt || rc=$?
  [[ $rc == 0 ]] || { tail -n 40 g4.log g4.err; fail "pass $name: g4fluka exited $rc" 3; }
  # Prove the configuration from the logs.
  grep -q "Geant4 version Name: geant4-11-04-patch-02" g4.log || fail "pass $name: G4 version" 4
  grep -q "FLUKA inelastic swapped in for" g4.log || fail "pass $name: interface not active" 4
  grep -q "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface" g4.log || fail "pass $name: photonuc" 4
  grep -q "primaries_per_event=$pe\$" g4.log || fail "pass $name: perEvent not applied" 4
  case $kind in
    g4)   grep -q "Disabling Celeritas offloading" g4.err || fail "pass $name: Celeritas not disabled" 4 ;;
    host) grep -q "Activating Celeritas version .* on CPU" g4.err || fail "pass $name: not on CPU" 4
          grep -q "celer-router active" g4.log || fail "pass $name: router not active" 4 ;;
    gpu)  grep -q "Activating Celeritas version .* on GPU" g4.err \
            || { grep -i activating g4.err; fail "pass $name: Celeritas not on the GPU" 4; }
          grep -q "celer-router active" g4.log || fail "pass $name: router not active" 4 ;;
  esac
  if [[ -n $route && $kind != g4 ]]; then
    grep -q "celer-router\] thresholds (MeV): gamma ${rmev%%,*}," g4.log || fail "pass $name: route $rmev not applied" 4
  fi
  if [[ .${cut:-}. == *.c100.* ]]; then
    grep -q "Lowest e+e- kinetic energy *100 keV" g4.log || fail "pass $name: e+- cut not applied" 4
    grep -q "De-excitation module ignores cuts *0" g4.log || fail "pass $name: de-excitation still ignores cuts" 4
  fi
  if [[ .${cut:-}. == *.nomesh.* ]]; then
    grep -q "G4FLUKA_NOMESH -- slab mesh scoring off" g4.log || fail "pass $name: nomesh not applied" 4
  fi
  grep "\[timing\]" g4.log
  cd "$TOP"
done
tar czf "out_${TAG}.tar.gz" work provenance.txt nvidia-smi.txt
