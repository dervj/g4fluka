#!/usr/bin/env bash
# run_bpe_shared.sh -- local A/B runs for the shared BPE photon excess
# (analyze_bpe_shared.py). Runs on the EL9 login node, no OSPool.
#
# Usage:
#   run_bpe_shared.sh g4 <arm nr1|nr1nordm> <E_MeV>
#       5 seeds x 100k, the v114 grid's own seeds (read from its provenance),
#       build_g4v114_fluka binary (md5 bd08e1f8 = the v114 grid's); native
#       below 20 MeV, interface_allhad above (identical physics below 20 MeV).
#       nr1:      /process/had/particle_hp/use_NRESP71_model true
#       nr1nordm: nr1 + /process/inactivate RadioactiveDecay
#       Both commands only exist after /run/initialize.
#   run_bpe_shared.sh fluka <arm ref|evrd> <E_MeV>
#       wave2 fluka_none input, 500k primaries, one cycle, fixed seed.
#       evrd: + PHYSICS EVAPORAT (required by RADDECAY; plain PRECISIO already
#       implies it, same seed gives the same prompt physics) + RADDECAY 2 +
#       DCYSCORE -1 so the USRBDX tallies also score decay radiation.
# Outputs go to results/bpe_shared/{g4,fluka}/.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
CODE=$1 ARM=$2 E=$3
OUT=$HERE/results/bpe_shared
FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2

if [[ "$CODE" == g4 ]]; then
  case "$ARM" in
    nr1)      EXTRA="" ;;
    nr1nordm) EXTRA="/process/inactivate RadioactiveDecay" ;;
    *) echo "unknown g4 arm $ARM" >&2; exit 2 ;;
  esac
  set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1; set -u
  if (( E < 20 )); then
    MODE=native; unset G4FLUKA_PHYSLIST
  else
    MODE=interface_allhad
    export PATH="$FLUKA_DIR/bin:$PATH" FLUKA_PATH="$FLUKA_DIR" FLUKADATA="$FLUKA_DIR/data"
    export G4FLUKA_PHYSLIST=$MODE G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0
  fi
  for s in 1 2 3 4 5; do
    prov=$HERE/results/v114/g4_allhad_c0h0_v114_BPE_${E}MeV_s0$s/extract/provenance.txt
    read -r S1 S2 < <(grep -o 'seeds=[0-9,]*' "$prov" | cut -d= -f2 | tr , ' ')
    D=$OUT/g4/BPE_${E}MeV_${ARM}_s0$s
    mkdir -p "$D"
    cat > "$D/run.mac" <<EOF
/control/verbose 2
/det/setMaterial BPE
/det/setThickness 10.5 cm
/random/setSeeds $S1 $S2
/run/initialize
/process/had/particle_hp/use_NRESP71_model true
$EXTRA
/beam/particle neutron
/beam/energy $E MeV
/run/beamOn 100000
EOF
    ( cd "$D" && "$HERE/../build_g4v114_fluka/g4fluka" run.mac > g4.log 2> g4.err ) &
  done
  wait
  for s in 1 2 3 4 5; do
    grep -q "Use NRESP71Model *1" "$OUT/g4/BPE_${E}MeV_${ARM}_s0$s/g4.log" || { echo "s0$s: NRESP71 not active" >&2; exit 4; }
  done
elif [[ "$CODE" == fluka ]]; then
  [[ "$ARM" == ref || "$ARM" == evrd ]] || { echo "unknown fluka arm $ARM" >&2; exit 2; }
  src=$HERE/results/wave2/fluka_fluka_none_BPE_${E}MeV_s01/extract/fluka_fluka_none_BPE_${E}MeV_s01/fluka_fluka_none_BPE_${E}MeV_s01.inp
  D=$OUT/fluka/E${E}_$ARM
  mkdir -p "$D"
  python3 - "$src" "$D/p.inp" "$ARM" <<'EOF'
import sys
src, dst, arm = sys.argv[1:]
f = lambda *w: "".join(f"{x:>10}" for x in w)
out = []
for l in open(src).read().split("\n"):
    if l.startswith("RANDOMIZ"):
        l = "RANDOMIZ  " + f("1.0", "54321")
    elif l.startswith("START"):
        l = "START     " + f("500000")
    elif arm == "evrd" and l.startswith("PHOTONUC"):
        out += [l, "RADDECAY  " + f("2.0")]
        continue
    if arm == "evrd" and l.startswith("RANDOMIZ"):
        # DCYSCORE must follow the USRBDX cards it names
        out.append("DCYSCORE  " + f("-1.0", "", "", "BdxNeut", "BdxElec", "") + "USRBDX")
    out.append(l)
    if arm == "evrd" and l.startswith("DEFAULTS"):
        out.append("PHYSICS   " + f("3.0", "", "", "", "", "") + "EVAPORAT")
open(dst, "w").write("\n".join(out))
EOF
  ( cd "$D" && FLUKAPATH=$D "$FLUKA_DIR/bin/rfluka" -e "$FLUKA_DIR/bin/fluka" -M 1 p.inp > rf.out 2>&1 )
  [[ -s "$D/p001_fort.33" ]] || { tail -20 "$D"/p001.out >&2; echo "FLUKA failed" >&2; exit 3; }
else
  echo "usage: $0 g4|fluka <arm> <E_MeV>" >&2; exit 2
fi
