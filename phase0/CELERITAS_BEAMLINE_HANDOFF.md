# Handoff: first Celeritas run in the beamline + nozzles BIB setup

> **Terminology (2026-12-02):** decays are split by decay position into **near** (z ≥ −50 m, 22.91% of decays) and **far** (z < −50 m). Earlier text called these "hot" and "cold"; file, list and arm names keep that spelling (`prim_hot*.csv` = near, `prim_cold.csv` = far, `*_hot` / `*_cold` runs and outputs).

Brief for a separate chat. Written 2026-12-02 at the user's request. Start with: "Run Celeritas in the beamline from `g4fluka/phase0/CELERITAS_BEAMLINE_HANDOFF.md`."

Paths are relative to `/scratch/jdervan/flukastudy/g4fluka/` unless absolute.

## Outcome (2026-12-02; log `CELERITAS_BIB_LOG.md` Q30–Q33)

- **Steps 1–4 done (local, host CPU).** Integration: black-hole step action and DET_LAT SD inside Celeritas, solenoid as a volume-restricted uniform field, quads/dipoles field-free (`CelerBeamline.hh`; build `build_g4v114u_celer_bl.sh`, binary `build_g4v114u_celer_bls2`). `CELER_DISABLE=1` is bit-identical to the matched build.
- **ORANGE gave zero safety** in every volume with off-axis cylinders, cones or rotated solids, so MSC took 7× more steps than in Geant4. Fixed with a local Celeritas patch (`celeritas/patches/0002-*`, install `install-0.7.0-g4v1142-cpu-safety2`).
- **Question 1:** yes. On 320 paired near decays the DET_LAT output matches Celeritas off within statistics (n count 1.10 [1.02, 1.17], γ count 0.86 [0.74, 1.02]; spectra same). Far stratum (120 decays) inconclusive.
- **Question 2 (host):** per unbiased decay, G4 + int 52.7 s, + host Celeritas 47.8 s (×1.10), Geant4-side floor with the real router 19.3 s → GPU ceiling ×2.7; FLUKA 99.5 s. ORANGE track initialisation (18–25 µs per handed-over track) limits host Celeritas.
- **Open, ask first:** step 5 (GPU: needs the patch in the CUDA build, a CUDA black-hole kernel, beamline staging) and step 6 (OSPool Celeritas arm of `bibval1`). Queued locally: v2 far 0–119 and near 320–679 (`beamline/yieldgap/queue_q30b.txt`).
- **2026-12-26:** v2 runs analysed (log Q36: near 640 OK, far untested). Step 6 submitted 2026-12-26 (OSPool cluster 44691680, user-approved): campaign `bibval1c` (52 jobs, near 0–1679 + far 0–399, same inputs tarball and seeds as `bibval1`), `ospool/stage_bibval_celer.sh`, `run_bibval_job.sh` code `celer`, `analyze_bibval.py --arm bibval1c_celer`; README section "Celeritas arm". Smoke tests in the job image: near 0–1 bit-identical to the local run, far 0–1 OK, near 6 and 322 wrote Celeritas SD entries with origin lines; all checks pass. **2026-12-27: step 5 done (log Q38): GPU beamline runs, near matches CPU Celeritas; cluster 44721923.** **2026-12-29: framework hardening (log Q39): `beamline/framework/` (CMake build, `run_bib.sh`, configs, site profiles, region cuts); bit-identical to bls3 on decay 6. Next: Perlmutter build + GPU vs CPU-node throughput.**

## Why

Paper 2's headline is FLUKA vs **G4 + interface + Celeritas** for the beamline + nozzles BIB (memory `paper2-deliverable-focus.md`). So far:
- Celeritas (0.7.0, with the per-track router `CelerRouter`, γ/e⁻ < 6 MeV, e⁺ < 5 MeV) reproduces plain Geant4 in slabs: Edep 1.000, neutron flux 0.99–1.00, exit tallies within errors; GPU = host Celeritas (`CELERITAS.md`, 2026-11-18 to 2026-11-23).
- In the beamline, matched G4 + interface **with Celeritas disabled** gives per-decay DET_LAT counts within 5% of FLUKA and energy 1.12 [1.00, 1.24] (`CELERITAS_BIB_LOG.md` Q28; split by decay location is not reproduced).
- **Celeritas has never run in the beamline.** Its beamline speed-up (cap ×3.3, ×2.8 with magnet routing) is an estimate from the router-mimic `k6` arm and per-step time attribution (Q21), not a measurement.

Questions:
1. Does G4 + interface + Celeritas run the beamline setup correctly, and does its DET_LAT output match G4 + interface without Celeritas (counts and spectra by species, in time and late)?
2. What is its CPU time per decay (host Celeritas), and on a GPU (ask first), against matched G4 + interface and FLUKA?
3. Directly against FLUKA, on the same decays as the `bibval1` campaign (FLUKA outputs already exist)?

