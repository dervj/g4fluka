# W prompt energy-deposit gap: a Geant4 capture-isotope defect plus decay-off side effects

This answers the open item "W energy deposited, prompt-only, 0.94–0.98" from `PAPER_FRAMING.md` (brief: `W_DECAY_EDEP_HANDOFF.md`). With RadioactiveDecay off (campaign `v114m`), interface / FLUKA W energy deposited drops from ≈1.00 to 0.94–0.98.

**Result.** The gap has three parts. All the numbers below are interface / FLUKA, for W energy deposited at 0.1 MeV.

1. **Capture isotope mix (−0.029). This is a Geant4 defect, not a FLUKA effect.**
   - Stock FTFP_BERT_HP pairs the `nRadCaptureHP` model with the `G4NeutronHPCaptureData` cross section.
   - That class returns the *element* cross section for every isotope.
   - So Geant4 picks the capturing isotope by abundance, not by cross section × abundance.
   - Natural W then captures too little on ¹⁸³W (S_n 7.41 MeV) and too much on ¹⁸⁶W (S_n 5.47 MeV), and loses 0.18 MeV per capture.
   - Fix: `CaptureIsoSelectXS` keeps the stock capture rate and chooses the isotope by abundance × per-isotope cross section (see the update at the end; the first version, which added `G4NeutronHPCaptureXS` outright, broke thermal hydrogen capture).
2. **Decay-off removes prompt energy (−0.009).**
   - Geant4's capture cascade leaves the ¹⁸³ᵐW (5.3 s) and ¹⁸⁵ᵐW (100 s) isomers and some sub-µs excited W states to RadioactiveDecay.
   - `/process/inactivate RadioactiveDecay` therefore also drops their de-excitation.
   - FLUKA's capture cascade emits that energy promptly.
3. **Decay energy (+0.042 in stock Geant4).**
   - This is β⁻/EC decay of ¹⁸⁵W, ¹⁸⁷W and ¹⁸¹W. The FLUKA reference does not score it.
   - In the stock default it cancels parts 1 and 2, which is why the default sat at ≈1.00.

With the capture fix and a 1 h scorer time cut instead of decay-off, W energy deposited at 0.1 MeV is **0.998** of FLUKA. With decay on in both codes it is **1.003**. At 200 MeV the same steps take 0.967 to 0.980–0.991 (prompt) and 0.989 (both decay-on). A ~1% residual remains there that capture and decay do not explain.

**Reproduce.**
- Runs: `run_wdecay.sh` (local; 0.1 MeV ≈ 3 min, 200 MeV 20k events ≈ 50 min on a busy node).
- Binary: `../build_wdecay/g4fluka`, built by `../build_wdecay.sh`. That script uses the production link line but never runs `make` in the shared interface directory.
- Analysis: `analyze_wdecay.py`, which writes `results/wdecay/analysis.txt`.
- FLUKA capture tally: `../fluka_prodtally/run_captally2.sh` (`build_cap2/captally2.f`).
- Date: 2026-10-27.

## Check 1: the capture isotope mix

### FLUKA side: pointwise, read directly

- **Data treatment.** The reference `.out` lists W under "Low energy neutron Point Wise materials": JEFF-3.3 at 296 K, natural composition (¹⁸⁴W 0.306, ¹⁸⁶W 0.284, ¹⁸²W 0.265, ¹⁸³W 0.143, ¹⁸⁰W 0.001). The `LOW-PWXS … VACUUM` card makes pointwise the default for all materials. So there is no group-wise treatment and no self-shielding question.
- **Tally.** `captally2.f` extends `captally.f`. It reads the target isotope from COMMON RESNUC (`IBRES`−1) for each capture, and histograms the neutron energy at capture by isotope.
- **Isotope agrees with S_n window.** The RESNUC isotope matches the old S_n-window inference on all 33,895 captures: the crosstab is diagonal. FLUKA's level-scheme cascade sums to S_n + E_n, so the window method was sound.
- **Where captures happen.** 98.4% of captures happen at 10–100 keV and 1.6% at 1–10 keV. Nothing is thermal: a 0.1 MeV beam barely slows down in W.

