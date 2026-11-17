# Decisions before drafting

Brief for the session that takes the user through the open decisions, and the record where the answers go. Written 2026-11-09 by the synthesis session (`05d10f7e`). Read `paper/CLAUDE.md` first.

## How to use this file

1. Go through the items in order with the user. Each item has the question, the options, a recommendation with its reason, the evidence to show, and which sections it blocks.
2. Record each answer **in this file**, in the item's "Decision" line, with the date and the user's words where they matter.
3. Apply each decision to the registers:
   - change the item's status in `notes/_claims_register.md`, or add a register row;
   - mark the matching `notes/_conflicts.md` entry "resolved YYYY-MM-DD: <decision>".

   Don't edit the findings notes (`notes/20*.md`) or `phase0/*.md`.
4. Items marked **external** need an action outside this repository, by the user. Record the action and keep the item open until it comes back. Sections it blocks can still be drafted with the open wording given.
5. Don't run analysis. Where an item needs a number that doesn't exist yet, record that and move on.

## FLUKA reference extension (done 2026-11-09)

The FLUKA neutron-beam reference is now `wave2` + `wave2_ext` pooled per cycle (OSPool cluster 42997494; same deck, new seeds): BPE 20 cycles per point, W 10, W 1000 MeV 20. Reason: the heavy-tailed photon fluence made 5-cycle error estimates unreliable.
- **Consistency:** old vs new cycles agree at all 74 point × observable pairs (Welch p-values uniform, KS p = 0.14; 5 below 0.05 vs 3.7 expected). Check output: `paper/notes/_conflicts.md` section C.
- **Regenerated:** `phase0/results/paper/` (figures, `bib_folded{,_native}.csv`), `phase0/results/v114p/compare_v114u.txt`, `paper/derived/s13_settings_steps.*` and `bpe_switch_photons.*`.
- **Register updated:** N1–N3, N5, B2, B3, X1, X2 (note), X8, X9, S10, S13, L5; old values in H24.
- **What moved beyond its old error:** W 10 MeV exiting n 0.9902 → 1.0397 ± 0.0265; BPE 200 MeV γ 0.9667 → 0.9900 ± 0.0133; BPE 100 MeV γ 1.0545 → 1.0287 ± 0.0166 (the X2 photon excess drops to 1.7σ; the proton excess 1.0582 ± 0.0069 stands). BIB-weighted values move by ≤0.009.
- **Photon-beam numbers (section 6) are not affected**: their FLUKA reference is `photonuc`/`flukapn`.

## Items

### D1. One paper or two? (U1)
- **Question:** is paper 1 the self-contained slab comparison (Geant4 + interface vs FLUKA, neutron and photon beams, BIB-weighted summary), with the nozzle hybrid, Celeritas and CPU timing as paper 2? Or is it one paper (Parts A + B, `phase0/PAPER_FRAMING.md`)?
- **Evidence:** `phase0/PAPER_SPLIT_ROADMAP.md` §1; `phase0/PAPER_FRAMING.md` (one paper, user 2026-10-27); register C2-* (paper-2 material, not started; Celeritas blocked on photonuclear).
- **Recommendation:** two papers. Everything finished is slab work, and paper 2's critical path is blocked on Celeritas photonuclear (C2-7). The skeleton in `paper/CLAUDE.md` assumes the split. If the user says one paper, add Part B sections after section 8 and keep the paper-2 register out until those sections exist.
- **Blocks:** everything (framing, introduction, conclusions).
- **Decision:** 2026-11-09, user: "We're doing two papers." Paper 1 is the slab comparison (neutron and photon beams, BIB-weighted summary). The nozzle hybrid, Celeritas and CPU timing go to paper 2. The skeleton in `paper/CLAUDE.md` stands. Applied: register open item 1, `paper/CLAUDE.md` framing status.

