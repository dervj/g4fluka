# meeting-update — findings handoff
Date range / commits:
- Session `eb614a75`. All work in it is from 2026-10-27; this handoff was written on 2026-11-05.
- Filename date 2026-10-27 is the date of the session's last physics work: a provisional analysis of the partial W `v114m` grid and test renders of the BPE 200 MeV photon spectrum. Its conclusions were revised later, but by other sessions (`af2d2c8`, `81037a0`, both 2026-10-27), not in this one, so the date stays.
- This session made no commits. Its two code edits to `phase0/plot_wave2.py` were committed by the EM-shower session in `ebf41d3` (2026-10-28): the `rebin=` argument of `stats()` and the `ratio_points=` argument of `draw()`.

Session content:
- A status summary for a meeting.
- Advice on which existing plots show the radioactive-decay before/after for the BPE photon excess.
- Terminology decisions by the user.
- Ratio-panel plotting changes.

Most of the physics belongs to rows 1, 3 and 4 of the manifest. Below is only what this session added or got wrong.

## Claims
- Claim: A provisional analysis of the W half of `v114m`, run with 24/45 jobs done, already showed that turning RadioactiveDecay off lowers W energy deposited, while neutrons and neutron track length don't change. Interface/FLUKA, default → decay off: 0.1 MeV 1.012 → 0.963; 1 MeV 0.985 → 0.940; 10 MeV 1.009 → 0.983; 50 MeV 0.990 → 0.959; 100 MeV 1.000 → 0.962 (4/5 seeds).
  - Evidence: the run was `analyze_v114.load()` + `tables()` with `OUT` redirected to the session scratchpad: `/tmp/claude-14557/-scratch-jdervan-flukastudy/eb614a75-36df-4a09-931f-66de69f6ec3c/scratchpad/v114m_partial/ratios.csv`. This file is not durable.
  - The durable source is the full 45/45 table in `phase0/BPE_SHARED_EXCESS.md` ("Full grid with both settings", W table) from OSPool cluster 42728012. It has the same values at 0.1–50 MeV and 0.962 at 100 MeV.
  - Status: superseded (by the full W grid, `81037a0`, 2026-10-27). The numbers agree; cite the full grid only.
- Claim: Hypothesis from this session: the W energy-deposit drop is mainly the delayed β⁻ decay energy of capture products (¹⁸⁷W, ¹⁸⁵W). Geant4 deposits it with decay on; the FLUKA reference never simulates it. A back-of-envelope estimate gave about 3% at 0.1 MeV (from memory; no file checked).
  - Evidence: session reasoning only. It was carried into the `81037a0` commit message ("likely 187W/185W beta-").
  - Status: superseded (by `phase0/W_DECAY_EDEP.md`, `af2d2c8`, 2026-10-27).
  - The gap at 0.1 MeV has three parts:
    - capture isotope selected by abundance, a Geant4 defect: −0.029;
    - isomer and sub-µs level energy lost when decay is switched off: −0.009;
    - β⁻/EC decay energy of ¹⁸⁵W, ¹⁸⁷W and ¹⁸¹W, present in stock Geant4: +0.042.
  - So the β-decay part was right in kind. But it was offset by a capture defect that this session didn't suspect, so "decay energy alone" was wrong.
- Claim: This session's suggestion: define "prompt" with a scorer time cut rather than `/process/inactivate RadioactiveDecay`. Switching decay off also kills long-lived isomer de-excitation.
  - Evidence: session reasoning. The isomer part was later measured (−0.009, `phase0/W_DECAY_EDEP.md`).
  - Status: superseded (by decay-type prompt tagging in the unified configuration, `c824ae0`, 2026-10-27). The isomer concern was right. But a single time cut can't work in both slabs (`phase0/W_DECAY_EDEP.md` line 173): ¹¹C (20.4 min) and ¹⁰C (19 s) in BPE overlap with ¹⁸³ᵐW (5.3 s) and ¹⁸⁵ᵐW (100 s) in W.
- Claim: In the BPE photon excess, the two switches act at different beam energies.
  - Decay-off does most of the work at ≥200 MeV. Total exiting photons / FLUKA, default → +NRESP71 → +NRESP71 − decay: 50 MeV 1.257 → 1.138 → 1.008; 200 MeV 1.310 → 1.248 → 0.946; 500 MeV 1.295 → 1.212 → 0.954.
  - NRESP71 alone closes 10 MeV: 1.196 → 0.987.
  - The 0.511 MeV band ratio goes 6.344 → 0.724 (50 MeV), 18.851 → 0.959 (200 MeV) and 7.860 → 1.033 (500 MeV) when decay is turned off.
  - Evidence: `phase0/results/bpe_shared/analysis.txt` (read, not produced, by this session); `phase0/BPE_SHARED_EXCESS.md`.
  - Status: settled. That source is the bpe-photon-excess session (row 3); listed here because this session framed it as the per-switch decomposition for the talk.
