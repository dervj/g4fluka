# Paper framing

Status: the user agreed to this framing on 2026-10-26, especially the FLUKA→G4 handoff setup. On 2026-10-27 the user clarified that this is **one paper**. The defaults comparison, the FLUKA-matched Geant4, the FLUKA→G4 handoff for BIB and the Celeritas speed-up were never meant as separate papers. Parts A and B below are sections of that paper.
It sums up the main study and the photonuclear, CPU-timing and Celeritas side studies. The detailed numbers are in their memory notes and `results/` analyses.

**Question.** Can the part of the muon-collider BIB simulation that FLUKA does now move into Geant4, where Celeritas can speed it up, without losing the description? Part A compares the default configurations and attributes every difference. Part B builds a FLUKA-matched Geant4, applies it to a FLUKA→G4 handoff at the nozzle, and measures the Celeritas speed-up.

## Part A: Geant4 (native and + FLUKA.CERN interface) vs standalone FLUKA, default configurations

**What is compared.**
- Slabs: W 50 cm and BPE 10.5 cm.
- Neutron beams at 0.1, 1, 10, 50, 100, 200 and 500 MeV, and at 1 GeV.
- Three configurations:
  - Geant4 native (FTFP_BERT_HP);
  - Geant4 + interface, with all hadron inelastic processes swapped to FLUKA and the coalescence and heavy-fragment flags off;
  - FLUKA with plain DEFAULTS PRECISIO (the muon-collider convention).
- Part A compares the codes and attributes the differences. It does not say which code is right.

**Main results (Geant4 11.4.2, as MAIA uses; updated 2026-10-27).** Produced by `analyze_v114.py`, with figures `results/v114/analysis/ratios_{W,BPE}.png`.