### The data are the same

The G4NDL 4.7.1 and FLUKA JEFF-3.3 capture cross-section files are numerically identical for all W isotopes. The files differ only in compression.

Lethargy-averaged over 10–100 keV:

| Isotope | ¹⁸²W | ¹⁸³W | ¹⁸⁴W | ¹⁸⁶W |
|---|---|---|---|---|
| σ_γ (b) | 0.302 | 0.539 | 0.213 | 0.167 |
| abundance × σ share | 0.296 | 0.285 | 0.241 | 0.176 |

### Geant4 side: selection by abundance

A standalone 11.4.2 test builds FTFP_BERT_HP on G4_W and calls the `nCapture` data store's `SampleZandA` 200k times per energy. At thermal, 10 eV, 1, 5, 30 and 100 keV, the selected shares equal the natural abundances (¹⁸²W 0.265, ¹⁸³W 0.143, ¹⁸⁴W 0.306, ¹⁸⁶W 0.283).

Every isotope gets the same cross section from `NeutronHPCaptureXS`. At thermal that is 18.34 b, the abundance-weighted element value. The per-isotope values are 20.3 b for ¹⁸²W and 1.73 b for ¹⁸⁴W.

The cause, in the 11.4.2 source:
- `G4NeutronPHPBuilder::Build(G4NeutronCaptureProcess*)` registers `G4NeutronRadCaptureHP` with `G4NeutronHPCaptureData`.
- `G4NeutronHPCaptureData::GetIsoCrossSection` ignores its Z and A arguments and returns `GetCrossSection(dp, element, T)`, i.e. the element value.
- `G4CrossSectionDataStore::SampleZandA` weights isotopes by `GetIsoCrossSection`, so the weights reduce to abundance.
- `G4NeutronRadCaptureHP::ApplyYourself` captures on `theNucleus` as given.
- The older `G4ParticleHPCapture` model re-selected the isotope internally from per-isotope data, which hid the problem. `nRadCaptureHP` does not.
- The element capture *rate* is correct: captures per primary are 0.339 in Geant4 and in FLUKA.

**The first fix (`G4FLUKA_CAPXS=hp`, superseded; see the update at the end).** `g4fluka.cc` registered a `CaptureIsoXS` physics constructor last. It added `G4NeutronHPCaptureXS` (`G4CrossSectionHP`: same G4NDL files, real per-isotope values) on top of the capture data store. The standalone test then gives cross-section-weighted shares, for example 0.299 / 0.289 / 0.234 / 0.176 at 30 keV. The element cross section is unchanged at keV energies; it is +3% at thermal, from Doppler broadening. For hydrogen it is −60% at thermal, which the validation found (update at the end). The W numbers in Checks 1–3 come from this version and are unaffected, since W captures happen at keV energies.

### In the slab (W 0.1 MeV, `v114` seeds s01)

Each cell is share of captures / gamma MeV per capture.

| | Captures/primary | MeV/capture | ¹⁸²W | ¹⁸³W | ¹⁸⁴W | ¹⁸⁶W |
|---|---|---|---|---|---|---|
| FLUKA (captally2) | 0.339 | 6.279 | 0.279 / 6.26 | 0.235 / 7.48 | 0.278 / 5.83 | 0.205 / 5.54 |
| Geant4 stock | 0.339 | 6.033 | 0.264 / 6.13 | 0.142 / 7.38 | 0.310 / 5.81 | 0.283 / 5.52 |
| Geant4 capXS | 0.338 | 6.210 | 0.281 / 6.12 | 0.237 / 7.37 | 0.277 / 5.81 | 0.202 / 5.52 |

