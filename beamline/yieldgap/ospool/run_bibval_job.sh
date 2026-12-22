#!/usr/bin/env bash
# run_bibval_job.sh -- one OSPool job of the BIB validation campaign
# (CELERITAS_BIB_LOG.md Q26+; ospool/README.md): FLUKA vs matched G4 + interface,
# both replaying the same muon-decay e+ list, DET_LAT entries with origin tags.
#
# Usage: run_bibval_job.sh <tag> <code g4|fluka> <stratum hot|cold> <offset> <n>
#   stratum hot  = prim_hot6k.csv  (decay z >= -50 m, 22.91% of decays)
#   stratum cold = prim_cold.csv   (decay z <  -50 m)
#   offset/n     = first data line / number of decays of that list
# Seeds depend only on (stratum, offset), never on the code, and are unique per job.
#
# g4    : build_g4v114u_celer_syn2 binary (CPU Celeritas build, Celeritas disabled),
#         unified physics + FLUKA photonuclear, FLUKA 100 keV e+-/gamma cuts, fields,
#         G4FLUKA_BEAMLINE_SYNRAD=1 (FLUKA SYRASTEP twin), STUCKKILL=15, ORIGIN=1.
#         Same macro and environment as yieldgap/run_g4.sh. Runs in osgvo-el9 with
#         LCG_110a from CVMFS (bibval.sub).
# fluka : yieldgap/fluka_list_org.x (source_list + mgdraw_origin + stuprf_origin +
#         usrglo), production input variant yieldgap/list_sron.inp (SR on), as
#         yieldgap/run_fluka.sh org sron.
# Inputs (bibval.sub): bibval_inputs_*.tar.gz (GDML, field table, TRAJb.dat,
#   list_sron.inp, primaries lists), and per code the binary + runtime tarballs.
# Output: out_<tag>.tar.gz = <tag>/ with the DET_LAT dumps, origin, hard-root tally,
#   timing, compressed logs and provenance.txt. Exit 99 = site problem (retried),
#   3 = run failed, 4 = configuration check failed.
set -uo pipefail
TAG=$1 CODE=$2 STRATUM=$3 OFF=$4 N=$5
TOP=$PWD
LCGVIEW=/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt
OUT=$TOP/$TAG; mkdir -p "$OUT"
site_fail() { echo "$1" | tee "$OUT/site_fail.txt" >&2; tar czf "out_${TAG}.tar.gz" "$TAG"; exit 99; }
fail() { echo "$1" | tee "$OUT/fail.txt" >&2; pack; exit "$2"; }
pack() {
  for f in g4.log g4.err bib001.out bib001.err bib001.log rfluka.log; do
    [[ -s $TOP/work/$f ]] && gzip -c "$TOP/work/$f" > "$OUT/$f.gz"
  done
  tar czf "$TOP/out_${TAG}.tar.gz" -C "$TOP" "$TAG"
}

case $STRATUM in
  hot)  PRIM=prim_hot6k.csv; SOFF=0 ;;
  cold) PRIM=prim_cold.csv;  SOFF=500000 ;;
  *) echo "bad stratum $STRATUM" >&2; exit 2 ;;
esac
tar xzf bibval_inputs_*.tar.gz || site_fail "cannot unpack inputs on $(hostname)"
[[ -s inputs/$PRIM ]] || site_fail "inputs/$PRIM missing"
NLINES=$(($(wc -l < "inputs/$PRIM") - 1))
(( OFF + N <= NLINES )) || { echo "offset $OFF + $N exceeds $NLINES decays in $PRIM" >&2; exit 2; }
mkdir -p work
TIMEFORMAT=$'Elapsed (wall) %R s\nUser time %U s\nSystem time %S s'
{ echo "tag $TAG code $CODE stratum $STRATUM offset $OFF n $N primaries $PRIM"
  echo "host $(hostname) date $(date -Is)"; grep -m1 "model name" /proc/cpuinfo
  echo "inputs_md5 $(md5sum bibval_inputs_*.tar.gz | cut -c1-12)"; } > "$OUT/provenance.txt"

