#!/usr/bin/env bash
# run_wdecay.sh -- local runs for the W prompt energy-deposit check
# (phase0/W_DECAY_EDEP.md, analyze_wdecay.py). EL9 login node, no OSPool.
#
# Usage:
#   run_wdecay.sh g4 <arm> <E_MeV> [nevents=100000] [seeds=1-5]
#       W 50 cm, the v114 grid's own seeds (read from its provenance),
#       private build ../build_wdecay/g4fluka (build_wdecay.sh: production
#       source + EdepTime_*.csv tally + G4FLUKA_CAPXS switch), always
#       interface_allhad like the v114 grid (identical physics below 20 MeV).
#       std:        stock 11.4.2 (RadioactiveDecay on) = v114
#       nordm:      + /process/inactivate RadioactiveDecay = v114m in W
#       capxs:      G4FLUKA_CAPXS=hp (per-isotope capture XS), decay on
#       capxsnordm: G4FLUKA_CAPXS=hp, decay off
#       pr119:      G4FLUKA_CAPXS=pr119 (upstream fix, Geant4 PR #119), decay on
#   run_wdecay.sh fluka <arm ref|evrd> <E_MeV> <primaries> <seed>
#       wave2 fluka_none W input, one cycle.
#       evrd: + PHYSICS EVAPORAT + RADDECAY 2 (semi-analogue) + DCYSCORE -1
#       on the USRBDX range BdxNeut..BdxElec and on USRBIN EdepSlab, so the
#       energy deposit and boundary tallies also score decay radiation.
# Outputs go to results/wdecay/{g4,fluka}/.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
CODE=$1 ARM=$2 E=$3
OUT=$HERE/results/wdecay
FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2

if [[ "$CODE" == g4 ]]; then
  N=${4:-100000} SEEDS=${5:-1-5}
  case "$ARM" in
    std)        EXTRA="";                                     unset G4FLUKA_CAPXS ;;
    nordm)      EXTRA="/process/inactivate RadioactiveDecay"; unset G4FLUKA_CAPXS ;;
    capxs)      EXTRA="";                                     export G4FLUKA_CAPXS=hp ;;
    capxsnordm) EXTRA="/process/inactivate RadioactiveDecay"; export G4FLUKA_CAPXS=hp ;;
    pr119)      EXTRA="";                                     export G4FLUKA_CAPXS=pr119 ;;
    *) echo "unknown g4 arm $ARM" >&2; exit 2 ;;
  esac
  set +u; source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh > /dev/null 2>&1; set -u
  export PATH="$FLUKA_DIR/bin:$PATH" FLUKA_PATH="$FLUKA_DIR" FLUKADATA="$FLUKA_DIR/data"
  export G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0
  for s in $(seq ${SEEDS%-*} ${SEEDS#*-}); do
    prov=$HERE/results/v114/g4_allhad_c0h0_v114_W_${E}MeV_s0$s/extract/provenance.txt
    read -r S1 S2 < <(grep -o 'seeds=[0-9,]*' "$prov" | cut -d= -f2 | tr , ' ')
    D=$OUT/g4/W_${E}MeV_${ARM}_s0$s
    mkdir -p "$D"
    cat > "$D/run.mac" <<EOF
/control/verbose 2
/det/setMaterial Tungsten
/det/setThickness 50 cm
/random/setSeeds $S1 $S2
/run/initialize
$EXTRA
/beam/particle neutron
/beam/energy $E MeV
/run/beamOn $N
EOF
    ( cd "$D" && "$HERE/../build_wdecay/g4fluka" run.mac > g4.log 2> g4.err ) &
  done
  wait
  for s in $(seq ${SEEDS%-*} ${SEEDS#*-}); do
    L=$OUT/g4/W_${E}MeV_${ARM}_s0$s/g4.log
    grep -q "FLUKA.CERN" "$L" || { echo "s0$s: interface not active" >&2; exit 4; }
    if [[ $ARM == capxs* ]]; then
      grep -q "G4FLUKA_CAPXS=hp" "$L" || { echo "s0$s: CAPXS not active" >&2; exit 4; }
    elif [[ $ARM == pr119 ]]; then
      grep -q "G4FLUKA_CAPXS=pr119" "$L" || { echo "s0$s: CAPXS=pr119 not active" >&2; exit 4; }
    fi
  done
elif [[ "$CODE" == fluka ]]; then
  [[ "$ARM" == ref || "$ARM" == evrd ]] || { echo "unknown fluka arm $ARM" >&2; exit 2; }
  NP=$4 SEED=$5
  src=$HERE/results/wave2/fluka_fluka_none_W_${E}MeV_s01/extract/fluka_fluka_none_W_${E}MeV_s01/fluka_fluka_none_W_${E}MeV_s01.inp
  D=$OUT/fluka/E${E}_${ARM}_r$SEED
  mkdir -p "$D"
  python3 - "$src" "$D/p.inp" "$ARM" "$NP" "$SEED" <<'EOF'
import sys
src, dst, arm, np_, seed = sys.argv[1:]
f = lambda *w: "".join(f"{x:>10}" for x in w)
out = []
for l in open(src).read().split("\n"):
    if l.startswith("RANDOMIZ"):
        l = "RANDOMIZ  " + f("1.0", seed)
    elif l.startswith("START"):
        l = "START     " + f(np_)
    elif arm == "evrd" and l.startswith("PHOTONUC"):
        out += [l, "RADDECAY  " + f("2.0")]
        continue
    if arm == "evrd" and l.startswith("RANDOMIZ"):
        # DCYSCORE must follow the detector cards it names
        out.append("DCYSCORE  " + f("-1.0", "", "", "BdxNeut", "BdxElec", "") + "USRBDX")
        out.append("DCYSCORE  " + f("-1.0", "", "", "EdepSlab", "", "") + "USRBIN")
    out.append(l)
    if arm == "evrd" and l.startswith("DEFAULTS"):
        out.append("PHYSICS   " + f("3.0", "", "", "", "", "") + "EVAPORAT")
open(dst, "w").write("\n".join(out))
EOF
  ( cd "$D" && FLUKAPATH=$D "$FLUKA_DIR/bin/rfluka" -e "$FLUKA_DIR/bin/fluka" -M 1 p.inp > rf.out 2>&1 )
  [[ -s "$D/p001_fort.21" ]] || { tail -20 "$D"/p001.out >&2; echo "FLUKA failed" >&2; exit 3; }
else
  echo "usage: $0 g4|fluka <arm> <E_MeV> ..." >&2; exit 2
fi