## Rules for this session

- Interface-only scope: G4 + FLUKA interface (± Celeritas) vs FLUKA. No native-Geant4 investigation.
- Record each question and answer in `phase0/CELERITAS_BIB_LOG.md` as Q30, Q31, … with evidence paths, in the existing style.
- **Local node:** the user slice is capped at 4 cores. Run at most 4 jobs at once; use CPU time (`RunTiming` `cpu_s` / `warm_cpu_s`), not wall time.
- **Ask the user before** submitting OSPool or GPU campaigns, and before committing to the g4fluka repo. The beamline code and the yield-gap tools are uncommitted.
- Never overwrite reference runs: `beamline/runs/budget/`, `beamline/fluka_bib_timing/runs/s{1..4}_n25/`, `beamline/yieldgap/runs/` and `beamline/yieldgap/ospool/results/bibval1*`. New runs go in new directories.
- Figures: FLUKA vs G4 + interface (+ Celeritas) with fixed colours, following `phase0/paper_figures.py`.
- Heavy tails: per-decay DET_LAT energy has CV ≈ 4–8 (Q26, Q28). Validate on counts and spectra with paired decays; energy needs thousands of decays. Analyse only complete sets of jobs (burst decays finish last; Q28).
- No claim about Celeritas in the beamline on the poster or in the paper until question 1 is answered.

## What the integration lacks for the beamline (do this first)

Celeritas 0.7 takes over every routed e±/γ for good: it never hands a track back, and Geant4's stepping action never sees it. Today's integration was built for slabs:

1. **Magnetic field: none.** `g4fluka.cc` `MakeCelerOptions()` sets `UniformAlongStepFactory()` with zero field. The beamline has the 5 T solenoid and 13 dipole/quad fields (`BeamlineMode`, `beamline/field_table.txt`). Q19b:
   - the solenoid is uniform (0, 0, 5 T) in a fixed set of IP100 volumes → `UniformAlongStepFactory(field, volumes)`;
   - the dipoles/quads can't be represented (covfie is OFF in both Celeritas builds). Options: (a) a router volume rule that keeps e±/γ inside magnet cells in Geant4 (sub-threshold e⁻ in quad/dipole vacuum `IFAv8vi`, `IF1v8vi`, `D1av8vi` are 4.3% of time); (b) field-free Celeritas there, measured first with a plain-Geant4 test; (c) rebuild with covfie and a Cartesian map.
   - Note Q21: sub-threshold e± spiralling in `BP_VAC` inside the solenoid are 21.6% of G4 time, so the solenoid field must be in Celeritas or the speed-up shrinks.
2. **DET_LAT scoring.** Entries are recorded in `BeamlineMode`'s stepping action (`src/BeamlineMode.cc`, flags 1/2 near line 641). A Celeritas track crossing into DET_LAT is invisible to that. Celeritas calls Geant4 sensitive detectors attached to logical volumes (slabs: `BoundarySD` on the exit region, `opts.sd.ignore_zero_deposition = false`). DET_LAT needs an SD that writes the same `BIB_hits` columns on entry. Many DET_LAT photons are below 6 MeV, so this matters for the γ output.
3. **Black holes.** The 7 volumes with GDML aux `FlukaBlackHole=1` (incl. DET_LAT) kill tracks in the stepping action. Celeritas doesn't know them, so its tracks would continue through them and could re-emerge and be counted twice. Find out what 0.7 supports for killing tracks in a volume; otherwise route tracks entering those volumes to Geant4, or deduplicate entries per track, and measure the effect.
4. **Not needed in Celeritas:** STUCKKILL (Geant4 navigator only), SR (SR from e± below 5–6 MeV is negligible; above, they stay in Geant4), origin tags (Celeritas tracks have no hadronic descendants). `G4FLUKA_BEAMLINE_ORIGIN` will show Celeritas-produced DET_LAT entries without ancestry; that's fine.
5. **Geometry.** ORANGE matched Geant4 on the repaired lattice GDML (`CELERITAS.md` 2026-11-17); the VecGeom/G4VG path can't convert `G4MultiUnion`, but beamline mode rebuilds those as `G4UnionSolid` chains at load time (Q21). Check the ORANGE warning "surfaces incompatible with simple safety" for tiny MSC steps.
6. **Track-buffer sizes.** CPU time scales with `max_num_tracks` (`CELERITAS.md`, finding 2); 2024 is the CPU default in `MakeCelerOptions()`. Size it for a BIB event.

## Steps

