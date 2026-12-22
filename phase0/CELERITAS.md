# Celeritas in g4fluka: status and questions for the Celeritas developers

Status as of 2026-10-27. Written to prepare a conversation with a Celeritas expert. The integration is **paused** until then: nothing below is being built.

## Why Celeritas is in this study

- **The paper.** One paper (`PAPER_FRAMING.md`). Part A shows that Geant4 with the FLUKA.CERN interface reproduces FLUKA for neutron transport in W and BPE slabs. Part B moves the FLUKA part of the muon-collider beam-induced background (BIB) simulation into Geant4: first a FLUKA→Geant4 handoff at the tungsten nozzle, then a Celeritas speed-up.
- **Where the time goes.** In the nozzle, TeV electrons from muon decays shower in W. Most BIB neutrons come from **photonuclear** reactions in those showers.
  - For photon beams on W, e±/γ take 95–98% of Geant4 CPU time, so offloading EM to Celeritas could pay off a lot.
  - For neutron beams it is only 20–33% (W) and 2–12% (BPE), which caps the speed-up at about 1.5×.
  - Source: `CPU_TIMING_HANDOFF.md` and the CPU timing benchmark, measured on Geant4 11.2.
- **The constraint.** Celeritas must not change the physics that the study validates. The photonuclear neutron source in particular has to survive offloading.

## What exists

| Item | Detail |
|---|---|
| Celeritas | v0.7.0 (released 2026-10-11), CPU-only build, ORANGE geometry, double precision. Recipe `celeritas/build_celeritas.sh`; source `celeritas/src-0.7.0`, install `celeritas/install-0.7.0-g4v112-cpu`. |
| Geant4 | 11.2.0 from the muon-collider release 2.9 (CVMFS). 0.7.0 does not compile against it as shipped: it assumes `G4LogicalSkinSurfaceTable` is a map from 11.2.0 on, but 11.2.0 still has a vector. Local fix: `celeritas/patches/0001-skin-surface-table-type-dispatch-g4-11.2.0.patch`. |
| Tests | 410/412 pass. The 2 failures are complex-solid geometry (GeantGeo trace references for ATLAS HGTD/CMS/solids; the `orange/g4org` SolidConverter segfaults). |
| g4fluka build | CMake option `G4FLUKA_CELERITAS` (commit `607847f`), build dir `build_celer/`. It registers `celeritas::TrackingManagerConstructor` on the active physics list (native FTFP_BERT_HP or the FLUKA interface list), so e⁻/e⁺/γ go to Celeritas. `CELER_DISABLE=1` at run time gives plain Geant4 from the same binary. |
| Options | `max_num_tracks` 2024, `initializer_capacity` 2024×128 (from the trackingmanager-offload example), `ignore_processes = {"CoulombScat"}`, uniform along-step (no field), `sd.ignore_zero_deposition = false`. |
| Scoring | Offloaded tracks never reach the SteppingAction, so in this build slab-exit spectra are scored by a sensitive detector (`BoundarySD`) on the downstream region. With `CELER_DISABLE=1`, all 8 scorer CSVs are bit-identical to the lean build at the same seed (W 200 MeV, native and interface). |

## What we found

1. **Photonuclear is silently dropped for offloaded photons.**
   - Test: 15 MeV γ on 50 cm W. Neutron track length is 0.817 (plain Geant4) and exactly 0 with offload. There is no warning or error.
   - Cause: the Geant4 import (accel layer) takes only `em_basic|optical` process types. `photonNuclear` is a Geant4 hadronic-type process, so it is filtered out.
   - In 11.2 it is also nested inside `G4GammaGeneralProcess`.
2. **Electro- and positronuclear are dropped the same way** for offloaded e±.
   - We measured their size without Celeritas (W, 5 GeV e⁻ shower, 2026-10-27): 0.64% of hadronic interactions and 0.72% of neutrons in Geant4; 0.77% and 0.67% in FLUKA.
   - Small, but non-zero, and also silent.
3. **0.7.0's gamma-nuclear is a skeleton.**
   - `GammaNuclearProcess` samples the cross section on the device and is meant to hand the photon back ("onload") to Geant4 for the final state.
   - In 0.7.0 that hand-back is a placeholder: `InteractionApplier` treats `Action::onloaded` as a state change and zeroes the photon energy, and nothing returns the photon to Geant4.
   - It is wired only into Celeritas's own physics list (`gamma_nuclear` option, default off). Release notes call it an "initial skeleton".
   - Real onload is upstream issues #1894 and #1975, milestone v1.0.0. A local patch is not viable.
4. **Single Coulomb scattering is ignored.** Celeritas has no single Coulomb scattering, which FTFP_BERT's EM option 0 pairs with WentzelVI MSC above 100 MeV. The physics impact is not quantified.
5. **ORANGE warning:** "surfaces incompatible with simple safety". MSC may then take very small steps.
6. **CPU-mode time scales with `max_num_tracks`, not with the work.**
   - 15 MeV γ on W: 2024 slots 21 s, 256 slots 2.5 s, 64 slots 0.67 s; plain Geant4 0.88 s.
   - CPU validation runs must size slots to the workload (`/celer/maxNumTracks`, set before initialisation).
   - There is no GPU timing yet.

