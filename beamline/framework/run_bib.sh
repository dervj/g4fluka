#!/usr/bin/env bash
# run_bib.sh -- one BIB beamline run: muon decays -> beamline + nozzles ->
# entries into the scored region (DET_LAT), with Geant4 + the FLUKA interface
# and optionally Celeritas on the CPU or a GPU (README.md).
#
#   run_bib.sh <config.cfg> [KEY=VALUE ...]
#
# The config is a bash file of KEY=VALUE lines (configs/*.cfg); arguments
# override it. Keys (defaults in brackets):
#  where/what
#   SITE          site profile, sites/<SITE>.sh or a path [local]
#   BIN           g4fluka binary (build.sh: <prefix>/g4fluka-<kind>/g4fluka)
#   FLUKA_PATH    FLUKA install (interface runtime data)
#   OUTDIR        run directory, created; must not hold a finished run
#  geometry / fields / source
#   GDML          lattice GDML (aux FlukaRegion, FlukaBlackHole, FlukaLatticeCell)
#   FIELD         field table (beamline/make_field_table.py) or none [none]
#   SCORE         FlukaRegion whose entries are written [DET_LAT]
#   BLACKHOLES    FlukaRegion globs replacing the GDML black holes ('+' = add) []
#   TRAJ          muon trajectory (TRAJb.dat)
#   MUON          mu+ | mu- [mu+]
#   PRIMARIES     decay list to replay (beamline/source_test output); empty = sample from TRAJ []
#   PRIM_OFFSET   first decay of the list [0]
#   N             decays (= events) [required]
#   SEED          seeds 12345+SEED, 67890+7*SEED (the bibval jobs used SEED = stratum offset + list offset) [0]
#  physics / cuts
#   CUTS          per-region gamma/e-/e+ threshold table (cuts/*.cuts; BeamlineCuts.hh) []
#   GLOBAL_CUT_KEV  global e+-/gamma threshold and production low edge [100]; with CUTS,
#                 the table minimum (it must not be below it)
#   PHYSICS_ENV   physics switches [the unified matched configuration, see below]
#   SYNRAD        synchrotron radiation 0|1 [1]
#   STUCKKILL     kill after N consecutive sub-nm steps, 0 = off [15]
#  Celeritas
#   CELERITAS     off | cpu | gpu [off]
#   ROUTE_MEV     gamma,e-,e+ thresholds below which tracks go to Celeritas [6,6,5]
#   CELER_TRACKS  track slots [64 cpu, 65536 gpu];  CELER_INITIALIZERS [gpu 524288]
#   CELER_DIAG    1 = Celeritas action/step diagnostics (also counts GPU handover losses) [0]
#  output
#   ORIGIN        1 = BIB_origin/hardroot ancestry files [1]
#   DUMP_S        seconds between output flushes [600]
#   EXTRA_ENV     more KEY=VALUE switches for g4fluka (diagnostics) []
# Exit: 0 ok, 2 bad arguments, 3 run failed, 4 configuration check failed.
set -euo pipefail
. "$(dirname "$(readlink -f "$0")")/lib.sh"

