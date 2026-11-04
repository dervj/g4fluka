# Splitting the paper at the slab → MDI boundary: inventory, gaps, roadmap

Status: **exploration, 2026-10-28. Nothing is decided.** `PAPER_FRAMING.md` still describes one paper (Parts A and B). This note checks whether a self-contained first paper can stand on what we have. That paper would cover Geant4 + FLUKA.CERN interface vs FLUKA for muon-collider MDI materials and would stop short of the MDI simulation. The note lists what that paper still needs, and starts the move from study figures to paper figures.

## 1. The proposed split

| | Paper 1: Geant4 + interface vs FLUKA for MDI shielding physics | Paper 2: FLUKA → Geant4 handoff in the MDI, with Celeritas |
|---|---|---|
| Question | Can a documented Geant4 11.4.2 + FLUKA.CERN configuration reproduce FLUKA for the particles and materials of the muon-collider nozzle? Where it can't, why not? | Does that configuration hold up in the real nozzle geometry, and what does Celeritas gain there? |
| Geometry | Slabs (W 50 cm, BPE 10.5 cm) | Nozzle hybrid: a FLUKA boundary source, the nozzle in both codes |
| Beams | n 0.1–1000 MeV; γ 15 MeV–1 GeV, e⁻ 2–5 GeV | BIB as handed over by FLUKA |
| Configurations | FLUKA vs the **unified** G4 + interface configuration. G4 default (FTFP_BERT_HP) as an optional context arm. | Unified configuration ± Celeritas |
| Status | Physics runs done; the gaps are in §3 | Not started; blocked on Celeritas photonuclear (coffee-chat outcome) |

**Why the split works.**
- Every Part A result, and the EM/photonuclear half of Part B step 2, is a slab result. None of it needs the nozzle.
- What paper 1 adds over a generic code comparison is MDI-specific: the materials, the BIB-folded figure of merit, and the BIB neutron source (W photonuclear).
- Paper 2 inherits a configuration that has already been validated and a list of known residuals. It no longer carries the Celeritas blocker on the critical path of the comparison.

**What paper 1 must not claim.** That the unified configuration reproduces FLUKA *in the MDI*. Paper 1 can claim slab-level agreement, folded with the BIB spectrum shape only. The geometry test belongs to paper 2.

## 2. What is done (paper 1 content)

All numbers below are unified configuration / FLUKA, Geant4 11.4.2, unless stated. Sources are in brackets.

**Neutron beams, slab grid (campaign `v114p`, 170 jobs = 10 seeds per point, prompt scorers; FLUKA = wave2 `fluka_none`)** [`PAPER_FRAMING.md`, `W_DECAY_EDEP.md`]
- Exiting neutrons: W 1.01–1.04 at ≥50 MeV; BPE 0.98–1.01.
- Neutron track length: within 1%.
- Energy deposited:
  - W 0.973–1.007, with the 1 MeV gap attributed (NeutronHP inelastic drops W level energy);
  - BPE 0.96–1.01.
- Photons:
  - W 0.91–1.02 at ≥50 MeV;
  - BPE 0.96–1.05, with 100 MeV attributed to CHIPS n-p elastic.
- BIB_v9 energy-weighted (`results/paper/bib_folded.csv`):
  - W: neutrons 1.049 ± 0.013, energy deposited 0.986, photons 1.04 ± 0.05;
  - BPE: 1.001 / 0.992 / 1.004.
  - The W neutron and photon numbers lean on the noisy W 1 MeV point (exiting n 1.18 ± 0.10, γ 1.5 ± 0.4); with `v114u` they were 1.035 / 1.016. Same physics within errors (`compare_capfix.py`), so quote them with their errors or flag the 1 MeV point.

