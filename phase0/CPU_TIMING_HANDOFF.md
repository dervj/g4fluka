# CPU timing benchmark: handoff brief

The main study compares Geant4 alone ("native"), Geant4 with the FLUKA.CERN interface (PEANUT), and standalone FLUKA. This side task was left out of it so that a separate chat can do it.

## Goal

Measure the CPU cost per event of all three, so the paper can motivate the move to Celeritas (GPU offload).

The decisive number for Celeritas is not just the total. Celeritas offloads the EM showers (e±, γ) to a GPU, while hadronic and low-energy neutron physics stay on the CPU. So the benchmark also needs **the fraction of G4 CPU time spent on EM** for each configuration. That fraction caps the achievable speedup (Amdahl's law). For neutron-heavy tungsten and BPE workloads, a large share of the time may be in the NeutronHP transport of low-energy neutrons, which doesn't offload.

## What exists already (and why it isn't publishable)

Phase 0 wave 2 records user CPU time per job in each job's `provenance.txt`, under `phase0/results/wave2/*/extract/`.

Median ms per event (G4 native / G4 + interface / FLUKA):

| | 0.1 MeV | 10 MeV | 200 MeV | 500 MeV | 1 GeV |
|---|---|---|---|---|---|
| W 50 cm | 0.92 / 0.88 / 0.34 | 4.1 / 2.7 / 0.96 | 40 / 41 / 15 | 70 / 102 / 16 | 173 / 126 / 61 |
| BPE 10.5 cm | 0.98 / 0.68 / 0.21 | 0.75 / 0.89 / 0.37 | 0.14 / 0.15 / 0.12 | 0.15 / 0.20 / 0.12 | 0.20 / 0.15 / 0.12 |

There are two reasons these numbers can't go in the paper:

1. **Mixed hardware.** The same job ran up to ~7× slower on some OSPool nodes than on others.
2. **Unfair instrumentation.** The G4 build carries heavy per-step diagnostics in `SteppingAction`: photon origin, capture energetics, production inventories, vertex tallies and more. FLUKA runs only its scoring cards.

## Suggested approach

- **A lean G4 build** with a compile-time switch that keeps only what matches the FLUKA scorers: the exit-boundary spectra and the slab meshes. Everything else in `SteppingAction`/`MeshSD` is diagnostic. One way is a CMake option that compiles the diagnostic blocks out.
- **One machine, all configurations.** Run every configuration in the same OSPool job, back to back, or on one dedicated node, with a few repetitions each. Report initialisation separately from per-event cost.
- **Configurations:**
  - G4 native (`FTFP_BERT_HP`)
  - G4 + interface (`interface_allhad`, flags off)
  - FLUKA (plain `PRECISIO`, `fluka` executable)
- **Points:** the Phase 0 grid. At minimum W and BPE at 1, 50, 200 MeV and 1 GeV, plus the BIB-relevant low energies.
- **Breakdown of where the time goes:** for the Celeritas question, time per particle type (e±/γ vs hadrons vs neutrons below 20 MeV). For example, accumulate wall-clock time per track type in a lean stepping or tracking action, or use a profiler if one is available on the node. `perf` was not available on ap23.

## Practicalities

- **Tooling:** reuse the Phase 0 tooling in `g4fluka/phase0/` (`make_jobs.py`, the `run_*_job.sh` wrappers, the `*.sub` submit files, OSDF inputs).
  - Commit before generating jobs.
  - Stage new binaries under their md5 name in `/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy/`, and keep that shared area small.
- **Concurrency:** the photonuclear chat also works on branch `phase0` and rebuilds `build_fluka`. Coordinate before rebuilding binaries or editing `SteppingAction.cc`.
- **Silent fallback:** the interface build silently falls back to plain G4 if misconfigured. Keep the wrappers' log checks.

## Pointers

- Memory notes (`~/.claude/projects/-scratch-jdervan-flukastudy/memory/`): `paper-scope-decisions`, `wave2-grid-results`.
- The CPU-median extraction used for the table above was an inline script over the `provenance.txt` files: user time divided by events (× cycles for FLUKA), median over jobs.