### D2. Interface scope wording (K1)
- **Question:** adopt "the interface replaces hadron inelastic (all hadrons), and for photon beams also γ photonuclear; hadron elastic, NeutronHP <20 MeV, EM and electronuclear stay Geant4"?
- **Evidence:** register M6; `_conflicts.md` K1.
- **Recommendation:** yes. It is what the configurations do.
- **Blocks:** section 2.
- **Decision:** 2026-11-09, yes (user). Wording adopted as given. Applied: `_conflicts.md` K1 resolved; register M6 (already settled) carries the wording.

### D3. Is the photon path a supported use of the interface? (O1) — **external**
- **Question:** the backend handles photons (kproj 7, `pphcho_`), but the shipped constructor registers hadrons only. Ask the FLUKA.CERN interface authors whether attaching `FLUKAInelasticScatteringXS` + `FLUKANuclearInelasticModel` to γ `photonNuclear` is supported, why the constructors leave it out, and whether there are caveats (energy range, threads).
- **Evidence:** register M9, L7; em-photonuclear-swap note O1 (has the question as framed); `g4fluka.cc` 94–118; `FlukaInterface_v114/.../fluka_interface.cc` 305–314.
- **Recommendation:** the user asks their contact. Draft section 6 now with the cautious wording: "we attach the interface's photonuclear cross section and model to the photon, a path the backend provides but the shipped physics constructor does not register". Upgrade the wording if the answer is "supported".
- **Blocks:** final wording of sections 2 and 6 only.
- **Decision / action:** 2026-11-09: the user has sent the question to the interface authors. Draft sections 2 and 6 with the cautious wording; the user notes that upgrading it after the answer is a simple downstream change. **Item stays open** until the authors reply (register L7, open item 3).
- **2026-11-17 (user):** set aside for now. The user will confirm with the authors and words sections 2 and 6 cautiously; no further action from paper sessions.
- **Literature (2026-11-13, applied 2026-11-17 with D17):** no public source contradicts this choice. The photon-beam (and, since D16, every-beam) γ-nuclear routing through the interface is a project choice beyond the shipped example, supported in principle by H2 §3.3 (register L7).

### D4. Photon-beam energy-deposit numbers (K2)
- **Question:** quote photon-beam energy deposited from the swap campaign `pnfluka_v114p` (W 0.9973–0.9991, BPE 0.9804–0.9904), with e⁻ beams from `photonuc_v114p` as supporting?
- **Evidence:** register P9; `_conflicts.md` K2.
- **Recommendation:** yes. Every photon-beam number should come from the paper configuration.
- **Blocks:** section 6.
- **Decision:** 2026-11-09, yes (user). Photon-beam energy deposited from `pnfluka_v114p` (register P9); e⁻ beams from `photonuc_v114p` as supporting only. Applied: `_conflicts.md` K2 resolved.

### D5. Interface ≥20 MeV photon production statement (K5)
- **Question:** replace "1.00 ± 0.003 of FLUKA's in every band" with "0.994–1.014 at 50–200 MeV and 0.973–1.001 at 1000 MeV; reweighting it moves exiting photons by ≤0.3%"?
- **Evidence:** register X4; `phase0/results/wphotsrc/analysis.txt` row `had>=20`; `_conflicts.md` K5.
- **Recommendation:** yes. Also decide whether to correct the three `phase0` write-ups that carry the overstatement (`W_PHOTON_SPECTRUM.md`, roadmap R6, `PAPER_FRAMING.md`) and memory note `w-photon-spectrum-capture-cascade`. Recommended: add a dated correction line to each, as was done for `W_DECAY_EDEP.md` on 2026-11-09.
- **Blocks:** section 8 (W photon spectrum paragraph).
- **Decision:** 2026-11-09, yes (user), including the dated correction lines. Applied: `_conflicts.md` K5 resolved; register X4 already carries the corrected ranges; dated correction lines added to `phase0/W_PHOTON_SPECTRUM.md` (§0 result bullet and §5), `phase0/PAPER_SPLIT_ROADMAP.md` R6, `phase0/PAPER_FRAMING.md` ("Measured 2026-11-03" paragraph); memory note `w-photon-spectrum-capture-cascade` corrected.