- Claim: No existing figure isolates the decay switch. All the before/after figures from the v114m era show both switches together:
  - `phase0/results/v114/analysis/matched_BPE.png`;
  - `phase0/results/figures_mechanisms/bib_folded_ratios_g4v114.png`;
  - `phase0/results/v114/figures/BPE/PhotSpectrum_BPE_*MeV.png`.

  This session proposed a step figure (default → +NRESP71 → +decay off, with an inset for the 0.511 MeV band and the FLUKA + RADDECAY arm). It was not built.
  - Evidence: the files listed. `phase0/PAPER_SPLIT_ROADMAP.md` line 174 still lists "Mechanism: BPE photon spectrum, default vs NRESP71 vs prompt | `bpe_shared` figures | To do (restyle)".
  - Status: open (figure not made).
- Claim: The grey column in the ratio panel of `PhotSpectrum_BPE_200MeV.png` just above 10⁻² GeV is not a marker.
  - It is the overlap of the per-curve 25%-opacity error bands. The command was `axr.fill_between(..., alpha=0.25)` in `phase0/plot_wave2.py` `draw()`, line 83 at the time.
  - They overlap in the 12–16 MeV bins, where FLUKA has almost no photons, so the ratio's error spans the whole axis.
  - Evidence: `phase0/plot_wave2.py` `draw()`; the rendered figure.
  - Status: settled.
- Claim: Those near-empty bins are not where the BPE photon excess lives.
  - The excess is below 1 MeV. At 200 MeV the default interface is 1.402 / 1.408 of FLUKA in the 0.1–0.3 / 0.3–1 MeV bands.
  - The 8–20 MeV band integrates to a usable ratio: 1.622 default → 0.805 with NRESP71 → 0.787 with both switches (200 MeV).
  - Evidence: `phase0/results/bpe_shared/analysis.txt`.
  - Status: settled.
- Claim: The photon exit spectrum has 100 log bins from 1e-4 to 0.5 GeV, about 27 per decade (from a `v114m` BPE 200 MeV `BdxPhot` CSV). Merging 4 bins (about 7 per decade) removes the empty-FLUKA column at 200 MeV; merging 2 does not. In the 4-merge render, the default interface at 12–16 MeV is >10× FLUKA (Geant4 carbon lines) and the decay-off + NRESP71 arm is ~0.4.
  - Evidence: `phase0/results/v114m/g4_allhad_c0h0_v114m_BPE_200MeV_s04/extract/BdxPhot_FlukaBPE_10.5cm_200MeV.csv` (binning). Test renders, not durable: `/tmp/claude-14557/-scratch-jdervan-flukastudy/eb614a75-36df-4a09-931f-66de69f6ec3c/scratchpad/rebin/PhotSpectrum_BPE_200MeV_rb{2,4,4_pts}.png`.
  - Status: settled for the binning facts. The ~0.4 and >10× values were read by eye from the render (from memory; no file checked), so they are open.

