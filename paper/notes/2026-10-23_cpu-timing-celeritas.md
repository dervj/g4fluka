# cpu-timing-celeritas — findings handoff

**Paper 2 material** (manifest row 10). Keep it out of paper-1 synthesis and drafting.

Date range / commits: 2026-10-21 → 2026-10-23 (session `200dc18e`).
- **Filename date 2026-10-23:** the last physics work was that day: the Celeritas offload tests and the per-energy photon timing measurement. This session's conclusions have not changed since.
- `phase0/CELERITAS.md` (commit `6d9f2b6`, 2026-10-27) was written later by another session from these findings. It adds an electronuclear measurement (2026-10-27) that is not from this session.
- **g4fluka commits from this session, all on 11.2.0-era tooling:**
  - `8428b0c`: `G4FLUKA_LEAN`, RunTimer, TimingBreakdown;
  - `459f64a`: gitignore;
  - `fbae79b`: `run_bench_job.sh`, `bench.sub`, `cputime` campaign;
  - `23ba030`: `analyze_cputime.py`;
  - `7b87701`: gfortran shim;
  - `0f3d50e`: consistency table;
  - `607847f`: optional Celeritas build `G4FLUKA_CELERITAS`.
- **Outside the repository:** `/scratch/jdervan/flukastudy/celeritas/` holds `build_celeritas.sh`, `patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch`, `src-0.7.0`, `install-0.7.0-g4v112-cpu` and `build-0.7.0-g4v112-cpu`.
- **Evidence-durability warning:** every Celeritas test output, the lean-vs-default timing, the track-slot scan and the photon energy-split timing were written to this session's scratchpad (`/tmp/claude-14557/…/scratchpad/{smoke,celer,gsplit}`). Those files no longer exist; only empty directories remain (checked 2026-11-05). Their numbers survive only in transcript `200dc18e` and, partly, in `phase0/CELERITAS.md`. The claims below that rest on them are marked `open`. All of them can be reproduced by rerunning, which a paper session must not do.

## Claims

### CPU benchmark (campaign `cputime`, Geant4 11.2.0)

- Claim: G4/FLUKA event-loop CPU per primary, formed per job on the same slot, then median over jobs (Haswell; Zen 2):
  - W: 2.091194455521881–3.4988230404942295; 2.0812892140279247–3.3572184855326395. These are the minimum and maximum over native and interface, 0.1–1000 MeV.
  - BPE ≤10 MeV: native 1.9168228849631999–3.679431410858945 (Haswell), 2.0252156225781532–4.330190251928798 (Zen 2).
  - BPE ≥50 MeV native: 0.7443864087188201–0.9588586764769158 (Haswell), so native Geant4 is faster than FLUKA there.
  Evidence: `phase0/results/cputime/analysis/ratios.csv` (columns `native_over_fluka`, `interface_over_fluka`); OSPool clusters 42508733 (64 jobs) and 42508784 (one retry, `bench_zen2_W_10MeV_s01`); `phase0/analyze_cputime.py cputime`.
  Status: settled
- Claim: interface/native per-event CPU:
  - W: 0.9122785038512341–1.0443601707062353 (Haswell + Zen 2, all energies; the maximum, 1.0674054707451988, is at Zen 2 W 1000 MeV);
  - BPE 100–200 MeV: 1.214370255379584–1.2533074732701135 (Haswell), 1.227416384045457–1.2377518093616091 (Zen 2).
  Evidence: `phase0/results/cputime/analysis/ratios.csv` (`interface_over_native`).
  Status: settled
