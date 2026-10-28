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
