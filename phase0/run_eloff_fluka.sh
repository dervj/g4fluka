#!/usr/bin/env bash
# run_eloff_fluka.sh <tag> <E_MeV> <nprim> <seed> <eloff 0|1> <outroot>
# R4 elastic-off A/B, FLUKA side (phase0/W_ELASTIC.md): the wave2 fluka_none
# W deck for that energy (as rendered on the cluster), new seed and count,
# plus "THRESHOLd 0 0 2.0" when eloff=1 (manual 7.22.82: hadron elastic off
# below 2 GeV; neutrons below 20 MeV go through the low-energy transport).
# One cycle; output in <outroot>/<tag>/ as <tag>001_fort.NN (analyze_wave2.fluka_samples layout).
set -euo pipefail
TAG=$1 E=$2 NPRIM=$3 SEED=$4 ELOFF=$5 OUTROOT=$6
FLUKA=/scratch/jdervan/flukastudy/fluka4-5.2
BASE=$(ls /scratch/jdervan/flukastudy/g4fluka/phase0/results/wave2/fluka_fluka_none_W_${E}MeV_s01/extract/*/fluka_fluka_none_W_${E}MeV_s01.inp)
D=$OUTROOT/$TAG; mkdir -p $D; cd $D
awk -v seed=$SEED -v n=$NPRIM -v el=$ELOFF '
  /^RANDOMIZ/ { printf "RANDOMIZ         1.0%10d\n", seed; next }
  /^START/    { printf "START     %10d\n", n; next }
  { print }
  /^PART-THR/ && el == 1 { printf "%-10s%10s%10s%10s%10s%10s%10s\n", "THRESHOL", "0.0", "0.0", "2.0", "0.0", "0.0", "0.0" }
' $BASE > $TAG.inp
{ time $FLUKA/bin/rfluka -N0 -M1 $TAG > rf.out 2>&1; } 2> time.txt
ls ${TAG}001_fort.31 > /dev/null
if [[ $ELOFF == 1 ]]; then grep -a -q "THRESHOL" ${TAG}001.out || { echo "THRESHOL not echoed" > CHECK_FAILED; }; fi
