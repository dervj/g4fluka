# W exiting-photon spectrum shape: the Geant4 neutron-capture γ cascade

This accounts for the coherent shape in the W row of `results/paper/spectra_photon.pdf`. Geant4 + interface / FLUKA dips to ≈0.85 at 1–2 MeV and rises to ≈1.2 at 2–4 MeV. It does so at every W beam energy from 50 MeV up, at 7–10σ from 200 MeV. BPE shows no such shape. Until now the shape was only banded once, in the 11.4.2 version comparison (`PAPER_FRAMING.md`, "W photon spectrum"). Its cause was assumed to be the capture model and never measured.

**Result [M].** The shape comes from the γ cascade of neutron capture below 20 MeV, which Geant4 handles, not the interface.
- Per capture, Geant4 11.4.2 (`nRadCaptureHP`, with the PR #119 isotope fix) emits **4.43 γ against FLUKA's 5.95**, carrying the same energy (6.33 vs 6.41 MeV).
- So the Geant4 cascade is harder: per production band, Geant4/FLUKA is 0.63 / 0.81 / **0.52** / **1.27** / 1.25 at 0.1–0.5 / 0.5–1 / 1–2 / 2–4 / 4–8 MeV. It is the same at 0.1, 50, 200 and 1000 MeV beam energy, because it is a property of the cascade, not of the beam.
- In the slab, capture γ make up 49–73% of the exiting (prompt) photons at 1–2 MeV and 78–93% at 2–4 MeV (W 50–1000 MeV).
- Folding the production ratios through the Geant4 exiting photons, tallied by source × production energy, reproduces the measured band ratios (table below). Reweighting capture alone gives the whole shape.
- Collisions at ≥20 MeV, which the interface hands to FLUKA, give **1.00 ± 0.003** of FLUKA's γ production in every band. They contribute nothing to the shape. (Corrected 2026-11-09: true at 50 and 200 MeV only, 0.994–1.014; at 1000 MeV the bands are 0.973–1.001, totals 0.977 / 0.979, `results/wphotsrc/analysis.txt` row `had>=20`. Reweighting it moves exiting photons by ≤0.3%, so the attribution stands. `paper/notes/_conflicts.md` K5.)
- Inelastic scattering below 20 MeV (Geant4's data-driven neutron model on W) differs too: 0.59× FLUKA's γ count and 0.80× its γ energy. But it is a minority of the exiting photons, and it slightly offsets the 2–4 MeV excess.

**Paper consequence.** This is a Geant4 low-energy-neutron difference that the interface does not cover. It is the same kind of item as the capture isotope fix (`CAPTURE_ISOTOPE_BUG.md`), but it has no switch:
- 11.4's `/process/had/particle_hp/use_photo_evaporation` changes nothing measurable in W energy deposited (`g4v114-pilot`). Its effect on the spectrum was not checked.
- The older `G4ParticleHPCapture` (11.2 default, shipped list) has the opposite distortion, 1.01 / 0.73 at 1–2 / 2–4 MeV, and loses 1.4 MeV per capture.
- This study does not test which cascade is physically right. FLUKA is the reference by construction. G4CASCADE (arXiv:2408.02774) is the data-driven alternative and is untested here.

**Reproduce.**
- Runs: `run_wphotsrc.sh prod` (G4 + FLUKA, W 0.1/50/200/1000 MeV, 10 seeds each, ≈1 h) and `run_wphotsrc.sh vtx` (G4 only, 30 seeds each, ≈2 h on a busy node).
- G4 binary: `../build_gsrc/g4fluka`. It is the production source plus two diagnostic tallies in `SteppingAction.cc`: `src_*` keys in `GammaProdFine_*.csv` and `PhotVertexByEnergy_*.csv`. Build it with `build_wdecay.sh` with `build_wdecay` replaced by `build_gsrc`. The physics is the paper's unified arm, `allhad_c0h0_v114p`: interface_allhad, `G4FLUKA_CAPXS=pr119`, NRESP71, decay on.
- FLUKA tally: `../fluka_prodtally/build_cap3/captally3.f`, run with `../fluka_prodtally/run_captally3.sh`. It is `captally2.f` plus γ-production spectra in 0.05 MeV bins: capture, low-energy interactions with an outgoing neutron, and hadron inelastic (USDRAW ICODE 101). It uses the same plain PRECISIO deck as the wave2 reference.
- Analysis: `analyze_wphotsrc_prod.py` (production by source) and `analyze_wphotsrc.py` (fold vs measured). Output: `results/wphotsrc/analysis.txt`.
- Date: 2026-11-03.

## 1. What the plot shows

Measured band ratios, the paper's data (`v114p`, 10 seeds, prompt) vs the wave2 FLUKA reference. Bands contain the BdxPhot bins whose centre lies inside them.

| W beam | 0.5–1 MeV | 1–2 MeV | 2–4 MeV | 4–8 MeV |
|---|---|---|---|---|
| 50 MeV | 1.01 ± 0.09 | 0.72 ± 0.05 | 1.30 ± 0.11 | 1.49 ± 0.26 |
| 200 MeV | 0.94 ± 0.02 | 0.86 ± 0.02 | 1.17 ± 0.03 | 1.27 ± 0.11 |
| 1000 MeV | 0.95 ± 0.01 | 0.85 ± 0.01 | 1.18 ± 0.02 | 1.04 ± 0.05 |

The stock 11.4.2 grid (`v114`, without the capture isotope fix) gives the same pattern: 0.78–0.89 at 1–2 MeV and 1.20–1.29 at 2–4 MeV for W ≥50 MeV. So the isotope fix neither causes it nor removes it.

## 2. Production by source [M]

Per primary, W 50 cm, Geant4/FLUKA. Production side, before transport. 0.05 MeV bins, the same in both codes. Sources:
- **Capture:** Geant4 `nCapture`. FLUKA: low-energy interactions with no outgoing neutron.
- **Inelastic <20:** Geant4 `neutronInelastic` with pre-step kinetic energy below 20 MeV. FLUKA: low-energy interactions with an outgoing neutron.
- **Had ≥20:** Geant4 `neutronInelastic` at ≥20 MeV plus any other `*Inelastic`. FLUKA: ICODE 101.

| W beam | Captures / primary (G4 / FLUKA) | γ per capture (G4 / FLUKA) | Capture γ energy | Inel <20 γ count / energy | Had ≥20 γ count / energy |
|---|---|---|---|---|---|
| 0.1 MeV | 0.339 / 0.338 | 4.35 / 5.90 | 0.991 | — | — |
| 50 MeV | 2.88 / 2.88 | 4.43 / 5.95 | 0.989 | 0.58 / 0.79 | 0.998 / 0.999 |
| 200 MeV | 9.48 / 9.51 | 4.43 / 5.95 | 0.985 | 0.59 / 0.81 | 1.001 / 1.003 |
| 1000 MeV | 33.7 / 34.0 | 4.42 / 5.95 | 0.980 | 0.60 / 0.82 | 0.977 / 0.979 |

Per band, Geant4/FLUKA production (W 200 MeV; capture agrees to ±0.02 at the other beam energies, inelastic <20 and had ≥20 to ±0.03):

| Source | 0.1–0.5 | 0.5–1 | 1–2 | 2–4 | 4–8 MeV |
|---|---|---|---|---|---|
| Capture | 0.630 | 0.808 | **0.519** | **1.274** | 1.248 |
| Inelastic <20 | 0.550 | 1.093 | 0.986 | 0.711 | 0.392 |
| Had ≥20 (interface = FLUKA) | 1.002 | 1.000 | 0.998 | 1.006 | 1.014 |

Statistical errors are 0.001–0.008, except 4–8 MeV had ≥20 (±0.017).

- The capture γ count and spectrum shape are beam-independent, and so is the 0.1 MeV point, where nothing but capture happens. Captures per primary agree to ≤1%, so the neutron population that feeds capture is not the issue.
- The ≥20 MeV agreement confirms at the photon level what `fluka-standalone-prodtally-matches-interface` found per collision: the interface reproduces FLUKA's de-excitation γ.
- The FLUKA "capture" class also contains the rare low-energy (n,p)/(n,α) on W, which Geant4 counts under `neutronInelastic`. On W these are negligible next to 9.5 captures per primary.

## 3. Exiting photons: fold vs measured [M]

**Why a fold.**
- A first estimate weighted each production ratio by the exiting composition in the same photon band. It predicted 0.67 at 1–2 MeV against the measured 0.86.
- The flaw: a photon that Compton-scatters keeps its track and its creator process. So a capture γ born at 3 MeV can exit in the 1–2 MeV band.
- `PhotVertexByEnergy_*.csv` therefore tallies the exiting photons by source × production energy (`G4Track::GetVertexKineticEnergy`). Each exiting Geant4 photon is reweighted by FLUKA/Geant4 production for its source at its production energy. The ratios are grouped in 0.25 MeV steps to 4 MeV, 0.5 MeV steps to 8 MeV, then 8–20 MeV, so that lines do not fall off the bin grid.
- Assumption: the photon transport is the same in both codes. Exiting photons and e± agree to ≤2.5% in γ/e⁻ beams (`EM_SHOWER.md`). EM photons (annihilation, bremsstrahlung) take weight 1. Decay photons are excluded, as in the prompt scorers.

**Composition of the exiting Geant4 photons (prompt), 1–2 / 2–4 MeV:**
- W 50 MeV: capture 0.73 / 0.93, inelastic <20 0.18 / 0.03, had ≥20 0.06 / 0.03.
- W 200 MeV: capture 0.52 / 0.80, inelastic <20 0.29 / 0.11, had ≥20 0.17 / 0.09.
- W 1000 MeV: capture 0.49 / 0.78, inelastic <20 0.30 / 0.10, had ≥20 0.17 / 0.09.

**Predicted vs measured, Geant4/FLUKA:**

| W beam | Variant | 0.5–1 | 1–2 | 2–4 | 4–8 MeV |
|---|---|---|---|---|---|
| 50 MeV | measured | 1.01 ± 0.09 | 0.72 ± 0.05 | 1.30 ± 0.11 | 1.49 ± 0.26 |
| | all sources reweighted | 0.905 | 0.786 | 1.224 | 1.236 |
| | capture only | 0.895 | 0.787 | 1.243 | 1.261 |
| 200 MeV | measured | 0.94 ± 0.02 | 0.86 ± 0.02 | 1.17 ± 0.03 | 1.27 ± 0.11 |
| | all sources | 0.926 | 0.826 | 1.147 | 1.106 |
| | capture only | 0.911 | 0.835 | 1.213 | 1.183 |
| 1000 MeV | measured | 0.95 ± 0.01 | 0.85 ± 0.01 | 1.18 ± 0.02 | 1.04 ± 0.05 |
| | all sources | 0.940 | 0.837 | 1.137 | 1.131 |
| | capture only | 0.924 | 0.843 | 1.195 | 1.190 |

- Reweighting only inelastic <20 gives 0.99 at 1–2 MeV and 0.95–0.99 at 2–4 MeV. Reweighting only had ≥20 gives 1.000 ± 0.002 everywhere.
- **The dip and the excess are the capture cascade.** All-source predictions agree with the measurement within 1.3σ at 1–2 MeV at every energy. At 2–4 MeV they agree within 1σ at 50 and 200 MeV, and fall 2.2σ low at 1000 MeV. The 4–8 MeV band is within 1.5σ at 50 and 200 MeV and 2σ high at 1000 MeV, where bremsstrahlung is 9% of it.
- Capture alone is slightly closer than all sources at 2–4 MeV (see §4).

## 4. What is not accounted for

**Integrated count, 0.1–20 MeV [M, open].**
- Measured: 0.968 ± 0.040 / 0.966 ± 0.013 / 0.961 ± 0.007 at 50 / 200 / 1000 MeV.
- The fold predicts 0.935 / 0.926 / 0.940 (capture only: 0.944 / 0.955 / 0.964). So the all-source prediction is 2–4% (≈3σ at 200 MeV) below the measurement.
- The extra predicted deficit comes from reweighting the inelastic <20 component.
- Candidates, untested:
  - the folding's equal-transport assumption at the ≤2.5% level, mostly for the many soft (0.1–0.5 MeV) photons;
  - the FLUKA vs Geant4 class definitions of "inelastic <20" not being exactly equivalent.
- The band shape does not depend on this.

**Inelastic <20 γ energy 0.80× FLUKA [M, open].** Per primary, Geant4 emits 21.8 MeV in γ from inelastic collisions below 20 MeV at W 200 MeV, against FLUKA's 27.1 MeV.
- This is not energy lost: `LowENeutronBudget` shows ≈0.06 MeV per primary missing in Geant4 at 200 MeV (the known W level-energy loss, `W_DECAY_EDEP.md`), so the rest stays with the outgoing neutrons.
- It may bear on R3 (W energy deposited −1 to −2% at ≥50 MeV), but that link is not tested.

## 5. Corrections to earlier statements

- `PAPER_SPLIT_ROADMAP.md` (decision on the shipped list) said `G4NeutronRadCaptureHP` "gives the right cascade". It gives the right *energy* per capture on the right isotope. Its multiplicity is 4.43 vs FLUKA's 5.95, and its spectrum is harder (§2).
- 2026-11-09: this note's own result bullet said the ≥20 MeV γ production is "1.00 ± 0.003 of FLUKA's in every band". That holds at 50 and 200 MeV only (0.994–1.014); at 1000 MeV it is 0.973–1.001 (`results/wphotsrc/analysis.txt`, row `had>=20`). The attribution is unaffected (≤0.3% on exiting photons).
- `PAPER_FRAMING.md` "W photon spectrum" compared the 11.4 capture model with the 11.2 photon-evaporation option only. Against FLUKA, the 11.4.2 shape is now measured and attributed (this note).
