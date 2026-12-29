# Decay-6 identity references

One event: decay 6 of the near list (`beamline/yieldgap/prim_hot6k.csv`), run with

    run_bib.sh configs/bibval_near.cfg PRIM_OFFSET=6 N=1 CELERITAS=<cpu|off>

on the development cluster (site `local`: apptainer, OSPool EL9 image, LCG_110a, Geant4 11.4.2,
gcc 13; CMake build of commit 8de3960, `build.sh`). Seeds 12345+6, 67890+42.

| Dir | Arm | Notes |
|---|---|---|
| `celer_cpu/` | host Celeritas (router 6/6/5 MeV, 64 tracks) | identical to the OSPool mock job `bls3` and the CUDA binary in CPU mode (log Q39) |
| `g4_only/` | Celeritas off | same binary |

On the same stack (LCG_110a in an EL9 container) a new build must reproduce `BIB_hits_BIB_mu+.csv`
and `BIB_origin_BIB_mu+.csv` byte for byte (`sha256sum -c SHA256SUMS` from inside a copy of the
new run directory, or `cmp`). A different compiler or Geant4 build changes the random sequence, so
then only statistical agreement is expected (`validation/compare.py`).
