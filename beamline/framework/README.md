# BIB beamline framework

Simulates beam-induced background (BIB) from muon decays: muon decays along the ring trajectory,
then the beamline and nozzles, then entries into the detector black hole (`DET_LAT`). It uses
Geant4 11.4.2 with the FLUKA.CERN interface for hadronic physics. Celeritas can track
low-energy e⁻/e⁺/γ on the CPU or on a GPU. This is the configuration validated against FLUKA in
`phase0/CELERITAS_BIB_LOG.md` (Q26–Q38).

| File | Purpose |
|---|---|
| `build.sh` | Builds the FLUKA interface, Celeritas 0.7.0 (patched) and g4fluka from this repository |
| `run_bib.sh` | Runs one job from a config file, then checks the logs to confirm the run used that configuration |
| `configs/*.cfg` | Run configurations (bash `KEY=VALUE`) |
| `cuts/*.cuts` | Per-region γ/e⁻/e⁺ thresholds (the twin of FLUKA's EMFCUT) |
| `sites/*.sh` | How to get the software stack on a machine (container, setup) |
| `validation/` | Per-decay reference of the validated arms (`ref_perdecay.csv`), `compare.py` for new runs, decay-6 identity references |

## Build

```bash
export FLUKA_PATH=/path/to/fluka4-5.x      # your FLUKA install (bin/ lib/ data/), writable
beamline/framework/build.sh interface celeritas g4fluka               # CPU
beamline/framework/build.sh --kind gpu celeritas g4fluka              # CUDA (V100/A100/H100)
```

Output goes to `build_bib/g4fluka-{cpu,gpu}/g4fluka`, with `--prefix` to change it. Each step is
separate, and an existing install can be reused with `FLUKA_INTERFACE=`, `CELERITAS_DIR=` (or
`none`).
- **interface:** Geant4 11.4.2's own `FlukaCern/FlukaInterface` example, unmodified.
- **celeritas:** v0.7.0 from GitHub plus `celeritas/patches/0001` and `0002`. Patch 0002, the
  ORANGE safety fix, is required for this geometry. Built with ORANGE geometry and without
  VecGeom.

## Run

```bash
export BIB_DATA=/path/to/inputs   # mucoll_mdi_lattice_v0p8.gdml, TRAJb.dat (not in this repo)
beamline/framework/run_bib.sh beamline/framework/configs/matched.cfg \
    N=40 SEED=1 OUTDIR=runs/job1 CELERITAS=gpu BIN=build_bib/g4fluka-gpu/g4fluka
```

`run_bib.sh` with no arguments lists every key. The most used are:
- **`CELERITAS`:** `off` (Geant4 only), `cpu` or `gpu`.
- **`SEED`:** must be unique per job.
- **`PRIMARIES`:** replays a fixed decay list, for paired comparisons with FLUKA. Leave it empty
  to sample decays from `TRAJ`.

Exit codes:

| Code | Meaning |
|---|---|
| 0 | OK |
| 2 | Bad arguments |
| 3 | Run failed |
| 4 | Configuration check failed |

### Outputs (in `OUTDIR`)

| File | Contents |
|---|---|
| `BIB_hits_BIB_mu+.csv` | One row per entry into the scored region (FLUKA MGDRAW columns) |
| `BIB_decays_*.csv` | One row per muon decay |
| `BIB_origin_*.csv` | Ancestry of each entry |
| `BIB_hardroot_*.csv` | Ancestry: hard hadron production by e±/γ/μ |
| `RunTiming_*.csv` | Run timing |
| `summary.txt` | Kill, router and Celeritas tallies |
| `provenance.txt` | Host, binary and input md5s, wall time |
| `run.mac`, `env.txt` | The exact macro and environment |

### Changing the lattice

A new GDML needs the same auxiliary tags as the lattice v0.8 file:

| Tag | Used for |
|---|---|
| `FlukaRegion` (every volume) | Scoring region, cuts, black holes |
| `FlukaBlackHole=1` | Black holes |
| `FlukaLatticeCell` | Field placement |

`make_field_table.py` writes the matching field table from the FLUKA input's magnet cards.
`BLACKHOLES=<glob>,...` picks the black holes by region name instead of by tag.

### Cuts

`CUTS=<file>` (format in `include/BeamlineCuts.hh`): one rule per line,
`<selector> <gamma> <e-> <e+>` in keV. The selectors are:
- `*`
- `region:<glob>`
- `material:<glob>`
- `volume:<glob>`

Later rules override earlier ones, `-` means no threshold, and `kill` means always kill.

How the table is applied:
- **Geant4:** a particle below the threshold of the volume it is in is stopped after its step.
- **Celeritas:** the same table is applied in the same kernel as the black holes.
- **Global thresholds:** the driver sets Geant4's global thresholds (`lowestElectronEnergy`,
  the production low edge, the photon kill) to the table minimum.
- **Production thresholds** are global, not per region.

`cuts/fluka_decay.cuts` is the validated setting: 100 keV everywhere.

## Sites

| Profile | Status |
|---|---|
| `local` | The cluster this was developed on: apptainer, the OSPool images, LCG_110a from CVMFS. Tested. |
| `ospool` | Inside an OSPool job, where HTCondor has already started the image. |
| `perlmutter` | Template, not yet tested (shifter + CVMFS LCG_110a). See the comments in the file and `phase0/PERLMUTTER_HANDOFF.md`. |

A site only has to provide Geant4 11.4.2, gcc ≤ 13 and cmake, plus CUDA 12 for GPU builds.

## Validation status

| Arm | Result | Log entry |
|---|---|---|
| Geant4+interface vs FLUKA | Per-decay DET_LAT energy 1.12 ± 0.12 | Q28 |
| Host Celeritas vs FLUKA | 1.05 ± 0.12 | Q37 |
| GPU vs CPU Celeritas | Near decays agree (energy 1.02, counts 0.94–0.97) | Q38 |
| CMake build + `run_bib.sh` vs the shell-built binaries | Bit-identical on near decay 6 (CPU binary and CUDA binary in CPU mode) | Q39 |

To check a new site or build: replay the validation decays with `configs/bibval_near.cfg` /
`bibval_far.cfg` (`PRIM_OFFSET` in steps of 40, `N=40`: same decays and seeds as the OSPool jobs)
and run `validation/compare.py <run dirs>`. It pairs decays with the FLUKA, G4 + interface, CPU and
GPU Celeritas arms (`validation/ref_perdecay.csv`, from `export_reference.py`) and prints ratios,
identity flags and s per decay. On the LCG_110a stack, decay 6 must reproduce
`validation/decay6/` byte for byte.

## Credits

The decay source (`BibSource`), the field settings and the lattice geometry are derived from
Daniele Calzolari's lattice-0.8 BIB package (`beamline/CREDITS.md`).
