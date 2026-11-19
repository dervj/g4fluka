#!/usr/bin/env bash
# run_g4_job.sh -- Phase 0 HTCondor worker wrapper for one G4 job.
#
# Usage: run_g4_job.sh <tag> <mode> <coalesce 0|1> <heavyfrag 0|1> \
#                      <material W|BPE|Pb208> <energy_MeV> <nevents> <seed1> <seed2> \
#                      [photevap 0|1] [particle] [g4opts]
#
#   photevap=1: ParticleHP capture gammas from G4PhotonEvaporation
#   (/process/had/particle_hp/use_photo_evaporation true), which conserves
#   energy per capture; the default G4NDL-data final states do not (W:
#   4.88 vs 6.25 MeV per capture, FLUKA 6.29).
#
#   particle: G4 beam particle (default neutron; gamma / e- / e+ for the
#   photonuclear study, phase0/PHOTONUCLEAR_HANDOFF.md).
#   g4opts: "-" (none) or comma-separated pre-init switches (photonuclear
#   sensitivity variants):
#     nogp  /process/em/UseGeneralProcess false -- G4GammaGeneralProcess
#           (the 11.2 default) never samples photonNuclear above 100 MeV
#     pnxs  /physics_lists/em/UseGammaNuclearXS false -- photonNuclear uses
#           G4PhotoNuclearCrossSection instead of GammaNuclearXS
#           (G4PARTICLEXS), whose W GDR is ~2x FLUKA's
#     nresp71  /process/had/particle_hp/use_NRESP71_model true -- ParticleHP
#           breaks up the carbon levels flagged LR>0 (3 alpha, 9Be* -> n) instead
#           of emitting gammas from the legacy Gammas/ tables (off by default;
#           BPE_SHARED_EXCESS.md). Set after /run/initialize, like the next one.
#     nordm  /process/inactivate RadioactiveDecay -- prompt-only scoring, as
#           the FLUKA reference (no RADDECAY); BdxPhot has no time cut.
#           Superseded by the *Prompt_*.csv scorers (TrackingAction.hh): in W
#           it also drops isomer energy FLUKA emits promptly (W_DECAY_EDEP.md)
#     capxs  G4FLUKA_CAPXS=hp: nCapture gets CaptureIsoSelectXS on top, so the
#           capturing isotope is weighted by its cross section (stock
#           G4NeutronHPCaptureData gives every isotope the element value);
#           the element capture rate stays stock (W_DECAY_EDEP.md)
#     capxs119  G4FLUKA_CAPXS=pr119: instead, the upstream fix (Geant4 PR #119,
#           Bugzilla #2782; src/NeutronHPCaptureDataPR119.cc) on top of nCapture
#     pnfluka  G4FLUKA_PHOTONUC=fluka: gamma photonNuclear from the FLUKA
#           interface (FLUKAInelasticScatteringXS + FLUKANuclearInelasticModel;
#           g4fluka.cc FlukaPhotoNuclear), interface modes only. Implies nogp
#           (/process/em/UseGeneralProcess false): with the general process,
#           photonNuclear lives inside it and cannot be replaced. Same switch as
#           run_pnfluka_local.sh (campaign pnfluka_v114p); the paper's unified
#           configuration for every beam since 2026-11-16 (config allhad_c0h0_v114f)
#     v114u  not a switch: run build_g4v114u.sh's binary (11.4.2 + prompt
#           tagging + CAPXS), chosen by g4.sub G4V114U=1; with g4v114
#     g4v114  not a switch: run the Geant4 11.4.2 binary
#           (build_g4v114_fluka.sh, LCG_110a; native and interface modes)
#           instead of 11.2.0, chosen by g4.sub G4V114=1
#     eloff  G4FLUKA_ELASTIC_OFF=1: hadron elastic off (all hadrons and ions,
#           all energies; neutrons only above 20 MeV, NeutronHP elastic stays),
#           as FLUKA's THRESHOLd 0 0 2.0 (fluka_reference run_case.sh -p eloff).
#           Diagnostic for R4 (W_ELASTIC.md); needs build_eloff.sh's binary,
#           chosen by g4.sub ELOFF=1 (with G4V114=1 G4V114U=1)
#     thin  2 mm slab instead of 50 cm (W or Pb208; Pb208 = pure 208Pb, needs thin): thin-W elastic angular test
#           (R4, W_ELASTIC.md); fluka_reference run_case.sh -T 0.2
#     yfwd  G4FLUKA_YLDFWD: YldNFwd_*.csv, exiting neutrons with KE in
#           [0.9 E, E + 0.5 MeV) in 0.5 deg bins 0-60 deg (= run_case.sh -Y)
#     eldiff / ellhep  G4FLUKA_NELMODEL=diffuse / lhep: the neutron hadElastic
#           model above 19.5 MeV (stock hElasticCHIPS) replaced by
#           G4DiffuseElastic / G4HadronElastic; Z >= 2 targets only (W_ELASTIC.md)
#     dirfix  not a switch: the binary is build_dirfix.sh's (11.2.0, FLUKA
#           interface with the FlukaCern-V11-02-01 direction fix), chosen
#           by g4.sub DIRFIX=1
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
PART=${11:-neutron} G4OPTS=${12:--}
NOGP=0 PNXS=0 G4V114=0 NRESP=0 NORDM=0 CAPXS=0 ELOFF=0 THIN=0 YFWD=0 NELM= PNF=0 NOHP=0
for o in ${G4OPTS//,/ }; do
  case "$o" in
    -) ;;
    nogp) NOGP=1 ;;
    pnxs) PNXS=1 ;;
    nresp71) NRESP=1 ;;
    nordm) NORDM=1 ;;
    g4v114) G4V114=1 ;;
    capxs) CAPXS=1 ;;
    capxs119) CAPXS=2 ;;
    eloff) ELOFF=1 ;;
    thin) THIN=1 ;;
    yfwd) YFWD=1 ;;
    eldiff) NELM=diffuse ;;
    ellhep) NELM=lhep ;;
    pnfluka) PNF=1 NOGP=1 ;;
    nohp) NOHP=1 ;;
    v114u) ;;
    dirfix) ;;
    *) echo "unknown g4opt $o" >&2; exit 2 ;;
  esac
