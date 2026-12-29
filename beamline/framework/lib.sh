# lib.sh -- shared by build.sh and run_bib.sh (sourced). See README.md.
#
# A site profile (sites/<name>.sh) says how to get a shell with the software
# stack (Geant4 11.4.2 + gcc + cmake [+ CUDA]); everything else is a path in
# the run configuration. Profile variables:
#   BIB_CONTAINER   apptainer | shifter | none
#   BIB_IMAGE_CPU   container image for CPU builds/runs (apptainer: path or URI;
#                   shifter: image name)
#   BIB_IMAGE_GPU   image for CUDA builds/runs (default: BIB_IMAGE_CPU)
#   BIB_SETUP       shell commands run first inside it (e.g. source an LCG view)
#   BIB_SETUP_GPU   extra commands for CUDA builds/runs (e.g. PATH to nvcc)
#   BIB_BINDS       directories always bound into the container (apptainer)
#   BIB_CMAKE_MODULES  extra CMake module dir for the Geant4 config (stubs), or empty
#   BIB_SHIFTER_OPTS, BIB_SHIFTER_OPTS_GPU  extra shifter options for CPU / GPU (shifter only)

BIB_FW=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
BIB_REPO=$(cd "$BIB_FW/../.." && pwd)

bib_site() {  # bib_site <name or path>
  local s=${1:-${BIB_SITE:-local}} f
  if [[ -f $s ]]; then f=$s; else f=$BIB_FW/sites/$s.sh; fi
  [[ -f $f ]] || { echo "bib: no site profile $s ($f)" >&2; return 1; }
  BIB_CONTAINER=none BIB_IMAGE_CPU="" BIB_IMAGE_GPU="" BIB_SETUP=":" BIB_SETUP_GPU=":" BIB_BINDS="" BIB_CMAKE_MODULES=""
  # shellcheck disable=SC1090
  source "$f"
  BIB_SITE_FILE=$f
  : "${BIB_IMAGE_GPU:=$BIB_IMAGE_CPU}"
}

# bib_exec <cpu|gpu> "<bind dirs>" <script>: run a bash script in the site's stack
bib_exec() {
  local kind=$1 binds=$2 script=$3 img setup
  img=$BIB_IMAGE_CPU; setup=$BIB_SETUP
  if [[ $kind == gpu ]]; then img=$BIB_IMAGE_GPU; setup="$BIB_SETUP; $BIB_SETUP_GPU"; fi
  local full="set +u; $setup > /dev/null 2>&1; set -euo pipefail
$script"
  case $BIB_CONTAINER in
    apptainer)
      local args=() d
      for d in $BIB_BINDS $binds; do [[ -e $d ]] && args+=(-B "$d"); done
      [[ $kind == gpu ]] && args+=(--nv)
      apptainer exec "${args[@]}" "$img" bash -c "$full" ;;
    shifter)
      local sopt=${BIB_SHIFTER_OPTS:-}
      [[ $kind == gpu ]] && sopt=${BIB_SHIFTER_OPTS_GPU:-$sopt}
      # shellcheck disable=SC2086
      shifter --image="$img" $sopt bash -c "$full" ;;
    none)
      bash -c "$full" ;;
    *) echo "bib: unknown BIB_CONTAINER=$BIB_CONTAINER" >&2; return 2 ;;
  esac
}

# Directories that hold the given paths (for container binds)
bib_dirs() {
  local p
  for p in "$@"; do
    [[ -z $p || $p == none ]] && continue
    p=$(readlink -f "$p" 2>/dev/null || echo "$p")
    if [[ -d $p ]]; then echo "$p"; else dirname "$p"; fi
  done | sort -u | tr '\n' ' '
}
