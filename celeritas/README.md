# Celeritas build for g4fluka

Celeritas 0.7.0 (upstream tag `v0.7.0`, released 2026-10-11) with two local
patches. The build scripts expect the source trees next to them:

| Tree | Contents | Used by |
|---|---|---|
| `src-0.7.0/` | v0.7.0 + `patches/0001-*` | `build_celeritas.sh` (G4 11.2.0), `build_celeritas_v114.sh` (CPU), `build_celeritas_v114_cuda.sh` |
| `src-0.7.0-safety/` | `src-0.7.0` + `patches/0002-*` | `build_celeritas_v114_safety2.sh` (beamline, CPU), `build_celeritas_v114_cuda_safety2.sh` (beamline, GPU) |

```bash
git clone --branch v0.7.0 https://github.com/celeritas-project/celeritas src-0.7.0
git -C src-0.7.0 apply ../patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch
cp -a src-0.7.0 src-0.7.0-safety
(cd src-0.7.0-safety && patch -p1 < ../patches/0002-g4fluka-orange-aligned-cyl-cone-safety.patch)
```

Run the scripts from this directory (they also check that the trees are patched).
`cmake-stubs/` (FindMotif, FindEXPAT, g4vg-no-tests) works around LCG_110a's Geant4 config in the
EL9 images. `../beamline/framework/build.sh celeritas` does the clone, patches and build in one step.

## Patches

- **0001:** skin-surface table type dispatch, so one source tree builds against
  both Geant4 11.2.0 (vector) and 11.4.2 (map). `phase0/CELERITAS.md`.
- **0002:** ORANGE safety distance for aligned cylinders and cones, plus a
  lower bound for general and simple quadrics. Without it, every beamline volume
  containing an off-axis cylinder, cone or rotated solid gets zero safety, and
  Urban MSC takes about 7× more e⁻ steps. Required for the beamline.
  `phase0/CELERITAS_BIB_LOG.md` Q31.

**CUDA with 0002:** `build_celeritas_v114_cuda_safety2.sh` (2026-12-27) builds
`src-0.7.0-safety` with CUDA for the GPU beamline runs (`phase0/CELERITAS_BIB_LOG.md`
Q38). `build_celeritas_v114_cuda.sh` still uses `src-0.7.0` (slabs).

The g4fluka side: `../build_g4v114u_celer.sh` (slabs) and
`../build_g4v114u_celer_bl.sh` (beamline; `KIND=cuda` for the GPU build). Point
their `CEL=` at the matching install prefix.