### D6. Residuals list (K3, K4)
- **Question:** adopt register section 8 (X1–X14) as the residuals list, including the photon-beam EM residuals and the open parts of the W photon-spectrum attribution? Adopt the refined W photonuclear wording ("except at 15 MeV, where the lower GDR cross section carries about half")?
- **Evidence:** register section 8, P5; `_conflicts.md` K3, K4.
- **Recommendation:** yes to both. Decide whether X14 (the 11.2 → 11.4.2 remainder) goes in only if D9 keeps the 11.2 appendix.
- **Blocks:** sections 6 and 8.
- **Decision:** 2026-11-09, yes (user) to register section 8 (X1–X14) as the residuals list and to the refined W photonuclear wording. The user wants the 15 MeV point verified before any explanation of *why* it is the exception goes in ("I would prefer to verify the GDR point"). Until then the draft says: "except for the 15 MeV beam (the lowest photon energy), where the lower GDR cross section carries 55%". The explanation (15 MeV primaries lie inside the GDR band) is [I], open; brief for a separate chat: `paper/GDR_15MEV_HANDOFF.md`. X14 goes only in the 11.2 appendix paragraph (D9), not in the main residuals section. Applied: register P5 note; `_conflicts.md` K3, K4 resolved.

### D7. MAIA Geant4 version (K9) — **external (small)**
- **Question:** MAIA's banner says `geant4-11-04` with no patch suffix (probably 11.4.0). Check with `geant4-config --version` inside `mucoll-sim-ubuntu24:v3.1` after `source /opt/setup_mucoll.sh`. That is a read-only container run, the user's call. Or simply write "Geant4 11.4, as MAIA uses".
- **Evidence:** register I1; maia-g4-version note.
- **Recommendation:** write "11.4" now, and check the patch level before submission. 11.4.0 vs 11.4.2 should not matter for the physics used (the capture-model switch is an 11.4.0 change), but that is untested.
- **Blocks:** one sentence in sections 1/2.
- **Decision:** 2026-11-09, yes (user): write "Geant4 11.4, as MAIA uses", **with a note in the draft that the patch level is unchecked**. Check `geant4-config --version` in `mucoll-sim-ubuntu24:v3.1` before submission. **Item stays open** for the pre-submission check (register I1, open item 5). Applied: `_conflicts.md` K9 resolved for the wording.

### D8. Terminology (K12)
- **Question:** the user said on 2026-10-27 (meeting-update note) that they prefer "BIB-weighted" to "folded ratio" and don't want "FLUKA-matched". Confirm, and decide the name of the configuration ("unified configuration"?).
- **Evidence:** meeting-update note, Methods; `_conflicts.md` K12.
- **Recommendation:** "BIB-weighted ratio"; "the unified configuration" in the text (defined once in section 2). Update `paper/CLAUDE.md` wording after the decision.
- **Blocks:** section 7 title and every mention.
- **Decision:** 2026-11-09, yes (user). "BIB-weighted ratio" (not "folded ratio"); "the unified configuration", defined once in section 2; never "FLUKA-matched". Applied: `_conflicts.md` K12 resolved; `paper/CLAUDE.md` wording updated.
- **Amended (user, 2026-11-17):** the paper calls it "the Geant4+FLUKA configuration" ("unified" felt too official). "Unified" stays the internal name in the register, notes and decisions.

### D9. Geant4 11.2 content (H17, X14)
- **Question:** does any 11.2 material go in?
  - The direction-bug A/B (C5): the interface copy in 11.2.0 double-rotates; the fix moves W exiting neutrons by 1.024–1.035.
  - The version comparison figure (`phase0/results/v114/analysis/version_{W,BPE}.png`).
  - The 11.2 photonuclear defects (P17).
