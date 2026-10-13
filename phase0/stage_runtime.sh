#!/usr/bin/env bash
# stage_runtime.sh -- build the FLUKA runtime tarballs that Phase 0 worker
# jobs fetch from OSDF, and copy them into /ospool (OSDF origin).
#
#   fluka_runtime_core.tar.gz  bin/ + data/ WITHOUT data/neutron (the JEFF-3.3
#                              pointwise library, ~1.2 GB). Enough for the
#                              G4+interface jobs: G4 NeutronHP handles
#                              neutrons below 20 MeV, so FLUKA's low-energy
#                              neutron data is never read.
#   fluka_runtime_full.tar.gz  everything, for standalone FLUKA jobs.
#
# Both unpack to ./fluka/ and carry rtlib/ (libgfortran, libquadmath from
# this AP) because the standalone fluka binaries link them dynamically and
# not every OSPool worker is guaranteed to have them.
#
# Tarball names carry the FLUKA version; rerun only if the install changes.
set -euo pipefail

FLUKA_SRC=/scratch/jdervan/flukastudy/fluka4-5.2
OSPOOL_DIR=/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy
VERSION=$(awk '/^Version:/{print $2}' "$FLUKA_SRC/Version.tag")
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$STAGE/fluka/rtlib"
ln -s "$FLUKA_SRC/bin" "$STAGE/fluka/bin"
ln -s "$FLUKA_SRC/data" "$STAGE/fluka/data"
cp "$FLUKA_SRC/Version.tag" "$STAGE/fluka/"
cp -L /lib64/libgfortran.so.5 /lib64/libquadmath.so.0 "$STAGE/fluka/rtlib/"

mkdir -p "$OSPOOL_DIR"
for kind in core full; do
  out="$OSPOOL_DIR/fluka_runtime_${VERSION}_${kind}.tar.gz"
  excl=()
  [[ $kind == core ]] && excl=(--exclude=fluka/data/neutron)
  echo "[stage] building $out"
  tar -C "$STAGE" -h "${excl[@]}" -czf "$out" fluka
  ls -lh "$out"
done
md5sum "$OSPOOL_DIR"/fluka_runtime_"${VERSION}"_*.tar.gz | tee "$OSPOOL_DIR/fluka_runtime_${VERSION}.md5"
