# Section 3 notes (drafting session 2026-11-18)

Companion to `paper/draft/sec3_likeforlike.tex`. Items for the user and for the coordinating session. Nothing here has been applied to the register, conflict log, decisions or bibliography.

## Status

- First draft of the whole section, 2026-11-18. Not yet reviewed by the user.
- Structure: intro; 3.1 conventions of the FLUKA reference (M7, G8); 3.2 radioactive decay and prompt scoring (G5, G6, S4, S12); 3.3 carbon break-up / NRESP71 (S2, S13); 3.4 capture-isotope selection (S7–S11, M10, M11); 3.5 thermal scattering in BPE, not matched (M16); 3.6 cumulative effect with a compact S13 table (D11 still the user's call).

## Open points for the user

1. **M7 numbers are from Geant4 11.2.0 only** (campaign `wave1`). D9 keeps 11.2 out of the main text, so 3.1 states the flag rule with no effect size. Options: (a) leave it without numbers; (b) quote the 11.2 numbers in the 11.2 appendix paragraph and point to it; (c) ask whether a flags-on/off test on 11.4.2 exists (none found in the register). Recommendation: (a), with (b) if the appendix paragraph has room.
2. **S13 table (D11).** Drafted as a compact table (W energy deposited at 0.1/10/200/1000 MeV; BPE exiting photons at 10/50/200/1000 MeV; BPE exiting neutrons at 10/200 MeV), columns S0–S3. The text of 3.3 and 3.6 leans on it; if it is cut, those paragraphs need one or two numbers instead.
3. **BPE per-switch figure** (`paper/derived/bpe_switch_photons.{pdf,png}`): left commented out. If used, it needs a restyle outside this session: the legend says "(unified)" (paper term is "Geant4+FLUKA"), and the purple and grey intermediate arms are outside the figure convention.
4. **M13 / S14** (shipped list + NRESP71 + photon evaporation matches W energy deposited with zero physics code; rejected because the cascade multiplicity is wrong). Not drafted. S14's multiplicity numbers (2.75 vs 5.90 γ per capture) are 11.2 photon evaporation, so they can't go in the main text (D9). Recommendation: leave out of section 3; at most a footnote with the M13 11.4.2 numbers (0.999 ± 0.003 / 1.007 ± 0.001 at 0.1 / 10 MeV) if a referee-proofing sentence on "why not photon evaporation" is wanted.
5. **G5 open part** (prompt tag verified for capture cascades only, not for spallation residuals at ≥50 MeV): not in the prose. Suggest listing it once in the section 7 limitations.
6. **The optional G8 clause** ("about 2% … at 500 MeV and above") is in the draft; cut it if it reads as more than the brief mention D16 asked for.
7. **"At the time of writing, no released version contains a fix"** (M11) was checked on 2026-10-29 against v11.4.3. Re-check before submission.
8. **W prompt energy deposited at 200/1000 MeV** (0.9855, 0.9918) appears in the table without comment; it belongs to section 6 (X8). A one-line pointer could be added.

## Proposed register changes (coordinating session)

- **S13:** note that section 3 uses a subset of the 2026-11-17 table (rows listed in item 2 above) and the column headings "Interface, Geant4 defaults / + NRESP71, capture fix / + prompt scoring / + FLUKA photonuclear".
- **S4:** the register wording "the decay share agrees" is ambiguous; the source (`BPE_SHARED_EXCESS.md`, "Mismatch 2") says decay *adds* 13% / 32% (Geant4) and 11% / 33% (FLUKA) to the exiting photons at 50 / 200 MeV. Suggest rewording the row to match.
- **M7 / K22:** add a status note that the evidence is 11.2.0-only, so it can be stated in the main text as a rule but not with numbers (D9).

## Proposed bibliography entries (`references.bib`, coordinating session)

Placeholder keys used in the draft; sources still to be pinned:
- `TODO_nresp71`: the NRESP71 model / PTB NRESP7 code. Register open item 10: provenance is from memory; needs a citable reference.
- `TODO_bugzilla2782`: Geant4 Bugzilla problem report #2782, bugzilla-geant4.kek.jp, read 2026-10-29 (register M11).
- `TODO_pr119`: Geant4/geant4 GitHub pull request #119 (register M10, M11).

## Labels introduced

`sec:conventions`, `sec:prompt`, `sec:nresp71`, `sec:capture`, `sec:thermal`, `sec:steps`, `tab:steps`; commented-out `fig:bpe_switch`. Placeholder reference to `sec:app_g4obs` (appendix, not drafted).

## Decisions made in this session

- **Section title (user, 2026-11-18):** "Harmonization of simulation settings" replaces "Making the comparison like-for-like" (too AI-sounding). The label `sec:likeforlike` is kept so section 2's reference still works. Coordinating session: update the D19 skeleton title in `paper/CLAUDE.md`, `DECISIONS.md` and `DRAFTING_HANDOFF.md`.

## Claim audit (2026-11-19, at the user's request)

Every factual sentence checked against the register and the files it cites. Corrections made in the draft:
- 0.0875 MeV/primary decay energy (G6) is **stock** Geant4; the paper's arms carry the capture fix, so the text now quotes 0.0640.
- "Switching decay off would also match the reference for most observables" had no source; replaced by "is not equivalent" (S12).
- "Reported independently" implied we reported #2782; now "had already been reported" (D13, M11).
- PR #119 copy "differs only in naming": M10 also lists a type tag (no effect) and a provenance comment; wording now includes the type declaration.
- Thermal scattering: G4NDL provides the scattering law, not the material (the `TS_H_of_Polyethylene` material is Geant4's); sentence corrected (M16, M5).
- "Capture correction matters only in tungsten": BPE is untested (`CAPTURE_ISOTOPE_BUG.md:151`); now "expected to be negligible in BPE".
- "Each of them changes the observables beyond statistics": the flag effect is measured on 11.2.0 only (M7); now "most of them".
- "Where the capture cross sections of the stable isotopes differ widely": not in the register; removed.
- "Agrees with FLUKA at 0.1 MeV" for S0 W Edep (1.0123 ± 0.0021, ~6σ): now "lies close to".

Verified read-only from files this session (no runs; proposed as register evidence):
- Shipped example list enables both interface flags: `G4_HP_CernFLUKAHadronInelastic_PhysicsList.cc` lines 101–102 and `FLUKAHadronInelasticPhysicsConstructor.cc` lines 203–204 (Geant4 11.4.2 cvmfs install, `examples/extended/hadronic/FlukaCern/FlukaInterface/source/fluka_G4_physics_list/`). Proposed addition to M13 or L7.
- Stock FTFP_BERT_HP registers radioactive decay with a 1 y threshold, without our code: `v114b` BPE 200 MeV s01 `g4.log` lines 257–271; no radioactive-decay code in `g4fluka.cc` or `src/PhysicsListFluka.cc`. Proposed addition to S4/G6.
- The ¹⁸³ᵐW/¹⁸⁵ᵐW isomers come from Geant4's capture cascade and must stay prompt: `W_DECAY_EDEP.md` lines 14, 78, 100, 106, 173 (supports G5).

Still not fully backed (need a decision or a check):
- **S2 data and source reading** (LR=23 break-up flags in G4NDL 4.7.1 natural carbon, (n,α) with no final state, `G4ParticleHPInelasticCompFS` ignoring LR): the effect is [M], but the register says the reading "has no saved listing". A read-only grep of the G4NDL file and the Geant4 source would make it durable. Needs the user's OK.
- **MAIA citation for the PHOTONUC cards:** removed from the sentence. The cards come from the MAIA BIB deck (`fluka_reference/scripts/run_case.sh` lines 22–25); whether Bell et al. publish them is unchecked. Either find a citable source for the deck or leave the sentence uncited.
- NRESP71 citation (open item 10), #2782 / PR #119 bib entries, and the M11 "no released version" re-check before submission: unchanged from above.

## NRESP71 source check (2026-11-19, user-approved; read-only)

Done at the user's request. Files: G4NDL 4.7.1 on cvmfs (decompressed copies only in the session scratchpad); Geant4 11.4.2 headers from the LCG install; three `.cc` files fetched from the public GitHub tag `v11.4.2` (`G4ParticleHPInelasticCompFS.cc`, `G4ParticleHPManager.cc`, `G4ParticleHPMessenger.cc`). Proposed as the saved evidence for register S2, replacing "no saved listing".

| Claim in S2 / the draft | Result | Evidence |
|---|---|---|
| natC (n,n') levels from 7.65 MeV and the continuum carry LR=23 | **confirmed** | `Inelastic/F01/6_nat_Carbon.z`: MT 52–62 (Q −7.653 … −18.08 MeV) and MT 91 (Q −7.275 MeV) LR=23; MT 4 and MT 51 (Q −4.439 MeV) LR=0 |
| (n,α) to ⁹Be has a cross section but no final state | **confirmed** | `Inelastic/F27/6_nat_Carbon.z`: MT 107 (Q −5.702 MeV), MF3 section only |
| photon data cover only the 4.439 MeV line | **confirmed** | MF12/MF14 sections in F01 exist only for MT 51 |
| by default `G4ParticleHPInelasticCompFS` ignores LR and emits γ from `Inelastic/Gammas` | **confirmed** | `G4ParticleHPInelasticCompFS.cc`: LR read at line 187, used only inside `use_nresp71_model` (lines 793, 836), which is called only if `GetUseNRESP71Model()` and E < 20 MeV and Z = 6 (lines 325–329); level tables from `Inelastic/Gammas/` (line 133); `z6.a12` and `z4.a9` exist in G4NDL 4.7.1 |
| NRESP71 off by default | **confirmed** | `G4ParticleHPManager.hh` line 250, `USE_NRESP71_MODEL{false}` |
| the command works only after `/run/initialize` ("post-init only") | **not confirmed as stated** | the messenger accepts PreInit and Idle (`G4ParticleHPMessenger.cc` line 97). Our script issues it post-init (`run_g4_job.sh` line 176) and checks the log (line 232); both paper arms show `Use NRESP71Model 1` (`v114f`, `v114b` BPE 200 MeV s01 `g4.log`). Pre-init failure in our application (`W_DECAY_EDEP_HANDOFF.md` line 150) may be real, e.g. if the messenger doesn't exist yet, but it isn't documented. Removed from the draft |

NRESP71 citation lead: the source credits A. R. Garcia (CIEMAT) for the implementation (lines 791, 834), with no reference. The "PTB NRESP7" provenance is still from memory only.

## Decision (user, 2026-11-19): PHOTONUC sentence has no citation

The MAIA BIB FLUKA inputs are not published, and Bell et al. don't describe the FLUKA setup in detail (the user is an author). The sentence stays uncited ("follows the FLUKA input of the MAIA BIB simulation"). Register G8 / M3: note that the deck is unpublished, so no citation is possible.

## Fix (2026-11-19)

An audit comment had been inserted mid-line in the section intro, which commented out "They fall into two groups: …" in the LaTeX. Moved to the end of the line; the rest of the file checked for the same problem (none).
