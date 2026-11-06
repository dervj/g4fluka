# w50-early-diagnostics — findings handoff
Reconstructed 2026-11-06 from: `interfacediag/W50_NOTES.md`, `interfacediag/W50_LIBRARY_CONFOUND_CHECK.md`, `interfacediag/W50_PROTON_UNDERSHOOT_500MEV.md`, `interfacediag/W50_HANDOFF_SUMMARY.md`, `W50_PROTON_DIAG_PAUSED.md`, `README.md`, commits `8d6c33e^..bc26814`. No original session.

Date range / commits:
- **Commits.** `8d6c33e` is the repository's root commit, so `8d6c33e^` does not resolve. I read the range as all commits up to and including `bc26814`:

  | Commit | Date | Subject |
  |---|---|---|
  | `8d6c33e` | 2026-07-07 | Initial commit |
  | `4efe127` | 2026-07-13 | Fix of MeshSD::ProcessHits |
  | `a508b76` | 2026-08-06 | cosθ fluence weighting |
  | `c335d38` | 2026-08-07 | costheta diagnostic macro |
  | `23799b6` | 2026-08-07 | photon-origin SteppingAction |
  | `7eebc8f` | 2026-08-07 | PEANUT custom physics list |
  | `bc26814` | 2026-08-10 | checkpointing + neutron-KE photon tag |

- **The W50 write-ups are not in this range.** They were first committed in `e2635a8` (2026-10-12, "Snapshot diagnostic code…"). Their history in git is therefore a bulk snapshot (manifest flag C).
- **Filename date: 2026-08-11.** This is the latest physics date stated in the sources: `W50_PROTON_DIAG_PAUSED.md` line 3, "Resolved 2026-08-11". It is later than the last commit in the range (2026-08-10).
  - The file mtimes agree: `W50_PROTON_UNDERSHOOT_500MEV.md`, `W50_HANDOFF_SUMMARY.md` and `W50_PROTON_DIAG_PAUSED.md` are dated 2026-08-11 09:22–09:23; `interfacediag/W50/proton_vertex_boundary_diag_W50_500MeV.csv` is dated 2026-08-11 09:21.
  - No source records a later change to the conclusions.
  - The manifest expected `2026-08-12_…`. That date comes from memory (session `e1601a46`), which is not a source here, so I did not use it.
- **Run dates.** The W50 runs date from 2026-08-07 to 2026-08-08 (CSV mtimes in `interfacediag/W50/`). The library check is dated 2026-08-10 (file mtime; the text has no date).

## Claims

All results below are from **Geant4 11.2.0**. They use a **custom, narrower interface swap**: neutron and proton inelastic only, with the interface's coalescence and heavy-fragment flags **on** (see Methods). The FLUKA reference is the Flair exports in `imports/`. None of this is the paper's `v114p` configuration.

### Scoring fixes (methods-relevant)

- **W-1.** Claim: the Geant4 USRBDX-analogue boundary tallies are scored as fluence, to match FLUKA USRBDX WHAT(1)=99 (i3=1).
  - Each crossing is weighted by `1/max(|cosθ|, kMinCos)`, with `kMinCos = 1.e-3`. This caps the per-crossing weight at 1000×.
  - It applies to BdxNeut, BdxProt, BdxPhot, BdxCHad and BdxElec.
  - YldNeut (USRYIELD) is left as an unweighted count.

  Evidence: commit `a508b76` (2026-08-06), `src/SteppingAction.cc` diff and its code comment. The comment states that `kMinCos` "is not verified against FLUKA's internal regularization of the same divergence".
  Status: settled (as a code change; the value of `kMinCos` is an unverified choice, see Caveats).
- **W-2.** Claim: a grazing-angle diagnostic was set up for the photon/electron excess that remained after the fix. It wrote raw `|dir.z()|` histograms at the SLAB→DSTRM boundary for BPE at 50/200/500 MeV.
  Evidence: commit `c335d38` (`cosdiag/cosdiag_BPE.mac`); outputs in commit `23799b6` (`cosdiag/BPE105/CosTheta*_*.csv`, `cosdiag/BPE105/cosdiag_BPE105.out`, `cosdiag/BPE105/cosdiag_cdf.json`).
  Status: open. The outputs exist, but no source states what the diagnostic found.
- **W-3.** Claim: `MeshSD` USRBIN-analogue scoring (energy deposited and neutron track length) is spread over every z bin the step crosses, weighted by fractional overlap. Before this fix, the whole step was credited to the pre-step voxel.
  Evidence: commit `4efe127` (2026-07-13), `src/MeshSD.cc`.
  Status: settled (as a code change).
- **W-4.** Claim: the outputs are checkpointed every 50,000 events. Each checkpoint is normalised by the event count at save time (a 1-event offset, ~2e-5 relative).
  Evidence: commit `bc26814` (`src/EventAction.cc` and its comment); `W50_NOTES.md` "Mid-run checkpointing added".
  Status: settled.