done

# Exit 99 = worker/site problem (e.g. CVMFS I/O error): the submit file
# retries these on a different machine. A note is still returned so the
# job isn't held for a missing output file.
site_fail() { echo "$1" | tee site_fail.txt >&2; tar czf "out_${TAG}.tar.gz" site_fail.txt; exit 99; }

if [[ "$G4V114" == 1 ]]; then
  # Geant4 11.4.2: batch-only binary built against LCG_110a by
  # build_g4v114_fluka.sh, run inside the OSPool EL9 image (g4.sub G4V114=1).
  LCGVIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
  set +u   # the LCG view's setup.sh is not nounset-clean
  source "$LCGVIEW/setup.sh" > /dev/null 2>&1 || site_fail "cannot source LCG_110a from CVMFS on $(hostname)"
  set -u
  G4VERSION="geant4-11-04-patch-02"
else
  G4INSTALL=/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-11.2.0-gb5ve6rbe4ru5cglgtbnzh3xhjeejczd
  source "${G4INSTALL}/bin/geant4.sh" > /dev/null 2>&1 || site_fail "cannot source Geant4 from CVMFS on $(hostname)"
  export LD_LIBRARY_PATH="${G4INSTALL}/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  G4VERSION="geant4-11-02 "
fi

case "$MAT" in
  W)   G4MAT=Tungsten; THICK="50 cm" ;;
  BPE) G4MAT=BPE;      THICK="10.5 cm" ;;
  Pb208) G4MAT=Pb208;  THICK="" ;;
  *) echo "unknown material $MAT" >&2; exit 2 ;;
esac
if [[ "$THIN" == 1 ]]; then
  [[ "$MAT" == W || "$MAT" == Pb208 ]] || { echo "thin is W or Pb208 only" >&2; exit 2; }
  THICK="0.2 cm"
fi
[[ -n "$THICK" ]] || { echo "$MAT needs thin" >&2; exit 2; }

if [[ "$MODE" == native ]]; then
  unset G4FLUKA_PHYSLIST
else
  tar xzf fluka_runtime_*_core.tar.gz || site_fail "cannot unpack FLUKA runtime on $(hostname)"
  export PATH="$PWD/fluka/bin:$PATH" FLUKA_PATH="$PWD/fluka" FLUKADATA="$PWD/fluka/data"
  export G4FLUKA_PHYSLIST=$MODE G4FLUKA_COALESCE=$COAL G4FLUKA_HEAVYFRAG=$HEAVY
fi

# nohp: stock FTFP_BERT (G4FLUKA_NOHP=1, build_nohp.sh binary); native only.
# NRESP71 and the capture XS sets are NeutronHP-only, so they are refused.
if [[ "$NOHP" == 1 ]]; then
  [[ "$MODE" == native && "$NRESP" == 0 && "$CAPXS" == 0 ]] || { echo "nohp is native only, without nresp71/capxs" >&2; exit 2; }
  export G4FLUKA_NOHP=1
else
  unset G4FLUKA_NOHP
fi
case "$CAPXS" in
  1) export G4FLUKA_CAPXS=hp ;;
  2) export G4FLUKA_CAPXS=pr119 ;;
  *) unset G4FLUKA_CAPXS ;;
