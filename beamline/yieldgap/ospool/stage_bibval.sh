#!/usr/bin/env bash
# stage_bibval.sh [--osdf] -- package the BIB validation campaign inputs (README.md).
# Without --osdf: builds everything in ospool/stage/ under md5-prefixed names and
# writes staged.txt (what bibval.sub must reference). With --osdf: also copies the
# files to the OSDF origin (/ospool/.../flukastudy), which the jobs fetch from.
# OSDF caches by name, so every name carries its md5 prefix; a changed file gets a
# new name. The FLUKA runtime tarballs are already on OSDF (phase0/stage_runtime.sh).
set -euo pipefail
here=$(dirname "$(readlink -f "$0")")
yg=$(dirname "$here")
G4=/scratch/jdervan/flukastudy/g4fluka
OSPOOL_DIR=/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy
st=$here/stage; rm -rf "$st"; mkdir -p "$st/inputs"
m12() { md5sum "$1" | cut -c1-12; }

# inputs tarball (deterministic: fixed mtime/owner/order so its md5 is stable)
cp /scratch/jdervan/flukastudy/g4_neutrinocomparison/lattice_fix/mucoll_mdi_lattice_v0p8.gdml \
   "$G4/beamline/field_table.txt" "$yg/list_sron.inp" "$yg/prim_hot6k.csv" "$yg/prim_cold.csv" "$st/inputs/"
cp -L "$G4/beamline/fluka_bib_timing/TRAJb.dat" "$st/inputs/"
tar --sort=name --mtime=2026-12-01 --owner=0 --group=0 --numeric-owner -C "$st" -cf - inputs | gzip -n > "$st/inp.tar.gz"
inp=bibval_inputs_$(m12 "$st/inp.tar.gz").tar.gz; mv "$st/inp.tar.gz" "$st/$inp"

# Celeritas CPU libraries (the binary links them; Celeritas itself is disabled at run time)
tar --sort=name --mtime=2026-12-01 --owner=0 --group=0 --numeric-owner \
    -C /scratch/jdervan/flukastudy/celeritas/install-0.7.0-g4v1142-cpu --transform 's,^lib64,celeritas/lib64,' \
    -cf - lib64 | gzip -n > "$st/cel.tar.gz"
cel=celeritas_0.7.0_g4v1142_cpu_$(m12 "$st/cel.tar.gz").tar.gz; mv "$st/cel.tar.gz" "$st/$cel"

g4src=$G4/build_g4v114u_celer_syn2/g4fluka
g4=g4fluka114us_$(m12 "$g4src"); cp "$g4src" "$st/$g4"
flsrc=$yg/fluka_list_org.x
fl=fluka_bibval_$(m12 "$flsrc"); cp "$flsrc" "$st/$fl"

{ echo "G4BIN $g4"; echo "CELLIB $cel"; echo "FLUKAEXE $fl"; echo "INPUTS $inp"; } > "$here/staged.txt"
{ echo "# written by stage_bibval.sh $(date -Is) -- included by bibval.sub"
  echo "G4BIN_NAME = $g4"; echo "CELLIB_NAME = $cel"; echo "FLUKAEXE_NAME = $fl"; echo "INPUTS_NAME = $inp"; } > "$here/staged.sub"
ls -l "$st"; cat "$here/staged.txt"
if [[ ${1:-} == --osdf ]]; then
  for f in "$g4" "$cel" "$fl" "$inp"; do
    [[ -e $OSPOOL_DIR/$f ]] && { echo "[osdf] $f already there"; continue; }
    cp "$st/$f" "$OSPOOL_DIR/$f"; echo "[osdf] staged $f"
  done
  ls -l "$OSPOOL_DIR"/fluka_runtime_4-5.2_core.tar.gz "$OSPOOL_DIR"/fluka_runtime_4-5.2_full.tar.gz
fi
