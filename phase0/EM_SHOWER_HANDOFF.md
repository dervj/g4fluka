# EM showers in W and BPE: handoff brief

Start a new chat from this file. It sets the framing, the fixed configuration, the runs and the goals, so the study doesn't have to be rebuilt from the ground up. Read the files it points to before running anything.

## The study and where this fits

**The paper** (`PAPER_FRAMING.md`; read it first) is one paper:
- **Part A** compares Geant4 with the FLUKA.CERN interface against standalone FLUKA 4-5.2 on slabs: W 50 cm and BPE 10.5 cm, neutron beams from 0.1 MeV to 1 GeV.
- **Part B** builds a FLUKA-matched Geant4, applies it to a FLUKA→Geant4 handoff at the muon-collider tungsten nozzle (MDI), and measures a Celeritas speed-up.

**Rules:**
- **Interface only.** Compare the Geant4+FLUKA interface build against FLUKA. Native Geant4 is out of scope: don't investigate it or comment on it (memory: interface-only scope).
- **Attribute, don't judge.** Attribute every difference to a mechanism. The paper doesn't say which code is right. This study may ask, but must label any such conclusion as its own.
- **One configuration.** The user wants a unified framework, not a different setting per case. Use the configuration below for everything. Add a variant only when a specific question needs it, and ask the user first.

**Why this study.**
- **What's covered so far.** The neutron-beam slab study is done, including the unified-configuration grid (campaign `v114u`, OSPool cluster 42755568, analysed 2026-10-28; `W_DECAY_EDEP.md`, `PAPER_FRAMING.md`). Its results are settled as attributions; don't reopen them.
- **What's missing.** Neutron beams don't test EM showers or photonuclear physics. In the nozzle, TeV electrons from muon decays shower in W, and most BIB neutrons come from photonuclear reactions in those showers.
- **The goal.** This contained study covers that physics on the same slabs, before the MDI work. With it, all the major processes involved will have been compared.
- **The user's direction.** EM shower validation belongs either here (slab level) or in the MDI part of the paper (geometry-dependent). Do the slab-level part here.

## Fixed configuration

| | |
|---|---|
| Geant4 | 11.4.2 (LCG_110a), FLUKA.CERN interface for all hadrons (`interface_allhad`, coalescence and heavy-fragment evaporation off) |
| Config name | `allhad_c0h0_v114u` (`make_jobs.py`; g4opts `g4v114,v114u,nresp71,capxs`) |
| What it sets | NRESP71 on; capture isotope chosen by cross section (`CaptureIsoSelectXS`, `G4FLUKA_CAPXS=hp`); RadioactiveDecay **on** |
| Binary | `build_g4v114u/g4fluka`, md5 `d7132382e370…`, staged on OSDF as `g4fluka114u_d7132382e370` (`g4.sub` G4V114U branch). Use it as is; don't rebuild or restage. It was built from the source at `d16d91b`. The only later source change (`97ad82f`) adds the diagnostic `LowENeutronBudget_*.csv` tally, so the physics is identical, but job provenance will show the newer commit with this binary's md5. |
| Prompt vs total | Every FLUKA-matched scorer has a prompt-only copy (`Bdx<X>Prompt_*.csv`, `EdepPrompt_Zproj_*.csv`, `NeutFluxPrompt_Zproj_*.csv`). The usual files are totals. The FLUKA reference has no RADDECAY, so **compare prompt files to it**. "Delayed" = descended from a radioactive decay of a ground-state nucleus (`TrackingAction.hh`); isomeric transitions count as prompt. |
| FLUKA | 4-5.2, plain `DEFAULTS PRECISIO` template (`fluka_reference/input/slab_neutron.inp.template`). For this study the photonuclear campaign's MAIA-form cards are already in its FLUKA runs: `PHOTONUC` (all materials), `ELECTNUC`, `MUMUPAIR`. |

Background on how this configuration came about: `W_DECAY_EDEP.md`. Its update section covers the decay-type tagging, the two capture defects and the validation.

## What is already known (don't redo)

From the photonuclear study (11.2.0 builds; memory: photonuclear study findings; `PHOTONUCLEAR_HANDOFF.md`; `results/photonuc_summary.csv`, `results/photonuc_spectra.txt`):