## Workaround designed (not built): energy-split photon offload

- **Routing.** Photons below about 1.8 MeV go to Celeritas. Higher-energy photons stay in Geant4 and are handed to Celeritas once they scatter below that energy.
- **Why 1.8 MeV.** It is below every photonuclear threshold in our materials. The data starts at W 1.8, D 2.2, B 6.5, C 8.0 and O 11.5 MeV (G4PARTICLEXS).
- **Speed-up kept** (measured on ap23 from per-energy photon CPU time): photon time at or above 2 MeV is ≤1% for photon and neutron beams on W. The split therefore keeps ×18–42 on W for photon beams, vs ×22–55 offloading all EM.
  - Exception: 50 MeV γ on BPE has 20% of its photon time above 6 MeV.
- **Electrons** would also need either the same treatment or acceptance of the ~0.7% electronuclear loss.

## Changes since the integration that bear on it

- **Geant4 version.** The study now uses Geant4 **11.4.2** (MAIA runs 11.4; production grid on 11.4.2 from LCG_110a). The Celeritas build is still against 11.2.0, and the CVMFS sft 11.4.x builds are Ubuntu-only. A Celeritas build against 11.4.2 has not been tried.
- **11.4.2 differences relevant here:**
  - W photonuclear cross section: since 11.3, `G4GammaNuclearXS` routes Z=74 to CHIPS.
  - The 11.2.0 `G4GammaGeneralProcess` bug that dropped photonNuclear above 100 MeV is fixed from 11.2.1.
- **Unified matched configuration (agreed 2026-10-27).** Geant4 runs with: FLUKA interface for all hadrons; NRESP71 on; the per-isotope capture cross section (`G4FLUKA_CAPXS=hp`); RadioactiveDecay **on**.
  - "Prompt" vs "delayed" is decided at scoring time, by tagging tracks that descend from ground-state β/EC/α decays (`W_DECAY_EDEP.md`).
  - Some of those delayed particles are e±/γ (β⁻ electrons, decay gammas, β⁺ annihilation photons). Under offload, their energy deposits must still be attributable to a tagged ancestor.
- **EM shower comparison** (W and BPE, 11.4.2, e⁻ 2 and 5 GeV and γ 15 MeV–1 GeV) is planned as a contained study before the nozzle work. It gives the Geant4-only baseline that a Celeritas run would have to reproduce.

## Questions for the Celeritas developers

