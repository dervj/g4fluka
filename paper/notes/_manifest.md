# Findings manifest

One row per expected findings file. Status: `pending` (not yet received), `received` (the session wrote its file), `reconstructed` (a fresh session rebuilt it from sources).

Route:
- `resume`: the original session's transcript exists under `~/.claude/projects/-scratch-jdervan-flukastudy/`, so paste `HANDOFF_REQUEST.md` into it.
- `reconstruct`: no transcript, so start a fresh session with `HANDOFF_REQUEST_RECONSTRUCT.md` and the listed sources.

Session IDs are the first 8 characters of the transcript file name. Dates are each session's first and last activity in its transcript. The filename date is when that session's work ended.

Built 2026-11-05 from the project write-ups, memory notes, git history (`git log` in `g4fluka/`) and the 12 transcripts present. Transcripts start on 2026-10-08. Earlier work is known only from memory notes and committed write-ups.

**Synthesis (2026-11-06):** all required rows received or reconstructed; row 13 (optional) skipped. Output: `_claims_register.md`, `_claims_register_paper2.md`, `_conflicts.md`.

## Paper 1: resumable sessions

| # | Topic | Source session | What it should cover | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 1 | neutron-grid-main | `77b64193` (2026-10-08 → 10-28) | The main study: phase-0 OSPool tooling; FLUKA reference provenance (Mac Flair exports → cluster `wave2 fluka_none`); scope decisions (slabs, energies, no 1–5 GeV); wave 1 flag matching (coalescence/heavy-fragment); wave 2 grid; 11.2 capture energetics; wave 3 photon evaporation; BIB_v9 spectrum and folding; 11.4.2 grid (`v114`); interface direction bug and `dirfix` A/B; `v114m`; the one-paper framing (`PAPER_FRAMING.md`, Parts A/B) | `2026-10-27_neutron-grid-main.md` | resume | received |
| 2 | photonuclear-g4 | `6ef0b123` (2026-10-21 → 10-23) | The photonuclear side study (`photonuc` campaign, FLUKA `flukapn` reference): 11.2 GammaGeneralProcess drops photonNuclear >100 MeV; W GDR cross section ~2×; FLUKA PHOTONUC only in hydrogen. Also the **Geant4 11.4.2 version pilot** (`g4v114`, `analyze_g4v114.py`), which memory attributes to this session | `2026-10-23_photonuclear-g4.md` | resume | received |
| 3 | bpe-photon-excess | `d6b0a564` (2026-10-27) | BPE shared photon excess: NRESP71 + radioactive-decay photons (`BPE_SHARED_EXCESS.md`, `v114m` BPE); the e± fluence 1/cosθ artefact and the e± current reruns (`results/elec_current/`); BPE 100 MeV CHIPS n-p elastic (`results/htest/`, LH₂) | `2026-10-27_bpe-photon-excess.md` | resume | received |
| 4 | w-prompt-edep | `9073d1e2` (2026-10-27 → 10-28) | W prompt energy-deposit gap (`W_DECAY_EDEP.md`): abundance-only capture isotope, decay-off isomer loss, decay-type prompt tagging, `CaptureIsoSelectXS` and the H-capture defect of `G4NeutronHPCaptureXS`, the unified configuration (`v114u_val`, `v114u`), W 1 MeV NeutronHP inelastic level-energy loss | `2026-10-28_w-prompt-edep.md` | resume | received |
| 5 | em-shower | `6297f7a0` (2026-10-28) | EM-shower study (`EM_SHOWER.md`, `photonuc_v114u`): EM agreement, W photonuclear neutrons 0.80–0.84 (11.4.2 de-excitation), BPE ¹²C → 3α, electronuclear, attenuation μ, thresholds, e± current reruns; the [M]/[I]/[O] tags | `2026-10-28_em-shower.md` | resume | received |
| 6 | paper-split-recipe | `05d10f7e` (2026-10-28 → 11-05) | Split roadmap; `paper_figures.py`; `v114u_ext` and `v114n`; feasibility of FLUKA photonuclear through the interface (`pnfluka_test`); the interface's shipped example list (zero-code path, `shipped_test`); capture-isotope write-up and `capsel`; the PR #119 port and rerun (`v114p`, `photonuc_v114p`, `compare_capfix.py`) | `2026-10-30_paper-split-recipe.md` | resume (this session can write it on request) | received |
| 7 | capture-isotope-crosscheck | `4f256741` (2026-10-29 → 10-30) | Independent verification of `CAPTURE_ISOTOPE_BUG.md`: transport tally, which physics lists are affected (QGSP_BERT_HP not), the 11.3.2 comparison, Bugzilla #2782 / PR #119 status | `2026-10-29_capture-isotope-crosscheck.md` | resume | received |
| 8 | w-photon-spectrum | `79ff8cde` (2026-11-03 → 11-04) | W exiting-photon spectrum shape = Geant4 capture cascade (`W_PHOTON_SPECTRUM.md`, `results/wphotsrc/`, roadmap R6); the FLUKA `captally3` tool | `2026-11-03_w-photon-spectrum.md` | resume | received |
| 9 | em-photonuclear-swap | `e087cbea` (2026-11-04) | EM section centred on FLUKA photonuclear through the interface; `pnfluka_v114p` (the paper's numbers); attribution of the W γ 50 MeV +6% (R7); `paper_figures_em.py`; decision not to rerun e⁻ or a native EM grid; BPE γ 200/1000 swap points | `2026-11-04_em-photonuclear-swap.md` | resume | received |

## Paper 1: literature (added 2026-11-13)

| # | Topic | Source session | What it should cover | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 16 | literature-prior-work | search session started from `paper/LITSEARCH_HANDOFF.md` (2026-11-13; no local transcript found); §7 addendum by `27aff143` (2026-11-13) | Prior work on Geant4 + FLUKA.CERN interface vs standalone FLUKA. Novelty verdict: the only prior transport-level result is one preliminary ~600-event 20 GeV p + Pb neutron-fluence spectrum (Hugo 2022; Donadón Servelle thesis 2024); interaction-level check "binwise identical"; calorimeter study = Geant4 with/without interface (EPJ WC 320, 00027). Public photonuclear-support statements (EPJ WC 320 §3, EPJ N 10, 20 §3.3). INSPIRE forward citations. Proposals: register I3, section 1 citations, L7/M9/O1/D3 updates, a new DECISIONS item | `2026-11-13_literature-prior-work.md` | n/a (literature) | received |

## Paper 1: residual closures (added 2026-11-14)

| # | Topic | Source session | What it should cover | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 17 | w-elastic | `eb81a711` (2026-11-13 → 11-14) | R4 closed: W exiting-neutron excess = Geant4 ≥19.5 MeV neutron elastic (CHIPS), shown by elastic-off A/B in both codes, a thin-W angular test, and a ²⁰⁸Pb 96 MeV data comparison (data between the codes); BPE 100 MeV residual and BPE 50 MeV Edep gap confirmed as CHIPS n-p elastic in the slab (`phase0/W_ELASTIC.md`) | `2026-11-14_w-elastic.md` | — | received |

## Paper 1: arms (added 2026-11-17)

| # | Topic | Source session | What it should cover | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 18 | baseline-arm | `2c166086` (2026-11-16 → 11-17) | D15 baseline arm (`v114b` / `photonuc_v114b`, `native_v114p`) with its three validations; the user decision of 2026-11-16 to put FLUKA photonuclear in the unified configuration for every beam (D16): new unified arm `v114f` / `allhad_c0h0_v114f` and FLUKA reference `flukapn_ref` / `fluka_pn`, validated against `v114p` / `wave2+wave2_ext` (`compare_pnfluka.py`); all neutron-beam figures regenerated | `2026-11-17_baseline-arm.md` | — | received |
| 19 | o2-photonuc-settings | paper session (2026-11-17), reading only | O2 closed: the interface hard-codes photonuclear code 1111 (all four mechanisms) for every FLUKA material; both FLUKA references store the MAIA `PHOTONUC 1.0` card as code 1111 in all media (W and BPE included). Other `PHNCCM` settings (mechanism weights, E2, virtual photons) are not comparable from outputs [O] | `2026-11-17_o2-photonuc-settings.md` | — | received |
| 20 | w-photon-residuals | (to be started from `paper/W_PHOTON_RESIDUALS_HANDOFF.md`, written 2026-11-17) | Register X5, X6, X8: class definitions of "inelastic <20 MeV" in both codes; W 200 MeV low-energy energy budget from existing `LowENeutronBudget` and `captally3` outputs (e± lead); where the W energy-deposit gap goes | `2026-11-DD_w-photon-residuals.md` | new session | pending |
| 21 | nohp-illustration | this session (2026-11-19) | Side plot (caption only, user 2026-11-19): stock `FTFP_BERT` (no HP, no NRESP71, all-time scoring) vs FLUKA, BPE 10 MeV exiting photons, illustrating that an out-of-the-box Geant4 list isn't meaningful. Campaign `nohp_illus`, `results/paper/nohp_bpe10_photon` | `2026-11-19_nohp-illustration.md` | — | received |

## Paper 2: collect now, keep out of paper-1 context (user, 2026-11-05)

| # | Topic | Source session | What it should cover | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 10 | cpu-timing-celeritas | `200dc18e` (2026-10-21 → 10-23) | CPU benchmark (`cputime` campaign, `analyze_cputime.py`): G4/FLUKA 2–3.5× in W, EM time fraction, OSPool machine variance; Celeritas 0.7.0 build, its silent photonuclear drop for offloaded photons, the energy-split workaround design (`CELERITAS.md`) | `2026-10-23_cpu-timing-celeritas.md` | resume | received |

## Pre-transcript work (reconstruct from committed sources)

| # | Topic | Source session | What it should cover | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 11 | w50-early-diagnostics | memory: `7261ce73` (to 2026-08-11), `e1601a46` (2026-08-12); no transcripts | Early 11.2-era W 50 MeV diagnostics: cosθ fluence-weighting fix (2026-08-06); both codes on JEFF-3.3-based neutron data (G4NDL; FLUKA PRECISIO pointwise); 500 MeV proton undershoot (PEANUT pion competition). Mostly methods-relevant (data libraries, scoring) or superseded by 11.4.2 | `2026-08-11_w50-early-diagnostics.md` | reconstruct. Files: `interfacediag/W50_NOTES.md`, `interfacediag/W50_LIBRARY_CONFOUND_CHECK.md`, `interfacediag/W50_PROTON_UNDERSHOOT_500MEV.md`, `interfacediag/W50_HANDOFF_SUMMARY.md`, `W50_PROTON_DIAG_PAUSED.md`, `README.md`. Commits `8d6c33e^..bc26814` | reconstructed |
| 12 | bpe105-photon-diagnostics | memory: `e1601a46` (2026-08-12), `3a7b788f` (2026-09-24); no transcripts | 11.2-era BPE photon studies: total photon energy out vs beam energy; the ~10 MeV spectrum kink (PEANUT's harder de-excitation γ tail cutoff); standalone FLUKA per-collision γ tally == interface (native ~8.5×). Largely superseded by `BPE_SHARED_EXCESS.md` | `2026-09-24_bpe105-photon-diagnostics.md` | reconstruct. Files: `interfacediag/BPE105_PHOTON_ENERGY_INTEGRAL_200MEV_GAP.md`, `interfacediag/BPE105_PHOTSPECTRUM_10MEV_KINK.md`, `interfacediag/BPE_PHOTON_TAIL_HANDOFF2.md`. Commits `bc26814..e2635a8` (flag C) | reconstructed |
| 13 | w50-neutron-zprofile | memory: `884f3038` (2026-09-23); no transcript | Native-only W 50 MeV neutron depth-profile drift: BGG vs FLUKA inelastic cross section. Likely **out of scope** (interface-only rule); collect only if the native arm needs explaining | `2026-09-23_w50-neutron-zprofile.md` | reconstruct (optional). Files: `zprofdiag/W50_NEUTRON_ZPROFILE_NOTES.md`. Commits `bc26814..e2635a8` | pending (optional) |

## Probably no file needed (confirm)

| # | Topic | Source session | Why probably skip | Expected file | Route | Status |
|---|---|---|---|---|---|---|
| 14 | meeting-update | `eb614a75` (2026-10-27) | A status summary for a meeting plus RDM before/after plot tweaks. Probably no findings not already in rows 1, 3 and 4. Worth a request only if those plots should go in the paper | `2026-10-27_meeting-update.md` | resume (optional) | received |
| 15 | maia-g4-version | `f3edf73b` (2026-10-21 → 10-23) | One-question check of which Geant4 version MAIA uses (11.4). Needed for the methods sentence "as MAIA uses". The `g4v114-pilot` memory note also records it; its evidence pointer (path into `/scratch/jdervan/maia_hackathon`) should be confirmed | `2026-10-21_maia-g4-version.md` | resume (optional) | received |

## Decisions (user, 2026-11-05)

- **Filename date:** the date of the session's last physics work, unless the conclusions changed materially later in that session; then use the date of that change. Row 6: physics work ended 2026-10-30 and its conclusions haven't changed since (later activity was scaffolding only), so 2026-10-30 stands.
- **Paper 2 (row 10):** collect it now, but keep it out of paper-1 synthesis and drafting (`paper/CLAUDE.md`).
- **July–August set-up work** (the original slab benchmark, the FLUKA reference set-up): no row. It is too old to reflect the project's current state.

## Flags (things I'm unsure about)

- **C. Commit ranges before 2026-10-12 are sparse.** The repository has commits on 2026-07-07 … 08-10, then nothing until 2026-10-12. The August–September diagnostics (rows 11–13) were committed in bulk in `e2635a8` ("Snapshot diagnostic code…"). So their commit ranges carry little history. The markdown files are the real source.
- **E. Row 2 vs row 1 overlap.** Memory places the 11.4.2 pilot in the photonuclear session (row 2), but the 11.4.2 production grid and direction-fix A/B are in the main session (row 1). Both may claim parts of the "why 11.4.2" story; expect a conflict entry.
- **F. Stale figure files.** `phase0/results/paper/bib_folded.{pdf,png}` predate the BIB summary becoming a table. A drafting session should use `bib_folded.csv`. **Resolved 2026-11-17:** regenerated against the current arms (`paper_figures.py` now draws it in both modes); still on hand only, the paper uses the table.