- **Evidence:** register H17, X14, P17; neutron-grid-main note.
- **Recommendation:** one short appendix paragraph. Users on older Geant4 (the muon-collider release 2.9 shipped 11.2.0) need to know that the interface copy there has the direction bug and that the 11.2 GammaGeneralProcess drops photonuclear above 100 MeV. No figure.
- **Blocks:** appendix only.
- **Decision:** 2026-11-09, user: "material from 11.2 can be put in an appendix at most." Nothing from 11.2 in the main text. Working plan within that limit: the recommended single appendix paragraph (direction bug C5; GammaGeneralProcess dropping photonuclear above 100 MeV, P17; X14 remainder), no figure. Applied: `paper/CLAUDE.md` appendix line.

### D10. BIB-weighted W neutrons and photons: presentation (B2)
- **Question:** the W neutron and photon BIB-weighted values (1.049 ± 0.013, 1.039 ± 0.049) lean on the noisy W 1 MeV point. Options:
  - (a) quote them with their errors;
  - (b) also give the value without the 1 MeV point;
  - (c) footnote.
- **Evidence:** register B2; `compare_v114u.txt` (W 1 MeV rows).
- **Recommendation:** (a) + (c). Revisit after `wave2_ext` lands, because the FLUKA side of that point also gets more cycles.
- **Blocks:** section 7.
- **Decision:** 2026-11-09, (a) + (c) (user): quote the W values with their errors and footnote that they lean on the W 1 MeV point (exiting n 1.18 ± 0.10, γ 1.5 ± 0.4). No without-1-MeV value. **Revisit after `wave2_ext` is pooled** (the FLUKA side of that point gets more cycles).
  - 2026-11-09, pooled (synthesis session, for the user to confirm): W 1 MeV is still noisy, exiting n 1.1523 ± 0.0973, γ 1.4779 ± 0.3767, because the error is mostly the Geant4 side. BIB-weighted W n 1.054 ± 0.012, γ 1.030 ± 0.045. Nothing here argues for changing (a) + (c); footnote numbers become 1.15 ± 0.10 and 1.5 ± 0.4. Applied: register B2 note; `_conflicts.md` K13 untouched (it concerns `v114u` samples, not presentation).

### D11. Missing table and figures (work, not a decision; record priority)
- S13 settings step table (default → +NRESP71 → +capture fix → prompt scoring). Numbers exist (`results/v114/analysis/ratios.csv`, `v114m`, `v114p`); needs a script.
- BPE per-switch mechanism figure in prompt-tagged form (meeting-update note): needs data from prompt-tagged runs.
- Neutron-beam depth profiles (data exist per point).
- Appendix restyles (em-photonuclear-swap O5).
- **Recommendation:** the S13 table is required (it *is* section 5). The rest are optional or appendix.
- **Decision (priority):** 2026-11-09, user: "We can make it but its use in the paper will be decided later." S13 is to be made (a build task for a separate, non-paper session, from existing outputs). Whether and how the paper uses it (section 5 table, appendix, or not at all) is **open**, so section 5's form is not fixed. The other three were not prioritised; revisit once a draft exists.
  - 2026-11-09, user: "go ahead and make it", and "proceed with the BPE per-switch mechanism as well". Both made the same day in `paper/derived/` (`make_s13_bpe_switch.py`: read-only on extracted outputs, with guards against extraction/merging; nothing under `phase0/` written). Outputs: `s13_settings_steps.{csv,md}`, `bpe_switch_photons.{pdf,png}`. Rerun 2026-11-09 against the pooled reference (`--ref wave2+wave2_ext`, now the script default).

### D12. Memory-only numbers (keep, recover or drop)
Each needs a file, or it is dropped from the text:
- G7 cut sizes (~0.2% W, ~88% BPE transmitted, ~4×);
- the Mac-vs-cluster ~2%;
- the ~16% tab.lis parser inflation;
- n/p-only vs all-hadron 0.994 / 1.001;
- G8 photonuclear in neutron beams (0.0325 vs 16.9 per primary).

