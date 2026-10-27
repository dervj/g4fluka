# W prompt energy-deposit gap: a Geant4 capture-isotope defect plus decay-off side effects

This answers the open item "W energy deposited, prompt-only, 0.94–0.98" from `PAPER_FRAMING.md` (brief: `W_DECAY_EDEP_HANDOFF.md`). With RadioactiveDecay off (campaign `v114m`), interface / FLUKA W energy deposited drops from ≈1.00 to 0.94–0.98.

**Result.** The gap has three parts. All the numbers below are interface / FLUKA, for W energy deposited at 0.1 MeV.

1. **Capture isotope mix (−0.029). This is a Geant4 defect, not a FLUKA effect.**
   - Stock FTFP_BERT_HP pairs the `nRadCaptureHP` model with the `G4NeutronHPCaptureData` cross section.
   - That class returns the *element* cross section for every isotope.
   - So Geant4 picks the capturing isotope by abundance, not by cross section × abundance.
   - Natural W then captures too little on ¹⁸³W (S_n 7.41 MeV) and too much on ¹⁸⁶W (S_n 5.47 MeV), and loses 0.18 MeV per capture.
   - Adding the per-isotope `G4NeutronHPCaptureXS` dataset fixes it.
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

**The fix (`G4FLUKA_CAPXS=hp`).** `g4fluka.cc` registers a `CaptureIsoXS` physics constructor last. It adds `G4NeutronHPCaptureXS` (`G4CrossSectionHP`: same G4NDL files, real per-isotope values) on top of the capture data store. The standalone test then gives cross-section-weighted shares, for example 0.299 / 0.289 / 0.234 / 0.176 at 30 keV. The element cross section is unchanged at keV energies; it is +3% at thermal, from Doppler broadening.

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
- **The defect is in stock Geant4 11.4.2 FTFP_BERT_HP**, which the interface inherits below 20 MeV. Because it is outside the FLUKA swap, it belongs in the paper's "Geant4 defaults" list next to NRESP71 and RadioactiveDecay. The switch is the added `G4NeutronHPCaptureXS` dataset.
  - It affects any multi-isotope element whose isotopes' capture cross sections differ.
  - BPE (H, B, C) is barely affected: ¹⁰B is (n,α), and H and C are near-monoisotopic. This is not tested.
- **`v114m`'s decay-off is not a clean prompt-only definition in W.** It is probably fine in BPE, where there are no relevant isomers, but that is not tested either.
- **The 2026-10-15 lead is superseded.** It suspected FLUKA's W treatment. FLUKA is pointwise and selects isotopes by cross section; the FLUKA reference needs no rerun.

**Rerun (needs a decision, not submitted).** A W grid with `G4FLUKA_CAPXS=hp` and decay **on** would give both prompt-only numbers (time cut) and decay-on totals from the same jobs, because `EdepTime_*.csv` is now always written. It needs OSPool (W ≥ 50 MeV, slowest jobs ≈ 4 h). The decay-on comparison also needs FLUKA RADDECAY reference runs at the same energies. The time cut is exact at low energy and ambiguous by up to ~0.7% at 200 MeV (1 s vs 1 h). The FLUKA decay-on comparison avoids that choice.

**Other notes.**
- One `capxs` 200 MeV job (s04) aborted once at start-up with a glibc heap assertion. It reran cleanly with the same seeds; the crashed copy is kept in `results/wdecay/g4/crash_W_200MeV_capxs_s04_try1/`.
- Interpretation: the brief's working hypothesis (prompt shortfall from the isotope mix plus unscored decay energy) holds in size. Its assumed mechanism (FLUKA's W treatment) and its assumption that decay-off is clean do not.