**Photonuclear (the blocker)**
1. Timeline and scope for gamma-nuclear onload (#1894/#1975, v1.0.0)? Will it return the photon to Geant4 for the final state with the user's own Geant4 photonuclear process (CHIPS/`G4GammaNuclearXS` + Bertini/`GammaNPreco`), so the Geant4 model and cross section are kept?
2. Until then, is there a supported way to offload by energy or a particle predicate (photons below a threshold only), or to return a track to Geant4 when its energy crosses a threshold? Is the split design above sound, or is there a better pattern?
3. Electro/positron-nuclear: same onload path planned? Any interim option?
4. Could the Geant4 import warn, or fail, when it drops a process registered for an offloaded particle? The current silent drop is how we nearly missed it.

**Physics fidelity**
5. Single Coulomb scattering (`CoulombScat`) is ignored. What is the expected effect for e± above 100 MeV in thick W? Is there a recommended EM configuration for validation against Geant4 option 0?
6. Are Geant4 production cuts (0.1 mm range cut here) and per-region cuts honoured exactly? Are fluorescence/Auger and Rayleigh treated as in Geant4 option 0?
7. What validation against plain Geant4 do they recommend for thick high-Z showers (observables, tolerances)?

**Geometry and versions**
8. Recommended Celeritas version for Geant4 **11.4.x** on EL9 (AlmaLinux 9)? Any known issues? Is the 11.2.0 skin-surface patch still needed?
9. ORANGE vs VecGeom for the MDI nozzle (cones/polycones, many volumes): which backend, and what does the "simple safety" warning cost in MSC? The two failing complex-solid tests worry us for the nozzle geometry.

**Scoring and integration**
10. Under offload, what step and track information reaches Geant4 sensitive detectors: global time, creator process, parent track ID, user track information? We need to tag energy deposits from decay-descended e±/γ (delayed vs prompt). Can a user flag on the parent G4Track propagate into Celeritas hits?
11. Offloaded tracks bypass `G4UserSteppingAction`. Is there a supported hook for boundary-crossing tallies, or are sensitive detectors the only path?

**Performance**
12. CPU mode: recommended `max_num_tracks` and initializer settings for validation runs, given that run time scales with slots? Typical GPU throughput for thick-W EM showers from neutron or photon sources? Memory per GPU for the MDI geometry? How does it combine with multi-threaded Geant4?

## Status 2026-11-17: unified configuration on Geant4 11.4.2

### Celeritas build
- **Recipe:** Celeritas 0.7.0, CPU, built against LCG_110a Geant4 11.4.2 in the OSPool EL9 image: `celeritas/build_celeritas_v114.sh`, install in `install-0.7.0-g4v1142-cpu`.
- **Geometry:** core geometry is ORANGE. VecGeom 1.2.9 comes from LCG_108a, because LCG_110a's 2.1.1 is rejected by 0.7.
- **Workarounds:**
  - CMake stubs for Motif and EXPAT (not in the image).
  - The bundled GTest, because LCG's libgtest.a is not PIC.
  - G4VG's own tests switched off.
- **Tests:** 425/425 pass. The two app/celer-geo tests time out only under `-j32` load. The 11.2.0 complex-solid failures are gone.

### g4fluka build and checks
- **Build:** `g4fluka/build_g4v114u_celer.sh` builds the unified binary with Celeritas compiled in. `CELER=0` builds the matching lean reference.
- **Bug fixed:** in BoundarySD builds, `SteppingAction::ScoreExit` never filled the Bdx*Prompt arrays.
- **Identity:** with `CELER_DISABLE=1`, all 16 physics CSVs are bit-identical to the lean reference (W 50 cm, n 200 MeV and γ 100 MeV, config v114f). Scripts are in `celeritas/validation/`.
- **Offload on** (CPU, 64 slots), 5 seeds × 3000 events, n 200 MeV on W (`analyze_seeds.py offload/seeds`):

  | Quantity | Celeritas/G4 |
  |---|---|
  | Edep | 1.001 ± 0.004 |
  | Depth bins | within 2σ |
  | In-slab n flux | 1.005 ± 0.007 |
  | Exit spectra | consistent (5–10% errors) |
  | Prompt Edep | **0.894 ± 0.003** |
  | CPU | 28.5 vs 35.4 ms/event (loaded node) |

  - The prompt Edep deficit is the delayed-tag gap: offloaded e±/γ hits read a stale `TrackingAction` flag.
  - G4 with photonNuclear inactivated equals G4 (1.000 ± 0.007): photonuclear is negligible for neutron beams.
- **γ 100 MeV on W:** Edep 1.002, but the neutron flux is exactly 0. The FLUKA-interface photonuclear is dropped on offload, as the Geant4 one was on 11.2.

### Geometry (repaired lattice GDML, `g4_neutrinocomparison/lattice_fix/`)
- **ORANGE:** converts and traces the full lattice in ~4 s. Against Geant4 navigation on 8 planes (IR, nozzle, quads, dipole, beamline, hall), every mismatch is a boundary pixel. The one exception is a plane exactly on an internal zone plane (z = −42.80 m), where Geant4 locates pyg4ometry's ~1e-6 mm world-vacuum sliver. Tools: `celeritas/geocheck/` (`geotrace.py`, `compare_dirs.py`, `run_g4ref_parallel.sh`).
- **VecGeom (G4VG 1.0.5): not usable.** G4MultiUnion is unsupported, and 121 LVs are silently replaced by spheres.
- **Geant4's own navigation is very slow on this file:** G4MultiUnion of nested booleans, `Inside()` recursion.
- **Five degenerate CENTRAL zone solids** (black hole) give "Bad bounding box" warnings. This is a GDML cleanup item.

### Next
A routing tracking manager that keeps decay-descended (delayed) e±/γ and photons above ~1.8 MeV in Geant4. It closes both the tagging gap and the photonuclear loss. After that: γ-beam validation, then GPU.

## 2026-11-18: per-track router (CelerRouter) built and validated

### Code
- **Files:** `include/CelerRouter.hh` and `src/CelerRouter.cc` (G4FLUKA_CELERITAS only). Smaller changes in TrackingAction (`WouldBeDelayed`, current flag cleared after each track), RunAction (install/uninstall) and g4fluka.cc (report).
- **Routing rule:**
  - A prompt e-/e+/gamma below its threshold goes to Celeritas: γ and e- below 1.8 MeV, e+ below 0.8 MeV.
  - Everything else is stepped by Geant4 inside the router: the RE07 loop, with user tracking and stepping actions.
  - A prompt G4-tracked particle that falls below its threshold is set to fSuspend and pushed back on the stack, so it is handed to Celeritas.
  - Delayed tracks never go to Celeritas.
- **Why it is installed in BeginOfRunAction:** Celeritas's begin-of-run check rejects any tracking manager that is not its own final class.
- **Switches:** `G4FLUKA_CELER_ROUTE=off` sends everything to Celeritas, as before. `G4FLUKA_CELER_ROUTE_MEV=g,e-,e+` changes the thresholds.

### Why these thresholds
EM time by energy, plain G4 on W (`analyze_emtime.py offload/tb/*`). Only ~6% of e±/γ CPU time is above threshold. The Amdahl bound for γ 1 GeV / e- 5 GeV goes from ×76 / ×39 (all EM) to ×13 / ×12.5 (split). Neutron beams are unchanged (×1.27).

### Validation (5 seeds for γ, 20 seeds for n; `analyze_seeds.py`)
- **γ 100 MeV W:**

  | Quantity | Router/G4 | No router/G4 |
  |---|---|---|
  | n flux | 1.16 ± 0.12 | 0 |
  | Edep | 1.000 | — |

- **n 200 MeV W:**

  | Quantity | Router/G4 | No router/G4 |
  |---|---|---|
  | Edep | 1.000 ± 0.002 | — |
  | Prompt Edep | 1.000 ± 0.002 | 0.895 |
  | n flux | 1.003 ± 0.003 | — |
  | n exit | 1.05 ± 0.05 | — |
  | γ exit | 1.04 ± 0.07 | — |

  The exit tallies are heavy-tailed: 5 seeds badly underestimate their error.
- **Identity:** `CELER_DISABLE=1` stays bit-identical to the lean reference.
- **CPU, shared node, indicative:**

  | Beam | Router | All to Celeritas | G4 |
  |---|---|---|---|
  | γ 100 MeV (ms/event) | 0.76 | 0.64 | 3.30 |
  | n 200 MeV (ms/event) | 27.3 | 28.5 | 35.4 |

### Still open
- Electronuclear below 1.8 MeV is dropped; this is below threshold and negligible.
- e±/γ born inside Celeritas cannot come back to G4. The thresholds make that harmless for photonuclear.
- GPU build.
- The lattice-geometry run.

## 2026-11-18: CUDA build
- **Celeritas:** 0.7.0 with CUDA via `celeritas/build_celeritas_v114_cuda.sh`.
  - Image `htc/rocky:9-cuda-12.6.0` (CUDA 12.6.85). LCG's CUDA lives on the CERN-restricted `/cvmfs/projects.cern.ch`, which is not mounted here or on OSPool.
  - Host compiler LCG_110a gcc 13.1, Geant4 11.4.2.
  - Architectures sm_70/80/90 (V100/A100/H100, the FP64 cards).
  - ORANGE only; the CUDA runtime is static.
  - 363/363 non-GPU tests pass on the CPU (no GPU on the build node).
- **g4fluka:** `KIND=cuda bash build_g4v114u_celer.sh` produces `build_g4v114u_celer_cuda/g4fluka`. Run it in the same image.
- **Host-mode check** (`CELER_DISABLE_DEVICE=1`): γ 100 MeV W with the router, 300 events. Edep and n flux are bit-identical to the CPU build at the same seed.
- **Not yet run on a GPU.** Still needed:
  - Packaging for OSPool: Celeritas libs, the FLUKA runtime and the binary (scratch is not visible on workers).
  - A GPU submit file (request_gpus, CUDACapability >= 7.0, the image).
  - GPU-sized /celer/maxNumTracks.
  - Multi-primary events.

## 2026-11-18: first GPU run (campaign gputest, cluster 43159355, NVIDIA H100 80GB)
- **Setup:** `gpu.sub` / `run_gpu_job.sh`. Passes g4, host (Celeritas on CPU) and gpu, back to back on one node. W 50 cm, v114f, router on, 65536 GPU track slots, one primary per event.
- **Physics:**

  | Beam | Quantity | GPU/host | GPU/G4 |
  |---|---|---|---|
  | γ 100 MeV (2000 ev) | Edep | 1.000 | 0.999 |
  | γ 100 MeV | n flux | 1.000 | 0.88 |
  | n 200 MeV (3000 ev) | Edep | 1.000 | 1.016 |
  | n 200 MeV | n flux | 1.000 | 1.03 |
  | n 200 MeV | n exit | 1.000 | — |
  | n 200 MeV | γ exit | 1.07 | 1.25 |

  - GPU/G4 differences are within single-seed scatter (seed studies above). Exit spectra are heavy-tailed.
  - The γ-beam neutrons come back on the GPU too, so the router works on the device.
- **Warm event-loop wall time:**

  | Beam | G4 | Celeritas host | Celeritas GPU |
  |---|---|---|---|
  | γ 100 MeV | 6.65 s | 1.39 s | 4.13 s |
  | n 200 MeV | 104.6 s | 89.1 s | 92.7 s |

  - The GPU is slower than Celeritas on the node's own CPU, as expected with one primary per event: each flush has only ~10^3 tracks, so the H100 is idle and kernel-launch latency dominates.
  - Init: ~57 s for G4 data from a cold CVMFS cache in the first pass.
- **Next:** multi-primary events (≥ 10^5 tracks per flush) before any GPU timing means anything.

## 2026-11-18: multi-primary GPU scan (campaign gpuscan, cluster 43162257)
- **Change:** `/beam/perEvent N` puts N identical primaries in one event. Tallies are divided by events × N (`NumPrimaries`, RunTagUtil), so they stay per primary.
- **Check (local CPU, N = 1 vs 100):** the Geant4-side tallies and router counts are identical, because Celeritas never returns tracks to Geant4. Only Celeritas's per-event seeding differs.
- **Jobs:** one job per beam runs a whole KIND:PEREVENT:NEVENTS[:SLOTS] scan on one node (`run_gpu_job.sh`, `analyze_gpuscan.py results/gpuscan/*`). W 50 cm, v114f, router on, default thresholds.
- **Warm wall time per primary,** with the speed-up over the plain-G4 pass on the same node in brackets:

  | Beam (node) | G4 | host, 1/ev | host, best | GPU, 1/ev | GPU, 100/ev | GPU, 1000/ev | GPU, 10^4/ev |
  |---|---|---|---|---|---|---|---|
  | γ 100 MeV (V100, Xeon 6226) | 3.97 ms | 1.08 (×3.7) | 0.55 (×7.2, 1000/ev) | 2.96 (×1.3) | 0.364 (×10.9) | 0.346 (×11.5) | 0.342 (×11.6) |
  | γ 10 MeV (H100 NVL, Xeon 6438Y+) | 0.369 ms | 0.368 (×1.0) | 0.059 (×6.3, 1000/ev) | 1.54 (×0.24) | 0.063 (×5.9) | 0.035 (×10.6) | 0.029 (×12.8) |
  | n 200 MeV (V100, Xeon 6226) | 41.4 ms | — | 33.0 (×1.25, 100/ev) | 36.0 (×1.15) | 32.4 (×1.27) | 32.0 (×1.29) | — |

  - 262144 slots instead of 65536 changes nothing (< 1%).
  - Host passes use 2024 slots unless marked; the 1/ev host passes use 64.
- **Reading:**
  - The GPU saturates at 100–1000 primaries per event. There it reaches the router's Amdahl bound: ×13 for EM beams and ×1.27 for neutrons, from the EM timing above. What's left is Geant4: e±/γ above threshold, hadronics and neutron HP.
  - Against single-core Celeritas, the GPU gains only ×1.6 (γ 100 MeV) and ×2.0 (γ 10 MeV).
  - So with this routing, GPU speed is set by the thresholds, not by the device.
  - Celeritas on the CPU itself has a large per-flush cost when flushes are small. At 2024 slots it is 10.3 ms/primary at 1/ev against 0.50 at 100/ev (γ 100 MeV, local), so batching matters on the CPU too.
- **Physics:** energy deposition and prompt energy deposition are 0.997–1.000 of G4 in every pass.
  - Neutron flux, and exit tallies in photon beams, scatter within statistics (rare photonuclear neutrons; 1–2 exit photons in total).
  - The γ-beam exit photons that G4 scores as zero are ≥ 1.8 MeV, so G4 tracks them in every pass. They are random-sequence noise, not Celeritas.
- **Next lever (not done):** higher photon/e⁻ thresholds. 1.8 MeV is where W photonuclear data starts in G4PARTICLEXS, which is conservative next to the physical (γ,n) thresholds.
  - It needs a check of how much photonuclear cross-section lies below a candidate threshold, or material-dependent thresholds.

## 2026-11-21: distributions, and the γ-beam neutron depth profile settled
- **Plots** (`celeritas/validation/plot_distributions.py` → `offload/plots/dist_*.png`): Edep(z), n flux(z), exiting-n and exiting-γ spectra, each with a Celeritas/G4 ratio panel.
  - **n 200 MeV,** 20 seeds and the multi-primary GPU passes: agree bin by bin.
- **Open question from the single-run GPU plots:** the γ-beam n flux(z) looked different in shape (Celeritas 1.2–1.35× in front, low at depth).
- **Check:** γ 10 MeV, 20 seeds × 2×10^5 primaries (100/ev), G4 vs Celeritas CPU + router (`offload/g10_seeds`).
  - **n flux by depth slice, front → back:** 0.992±0.014, 1.002±0.033, 1.002±0.057, 1.11±0.17, 1.34±0.43. χ²/ndf over all bins 70/105. Total 0.998±0.020.
  - **Edep:** 1.000; χ²/ndf 331/300.
  - **CPU time per event of 100 primaries:** G4 35.5 ms, Celeritas 14.8 ms.
- **Cause:** the earlier G4 reference (gpuscan/g10 g4_pe1, one run of 10^5) was the outlier: 0.87 of the 20-seed mean in front, 2.8× at the back. Against the 20-seed mean, the 9×10^5-primary H100 run is 1.03 / 0.93 / 0.86 / 0.85, total 0.986.
- **Conclusion:** there is no γ-beam neutron discrepancy, as expected, because every photon above 1.8 MeV stays in G4 in both arms.
- **Lesson:** use multi-seed references for photonuclear-neutron profiles; single runs of 10^5 are too sparse at depth.

## 2026-11-21: energy split between Celeritas and Geant4 (router on)
- **Method:** CelerRouter now tallies the kinetic energy handed to Celeritas (`energy_to_celeritas_MeV` in `[celer-router]`), plus 1.022 MeV per e+ for its annihilation, which happens in Celeritas. Nothing comes back, so this is what Celeritas deposits or lets escape: an upper bound on its share of Edep.
- **Runs:** local CPU, 100 primaries/event, `celeritas/validation/offload/esplit`.

  | Case | Edep/primary | to Celeritas | % of Edep | γ / e- / e+ share | EM tracks to Celeritas |
  |---|---|---|---|---|---|
  | W 50 cm, n 200 MeV | 143.8 MeV | 80.9 MeV | 56% | 64 / 30 / 6 | 52% |
  | W 50 cm, n 1 GeV | 760 MeV | 310 MeV | 41% | 63 / 32 / 6 | 53% |
  | W 50 cm, γ 10 MeV | 9.78 MeV | 4.38 MeV | 45% | 43 / 42 / 15 | 83% |
  | W 50 cm, γ 100 MeV | 98.8 MeV | 41.6 MeV | 42% | 50 / 40 / 11 | 88% |
  | BPE 10.5 cm, n 200 MeV | 6.70 MeV | 0.15 MeV | 2% | 18 / 82 / 0 | 90% |
  | BPE 10.5 cm, n 1 GeV | 9.34 MeV | 0.50 MeV | 5% | 9 / 89 / 2 | 91% |
  | BPE 10.5 cm, γ 10 MeV | 1.26 MeV | 0.52 MeV | 41% | 16 / 75 / 9 | 47% |

- **Energy is not time.** In W γ beams Celeritas takes ~85% of the EM tracks and ~94% of the EM CPU time (TimeBreakdownEM), but only ~43% of the energy. Electrons above 1.8 MeV lose most of their energy by ionisation in G4 before they are demoted.
- **BPE n beams:** Edep is almost all recoil protons and other hadronic products, so Celeritas's energy share is small, consistent with the 2–12% EM CPU fraction there.

## 2026-11-23: router threshold scan; default moved to 6 MeV (γ, e⁻) / 5 MeV (e⁺)
- **Question:** where does the photoneutron loss from offloading (Celeritas has no photonuclear) cross the speed-up gain, and was 1.8 MeV justified?
- **Figure:** `celeritas/validation/plot_threshold.py` → `offload/plots/router_threshold.png`.
  - (a) Photon energy at each FLUKA photonuclear vertex (PNVertex class 0, paper-grid runs pnfluka_v114p and v114f).
  - (b) Predicted loss vs T (cumulative of (a)) with the measured points.
  - (c) Amdahl cap from TimeBreakdownEM with the measured H100 speed-ups.
- **Where photoneutrons come from:** no FLUKA photonuclear vertex below 6.31 MeV in any W or BPE case (W (γ,n) threshold 6.2 MeV, ¹⁸³W). Fraction from photons below T:

  | T (MeV) | 6.31 | 7.94 | 10 | 12.6 | 15.8 | 20 | 25.1 |
  |---|---|---|---|---|---|---|---|
  | W (γ 50 MeV–1 GeV, n 1 GeV) | 0 | 0.28–0.33% | 4.3–4.5% | ~24% | ~56% | ~75% | ~81% |
  | BPE | 0 | — | ≤0.02% | | | 0.6–1.3% | |

  (An earlier version of this table was shifted by one bin; these are the corrected values.)
- **Local physics scan** (`celeritas/validation/run_thrscan.sh`, `analyze_thrscan.py`, `offload/thrscan/`; Celeritas on CPU, 100 primaries/event, T for γ and e⁻, T−1 for e⁺, "inf" = only the delayed rule):
  - **γ 200 MeV, W 50 cm** (20 G4 seeds, 10 per T): n flux / G4 = 0.989±0.032 (1.8), 0.996±0.019 (4), **0.989±0.025 (6)**, 0.995±0.022 (8), 0.967±0.018 (10), 0.271±0.010 (20), 0 (inf). Measured loss follows the prediction (8 MeV: 0.5±2.2% vs 0.3%; 10: 3.3±1.8% vs 4.5%; 20: 72.9±1.0% vs 75%). Edep 1.000 up to 10 MeV, 1.002–1.003 above. Energy to Celeritas: 42 / 61 / 69 / 75 / 78 / 88 / 100% of Edep.
  - **γ 200 MeV, BPE 10.5 cm** (20 seeds per arm): Edep 0.996–1.001 for T ≤ 10, 0.993 at 20, 0.981±0.003 with no energy rule (¹²C→3α photonuclear energy deposited locally in G4). A first 3-seed run suggested a 2–4% deficit at every T; that was noise.
  - **n 1 GeV, W 50 cm** (3 seeds): every observable 0.99–1.01 at every T.
- **GPU timing** (campaign thrscan, cluster 43232584, binary g4fluka114uc_d5af10e7ab25; one job per case, all passes back to back on one node; warm wall time per primary vs that node's Geant4 pass; `analyze_gpuscan.py results/thrscan/*`):

  | Case (node) | G4 ms/p | T=1.8 | 4 | **6** | 8 | 10 | 20 | inf |
  |---|---|---|---|---|---|---|---|---|
  | γ 200 MeV W 50 cm, GPU 1000/ev (H100 80GB, Xeon 8452Y) | 7.26 | ×13.6 | ×17.3 | **×19.3** | ×20.5 | ×22.5 | ×33.7 | ×61.4 |
  | same, host Celeritas 1 core, 100/ev | | ×7.2 | ×7.5 | ×7.9 | ×8.0 | ×8.0 | ×8.7 | ×9.7 |
  | n 1 GeV W 50 cm, GPU 100/ev (same node type) | 145 | ×1.30 | ×1.33 | ×1.17 | ×1.33 | ×1.24 | ×1.29 | ×1.35 |
  | γ 200 MeV BPE 10.5 cm, GPU 1000/ev (H100 NVL, Xeon 6438Y+) | 0.016 | ×0.88 | ×0.89 | ×0.88 | ×0.86 | ×0.86 | ×0.82 | ×1.30 |
  | same, host 1 core | | ×0.63 | ×0.65 | ×0.64 | ×0.64 | ×0.63 | ×0.62 | ×0.80 |

  - Physics in these single-run passes agrees with G4 within single-run scatter (Edep 0.994–1.003 for T ≤ 20; n flux and W exit tallies scatter by 5–25% around 1 because each pass shares one G4 reference of 18000 or 270 primaries). The multi-seed local scan above is the physics result.
- **Reading:**
  - γ beams in W: 6 MeV gives ×19.3 against ×13.6 at 1.8 MeV (+42% throughput) at no measurable photoneutron cost. 10 MeV adds another 17% but loses 3–4% of photoneutrons. Above that the loss grows quickly.
  - n beams in W: the speed-up is ×1.3 at every threshold (hadronics and neutron HP dominate), as the cap predicted, and the GPU is no faster than one host core.
  - Thin BPE γ: Celeritas is slower than G4 at every threshold that keeps photonuclear (×0.86–0.89 GPU, ×0.63 host). Each event is very cheap in G4 (16 µs/primary), so offload overhead dominates. Only routing everything (×1.30, with −2% Edep and no photoneutrons) is faster. For BPE-only geometries Celeritas is not worth enabling.
- **Decision:** CelerRouter default thresholds are now γ 6, e⁻ 6, e⁺ 5 MeV (`src/CelerRouter.cc` `Thresholds()`; reasoning in `include/CelerRouter.hh`). 6 MeV sits below the lowest FLUKA photonuclear vertex seen (6.31 MeV), so the loss is zero by construction, not just within errors. `G4FLUKA_CELER_ROUTE_MEV` still overrides it.
  - Rebuilt the CPU and CUDA binaries; the CUDA binary is staged as g4fluka114uc_7dee5d4d35cf (gpu.sub). Smoke test (γ 200 MeV W, CPU): `[celer-router] thresholds (MeV): gamma 6, e- 6, e+ 5`.
- **Materials with (γ,n) thresholds below 6 MeV** (checked 2026-11-23):
  - **Inventory.** Lattice GDML: 17 materials are used by volumes (`lattice_fix/mucoll_mdi_lattice_v0p8.gdml`). MAIA_v0: all subdetector compacts from k4geo MuColl/MAIA (key4hep/k4geo main, 2b05f9d).
  - **Isotopes below 6 MeV in either geometry:** ⁹Be 1.665 MeV, ²H 2.225 MeV (0.0115% of H), ¹⁷O 4.143 MeV (0.038% of O), ¹³C 4.946 MeV (1.07% of C). Everything else is ≥ 6.191 MeV (¹⁸³W). Next lowest: ¹¹⁹Sn 6.483 (Nb₃Sn coils), ¹⁸⁰Ta 6.647 (0.012% of Ta), ²⁰⁷Pb 6.738 (trace in concrete), ¹³⁷Ba 6.906, ⁶⁷Zn 7.052, ⁹¹Zr 7.194, ²⁵Mg 7.331, ⁵⁷Fe 7.646, ⁶¹Ni 7.820.
  - **Source:** S_n from AME2020 mass excesses (IAEA AMDC `mass_1.mas20.txt`), computed for every naturally occurring isotope (NIST isotopic compositions) of every element the two geometries use: 32 lattice elements, 17 MAIA elements, 35 in total. Script and tables are in `celeritas/validation/sn_check/`. This replaces values first quoted from memory; all of those agreed to within 0.01 MeV, and the systematic pass added only ¹⁸⁰Ta and ⁹¹Zr, both above 6 MeV.
  - **Beryllium appears only as the beam pipe:** 1 mm wall, r = 2.3–2.4 cm, between the nozzle tips (lattice region DET_CHAM; MAIA Beampipe_o1_v01_02, the same dimensions). The lattice detector region DET_LAT is a black hole, so MAIA materials enter only a later detector simulation.
  - **Slab test** (CPU, plain G4 + interface + FLUKA photonuclear, 10 cm slab, 10⁶ γ; `celeritas/validation/offload/lowthr`; `/det/setMaterial` now accepts any G4_ NIST name). Escaping neutrons per photon:

    | Beam | Result |
    |---|---|
    | Be, γ 2.5 MeV | 2.0×10⁻⁴ |
    | Be, γ 4 MeV | 1.5×10⁻⁴ |
    | Be, γ 5.9 MeV | 6.1×10⁻⁴ (≈0.2–0.5 mb) |
    | graphite, water, W at 5.9 MeV | 0 (< 3×10⁻⁶) |
    | W, γ 7 MeV | 1.1×10⁻⁵ |

    So ⁹Be(γ,n) is in the model, and ¹³C, ²H and ¹⁷O give nothing measurable.
  - **Size of the Be effect:** a 2–6 MeV photon crossing the 1 mm pipe makes about 2×10⁻⁶ neutrons at normal incidence, and about 10⁻⁵ at the ~10° grazing angles of nozzle-born photons. Handing those photons to Celeritas therefore loses ~10⁻⁶–10⁻⁵ neutrons per sub-6 MeV photon crossing the pipe. That is negligible next to the BIB neutron field entering the detector, which is of the same order as the photon count.
  - **Conclusion:** no material-dependent rule is needed for the lattice or MAIA. Revisit only if a design adds bulk Be (or heavy water / deuterated material) where many sub-6 MeV photons are absorbed.

## 2026-12-02: Celeritas in the beamline; ORANGE safety patch
Log: `CELERITAS_BIB_LOG.md` Q30–Q32 (questions, results). Build and code detail here.

### Beamline integration (CPU build)
- **Code:** `include/CelerBeamline.hh`, `src/CelerBeamline.cc` (black-hole step action, report), `src/BeamlineMode.cc` (DET_LAT entry SD, black-hole list, solenoid query), `src/BeamlineField.cc` (`UniformForCeleritas`; diagnostic `G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV`), `g4fluka.cc` (`MakeCelerOptions` beamline branch). Everything acts only in beamline mode with `CELER_DISABLE` unset.
- **Black holes:** step action `g4fluka-black-hole` at `user_pre` (via `SetupOptions::add_user_actions`); for an alive track in a black-hole volume (canonical `VolumeId` from `global_geant_geo()->geant_to_id(lv)`) it clears the along-step action and sets the post-step action to the tracking cut. Host only: the device `step()` throws.
- **DET_LAT SD:** Celeritas SD options in beamline mode: `ignore_zero_deposition=false`, no touchables, no post-step point, no step length. The SD reads the pre-step point. Celeritas 0.7 restores the handed-over Geant4 track's ID/parent ID in the reconstructed track (`GeantTrackReconstruction::AcquiredData::restore`), so a Celeritas track ID is not a marker; the SD tells Geant4's own calls apart by the G4Step object (the stepping manager's vs Celeritas').
- **Field:** `UniformAlongStepFactory(field fn, volumes fn)` (two-argument form; with the volumes only inside `inp::UniformField` the `to_inp` path works but logs "in all volumes"). Log line: `Using a uniform field: 5 [T] in 6 volumes`.
- **Diagnostics:** `G4FLUKA_CELER_DIAG=1` adds Celeritas' `ActionDiagnostic` and `StepDiagnostic` (post-step action counts by particle, steps per track, in `celeritas.out.json`); `G4FLUKA_CELER_NOFIELD=1` drops the solenoid from Celeritas.
- **Builds:** `build_g4v114u_celer_bl.sh` (copies `build_g4v114u_celer_syn2` objects, recompiles BeamlineMode, BeamlineField, CelerBeamline, g4fluka; `CEL=` picks the Celeritas install): `build_g4v114u_celer_bl` (stock 0.7.0), `_bls` (patch v1), `_bls2` (patch v2, current).
- **Run:** `beamline/yieldgap/run_g4.sh` with `CELER_DISABLE=0` (`CELER_SLOTS` sets `/celer/maxNumTracks`, default 64); queue `run_celer_queue.sh` (waits while ≥ 4 g4fluka run on the node). Celeritas importer logs "Cannot load unknown process 'SynRad'" (it is in `ignore_processes`; harmless).

### ORANGE safety patch (`celeritas/patches/0002-g4fluka-orange-aligned-cyl-cone-safety.patch`)
- **Problem:** `SimpleUnitTracker::safety` returns 0 in any volume with a surface whose `simple_safety()` is false: aligned (off-origin) cylinders, cones, simple and general quadrics, tori, involutes. On the lattice GDML (union chains of translated/rotated solids) that is most of the shower volumes. Urban MSC then limits every e± step to 0.04 × the range at entry and skips the lateral displacement: 7× more e⁻ steps than with a safety.
- **Patch:** `orange/univ/detail/SurfaceFunctors.hh` `CalcSafetyDistance`: aligned cylinders exact; aligned cones, the distance to the generating lines (lower bound); general and simple quadrics, the root of |f| = |∇f| t + ‖A‖_F t² (lower bound). The four surface classes report `simple_safety() = true`. `UnitInserter.cc` logs the number of volumes still without a safety per universe (lattice: 0 everywhere with v2).
- **Builds:** `src-0.7.0-safety` (copy of `src-0.7.0` + patch), `build_celeritas_v114_safety.sh` (v1: cylinders, cones) → `install-0.7.0-g4v1142-cpu-safety`; `build_celeritas_v114_safety2.sh` (v2: + quadrics) → `install-0.7.0-g4v1142-cpu-safety2`. CPU only, tests off. The stock installs are untouched. A CUDA build with the patch does not exist yet.
