# Paper workspace: standing instructions

These instructions apply to any session working on the paper: gathering findings, synthesising them, or drafting. Paths are relative to the `g4fluka/` repository root (`/scratch/jdervan/flukastudy/g4fluka`) unless written absolute.

## Phase and ground rules

- **Current phase (2026-11-06): findings gathered and synthesised** (`_claims_register.md`, `_conflicts.md`). No paper prose yet. Findings arrive as one file per source session in `paper/notes/` (see `paper/notes/_manifest.md`, `HANDOFF_REQUEST.md`, `HANDOFF_REQUEST_RECONSTRUCT.md`).
- **Paper sessions don't run, rerun or edit analysis code, job tooling or results.** That covers `phase0/*.py`, `*.sh`, `*.sub`, `src/`, `g4fluka.cc` and `phase0/results/`. If a claim needs a new number, log it as an open question for the user instead of computing it.
- Don't edit the study write-ups in `phase0/*.md` from a paper session. They are evidence. Disagreements with them go in the conflict log (below).

## Scope and framing (as of 2026-11-09)

**Framing status: two papers (user, 2026-11-09; `paper/DECISIONS.md` D1, resolves U1).**
- The split follows `phase0/PAPER_SPLIT_ROADMAP.md`: paper 1 is the slab comparison; paper 2 is the nozzle hybrid, Celeritas and CPU timing.
- `phase0/PAPER_FRAMING.md` still describes the earlier one-paper plan (Part A + Part B; user, 2026-10-27). It is superseded for framing but kept as evidence; don't edit it from a paper session.

**Paper 1 (the paper being gathered for):**
- **Question:** can a documented Geant4 11.4.2 + FLUKA.CERN interface configuration reproduce standalone FLUKA 4-5.2 for the particles and materials of the muon-collider nozzle (MDI shielding)? Where it can't, why not?
- **Geometry:** slabs, tungsten 50 cm and borated polyethylene (BPE) 10.5 cm.
- **Neutron beams:** 0.1, 1, 10, 50, 100, 200, 500, 1000 MeV.
- **Photon beams:** 15, 50, 200, 1000 MeV, with FLUKA photonuclear through the interface. Electron beams appear only as supporting material.
- **Figure of merit:** the BIB-weighted ratio (slab ratios weighted by the shape of the MAIA BIB_v9 neutron spectrum).
- **Terminology (user, 2026-11-09, D8):** write "BIB-weighted ratio", not "folded ratio"; "the Geant4+FLUKA configuration" in the paper text (user, 2026-11-17, amends D8: "unified" felt too official), defined once in section 2; the register, notes and decisions keep "unified" as the internal name; never "FLUKA-matched". File names such as `bib_folded.csv` stay as they are.
- **Arms compared:**
  - FLUKA;
  - the **unified** Geant4 + interface configuration;
  - Geant4 default (FTFP_BERT_HP), optionally, as context only.
  - **2026-11-16 (D15):** this Geant4 arm becomes the swap-ready **baseline** in all figures and tables: stock FTFP_BERT_HP and Geant4 photonuclear, with NRESP71, the PR #119 capture fix and prompt scoring. Baseline → unified then changes only what the interface replaces. Data landed 2026-11-17 (`notes/2026-11-17_baseline-arm.md`).
  - **2026-11-16 (D16):** the unified configuration uses FLUKA photonuclear through the interface for **every** beam, neutron beams included, and the FLUKA neutron reference has photonuclear in all materials. Validated against the previous arms (no change beyond statistics) and live in the figures since 2026-11-17.
- **Not claimed:**
  - agreement in the real MDI geometry;
  - validation against measured data;
  - which code is physically right.
- **Paper 2 (separate, not started):** the nozzle hybrid (FLUKA boundary source, nozzle in both codes), Celeritas, and CPU timing. CPU timing was moved there on 2026-10-28.
  - Paper-2 findings are **collected** (`paper/notes/`, marked paper 2 in the manifest) but **kept out of paper-1 synthesis and drafting**. Don't fold their claims into paper-1 sections.
  - Paper 1 may be framed with paper 2 in mind (for example the outlook, or choices that set it up), without stating paper-2 results.