Recovery would be a read-only recomputation from existing outputs.
- **Recommendation:**
  - recover G7 and G8 (methods statements a referee may ask about);
  - drop the other three: they are history, and the paper doesn't need them.
- **Decision:** 2026-11-09, as recommended (user: "proceed like that"). G7 and G8 recovered the same day by a read-only recomputation from `v114p` outputs (`paper/derived/recover_g7_g8.py` → `g7_g8_recovered.{csv,txt}`); register G7, G8 now settled; the memory values differed and are superseded (`_conflicts.md` K25). The Mac-vs-cluster ~2%, the ~16% parser inflation and n/p-only vs all-hadron 0.994 / 1.001 are dropped from the text (they stay in the record).

### D13. Upstream reports (A2–A5) — user's call
- **Question:** report to Geant4?
  - NeutronHP inelastic W level-energy loss;
  - 11.4.2 photonuclear de-excitation (W GDR neutrons, ¹²C → 3α);
  - W electronuclear cross section below 25 MeV;
  - `G4NeutronHPCaptureXS` thermal H capture.

  The capture-isotope defect is already #2782: cite it, don't report it.
- **Recommendation:** not before the paper's numbers are final. The paper states them as observations, with no "regression" claim.
- **Blocks:** nothing in the draft.
- **Decision (user, 2026-11-17):** "We don't report G4 issues upstream in the paper." The appendix states the Geant4 issues as observations; it makes no upstream report and claims none. The capture-isotope defect is cited as Bugzilla #2782 / PR #119.

### D14. Elastic residuals (K26, K27, K28; findings note `w-elastic`, 2026-11-14)
- **Question:** adopt the later claims of `2026-11-14_w-elastic.md`?
  - K26: BPE 100 MeV residual size from `v114p` (protons 1.0582 ± 0.0069, photons 1.0287 ± 0.0166), replacing the `v114` "+7% / +8%".
  - K27: W exiting-neutron excess (X9) attributed [M] to Geant4's ≥19.5 MeV neutron elastic.
  - K28: BPE 50 MeV energy deposited 0.9575 attributed [M] to the same n-p elastic.
- **Evidence:** `phase0/W_ELASTIC.md` §2–6; `phase0/results/{eloff,wthin,pbthin,eloff_bpe}/`; `phase0/results/v114p/compare_v114u.txt`.
- **Decision (2026-11-14, user):** "Resolve using the later claims, make sure things are consistent with proper provenance." Applied: register X2, X9 updated, X15 added, N3 pointer; H25, H26 hold the replaced claims; K26–K28 marked resolved.
- **Also recorded (user, 2026-11-14):**
  - R4 is closed as an attributed residual, not tuned. The shipped configuration stays the baseline; a FLUKA elastic path in the interface would close it.
  - Whether the correctness experiments (²⁰⁸Pb data comparison, X9 (c); n-p data, X10) are mentioned in the paper is the user's call. The user has their own vision for the residuals wording.
- **Blocks:** section 8 wording only.