**The settings that close the gaps (the "recipe")**, each one measured:
- the interface, all hadrons, with coalescence and heavy-fragment flags off;
- NRESP71 [`BPE_SHARED_EXCESS.md`];
- capture isotope selected by cross section: the upstream fix (Geant4 PR #119 for Bugzilla #2782, unfixed in released 11.4.x) compiled in as a renamed copy, `NeutronHPCaptureDataPR119` (`G4FLUKA_CAPXS=pr119`) [`CAPTURE_ISOTOPE_BUG.md`; earlier grids used our `CaptureIsoSelectXS`, `W_DECAY_EDEP.md`];
- prompt scoring by decay type.

**Interface direction bug:** sized by A/B (+2–3.5% W exiting n on 11.2) and avoided by using 11.4.2 [`analyze_dirfix.py`].

**EM and photonuclear (γ/e⁻ beams, campaign `photonuc_v114u`; rerun with the upstream capture fix as `photonuc_v114p`, all 149 slab observables within 2σ of `photonuc_v114u`)** [`EM_SHOWER.md`]
- EM energy deposited: W 0.998–1.000; BPE 0.984–1.000.
- Exiting photons and e± current agree to ≤2.5%.
- W photonuclear interactions 0.98–1.05.
- **But W photonuclear neutrons 0.80–0.84.** This is measured to be 11.4.2 de-excitation; the code change is not pinned.

**Attributed residuals (stated, not fixed):**

| Residual | Attribution |
|---|---|
| BPE 100 MeV +7% p, +8% γ | CHIPS n-p elastic angular distribution |
| BPE e± fluence | 1/cosθ grazing-weight artefact; the current agrees |
| W 1 MeV energy deposited 0.973 | NeutronHP inelastic level-energy loss |
| BPE photonuclear | ¹²C → 3α (inferred) |
| W electronuclear | Cross section low; negligible |

**CPU (11.2):** G4/FLUKA is 2–3.5× in W [`cpu-timing` memory note].

## 3. Gaps for a self-contained paper 1

Scope rule as before: only interface-relevant gaps. "Native" appears only where it is a figure arm.

### 3a. Blocking: needed before the paper's numbers are final

| # | Gap | Why it blocks | Proposed action | Cost |
|---|---|---|---|---|
| B1 | **G4-default arm scored like the others.** | — | **Done 2026-10-29.** Campaign `v114n` (stock FTFP_BERT_HP on the unified binary, prompt scorers, 10 seeds, OSPool 42829327, 170/170). Default-G4 W energy deposited is 0.95–0.99 prompt-only (≈1.00 with decay included). | — |
| B2 | **e± observable.** The grid has only the fluence (artefact). The e± current exists only for FLUKA reruns at 5 BPE points. | The paper either quotes a number we know is an artefact or quotes nothing. | Recommend dropping exiting e± from the neutron-beam figures: nothing EM exits 50 cm of W, and BPE e± is minor. Quote the current agreement in one sentence, citing the 5 points. | Zero |
| B3 | **Statistics.** | — | **Done 2026-10-29.** `v114u_ext` (5 more seeds, OSPool 42829326, 85/85) is pooled with `v114u`: 10 seeds per point. FLUKA's 5 cycles are unchanged (open: whether to double them). W photons ≤10 MeV and W 0.1/1 MeV exiting neutrons stay noise-dominated. | — |
| B4 | CPU numbers | — | **Moved to paper 2** (user, 2026-10-28): timing informs the Celeritas study. | — |
| B5 | **Own code in the recipe.** | The user prefers no dedicated code. | **Done 2026-10-30.** The capture-isotope fix is now the upstream one: Geant4 PR #119 (Bugzilla #2782; fixed in Geant4's internal master, not in any 11.4.x) copied verbatim, renamed, into `NeutronHPCaptureDataPR119`, so the paper's results are those later releases should give. Grids rerun (`v114p`, `photonuc_v114p`); no observable moved beyond 2σ. The shipped list + photon evaporation (no code) stays as an independent cross-check of W E_dep. | — |
| B6 | **Provenance table.** | Referees will ask for it. | Fill one table: Geant4 11.4.2 (LCG_110a), interface FlukaCern-V11-03-04, FLUKA 4-5.2, data libraries (G4NDL 4.7.1, PhotonEvaporation 6.1.2, PARTICLEXS 4.2, EMLOW 8.8; FLUKA pointwise JEFF-3.3), frozen binaries in `phase0/binaries/`. | Writing only |

### 3e. The zero-code path: the interface's shipped example list (measured 2026-10-29)

**What was tested.** `G4_HP_CernFLUKAHadronInelastic_PhysicsList`, as shipped with 11.4.2.
- Changes: only its two flag constants set off, generated by `build_shipped.sh` (diagnostic build).
- Plus macro commands: NRESP71, and optionally `/process/had/particle_hp/use_photo_evaporation true`.
- Its own cuts (0.7 mm).
- Runs: local, 10 seeds, `run_shipped_local.sh`. Analysis: `analyze_shipped.py` → `results/shipped_test/analysis.txt`.

**What the shipped list differs in.** Compared with our wrapper (FTFP_BERT_HP + the interface's classes):
- Livermore EM;
- the older capture model `G4ParticleHPCapture`;
- 0.7 mm cuts with a 0 proton cut.

| Ratio to FLUKA | W 0.1 MeV E_dep | W 10 MeV E_dep | W 200 MeV E_dep | BPE 10 / 200 MeV E_dep | Neutrons, track length |
|---|---|---|---|---|---|
| Shipped list | 0.779 | 0.890 | 0.892 | 0.999 / 0.993 | Same as unified (≤1%) |
| Shipped list + photon evaporation | 0.999 | 1.007 | (not run) | — | Same |
| Unified (ours) | 1.000 | 1.007 | 0.986 | 0.999 / 0.984 | — |

- The W deficit without photon evaporation is the old capture model's energy shortfall, the same as on 11.2.
- Photon evaporation fixes the energy. The old model also selects the capture isotope correctly by itself (with or without photon evaporation), so it needs no capture fix (`CAPTURE_ISOTOPE_BUG.md`, "why the older model was not affected").
- BPE photons agree with unified within errors.
- Open:
  - W 200 MeV with photon evaporation (the photon spectrum is the 11.2 photon-evaporation one: right energy, distorted lines; see the `photevap-tradeoff` memory note);
  - the EM study was not repeated with Livermore;
  - one init-time heap-corruption crash in 20 runs, which did not reproduce with the same seed.

**Implication.** A zero-physics-code configuration exists (shipped list + macro commands) and reproduces W energy deposited. For photons, the photonuclear swap (R1′) remains our ~35 lines unless the interface authors add γ upstream.

**Decision (user, 2026-10-29): the paper's recipe stays the unified configuration, with the capture-isotope fix. Updated 2026-10-30: the fix is the upstream one.**
- Why not the shipped list: it gets W capture energy right only through photon evaporation, which gives 2.75 vs FLUKA's 5.90 γ per capture (the 11.2 trade-off, `photevap-tradeoff`). `G4NeutronRadCaptureHP` (the 11.4 default) gives the right energy per capture, but only on the right isotope, so it needs the fix. (Its cascade is not FLUKA's: 4.43 vs 5.95 γ per capture, harder spectrum; this is the W photon-spectrum shape, R6 and `W_PHOTON_SPECTRUM.md`.)
- **The fix used (user, 2026-10-30): match upstream, so the paper stays valid for later releases.**
  - `src/NeutronHPCaptureDataPR119.cc`: the PR #119 version of `G4NeutronHPCaptureData` (PR applied to the master file; master and 11.4.2 differ only in formatting), renamed. One functional edit: `MakePhysicsVector` gets the stock class's pointer type as its type tag.
  - Registered last on nCapture, it replaces the stock data set at every energy, since the store uses only its last data set.
  - Checked: `capsel ... pr119` reproduces the PR's Gd numbers (¹⁵⁷Gd 0.817, ¹⁵⁵Gd 0.183).
  - Local W 0.1 MeV tally (`run_wdecay.sh g4 pr119`): ¹⁸³W share 0.240 (ours 0.237, FLUKA 0.235), 6.22 MeV per capture (ours 6.21, FLUKA 6.28), E_dep < 1 h 0.998 (ours 0.999).
  - Grids: `v114p` (170 jobs, OSPool 42907196) vs `v114u + v114u_ext`: 74 point × observable pairs, none beyond 2σ, largest 1.8σ (W 200 MeV E_dep, −0.1%) (`results/v114p/compare_v114u.txt`). `photonuc_v114p` (120 jobs, 42907197) vs `photonuc_v114u`: 149 pairs, none beyond 2σ.
  - The two methods' isotope weights differ at individual resonance energies (W 1 keV ¹⁸³W ≈0.50 vs 0.39), but this averages out in the slab.
- How the paper accounts for it:
  - Methods: state the defect, cite Bugzilla #2782 and PR #119, and say the copied class becomes unnecessary once the fix is released.
  - Size it: W 0.1 MeV E_dep 0.97 → 1.00; ¹⁸³W share of captures 0.14 → 0.24 (FLUKA ≈0.24).
  - Cross-check: the shipped list + photon evaporation, with no fix, also gives W E_dep 0.999 / 1.007.
  - Code: the copied class is Geant4 code under the Geant4 licence, cited, not ours. Our own physics code is the hadron swap and photonuclear swap. `CaptureIsoSelectXS` is now history only (`G4FLUKA_CAPXS=hp`).
- Caveat: the internal-master fix of #2782 is not public. PR #119 is very likely the same code (same reporter), but confirm with a one-file diff when the next release ships. Until then, write "the fix proposed in PR #119".

### 3b. Residuals worth one more look (each makes the paper stronger; none blocks)

| # | Residual | Status | Cheapest test |
|---|---|---|---|
| R1 | **W photonuclear neutrons 0.80–0.84.** This is the BIB neutron source, so it is the most MDI-relevant open item. | Mechanism measured (fewer n per GDR interaction); code change not pinned | The diagnostic `G4DeexPrecoParameters` build already proposed in `EM_SHOWER.md`. It also tests R2. |
| R1′ | **FLUKA photonuclear through the interface: works, and closes R1 and R2 (measured 2026-10-28).** The 11.4.2 interface backend has a photon path: the photon cross section from `pphcho_` (kproj 7), the PHOTONUC common set, and the final state from the generic `eventv_`. The shipped constructor registers hadrons only. `EM_SHOWER.md`'s "the interface does not help" holds for the shipped constructor, not for the backend. e± are not supported: the interface returns a zero cross section for kproj 3/4, so electronuclear stays Geant4. | **Measured, local** (`G4FLUKA_PHOTONUC=fluka`, commit 246648a, `build_pnfluka/`, `run_pnfluka_local.sh`). Unified configuration + `UseGeneralProcess false` + γ photonNuclear rebuilt from the interface's classes; 10 seeds per point; `results/pnfluka_test/analysis.txt` (`analyze_emshower.py --campaign=pnfluka_test`). Vertex neutrons / FLUKA, stock unified → swap: W γ 15 MeV 0.796 → 0.998 ± 0.010; 50 MeV 0.822 → 1.036 ± 0.021; 200 MeV 0.841 → 1.014 ± 0.012; 1 GeV 0.797 → 1.022 ± 0.012; BPE γ 15 MeV 0.054 → 1.007 ± 0.032; 50 MeV 0.139 → 0.994 ± 0.022. Interactions: W 1.006 / 1.054 / 1.031 / 1.012; BPE 1.036 / 1.006. | Still open: (1) confirm with the interface authors that γ is a supported projectile; (2) a grid run (OSPool) incl. e⁻ 2/5 GeV beams and slab observables; (3) the 1.03–1.05 interaction rate at W 50/200 MeV. |
| R2 | BPE ¹²C → 3α (photonuclear) | Inferred (Fermi break-up limit, V11-03-19) | Same diagnostic build as R1 |
| R3 | W energy deposited −1 to −2% at ≥50 MeV; W photons 0.91 at 50 MeV | Plausibly the same NeutronHP inelastic level-energy loss as at 1 MeV, through cascade neutrons below 20 MeV | Run the `LowENeutronBudget` tally at W 200 MeV (`run_wdecay.sh g4 capxs 200`); compare the missing energy with the gap |
| R4 | W exiting neutrons +3–4% at 50–100 MeV | Untested whether this is CHIPS elastic on W, like BPE's n-p | Thin-W elastic test, analogous to `htest` |
| R5 | CHIPS n-p elastic: which code is right? | Deferred | Compare both with published n-p dσ/dΩ at 50/100/200 MeV. This would be the paper's only contact with measured data, and it is cheap. |
| R6 | **W exiting-photon spectrum shape:** 0.72–0.86 at 1–2 MeV, 1.17–1.30 at 2–4 MeV, at every W beam energy ≥50 MeV (`spectra_photon`) | **Accounted, 2026-11-03** (`W_PHOTON_SPECTRUM.md`, local runs). Geant4's capture cascade (`nRadCaptureHP`): 4.43 vs FLUKA 5.95 γ per capture at the same energy, so harder (production 0.52 at 1–2 MeV, 1.27 at 2–4 MeV). Folded through the exiting photons by production energy, it reproduces the band ratios within ≈1–2σ. The interface's ≥20 MeV γ are 1.00 of FLUKA's. Geant4 problem, below the interface; no switch. Open: the integrated 0.1–20 MeV count is predicted 2–4% lower than measured (0.93 vs 0.97); inelastic <20 MeV γ energy is 0.80× FLUKA's | One paragraph and a band table in the residuals section; cite with the capture-isotope item |

### 3c. Data we already have but haven't analysed (optional, MDI-relevant)

- **Angular distributions.** `YldNeut` (d²N/dEdΩ, 18 θ bins) is scored in every G4 job, with `USRYIELD` in FLUKA, but no phase0 script reads it. Direction matters for what leaves the nozzle towards the detector. One figure, no runs.
- **1-MeV-neutron-equivalent fluence.** Agreed on 2026-10-12 as an appendix item; not done. It can be computed from the exit neutron spectra with a displacement-damage function, with no runs. It is the observable detector people care about.
- **Depth profiles** (energy deposited, neutron fluence) exist per point; there is no paper figure yet.

### 3d. Stated limitations (text only, no work)

- Code-to-code comparison, not a validation against data (except R5 if done).
- Slabs are not the MDI geometry. The BIB folding uses the shape only; the per-crossing normalisation is unknown.
- The exit spectra stop at 0.5 GeV (affects BPE 1 GeV: transmitted beam).
- FLUKA PHOTONUC was active only in hydrogen for the neutron-beam runs (negligible).
- "Prompt" is a decay-type tag, not the BIB −5…15 ns window.
- Interface swaps inelastic only: elastic, NeutronHP below 20 MeV and photonuclear are Geant4, unless R1′ changes that.

## 4. Figures: from study plots to paper plots

**Convention (applied in `paper_figures.py`):**
- Summary figures show FLUKA vs the unified configuration, with G4 default optional (`--native`). Each code keeps one colour, marker and line style everywhere:
  - FLUKA: black, open diamond, dashed;
  - unified: blue `#2a78d6`, circle, solid;
  - default: orange `#eb6834`, square, dotted.
- No titles inside figures; captions carry them. PDF + PNG.
- Native points outside the interface's range are drawn as labelled arrows, so they don't flatten the comparison.
- Campaign codes (v114m, v114u, allhad_c0h0) never appear in labels.
- Mechanism figures may show a one-setting-at-a-time arm, because the comparison is their point. Summary figures never do.

| Paper figure | Replaces | Status |
|---|---|---|
| Setup schematic (slab, source, scoring planes) | `geometry_view.png` | To do |
| `ratios_vs_energy[_native]`: 5 observables × {W, BPE} | `ratios_*.png`, `matched_*.png`, `version_*.png` | **Draft done** |
| `spectra_{neutron,photon,proton}[_native]`: E dΦ/dE, 3 energies × {W, BPE}, ratio panels with bins >25% error masked | ~100 per-point PNGs (these go to supplementary) | **Draft done.** To do: W photon energies 50/200/1000 (10 MeV is noise); one native arrow label overlaps a blue point |
| Depth profiles (energy deposited, neutron fluence) | `Edep_Zprof_*`, `NeutFlux_Zprof_*` | To do |
| Table: interface default → +NRESP71 → +capture fix → prompt scoring, ratio per observable | `matched_*.png` | To do (numbers exist in `results/v114/analysis/ratios.csv` + `v114m`) |
| Mechanism: W capture (energy per capture, isotope mix) on 11.4.2 | `capture_model_W*.png`, `capture_gamma_energy_W.png` (11.2) | To do (remake on 11.4.2 or cut) |
| Mechanism: BPE photon spectrum, default vs NRESP71 vs prompt | `bpe_shared` figures | To do (restyle) |
| EM observables, photonuclear source, W multiplicity | `photonuc_v114p/figures/*` (`plot_emshower.py --campaign=photonuc_v114p`) | Restyle only (already close) |
| `bib_folded[_native]` | `bib_folded_ratios_g4v114.png` | **Draft done** |
| (optional) angular yields, 1-MeV-neq | — | Not started (§3c) |

11.2 content: the version figures and the direction-fix A/B become one paragraph, or one supplementary figure. Still the user's call (open since 2026-10-27).

## 5. Roadmap

1. **Decide** (user):
   - split, yes or no;
   - native arm in or out (B1);
   - CPU timing in paper 1 or paper 2 (B4);
   - 11.2 paragraph;
   - whether to try R1′.

   Then update `PAPER_FRAMING.md` and the memory notes.
2. **Runs** (one OSPool batch; the binaries exist):
   - B3: more unified seeds;
   - B1: prompt-scored native, if kept;
   - B4: CPU on 11.4.2, if kept in paper 1.
3. **Residuals, locally:**
   - R1′ feasibility (an afternoon: read the backend, ask the authors, try one γ point);
   - the R1/R2 diagnostic build;
   - R3 budget tally at 200 MeV;
   - R5 literature comparison.
4. **Figures:** finish `paper_figures.py` (depth profiles, settings table, mechanism restyles); regenerate after step 2.
5. **Writing:** methods (setup, configurations, scoring, provenance), results (neutron grid, recipe table, EM/photonuclear, BIB folding), residuals and limitations, outlook to paper 2. File the Geant4 reports alongside (capture-isotope selection; NeutronHP inelastic level energy on W; 11.4.2 photonuclear de-excitation, once pinned).
