# Handoff: drafting one section of paper 1

Brief for a drafting session (one section per chat). Written 2026-11-17 by the coordinating paper session. Start a new chat with: "Draft section N of paper 1 from `paper/DRAFTING_HANDOFF.md`."

## Read first, in this order

1. `paper/CLAUDE.md`: scope, the D19 skeleton, the writing style, the drafting workflow and the voice lessons. It loads automatically when working in `paper/`; read it anyway.
2. `paper/style/voice_sample_2024_proceedings.tex`: the user's own writing. Match it.
3. `paper/draft/sec2_setup.tex`: the finished section 2, reviewed and edited by the user. It is the best example of the target voice and of the comment conventions (register IDs as `% N1`, `% TODO(register): …`).
4. `paper/DECISIONS.md`: at least D3, D6, D8 (amended), D10, D11, D13, D15–D19.
5. The register rows for your section (table below) in `paper/notes/_claims_register.md`. Take numbers only from there or from the files it cites. Superseded values (section H) are never drafted as results.

## Rules for drafting sessions

- **Write only your own section file**, `paper/draft/sec<N>_<name>.tex`. Commit it after each round with the user (branch `phase0`; message `paper draft: section N …`).
- **Don't edit** `paper/notes/_claims_register.md`, `_conflicts.md`, `DECISIONS.md`, `paper/CLAUDE.md` or `paper/draft/references.bib` directly: several sessions share one working tree. Put proposed changes (new register rows, corrections, decisions the user made, new BibTeX entries with their sources) in **`paper/draft/sec<N>_notes.md`**, and commit it with the section. The coordinating session or the user applies them.
- **Paper-session rules still hold:** no runs and no edits under `phase0/`, `src/`, `g4fluka.cc`. A number the register doesn't have becomes `% TODO(register): …` plus a line in your notes file, never prose. The user can approve a read-only check (the `paper/derived/` precedent); ask first.
- **Voice:** start each paragraph from the user's style; draft, show the user, and carry their edits forward. The user keeps the LaTeX document in Overleaf; the repo file mirrors it. When the user pastes their version, it supersedes the file (fix only typos, and say which).
- **Terms:** "the Geant4+FLUKA configuration" (never "unified" or "FLUKA-matched" in the text; "unified" stays the internal name in the register); "the Geant4 baseline"; "BIB-weighted ratio". Units through the preamble macros (`paper/draft/macros.tex`; they end in `\xspace`, so no `\,` after them).
- **Labels already used:** `sec:simulation`, `sec:geometry`, `sec:g4fluka`, `sec:baseline`, `sec:scoring`. Section 3 is referenced as `sec:likeforlike`. Name new labels `sec:<short>`, `fig:<short>`, `tab:<short>`.
- **Figures:** drafts are in `phase0/results/paper/` (made by `phase0/paper_figures.py`, `paper_figures_em.py`; all regenerated 2026-11-17 for the current arms). Convention in `paper/CLAUDE.md`. A missing figure is a notes-file item, not something to make.

## Section map

| § | Title (D19) | Register rows | Open for this section |
|---|---|---|---|
| 1 | Introduction | I1–I10; parked notes in `paper/draft/sec1_intro.tex` | Must define the BIB and "in-time" (−5 to 15 ns), and give the user's motivation for using FLUKA hadronic *and* photonuclear physics together (parked). Novelty sentence: I3 wording (D17). MAIA's Geant4: "Geant4 11.4, as MAIA uses", patch level unchecked (D7). Celeritas framed for paper 2, no paper-2 results. H8 (MAIA) and H9 (Quintieri) cited only as references unless their full texts are read. |
| 3 | Making the comparison like-for-like | M7 (+K22), G8 (D16 option 2 sentence), G5, G6, S1–S14, M10, M11, M13, M16 | Framed as "what you must match", not "settings that close gaps". The capture defect: cite Bugzilla #2782 and PR #119; no upstream report is made or claimed (D13). S13 step table: user's call whether it goes in (D11). M16: state that the BPE thermal-scattering treatment is **not** matched (user, option 1a). S12 (the stock 1.00 W energy deposit was a cancellation) is a good illustration. |
| 4 | Neutron beams | N1–N7; B-rows only for pointers | Figures: `ratios_vs_energy`, `spectra_{neutron,photon,proton}` (+ `_native`). No neutron-beam depth-profile figure exists (skeleton lists it): notes-file item. Each visible difference gets one sentence pointing to section 6. Baseline numbers are context only (interface-only scope). |
| 5 | Photon beams | P1–P16, L6 | Photonuclear through the interface: the user is confirming support with the authors; write cautiously (D3). P5 (why 15 MeV is the exception) is unverified: use the D6 fallback wording; `paper/GDR_15MEV_HANDOFF.md` was never run. EM figures: `em_photonuclear_swap`, `em_depth_profile`, `em_neutron_leakage` (layouts `_W`, `_BPE`, `_native`). |
| 6 | Differences from Geant4 physics outside the interface | X1, X2, X4, X7, X9, X11, X12, X15 (+ one sentence for X5, X6, X8, X13) | D19 triage and the four-part structure per subsection. X4 is mechanism only (D18). Whether to mention the ²⁰⁸Pb data comparison (X9 c) is the user's call. Not a verdict on which code is right. |
| 7 | BIB-weighted summary, limitations, conclusions | B1–B4, L1–L8 | D10: quote W values with errors plus the footnote on the W 1 MeV point (0.9933 ± 0.0438 n, 1.1204 ± 0.2138 γ). Hand-off to paper 2 without its results. |
| App. | Geant4 observations; 11.2 | A1–A6; H17, X14 | Observations only, no upstream reports (D13). 11.2: one paragraph at most, no figure (D9). |

Section 2 is done (`paper/draft/sec2_setup.tex`); its one open item is the photon-beam statistics sentence (`TODO(user)`, numbers in register G9).

## Report back

At the end of the session: the section file and `sec<N>_notes.md` committed, and a short summary for the user of what was decided and what the coordinating session needs to apply.