- **Shares.** With the fix, the shares match FLUKA to within 0.006.
- **Remaining 0.07 MeV per capture.** This is in the per-isotope sums: ¹⁸²W gives 6.13 in Geant4 vs 6.26 in FLUKA.
  - About 25% of ¹⁸²W captures end in the 309 keV ¹⁸³ᵐW isomer, and Geant4 leaves it to RadioactiveDecay.
  - 0.0242 ¹⁸³W[309.492] decays per primary against 0.095 ¹⁸²W captures.
  - That is 0.08 MeV of ¹⁸²W-capture energy that doesn't show at the vertex.
  - It is part 2 below.

## Check 2: Geant4 energy deposited by time and decaying nuclide

The `MeshSD` slab deposit is split by post-step global time and written to `EdepTime_*.csv`, along with RadioactiveDecay steps by nuclide.

Each Edep cell is the fraction of the arm's total / interface/FLUKA. The last two columns apply cuts to the decay-on arms.

| W 0.1 MeV | Total | < 1 µs | 1 µs–1 s | 1 s–1 h | > 1 h | Cut at 1 s | Cut at 1 h |
|---|---|---|---|---|---|---|---|
| Stock, decay on (= `v114`) | 1.0117 | 0.9444 | 0.0098 | 0.0041 | 0.0417 | 0.965 | 0.970 |
| Stock, decay off (= `v114m`) | 0.9607 | 0.9913 | 0.0087 | – | – | | |
| capXS, decay on | 1.0293 | 0.9557 | 0.0104 | 0.0039 | 0.0300 | 0.995 | **0.998** |
| capXS, decay off | 0.9892 | 0.9909 | 0.0091 | – | – | | |

Statistical errors are 0.001–0.003, from 5 seeds × 100k. The stock arm reproduces grid `v114` exactly (1.0117), so the private build's physics matches production.

- **A 1 µs cut is not prompt-only.** Even with decay off, 0.9% of the deposit arrives after 1 µs, from slow-neutron captures in 50 cm of W.
- **Decay-off removes prompt energy.** Decay-on below 1 s exceeds decay-off by 0.005 in both arms. Those are RadioactiveDecay steps of sub-second excited states the cascade stopped on: W183[453] (0.19 µs), W181 and W184 levels (0.1–12 µs), W187[77–410] (1–2 µs).
  - Below 1 h it exceeds decay-off by a further 0.004. That is the ¹⁸³ᵐW (309 keV, 5.3 s) and ¹⁸⁵ᵐW (197 keV, 100 s) isomer chains.
  - FLUKA counts all of this as prompt; the per-isotope sums above show it.
- **What stays above 1 h** is only ¹⁸⁵W (75 d, β⁻ Q 0.431 MeV), ¹⁸⁷W (24.0 h, β⁻ Q 1.312 MeV with 686/480/134 keV gammas), ¹⁸¹W (121 d, EC) and their daughters' levels. Half-lives and Q values are from G4 RadioactiveDecay 6.1.2 (`z74.a185`, `a187`, `a181`).
  - Per capture this is 0.258 MeV in stock and 0.189 MeV with capXS. Stock is higher because it overweights ¹⁸⁶W, and so ¹⁸⁷W.
- **Decay counts follow captures.** ¹⁸⁵W decays per primary (0.093) equal ¹⁸⁴W captures, and ¹⁸⁷W decays (0.068) equal ¹⁸⁶W captures.

So the 1 h cut is the prompt-only definition that matches FLUKA at 0.1 MeV. `/process/inactivate RadioactiveDecay` is not.

## Check 3: FLUKA with RADDECAY on W

The arm `run_wdecay.sh fluka evrd` uses one cycle and the same seed as the `ref` arm. It adds:
- `PHYSICS EVAPORAT`;
- `RADDECAY 2`;
- `DCYSCORE -1` on the USRBDX range BdxNeut…BdxElec, and on USRBIN EdepSlab.

