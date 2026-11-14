# Splitting the paper at the slab → MDI boundary: inventory, gaps, roadmap

Status: **exploration, 2026-10-28; EM section decided 2026-11-04** (photon beams; FLUKA photonuclear through the interface, R1′/R7). `PAPER_FRAMING.md` still describes one paper (Parts A and B). This note checks whether a self-contained first paper can stand on what we have. That paper would cover Geant4 + FLUKA.CERN interface vs FLUKA for muon-collider MDI materials and would stop short of the MDI simulation. The note lists what that paper still needs, and starts the move from study figures to paper figures.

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
- Exiting neutrons: W 1.01–1.04 at ≥100 MeV and 1.074 at 50 MeV, attributed to Geant4's ≥20 MeV neutron elastic (R4, `W_ELASTIC.md`); BPE 0.98–1.01.
- Neutron track length: within 1%.
- Energy deposited:
  - W 0.973–1.007, with the 1 MeV gap attributed (NeutronHP inelastic drops W level energy);
  - BPE 0.96–1.01.
- Photons:
  - W 0.91–1.02 at ≥50 MeV;
  - BPE 0.96–1.05, with 100 MeV and the 50 MeV energy-deposit gap (0.958) attributed to CHIPS n-p elastic (confirmed in the slab, `W_ELASTIC.md` §6).
- BIB_v9 energy-weighted (`results/paper/bib_folded.csv`):
  - W: neutrons 1.049 ± 0.013, energy deposited 0.986, photons 1.04 ± 0.05;
  - BPE: 1.001 / 0.992 / 1.004.
  - The W neutron and photon numbers lean on the noisy W 1 MeV point (exiting n 1.18 ± 0.10, γ 1.5 ± 0.4); with `v114u` they were 1.035 / 1.016. Same physics within errors (`compare_capfix.py`), so quote them with their errors or flag the 1 MeV point.
  - **2026-11-09, FLUKA reference pooled with `wave2_ext`** (BPE 20 cycles per point, W 10, W 1000 MeV 20): W neutrons 1.054 ± 0.012, energy deposited 0.986, photons 1.030 ± 0.045; BPE 1.002 / 0.992 / 1.000. W 1 MeV: n 1.15 ± 0.10, γ 1.5 ± 0.4. Per point, BPE photons are now 0.9845–1.0287 (100 MeV 1.0287 ± 0.0166, 200 MeV 0.9900 ± 0.0133). Current numbers: `paper/notes/_claims_register.md`.