1. **Geant4 11.2.0 dropped photonNuclear above 100 MeV** through `G4GammaGeneralProcess`. Fixed in 11.2.1, so 11.4.2 is unaffected.
2. **W photonuclear cross section.** Geant4's G4PARTICLEXS 4.x `GammaNuclearXS` has the W giant-dipole-resonance peak at about 2× FLUKA (875 vs ~435 mb), which gave 2.2× FLUKA's interactions in 2–5 GeV e⁻ showers. With CHIPS (`G4PhotoNuclearCrossSection`, the `pnxs` variant), interactions match FLUKA: 139.7k vs 139.3k at 5 GeV, 110.8k vs 111.3k at 2 GeV. **Since 11.3, `G4GammaNuclearXS` routes Z=74 to CHIPS**, so 11.4.2's default should match without `pnxs`. Not yet shown: this is goal 1.
3. **BPE photonuclear** (boron 9× at 15 MeV, carbon 1.65× at 50 MeV) is a cross-section difference with no Geant4 switch (custom data only). It is open, and BPE is a minor photonuclear target for the nozzle.
4. **Model residuals in W:** the FLUKA giant-resonance (n,2n) fraction is 9–14% vs Geant4's 0.2–11%; FLUKA emits more protons. Geant4's 7–9% zero-neutron W interactions are bookkeeping, not a source difference.
5. **Electronuclear** (2026-10-27, W 5 GeV e⁻, 11.2): 0.64% of hadronic interactions and 0.72% of neutrons in Geant4; 0.77% and 0.67% in FLUKA. It is negligible beside photonuclear, as the equivalent-photon picture predicts.
6. **The e± fluence tally is not usable for a comparison.** Geant4's 1/cosθ weight (floor `kMinCos` = 1e-3 in `SteppingAction.cc`) inflates grazing crossings. For BPE neutron beams the e± *current* agrees to 1.00–1.04 (`results/elec_current/`, `compare.py`, FLUKA rerun with current USRBDX). Compare e± **current**, or fluence restricted to cosθ > 0.1 in both codes. Photons are unaffected.
7. **Celeritas** is paused and not part of this study (`CELERITAS.md`). Its missing photonuclear and electronuclear handling is why this Geant4-only baseline matters later.
8. **Neutron-transport defects attributed in the neutron-beam study** (`W_DECAY_EDEP.md`). They also act on photonuclear neutrons once they slow down:
   - the capture-isotope selection (fixed by the configuration);
   - Geant4's NeutronHP inelastic final state on W, which drops the residual-level energy (46–123 keV W levels) in ~13% of interactions. At 1 MeV that is −2.7% of energy deposited, and no switch exists;
   - n–p elastic angular distributions (CHIPS, not swapped).

   If W energy deposited in the showers comes out ~1% low, check this before looking for EM causes. The `LowENeutronBudget_*.csv` tally exists in the source but not in the staged binary.
9. **Statistics.** Photon exit tallies vary 2–3% seed to seed (heavy-tailed 1/cosθ weights). A 5-seed standard error underestimated this at BPE 1 GeV, where a ~3σ shift vanished with 10 more seeds. Use ≥10 seeds, or check by rerunning, before attributing a photon difference under ~5%.

## Goals

1. **Photonuclear source on 11.4.2, unified configuration, no variants.** Per point:
   - interactions and vertex neutrons per primary, vs FLUKA;
   - neutrons per interaction by projectile class (γ, e⁻, e⁺) and energy band;
   - effective cross section per projectile-energy bin;
   - neutron leakage by face and energy band.

   Expectation from item 2: W ≈ 1 (as the `pnxs` variant gave); BPE unchanged from the 11.2 numbers.
2. **Electronuclear share on 11.4.2.** The e⁻/e⁺ classes in the vertex tallies; expect about 0.7%.
3. **Slab-level EM observables vs FLUKA:**
   - energy deposited (total and depth profile, prompt);
   - exiting photons (spectrum, prompt);
   - exiting e±, as current.
4. **EM transport thresholds.** FLUKA's `EMFCUT` cards are commented out in the template, so it runs PRECISIO defaults; Geant4 uses a 0.1 mm range cut (`SetDefaultCutValue`).
   - Read the actual thresholds from the FLUKA `.out` (EMF thresholds per region) and the Geant4 log (production cuts table per material).
   - State whether they differ enough to matter for goal 3. If a matched-threshold run is needed to attribute a difference, propose it to the user before running it.
5. **Attribution.** Each difference larger than its error gets a mechanism or is listed as open.

## Runs

**Geant4** — new campaign, e.g. `photonuc_v114u`:
- the photonuclear campaign's grid (`PN_GRID` in `make_jobs.py`) with the single config `allhad_c0h0_v114u`;
- the same job sizes;
- beams: W γ 15/50/200/1000 MeV, W e⁻ 2/5 GeV, BPE γ 15/50/200/1000 MeV, BPE e⁻ 2/5 GeV.