| | 0.1 MeV (500k) | 200 MeV (100k) |
|---|---|---|
| Local ref / wave2 reference | 1.0007 | 0.9998 |
| RADDECAY / ref, energy deposited | 1.0258 | 1.0241 |
| RADDECAY / ref, photons | 1.16 (photons ≈ 0 at 0.1 MeV) | 1.07 |

- **FLUKA's decay energy at 0.1 MeV** is 0.158 MeV per capture, against Geant4 capXS's 0.189. The 0.03 MeV difference is 0.4% of the deposit and was not chased further.
- **Like for like with decay on in both codes:**

| | 0.1 MeV | 200 MeV |
|---|---|---|
| Geant4 stock, decay on / FLUKA RADDECAY | 0.986 | 0.980 |
| Geant4 capXS, decay on / FLUKA RADDECAY | **1.003** | **0.989** |

## 200 MeV (interface; 5 seeds × 20k)

| | Energy deposited / FLUKA |
|---|---|
| Stock, decay on (= `v114`) | 1.0032 |
| Stock, decay off (= `v114m`) | 0.9674 |
| capXS, decay on | 1.0126 |
| capXS, decay off | 0.9798 |
| capXS, decay on, cut at 1 s / 1 h | 0.984 / 0.991 |

- **The capture fix** is worth +0.012 here, less than at 0.1 MeV because capture carries a smaller share of the deposit.
- **The time cut is ambiguous here.** The 1 s–1 h window (0.0066) now also holds short-lived spallation products, which the FLUKA reference doesn't score. The mean decay time of W183[309] rises to 2000 s, fed by Ta/Re parents.
- **Residual.** The like-for-like decay-on ratio (0.989) and the prompt range (0.980–0.991) agree on a ~1% residual at 200 MeV that is not capture or decay. It is not investigated here.
- **Photons** have ±0.03–0.05 errors with 20k events and are not interpreted.

## What this means for the paper

- **The current row is a cancellation.** "W energy deposited 0.99–1.01; 11.4 capture model fixed 11.2's shortfall" combines a ~4% capture-isotope shortfall, partly cancelled by ~4% of decay energy FLUKA doesn't score, with decay-off also removing ~1% of real prompt energy.
  - The 11.4 capture model is right per isotope: each sits on its S_n, less any isomer energy.
  - The isotope *selection* that feeds it is wrong.
- **The defect is in stock Geant4 11.4.2 FTFP_BERT_HP**, which the interface inherits below 20 MeV. Because it is outside the FLUKA swap, it belongs in the paper's "Geant4 defaults" list next to NRESP71 and RadioactiveDecay. The switch is `G4FLUKA_CAPXS=hp` (`CaptureIsoSelectXS`).
  - It affects any multi-isotope element whose isotopes' capture cross sections differ.
  - BPE (H, B, C) is barely affected: ¹⁰B is (n,α), and H and C are near-monoisotopic. This is not tested.
- **`v114m`'s decay-off is not a clean prompt-only definition in W.** It is probably fine in BPE, where there are no relevant isomers, but that is not tested either.
- **The 2026-10-15 lead is superseded.** It suspected FLUKA's W treatment. FLUKA is pointwise and selects isotopes by cross section; the FLUKA reference needs no rerun.

**Rerun (superseded by the unified configuration below).** A W grid with `G4FLUKA_CAPXS=hp` and decay **on** would give both prompt-only numbers (time cut) and decay-on totals from the same jobs, because `EdepTime_*.csv` is now always written. It needs OSPool (W ≥ 50 MeV, slowest jobs ≈ 4 h). The decay-on comparison also needs FLUKA RADDECAY reference runs at the same energies. The time cut is exact at low energy and ambiguous by up to ~0.7% at 200 MeV (1 s vs 1 h). The FLUKA decay-on comparison avoids that choice.

**Other notes.**
- One `capxs` 200 MeV job (s04) aborted once at start-up with a glibc heap assertion. It reran cleanly with the same seeds; the crashed copy is kept in `results/wdecay/g4/crash_W_200MeV_capxs_s04_try1/`.
- Interpretation: the brief's working hypothesis (prompt shortfall from the isotope mix plus unscored decay energy) holds in size. Its assumed mechanism (FLUKA's W treatment) and its assumption that decay-off is clean do not.