- **Interface-only scope:** native Geant4 vs FLUKA differences are not investigated or explained. Native appears only as a figure arm.

**Paper-1 section skeleton (D19, user, 2026-11-17; replaces the 2026-11-09 ten-section skeleton). Headings and one-liners only; no prose yet.**

Spine: the unified configuration reproduces FLUKA for the MDI materials, and every difference that remains comes from Geant4 physics the interface does not replace. There is no standalone residuals section.

1. **Introduction**: the muon-collider BIB, FLUKA's role in MAIA, why move that work into Geant4 (Celeritas, framed for paper 2), what the FLUKA.CERN interface is, and prior work (register I1–I10; novelty wording I3).
2. **Setup**: codes, versions and data libraries; the unified configuration and the Geant4 baseline (what the interface replaces, M6); geometry, beams, scorers, the "prompt" definition, fluence vs current (e± quoted as current, X3), spectrum limits, statistics. The provenance table.
3. **Making the comparison like-for-like**: what has to match before comparing: matched FLUKA flags (M7), photonuclear cards on all materials (G8), prompt scoring (G5, G6), NRESP71 (S2), the capture-isotope fix with the Bugzilla #2782 / PR #119 citation (S7–S10). Framed as "what you must match", not "settings that close gaps". The S13 step table fits here in compact form (use still D11).
4. **Neutron beams**: ratios to FLUKA vs beam energy, exit spectra, depth profiles (N1–N7). A visible difference gets one sentence pointing to section 6.
5. **Photon beams**: EM agreement (P9–P12); FLUKA photonuclear through the interface removes the Geant4 photonuclear shortfall (P1–P3, P7, P8); the Geant4-photonuclear mechanism arm briefly (P4). O1: cautious wording (D3).
6. **Differences from Geant4 physics outside the interface**: three subsections, each with the same four parts: what Geant4 does there; the test that isolates it; which observables it moves and by how much; whether it shows in the BIB-weighted numbers.
   - hadron elastic above 19.5 MeV (CHIPS): W exiting neutrons, BPE protons, BPE 50 MeV energy deposited (X9, X2, X15);
   - neutron physics below 20 MeV in W (NeutronHP): the capture cascade and the photon-spectrum shape (X4, mechanism only), the dropped level energy (X1);
   - Geant4 EM: small shower-shape and BPE energy-deposit differences (X7, X11, X12).
   Small unattributed differences (X5, X6, X8, X13) get **one sentence**, no subsections. Not a verdict on which code is right (the ²⁰⁸Pb data comparison in X9 (c) is the user's call). About 2–3 pages, one or two figures (elastic on/off; possibly the capture-γ spectrum).
7. **BIB-weighted summary, limitations, conclusions**: the BIB-weighted table with its caveats (B1–B4); limitations (L1–L6); what the configuration supports; the hand-off to paper 2 (no paper-2 results).
- **Appendices:**
  - Geant4 observations (A1–A6): capture-isotope selection, NeutronHP inelastic W level energy, 11.4.2 photonuclear de-excitation (P5, P6), electronuclear cross section. Stated as observations; no upstream reports are made or claimed (D13);
  - supplementary per-point figures;
  - 11.2 version sensitivity: appendix at most, nothing from 11.2 in the main text (D9). Working plan: one paragraph, no figure (X14 goes here).

**Writing style (D19):** numbers live in tables and figures, and the text carries only the one or two each paragraph's argument needs; the register is a lookup, not a script. State [M] causes plainly; list open items once. No item-by-item "residual / attribution" vocabulary: write the physics.

**Drafting workflow (user, 2026-11-17):**
- Format: arXiv-targeted LaTeX first; reformat for a journal later.
- **Shared draft in the repo (user, 2026-11-17):** `paper/draft/sec<N>_<name>.tex` and `paper/draft/references.bib`, committed on every change. The user transfers text to their own Overleaf. Each file's header says which parts the user has reviewed; text the user edited is kept as the user wrote it (fix only typos, and say so). Sessions may write these files; they still don't touch `phase0/`.
- Voice: seed every section from the user's own writing, `paper/style/voice_sample_2024_proceedings.tex`. Long declarative sentences, topic-first paragraphs moving from context to specifics, exact numbers with `\si{}` units, acronyms defined at first use, semicolons for parallel facts, no hedging, a closing summary sentence per paragraph. American spelling. "We" only for the paper's own choices.
- **Voice lessons from the user's edits (2026-11-17, section 2):** no buzzwords ("meaningful" removed) and no rhetorical set-ups ("It is unified in two senses" removed); plain connectors ("Here,", "rather,"); explicit aims ("This paper aims to elucidate…"); terms spelled out ("muon collider machine-detector interface"); code, package, list and library names in `\texttt{}`; "dataset" as one word; "injects … into Geant4". The user's own motivation goes in the introduction, not in methods.
- Every number in a snippet carries its register ID in a LaTeX comment (`% N1`). Facts missing from the register become `% TODO(register): …`, never prose. Citation keys are placeholders (`\cite{fluka_ahdida2022}`) until the `.bib` exists.
- Order: section 2 first, reviewed by the user before section 3, so later sections start from the user's corrected voice.
- **Per-section drafting sessions (user, 2026-11-17):** one chat per section, started from `paper/DRAFTING_HANDOFF.md`. A drafting session writes only `paper/draft/sec<N>_<name>.tex` and `sec<N>_notes.md`; register, conflict-log, decision and bibliography changes go into the notes file for a coordinating session to apply (shared working tree).

## Rules for findings

1. **Every claim needs an evidence pointer:** a plot path, run ID (campaign name or OSPool cluster), script, config name, or commit (a commit message that states the result counts). A remembered result is not evidence.
   - A claim that only memory supports (a memory note, or a session's recollection) is marked `open` and labelled "from memory, no file found".
   - **Resolving a memory-only claim needs no new runs.** In order:
     1. Search the saved outputs (`results/**/*.csv`, `analysis.txt`); the number is often there unrounded.
     2. Search commit messages (`git log --grep`).
     3. Search the session transcripts under `~/.claude/projects/-scratch-jdervan-flukastudy/*.jsonl`. They identify the command and data that printed it, but a transcript isn't a durable pointer, so cite the data file or command instead.
     4. Only then ask the user whether to recompute it read-only from existing data, or drop it.
2. **Every claim has a status:**
   - `settled`: backed by the cited evidence and not overturned;
   - `superseded`: replaced by a later result; name what replaced it and when;
   - `open`: unverified, contested, or not yet measured.
3. **Conflicts are logged, never silently merged.** When two notes disagree, the later-dated claim wins *provisionally*. Record the conflict in `paper/notes/_conflicts.md`: both claims, both sources, both dates, and which one is provisionally used. The user resolves it. Don't rewrite either source note to make them agree.
4. **Numbers are copied exactly as they appear in their source, with that source cited.** No rounding, re-averaging or re-deriving. If a source gives a range, quote the range. If two sources give different numbers for the same quantity, that is a conflict (rule 3).
5. **Superseded conclusions stay in the record**, because they may matter for the narrative (for example the 11.2 capture model, `CaptureIsoSelectXS`, the old interface direction bug). They never appear in the draft as live findings. When drafting, cite only `settled` claims as results, and present `open` ones as open.
6. **Measured vs inferred.** Several write-ups (notably `phase0/EM_SHOWER.md`) tag attributions [M] measured, [I] inferred, [O] open. Keep the tag. Only [M] attributions are stated as causes in the draft.
7. **Dates are absolute** (YYYY-MM-DD), never "last week".

## Where things are

- **Findings notes:** `paper/notes/YYYY-MM-DD_<topic>.md`, one per source session. Index: `paper/notes/_manifest.md`.
- **Conflict log:** `paper/notes/_conflicts.md` (synthesis pass 2026-11-06). Section A needs user decisions.
- **Open decisions:** `paper/DECISIONS.md` (brief, recommendations, and the record of the user's answers).
- **Claim register:** `paper/notes/_claims_register.md` (paper 1, ordered by the skeleton; superseded items in its section H). Paper 2: `paper/notes/_claims_register_paper2.md`. A drafting session cites register IDs and takes numbers from there or from the cited files.
- **Main study write-ups:** `phase0/PAPER_SPLIT_ROADMAP.md`, `phase0/PAPER_FRAMING.md`, `phase0/W_DECAY_EDEP.md`, `phase0/BPE_SHARED_EXCESS.md`, `phase0/EM_SHOWER.md`, `phase0/W_PHOTON_SPECTRUM.md`, `phase0/CAPTURE_ISOTOPE_BUG.md`, `phase0/CELERITAS.md`.
- **Paper-session derived products:** `paper/derived/` (2026-11-09, user-approved exception to the no-analysis rule): `make_s13_bpe_switch.py` reads existing outputs only (guarded against writing under `phase0/`) and makes the S13 table and the BPE per-switch figure. Its default reference is `flukapn_ref` / `fluka_pn` since 2026-11-17 (D16), with a step S3 (+ FLUKA photonuclear, `v114f`) that ends the table at the unified configuration; the 2026-11-09 outputs (reference `wave2+wave2_ext`, no S3) are in git `4ffcdf0`. `recover_g7_g8.py` recomputes the G7/G8 methods numbers from `v114p` outputs (D12). `recompute_n4_b6.py` recomputes the N4 W photon band ratios on `v114f` / `flukapn_ref` and the B6 baseline-vs-mechanism photonuclear pulls (D18, 2026-11-17). `x8_edep_scale.py` prints the W absolute energy-deposit gap per primary (register X8).
- **Paper figure drafts:** `phase0/results/paper/`, made by `phase0/paper_figures.py` and `phase0/paper_figures_em.py`. These are drafts, all regenerated 2026-11-17 against the D15/D16 arms. The BIB summary in the paper is the table `bib_folded.csv`; `bib_folded{,_native}.{pdf,png}` are kept on hand only. EM figures come in three layouts: both materials, `_W`, `_BPE` (`--mats`), each also `_native`.
- **Figure convention:** FLUKA black, open diamond, dashed; unified blue `#2a78d6`, circle, solid; Geant4 baseline orange `#eb6834`, square, dotted; Geant4-photonuclear mechanism arm (photon beams) grey `#8c8b86`. No titles in figures. Campaign codes never appear in labels.
- **The paper's arms and campaigns (since 2026-11-17, D15 + D16):**
  - FLUKA neutron reference: campaign `flukapn_ref`, config `fluka_pn` (PHOTONUC cards on all materials; OSPool 43097601);
  - FLUKA photon reference: campaign `photonuc`, config `flukapn`;
  - unified, neutron beams: `v114f` / `allhad_c0h0_v114f` (FLUKA photonuclear; OSPool 43097600);
  - unified, photon beams with FLUKA photonuclear: `pnfluka_v114p` (same physics as `allhad_c0h0_v114f`);
  - unified, photon beams with Geant4 photonuclear (the mechanism arm): `photonuc_v114p`;
  - Geant4 baseline (FTFP_BERT_HP, D15): neutron beams `v114b`, photon beams `photonuc_v114b`, config `native_v114p`;
  - superseded, kept on disk: FLUKA `wave2` + `wave2_ext` / `fluka_none`, unified `v114p` / `allhad_c0h0_v114p`, stock `v114n` / `native_v114u`. Neutron-beam ratios: `phase0/results/v114b/compare_baseline.txt` section C (not `v114p/compare_v114u.txt`).
- **Frozen paper binary:** `phase0/binaries/g4fluka114u` (md5 14f3acd99cf4…).