(($#)) || { sed -n '2,46p' "$0"; exit 2; }
CFG=$(readlink -f "$1"); shift
[[ -f $CFG ]] || { echo "run_bib.sh: no config $CFG" >&2; exit 2; }
SITE=local BIN="" FLUKA_PATH=${FLUKA_PATH:-} OUTDIR=""
GDML="" FIELD=none SCORE=DET_LAT BLACKHOLES="" TRAJ="" MUON=mu+ PRIMARIES="" PRIM_OFFSET=0 N="" SEED=0
CUTS="" GLOBAL_CUT_KEV=100
PHYSICS_ENV="G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119 G4FLUKA_PHOTONUC=fluka"
SYNRAD=1 STUCKKILL=15 CELERITAS=off ROUTE_MEV=6,6,5 CELER_TRACKS="" CELER_INITIALIZERS="" CELER_DIAG=0
ORIGIN=1 DUMP_S=600 EXTRA_ENV=""
# overrides before the config (so it can derive from them) and after (so they win)
overrides() {
  local kv
  for kv in "$@"; do
    [[ $kv == *=* ]] || { echo "run_bib.sh: override must be KEY=VALUE: $kv" >&2; exit 2; }
    printf -v "${kv%%=*}" '%s' "${kv#*=}"
  done
}
overrides "$@"
# shellcheck disable=SC1090
source "$CFG"
overrides "$@"
die() { echo "run_bib.sh: $1" >&2; exit "${2:-2}"; }
[[ -n $N && $N -gt 0 ]] || die "N (decays) not set"
[[ -n $OUTDIR ]] || die "OUTDIR not set"
for v in BIN GDML TRAJ; do [[ -n ${!v} && -e ${!v} ]] || die "$v missing or not found: '${!v}'"; done
[[ -n $FLUKA_PATH && -d $FLUKA_PATH/data ]] || die "FLUKA_PATH must be a FLUKA install with data/"
[[ $FIELD == none || -f $FIELD ]] || die "FIELD not found: $FIELD"
[[ -z $PRIMARIES || -f $PRIMARIES ]] || die "PRIMARIES not found: $PRIMARIES"
[[ -z $CUTS || -f $CUTS ]] || die "CUTS not found: $CUTS"
[[ $CELERITAS == off || $CELERITAS == cpu || $CELERITAS == gpu ]] || die "CELERITAS must be off|cpu|gpu"
abs() { [[ -z $1 || $1 == none ]] && echo "$1" || readlink -f "$1"; }
BIN=$(abs "$BIN") GDML=$(abs "$GDML") FIELD=$(abs "$FIELD") TRAJ=$(abs "$TRAJ") PRIMARIES=$(abs "$PRIMARIES")
CUTS=$(abs "$CUTS") FLUKA_PATH=$(abs "$FLUKA_PATH")
mkdir -p "$OUTDIR"; OUTDIR=$(readlink -f "$OUTDIR")
[[ -e $OUTDIR/done.txt ]] && die "$OUTDIR already holds a finished run"
bib_site "$SITE"

# Global thresholds: with a cut table, its minimum (keV) over all particles
if [[ -n $CUTS ]]; then
  tmin=$(awk '{sub(/#.*/,"")} NF==4{for(i=2;i<=4;i++) if($i!="-" && $i!="kill" && (m=="" || $i+0<m)) m=$i+0} END{print m}' "$CUTS")
  [[ -n $tmin ]] && GLOBAL_CUT_KEV=$tmin
fi
KIND=cpu; [[ $CELERITAS == gpu ]] && KIND=gpu
[[ -n $CELER_TRACKS ]] || { [[ $KIND == gpu ]] && CELER_TRACKS=65536 || CELER_TRACKS=64; }
SLOTS="/celer/maxNumTracks $CELER_TRACKS"
[[ $KIND == gpu ]] && SLOTS+=$'\n'"/celer/maxInitializers ${CELER_INITIALIZERS:-524288}"
[[ $KIND == cpu && -n $CELER_INITIALIZERS ]] && SLOTS+=$'\n'"/celer/maxInitializers $CELER_INITIALIZERS"

cat > "$OUTDIR/run.mac" <<MAC
/control/verbose 2
/process/em/UseGeneralProcess false
/cuts/setLowEdge $GLOBAL_CUT_KEV keV
/process/em/lowestElectronEnergy $GLOBAL_CUT_KEV keV
$SLOTS
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/run/setCutForAGivenParticle gamma 1 nm
/run/setCutForAGivenParticle e- 1 nm
/run/setCutForAGivenParticle e+ 1 nm
/process/em/deexcitationIgnoreCut false
/random/setSeeds $((12345 + SEED)) $((67890 + 7 * SEED))
/run/beamOn $N
MAC

ENVS=("$PHYSICS_ENV" "FLUKA_PATH=$FLUKA_PATH FLUKADATA=$FLUKA_PATH/data"
  "G4FLUKA_GAMMACUT_KEV=$GLOBAL_CUT_KEV G4FLUKA_BEAMLINE_DUMP_S=$DUMP_S"
  "G4FLUKA_BEAMLINE_GDML=$GDML G4FLUKA_BEAMLINE_FIELD=$FIELD G4FLUKA_BEAMLINE_TRAJ=$TRAJ"
  "G4FLUKA_BEAMLINE_MUON=$MUON G4FLUKA_BEAMLINE_SCORE=$SCORE")
[[ $SYNRAD == 1 ]] && ENVS+=("G4FLUKA_BEAMLINE_SYNRAD=1")
[[ $STUCKKILL -gt 0 ]] && ENVS+=("G4FLUKA_BEAMLINE_STUCKKILL=$STUCKKILL")
[[ $ORIGIN == 1 ]] && ENVS+=("G4FLUKA_BEAMLINE_ORIGIN=1")
[[ -n $PRIMARIES ]] && ENVS+=("G4FLUKA_BEAMLINE_PRIMARIES=$PRIMARIES G4FLUKA_BEAMLINE_PRIM_OFFSET=$PRIM_OFFSET")
[[ -n $CUTS ]] && ENVS+=("G4FLUKA_BEAMLINE_CUTS=$CUTS")
[[ -n $BLACKHOLES ]] && ENVS+=("G4FLUKA_BEAMLINE_BLACKHOLES=$BLACKHOLES")
if [[ $CELERITAS == off ]]; then ENVS+=("CELER_DISABLE=1"); else ENVS+=("G4FLUKA_CELER_ROUTE_MEV=$ROUTE_MEV"); fi
[[ $CELERITAS == cpu ]] && ENVS+=("CELER_DISABLE_DEVICE=1")
[[ $CELER_DIAG == 1 ]] && ENVS+=("G4FLUKA_CELER_DIAG=1")
[[ -n $EXTRA_ENV ]] && ENVS+=("$EXTRA_ENV")
# one KEY=VALUE per line, for the record and for the run shell
tr ' ' '\n' <<< "${ENVS[*]}" | grep . > "$OUTDIR/env.txt"
cp "$CFG" "$OUTDIR/config.cfg"
{ echo "run_bib.sh $(date -Is) on $(hostname) site $BIB_SITE_FILE"
  echo "repo $(git -C "$BIB_REPO" rev-parse --short HEAD 2>/dev/null || echo ?)$(git -C "$BIB_REPO" diff --quiet 2>/dev/null || echo '+dirty')"
  grep -m1 "model name" /proc/cpuinfo || true
  echo "binary_md5 $(md5sum "$BIN" | cut -c1-12)"
  for f in "$GDML" "$FIELD" "$TRAJ" "$PRIMARIES" "$CUTS"; do [[ -f $f ]] && echo "input $(md5sum "$f" | cut -c1-12) $f"; done
  echo "celeritas $CELERITAS n $N seed $SEED offset $PRIM_OFFSET global_cut_keV $GLOBAL_CUT_KEV"; } > "$OUTDIR/provenance.txt"

RUN="cd $OUTDIR
  [[ $KIND == gpu ]] && { nvidia-smi > nvidia-smi.txt 2>&1 || true; }
  while read -r kv; do export \"\$kv\"; done < env.txt
  export PATH=$FLUKA_PATH/bin:\$PATH
  TIMEFORMAT=\$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
  rc=0; { time $BIN run.mac > g4.log 2> g4.err; } 2> time.txt || rc=\$?
  exit \$rc"
rc=0
# bind the inputs, the output and the binary's RUNPATH (Celeritas install) into the container
RPATHS=$(readelf -d "$BIN" 2>/dev/null | sed -n 's/.*R\(UN\)\{0,1\}PATH.*\[\(.*\)\]/\2/p' | tr ':' '\n' | grep -v '^/cvmfs' | grep -v '^$' || true)
# shellcheck disable=SC2086
bib_exec "$KIND" "$(bib_dirs "$BIN" "$GDML" "$FIELD" "$TRAJ" "$PRIMARIES" "$CUTS" "$FLUKA_PATH" "$OUTDIR" $RPATHS)" "$RUN" || rc=$?
cd "$OUTDIR"
cat time.txt >> provenance.txt 2>/dev/null || true
[[ $rc == 0 ]] || { tail -n 30 g4.log g4.err >&2; die "g4fluka exited $rc" 3; }

# ---- prove the configuration from the logs ----------------------------------
chk() { grep -qE -- "$1" "$2" || die "config check failed: /$1/ not in $2" 4; }
chk "Geant4 version Name: geant4-11-04-patch-02" g4.log
[[ $PHYSICS_ENV == *interface* ]] && chk "FLUKA inelastic swapped in for" g4.log
[[ $PHYSICS_ENV == *PHOTONUC=fluka* ]] && chk "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface" g4.log
[[ $SYNRAD == 1 ]] && chk "G4FLUKA_BEAMLINE_SYNRAD=1 -- synchrotron radiation" g4.log
[[ $STUCKKILL -gt 0 ]] && chk "STUCKKILL -- tracks killed after $STUCKKILL consecutive" g4.log
[[ -n $PRIMARIES ]] && chk "BIB primaries from list .* offset $PRIM_OFFSET " g4.log
chk "Lowest e\+e- kinetic energy +$GLOBAL_CUT_KEV keV" g4.log
chk "De-excitation module ignores cuts +0" g4.log
NBH=$(grep -oE "[0-9]+ black-hole volumes; entries recorded into $SCORE" g4.log | cut -d' ' -f1)
[[ -n $NBH ]] || die "config check failed: no black-hole/scoring line for $SCORE" 4
if [[ -z $BLACKHOLES ]]; then
  want=$(grep -c 'auxtype="FlukaBlackHole" auxvalue="1"' "$GDML" || true)
  [[ $NBH == "$want" ]] || die "config check failed: $NBH black holes, GDML has $want" 4
fi
if [[ $FIELD != none ]]; then
  nf=$(grep -c '^FIELD ' "$FIELD")
  chk "\[BeamlineField\] $nf fields in $nf lattice cells" g4.log
fi
[[ -n $CUTS ]] && chk "beamline region cuts from $CUTS" g4.log
if [[ $CELERITAS == off ]]; then
  chk "Disabling Celeritas offloading" g4.err
else
  dev=CPU; [[ $CELERITAS == gpu ]] && dev=GPU
  chk "Activating Celeritas version [0-9.]+ on $dev" g4.err
  [[ $CELERITAS == gpu ]] && chk "\[celer-beamline\] black-hole tables on the device" g4.log
  chk "Universe 'wl': 0 of [0-9]+ volumes without a safety distance" g4.err   # ORANGE patch 0002
  IFS=, read -r rg re rp <<< "$ROUTE_MEV"
  chk "celer-router active -- e-/e\+/gamma to Celeritas only below $rg / $re / $rp MeV" g4.log
  chk "Celeritas entries into .* via sensitive detector" g4.log
  nc=$(grep -c "^\[celer-beamline\] black hole " g4.log || true)
  [[ $nc == "$NBH" ]] || die "config check failed: $nc black holes in Celeritas, $NBH in Geant4" 4
fi
TAG=BIB_$MUON
nev=$(grep -E '^[0-9]' "RunTiming_$TAG.csv" 2>/dev/null | head -1 | cut -d, -f1)
[[ $nev == "$N" ]] || die "RunTiming reports '$nev' events, want $N" 3
ndec=$(($(wc -l < "BIB_decays_$TAG.csv") - 1))
[[ $ndec == "$N" ]] || die "BIB_decays has $ndec decays, want $N" 3
[[ $ORIGIN != 1 || $(wc -l < "BIB_hits_$TAG.csv") == $(wc -l < "BIB_origin_$TAG.csv") ]] || die "hits/origin line mismatch" 3
grep -E "STUCKKILL killed|region cuts|\[timing\]|\[celer-router\]|\[celer-beamline\]" g4.log > summary.txt || true
gzip -f g4.log g4.err
[[ -s celeritas.out.json ]] && gzip -f celeritas.out.json
echo "ok $(date -Is)" > done.txt
echo "run_bib.sh: $OUTDIR done ($N decays, $(($(wc -l < "BIB_hits_$TAG.csv") - 1)) entries into $SCORE)"