esac
[[ "$ELOFF" == 1 ]] && export G4FLUKA_ELASTIC_OFF=1 || unset G4FLUKA_ELASTIC_OFF
if [[ "$YFWD" == 1 ]]; then
  export G4FLUKA_YLDFWD=$(awk -v e="$E_MEV" 'BEGIN{printf "%.8g,%.8g", 0.9*e/1000, (e+0.5)/1000}')
else
  unset G4FLUKA_YLDFWD
fi
[[ -n "$NELM" ]] && export G4FLUKA_NELMODEL=$NELM || unset G4FLUKA_NELMODEL
if [[ "$PNF" == 1 ]]; then
  [[ "$MODE" != native ]] || { echo "pnfluka needs an interface mode" >&2; exit 2; }
  export G4FLUKA_PHOTONUC=fluka
else
  unset G4FLUKA_PHOTONUC
fi

mkdir -p work && cd work
PE_CMD=""
[[ "$PHOTEVAP" == 1 ]] && PE_CMD="/process/had/particle_hp/use_photo_evaporation true"
# Post-init: these UI commands only exist once the physics is built.
POSTINIT=""
[[ "$NRESP" == 1 ]] && POSTINIT+="/process/had/particle_hp/use_NRESP71_model true"$'\n'
[[ "$NORDM" == 1 ]] && POSTINIT+="/process/inactivate RadioactiveDecay"$'\n'
# Pre-init: EM parameters / G4EmExtraPhysics read these at construction.
PREINIT=""
[[ "$NOGP" == 1 ]] && PREINIT+="/process/em/UseGeneralProcess false"$'\n'
[[ "$PNXS" == 1 ]] && PREINIT+="/physics_lists/em/UseGammaNuclearXS false"$'\n'
# /control/verbose 2 echoes each command into g4.log, so the photon-
# evaporation setting can be checked from the log below.
cat > run.mac <<EOF
/control/verbose 2
$PREINIT/det/setMaterial $G4MAT
/det/setThickness $THICK
/random/setSeeds $SEED1 $SEED2
/run/initialize
$PE_CMD
$POSTINIT/beam/particle $PART
/beam/energy $E_MEV MeV
/run/beamOn $NEV
EOF

# Return logs even on failure (HTCondor otherwise holds the job with nothing).
fail() { echo "$1" >&2; tar czf "../out_${TAG}.tar.gz" --ignore-failed-read g4.log g4.err time.txt run.mac 2>/dev/null; exit "$2"; }

# bash's time builtin: /usr/bin/time is missing on some OSPool workers.
TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
# The binary arrives as g4fluka_<md5> or g4fluka114_<md5> (OSDF name); normalise it.
[[ -e ../g4fluka ]] || mv ../g4fluka*_* ../g4fluka
chmod +x ../g4fluka
rc=0
{ time ../g4fluka run.mac > g4.log 2> g4.err ; } 2> time.txt || rc=$?
[[ $rc == 0 ]] || { tail -n 50 g4.log g4.err || true; fail "g4fluka exited $rc" 3; }

# Prove the physics configuration from the log itself.
grep -q "Geant4 version Name: $G4VERSION" g4.log || fail "Geant4 version check failed (want $G4VERSION)" 4
if [[ "$PHOTEVAP" == 1 ]]; then
  grep -q "^/process/had/particle_hp/use_photo_evaporation true" g4.log || fail "photevap check failed" 4
else
  ! grep -q "use_photo_evaporation" g4.log || fail "photevap unexpectedly set" 4
fi
grep -q "^/beam/particle $PART\$" g4.log || fail "beam particle check failed" 4
# photonNuclear cross-section data set, from the hadronic process summary
want_xs=$([[ $PNF == 1 ]] && echo FLUKAInelasticScatteringXS || { [[ $PNXS == 1 ]] && echo PhotoNuclearXS || echo GammaNuclearXS; })
grep -A6 "Hadronic Processes for gamma" g4.log | grep -q "Cr_sctns: *$want_xs:" \
  || fail "photonNuclear cross-section check failed (want $want_xs)" 4
grep -q "^Use general process  *$((1 - NOGP))\$" g4.log || fail "general-process check failed" 4
if [[ "$PNF" == 1 ]]; then
  grep -q "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface" g4.log \
    && grep -A3 "Hadronic Processes for gamma" g4.log | grep -q "Model: *FLUKANuclearInelasticModel:" \
    || fail "pnfluka check failed" 4
else
  ! grep -q "G4FLUKA_PHOTONUC=fluka" g4.log || fail "pnfluka unexpectedly active" 4
fi
if [[ "$NOHP" == 1 ]]; then
  # no ParticleHP anywhere: neither the HP parameter dump nor any HP model/XS
  ! grep -v "G4FLUKA_NOHP=1" g4.log | grep -q "NeutronHP\|ParticleHP" || fail "nohp check failed (HP present)" 4