### Nuclear-data libraries (the "library confound" check)

- **W-5.** Claim: the FLUKA reference uses pointwise JEFF-3.3 for every material, tungsten included.
  - The template has `DEFAULTS PRECISIO` and no `LOW-PWXS` card for tungsten.
  - JEFF-3.3 is the only pointwise library installed.

  Evidence:
  - `/scratch/jdervan/flukastudy/fluka4-5.2/data/neutron/` contains only `JEFF-3.3` (listed);
  - `/scratch/jdervan/flukastudy/fluka_reference/input/slab_neutron.inp.template` line 27 is `DEFAULTS PRECISIO`; line 62 is `LOW-PWXS … h_polyethy 296 HYDROGEN`.

  Status: settled for what is installed. The reasoning that PRECISIO makes pointwise data the default for all materials and that SDUM defaults to JEFF-3.3 rests on FLUKA-manual notes quoted in `W50_LIBRARY_CONFOUND_CHECK.md` ("Note 1", "Note 8"). No manual file is cited, so that part is asserted.
- **W-6.** Claim: JEFF-3.3 was installed because BPE's `h_polyethy` S(α,β) card needs it, not because it was chosen for tungsten.
  Evidence: `fluka_reference/INSTALL.md` §4 ("This benchmark needs it: … `LOW-PWXS HYDROGEN h_polyethy` … depend on the JEFF-3.3 point-wise library"); `W50_LIBRARY_CONFOUND_CHECK.md` "Why JEFF ended up as the default".
  Status: settled.
- **W-7.** Claim: the Geant4 11.2.0 build uses G4NDL 4.7, whose capture data are JEFF-3.3.
  - The build is from the muoncollider CVMFS release 2.9 stack, and it uses G4NDL 4.7.
  - G4NDL 4.7 equals 4.6 except for ThermalScattering.
  - G4NDL 4.6 is "obtained from JEFF-3.3" (4.5 was mainly ENDF/B-VII.1).
  - W capture (`Capture/FSMF6/74_*_Tungsten.z`) is not among the files that 4.6 copied from 4.5.

  Evidence:
  - `build/CMakeCache.txt` and `build_fluka/CMakeCache.txt`: `Geant4_DIR=/cvmfs/muoncollider.cern.ch/release/2.9/…/geant4-11.2.0-…`;
  - `…/geant4-data-11.2.0-…/share/geant4-data-11.2.0/G4NDL4.7/README` lines 7–13;
  - `README.old3` lines 5–17. The copied-from-4.5 list is IsotopeProduction, JENDL_HE, ThermalScattering, Inelastic/Gammas, Fission/FF.

  Status: settled (for the 11.2.0 build).
- **W-8.** Claim: FLUKA's JEFF-3.3 package and G4NDL 4.6 come from the same conversion work (Mendoza, Cano-Ott; IEEE Trans. Nucl. Sci. 61 (2014) 2357).
  Evidence: `fluka4-5.2/data/neutron/JEFF-3.3/README.g4` lines 2 and 20; `G4NDL4.7/README.old3` line 4.
  Status: settled.
- **W-9.** Claim (hypothesis, rejected): the W capture-γ hard-tail undershoot is a G4NDL (ENDF) vs FLUKA (JEFF) library mismatch.
  This hypothesis was first stated in the "Plausible mechanism" item of `W50_HANDOFF_SUMMARY.md` and in `W50_NOTES.md`, "Deep dive" ("G4NDL, ENDF-derived").
  Evidence of rejection: `W50_LIBRARY_CONFOUND_CHECK.md` "Bottom line" and "What this rules in / rules out"; `interfacediag/W50/library_confound_check.csv`, column `library_confound` = "none (both JEFF-3.3)".
  Status: superseded (by `W50_LIBRARY_CONFOUND_CHECK.md`, file dated 2026-08-10; `W50_HANDOFF_SUMMARY.md` carries an "Update" note recording this).
- **W-10.** Claim (superseded methods statement): `README.md` says that FLUKA "uses a 260-group structure below 20 MeV" while G4HP uses continuous cross sections. It also says HP uses "ENDF/B-VIII, JEFF, JENDL".
  Evidence: `README.md` lines 72–74 and 82–84 (file dated 2026-08-07). This is contradicted for this setup by W-5 and W-7.
  Status: superseded (by `W50_LIBRARY_CONFOUND_CHECK.md`, 2026-08-10).
