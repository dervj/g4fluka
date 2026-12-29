#!/usr/bin/env bash
# stage_bibval_celer.sh [--osdf] -- package the Celeritas arm of the BIB validation
# campaign (README.md, "Celeritas arm"; CELERITAS_BIB_LOG.md Q30+, handoff step 6).
#
# Stages only what differs from the Celeritas-off arm:
#   - the Celeritas beamline binary (build_g4v114u_celer_bls2: CelerBeamline black holes,
#     DET_LAT SD and solenoid in Celeritas; the binary used for Q30-Q36);
#   - the Celeritas libraries it needs (install-0.7.0-g4v1142-cpu-safety2: patch 0002,
#     ORANGE safety for aligned cylinders/cones).
# The inputs tarball is NOT rebuilt: INPUTS_NAME is taken from staged.txt, so the
# Celeritas arm replays exactly the decay lists, GDML and field table of bibval1.
# Writes stage_celer/ and staged_celer.{txt,sub}; leaves stage/ and staged.{txt,sub}
# alone. With --osdf: also copies the two new files to the OSDF origin.
#
# KIND=cuda (2026-12-27): the GPU arm instead -- binary build_g4v114u_celer_blcuda
# (build_g4v114u_celer_bl.sh KIND=cuda: device black-hole kill, src/CelerBeamline.cu) and
# install-0.7.0-g4v1142-cuda-safety2 (build_celeritas_v114_cuda_safety2.sh), into
# stage_celergpu/ and staged_celergpu.{txt,sub} (bibval.sub CELERGPU=1).
set -euo pipefail
KIND=${KIND:-cpu}
here=$(dirname "$(readlink -f "$0")")
G4=/scratch/jdervan/flukastudy/g4fluka
CELINST=/scratch/jdervan/flukastudy/celeritas/install-0.7.0-g4v1142-cpu-safety2
G4BUILD=build_g4v114u_celer_bls2 G4PFX=g4fluka114ucb_ SFX=celer
if [[ $KIND == cuda ]]; then
  CELINST=/scratch/jdervan/flukastudy/celeritas/install-0.7.0-g4v1142-cuda-safety2
  G4BUILD=build_g4v114u_celer_blcuda G4PFX=g4fluka114ucbg_ SFX=celergpu
fi
OSPOOL_DIR=/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy
st=$here/stage_$SFX; rm -rf "$st"; mkdir -p "$st"
m12() { md5sum "$1" | cut -c1-12; }

inp=$(awk '$1 == "INPUTS" {print $2}' "$here/staged.txt")
[[ -n $inp && -e $here/stage/$inp ]] || { echo "INPUTS of bibval1 not found in stage/ ($inp)" >&2; exit 1; }

tar --sort=name --mtime=2026-12-01 --owner=0 --group=0 --numeric-owner \
    -C "$CELINST" --transform 's,^lib64,celeritas/lib64,' \
    -cf - lib64 | gzip -n > "$st/cel.tar.gz"
cel=celeritas_0.7.0_g4v1142_${KIND}_safety2_$(m12 "$st/cel.tar.gz").tar.gz; mv "$st/cel.tar.gz" "$st/$cel"

g4src=$G4/$G4BUILD/g4fluka
g4=$G4PFX$(m12 "$g4src"); cp "$g4src" "$st/$g4"

{ echo "G4BIN $g4"; echo "CELLIB $cel"; echo "INPUTS $inp"; } > "$here/staged_$SFX.txt"
{ echo "# written by stage_bibval_celer.sh (KIND=$KIND) $(date -Is) -- included by bibval.sub when ${SFX^^} is defined"
  echo "G4BIN_NAME = $g4"; echo "CELLIB_NAME = $cel"; echo "INPUTS_NAME = $inp"; } > "$here/staged_$SFX.sub"
ls -l "$st"; cat "$here/staged_$SFX.txt"
if [[ ${1:-} == --osdf ]]; then
  for f in "$g4" "$cel"; do
    [[ -e $OSPOOL_DIR/$f ]] && { echo "[osdf] $f already there"; continue; }
    cp "$st/$f" "$OSPOOL_DIR/$f"; echo "[osdf] staged $f"
  done
  for f in "$inp" fluka_runtime_4-5.2_core.tar.gz; do
    [[ -e $OSPOOL_DIR/$f ]] || { echo "[osdf] $f missing on OSDF" >&2; exit 1; }
  done
fi