## Methods details worth stating in the paper
- **Rebinning for display.** `plot_wave2.stats(..., rebin=k)` merges k adjacent bins width-weighted *within each sample* (seed or FLUKA cycle), before the mean and standard error are taken. So merged-bin errors still come from the spread between samples. With rebin=1 the output is unchanged. Committed in `ebf41d3`. `paper_figures_em.py` has its own `rebin()` (line 213); this session didn't check whether the two agree.
- **Point-style ratio panel.** `plot_wave2.draw(..., ratio_points=True)` draws the ratio panel as points with error bars. Curves are offset sideways within the middle half of each bin (log-spaced on log axes). The default is the old step + band style. Committed in `ebf41d3`.
- **Decay setup.** Geant4 RadioactiveDecay is registered for GenericIon with a 1-year lifetime cut, and the BdxPhot scorer has no time cut (`phase0/BPE_SHARED_EXCESS.md` line 53). The FLUKA neutron reference has no RADDECAY.
- **Prompt vs the BIB window.** The physics argument for scoring prompt only: the ¹¹C/¹⁰C β⁺ photons arrive seconds to minutes later, far outside the BIB in-time window of −5 to 15 ns (`phase0/bib/extract_bib_spectrum.py` lines 23 and 58). The paper's "prompt" is a decay-type tag, not that window (`phase0/PAPER_SPLIT_ROADMAP.md` line 151).
- **Terminology decided by the user in this session (2026-10-27; source is this session's conversation, no file):**
  - Don't call the configuration "FLUKA-matched". To a particle-physics audience it suggests generator-level matching. The later "unified configuration" naming avoids it.
  - "BIB-weighted" is preferred over "folded ratio", which the user called jargon. `paper/CLAUDE.md` (lines 23, 44) and `phase0/PAPER_SPLIT_ROADMAP.md` (lines 17, 20) still say "folded", and `phase0/fold_bib.py` figures label the axis "Folded ratio to FLUKA".
- **What NRESP71 is, for the methods text** (from memory; no file checked). An opt-in NeutronHP option for neutron–carbon reactions below 20 MeV, named after NRESP7. That is a PTB code for the neutron response of organic scintillators, with detailed ¹²C break-up kinematics (3α, ⁹Be + α). It is not a new model, and it is off by default. A Geant4 source check was started in this session and abandoned at the user's request.

## Caveats and unverified assumptions
- The scratchpad outputs cited above (partial W ratios, rebin test renders) sit under `/tmp` and may be gone. The durable equivalents are `phase0/BPE_SHARED_EXCESS.md` and re-renders with `plot_wave2`.
- The meeting summary this session wrote (2026-10-27) relayed memory-note content: 11.4.2 grid numbers, the direction-fix A/B, CPU timing, Celeritas, photonuclear. Treat none of that summary as evidence. Use the source sessions' handoffs (rows 1, 2, 3, 10).
- This session estimated that the last W `v114m` jobs would finish between about 1 and 3 pm CDT on 2026-10-27, based on `v114` wall times (cluster 42682594). That is irrelevant to the paper. Listed only because the meeting summary quoted it.
- The NRESP71 provenance (PTB NRESP7) is from memory and needs a citable source: Geant4 release notes or the `G4NRESP71M03` class header.

## Open questions
- Should the paper use "folded" anywhere? The user preferred "BIB-weighted" on 2026-10-27. The paper workspace documents still say "folded", so the wording should be confirmed with the user before drafting section 7.
- The per-switch BPE step figure (roadmap line 174) hasn't been made. In the unified configuration, the "decay off" step becomes "prompt by decay type", so the figure needs data from the unified or prompt-tagged runs, not `v114m`.
- What is the citable reference for NRESP71 (PTB report / Geant4 release note)?

## Claim check
- C1: not-my-area
- C2: not-my-area
- C3: confirm. `phase0/PAPER_FRAMING.md` (read 2026-10-27), the BPE 100 MeV item: the interface's reference list keeps `G4HadronElasticPhysicsHP`, so neutron elastic above 19.5 MeV is `hElasticCHIPS`.
- C4: not-my-area
- C5: not-my-area
- C6: not-my-area
- C7: confirm. This session first proposed a time cut (superseded, see Claims). `phase0/W_DECAY_EDEP.md` line 173 gives the overlap argument that rules out a single cut.
- C8: not-my-area
- C9: not-my-area
- C10: not-my-area
- C11: not-my-area
- C12: not-my-area
- C13: not-my-area
- C14: not-my-area
- C15: confirm, with exact values.
  - Default interface BPE photons are 1.167–1.393 (`phase0/BPE_SHARED_EXCESS.md` full-grid table; this session's partial `ratios.csv` gives the same values).
  - With both switches the source table gives 0.969–1.012 except 1.077 at 100 MeV (0.1 MeV 1.009, 50 MeV 1.012, 500 MeV 0.969). The claim's "0.97–1.01" is that range rounded; per rule 4, quote 0.969–1.012.
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area
- C19: not-my-area
- C20: not-my-area
- C21: not-my-area
- C22: not-my-area
- C23: confirm.
  - This session's partial `v114m` W analysis gave decay-off energy deposited 0.940–0.983 at 0.1–100 MeV. The full grid is 0.940–0.983 at 0.1–1000 MeV (`phase0/BPE_SHARED_EXCESS.md` W table).
  - The isomer part (−0.009 at 0.1 MeV) is from `phase0/W_DECAY_EDEP.md`, not from this session.
- C24: not-my-area
- C25: not-my-area
- C26: not-my-area
- C27: not-my-area
- C28: not-my-area
- C29: not-my-area
- C30: not-my-area
- C31: not-my-area
- C32: not-my-area
- C33: not-my-area
- C34: not-my-area
- C35: not-my-area
- C36: not-my-area
- C37: confirm. User statement of 2026-10-27, recorded in memory note `interface-only-scope.md`. This session followed it in the meeting summary.
- C38: not-my-area
