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

**Neutron beams, slab grid (campaign `v114u`, 85 jobs, prompt scorers; FLUKA = wave2 `fluka_none`)** [`PAPER_FRAMING.md`, `W_DECAY_EDEP.md`]
- Exiting neutrons: W 1.01–1.04 at ≥50 MeV; BPE 0.98–1.01.
- Neutron track length: within 1%.
- Energy deposited:
  - W 0.973–1.007, with the 1 MeV gap attributed (NeutronHP inelastic drops W level energy);
  - BPE 0.96–1.01.
- Photons:
  - W 0.91–1.02 at ≥50 MeV;
  - BPE 0.96–1.05, with 100 MeV attributed to CHIPS n-p elastic.
- BIB_v9 energy-weighted:
  - W: neutrons 1.021, energy deposited 0.986, photons 1.03;
  - BPE: 0.998 / 0.990 / 1.003.

**The settings that close the gaps (the "recipe")**, each one measured:
- the interface, all hadrons, with coalescence and heavy-fragment flags off;
- NRESP71 [`BPE_SHARED_EXCESS.md`];
- capture isotope selected by cross section (`CaptureIsoSelectXS`, custom code) [`W_DECAY_EDEP.md`];
- prompt scoring by decay type.

**Interface direction bug:** sized by A/B (+2–3.5% W exiting n on 11.2) and avoided by using 11.4.2 [`analyze_dirfix.py`].

**EM and photonuclear (γ/e⁻ beams, campaign `photonuc_v114u`)** [`EM_SHOWER.md`]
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
| B1 | **The G4-default arm is not scored like the others.** v114 native has no prompt scorers, so its photons and energy deposited include radioactive decay, which neither FLUKA nor the unified arm counts. W energy deposited: native ≈1.00 as-run, about 0.96 prompt-only. | Any figure with a native arm compares unlike quantities. | If native stays in the paper: rerun native on the `v114u` binary with prompt scorers and stock physics (no nresp71/capxs). If not: drop the arm. | ~85 OSPool jobs, or zero |
| B2 | **e± observable.** The grid has only the fluence (artefact). The e± current exists only for FLUKA reruns at 5 BPE points. | The paper either quotes a number we know is an artefact or quotes nothing. | Recommend dropping exiting e± from the neutron-beam figures: nothing EM exits 50 cm of W, and BPE e± is minor. Quote the current agreement in one sentence, citing the 5 points. | Zero |
| B3 | **Statistics.** 5 seeds per point. The photon seed spread is 2–3% and 5 seeds underestimate it: BPE 1 GeV moved 1.040 → 1.011 with 10 fresh seeds. Low-statistics points: W 0.1/1 MeV exit observables; W protons; W photons ≤10 MeV (the W 10 MeV photon spectrum is noise). | The error bars in the paper should be trustworthy. | Rerun unified at 10 seeds on all 16 points, or add 5 seeds to the existing 5. Decide whether FLUKA's 5 cycles are enough, since FLUKA dominates the error at BPE 200 MeV (±4% per sample). Drop the points that stay noise-dominated from the figures, and say so. | ~80–160 jobs |
| B4 | **CPU numbers are from 11.2 with the old interface.** | If paper 1 quotes a cost, it must be the configuration it recommends. | Rerun `cputime` with the 11.4.2 unified binary, same platforms. Or move all timing to paper 2. | 64 jobs, or zero |
| B5 | **Custom code in the recipe.** `CaptureIsoSelectXS` is ours, not a Geant4 switch. | A recipe paper must be reproducible by MAIA users. | Publish the class (repository or appendix). File a Geant4 bug report for the capture-isotope selection (element cross section returned per isotope). | Writing only |
| B6 | **Provenance table.** | Referees will ask for it. | Fill one table: Geant4 11.4.2 (LCG_110a), interface FlukaCern-V11-03-04, FLUKA 4-5.2, data libraries (G4NDL 4.7.1, PhotonEvaporation 6.1.2, PARTICLEXS 4.2, EMLOW 8.8; FLUKA pointwise JEFF-3.3), frozen binaries in `phase0/binaries/`. | Writing only |

### 3b. Residuals worth one more look (each makes the paper stronger; none blocks)

| # | Residual | Status | Cheapest test |
|---|---|---|---|
| R1 | **W photonuclear neutrons 0.80–0.84.** This is the BIB neutron source, so it is the most MDI-relevant open item. | Mechanism measured (fewer n per GDR interaction); code change not pinned | The diagnostic `G4DeexPrecoParameters` build already proposed in `EM_SHOWER.md`. It also tests R2. |
| R1′ | **New lead, not in any write-up: FLUKA photonuclear through the interface.** The 11.4.2 interface backend has a photon path. `fluka_interface.cc` computes the photon cross section via `pphcho_` (kproj 7) and sets the PHOTONUC common, and the final state goes through the generic `eventv_`. The shipped physics constructor only registers hadrons. `EM_SHOWER.md`'s "the interface does not help" is true of the shipped constructor, not necessarily of the backend. [Inferred from code reading; untested.] | Not tried | (1) Ask the interface authors whether γ is supported. (2) Add a `G4PhotoNuclearProcess` that uses `FLUKANuclearInelasticModel` + `FLUKAInelasticScatteringXS` for γ, and run W γ 15/50 MeV against `photonuc`. If it works, R1 is closed *within* the interface, which is a strong result for paper 1. |
| R2 | BPE ¹²C → 3α (photonuclear) | Inferred (Fermi break-up limit, V11-03-19) | Same diagnostic build as R1 |
| R3 | W energy deposited −1 to −2% at ≥50 MeV; W photons 0.91 at 50 MeV | Plausibly the same NeutronHP inelastic level-energy loss as at 1 MeV, through cascade neutrons below 20 MeV | Run the `LowENeutronBudget` tally at W 200 MeV (`run_wdecay.sh g4 capxs 200`); compare the missing energy with the gap |
| R4 | W exiting neutrons +3–4% at 50–100 MeV | Untested whether this is CHIPS elastic on W, like BPE's n-p | Thin-W elastic test, analogous to `htest` |
| R5 | CHIPS n-p elastic: which code is right? | Deferred | Compare both with published n-p dσ/dΩ at 50/100/200 MeV. This would be the paper's only contact with measured data, and it is cheap. |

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
| EM observables, photonuclear source, W multiplicity | `photonuc_v114u/figures/*` | Restyle only (already close) |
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
