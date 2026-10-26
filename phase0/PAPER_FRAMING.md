# Paper framing and follow-on plan

Status: the user agreed to this framing on 2026-10-26, especially the FLUKA→G4 handoff setup in paper 2.
It sums up the main study and the photonuclear, CPU-timing and Celeritas side studies. The detailed numbers are in their memory notes and `results/` analyses.

## Paper 1: Geant4 + FLUKA.CERN interface vs standalone FLUKA, default configurations

**Question.** Can muon-collider work that is normally done in standalone FLUKA be handed to Geant4 + the FLUKA.CERN interface (PEANUT) without losing the description? Also, what should people asking the same question for other setups check?

**What is compared.**
- Slabs: W 50 cm and BPE 10.5 cm.
- Neutron beams at 0.1, 1, 10, 50, 100, 200 and 500 MeV, and at 1 GeV.
- Three configurations:
  - Geant4 native (FTFP_BERT_HP);
  - Geant4 + interface, with all hadron inelastic processes swapped to FLUKA and the coalescence and heavy-fragment flags off;
  - FLUKA with plain DEFAULTS PRECISIO (the muon-collider convention).
- The paper compares the codes and attributes the differences. It does not say which code is right.

**Main results (Geant4 11.2.0).**

| Observable | Result |
|---|---|
| Interface vs FLUKA, ≥50 MeV | Exiting neutrons, neutron track length and BPE energy deposited agree to 1–3%. |
| Native G4 vs FLUKA | Off by up to 32%. Native G4 makes about 8.5× the gammas per carbon collision. |
| W energy deposited | 0.80–0.95 of FLUKA. Cause: in 11.2 the default HP capture model releases 4.9 MeV of gamma energy per capture, against FLUKA's 6.3 MeV. This shortfall is specific to 11.2: the 11.4 default capture model gives 0.98–1.01. |
| BPE photons | 1.15–1.37 of FLUKA. Cause: G4 NeutronHP ¹²C lines, below 20 MeV, where both G4 builds use the same physics. |
| Weighted by the BIB neutron spectrum (BIB_v9) | Interface neutrons 1.00–1.01; native W neutrons 1.10. |
| CPU, same machine | G4/FLUKA is 2–3.5× in W. e±/γ take 20–33% of G4 time in W, so Celeritas can give at most about 1.5× for neutron beams. |

**Scope statements to include.**
- The 0.5 GeV upper edge of the exit spectra.
- FLUKA photonuclear was active only in hydrogen. This is negligible for neutron beams.
- Photonuclear physics and EM showers are not tested.

**Outlook section.** Give the table of settings below as "how to close most of the gap". It needs no new runs.

## Paper 2: FLUKA-matched Geant4 and a FLUKA→G4 handoff for BIB, then Celeritas

**Idea.** First show which Geant4 settings reproduce FLUKA. Then move the part of the BIB simulation that FLUKA does now into Geant4, where Celeritas can speed it up.

**Settings that could close each gap.**

| Mismatch with defaults | Setting to try | Status |
|---|---|---|
| Hadron inelastic | FLUKA.CERN interface, all hadrons | Matches to 1–3% |
| W capture gammas | Photon evaporation (the default from 11.4); G4CASCADE untested | Energy fixed. Multiplicity (2.75 vs 5.90) and spectrum not fixed. |
| BPE ¹²C gamma lines below 20 MeV | None known | Open |
| W photonuclear: bug above 100 MeV, cross section 2× | 11.4 (or `UseGeneralProcess false` + CHIPS cross section) | Rate within about 5–12% |
| BPE photonuclear: boron 9×, carbon 1.65× | Custom cross-section data only | Open |
| EM showers in W (production cuts, thresholds) | Not yet compared directly | Gap |

**The handoff setup.** In MAIA, FLUKA simulates the machine lattice and the nozzles, and hands particles to Geant4 at the detector envelope. Moving the lattice, fields and muon-decay source into Geant4 is a large project. The first target is instead a hybrid:
- FLUKA writes particles at a surface upstream of the nozzle.
- Geant4 transports the W nozzle and the region near the interaction point.
- Both codes run the same nozzle geometry, and we compare the particles reaching the detector.

The nozzle needs careful FLUKA combinatorial geometry.

**Why Celeritas pays off there.** For photon beams on W, e±/γ take 95–98% of G4 time; the measured cap on the speed-up is about ×18–55. The blocker is that Celeritas 0.7.0 silently drops photonuclear for the photons it takes over. The way forward depends on the user's conversation with a Celeritas developer:
- the upstream fix (milestone v1.0), or
- a designed energy-split workaround: photons below about 1.8 MeV go to Celeritas, which keeps about ×18–42 on W.

**Order of work.**
1. Re-run the slab grid with the matched settings.
2. Photon and electron beams on the W slab, and a direct EM comparison.
3. The nozzle hybrid against FLUKA.
4. Celeritas timing on the nozzle.

Steps 1–2 reuse the phase0 job tooling and can start before the Celeritas question is settled.

## Geant4 version (revisited 2026-10-26)

MAIA's current simulation uses Geant4 11.4. The waves above used 11.2.0 (muon-collider release 2.9).

**The interface version matters as well as the Geant4 version.**
- Our `FlukaInterface` is identical to the copy shipped with Geant4 11.2.0 (FlukaCern-V11-01-00).
- That copy passes the projectile's lab-frame direction to FLUKA. `G4HadronicProcess::FillResult` then rotates the secondaries again (`rotateUz` with the track direction). So the final state of every interface interaction whose projectile is not moving along +z is rotated twice.
- The interface authors fixed this in FlukaCern-V11-02-01 (2024-11-15, shipped from Geant4 11.3.0).

**Effect on the waves above.**
- The beam is along +z, so primaries are unaffected until they scatter.
- Secondary hadrons above 20 MeV that interact through the interface are affected: forward-peaked cascade products come out at roughly double the angle.
- Isotropic emission (evaporation) and anything below 20 MeV (NeutronHP) are unaffected.
- The 1–3% agreement suggests the effect on slab-integrated observables is small, but it has not been measured.
- In a nozzle or BIB geometry, primaries arrive from all directions, so the effect would be large.

The 11.4.2 interface also carries the FLUKA 4-5.x COMMON-block change (V11-03-02). Our old copy evidently linked correctly to FLUKA 4-5.2: the flags took effect, and the gammas per collision match standalone FLUKA.

**Plan proposed to the user.**
1. **Quick local A/B on 11.2:** the interface with and without the 3-line direction fix, at W 200/500 MeV and BPE 200 MeV, to size the effect.
2. **Build the interface from the 11.4.2 example against LCG_110a Geant4 11.4.2 and FLUKA 4-5.2, and rebuild g4fluka against it.** Use the geant4-config route of `build_g4v114.sh`, because LCG's CMake config needs X11/Motif.
3. **Re-run the native and interface grid on 11.4.2:** about 63 + 63 jobs; the FLUKA reference and its jobs are reused.

The 11.4 default capture model already behaves like the wave 3 photon-evaporation variant, so no separate photon-evaporation campaign is needed. The 11.2 results stay in the paper as the release-2.9 comparison and as the explanation of the capture-model change.