## Update 2026-10-27: the unified configuration and its validation

**Decision (with the user).** One Geant4 configuration for every material and energy, no per-material switches:
- interface for all hadrons;
- NRESP71;
- the capture-isotope fix;
- RadioactiveDecay **on**.

"Prompt" is decided at scoring time by **decay type**, not by time or a physics switch:
- **Delayed:** a track that descends from a RadioactiveDecay of a *ground-state* nucleus (β, EC, α), including the daughter's excited levels.
- **Prompt:** everything else, including isomeric transitions (¹⁸³ᵐW, ¹⁸⁵ᵐW and the sub-µs levels).

**Why not a time cut.** ¹¹C (20.4 min) and ¹⁰C (19 s) in BPE overlap with ¹⁸³ᵐW (5.3 s) and ¹⁸⁵ᵐW (100 s) in W. No single time cut removes the β⁺ line in BPE while keeping the W isomer energy.

**Implementation** (commits `c824ae0`, `3837a0f`):
- `TrackingAction` sets the tag.
- Every FLUKA-matched scorer has a prompt-only copy: `Bdx<X>Prompt_*.csv`, `EdepPrompt_Zproj_*.csv`, `NeutFluxPrompt_Zproj_*.csv`. The usual files stay the totals.
- Config `allhad_c0h0_v114u` (g4opts `g4v114,v114u,nresp71,capxs`), binary `build_g4v114u.sh`.
- `run_g4_job.sh` fails a job unless the log shows the capture fix leading the nCapture cross-section list, NRESP71 on, and RadioactiveDecay registered.
- Campaigns: `v114u_val` (local) and `v114u` (grid; `g4.sub` G4V114U branch not staged).

**The validation caught a second Geant4 defect.**
- The first capture fix added `G4NeutronHPCaptureXS` on top of the stock data set. That made it supply the element capture *rate* as well as the isotope weights.
- Its thermal Doppler treatment underestimates capture on light nuclei. In G4_POLYETHYLENE, H capture is 0.134 b vs 0.332 b (stock, = evaluated) at 0.0253 eV, and 0.14 vs 1.67 b at 0.001 eV. Above ~1 eV the two agree.
- In BPE that cut hydrogen captures by 17%, and so the 2.22 MeV line: prompt photons at 200 MeV came out 0.933 vs `v114m`'s 0.985. Only the 2–5 MeV bands were low; the 0.511 MeV band was fine.

**The corrected fix: `CaptureIsoSelectXS`** (`include/CaptureIsoSelectXS.hh`).
- The element capture rate is the stock `G4NeutronHPCaptureData` value.
- The isotope is chosen by abundance × `G4NeutronHPCaptureXS` per-isotope cross section, evaluated at 0 K (Doppler off for the weights). With Doppler on, that bias overweights ²H about 400×.
- Standalone check (`isosel`, G4_W and G4_POLYETHYLENE, 0.001 eV–10 keV):
  - element rates equal stock;
  - W shares follow cross section (thermal: ¹⁸⁶W 0.59, ¹⁸²W 0.29, ¹⁸³W 0.08, ¹⁸⁴W 0.03, as the JEFF values give);
  - ²H takes essentially no captures.

**Validation, `v114u_val`, rerun with the corrected fix** (local, through `run_g4_job.sh`; 5 seeds each, 100k events, W 200 MeV 20k; `analyze_v114u_val.py` → `results/v114u_val/analysis.txt`). The first attempt is kept in `results/v114u_val_try1/`.

