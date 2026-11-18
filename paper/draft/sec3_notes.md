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