**The settings that close the gaps (the "recipe")**, each one measured:
- the interface, all hadrons, with coalescence and heavy-fragment flags off;
- NRESP71 [`BPE_SHARED_EXCESS.md`];
- capture isotope selected by cross section: the upstream fix (Geant4 PR #119 for Bugzilla #2782, unfixed in released 11.4.x) compiled in as a renamed copy, `NeutronHPCaptureDataPR119` (`G4FLUKA_CAPXS=pr119`) [`CAPTURE_ISOTOPE_BUG.md`; earlier grids used our `CaptureIsoSelectXS`, `W_DECAY_EDEP.md`];
- prompt scoring by decay type.

**Interface direction bug:** sized by A/B (+2–3.5% W exiting n on 11.2) and avoided by using 11.4.2 [`analyze_dirfix.py`].

**EM and photonuclear (γ/e⁻ beams, campaign `photonuc_v114u`; rerun with the upstream capture fix as `photonuc_v114p`, all 149 slab observables within 2σ of `photonuc_v114u`)** [`EM_SHOWER.md`]
- EM energy deposited: W 0.998–1.000; BPE 0.984–1.000.
- Exiting photons and e± current agree to ≤2.5%.
- **Photonuclear through the interface (R1′, adopted for the paper 2026-11-04; campaign `pnfluka_v114p`):** photonuclear interactions W 1.01–1.06, BPE 1.00–1.01; neutrons produced W 1.00–1.06, BPE 0.97–1.00. With Geant4's own photonuclear, W neutrons were 0.80–0.84 (11.4.2 de-excitation) and BPE 0.05–1.20; that arm is now the mechanism arm of figure `em_photonuclear_swap`.
- The paper's EM section is photon beams only. Electron beams are not rerun with the swap: in W their neutrons are those of a 1 GeV photon beam (0.807 vs 0.802 with Geant4 photonuclear; electronuclear <1% of vertex neutrons), and the interface does not act on e±. A native 11.4.2 EM grid is not run either: photonuclear and EM are identical between native and unified.

**Attributed residuals (stated, not fixed):**

| Residual | Attribution |
|---|---|
| BPE 100 MeV +6% p (+3% γ, +2% Edep in the current paper arm); BPE 50 MeV Edep −4% | CHIPS n-p elastic angular distribution. Confirmed in the slab 2026-11-14: elastic off in both codes takes all of these to ≈1 (`W_ELASTIC.md` §6) |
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
| R1 | **W photonuclear neutrons 0.80–0.84 with Geant4 photonuclear.** | **Superseded by R1′** (2026-11-04): the paper uses FLUKA photonuclear through the interface. The Geant4 de-excitation change stays a stated Geant4 finding (appendix), not a paper residual | The `G4DeexPrecoParameters` diagnostic build (optional, for the Geant4 report) |
| R1′ | **FLUKA photonuclear through the interface: adopted (2026-11-04).** The 11.4.2 interface backend has a photon path (cross section `pphcho_`, kproj 7; PHOTONUC common; final state `eventv_`); the shipped constructor registers hadrons only, and e± get a zero cross section, so electronuclear stays Geant4. | **Paper numbers: campaign `pnfluka_v114p`** (2026-11-04, local, 90/90): frozen paper binary `binaries/g4fluka114u` (md5 14f3acd99cf4), `CAPXS=pr119`, `G4FLUKA_PHOTONUC=fluka` + `UseGeneralProcess false`, `run_pnfluka_local.sh` (log checks as `run_g4_job.sh`), `analyze_emshower.py --campaign=pnfluka_v114p`. γ 15/50/200/1000 MeV, ratio to FLUKA: W interactions 1.009/1.058/1.024/1.014, neutrons produced 1.004/1.064/1.024/1.016; BPE interactions 1.002/0.997/1.005/1.001, neutrons 0.989/0.974/0.992/0.995. EM observables unchanged by the swap (photon/e± currents, shallow energy deposit within ~1σ). The swap also removes the BPE γ 50 MeV first-cm deposit excess (1.107 → 0.988: the ¹²C → 3α attribution, now measured) and brings the deepest W band from 0.83–0.92 to 1.00–1.07. All within 1.4σ of the earlier CaptureIsoSelectXS set (`pnfluka_test`, history). One intermittent init-time heap abort (W 200 s01), clean on rerun. | Open: (1) confirm with the interface authors that γ is a supported projectile; (2) the W γ 50 MeV +6% is attributed (R7). |
| R2 | BPE ¹²C → 3α (photonuclear) | Inferred (Fermi break-up limit, V11-03-19) | Same diagnostic build as R1 |
| R3 | W energy deposited −1 to −2% at ≥50 MeV; W photons 0.91 at 50 MeV | Plausibly the same NeutronHP inelastic level-energy loss as at 1 MeV, through cascade neutrons below 20 MeV | Run the `LowENeutronBudget` tally at W 200 MeV (`run_wdecay.sh g4 capxs 200`); compare the missing energy with the gap |
| R4 | W exiting neutrons +3–4% at 50–100 MeV (+7.4% at 50) | **Closed (user, 2026-11-14): attributed, 2026-11-13** (`W_ELASTIC.md`; all points complete 2026-11-14). It is Geant4's ≥20 MeV neutron elastic (`hElasticCHIPS`), which the interface does not replace. With elastic off in both codes, interface / FLUKA = 0.993 ± 0.022 / 1.003 ± 0.008 / 1.011 ± 0.005 at 50 / 100 / 200 MeV (from 1.074 / 1.039 / 1.020), and the depth ramp flattens. At 200 MeV a ~1% flat offset at 0.1–1 MeV remains. Mechanism measured on 2 mm W (campaign `wthin`): the elastic yield agrees at 50 MeV, but CHIPS's mean (1 − cos θ) is 0.67 / 0.73 / 0.70 of FLUKA's at 50 / 100 / 200 MeV. FLUKA's smooth tail beyond 30° carries about half its deflecting weight. No shipped Geant4 model matches: LHEP ≈ CHIPS, and DiffuseElastic overshoots with the wrong shape. Edep unaffected. Decision: attribute, not tune; the shipped configuration stays the baseline | **Data check done 2026-11-14** (`W_ELASTIC.md` §5): ²⁰⁸Pb at 96 MeV (EXFOR 22987004, 10–60°). On ∫(1 − cos θ) dσ the data lie between the codes: FLUKA 1.46×, CHIPS 0.74×. Beyond 30°, FLUKA 2.4× high (structureless tail) and CHIPS ~3× low. So both codes miss in opposite directions and the true W attenuation is in between. Optional: 65 MeV Pb set (Hjort 1994) for energy dependence |
| R5 | CHIPS n-p elastic: which code is right? | Deferred. The attribution itself is now confirmed in the BPE slab (2026-11-14, `W_ELASTIC.md` §6). Whether correctness experiments appear in the paper is the user's call (2026-11-14) | Compare both with published n-p dσ/dΩ at 50/100/200 MeV. This would be the paper's only contact with measured data, and it is cheap. |
| R6 | **W exiting-photon spectrum shape:** 0.72–0.86 at 1–2 MeV, 1.17–1.30 at 2–4 MeV, at every W beam energy ≥50 MeV (`spectra_photon`) | **Accounted, 2026-11-03** (`W_PHOTON_SPECTRUM.md`, local runs). Geant4's capture cascade (`nRadCaptureHP`): 4.43 vs FLUKA 5.95 γ per capture at the same energy, so harder (production 0.52 at 1–2 MeV, 1.27 at 2–4 MeV). Folded through the exiting photons by production energy, it reproduces the band ratios within ≈1–2σ. The interface's ≥20 MeV γ are 1.00 of FLUKA's (Corrected 2026-11-09: true at 50 and 200 MeV only, 0.994–1.014; at 1000 MeV the bands are 0.973–1.001, totals 0.977 / 0.979, `results/wphotsrc/analysis.txt` row `had>=20`. Reweighting it moves exiting photons by ≤0.3%, so the attribution stands. `paper/notes/_conflicts.md` K5.). Geant4 problem, below the interface; no switch. Open: the integrated 0.1–20 MeV count is predicted 2–4% lower than measured (0.93 vs 0.97); inelastic <20 MeV γ energy is 0.80× FLUKA's | One paragraph and a band table in the residuals section; cite with the capture-isotope item |
| R7 | **W photonuclear interactions +1.4–5.8% at γ ≥50 MeV (with the swap)** | **Attributed, 2026-11-04 [M], zero compute** (`pnfluka_v114p/analysis.txt` table [3]): interactions per photon track length in the giant-resonance band (10–25 MeV, ≥90% of interactions) agree, σ_eff 1.018 / 1.004 / 0.996 at 50 / 200 / 1000 MeV; Geant4 has more photon **track length** in that band, 1.042 / 1.027 / 1.024 (1.003 at 15 MeV, where the beam itself is the band). So the excess is the EM shower delivering 2–4% more GDR-energy photon path, not the interface cross section; neutrons per interaction agree (GDR band 0.986 at 50 MeV). Same direction as the W depth-shape residual (Geant4 deposits +5–8% at 5–12 cm at 50 MeV, `em_depth_profile`); EM open item 1 in `EM_SHOWER.md` | The EM-side cause (bremsstrahlung spectrum / μ(E)) is the open W shower-shape item; not a photonuclear residual |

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
| `em_photonuclear_swap`: photonuclear interactions and neutrons produced vs photon energy, W \| BPE; Geant4 photonuclear (grey, mechanism arm) vs FLUKA photonuclear through the interface (blue) | `pn_source.png`, `em_observables.png`, `pn_budget.png` | **Draft done 2026-11-04** (`paper_figures_em.py`) |
| `em_depth_profile`: (1/E0) dE/dz, γ 50/200/1000 MeV, W and BPE, ratio panels (W: 300 scoring bins, merged ×3 / ×15 past 5 / 15 cm) | `edep_depth.png` | **Draft done** |
| `em_neutron_leakage`: neutrons leaving the slab (all faces), E dN/dE per photon, γ 50/200/1000 MeV | `vertex_n_spectrum_W.png` | **Draft done** |
| `em_summary.csv`: table for the text (energy deposited, BPE photon / e± current, source terms) | `em_observables.png` | **Done** |
| Appendix: why Geant4 photonuclear falls short (budget, W multiplicity, ¹²C → 3α), attenuation μ table, e⁻-beam EM results | `photonuc_v114p/figures/*` | To do (restyle) |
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