1. **Read:** this brief; `CELERITAS_BIB_LOG.md` Q19b, Q21, Q26–Q29; `CELERITAS.md` (router, thresholds, GPU sections); `include/CelerRouter.hh`, `src/CelerRouter.cc`; `g4fluka.cc` (`MakeCelerOptions`, router install); `src/BeamlineMode.cc`; `beamline/yieldgap/run_g4.sh`.
2. **Integration (CPU Celeritas, local):** items 1–3 above, opt-in through environment variables so that with them unset the binary is identical to the matched G4 + interface build. Smoke test with conditioned decays (`G4FLUKA_BEAMLINE_ZWINDOW`, `G4FLUKA_BEAMLINE_EMIN_GEV`; `beamline/runs/display/window.sh`).
3. **Validation against G4 + interface (local, host Celeritas):** same matched config (SR on, STUCKKILL=15, 100 keV cuts), same decay list (`beamline/yieldgap/prim_hot6k.csv`, start with the 80 decays of `org_g4_sr1sk15_o0_n80`), Celeritas on vs off. Compare DET_LAT counts and spectra by species, in time and late, plus the router counters (`[celer-router]` lines) and energy handed to Celeritas. A few hundred decays give counts to about ±5–10%.
4. **Timing (local):** CPU s/decay for Celeritas on (host) vs the matched G4 + interface arm and the `k6` router mimic (`G4FLUKA_KILLBELOW_MEV=6,6,5`), 4 × 25 decays, timers off. This also does the open handoff step 6 of `BIB_YIELD_GAP_HANDOFF.md` (cut/k6 with SR + STUCKKILL=15) if not done elsewhere.
5. **GPU (ask first):** CUDA build of the same sources (`KIND=cuda bash build_g4v114u_celer.sh` builds the base; `build_g4v114u_celer_syn.sh` is CPU-only and copies objects from `build_g4v114u_celer_gcut`, so a CUDA variant needs `build_g4v114u_celer_gcut_cuda`); jobs via `phase0/gpu.sub` + `run_gpu_job.sh` (V100/A100/H100 only). Host memory per beamline job is 5–6 GB.
6. **Against FLUKA (OSPool, ask first):** a Celeritas arm of the `bibval1` campaign on the same decay lists and seeds (`beamline/yieldgap/ospool/`, `make_bibval_jobs.py`, `analyze_bibval.py`); the FLUKA outputs are already in `ospool/results/bibval1/`. Compare Celeritas vs FLUKA and vs `bibval1_g4` (Celeritas off) with the same stratified analysis.

## Existing setup

- **Matched G4 + interface beamline run:** `beamline/yieldgap/run_g4.sh` (macro, environment: `G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119 G4FLUKA_PHOTONUC=fluka G4FLUKA_GAMMACUT_KEV=100 G4FLUKA_BEAMLINE_SYNRAD=1 G4FLUKA_BEAMLINE_STUCKKILL=15`, primaries list + offset, GDML, field table, TRAJb). Celeritas is disabled there by `CELER_DISABLE=1`.
- **Binary:** `build_g4v114u_celer_syn2/g4fluka`, a CPU Celeritas build (Celeritas 0.7.0 on Geant4 11.4.2, `celeritas/install-0.7.0-g4v1142-cpu`), OSPool copy `g4fluka114us_011778d7c1b6`. Runs in the osgvo-el9 apptainer with LCG_110a.
- **Router:** `G4FLUKA_CELER_ROUTE=off` sends everything to Celeritas (wrong for photonuclear); `G4FLUKA_CELER_ROUTE_MEV="g,e-,e+"` overrides thresholds (default 6,6,5).
- **Outputs:** `BIB_hits_BIB_mu+.csv`, `BIB_decays_*.csv`, `RunTiming_*.csv`, `BIB_origin_*.csv`, `BIB_hardroot_*.csv`; analysis `beamline/yieldgap/analyze_paired.py`, `analyze_origin.py`, `ospool/analyze_bibval.py`.
- **Reference numbers:** matched G4 + interface 52.8 CPU s per near decay (local); FLUKA 75 s per near decay, 99.5 s unbiased (Q23, without the origin routines); G4 + interface `cut` 55.9 s and `k6` 16.9 s per unbiased decay (Q21, without SR/STUCKKILL).

## Report back

- Log entries Q30+ in `phase0/CELERITAS_BIB_LOG.md`.
- A short summary for the user: does Celeritas run the beamline correctly and match Celeritas-off output; measured time per decay (host, GPU if run) against G4 + interface and FLUKA; what stays in Geant4 because of fields or black holes, and what that costs.
- Update memory: `celeritas-integration.md` and `beamline-time-budget.md`, and their MEMORY.md lines.