if [[ $CODE == g4 ]]; then
  set +u; source "$LCGVIEW/setup.sh" > /dev/null 2>&1 || site_fail "cannot source LCG_110a on $(hostname)"; set -u
  tar xzf fluka_runtime_*_core.tar.gz || site_fail "cannot unpack FLUKA runtime"
  tar xzf celeritas_*_cpu_*.tar.gz || site_fail "cannot unpack Celeritas libraries"
  [[ -e g4fluka ]] || mv g4fluka*_* g4fluka
  chmod +x g4fluka
  echo "binary_md5 $(md5sum g4fluka | cut -c1-12)" >> "$OUT/provenance.txt"
  export LD_LIBRARY_PATH="$TOP/celeritas/lib64:$LD_LIBRARY_PATH"
  export PATH="$TOP/fluka/bin:$PATH" FLUKA_PATH="$TOP/fluka" FLUKADATA="$TOP/fluka/data"
  export G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119 G4FLUKA_PHOTONUC=fluka
  export CELER_DISABLE=1 G4FLUKA_GAMMACUT_KEV=100 G4FLUKA_BEAMLINE_DUMP_S=600
  export G4FLUKA_BEAMLINE_SYNRAD=1 G4FLUKA_BEAMLINE_STUCKKILL=15 G4FLUKA_BEAMLINE_ORIGIN=1
  export G4FLUKA_BEAMLINE_PRIMARIES=$TOP/inputs/$PRIM G4FLUKA_BEAMLINE_PRIM_OFFSET=$OFF
  export G4FLUKA_BEAMLINE_GDML=$TOP/inputs/mucoll_mdi_lattice_v0p8.gdml
  export G4FLUKA_BEAMLINE_FIELD=$TOP/inputs/field_table.txt
  export G4FLUKA_BEAMLINE_TRAJ=$TOP/inputs/TRAJb.dat
  cd work
  cat > run.mac <<MAC
/control/verbose 2
/process/em/UseGeneralProcess false
/cuts/setLowEdge 100 keV
/process/em/lowestElectronEnergy 100 keV
/celer/maxNumTracks 64
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
/run/setCutForAGivenParticle gamma 1 nm
/run/setCutForAGivenParticle e- 1 nm
/run/setCutForAGivenParticle e+ 1 nm
/process/em/deexcitationIgnoreCut false
/random/setSeeds $((12345 + SOFF + OFF)) $((67890 + 7 * (SOFF + OFF)))
/run/beamOn $N
MAC
  rc=0
  { time "$TOP/g4fluka" run.mac > g4.log 2> g4.err; } 2> time.txt || rc=$?
  cp run.mac time.txt "$OUT/" 2>/dev/null
  [[ $rc == 0 ]] || { tail -n 40 g4.log g4.err; fail "g4fluka exited $rc" 3; }
  # Prove the configuration from the logs.
  chk() { grep -q -- "$1" "$2" || fail "config check failed: '$1' not in $2" 4; }
  chk "Geant4 version Name: geant4-11-04-patch-02" g4.log
  chk "FLUKA inelastic swapped in for" g4.log
  chk "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface" g4.log
  chk "G4FLUKA_BEAMLINE_SYNRAD=1 -- synchrotron radiation" g4.log
  chk "STUCKKILL -- tracks killed after 15 consecutive" g4.log
  chk "BIB primaries from list $TOP/inputs/$PRIM (${NLINES} decays), offset $OFF " g4.log
  chk "7 black-hole volumes; entries recorded into DET_LAT" g4.log
  chk "14 fields in 14 lattice cells" g4.log
  grep -q "Lowest e+e- kinetic energy *100 keV" g4.log || fail "config check failed: e+- 100 keV" 4
  grep -q "De-excitation module ignores cuts *0" g4.log || fail "config check failed: de-excitation cuts" 4
  chk "Disabling Celeritas offloading" g4.err
  [[ -s RunTiming_BIB_mu+.csv ]] || fail "no RunTiming (run incomplete)" 3
  nev=$(grep -E '^[0-9]' RunTiming_BIB_mu+.csv | head -1 | cut -d, -f1)
  [[ $nev == "$N" ]] || fail "RunTiming reports $nev events, want $N" 3
  ndec=$(($(wc -l < BIB_decays_BIB_mu+.csv) - 1))
  [[ $ndec == "$N" ]] || fail "BIB_decays has $ndec decays, want $N" 3
  [[ $(wc -l < BIB_hits_BIB_mu+.csv) == $(wc -l < BIB_origin_BIB_mu+.csv) ]] || fail "hits/origin line mismatch" 3
  cp BIB_hits_BIB_mu+.csv BIB_decays_BIB_mu+.csv BIB_origin_BIB_mu+.csv BIB_hardroot_BIB_mu+.csv \
     BIB_synrad_BIB_mu+.csv RunTiming_BIB_mu+.csv "$OUT/"
  grep -E "STUCKKILL killed|\[timing\]" g4.log > "$OUT/summary.txt"