### D15. The Geant4 FTFP_BERT_HP arm becomes a swap-ready baseline (2026-11-16)
- **Question (paper-outline session):** should the paper show an "out-of-the-box" interface arm (the shipped `G4_HP_CernFLUKAHadronInelastic_PhysicsList`), and what should the Geant4 arm be?
- **Decision (user, 2026-11-16):**
  - No out-of-the-box interface arm: Geant4 is a toolkit, so no configuration is meaningfully "Geant4 out of the box".
  - The Geant4 arm in **all** figures and tables becomes a baseline: stock FTFP_BERT_HP with Geant4 photonuclear, with the comparison conventions and Geant4-side settings matched to the unified arm (prompt scoring, NRESP71, PR #119 capture fix). Baseline → unified then changes only what the interface replaces.
  - Applies to W and BPE, neutron and photon beams.
- **Status:** data landed 2026-11-17 (config `native_v114p`; campaigns `v114b` OSPool 43093183, `photonuc_v114b` 43093184). All three validations passed. Findings: `notes/2026-11-17_baseline-arm.md` (manifest row 18). Brief: `paper/BASELINE_ARM_HANDOFF.md`.
- **When the findings note arrives:** update register M12, N7, B3, P15 (its "no native photon grid is needed" is superseded), P16. Replace `v114n` / `native_v114u` in `paper/CLAUDE.md` with the new campaigns. **Done 2026-11-17** (register rows rewritten; old values H28; `paper/CLAUDE.md` already lists the new campaigns).
- **Affects:**
  - section 2 (the Geant4 arm is defined as the swap's control);
  - section 4 (NRESP71 and the capture fix become "Geant4 settings applied to every arm");
  - S13's role (D11);
  - every figure with the orange arm.

### D16. FLUKA photonuclear in the unified configuration for every beam (2026-11-16)
- **Question (user, during the baseline-arm session):** was there a principled reason to keep Geant4 photonuclear in the neutron-beam unified arm while the photon beams use FLUKA photonuclear through the interface?
- **Finding:** none on record. The only argument was register G8 (photonuclear ≤0.07% of exiting neutrons in neutron beams), which says the choice barely matters, not that it should be Geant4. The split looked like a gap between sessions, not a decision.
- **Decision (user, 2026-11-16):** "go with B, and rerun the FLUKA reference too." The unified configuration uses FLUKA photonuclear (`G4FLUKA_PHOTONUC=fluka`) for **every** beam. User's reason: a real BIB run will have both FLUKA hadronics and FLUKA photonuclear on. The FLUKA neutron reference is rerun with the MAIA photonuclear cards in all materials.
- **Done (2026-11-17):**
  - Unified `v114f` / `allhad_c0h0_v114f` (OSPool 43097600) and FLUKA `flukapn_ref` / `fluka_pn` (43097601).
  - Validated against `v114p` / `wave2+wave2_ext`: no change beyond statistics (unified 75 pairs, none beyond 3σ, rms pull 0.99; FLUKA 74 pairs, none beyond 3σ, rms 1.14). Only coherent shift: FLUKA W exiting photons at 500/1000 MeV −1.7/−1.9%, as W photonuclear is newly on in FLUKA.
  - `phase0/paper_figures.py` switched (commit `ad9832c`); all neutron-beam figures regenerated; old ones in `phase0/results/paper/archive_v114p_wave2_2026-11-17/`.
  - Findings: `notes/2026-11-17_baseline-arm.md` (claims A1–A6).
- **Amends:** D2. The interface replaces hadron inelastic (all hadrons) and γ photonuclear for every beam; hadron elastic, NeutronHP <20 MeV, EM and electronuclear stay Geant4.
- **Register rows to update (paper session):** M6, G8 (now history), M12, N1–N3, N5, N7, B2, B3, P15, P16, and the D10 footnote numbers (W 1 MeV exiting n 0.9933 ± 0.0438, γ 1.1204 ± 0.2138). The full list is in the findings note's "Open questions". **Done 2026-11-17** (also M9, G9, N6, S13, B4 and the on-arm numbers in X1, X2, X8, X9, X15; old values H27, H29; conflict log K29).
- **BIB-weighted W values moved within statistics:**
  - unified W neutrons 1.054 → 1.027 ± 0.007, photons 1.030 → 0.977 ± 0.030;
  - the move is an outlier seed at W 1 MeV in the old `v114p` (findings A6), not photonuclear;
  - D10's footnote still applies.
- **S13 rerun (user, 2026-11-17):** `paper/derived/make_s13_bpe_switch.py` now defaults to `flukapn_ref` / `fluka_pn` and has a step S3 (+ FLUKA photonuclear, `v114f` / `allhad_c0h0_v114f`) = unified configuration. S2 (`v114p`, prompt scoring) is no longer the unified configuration. S2 → S3 is within statistics everywhere (e.g. BPE photons 0.9941 → 1.0045 at 50 MeV, 1.0351 → 1.0250 at 100 MeV, `s13_settings_steps.md`). `s13_settings_steps.{csv,md}` and `bpe_switch_photons.{pdf,png}` regenerated; register S13 needs the new values (paper session).
- **Also 2026-11-17:** `phase0/results/paper/bib_folded.{pdf,png}` regenerated (manifest flag F resolved); EM depth-profile layout fixed (no "0" label on the BPE energy axis; tighter legend gap for one-material figures), all 18 EM figure variants regenerated.
- **FLUKA W photon shift in the paper (user, 2026-11-17):** option 2, "a brief mention but I won't go overkill on highlighting it". One methods sentence (section 2/3, FLUKA reference): photonuclear is enabled in all materials, as in the MAIA BIB deck. A PHOTONUC card without a material range reaches only material 3 (hydrogen): FLUKA 4-5.2 manual, `fluka4-5.2/doc/FLUKA_Manual.txt` lines 16539 (default: no photonuclear), 16552 (WHAT(4) default 3), 16561 (WHAT(5) default WHAT(4)); DEFAULTS PRECISIOn activates muon photonuclear only (around line 8460). Optionally a clause: leaving it out changes W exiting photons by about 2% at ≥500 MeV and nothing else beyond statistics (`phase0/results/v114f/compare_pnfluka.txt` section B: 0.9833 ± 0.0067, 0.9809 ± 0.0065). No mechanism stated, no result claim, no rerun. Not a residual and not in section 8.

### D17. Novelty wording for section 1 (literature note 2026-11-13, §5.4 "D-new")
- **Question:** how to word the novelty claim, given one prior Geant4 + interface vs standalone FLUKA transport result (a preliminary ~600-event 20 GeV p on Pb neutron-fluence plot, judged by eye; H3, H4, H13) and an interaction-level "binwise identical" check (H13 slide 5)?
- **Options:** (a) unqualified "first comparison": not supported; (b) "first systematic, quantitative comparison … in thick-target transport", citing H13, H4, H1; (c) narrower "first published … below 1 GeV for W/BPE".
- **Decision (user, 2026-11-17):** (b), the addendum wording (literature note §7), with no photonuclear clause in the novelty sentence. Applied: register I3; context-citation rows I4–I10 (literature note §5.2); L7 citations (§5.3).
- **Still to check before submission:** H8 and H9 full texts, only if their content is cited. H7 verified 2026-11-17: JINST 16 (2021) P11009.
- **Blocks:** nothing.

### D18. Memory-only and stale numbers after the arm switch (2026-11-17)
- **Decision (user, 2026-11-17):**
  - **B3 (baseline-arm note):** drop its `v114p` comparison numbers (from memory, no file). The `v114f` validation (register M12) covers it.
  - **B6:** recompute read-only. Done: `paper/derived/recompute_n4_b6.py` → `n4_b6_recomputed.{txt,csv}`: 16 pairs, none beyond 2σ, rms pull 0.86 (register P15).
  - **N4:** recompute the W photon band ratios read-only on the paper arms (`v114f` vs `flukapn_ref`). Done, same script; its check pair reproduces `wphotsrc/analysis.txt` exactly. Register N4 updated, old values H30.
- **Open question for the user (K30):** some N4 bands moved by more than their old errors (W 50 MeV 0.5–1 MeV 1.005 → 0.852; 200 MeV 0.5–1 MeV 0.937 → 0.997), so X4's "the fold reproduces 1–2 MeV within 1.3σ, 2–4 MeV within 1σ" was made against superseded values. Options: (a) state the mechanism only (the capture cascade makes the 1–2 MeV dip and 2–4 MeV excess) and drop the σ closure; (b) ask for the fold comparison to be redone against the recomputed N4 (a `phase0` analysis step, outside a paper session).
- **Decision (user, 2026-11-17):** (a), mechanism only. Register X4 updated; K30 resolved.
- **Blocks:** X4 wording in section 8 only.

### D19. Paper structure: one spine, no standalone residuals section (2026-11-17)
- **Question (user):** is a separate section listing every residual sensible? Concern: the paper turning into "here's our result, now here's a million gaps and our attributions for them".
- **Decision (user, 2026-11-17):** "This is the right direction." The paper is organised around one finding: the unified configuration reproduces FLUKA for the MDI materials, and every difference that remains comes from Geant4 physics the interface does not replace. The 2026-11-09 ten-section skeleton is replaced by a seven-section one (`paper/CLAUDE.md`):
  1. Introduction; 2. Setup (old sections 2 + 3); 3. Making the comparison like-for-like (old section 5, reframed); 4. Neutron beams; 5. Photon beams; 6. Differences from Geant4 physics outside the interface (replaces old section 8); 7. BIB-weighted summary, limitations, conclusions (old sections 7, 9, 10).
- **Section 6 intention:** explain differences by cause, not by observable, and give interface users a map of what they still inherit from Geant4. Three mechanisms (hadron elastic above 19.5 MeV; NeutronHP below 20 MeV in W; Geant4 EM), each with: what Geant4 does there, the test that isolates it, the observables it moves, and whether it shows in the BIB-weighted numbers. Not a verdict on which code is right; not a catalogue.
- **Triage of the register's section 8 rows:** X3 → section 2 (scoring convention); X1, X2, X4 (mechanism only, D18), X9, X15 → section 6 elastic / NeutronHP; X7, X11, X12 → section 6 EM; X5, X6, X8, X13 → one sentence, no subsections; X10 out of scope (L1); X14 → 11.2 appendix (D9). The W photon residuals study (`paper/W_PHOTON_RESIDUALS_HANDOFF.md`) is therefore optional for paper 1.
- **Writing style:** numbers in tables and figures, at most one or two per paragraph in the text; [M] causes stated plainly; open items listed once; no "residual / attribution" vocabulary.
- **Register:** IDs and sections are unchanged (the register is a lookup, ordered by the old skeleton). The mapping above says where each row lands.
- **Blocks:** nothing. Supersedes the D6 framing of "register section 8 as the residuals list" for structure only; the D6 wording decisions still apply.

## Drafting order (D19 skeleton, 2026-11-17)

1. **Sections 2 and 3** (setup; making the comparison like-for-like): register M*, G*, S*. Nearly all settled. S13 in section 3 if used (D11).
2. **Section 5** (photon beams): register P*. Cautious D3 wording for O1.
3. **Section 4** (neutron beams): register N*.
4. **Section 6** (differences from Geant4 physics outside the interface): register X* per the D19 triage.
5. **Section 7** (BIB-weighted summary, limitations, conclusions): register B*, L*.
6. **Section 1** last (register I*).

Every number in the draft carries its register ID in a comment, so it can be checked against the cited file.

<details><summary>Superseded drafting order (2026-11-09, ten-section skeleton)</summary>

1. **Section 2** (codes, configurations) and **section 3** (geometry, scoring): register M*, G*. Nearly all settled.
2. **Section 6** (photon beams): register P*. Independent of the FLUKA reference update. Use the cautious D3 wording.
3. **Section 5** (settings): needs the S13 table.
4. **Sections 4, 7, 8** (neutron results, BIB-weighted summary, residuals): unblocked 2026-11-09 (reference pooled, register updated).
5. **Sections 1, 9, 10** last.

Every number in the draft carries its register ID in a comment, so it can be checked against the cited file.

</details>