- **W-11.** Claim: the planned FLUKA-on-ENDF rerun ("Task 2") was skipped by explicit decision, because it would no longer test the Geant4-vs-FLUKA confound. An ENDF/B-VIII.0 FLUKA pointwise package is available if the secondary question (FLUKA's own JEFF-vs-ENDF sensitivity) is ever wanted.
  Evidence: `W50_LIBRARY_CONFOUND_CHECK.md` "Decision"; `/scratch/jdervan/flukastudy/fluka_neutronstudy_old/neutron_libraries/fluka-pw-endf-viii0_1-0_all.deb` exists; `library_confound_check.csv` ENDF columns = `not_run`.
  Status: settled (as a decision; the sensitivity itself was not measured).

### W 50 cm photons (BdxPhot), 10/50/200/500 MeV

- **W-12.** Claim: integrated BdxPhot ratios to FLUKA.

  | E (MeV) | native/FLUKA | interface/FLUKA |
  |---|---|---|
  | 10 | 0.8282309778787775 | 0.8167645044544078 |
  | 50 | 1.1215191587148041 | 0.8194143844275487 |
  | 200 | 0.9457101026304098 | 0.8714764572524684 |
  | 500 | 0.9630397925054823 | 0.8713931575918469 |

  The write-ups round these to 0.828/1.122/0.946/0.963 and 0.817/0.819/0.872/0.871, with a residual of −18.3%/−18.1%/−12.9%/−12.9%.
  Evidence: `interfacediag/W50/interface_hypothesis_summary_W50.csv`, `interfacediag/W50/photon_residual_accounting_W50.csv`; `W50_NOTES.md` "Final results"; `interfacediag/analyze_interface_hypothesis_W50.py`.
  Status: settled (for this 11.2-era configuration).
- **W-13.** Claim: tungsten does not show a scaled-up version of BPE's effect.
  - The W native ratio (0.83–1.12) never approaches BPE's 2.75–3.85.
  - The W interface ratio is below 1 at every energy, while BPE's is 1.17–1.36.
  - The W residual shrinks and then flattens, while BPE's (16.8%/36.4%/29.7%) peaks at 200 MeV.

  Evidence: the W numbers are W-12. BPE: `interfacediag/BPE105/interface_hypothesis_summary.csv` (BdxPhot native/FLUKA 2.7458339907828866 / 3.852641563708727 / 3.102459661868351; interface/FLUKA 1.1679635077135295 / 1.363758223340408 / 1.2973361902743725 at 50/200/500 MeV); `interfacediag/BPE105/photon_residual_accounting.csv` (`residual_overshoot` 0.16796… / 0.36375… / 0.29733…).
  Status: settled (as a comparison of numbers).
- **W-14.** Claim: radiative neutron capture (`nCapture`) dominates the W photon budget. Its share of scored photon flux (interface run) is 0.8491407 / 0.7154486 / 0.5389185 / 0.4982497 at 10/50/200/500 MeV; the write-ups give 84.9% / 71.5% / 53.9% / 49.8%. The interface swap therefore acts on a minority of the W photon flux.
  Evidence: `interfacediag/W50/photon_residual_accounting_W50.csv` (`nCapture_frac_of_total`); `PhotOriginDetail_G4_W_50cm_*MeV.csv` in `interfacediag/W50/`.
  Status: settled. Two parts are asserted without a checked number: "native run matches almost exactly" and "<0.5% of BPE's photon flux" (`W50_NOTES.md`). They are open.
- **W-15.** Claim: the photon-flux accounting splits the total into three shares. The PEANUT-covered share (c) is 2.999999994257596e-08 / 0.08849243615282003 / 0.14332129892570006 / 0.15027171199424 at 10/50/200/500 MeV; the write-ups give 0% / 8.8% / 14.3% / 15.0%. The untouched share (a) is 0.94837568 / 0.7955013 / 0.61950217 / 0.5942185537.
  Evidence: `photon_residual_accounting_W50.csv` (`c_remainder_frac_of_total`, `a_untouched_frac_of_total`).
  Status: settled (numbers).
- **W-16.** Claim (interpretation): the W photon undershoot is a pre-existing Geant4-vs-FLUKA difference that the interface "neither causes nor fixes". The interface modestly offsets it as its coverage (c) grows and plateaus.
  - It rests on two observations: the near-equal −18% residual at 10 MeV (interface inactive) and at 50 MeV, and the residual plateauing alongside c at 200/500 MeV.
  - The sources state this as "consistent with", so it is an inference from the co-variation of two numbers. No run isolates it.

  Evidence: `W50_NOTES.md` observations 4–5 and "Bottom line"; `W50_HANDOFF_SUMMARY.md` "Bottom line".
  Status: open (inferred, not isolated).
- **W-17.** Claim (hypothesis, narrowed): the W photon gap is a native Geant4-vs-FLUKA high-Z photon-transport difference ("photonuclear, EM shower/annihilation modeling").
  Evidence: `W50_NOTES.md` observation 5. The "Deep dive" section of the same file narrows it to the capture-γ cascade. Photonuclear and EM were never tested.
  Status: superseded (by the capture-cascade attribution in the "Deep dive" section of `W50_NOTES.md`, 2026-08-10; no date in the text, date is the file mtime).
- **W-18.** Claim: the W photon deficit sits in the 3–6 MeV hard tail of the capture-γ spectrum. Through the main capture bump (~0.3–2 MeV) both Geant4 builds "track FLUKA closely" (visual read of the plots).
  - 3–6 MeV band ratios at 10/50/200/500 MeV:
    - native/FLUKA 1.996668e-01 / 7.038129e-01 / 6.279200e-01 / 5.943914e-01;
    - interface/FLUKA 5.877483e-01 / 5.907247e-01 / 5.647015e-01 / 5.169567e-01.
  - The full-spectrum cross-check against the write-up agrees to <0.05% (`…_crosscheck_vs_handoff_pct`).
  - At 500 MeV a ~30–200 MeV structure, read as π⁰-decay photons, agrees across all three curves.

  Evidence: `interfacediag/W50/library_confound_check.csv`; `interfacediag/plots/PhotSpectrum_library_confound_W50.png` and `interfacediag/plots/PhotSpectrum_flukaInterface_W50_{50,200,500}MeV.png` (exist); `interfacediag/analyze_library_confound_W50.py`.
  Status: settled for the band-integral numbers. The "tracks closely 0.3–2 MeV" statement is a visual read of a plot; there is no number for it.
- **W-19.** Claim (leading hypothesis, untested): the hard-tail undershoot comes from how the two codes sample and handle the same JEFF-3.3 W capture final states: G4 HP's sampling of `Capture/FSMF6/74_*_Tungsten.z` versus FLUKA's internal capture-γ treatment. It is not a data-source difference.
  - The stated next step is to compare G4NDL's W capture branching directly with FLUKA's treatment. It was not done.
  - `W50_HANDOFF_SUMMARY.md` "Caveats": the FLUKA per-bin errors are "11-45% typical", so the mechanism is "not statistically airtight".

  Evidence: `W50_LIBRARY_CONFOUND_CHECK.md` "Still standing, now the leading hypothesis".
  Status: open.
- **W-20.** Claim: the W neutron spectrum cross-check rules out a gross neutron-transport mismatch. At 200 MeV "native, interface, and FLUKA agree closely across nearly the entire neutron energy range", with a "mild native-only bump at 10-100 MeV that the interface pulls back down".
  Evidence: `W50_NOTES.md` "Neutron spectrum cross-check"; `interfacediag/plots/NeutSpectrum_flukaInterface_W50_200MeV.png` (exists).
  **Tension:** the integrated BdxNeut ratios in the same analysis's summary CSV are not ~1.

  | E (MeV) | interface/FLUKA | native/FLUKA |
  |---|---|---|
  | 10 | 0.9780498855366779 | 0.9582432668729608 |
  | 50 | 0.9216811139958063 | 1.2310677077253698 |
  | 200 | 0.9456830798108636 | 1.030902133715984 |
  | 500 | 0.9274246838921612 | 1.011221524651425 |

  NeutFlux_Zproj interface/FLUKA is 0.9937150008976251 / 0.9972044226375079 / 0.9599859615973854 / 0.9395928430029563. Source: `interfacediag/W50/interface_hypothesis_summary_W50.csv`.
  No source discusses the ~5–8% interface neutron shortfall at ≥50 MeV.
  Status: open (the qualitative claim conflicts with the integrated numbers in the same CSV).
- **W-21.** Claim: W energy deposited (Edep_Zproj total) to FLUKA.

  | E (MeV) | interface/FLUKA | native/FLUKA |
  |---|---|---|
  | 10 | 0.9019418281397891 | 0.8997006769958802 |
  | 50 | 0.8892355292831489 | 0.9023122458456093 |
  | 200 | 0.9277228423298032 | 0.8941562339879914 |
  | 500 | 0.950643745488401 | 0.9298330622779202 |

  Evidence: `interfacediag/W50/interface_hypothesis_summary_W50.csv` (Edep_Zproj rows).
  Status: settled as numbers. No source discusses them; recorded because they are in a named result file.

### W 50 cm protons and charged hadrons

- **W-22.** Claim: integrated BdxProt ratios to FLUKA.
  - 10 and 50 MeV: zero flux in both codes (no signal).
  - 200 MeV: native 1.0108123352539315, interface 1.0363095358103036.
  - 500 MeV: native 0.7142573792935989, interface 0.6885434609456964.
  - BdxCHad + proton-corrected at 500 MeV: 0.7183380219253374 / 0.7163505603855038.
  - Raw BdxCHad at 500 MeV: 0.01852721359707467 / 0.04173358064901503, because FLUKA's HAD-CHAR includes protons.

  Evidence: `interfacediag/W50/interface_hypothesis_summary_W50.csv`; `W50_NOTES.md` "BdxProt/BdxCHad across all four energies".
  Status: settled (numbers).
- **W-23.** Claim (hypothesis, overturned): the 500 MeV proton gap is "something the interface swap doesn't reach — possibly downstream transport of the produced proton … or a detail of the G4-FLUKA coupling itself, rather than the nuclear model handoff".
  Evidence: `W50_NOTES.md` final paragraph (labelled "Speculative"); restated as the "alternative" hypothesis in `W50_PROTON_DIAG_PAUSED.md` "Task".
  Status: superseded (by `W50_PROTON_UNDERSHOOT_500MEV.md`, 2026-08-11: the deficit between the Geant4 builds is already present at the vertex).
- **W-24.** Claim: at 500 MeV, interface (PEANUT) vertex protons are well below native (Bertini). This is per primary, from n/p-inelastic steps, before transport, with 50,000 events per build.

  | Vertex protons / primary | native | interface | interface/native |
  |---|---|---|---|
  | all E | 2.161900e+00 | 1.552460e+00 | 7.180998e-01 |
  | ≥290 MeV | 9.070002e-02 | 6.388002e-02 | 7.043000e-01 |
  | <290 MeV | 2.071200e+00 | 1.488580e+00 | 7.187041e-01 |

  Raw counts are 1.080950e+05 vs 7.762300e+04.
  Evidence: `interfacediag/W50/proton_vertex_boundary_diag_W50_500MeV.csv`; raw inputs `procdiag/W50_protdiag500/`, `interfacediag/W50_protdiag500/` (exist; `VertexProt_*`, `VertexProtSummary_*`, `PionYieldPerCollision_*`, `BdxProtRaw_*`); `interfacediag/analyze_proton_undershoot_W50.py`; `interfacediag/plots/ProtonUndershoot_vertex_diag_W50_500MeV.png` (exists).
  Status: settled (numbers).
- **W-25.** Claim: above ~290 MeV, PEANUT produces more pions per n/p-inelastic collision than Bertini/FTFP.
  - neutronInelastic: 7.967042e-02 (native) vs 9.656915e-02 (interface), ratio 1.212108e+00, over 62,018 / 63,716 collisions.
  - protonInelastic: 2.800659e-02 vs 3.082614e-02, ratio 1.100675e+00, over 1,214 / 811 collisions.
  - Below 290 MeV: proton 0 / 0; neutron 5.154732e-06 / 2.003372e-05.

  Evidence: `proton_vertex_boundary_diag_W50_500MeV.csv`.
  Status: settled (numbers).
- **W-26.** Claim: a rough balance check compares the hard vertex-proton deficit (≥290 MeV, native − interface) of 1341 with the pion excess (interface − native) of 1203, a ratio of 8.970918e-01. The sources call this a "rough energy/multiplicity balance, not exact conservation"; the two cuts are on different kinematic variables.
  Evidence: `proton_vertex_boundary_diag_W50_500MeV.csv` (last three rows); `W50_PROTON_UNDERSHOOT_500MEV.md` §2.
  Status: settled (numbers).
- **W-27.** Claim (headline): "Resolved". The 500 MeV BdxProt undershoot versus FLUKA is production-side, driven by PEANUT's pion competition, and is "not a transport or coupling artifact after all".
  Evidence: `W50_PROTON_UNDERSHOOT_500MEV.md` "Bottom line"; `W50_HANDOFF_SUMMARY.md` "Resolved"; `W50_PROTON_DIAG_PAUSED.md` header.
  Status: **open.** The sources' own numbers do not close the step from "interface vs native" to "both vs FLUKA":
  - The vertex study compares interface with native only. There is no FLUKA vertex or pion tally.
  - Both builds undershoot FLUKA at the boundary by a similar amount (0.714 / 0.689). The boundary interface/native ratio is 9.639991e-01 (full 500k), but the vertex interface/native ratio is 7.180998e-01. A 28% vertex difference therefore becomes ~4% at the boundary.
  - The sources attribute part of that to a higher interface survival fraction: 1.075271e+00 all-E; 1.419849e+00 above 290 MeV, from about 7 raw boundary counts. They flag this as "a plausible secondary effect … not a firm claim".
  - The plan in `W50_PROTON_DIAG_PAUSED.md` ("After both finish", step 1) expected a ~3–4% vertex gap. The 28% found was not reconciled with that expectation.
  - The −28% below 290 MeV, where pions are kinematically forbidden, is unexplained (W-29).
  - Conclusion: what is established is that PEANUT and Bertini differ at the vertex and that PEANUT makes ~21% more pions above threshold. Why both Geant4 builds sit ~30% under FLUKA at the 500 MeV boundary is not shown.
- **W-28.** Claim: at 500 MeV the interface is fully engaged for protons.
  - `protonInelastic` has no HP fallback and no minimum energy (`hpCutoverBelow20MeV=false`).
  - 9.984669e-01 of interface-build vertex protons come from FLUKA-handled collisions; the source says 99.85%. The remainder is the intended sub-20 MeV neutronInelastic HP fallback.
  - The full-statistics interface `.err` log is empty.

  Evidence: commit `7eebc8f` (`src/PhysicsListFluka.cc`: `ReplaceInelasticWithFLUKA(G4Proton::Proton(), "protonInelastic", false)`); `proton_vertex_boundary_diag_W50_500MeV.csv` (`interface_engagement_fraction…`); `interfacediag/W50/interfacediag_W50.err` (0 bytes).
  Status: settled.
- **W-29.** Claim: the vertex-proton deficit below 290 MeV (interface/native 7.187041e-01) cannot come from pion competition. The sources suggest an evaporation/de-excitation multiplicity difference between PEANUT and Bertini as the "plausible" cause, and argue that it barely reaches the boundary.
  Evidence: `W50_PROTON_UNDERSHOOT_500MEV.md` "Caveat, stated honestly" and "What this doesn't (yet) explain".
  Status: open (not investigated).
- **W-30.** Claim: in a 500-event smoke test, 0 pions were produced in 48,531 sub-290 MeV neutronInelastic collisions, against 7.8% of the 629 collisions above 290 MeV.
  Evidence: `W50_PROTON_DIAG_PAUSED.md` "What's done" 2. No output file is named.
  Status: open (asserted in the source; no file found).
- **W-31.** Claim: whether pion competition also contributes to the W 3–6 MeV photon hard-tail undershoot was not checked.
  Evidence: `W50_PROTON_UNDERSHOOT_500MEV.md` "What this doesn't (yet) explain".
  Status: open.

## Methods details worth stating in the paper

(Mostly relevant to a methods or history appendix. This is not the paper's configuration.)

- **Geant4 version and physics list.** Geant4 11.2.0 from the muoncollider CVMFS release 2.9 stack (`build*/CMakeCache.txt`). FTFP_BERT_HP with `SetDefaultCutValue(0.1*mm)` (`g4fluka.cc` at `bc26814`).
- **Interface arm: custom `PhysicsListFluka`** (commit `7eebc8f`, `src/PhysicsListFluka.cc`):
  - It is FTFP_BERT_HP, then `neutronInelastic` is replaced by the FLUKA.CERN interface for ≥20 MeV, keeping `G4ParticleHPInelastic` below 20 MeV.
  - `protonInelastic` is replaced over its full range.
  - Every other hadron, hadron elastic, EM and decay stay stock FTFP_BERT_HP. The header says this is "a narrower swap than the interface's own example list, which replaces hadron-inelastic physics for ALL species".
  - It is initialised with `fluka_interface::initialize(activateCoalescence = true, activateHeavyFragmentsEvaporation = true)`.
  - It is selected at run time with `G4FLUKA_PHYSLIST=interface` in the `-DG4_USE_FLUKA=1` build (`README.md`).
  - The interface was built from `/scratch/jdervan/flukastudy/FlukaInterface`. Its version tag is not stated in the sources.
- **FLUKA reference.** FLUKA 4-5.2 with `DEFAULTS PRECISIO` and pointwise JEFF-3.3 (W-5).
  - The W reference spectra are `imports/*_FLUKA_W_50cm_*MeV_proThOff_tab.lis` (`W50_NOTES.md` "Infrastructure"). These are Flair "Data → Export → tab-separated" outputs (`README.md`).
  - No new FLUKA runs were made for this study.
- **Geometry and beam.** 50 cm W slab (`G4_W`) and pencil neutron beam from (0,0,−53 cm) along +z. Boundary tallies at SLAB→DSTRM, normalised per primary per cm² per GeV over an area of 40 000 cm² (`README.md`).
- **Statistics.**
  - 500k events per point, run single-threaded locally (not through condor).
  - The 500 MeV native point is a 350,000-event checkpoint accepted as final. The error bars use `NATIVE_N_OVERRIDE = {500: 350000}` (`interfacediag/analyze_interface_hypothesis_W50.py` line 89).
  - The 500 MeV proton vertex study used 50,000 events per build.
- **Wall time** (native, local, 500k events): 10 MeV ~17 min, 50 MeV ~61 min, 200 MeV ~205 min, 500 MeV ~280+ min (`W50_NOTES.md`). W 500 MeV ran at ~0.053 s/event (`W50_PROTON_DIAG_PAUSED.md`).
- **Instrumentation available for diagnostics:**
  - `PhotOrigin` / `PhotOriginDetail` (photon creator process);
  - `PhotNeutronKESplit` (neutronInelastic photons tagged by parent-neutron KE </≥ 20 MeV, via `G4VUserTrackInformation`; commit `bc26814`);
  - `VertexProt`, `BdxProtRaw`, `VertexProtSummary`, `PionYieldPerCollision` (`W50_PROTON_DIAG_PAUSED.md`).
- **Ratio-panel scale.** `plot_comparison.py::autoscale_ratio_axis` was introduced in `a508b76`. Per `W50_NOTES.md` it was later changed to choose the scale from the 3rd–97th percentile range (cosmetic).

## Caveats and unverified assumptions

- **Superseded era.** Everything here is Geant4 11.2.0, with the narrow n/p-only swap, coalescence and heavy-fragment flags on, and the `imports/*.lis` FLUKA reference. Later work, which I was not given, may supersede these numbers, including the configuration and reference changes. I have not judged supersession from outside the sources.
- **`kMinCos = 1e-3` is not verified** against FLUKA's regularisation of the 1/cosθ divergence (code comment in `a508b76`).
- **No random seed is set** anywhere in the project, so reruns are "byte-identical" (`W50_NOTES.md`; `W50_HANDOFF_SUMMARY.md` "Caveats"). This is asserted, with no file. It means repeat runs do not add independent statistics.
- **FLUKA reference statistics** are "2-9%" on the integrated ratios and "11-45% typical" per bin (`W50_HANDOFF_SUMMARY.md` "Caveats"). This is asserted; I did not check it against the `.lis` error columns.
- **The 50 MeV W photon spectrum** has only "~1500 total crossings vs ~15000 at 200 MeV". Its bin-level shape is noisy (`W50_NOTES.md`).
- **Library qualification (W-7).** G4NDL 4.6/4.7 is JEFF-3.3 for capture. `IsotopeProduction`, `JENDL_HE`, `ThermalScattering`, `Inelastic/Gammas` and `Fission/FF` were copied from G4NDL 4.5, which was "mainly ENDF/B-VII.1". The G4NDL 4.7 ThermalScattering adds ENDF/B-VIII.0 materials (`G4NDL4.7/README`, `README.old3`). So "both JEFF-3.3" holds for capture, not for every sub-library. The check covered only the 11.2.0 data set.
- **The template has a second `LOW-PWXS` card.** `W50_LIBRARY_CONFOUND_CHECK.md` says the template has an explicit `LOW-PWXS` card only for HYDROGEN. The current template also has `LOW-PWXS … VACUUM` (line 63) and a `PHOTONUC 1` card (line 64). I cannot tell from the sources whether the template changed after 2026-08-10.
- **Working tree vs commit.** The flag settings and physics-list details come from commit `7eebc8f` (2026-08-07 14:29). The W50 runs started about 2026-08-07 16:27 (file mtimes). No source confirms that the binary used for the runs matched that commit; there may have been uncommitted edits.
- **`README.md` statements about Geant4** are asserted and not checked:
  - "EM `option4` (same as FTFP_BERT_HP default)";
  - S(α,β) applied "automatically when the material contains H bonded in polyethylene — the G4Material name must contain 'poly'".

  `g4fluka.cc` at `bc26814` instantiates `FTFP_BERT_HP()` with no explicit EM constructor swap.
- **Mostly native-vs-FLUKA commentary.** Much of the sources' interpretation (W-16, W-17, W-23) is about native Geant4 vs FLUKA, which is outside paper-1 scope (interface-only rule, `paper/CLAUDE.md`).

## Open questions

1. **W-20: the interface's W BdxNeut is low.** The interface/FLUKA ratio is 0.92–0.95 at 50–500 MeV in `interface_hypothesis_summary_W50.csv`, yet the prose says the neutron spectra "agree closely". Is this the same deficit that a later session attributed to the coalescence and heavy-fragment flags (claim C4, "earlier ~5% W neutron deficit")? My sources show the flags were on (`7eebc8f`) but never link the two. A synthesis session could check whether the wave-1 "flags on" baseline reproduces these numbers.
2. **W-27: why do both Geant4 builds undershoot FLUKA by ~30% in 500 MeV W boundary protons?** The vertex study only compares PEANUT with Bertini. Closing this would need a FLUKA vertex-proton and pion tally, or a check against later configurations. The current paper grid (`v114p`) may make the question moot; I was not given those sources.
3. **W-29: the below-290 MeV vertex-proton deficit** (−28%) is unexplained.
4. **W-19: the capture-γ hard tail.** The planned direct comparison of G4NDL W capture branching with FLUKA's treatment was not done in these sources. A non-source memory index line (`w-photon-spectrum-capture-cascade`, 2026-11-03) and claim C18 suggest that later work revisited the W photon spectrum shape with a different band picture. A synthesis session should reconcile this; see the C18 line below.
5. **W-2: the result of the BPE grazing-angle diagnostic** (`cosdiag/BPE105/`) is not written up in any source. `cosdiag_cdf.json` and `cosdiag_BPE105.out` exist but were not interpreted.
6. **Earlier BPE library investigation.** `W50_LIBRARY_CONFOUND_CHECK.md` "Open follow-up" says its premise ("G4NDL is ENDF-based", leading to "run FLUKA on ENDF") should be re-checked against the Geant4 build it used. That investigation is not among my sources.
7. **Non-source files that look relevant** (not used as evidence):
   - `interfacediag/W50_*` siblings for BPE (manifest row 12);
   - `fluka_reference/README.md` "Physics-identity check" (cited by a source; I opened it only to confirm the section exists);
   - the memory notes `fluka-jeff-production-library`, `g4ndl-jeff-not-endf` and `w50-proton-diag-paused`, which cover the same topics.

## Claim check
- C1: not-my-area. Partial support only: these sources use FLUKA 4-5.2 with `DEFAULTS PRECISIO` (`fluka_reference/input/slab_neutron.inp.template` line 27; `fluka4-5.2/`), but Geant4 11.2.0 (`build*/CMakeCache.txt`), not 11.4.2.
- C2: confirm, for the Geant4 11.2.0 / G4NDL 4.7 build. Evidence: `interfacediag/W50_LIBRARY_CONFOUND_CHECK.md`; `G4NDL4.7/README` lines 7–13 and `README.old3` lines 5–17; `fluka4-5.2/data/neutron/` = JEFF-3.3 only; `JEFF-3.3/README.g4`, same converters. Qualifications:
  - `Inelastic/Gammas`, `ThermalScattering`, `IsotopeProduction`, `JENDL_HE` and `Fission/FF` were carried from G4NDL 4.5 (mainly ENDF/B-VII.1);
  - the G4NDL data of 11.4.2 was not checked by these sources.
- C3: not-my-area. In the 11.2-era custom list, only n inelastic (≥20 MeV) and p inelastic were swapped; hadron elastic, HP below 20 MeV and EM stayed Geant4 (`7eebc8f`, `src/PhysicsListFluka.cc`, `include/PhysicsListFluka.hh`).
- C4: not-my-area. The sources show the flags **on** (`7eebc8f`: `activateCoalescence = true`, `activateHeavyFragmentsEvaporation = true`). W BdxNeut interface/FLUKA was 0.9216811139958063 / 0.9456830798108636 / 0.9274246838921612 at 50/200/500 MeV (`interfacediag/W50/interface_hypothesis_summary_W50.csv`). The sources do not link these two facts.
- C5: not-my-area.
- C6: not-my-area.
- C7: not-my-area.
- C8: not-my-area. These diagnostics use the `imports/*_FLUKA_W_50cm_*MeV_proThOff_tab.lis` Flair exports as the FLUKA reference (`W50_NOTES.md` "Infrastructure"; `README.md`).
- C9: not-my-area. The current template contains a `PHOTONUC 1` card (line 64); its material scope is not addressed in my sources.
- C10: not-my-area.
- C11: not-my-area.
- C12: not-my-area.
- C13: not-my-area.
- C14: not-my-area.
- C15: not-my-area.
- C16: not-my-area.
- C17: confirm, for the weight definition only. `a508b76` introduced the `1/max(|cosθ|, kMinCos = 1.e-3)` fluence weight on all Bdx tallies, and `c335d38` set up a BPE grazing-angle photon/electron diagnostic. The e± excess size and the current agreement are not addressed.
- C18: contradict, on spectral shape only; the capture-cascade mechanism is consistent.
  - The 11.2-era sources put the W photon deficit in the **3–6 MeV** band: interface/FLUKA 5.877483e-01 / 5.907247e-01 / 5.647015e-01 / 5.169567e-01 at 10/50/200/500 MeV (`interfacediag/W50/library_confound_check.csv`).
  - They say both Geant4 builds "track FLUKA closely" through ~0.3–2 MeV (`interfacediag/W50_NOTES.md` "Deep dive"; `interfacediag/plots/PhotSpectrum_library_confound_W50.png`).
  - C18 instead has 1–2 MeV ≈0.85 and 2–4 MeV ≈1.2.
  - The configurations differ: G4 11.2.0 vs 11.4.2, n/p-only swap with flags on, `imports/*.lis` reference. The difference may be configuration-driven; log it for the user rather than treat it as settled either way.
- C19: not-my-area.
- C20: not-my-area.
- C21: not-my-area.
- C22: not-my-area.
- C23: not-my-area.
- C24: not-my-area.
- C25: not-my-area.
- C26: not-my-area.
- C27: not-my-area.
- C28: not-my-area.
- C29: not-my-area.
- C30: not-my-area. `W50_NOTES.md` observation 5 raised photonuclear as a candidate for the W photon gap, but it was never tested.
- C31: not-my-area.
- C32: not-my-area.
- C33: not-my-area.
- C34: not-my-area.
- C35: not-my-area. Only local single-threaded native wall times are given, with no G4/FLUKA ratio.
- C36: not-my-area.
- C37: not-my-area. These sources predate the decision and contain extensive native-vs-FLUKA commentary.
- C38: not-my-area.