| Observable | Result |
|---|---|
| Interface vs FLUKA, ≥50 MeV | Exiting neutrons: W 1.01–1.03 (1.08 at 50 MeV; 1.074 ± 0.014 in the paper arm `v114p`, attributed 2026-11-14 to Geant4's ≥20 MeV neutron elastic, `W_ELASTIC.md`), BPE 0.99–1.01. Neutron track length within 1%. Energy deposited: W 0.99–1.005, BPE 0.96–1.02. |
| Native G4 vs FLUKA | Off by up to 34%: W exiting neutrons 1.34 at 50 MeV and 0.85 at 1 GeV. BPE energy deposited 0.76 at 200 MeV. BPE photons 2.3–3.7×. Native G4 makes about 8.5× the gammas per carbon collision. |
| W energy deposited | 0.99–1.01 for both builds at every energy, but this is a cancellation (`W_DECAY_EDEP.md`). (1) Stock FTFP_BERT_HP samples the capturing isotope by abundance, because `G4NeutronHPCaptureData` returns the element cross section for every isotope and `nRadCaptureHP` captures on the isotope it is handed. Natural W therefore captures too rarely on ¹⁸³W (14% vs 24%) and too often on ¹⁸⁶W, giving 6.03 vs FLUKA's 6.28 MeV per capture (−3% energy deposited at 0.1 MeV). Per isotope the 11.4 capture model sits on S_n; the 11.2 model released 4.9 MeV per capture (0.80–0.95). (2) Radioactive decay of ¹⁸⁵W/¹⁸⁷W/¹⁸¹W adds about 4% that the FLUKA reference doesn't score. (3) Turning decay off (`v114m`, 0.94–0.98) also drops ~1% of prompt energy left in ¹⁸³ᵐW/¹⁸⁵ᵐW and sub-µs W levels. **Unified configuration** (`allhad_c0h0_v114u`: capture-isotope fix `CaptureIsoSelectXS`, decay on, prompt by decay type; grid `v114u`, 85/85 jobs): prompt energy deposited 0.998 / 0.973 / 1.007 / 0.983 / 0.982 / 0.986 / 0.990 / 0.992 at 0.1–1000 MeV (±0.002), against `v114m`'s 0.94–0.98. The 1 MeV −2.7% is accounted for: Geant4's NeutronHP inelastic final state on W drops the excitation of the residual nucleus in ~13% of interactions (missing energy at the 46–123 keV W levels), 0.073 MeV per primary vs a 0.078 ± 0.007 gap; no switch found. Open: −1 to −2% at ≥50 MeV (plausibly partly the same loss, untested). |
| W photons | Interface 0.94–0.995 at ≥50 MeV. The spectrum lies between 11.2's default capture model and its photon-evaporation option (see below). Unified configuration (prompt): 0.91 / 1.02 / 0.965 / 0.967 / 0.970 at 50–1000 MeV. |
| BPE photons | Interface 1.17–1.39, from two Geant4 settings outside the hadronic swap (`BPE_SHARED_EXCESS.md`). (1) Below 20 MeV, NeutronHP de-excites the carbon break-up channels by gamma emission unless NRESP71 is on, and it is off by default. These are ¹²C(n,n') to levels ≥ 7.65 MeV, flagged for 3α break-up in the data, and ¹²C(n,α)⁹Be*. (2) Radioactive decay adds the ¹¹C/¹⁰C β⁺ 0.511 MeV line and its Compton continuum; the FLUKA reference scores prompt radiation only. Matching both (campaign `v114m`) gives 0.97–1.01 at every grid energy except 100 MeV (1.08; see the open items). The ¹²C lines at 9.6–16 MeV are part of (1). They make the 10–20 MeV shoulder but only 2–10% of the excess count. Native 2.3–3.7×. |
| Weighted by the BIB neutron spectrum (BIB_v9, energy-weighted) | Interface neutrons W 1.03, BPE 1.00; native W neutrons 1.14. Energy deposited 0.99–1.00, except native BPE 0.90 (`fold_bib.py --g4v114`). BPE photons: interface 1.27, FLUKA-matched interface 1.015 (count-weighted 1.05 → 1.00). FLUKA-matched W (`v114m`): energy deposited 0.964, photons 0.914 ±0.025, neutrons 1.02. **Unified configuration (prompt):** W neutrons 1.021, track length 1.005, energy deposited 0.986, photons 1.03 ±0.07; BPE neutrons 0.998, energy deposited 0.990, photons 1.003 (count-weighted 0.995). |
| CPU, same machine (measured on 11.2) | G4/FLUKA is 2–3.5× in W. e±/γ take 20–33% of G4 time in W, so Celeritas can give at most about 1.5× for neutron beams. |

**Scope statements for Part A.**
- The 0.5 GeV upper edge of the exit spectra.
- FLUKA photonuclear was active only in hydrogen. This is negligible for neutron beams.
- Part A's neutron beams don't test photonuclear physics or EM showers. Part B step 2 covers them (done 2026-10-28, `EM_SHOWER.md`).

## Part B: FLUKA-matched Geant4, a FLUKA→G4 handoff for BIB, and Celeritas

**Idea.** First show which Geant4 settings reproduce FLUKA; this table bridges Part A and Part B. Then move the part of the BIB simulation that FLUKA does now into Geant4, where Celeritas can speed it up.

**Settings that could close each gap.**

| Mismatch with defaults | Setting to try | Status |
|---|---|---|
| Hadron inelastic | FLUKA.CERN interface, all hadrons | Matches to 1–3% |
| W capture gammas and capture isotope | 11.4 default (nRadCaptureHP) + `CaptureIsoSelectXS` on nCapture (`G4FLUKA_CAPXS=hp`: stock rate, isotope by cross section; adding `G4NeutronHPCaptureXS` outright breaks thermal H capture, −60%); 11.2 photon evaporation; G4CASCADE untested | 11.4 alone: per-isotope energy right, isotope mix by abundance (6.03 vs 6.28 MeV per capture). With the fix: mix matches FLUKA to 0.006, 6.21 MeV per capture; unified-configuration W energy deposited at 0.1 MeV 1.000 prompt (local validation, `W_DECAY_EDEP.md`). 11.2 photon evaporation: energy fixed, multiplicity (2.75 vs 5.90) and spectrum not. |
| BPE photons: carbon break-up channels emitted as gammas (NeutronHP), radioactive-decay photons | `/process/had/particle_hp/use_NRESP71_model true` (after `/run/initialize`); prompt-only scoring (a scorer time cut, or `/process/inactivate RadioactiveDecay`) | BPE grid (`v114m`, all 8 energies): 0.97–1.01 except 100 MeV (1.08); BIB energy-weighted 1.015. Neutrons and energy deposited unchanged. W (`v114m`, OSPool cluster 42728012, 45/45): neutrons and track length unchanged, but decay off lowers energy deposited to 0.94–0.98 and photons at ≥200 MeV to 0.93–0.96. In W, decay off is not clean prompt-only scoring: it also removes ¹⁸³ᵐW/¹⁸⁵ᵐW isomer and sub-µs level de-excitation that FLUKA emits promptly; no single time cut works for both W (isomers 5 s–100 s are prompt) and BPE (¹⁰C/¹¹C β⁺ 19 s–20 min are delayed). The unified configuration keeps decay on and scores prompt by decay type (`*Prompt_*.csv`; `W_DECAY_EDEP.md`); validated locally on BPE 10/200 MeV and W 0.1/200 MeV. |
| W photonuclear: bug above 100 MeV, cross section 2× | 11.4 (or `UseGeneralProcess false` + CHIPS cross section) | **Measured on 11.4.2, unified configuration (`EM_SHOWER.md`, campaign `photonuc_v114u`).** Interactions 0.98–1.00 in 2–5 GeV e⁻ and 1 GeV γ showers, 0.89 / 1.05 at 15 / 50 MeV: the bug and the cross section are fixed. **But vertex neutrons are 0.80–0.84 (track length 0.85–0.88).** Measured: fewer neutrons per interaction in the giant resonance carry 81–107% of the deficit, except at the 15 MeV beam (45%; the 0.89 interaction rate carries the rest); the missing neutrons are below 1 MeV; final states show 12.8% of 12 MeV interactions emit no neutron in 11.4.2 (11.2: 0.9%), and (γ,2n) at 15 MeV is 0.8% vs FLUKA 9.4%; at 50 MeV 11.4.2 emits pre-equilibrium protons and fewer neutrons than 11.2. Same model and cross section in both versions, so it is the de-excitation. No UI switch; which 11.3/11.4 change is responsible is open. |
| W photonuclear final state (11.4.2 de-excitation) | Diagnostic build setting `G4DeexPrecoParameters` (proposed, not run) | New gap: 0.80–0.84 of FLUKA's photonuclear neutrons |
| BPE photonuclear: boron 9×, carbon 1.65× | Custom cross-section data only | **Measured on 11.4.2.** The cross sections are unchanged from 11.2 (15 MeV interactions 0.11, 50 MeV 1.63). New in 11.4.2 (measured from final states): photo-excited ¹²C goes to 3α in 95% of interactions at 50 MeV, so n/int below 150 MeV is 0.05 vs FLUKA 0.4–0.6. Likely cause (code history + log, not switch-tested): the Fermi break-up excitation limit removed in de-excitation V11-03-19. Neutrons: 0.05 (γ 15), 0.14 (γ 50), 0.80–0.91 (e⁻ 2–5 GeV), 1.11–1.21 (γ ≥200 MeV, Bertini). Open; minor for the nozzle. |
| Electronuclear | — | Measured: W 0.14–0.26% of interactions vs FLUKA 0.74–0.77% (11.4.2 cross section 0 below 25 MeV, 0.1× at 25–150 MeV); negligible for the neutron source. BPE matches (carried by the >1 GeV primary). |
| EM showers in W (production cuts, thresholds) | None needed | **Measured (`EM_SHOWER.md`).** Energy deposited W 0.998–1.000, BPE e⁻ 1.000, BPE γ 0.984–0.996 (measured narrow-beam attenuation accounts for ~60% at 15/200/1000 MeV; rest and 50 MeV open). W shower shape differs by 1–7% across depth bands (Geant4 EM, same in 11.2; W μ measured 0.7–2.2% lower at 15–200 MeV points the right way, size not accounted for). BPE photons exiting 0.99–1.01, e± current 0.986–1.025; nothing EM exits 50 cm of W. Thresholds differ (e± 100 keV vs 352 keV production / 1 keV transport) but only below the 100 keV scoring threshold and the depth bins; no matched-threshold run needed. |

**The handoff setup.** In MAIA, FLUKA simulates the machine lattice and the nozzles, and hands particles to Geant4 at the detector envelope. Moving the lattice, fields and muon-decay source into Geant4 is a large project. The first target is instead a hybrid:
- FLUKA writes particles at a surface upstream of the nozzle.
- Geant4 transports the W nozzle and the region near the interaction point.
- Both codes run the same nozzle geometry, and we compare the particles reaching the detector.

The nozzle needs careful FLUKA combinatorial geometry.

**Why Celeritas pays off there.** For photon beams on W, e±/γ take 95–98% of G4 time; the measured cap on the speed-up is about ×18–55. The blocker is that Celeritas 0.7.0 silently drops photonuclear for the photons it takes over. The way forward depends on the user's conversation with a Celeritas developer:
- the upstream fix (milestone v1.0), or
- a designed energy-split workaround: photons below about 1.8 MeV go to Celeritas, which keeps about ×18–42 on W.

**Order of work.**
1. Re-run the slab grid with the matched settings. First `v114m` (NRESP71, decay off; BPE local, W OSPool), superseded by the **unified configuration** `v114u` (config `allhad_c0h0_v114u`, g4opts `g4v114,v114u,nresp71,capxs`; OSPool cluster 42755568, 2026-10-28, 85/85). `analyze_v114.py` → `matched_{W,BPE}.png` (default / v114m / unified); `fold_bib.py --g4v114`. Prompt-only values come from the `*Prompt_*.csv` scorers (`analyze_wave2.collect` keys them as the config; totals as `<config>_total`).
2. Photon and electron beams on the W and BPE slabs, and a direct EM comparison. **Done 2026-10-28** (`EM_SHOWER.md`; campaign `photonuc_v114u`, OSPool cluster 42804281, 120 jobs; FLUKA from `photonuc`, e± current from local reruns, `run_fluka_current.py`; `analyze_emshower.py`). EM matches; the photonuclear neutron source does not (W 0.80–0.84, from the 11.4.2 de-excitation).
3. The nozzle hybrid against FLUKA.
4. Celeritas timing on the nozzle.

**Open items from step 1 (interface vs FLUKA):**
- BPE e± exiting, 1.3–3.8×: **a scoring artifact, not physics.** The e± *current* (raw crossings, no 1/cosθ) agrees to 1.00–1.04 at 10, 50, 100, 200 and 1000 MeV (`results/elec_current/`, FLUKA rerun with current USRBDX). The excess is entirely in the fluence weight: Geant4's mean 1/cosθ for e± is 2.6–6.9 against FLUKA's 1.6–2.2. It comes from the 2–5% of crossings with cosθ < 0.1, which Geant4 weights up to 1000× (`kMinCos` = 1e-3 in `SteppingAction.cc`). No single floor reproduces FLUKA (0.13–0.33 depending on energy), so FLUKA's grazing-angle handling, in its tally or its charged-particle stepping, is not pinned down. Photons are unaffected (current and fluence both ≈ 1). For the paper, quote e± current, or fluence with both codes restricted to cosθ > 0.1.
- W energy deposited, prompt-only, 0.94–0.98: **explained and fixed (`W_DECAY_EDEP.md`); unified grid done 2026-10-28.** Local runs at 0.1 and 200 MeV (`run_wdecay.sh`, `analyze_wdecay.py`). At 0.1 MeV, starting from `v114m`'s 0.961: the capture isotope fix gives +0.029; keeping sub-hour isomer and excited-level de-excitation, which decay-off drops, gives +0.009; total 0.998. (1) Stock Geant4 samples the capturing isotope by abundance (see the W energy deposited row). FLUKA is pointwise JEFF-3.3 with cross-section-weighted selection, read directly from RESNUC (`fluka_prodtally/run_captally2.sh`). The data files are identical; the FLUKA reference needs no rerun. (2) The decay energy above 1 h is 0.26 MeV per capture in stock Geant4, 0.19 with the fix, and 0.16 in FLUKA RADDECAY. FLUKA RADDECAY/ref is 1.026 at 0.1 MeV and 1.024 at 200 MeV. At 200 MeV, Geant4 with the fix is 0.980 (decay off) to 0.991 (1 h cut), and 0.989 with decay on in both codes. A ~1% residual there is not capture or decay, and is uninvestigated. **Done (2026-10-28):** the unified configuration passed local validation (`v114u_val`) and ran as the full grid (`v114u`); results in the W energy deposited row. BPE agrees with `v114m` within 2σ everywhere. The grid's BPE 1 GeV photons (1.040 vs `v114m` 0.988) were opposite ~2σ fluctuations: 10 fresh seeds each give 1.011 ± 0.005 and 1.000 ± 0.010 (photon seed spread 2–3%).
- BPE 100 MeV (+6% protons, +3% photons, +2% energy deposited in the paper arm `v114p`: 1.0582 ± 0.0069, 1.0287 ± 0.0166, 1.0160 ± 0.0030, `results/v114p/compare_v114u.txt`; the earlier "+7% / +8%" came from the `v114` grid, corrected 2026-11-14): **cause found, Geant4 n-p elastic.** The interface replaces only inelastic physics; its own reference list keeps `G4HadronElasticPhysicsHP`, so neutron elastic above 19.5 MeV is Geant4's `hElasticCHIPS`. Test (`results/htest/`, 10 cm liquid H₂, 1M neutrons, native 11.4.2 built in `build_htest/` with the new `/det/setMaterial LH2`): recoil-proton crossings G4/FLUKA by recoil KE/beam E (0–0.2 … 0.8–1.0) are 0.89 → 1.06 at 50 MeV, 0.81 → **1.16** at 100 MeV, and at 200 MeV 0.87 in 0.6–0.8; totals 0.97–1.02. That is the same energy-dependent pattern as BPE (high-KE recoils +13–17% at 100 MeV, −5% at 200 MeV), so CHIPS's n-p angular distribution differs from FLUKA's while the cross section agrees to 2–3%. The photon and energy-deposit excess plausibly follow (more energy transferred to protons, faster neutron moderation); not shown. There is no macro switch, and the interface offers no elastic replacement. Which code is closer to measured n-p data (published dσ/dΩ) is deferred; the paper states the attribution only. **Confirmed in the slab (2026-11-14, `W_ELASTIC.md` §6):** with hadron elastic off in both codes, BPE 100 MeV protons go 1.058 → 0.982 ± 0.021 and their recoil-energy slope flattens; photons 1.029 → 1.008; energy deposited 1.016 → 1.004. The BPE 50 MeV energy-deposit shortfall is the same elastic: 0.958 → 1.002. The W exiting-neutron excess (+7% at 50 MeV) has the same root, `hElasticCHIPS` on W (`W_ELASTIC.md`, roadmap R4).

Steps 1–2 reuse the phase0 job tooling and can start before the Celeritas question is settled.

**Consequences of one paper.**
- The paper is no longer slabs only: the nozzle hybrid (step 3) is in scope, with its careful FLUKA combinatorial geometry.
- Photon and electron beams, photonuclear physics and the EM comparison move into the paper. The photonuclear side study (`PHOTONUCLEAR_HANDOFF.md`) becomes a paper section, not just a scope note.
- The Celeritas question is now on the paper's critical path. It is still descoped pending the user's conversation with a Celeritas developer (Celeritas 0.7.0 drops photonuclear for offloaded photons).
- Part A is finished on 11.4.2. It can be written up while Part B proceeds, but it is not published on its own.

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

**Outcome (2026-10-27): all three steps done.** The paper's results now come from 11.4.2.

1. **Direction-fix A/B on 11.2** (campaign `dirfix`, `analyze_dirfix.py`, 30 jobs). Ratios are fixed interface / old interface.
   - W exiting neutrons: 1.024, 1.035 and 1.025 at 200, 500 and 1000 MeV, ±0.004.
   - W exiting neutrons above 20 MeV: 1.05–1.07.
   - Total energy deposited and neutron track length: unchanged to 0.1%.
   - The back of the slab gains 1–3%: the old interface spread the cascade too wide.
   - BPE: no change at 200 MeV, +1.7% at 1 GeV.
   - Interface/FLUKA W exiting neutrons go from 0.99/0.97/0.98 to 1.016/1.004/1.001, against 1.020/1.016/1.011 on 11.4.2.
2. **11.4.2 interface build:** `build_g4v114_fluka.sh`.
3. **11.4.2 grid** (campaign `v114`, 170 jobs). The two code changes explain the move from 11.2 to 11.4.2:
   - the direction fix moves the W neutrons;
   - the capture model moves the W energy deposited and photons.

   The figure is `results/v114/analysis/version_{W,BPE}.png`.

**W photon spectrum.** Ratios to FLUKA by photon-energy band, W at 500 MeV:

| | 1–2 MeV | 2–4 MeV | 6–8 MeV |
|---|---|---|---|
| 11.2 default capture | 1.01 | 0.73 | 0.8 |
| 11.2 photon evaporation | 0.67 | 1.46 | 14 |
| 11.4.2 | 0.89 | 1.24 | 1.3 ± 0.4 |

So the 11.4 default capture model is not the wave 3 photon-evaporation variant: the distortion is milder, and the spurious 6–8 MeV line is gone.

**Measured 2026-11-03 (`W_PHOTON_SPECTRUM.md`).** The 11.4.2 shape against FLUKA (1–2 MeV ≈0.85, 2–4 MeV ≈1.2, coherent at all W energies) is the Geant4 capture cascade. It emits 4.43 vs 5.95 γ per capture for the same energy, so its spectrum is harder. Folding the per-source production ratios through the exiting photons reproduces the band ratios. The interface's own (≥20 MeV) γ production is 1.00 of FLUKA's. (Corrected 2026-11-09: true at 50 and 200 MeV only, 0.994–1.014; at 1000 MeV the bands are 0.973–1.001, totals 0.977 / 0.979, `results/wphotsrc/analysis.txt` row `had>=20`. Reweighting it moves exiting photons by ≤0.3%, so the attribution stands. `paper/notes/_conflicts.md` K5.)

**Open for the user:** whether any 11.2 content stays in the paper, for example a short version-sensitivity paragraph built on `version_{W,BPE}.png`.
