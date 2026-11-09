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

## Pending data change (read first)

**The FLUKA neutron-beam reference is being extended** (2026-11-09, campaign `wave2_ext`, OSPool cluster 42997494):
- 15 more cycles per BPE point and 5 more per W point (10 more at W 1000 MeV), same deck, new seeds;
- reason: the heavy-tailed photon fluence makes 5-cycle error estimates unreliable (`notes/_conflicts.md` section C).

When it lands, the synthesis session will:
1. check `wave2_ext` against `wave2`;
2. pool them as the reference;
3. regenerate `phase0/results/paper/` and `compare_v114u.txt`;
4. update the neutron-beam numbers in the register (N1–N7, B2, B3, X1–X9).

Until then, register neutron-beam ratios are provisional at the ~1–2% level (photons more). **Photon-beam numbers (section 6) are not affected**: their FLUKA reference is `photonuc`/`flukapn`. Decisions don't depend on this; drafting the neutron-beam results section should wait for it.

## Items

### D1. One paper or two? (U1)
- **Question:** is paper 1 the self-contained slab comparison (Geant4 + interface vs FLUKA, neutron and photon beams, BIB-weighted summary), with the nozzle hybrid, Celeritas and CPU timing as paper 2? Or is it one paper (Parts A + B, `phase0/PAPER_FRAMING.md`)?
- **Evidence:** `phase0/PAPER_SPLIT_ROADMAP.md` §1; `phase0/PAPER_FRAMING.md` (one paper, user 2026-10-27); register C2-* (paper-2 material, not started; Celeritas blocked on photonuclear).
- **Recommendation:** two papers. Everything finished is slab work, and paper 2's critical path is blocked on Celeritas photonuclear (C2-7). The skeleton in `paper/CLAUDE.md` assumes the split. If the user says one paper, add Part B sections after section 8 and keep the paper-2 register out until those sections exist.
- **Blocks:** everything (framing, introduction, conclusions).
- **Decision:**

### D2. Interface scope wording (K1)
- **Question:** adopt "the interface replaces hadron inelastic (all hadrons), and for photon beams also γ photonuclear; hadron elastic, NeutronHP <20 MeV, EM and electronuclear stay Geant4"?
- **Evidence:** register M6; `_conflicts.md` K1.
- **Recommendation:** yes. It is what the configurations do.
- **Blocks:** section 2.
- **Decision:**

### D3. Is the photon path a supported use of the interface? (O1) — **external**
- **Question:** the backend handles photons (kproj 7, `pphcho_`), but the shipped constructor registers hadrons only. Ask the FLUKA.CERN interface authors whether attaching `FLUKAInelasticScatteringXS` + `FLUKANuclearInelasticModel` to γ `photonNuclear` is supported, why the constructors leave it out, and whether there are caveats (energy range, threads).
- **Evidence:** register M9, L7; em-photonuclear-swap note O1 (has the question as framed); `g4fluka.cc` 94–118; `FlukaInterface_v114/.../fluka_interface.cc` 305–314.
- **Recommendation:** the user asks their contact. Draft section 6 now with the cautious wording: "we attach the interface's photonuclear cross section and model to the photon, a path the backend provides but the shipped physics constructor does not register". Upgrade the wording if the answer is "supported".
- **Blocks:** final wording of sections 2 and 6 only.
- **Decision / action:**

### D4. Photon-beam energy-deposit numbers (K2)
- **Question:** quote photon-beam energy deposited from the swap campaign `pnfluka_v114p` (W 0.9973–0.9991, BPE 0.9804–0.9904), with e⁻ beams from `photonuc_v114p` as supporting?
- **Evidence:** register P9; `_conflicts.md` K2.
- **Recommendation:** yes. Every photon-beam number should come from the paper configuration.
- **Blocks:** section 6.
- **Decision:**

### D5. Interface ≥20 MeV photon production statement (K5)
- **Question:** replace "1.00 ± 0.003 of FLUKA's in every band" with "0.994–1.014 at 50–200 MeV and 0.973–1.001 at 1000 MeV; reweighting it moves exiting photons by ≤0.3%"?
- **Evidence:** register X4; `phase0/results/wphotsrc/analysis.txt` row `had>=20`; `_conflicts.md` K5.
- **Recommendation:** yes. Also decide whether to correct the three `phase0` write-ups that carry the overstatement (`W_PHOTON_SPECTRUM.md`, roadmap R6, `PAPER_FRAMING.md`) and memory note `w-photon-spectrum-capture-cascade`. Recommended: add a dated correction line to each, as was done for `W_DECAY_EDEP.md` on 2026-11-09.
- **Blocks:** section 8 (W photon spectrum paragraph).
- **Decision:**