- Claim: initialisation (process CPU minus event-loop CPU for Geant4; FLUKA's own "Total time used for initialization"), per configuration over all points:
  - Haswell: native 5.7987–7.8485000000000005 s, interface 9.858–12.8935 s, FLUKA 1.795–3.62 s;
  - Zen 2: native 2.6009–5.24735 s, interface 4.69625–9.343 s, FLUKA 0.756–2.2 s.
  Evidence: `phase0/results/cputime/analysis/summary.csv` (column `init_s`).
  Status: settled
- Claim: the e±/γ ("offloadable") share of Geant4 event-loop time, and the Amdahl bound 1/(1−f_EM):

  | | W f_EM | W bound | BPE f_EM | BPE bound |
  |---|---|---|---|---|
  | Haswell | 0.1958439060666989–0.28848206267527776 | 1.2435396654258803–1.4054459452701338 | 0.023833819046268145–0.11805470949327353 | 1.0244157393600566–1.1338571799906598 |
  | Zen 2 | 0.2304841142384277–0.33312873165985074 | 1.2995183315940553–1.4995397874750434 | 0.016135113152797274–0.11895781255855947 | 1.0163997245643173–1.1350194284158115 |

  Native and interface are combined, 0.1–1000 MeV.
  Evidence: `phase0/results/cputime/analysis/breakdown.csv` (`f_em`, `amdahl_max_speedup`; `*_tb` runs, 6 per point and configuration).
  Status: settled
- Claim: neutrons below 20 MeV in NeutronHP (`f_neutron_lt1eV` + `f_neutron_1eV-20MeV`) take:
  - W: 0.614115486603998–0.736237966532185 (Haswell), 0.5727715657574063–0.7028167725555888 (Zen 2);
  - BPE: 0.32662342702836744–0.8932281156432883 (Haswell), 0.36944955814042435–0.916932242129001 (Zen 2).
  This is the dominant cost, and it is not offloadable.
  Evidence: `phase0/results/cputime/analysis/breakdown.csv`.
  Status: settled
- Claim: weighted by the BIB_v9 in-time neutron spectrum (μ⁺, count weights from `fold_bib.weights`), f_EM is:
  - W: native 0.24275641865789221 / interface 0.24070636706399975 (Haswell); 0.28186947859784683 / 0.27958147067761757 (Zen 2);
  - BPE: 0.025234799156285976 / 0.02424542222326752 (Haswell); 0.01716147979188413 / 0.01657318033434664 (Zen 2).
  G4/FLUKA per BIB neutron in W: native 2.823844220901658, interface 2.765881462688191 (Haswell).
  Evidence: `phase0/results/cputime/analysis/bib_fold.csv` (spectrum `bib_neutron_spectrum_v9_mp_intime.csv`).
  Status: settled
- Claim: offloading only e± (photons kept in Geant4) caps the speed-up at W 1.07–1.13 (Haswell 1.07–1.12, Zen 2 1.09–1.13). Offloading all e±/γ gives 1.24–1.50, so photons are most of the offloadable time in W (f_γ W 0.127–0.218).
  Evidence: derived in-session from `breakdown.csv` columns `f_gamma`, `f_e-`, `f_e+` (native rows), as 1/(1 − f_e− − f_e+). The 2-decimal values are as printed in transcript `200dc18e`; the file holds the unrounded inputs.
  Status: settled (inputs in file; derived values rounded in-session)
- Claim: the per-step breakdown instrumentation (`G4FLUKA_TIMEBREAKDOWN=1`) changes per-event CPU by a factor of 0.9323951435056566–1.1552812488419932, median 1.0222177185116494 (n=64).
  Evidence: `phase0/results/cputime/analysis/overhead.csv` (`tb_over_plain`).
  Status: settled
- Claim: consistency (repetitions on one slot, and the same point on two machines):

  | | job-to-job max/min, median | max | n | within-job rep CV, median | max |
  |---|---|---|---|---|---|
  | Haswell | 1.0608521515533513 | 1.4026542578309462 | 48 | 0.06243383594431316 | 0.15791675566332303 |
  | Zen 2 | 1.0605547576630228 | 2.902161284584906 | 48 | 0.0139887282480876 | 0.09807160498314144 |

  Ratios to FLUKA are formed within each job, so they are robust to this. Absolute ms/event is not.
  Evidence: `phase0/results/cputime/analysis/consistency.csv` (non-`_tb` rows; summary computed read-only on 2026-11-05).
  Status: settled
- Claim: Haswell runs are on one CPU model; Zen 2 runs are not:
  - Haswell: all 32 jobs on Intel Xeon E5-2698 v3 @ 2.30GHz (SU-ITS);
  - Zen 2: four EPYC models: 7352 (4 jobs), 7452 (7), 7532 (15), 7H12 (6).
  Evidence: `phase0/results/cputime/analysis/runs.csv` (column `cpu`); `bench.sub` platform requirements.
  Status: settled
- Claim: interim Haswell job-to-job spread "median 7%, max 40%" and the Zen 2 SKU list "7452/7532/7H12/7352/7F72".
  Status: superseded (2026-10-21, by the complete 64-job analysis above: median 1.0608521515533513, and no 7F72 in the final set, because the 7F72 job failed on gfortran and was retried elsewhere). The memory note `cpu-timing-benchmark` still carries the interim values.
- Claim: the per-event CPU table in `phase0/CPU_TIMING_HANDOFF.md` (wave-2 `provenance.txt` medians) is not usable:
  - mixed hardware;
  - per-step diagnostics in the build;
  - user code at `-O0`;
  - for BPE ≥50 MeV, user time dominated by initialisation (lean event-loop rates are ~0.05–0.3 ms per primary, vs 0.12–0.2 ms in the wave-2 table).
  Evidence: `phase0/CPU_TIMING_HANDOFF.md`; `summary.csv` (e.g. Haswell BPE 200 native `ms_per_event`); `build_fluka/CMakeFiles/g4fluka.dir/flags.make` has `CXX_FLAGS = -std=gnu++17 -faligned-new` and `build_fluka/CMakeCache.txt` has an empty `CMAKE_BUILD_TYPE`, so there is no `-O` flag (re-checked 2026-11-05). This describes the 11.2-era `build_fluka`, not the paper's 11.4.2 binary, whose flags were not checked.
  Status: superseded (2026-10-21, by campaign `cputime`)
- Claim: the default (diagnostic, `-O0`) build is ~13% slower per event than lean at W 200 MeV on ap23 (native 7.42269 vs 6.55666 s for 300 events; interface 2.57257 vs 2.25791 s for 100 events). Lean scorer CSVs are bit-identical to the default build's at the same seed.
  Evidence: bit-identity is stated in the commit `8428b0c` message. The timings were in scratchpad `smoke/{def,lean}_{nat,int}_W200/RunTiming_*.csv`, now deleted, so they are from transcript `200dc18e` only.
  Status: bit-identity settled (commit message); timing open (raw output deleted)
- Claim: the Haswell (E5-2698 v3) worker is ~3.7× slower per event than ap23 (EPYC 7543): W 50 MeV native 26.5248 vs 7.1118 ms.
  Evidence: smoke campaign `smoke_bench` (cluster 42508721) and local `benchtest`. Neither is in the analysed campaign and both raw outputs are gone, so this is from memory (transcript).
  Status: open
- Claim: the `rfluka` wrapper exits 3 ("Incompatible gfortran version") on workers without `gfortran`, although the prebuilt `fluka` never uses it. `run_bench_job.sh` has a shim; `run_fluka_job.sh` (production FLUKA wrapper) does not.
  Evidence: commit `7b87701`; failed job `results/cputime/bench_zen2_W_10MeV_s01/failed_gfortran_out.tar.gz`.
  Status: settled

### Celeritas 0.7.0 (CPU build, Geant4 11.2.0)

- Claim: Celeritas v0.7.0 does not compile against Geant4 11.2.0 as shipped. It treats `G4LogicalSkinSurfaceTable` as a map for `G4VERSION_NUMBER >= 1120`, but 11.2.0 declares `std::vector` (11.4.2 declares `std::map`). A local type-dispatch patch fixes it.
  Evidence: `/scratch/jdervan/flukastudy/celeritas/patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch`; headers `…/geant4-11.2.0-…/include/Geant4/G4LogicalSkinSurface.hh` line 45 and `/cvmfs/sft.cern.ch/lcg/releases/LCG_110a/Geant4/11.4.2/x86_64-el9-gcc13-opt/include/Geant4/G4LogicalSkinSurface.hh`.
  Status: settled
- Claim: 410 of 412 Celeritas CPU tests pass on 11.2.0. The two failures are `geocel/g4/GeantGeo` (trace references for AtlasHgtd, Cmse and Solids) and `orange/g4org/SolidConverter` (segfault).
  Evidence: `/scratch/jdervan/flukastudy/celeritas/build-0.7.0-g4v112-cpu/ctest.log`.
  Status: settled
- Claim: with `CELER_DISABLE=1`, the Celeritas-enabled g4fluka (`build_celer/`) gives scorer CSVs bit-identical to `build_lean` at the same seed, with the slab exit scored by `BoundarySD` (W 200 MeV, native and interface_allhad).
  Evidence: commit `607847f` message.
  Status: settled
- Claim: with offload on, photonuclear is silently dropped for offloaded photons. 15 MeV γ on 50 cm W, 20000 events, same seed: neutron track length 0.817 (plain Geant4) vs exactly 0 with offload; energy deposited 14.28 vs 14.70 MeV per primary. Nothing is logged.
  Evidence: test outputs (scratchpad `celer/pn_g4`, `celer/pn_celer`) deleted; numbers from transcript `200dc18e` and restated in `phase0/CELERITAS.md` §"What we found" 1.
  Status: open (raw output deleted; the mechanism below is settled)
- Claim: the mechanism. The accel layer imports process types `optical | em_basic` only (`em` with muons), and Geant4's `photonNuclear` is `fHadronic`, so it is filtered out before the "unknown process" error branch. `electronNuclear`/`positronNuclear` are filtered the same way.
  Evidence: `celeritas/src-0.7.0/src/accel/SetupOptions.cc` (`to_inp`, `selection = GIDS::optical | …em_basic`); `src/celeritas/ext/GeantImporter.cc` (`ProcessFilter`, `case fHadronic: return which & DataSelection::hadron`).
  Status: settled
- Claim: 0.7.0's gamma-nuclear "onload" is a placeholder.
  - `GammaNuclearInteractor` returns `Interaction::from_onloaded()`; `GammaNuclearModel::step` uses the standard `InteractionApplier`. That treats `onloaded` as a state change (`changed()` is true) and sets the photon energy to the default-constructed result (zero). No code returns the photon to Geant4, and `HadronicInteractor` is not used anywhere.
  - The process is wired only into Celeritas's own physics list (`GeantPhysicsOptions::gamma_nuclear`, default false).
  - Upstream onload work: issues #1894 and #1975, both open with milestone v1.0.0 (checked 2026-10-23); #2084 is open.
  Evidence: `src/celeritas/em/interactor/GammaNuclearInteractor.hh`, `src/celeritas/em/model/GammaNuclearModel.cc` (`step`), `src/celeritas/phys/InteractionApplier.hh`, `src/celeritas/phys/Interaction.hh`, `src/celeritas/ext/GeantPhysicsOptions.hh` line 114; `doc/release-history/v0.7.rst` (#2105 "initial skeleton", #2466 "placeholder models"); GitHub API for issues #1894 and #1975.
  Status: settled
- Claim: Celeritas's GammaNuclearProcess samples the cross section on the device and hands the photon back to Geant4 for the final state, so a local patch enabling it would preserve Geant4's photonuclear physics.
  Status: superseded (2026-10-23, same session, by the code reading above). The hand-back is a placeholder, and the "local patch" plan was abandoned. This was my first reading of the header comment.
- Claim: in CPU mode, Celeritas run time scales with the number of track slots, not with the work. 15 MeV γ on W, 2000 events: `max_num_tracks` 2024 → 21.1072 s, 256 → 2.48185 s, 64 → 0.665271 s; plain Geant4 (`CELER_DISABLE=1`) 0.880731 s event-loop CPU.
  Evidence: scratchpad `celer/slots/*` deleted; from transcript `200dc18e`. The values are also in `phase0/CELERITAS.md` §"What we found" 6, rounded.
  Status: open (raw output deleted)
- Claim: an early 26× Celeritas CPU slowdown (237.011 vs 9.16539 s event-loop CPU, 15 MeV γ W, 20000 events).
  Status: superseded (2026-10-23, by the slot scan above): it was a track-slot sizing artefact, not a real cost. Also, the 64-slot run being faster than Geant4 is not a fair comparison, because the offload run skips photonuclear neutrons and their NeutronHP transport.
- Claim: offload-run warnings:
  - "Omitting coulomb_scat" (deliberate: `ignore_processes = {"CoulombScat"}`, as in the Celeritas example, whose comment says EmStandard MSC is unsupported above 200 MeV);
  - ORANGE "surfaces incompatible with … simple safety" (MSC may take arbitrarily small steps);
  - a ParticleParams size mismatch (4 vs 3), the extra one being `opticalphoton`.
  Multiple scattering is present (`msc-range` action).
  Evidence: `celeritas.out.json` and `g4.err` from scratchpad `celer/on_native`, deleted; from transcript `200dc18e`.
  Status: open (raw output deleted; physics impact of CoulombScat unquantified)
- Claim: Geant4 photonuclear data (G4PARTICLEXS 4.0) starts at W 1.8 MeV, D 2.224, B 6.5, C 7.996, O 11.499 MeV (first number of each file's header; H `inel1` header `0 130 2`). W values just above 1.8 MeV are tiny but nonzero.
  Evidence: `/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-data-11.2.0-evwtpprqrdf56r6b5xnynxrgyvl5wlyr/share/geant4-data-11.2.0/G4PARTICLEXS4.0/gamma/inel{74,1_2,5,6,8,1}` (headers re-read 2026-11-05). Only header line 1 was checked; the "tiny but nonzero" statement comes from reading the W file body in-session.
  Status: settled (thresholds); open (sub-threshold magnitude)
- Claim: the share of photon time at or above 2 MeV, measured with a scratch TimingBreakdown variant (photon category split at 2 and 6 MeV pre-step KE; native, ap23):
  - W: ≤1% for photon and neutron beams;
  - γ on BPE at 50 MeV: 20% (≥6 MeV).
  Speed-up caps:
  - all EM offloaded: photon beams on W 15/50/200/1000 MeV give ×21.58 / ×31.20 / ×55.03 / ×27.56;
  - photons below 2 MeV plus e±: ×18.23 / ×23.63 / ×41.75 / ×25.59;
  - neutron beams on W 10–1000 MeV: no change (×1.19–1.48).
  e±/γ are 95–98% of Geant4 time for photon beams on W.
  Evidence: the scratch worktree was removed (2026-10-23) and the outputs in `gsplit/*` are deleted; from transcript `200dc18e`; restated in `phase0/CELERITAS.md` and `PAPER_FRAMING.md` (rounded).
  Status: open (raw output deleted; 11.2.0; single runs, no repeats)
- Claim: energy-split photon offload (photons below ~1.8 MeV to Celeritas; higher-energy photons tracked by Geant4 and re-handed when they scatter below threshold) keeps photonuclear exact.
  Status: open. It was designed, not built, and descoped by the user on 2026-10-23 pending a conversation with a Celeritas developer.

## Methods details worth stating in the paper

- **Lean build:** `-DG4FLUKA_LEAN=ON -DCMAKE_BUILD_TYPE=Release` (`-O3 -DNDEBUG`). It compiles out every SteppingAction/MeshSD diagnostic, leaving exactly FLUKA's scorers: 5 USRBDX, USRYIELD, 2 USRBIN. Staged as `g4fluka_lean_3aaae855f7b7`, which `bench.sub` notes was removed from OSDF on 2026-10-27.
- **Timers:**
  - Event-loop CPU is `std::clock` from BeginOfRunAction to EndOfRunAction, so physics-table building is excluded. A warm mark after 10% of events is also recorded. Output: `RunTiming_<tag>.csv`.
  - FLUKA figures are its own `.out` lines: "Total time used for initialization" and "Total CPU time used to follow all primary particles".
- **Per-step breakdown:** wall time (`steady_clock`) between consecutive UserSteppingAction calls, charged to the step's particle and, for neutrons, its pre-step KE band. This captures the step's physics, SD scoring, and track-start overhead on the first step.
- **Job design:** one OSPool job per (platform, point), all configurations back to back on one slot: native, interface_allhad (flags off), FLUKA plain PRECISIO `fluka`, and native/interface with the breakdown. There are 3 repetitions with rotating order and 2 jobs per point per platform. Events are sized for ~45 s for the slower Geant4 configuration on ap23 (`make_jobs.py` `CPUTIME_NEV`).
- **Platforms:** Haswell: `CpuFamily 6, CpuModelNumber 63, CpuCacheSize 40960`. Zen 2: `CpuFamily 23, CpuModelNumber 49`. See `bench.sub`.
- **Physics versions:** Geant4 11.2.0 (muoncollider release 2.9) with the then-current interface (11.2.0 copy, FlukaCern-V11-01-00 per the `interface-direction-bug` memory note). This is NOT the paper's 11.4.2 configuration.
- **Celeritas build:** v0.7.0, CPU-only, ORANGE, double precision, against the same 11.2.0. Recipe `celeritas/build_celeritas.sh`. The g4fluka build needs `-DCMAKE_PREFIX_PATH=<install>` for the bundled nlohmann_json.
- **Celeritas integration:** `TrackingManagerConstructor` on the active physics list, serial run manager. Options in `g4fluka.cc` `MakeCelerOptions`: `max_num_tracks` 2024, `initializer_capacity` 2024×128, `ignore_processes {"CoulombScat"}`, uniform along-step (no field), `sd.ignore_zero_deposition=false`.

## Caveats and unverified assumptions

- **Geant4 version:** all timing and Celeritas work is on Geant4 11.2.0 with the old interface copy. The paper's configuration is 11.4.2 + unified (`v114p`). No timing has been run on it. 11.4 changes the capture model and the photonuclear de-excitation, which may shift the HP neutron and photon time shares. B4 in `PAPER_SPLIT_ROADMAP.md` already notes "CPU on 11.4.2".
- **Arms timed:** native and interface flags-off, not the unified configuration (NRESP71, PR #119 capture fix, RadioactiveDecay on, prompt tagging).
- **Absolute ms/event** depends on the worker by up to 1.4026542578309462 (Haswell, same model) or 2.902161284584906 (Zen 2, mixed SKUs). Quote ratios and time shares, not absolute times, unless the proposed same-model follow-up is done. The user's collaborator recommended Xeon Platinum 8260/8452Y; with muoncollider CVMFS + EL9 only 5 / 17 slots matched on 2026-10-21 (from memory, no file checked).
- **f_EM depends on platform** (Haswell vs Zen 2 differ by ~3–4 points in W), so give ranges.
- **Breakdown attribution:** the time to start a track is charged to its first step. The clock read costs ~20 ns per step (estimated, not measured separately).
- **e±/γ share is a neutron-beam figure.** Real BIB is mostly γ/e±, so for BIB it is a lower bound. The photon-beam figures are single, unrepeated ap23 runs on deleted outputs.
- **Celeritas tests** were CPU-only, small (≤20000 events), single-seed, with no GPU. CoulombScat was ignored and its physics impact is unquantified.

## Open questions

- Restore durable evidence for the `open` Celeritas and photon-split numbers. It needs a rerun (user's call); this session must not run it.
- Timing on 11.4.2 + the unified configuration, if paper 2 quotes CPU at all (roadmap B4).
- A same-CPU-model follow-up (e.g. Xeon 8452Y at Colgate) for absolute ms/event.
- The outcome of the user's conversation with a Celeritas developer:
  - onload timeline (#1894 / #1975);
  - whether the energy-split design is sound;
  - the impact of CoulombScat;
  - a Celeritas build against 11.4.2 on EL9 (not tried).
- Electro/positron-nuclear are also dropped under offload. Their size is measured in `phase0/CELERITAS.md` by another session, not here.
- GPU throughput: nothing measured.

## Claim check

- C1: not-my-area. This session's work used Geant4 11.2.0 (release 2.9) and the 11.2.0 interface copy, not 11.4.2.
- C2: not-my-area
- C3: not-my-area
- C4: not-my-area
- C5: not-my-area
- C6: not-my-area
- C7: not-my-area
- C8: not-my-area. The CPU benchmark ran its own FLUKA (plain PRECISIO, `fluka`) for timing only, not as a physics reference.
- C9: not-my-area
- C10: not-my-area
- C11: not-my-area. The CPU grid used 0.1, 1, 10, 50, 100, 200, 500, 1000 MeV (`make_jobs.py` `CPUTIME_NEV`), consistent with it.
- C12–C23: not-my-area
- C24: not-my-area for the 7.2% / 76% figures. This session's BIB fold used `phase0/bib/bib_neutron_spectrum_v9_mp_intime.csv` through `fold_bib.py` (`DEFAULT_SPECTRUM`).
- C25: not-my-area
- C26: not-my-area
- C27–C34: not-my-area. This session only noted that offloaded e± lose electronNuclear; it did not measure the cross section.
- C35:
  - confirm, parts 1 and 2: W G4/FLUKA is 2.0812892140279247–3.4988230404942295 (`ratios.csv`); W f_EM is 0.1958439060666989–0.33312873165985074 with the Amdahl bound ≤1.4995397874750434 (`breakdown.csv`), all on 11.2.0.
  - contradict, wording of part 3: "for photon beams on W the cap is ×18–55" merges two configurations. With all e±/γ offloaded the photon-beam cap is ×21.58–55.03 (15/50/200/1000 MeV). ×18.23–41.75 is the cap with the energy-split workaround (photons <2 MeV + e±). Correct statement: ×22–55 offloading all EM, ×18–42 with the energy split (as in `phase0/CELERITAS.md`). Source: transcript `200dc18e`; the raw output is deleted, so these are open.
- C36: confirm. Mechanism settled from source (`accel/SetupOptions.cc` `to_inp`; `celeritas/ext/GeantImporter.cc` `ProcessFilter`). Empirical test: neutron track length 0.817 vs 0 (15 MeV γ, W), raw output deleted, so open. Electro/positron-nuclear are dropped by the same filter.
- C37: not-my-area. That decision came after this session; the CPU benchmark timed the native arm as well.
- C38: not-my-area