| Point | Criterion (fixed before the runs) | Result |
|---|---|---|
| BPE 10 MeV | Prompt photons = `v114m` (0.990 ± 0.006) | 0.985 ± 0.004 |
| BPE 200 MeV | Prompt photons = `v114m` (0.985 ± 0.012) | 0.997 ± 0.039 |
| W 0.1 MeV | Prompt energy deposited ≈ 0.998 | **1.000 ± 0.001** |
| W 0.1 MeV | Total / FLUKA RADDECAY ≈ 1.003 | 1.006 |
| W 200 MeV | Prompt energy deposited 0.98–0.99 | 0.986 ± 0.001 |
| W 200 MeV | Total / FLUKA RADDECAY ≈ 0.989 | 0.989 |
| all | Prompt neutrons and track length = totals | delayed share 0.0000 |

- **Delayed shares of the totals.** BPE 200 MeV photons 0.22 (the ¹¹C/¹⁰C β⁺ line). W energy deposited 0.031 at 0.1 MeV and 0.026 at 200 MeV. BPE 10 MeV and neutrons everywhere ≈ 0.
- **Residuals the unified configuration does not touch** (all were already in `v114m`):
  - W photons at 200 MeV, prompt 0.92 ± 0.03 (20k events);
  - W energy deposited at 200 MeV, about 1% low;
  - W exiting neutrons 1.02;
  - e± from the fluence weighting.

## Update 2026-10-28: the unified grid (`v114u`)

**The run.** OSPool cluster 42755568: 85/85 jobs, exit 0, binary `g4fluka114u_d7132382e370`, commit `d16d91b`. Every output was checked for the prompt-only files, the unified option set and the binary md5.

**Analysis.**
- `analyze_v114.py` reads `v114u`. `analyze_wave2.collect` keys the prompt sample as `allhad_c0h0_v114u` and the decay-included one as `allhad_c0h0_v114u_total`.
- Outputs: `results/v114/analysis/{summary,ratios}.csv`, `matched_{W,BPE}.png` (default / `v114m` / unified) and the per-point figures.
- `fold_bib.py --g4v114` folds it with the BIB spectrum.