### D6. Residuals list (K3, K4)
- **Question:** adopt register section 8 (X1–X14) as the residuals list, including the photon-beam EM residuals and the open parts of the W photon-spectrum attribution? Adopt the refined W photonuclear wording ("except at 15 MeV, where the lower GDR cross section carries about half")?
- **Evidence:** register section 8, P5; `_conflicts.md` K3, K4.
- **Recommendation:** yes to both. Decide whether X14 (the 11.2 → 11.4.2 remainder) goes in only if D9 keeps the 11.2 appendix.
- **Blocks:** sections 6 and 8.
- **Decision:**

### D7. MAIA Geant4 version (K9) — **external (small)**
- **Question:** MAIA's banner says `geant4-11-04` with no patch suffix (probably 11.4.0). Check with `geant4-config --version` inside `mucoll-sim-ubuntu24:v3.1` after `source /opt/setup_mucoll.sh`. That is a read-only container run, the user's call. Or simply write "Geant4 11.4, as MAIA uses".
- **Evidence:** register I1; maia-g4-version note.
- **Recommendation:** write "11.4" now, and check the patch level before submission. 11.4.0 vs 11.4.2 should not matter for the physics used (the capture-model switch is an 11.4.0 change), but that is untested.
- **Blocks:** one sentence in sections 1/2.
- **Decision:**

### D8. Terminology (K12)
- **Question:** the user said on 2026-10-27 (meeting-update note) that they prefer "BIB-weighted" to "folded ratio" and don't want "FLUKA-matched". Confirm, and decide the name of the configuration ("unified configuration"?).
- **Evidence:** meeting-update note, Methods; `_conflicts.md` K12.
- **Recommendation:** "BIB-weighted ratio"; "the unified configuration" in the text (defined once in section 2). Update `paper/CLAUDE.md` wording after the decision.
- **Blocks:** section 7 title and every mention.
- **Decision:**

### D9. Geant4 11.2 content (H17, X14)
- **Question:** does any 11.2 material go in?
  - The direction-bug A/B (C5): the interface copy in 11.2.0 double-rotates; the fix moves W exiting neutrons by 1.024–1.035.
  - The version comparison figure (`phase0/results/v114/analysis/version_{W,BPE}.png`).
  - The 11.2 photonuclear defects (P17).
- **Evidence:** register H17, X14, P17; neutron-grid-main note.
- **Recommendation:** one short appendix paragraph. Users on older Geant4 (the muon-collider release 2.9 shipped 11.2.0) need to know that the interface copy there has the direction bug and that the 11.2 GammaGeneralProcess drops photonuclear above 100 MeV. No figure.
- **Blocks:** appendix only.
- **Decision:**

### D10. BIB-weighted W neutrons and photons: presentation (B2)
- **Question:** the W neutron and photon BIB-weighted values (1.049 ± 0.013, 1.039 ± 0.049) lean on the noisy W 1 MeV point. Options:
  - (a) quote them with their errors;
  - (b) also give the value without the 1 MeV point;
  - (c) footnote.
- **Evidence:** register B2; `compare_v114u.txt` (W 1 MeV rows).
- **Recommendation:** (a) + (c). Revisit after `wave2_ext` lands, because the FLUKA side of that point also gets more cycles.
- **Blocks:** section 7.
- **Decision:**

### D11. Missing table and figures (work, not a decision; record priority)
- S13 settings step table (default → +NRESP71 → +capture fix → prompt scoring). Numbers exist (`results/v114/analysis/ratios.csv`, `v114m`, `v114p`); needs a script.
- BPE per-switch mechanism figure in prompt-tagged form (meeting-update note): needs data from prompt-tagged runs.
- Neutron-beam depth profiles (data exist per point).
- Appendix restyles (em-photonuclear-swap O5).
- **Recommendation:** the S13 table is required (it *is* section 5). The rest are optional or appendix.
- **Decision (priority):**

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
- **Decision:**

### D13. Upstream reports (A2–A5) — user's call
- **Question:** report to Geant4?
  - NeutronHP inelastic W level-energy loss;
  - 11.4.2 photonuclear de-excitation (W GDR neutrons, ¹²C → 3α);
  - W electronuclear cross section below 25 MeV;
  - `G4NeutronHPCaptureXS` thermal H capture.

  The capture-isotope defect is already #2782: cite it, don't report it.
- **Recommendation:** not before the paper's numbers are final. The paper states them as observations, with no "regression" claim.
- **Blocks:** nothing in the draft.
- **Decision:**

## Drafting order once D1–D8 are answered

1. **Section 2** (codes, configurations) and **section 3** (geometry, scoring): register M*, G*. Nearly all settled.
2. **Section 6** (photon beams): register P*. Independent of the FLUKA reference update. Use the cautious D3 wording.
3. **Section 5** (settings): needs the S13 table.
4. **Sections 4, 7, 8** (neutron results, BIB-weighted summary, residuals): after `wave2_ext` is pooled and the register is updated.
5. **Sections 1, 9, 10** last.

Every number in the draft carries its register ID in a comment, so it can be checked against the cited file.