**FLUKA:**
- **Reuse** the `photonuc` campaign's FLUKA jobs (`results/photonuc/fluka_flukapn_*`, 5 cycles each). They already score every slab tally plus the photonuclear tallies, with photonuclear and electronuclear on.
- **Exception:** the photonuc FLUKA USRBDX are fluence (WHAT(1)=99), so goal 3's e± current needs FLUKA reruns with current USRBDX at the e⁻ points, as `results/elec_current/` did.
  - `flukapn` is still staged (`flukapn_3258e691ad9a`); `fluka.sub` and the `flukapn` config handle it.
  - Check with the user before submitting new FLUKA jobs.

**Tooling:**
- Add the campaign to `make_jobs.py` next to `CAMPAIGNS["photonuc"]`. Particle tags: `gamma`; `em` for e⁻.
- `make_jobs.py <campaign>` writes `jobs/<campaign>_g4v114u.txt`. Submit with `condor_submit g4.sub JOBLIST=jobs/<campaign>_g4v114u.txt G4V114=1 G4V114U=1`; dry-run first (`condor_submit -dry-run /dev/stdout ...`).
- `make_jobs.py` refuses to run with uncommitted tracked non-CSV changes. The user has an uncommitted `phase0/plot_wave2.py`. **Never commit it.** Set it aside with `git stash push phase0/plot_wave2.py`, run `make_jobs.py`, `git stash pop`, and check the md5 is unchanged.
- `run_v114m_local.py` (local runs through the job wrapper) only handles neutron beams. Extend it if local photon/electron runs are wanted; small W γ points are cheap locally.
- `run_g4_job.sh` already checks, from the log: the beam particle, the gamma-nuclear cross-section dataset (expects `GammaNuclearXS` unless `pnxs`), NRESP71, capxs, and RadioactiveDecay registered.
- Analysis: `analyze_photonuc.py --campaign=<name>` groups one campaign's jobs with FLUKA as the reference. Its `groups_for()` reads a single campaign, so extend it to take the FLUKA jobs from `photonuc` (e.g. a `--ref=photonuc` option). Slab observables: `analyze_wave2.py`'s `collect()`. For jobs with prompt-only scorers it keys the prompt sample as the config (`allhad_c0h0_v114u`) and the decay-included one as `allhad_c0h0_v114u_total`, so compare the plain key with FLUKA. `collect()` handles neutron-beam tags only, so particle-beam tags need the same extension as `analyze_photonuc.py`'s `TAG_RE`.

**Cost:** for photon beams on W, e±/γ take 95–98% of Geant4 CPU time, so the e⁻ points dominate. The 11.2 campaign's job sizes ran fine on OSPool.

## Definition of done

- **Write-up:** `phase0/EM_SHOWER.md`, with per-point tables (11.4.2 unified vs FLUKA; 11.2 numbers as context only), attribution, and open items.
- **Paper framing:** update `PAPER_FRAMING.md`. The rows "W photonuclear: bug above 100 MeV, cross section 2×", "BPE photonuclear" and "EM showers in W (production cuts, thresholds)" change from Gap/partial to measured, and the order-of-work item 2 too.
- **Memory:** add a note pointing to the write-up.
- **Commits:** locally on branch `phase0`; never push. Commit only your own files.

## Practicalities

- **Paths:** repo `/scratch/jdervan/flukastudy/g4fluka` (study files in `phase0/`); FLUKA `/scratch/jdervan/flukastudy/fluka4-5.2`; FLUKA reference inputs and user routines `/scratch/jdervan/flukastudy/fluka_reference` (photonuclear tally build `user/photonuc/`).
- **Environment:**
  - Geant4: `source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh`.
  - Interface mode needs `FLUKA_PATH`, `FLUKADATA`, `PATH` (fluka4-5.2) and `G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0`, or it silently runs stock FTFP_BERT_HP. `run_g4_job.sh` sets them and checks.
  - FLUKA runs in a clean shell: the interface environment breaks `rfluka`.
- **The OSPool project area** (`/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy/`) is kept clean on purpose. It holds only the FLUKA runtimes, `flukapn_3258e691ad9a` and `g4fluka114u_d7132382e370`. Don't stage new binaries without the user's agreement. Remove anything you stage once it's no longer needed (frozen copies go in `phase0/binaries/`). `flukapn` can be removed when this study is done, if no further FLUKA photonuclear runs are planned.
- **Don't touch:** shared build directories (`build_fluka`, `FlukaInterface*`, `fluka4-5.2`), the staged binaries, or the `v114u` results.
- **Unrelated uncommitted files** (`plot_wave2.py`, CSVs under `interfacediag/` and `procdiag/`) belong to the user. Leave them alone.