**Prompt-only interface / FLUKA** (errors include FLUKA's):

| W, MeV | 0.1 | 1 | 10 | 50 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| Energy deposited | 0.998 | 0.973 | 1.007 | 0.983 | 0.982 | 0.986 | 0.990 | 0.992 |
| `v114m` (decay off) | 0.963 | 0.940 | 0.983 | 0.959 | 0.962 | 0.966 | 0.974 | 0.979 |
| Neutron track length | 1.003 | 0.997 | 1.004 | 1.009 | 1.005 | 1.005 | 1.002 | 1.003 |
| Neutrons exiting | noisy | 1.00 | 0.98 | 1.034 | 1.040 | 1.025 | 1.016 | 1.014 |
| Photons exiting | noisy | noisy | noisy | 0.91 | 1.02 | 0.965 | 0.967 | 0.970 |

- **BPE.** The unified prompt values agree with `v114m` within 2σ (Geant4-only errors) everywhere except photons at 1 GeV (+5%, 3σ).
  - That point was a fluctuation. Photons above 20 MeV (π⁰, which no setting here affects) were 0.462 in both `v114` and `v114u` but 0.446 in `v114m`.
  - 10 fresh local seeds each give unified 1.011 ± 0.005 and the `v114m` setup 1.000 ± 0.010, a ratio of 1.010 ± 0.011. Photon seed-to-seed spread is 2–3%, which 5 seeds estimate poorly.
- **W photons at ≥200 MeV** are up 3–4% from `v114m`, spread over 0.3–2 MeV. That is consistent with the excited-level and isomer gammas that decay-off dropped, though not decomposed further.
- **BIB energy-weighted:**
  - W: neutrons 1.021, track length 1.005, energy deposited 0.986 (`v114m` 0.964), photons 1.03 ± 0.07.
  - BPE: neutrons 0.998, energy deposited 0.990, photons 1.003.

**Open.**
- **W 1 MeV energy deposited, 0.973.** It isn't capture. FLUKA's capture tally at 1 MeV (`results/wdecay/fluka/captally_W_1MeV/`) gives 0.3715 captures per primary at 6.46 MeV each, against Geant4's 0.3705 at 6.38. The ratio of capture-gamma energy is 0.985, the same as at 0.1 MeV, where energy deposited closes to 0.998 once the isomer energy is counted. The likely source is W inelastic scattering (n,n′γ), which opens up near 1 MeV. Not tested.
- **W energy deposited at ≥50 MeV,** 1–2% low.

## Update 2026-10-28: W 1 MeV energy-deposit residual, accounted

**The gap.** Unified prompt energy deposited at W 1 MeV is 2.831 vs FLUKA 2.909 MeV per primary: **−0.078 ± 0.007 MeV** (at 0.1 MeV, −0.004).

**The method.** An exact per-interaction energy budget on both sides:
- **Geant4:** `LowENeutronBudget_*.csv`, a new SteppingAction tally. For `neutronInelastic` / `nCapture` steps below 20 MeV, by target Z, it records neutron energy in and out, and the energy in gammas, e±, recoil kinetic energy, residual-ion excitation and other secondaries. It also histograms each interaction's missing energy in 1 keV bins.
- **FLUKA:** `captally2.f` now also tallies scattering interactions (those with an outgoing neutron): their gammas, gamma energy and neutron energy loss.
- **Runs:** `run_wdecay.sh g4 capxs 1` (unified physics, 5 seeds × 100k, private build `build_wdecay`) and `run_captally2.sh TUNGSTEN 1`.

| W 1 MeV, MeV per primary | Geant4 | FLUKA |
|---|---|---|
| Capture: energy released (γ + isomer excitation) | 2.404 (2.376 + 0.028) | 2.400 |
| Inelastic: interactions | 2.79 | 2.78 |
| Inelastic: neutron energy loss | 0.501 | 0.501 |
| Inelastic: γ / conversion e⁻ / recoil KE | 0.209 / 0.201 / 0.018 | 0.483 / – / not in GENSTK |
| **Inelastic: not carried by any secondary** | **0.073** | 0.018 (recoils) |

**Attribution.** Geant4's NeutronHP inelastic final state for W loses **0.073 MeV per primary**. That matches the −0.078 ± 0.007 gap, so the 1 MeV residual is explained. Capture conserves energy: zero is missing per interaction.

**Mechanism.** The per-interaction missing energy sits in sharp lines at W nuclear level energies, not at atomic binding energies:

| Missing energy | Share of inelastic interactions | Level |
|---|---|---|
| 46–47 keV | 3.6% | ¹⁸³W 46.48 keV |
| 99–101 keV | 2.2% | ¹⁸²W 2⁺ 100.1 keV, ¹⁸³W 99.08 keV |
| 111–112 keV | 0.4% | ¹⁸⁴W 2⁺ 111.2 keV |
| 122–123 keV | 1.9% | ¹⁸⁶W 2⁺ 122.6 keV |
| ≥ 200 keV | 5.1% | higher levels |

In about 13% of interactions the residual nucleus is left excited, and that energy is neither emitted nor recorded on the ion. Neither `/process/had/particle_hp/use_photo_evaporation true` nor `/process/em/fluo true` (+ Auger) changes anything; the results are bit-identical. So no switch was found. (Checked 2026-11-09: fluorescence, Auger and "de-excitation ignores cuts" are already enabled in the baseline 11.4.2 runs, per the EM parameter dump in `results/wdecay/g4/W_1MeV_capxs_s01/g4.log`, lines 385–389 and 535–537. The fluo test toggled nothing, which is why it is bit-identical. Atomic relaxation was active in every run, so it can't be the missing energy.)

**Status.** A Geant4 defect outside the FLUKA swap (NeutronHP below 20 MeV), stated in the paper as an attribution. Not established, though plausible: the same loss contributes to the −1 to −2% at ≥50 MeV, since cascade neutrons below 20 MeV go through the same NeutronHP inelastic.