else
  grep -q "Use NRESP71Model  *$NRESP\$" g4.log || fail "NRESP71 check failed (want $NRESP)" 4
fi
if [[ "$NORDM" == 1 ]]; then
  grep -q "^/process/inactivate RadioactiveDecay\$" g4.log || fail "RadioactiveDecay inactivation check failed" 4
  ! grep -q -i "illegal process" g4.log || fail "RadioactiveDecay inactivation rejected" 4
elif [[ "$NOHP" == 1 ]]; then
  # stock FTFP_BERT registers no RadioactiveDecay (only the _HP lists do)
  ! grep -q "Process: RadioactiveDecay" g4.log || fail "RadioactiveDecay unexpectedly registered (nohp)" 4
else
  grep -q "Process: RadioactiveDecay" g4.log || fail "RadioactiveDecay not registered" 4
fi
# capture cross section: with capxs the per-isotope set leads the nCapture list
first_cap=$(grep -A6 "Process: nCapture" g4.log | grep -m1 "Cr_sctns:" | awk '{print $2}')
if [[ "$CAPXS" == 1 ]]; then
  grep -q "G4FLUKA_CAPXS=hp -- capture isotope by cross section" g4.log && [[ "$first_cap" == CaptureIsoSelectXS: ]] \
    || fail "capxs check failed (first nCapture XS: $first_cap)" 4
elif [[ "$CAPXS" == 2 ]]; then
  grep -q "G4FLUKA_CAPXS=pr119 -- capture isotope by cross section" g4.log && [[ "$first_cap" == NeutronHPCaptureXS_PR119: ]] \
    || fail "capxs119 check failed (first nCapture XS: $first_cap)" 4
else
  [[ "$first_cap" != CaptureIsoSelectXS: && "$first_cap" != NeutronHPCaptureXS_PR119: ]] || fail "capxs unexpectedly active" 4
fi
if [[ "$ELOFF" == 1 ]]; then
  grep -q "G4FLUKA_ELASTIC_OFF=1 -- hadron elastic off" g4.log \
    && grep -q "ElasticOff: neutron hadElastic zero above 20 MeV" g4.log || fail "eloff check failed" 4
else
  ! grep -q "ElasticOff:" g4.log || fail "eloff unexpectedly active" 4
fi
grep -q "^/det/setThickness $THICK\$" g4.log || fail "thickness check failed (want $THICK)" 4
if [[ "$MAT" == Pb208 ]]; then
  grep -q "DetectorConstruction: slab material FlukaPb208" g4.log || fail "Pb208 material check failed" 4
fi
if [[ "$YFWD" == 1 ]]; then
  grep -q "SteppingAction: YldNFwd neutron window \[" g4.log && ls YldNFwd_*.csv > /dev/null 2>&1 || fail "yfwd check failed" 4
else
  ! grep -q "YldNFwd" g4.log || fail "yfwd unexpectedly active" 4
fi
case "$NELM" in
  diffuse) grep -q "NeutronElasticModel: hElasticCHIPS disabled; DiffuseElastic 19.5 MeV" g4.log || fail "eldiff check failed" 4 ;;
  lhep)    grep -q "NeutronElasticModel: hElasticCHIPS disabled; hElasticLHEP 19.5 MeV" g4.log || fail "ellhep check failed" 4 ;;
  *)       ! grep -q "NeutronElasticModel:" g4.log || fail "neutron elastic model unexpectedly replaced" 4 ;;
esac
if [[ "$MODE" == native ]]; then
  if [[ "$NOHP" == 1 ]]; then
    grep -q "G4FLUKA_NOHP=1 -- running STOCK FTFP_BERT (no NeutronHP" g4.log || fail "native nohp check failed" 4
  else
    grep -q "running STOCK FTFP_BERT_HP" g4.log && ! grep -q "G4FLUKA_NOHP=1" g4.log || fail "native check failed" 4
  fi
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
  echo "tag=$TAG mode=$MODE coalesce=$COAL heavyfrag=$HEAVY photevap=$PHOTEVAP particle=$PART g4opts=$G4OPTS"
  echo "material=$MAT energy_MeV=$E_MEV nevents=$NEV seeds=$SEED1,$SEED2"
  echo "g4fluka_commit=${G4FLUKA_COMMIT:-unknown} binary_md5=$(md5sum ../g4fluka | cut -d' ' -f1)"
  echo "host=$(hostname) date=$(date -Is)"
  cat time.txt
} > provenance.txt

tar czf "../out_${TAG}.tar.gz" ./*.csv g4.log g4.err time.txt provenance.txt run.mac
cd .. && rm -rf work fluka fluka_runtime_*.tar.gz