elif [[ $CODE == fluka ]]; then
  tar xzf fluka_runtime_*_full.tar.gz || site_fail "cannot unpack FLUKA runtime on $(hostname)"
  export LD_LIBRARY_PATH="$TOP/fluka/rtlib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  export PATH="$TOP/fluka/bin:$PATH"
  chmod +x "$TOP"/fluka/bin/*
  [[ -e fluka_bibval ]] || mv fluka_bibval_* fluka_bibval
  chmod +x fluka_bibval
  echo "fluka_md5 $(md5sum fluka_bibval | cut -c1-12) fluka_version $(awk '/^Version:/{print $2}' fluka/Version.tag)" >> "$OUT/provenance.txt"
  cd work
  ln -sf "$TOP/inputs/TRAJb.dat" .
  ln -sf "$TOP/inputs/$PRIM" primaries.csv
  sed -e "s/^START .*/START     $(printf '%10.1f' "$N")/" \
      -e "s/^RANDOMIZ .*/RANDOMIZ         1.0$(printf '%10.1f' $((5000 + SOFF + OFF)))/" \
      -e "s/^SOURCE        OFFSET/SOURCE    $(printf '%10.1f' "$OFF")/" \
      "$TOP/inputs/list_sron.inp" > bib.inp
  grep -q "^SOURCE    $(printf '%10.1f' "$OFF")" bib.inp || fail "SOURCE offset not set" 4
  grep -q "^SYRASTEP        1E-4 *$" bib.inp || fail "SYRASTEP 1E-4 (SR on) not in input" 4
  rc=0
  { time rfluka -e "$TOP/fluka_bibval" -N0 -M1 bib > rfluka.log 2>&1; } 2> time.txt < /dev/null || rc=$?
  cp bib.inp time.txt "$OUT/" 2>/dev/null
  grep -q "Total CPU time used to follow all primary particles" bib001.out 2>/dev/null \
    || { tail -n 30 bib001.err rfluka.log 2>/dev/null; fail "FLUKA did not finish (rc $rc)" 3; }
  grep -Eq "SOURCE \(list\): primaries.csv, skipped +$OFF +lines" bib001.out || fail "list source offset check failed" 4
  grep -q "Region DET_LAT found" bib001.out || fail "DET_LAT scoring not initialised" 4
  for f in DET_LAT_hits.txt DET_LAT_origin.txt; do [[ -e bib001_$f ]] || fail "no bib001_$f" 3; done
  [[ $(wc -l < bib001_DET_LAT_hits.txt) == $(wc -l < bib001_DET_LAT_origin.txt) ]] || fail "hits/origin line mismatch" 3
  touch bib001_hardroot.txt
  cp bib001_DET_LAT_hits.txt bib001_DET_LAT_origin.txt bib001_hardroot.txt "$OUT/"
  grep -E "Total time used for initialization|Total CPU time used to follow|Average CPU time used to follow" bib001.out > "$OUT/summary.txt"
else
  echo "bad code $CODE" >&2; exit 2
fi
cd "$TOP"
cat work/time.txt >> "$OUT/provenance.txt"
pack
rm -rf work fluka celeritas inputs g4fluka fluka_bibval fluka_runtime_*.tar.gz celeritas_*.tar.gz bibval_inputs_*.tar.gz
exit 0
