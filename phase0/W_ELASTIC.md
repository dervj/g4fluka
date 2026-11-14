# W exiting-neutron excess (R4): Geant4's ≥20 MeV neutron elastic on W

This closes residual R4 in `PAPER_SPLIT_ROADMAP.md`. In the 50 cm W slab, interface / FLUKA exiting neutrons are +7.4% at 50 MeV, +3.9% at 100 MeV and +2.0% at 200 MeV. The question was whether this comes from Geant4's hadron elastic, which the FLUKA interface does not replace.

**Result (2026-11-13; all points complete 2026-11-14).**
- **The excess is elastic.** With hadron elastic off above 20 MeV in both codes, interface / FLUKA exiting neutrons are **0.993 ± 0.022 at 50 MeV, 1.003 ± 0.008 at 100 MeV and 1.011 ± 0.005 at 200 MeV** (from 1.074 / 1.039 / 1.020), and the depth ramp in the neutron field flattens. At 200 MeV elastic accounts for about half the excess. The ~1% left there is a small flat offset in the 0.1–1 MeV leakage, not a ramp, and is not chased further.
- **It comes from the angular distribution, measured directly (§3).** On 2 mm W, Geant4 (CHIPS) and FLUKA give the same elastic yield at 50 MeV (0.99). But Geant4's mean (1 − cos θ) is only **0.67 / 0.73 / 0.70** of FLUKA's at 50 / 100 / 200 MeV. FLUKA's elastic has a smooth tail beyond 30° that carries 54% / 48% / 31% of its deflecting weight; CHIPS falls away there (20% / 10% / 2%). The resulting transport weight, Geant4 / FLUKA = 0.66 / 0.68 / 0.59, matches what elastic does in the thick slab (§2).
- **It sits outside the interface.** The shipped interface (FlukaCern, Geant4 11.4.2) replaces hadron *inelastic* only: cross section, model and constructor. Elastic stays on the FTFP_BERT_HP default, `hElasticCHIPS` above 19.5 MeV, so R4 is a Geant4-side residual by design.
- **No shipped Geant4 model reproduces FLUKA's distribution.** G4HadronElastic (LHEP) behaves like CHIPS (transport weight 0.67 / 0.54 / 0.43 of FLUKA). G4DiffuseElastic overshoots at 50 and 100 MeV (1.47 / 1.21) and has the wrong diffraction structure: 0.28× FLUKA at 1–5° and 4–6× at 15–30° at 50 MeV. A model swap would trade one shape mismatch for another, which supports attributing rather than tuning.
- **Decision (2026-11-13): attribute, don't tune.** The paper baseline keeps the shipped configuration. The excess is reported as attributed to Geant4's elastic, which leaves room for a future FLUKA elastic path in the interface. A Geant4 elastic-model swap that matches FLUKA, if one is found, is at most a sensitivity note.
- **Energy deposit is unaffected.** W Edep is 0.98 with elastic on and off, so the ≥50 MeV −1–2% Edep gap (R3) is separate.

## 1. Where the excess is (no new runs)

These diagnostics come from the paper arms: `allhad_c0h0_v114p` against the pooled wave2 + wave2_ext `fluka_none`.

- **A depth ramp, not a fast-neutron excess.** Interface / FLUKA neutron flux rises steadily with depth, from about 1.00 at the front to 1.057 at 45–50 cm (50 MeV). At 100 MeV it reaches 1.030, and at 200 MeV 1.020. Geant4's neutron field attenuates more slowly.
- **The leaking neutrons carry it.** Most of the exiting-neutron excess sits at keV–MeV energies: 1–100 keV gives +3.1% of the total and 0.1–1 MeV +3.2% at 50 MeV. These are slowed neutrons leaking out of the back face. They are the end product of the slower attenuation, not where it starts.
- **The ≥20 MeV elastic collision rates agree.** They are 1.27 (Geant4) and 1.32 (FLUKA) per primary in 50 cm W at 50 MeV, from SteppingAction `NeutronElastic` and the FLUKA collision count. A rate difference would push the other way, so the cause has to be in what each collision does.

## 2. Elastic off in both codes (campaign `eloff`)

**Switches.** Each switch was checked in its job log, and both were smoke-tested on OSPool.
- **Geant4.** `G4FLUKA_ELASTIC_OFF=1` (g4opt `eloff`, binary `build_eloff.sh`) puts a zero cross-section data set on top of every hadElastic store. For neutrons the zero set applies only at ≥20 MeV. Below that, `G4CrossSectionDataStore` falls through to the stock sets, so NeutronHP elastic is unchanged. The log shows 60 elastic processes zeroed, and the `NeutronElastic` ≥20 MeV table is empty.
- **FLUKA.** `THRESHOLd 0 0 2.0` (`run_case.sh -p eloff`): no hadron elastic below 2 GeV. The `.out` shows "Threshold kinetic energy for elastic interactions: 2.000E+00GeV" and "Total number of elastic interactions: 0". Low-energy neutron transport below 20 MeV is unaffected; it was bitwise identical in the local check. The deck differs from the reference only by that line, `RANDOMIZ` and `START`.

**Statistics.** Geant4: 10 seeds × 100k (all 36 jobs exit 0, completed 2026-11-14). FLUKA: 2 jobs × 5 cycles × 100k. Compute: OSPool clusters 43045667 (Geant4) and 43045668 (FLUKA). Analysis: `analyze_eloff.py` → `results/eloff/analysis.txt`.

| W 50 cm | Elastic on (paper arms) | Elastic off (both codes) |
|---|---|---|
| 50 MeV exiting n, interface / FLUKA | 1.074 ± 0.014 | **0.993 ± 0.022** |
| 50 MeV n flux at 45–50 cm | 1.057 ± 0.007 | 1.012 ± 0.007 |
| 100 MeV exiting n | 1.039 ± 0.004 | **1.003 ± 0.008** |
| 100 MeV n flux at 45–50 cm | 1.030 ± 0.004 | 0.995 ± 0.004 |
| 200 MeV exiting n | 1.020 ± 0.004 | **1.011 ± 0.005** |
| 200 MeV n flux at 45–50 cm | 1.020 ± 0.003 | 1.008 ± 0.003 (flat: 1.003–1.008 at all depths) |
| Edep, interface / FLUKA, 50 / 100 / 200 MeV | 0.983 / 0.982 / 0.985 | 0.980 / 0.982 / 0.986 |
| Neutron track length, 50 / 100 / 200 MeV | 1.009 / 1.004 / 1.007 | 1.005 / 1.004 / 1.005 |

**Energy bands.** With elastic off, every band returns to ≈1. At 50 MeV the 1–100 keV band goes from 1.064 to 1.017 and 0.1–1 MeV from 1.072 to 0.962 ± 0.041. At 100 MeV the bands go from 1.035 / 1.034 to 0.994 / 1.015. At 200 MeV the 20–160 MeV band goes from 1.074 to 0.984, which is fully elastic, and 1–5 MeV from 1.038 to 0.993. The 0.1–1 MeV band only goes from 1.024 to 1.019: this holds the residual ~1%.

**What elastic does in each code** (exiting neutrons, elastic on / off):

| | 50 MeV | 100 MeV | 200 MeV |
|---|---|---|---|
| Geant4 (CHIPS) | 0.916 ± 0.011 | 0.940 ± 0.006 | 0.981 ± 0.004 |
| FLUKA | 0.848 ± 0.020 | 0.907 ± 0.005 | 0.972 ± 0.004 |

Elastic scattering costs FLUKA 15% of its exiting neutrons at 50 MeV and Geant4 8%, from nearly the same number of collisions. So FLUKA's elastic deflects neutrons further out of the beam. This is the same family of effect as the CHIPS n-p angular distribution behind the BPE 100 MeV proton residual (`interface-residuals` notes; `results/htest`).

## 3. Thin-W angular test (campaign `wthin`, done 2026-11-13)

This measures the elastic angular distribution of each code directly instead of inferring it.

- **Geometry.** 2 mm W, so about 3% of the beam scatters elastically and double scattering is negligible.
- **Tally.** `YldNFwd`: neutrons crossing the back face with KE in [0.9 E, E + 0.5 MeV), unweighted, in 0.5° bins over 0–60°. In Geant4 it is `G4FLUKA_YLDFWD` (g4opt `yfwd`); in FLUKA it is a stock `USRYIELD` on unit 42 (`run_case.sh -Y`, so no user routine).
- **Subtraction.** Elastic on minus elastic off, in the same code, is that code's elastic angular distribution. θ < 1° holds the unscattered beam, and its on/off drop gives the total elastic probability.
- **Arms.**

  | Code | Arm | Elastic above 19.5 MeV |
  |---|---|---|
  | Geant4 | `thin_v114p` | CHIPS (paper) |
  | Geant4 | `thin_v114p_eloff` | off |
  | Geant4 | `thin_v114p_eldiff` | `G4DiffuseElastic`, the model in the shipped `G4HadronDElasticPhysics` |
  | Geant4 | `thin_v114p_ellhep` | `G4HadronElastic` |
  | FLUKA | `fluka_thin` | paper |
  | FLUKA | `fluka_thin_eloff` | off |

  The Geant4 swaps use `G4FLUKA_NELMODEL`, which replaces the model only; cross sections stay as they are.
- **Statistics.** W at 50, 100 and 200 MeV, 10⁷ neutrons per arm and energy.
- **Key number.** The ratio of ⟨1 − cos θ⟩ × elastic yield between the codes. This is the transport weight that sets the thick-slab ramp.
- **Analysis.** `analyze_wthin.py` → `results/wthin/analysis.txt`, `elastic_angular.png`.
- **Code.** g4fluka `1b0ef38`, fluka_reference `d13181d`. Binary: `g4fluka_eloff_c159902270c9` on OSDF. The additions only switch on through their environment variables, so `eloff` jobs would run identically on it.

**Status.** The smoke test (`smoke_wthin`, 5k events per arm) passed every log check. Its normalisation also agrees between the codes: with elastic off, 0.9726 of the beam stays unscattered in both, and with elastic on 0.950 (FLUKA) and 0.947 (Geant4). FLUKA USRYIELD angle yields are per steradian (manual, USRYIELD Note 6). The full campaign was submitted 2026-11-13 as OSPool clusters 43045682 (60 Geant4 jobs × 2M) and 43045683 (6 FLUKA jobs × 5 × 2M). Geant4 jobs are dominated by initialisation: the event loop takes ~0.3 s per 5k neutrons.

### Results (2026-11-13, `results/wthin/analysis.txt`, `elastic_angular.png`)

All 66 jobs returned and passed their checks; the campaign took ~18 min on OSPool.
- **Normalisation.** Off-arm unscattered fractions agree between the codes.
- **Columns.** "Yield" is the elastic yield at θ > 1°. "Beam loss" is the on/off drop of the unscattered beam, i.e. the total elastic probability. "Transport" is yield × ⟨1 − cos θ⟩.

| W 2 mm | 50 MeV | 100 MeV | 200 MeV |
|---|---|---|---|
| FLUKA ⟨1 − cos θ⟩ | 0.0274 | 0.0164 | 0.0088 |
| **G4 CHIPS (paper) / FLUKA**: yield | 0.989 ± 0.003 | 0.927 ± 0.002 | 0.835 ± 0.003 |
| ⟨1 − cos θ⟩ | **0.670 ± 0.005** | **0.729 ± 0.005** | **0.702 ± 0.015** |
| transport | 0.662 | 0.675 | 0.586 |
| beam loss | 0.981 | 0.915 | 0.816 |
| G4 Diffuse / FLUKA: ⟨1 − cos θ⟩ (transport) | 1.475 (1.470) | 1.295 (1.208) | 1.177 (0.983) |
| G4 LHEP / FLUKA: ⟨1 − cos θ⟩ (transport) | 0.668 (0.665) | 0.588 (0.541) | 0.529 (0.430) |
| Share of elastic at > 30°, FLUKA / CHIPS | 0.056 / 0.016 | 0.033 / 0.006 | 0.013 / 0.001 |
| Share of transport weight at > 30°, FLUKA / CHIPS | 0.54 / 0.20 | 0.48 / 0.10 | 0.31 / 0.02 |

**Reading.**
- **Shape.** The forward diffraction peak (θ < ~15°) is similar in the two codes. CHIPS puts somewhat more at 5–15° and less at 1–5° at 100 and 200 MeV.
- **Large angles.** The difference that matters for transport is beyond 30°. FLUKA falls off smoothly at about 10⁻³ per sr; CHIPS drops to 10⁻⁴–10⁻⁵ per sr with diffraction structure. That tail is weighted by (1 − cos θ) ≈ 0.13–0.5, so it dominates the deflection.
- **Total elastic.** Geant4's total elastic is also 8% / 18% lower at 100 / 200 MeV (`G4NeutronElasticXS` vs FLUKA), which adds to the ramp there. At 50 MeV the totals agree and the excess is purely angular.
- **Thick-slab check.** Elastic's effect on exiting neutrons, as G4 (1 − on/off) over FLUKA's, is 0.55 ± 0.08 / 0.65 ± 0.07 / 0.69 ± 0.18 at 50 / 100 / 200 MeV. The thin-target transport-weight ratios are 0.66 / 0.68 / 0.59, the same magnitude within errors; the thick slab adds multiple-scattering generations.
- **Which code is right is not settled here.** That needs measured n-nucleus elastic dσ/dΩ at large angle, for example published heavy-target data near 65–100 MeV. It is an optional addition in the spirit of R5. The attribution does not depend on it.

## 4. Unified-setup options considered (2026-11-13)

1. **FLUKA elastic through the interface.** This is not available: the wrapper exposes no FLUKA elastic routine, so it would be development work for the FLUKA.CERN team. It is a candidate question for the interface authors, alongside the photonuclear one.
2. **Swap Geant4's ≥20 MeV neutron elastic for another shipped model.** Possible, and tested as arms in §3. But matching FLUKA is not the same as matching data, and a swapped arm is no longer the shipped configuration. So it would be a sensitivity variant at most.
3. **Attribute.** Chosen: see the decision above.

## 5. Which code is right? Comparison with measured ²⁰⁸Pb data (campaign `pbthin`, done 2026-11-14)

**Data.** There are no measured n + W elastic angular distributions at 50–200 MeV; a search on 2026-11-14 found none. The standard heavy benchmark is ²⁰⁸Pb (A = 208 vs 184 for W). The dataset used covers the large-angle region:
- EXFOR 22987004: Öhrn et al., Phys. Rev. C 77, 024605 (2008), Table IV.
- 96 MeV, 30 points at 9.8–71.2° c.m.
- Detector resolution 3.7 MeV, with the ground state fitted separately from the 2.6 MeV 3⁻ state.
- Angular resolution ~1°, not unfolded.
- Corrected for attenuation and multiple scattering. Normalisation 3%.
- This reanalysis supersedes Klug et al., PRC 68, 064605 (2003) (EXFOR 22847003).
- Read from the IAEA-NDS EXFOR master on GitHub (CC-BY-4.0) and saved with provenance as `data/exfor_22987004_pb208_96MeV.txt`.
- Other datasets found:
  - Osborne et al., PRC 70, 054613 (2004), LANSCE 65–225 MeV: only 7–23° c.m., which misses the tail.
  - Hjort et al., PRC 50, 275 (1994), 65 MeV, 6–50°: not located in EXFOR yet.

**Simulation.**
- Same thin-target method as §3, on 2 mm of isotopically pure ²⁰⁸Pb, 11.39 g/cm³: Geant4 material `FlukaPb208`, FLUKA `MATERIAL 82 … 208 PB208`. Both runs log the material and the jobs check it.
- Arms: Geant4 CHIPS (paper), elastic off, Diffuse, LHEP; FLUKA paper and elastic off.
- Statistics: 2 × 10⁷ neutrons per arm at 96 MeV.
- Code: g4fluka `7cffa8c`, fluka_reference `9af72cd`. Binary `g4fluka_eloff_f6122df2e844`.
- OSPool clusters 43045933 (Geant4) and 43045934 (FLUKA).

**Analysis.** `analyze_pbdata.py`:
- Elastic on − off, converted to dσ/dΩ with n t = 6.596 × 10⁻³ b⁻¹.
- Corrected for mean attenuation using the measured σ_tot = 4.654 b.
- Converted from lab to c.m. (a ~1% effect), then folded with 1° FWHM.
- Compared with the data point by point (χ², including the angle error ERR-1).
- The integrals σ and ∫(1 − cos θ) dσ over the measured range are evaluated on the data angles for data and simulation alike.

### Results (2026-11-14, `results/pbthin/data_comparison.txt`, `pb208_96MeV_vs_data.png`)

**Jobs.** All 44 jobs returned with 10 seeds per arm. One Geant4 job crashed at initialisation on its first worker, ran clean after condor's automatic release, and exposed a wrapper bug that lost its log (fixed in `832e8be`).

**Range.** The comparison uses the data points at 9.8–59.3° c.m., because the simulation is scored to 60° lab.

| ²⁰⁸Pb, 96 MeV | FLUKA | G4 CHIPS (paper) | G4 Diffuse | G4 LHEP | Data |
|---|---|---|---|---|---|
| ∫(1 − cos θ) dσ, 9.8–59°, mb | 36.9 (**1.46 × data**) | 18.8 (**0.74 × data**) | 50.0 (1.98×) | 15.0 (0.60×) | 25.2 |
| same, 29.5–59° only, mb | 23.2 (2.4×) | 3.4 (0.35×) | 14.4 (1.5×) | 3.6 (0.38×) | 9.6 |
| σ, 9.8–59°, mb | 455 (1.13×) | 481 (1.20×) | 1284 (3.2×) | 478 (1.19×) | 401 |
| MC / data, geometric mean of points, 9–20° | 0.83 | 1.25 | 3.60 | 1.05 | |
| MC / data, 20–30° | 1.07 | 0.47 | 0.58 | 0.23 | |
| MC / data, 30–45° | 2.16 | 0.29 | 1.26 | 0.36 | |
| MC / data, 45–60° | 3.53 | 0.26 | 1.32 | 0.47 | |
| χ²/n (27 points; errors ERR-T ⊕ ERR-1) | 80 | 22 | 225 | 36 | |
| Total elastic (beam loss), mb | 3036 ± 9 | 2783 ± 6 | 2796 ± 8 | 2797 ± 7 | |

**Reading.**
- **FLUKA** reproduces the forward peak and the 20–30° envelope. Beyond about 15° it has no diffraction structure: it continues as a smooth tail that overshoots the data by 2–3.5× at 30–60°. That tail is what gives FLUKA its larger deflection in the W slab (§3).
- **CHIPS** has diffraction maxima close to the measured ones (≈18°, 29°) but falls too steeply. It is 0.3× the data at 30–60°.
- **On the transport-relevant integral, the data lie between the two codes, roughly in the middle on a log scale:** FLUKA 1.46×, CHIPS 0.74×. Beyond 30°, FLUKA overestimates by 2.4× and CHIPS underestimates by ~3×.
- Neither alternative Geant4 model fits: Diffuse is badly wrong in the forward peak (3.6×), and LHEP is structureless and low.
- **Total elastic.** FLUKA's is 9% above Geant4's. The forward 9–20° points sit 0.8× (FLUKA) and 1.25× (CHIPS) of the data, but that region is dominated by the ±1° angle uncertainty (ERR-1 up to 40% of the value at 10°), so no normalisation conclusion is drawn from it.

**What this means for R4.** The W slab excess is a difference between two elastic models that miss the measured large-angle elastic in opposite directions: FLUKA scatters too much to large angles and CHIPS too little. Extrapolated loosely from ²⁰⁸Pb at 96 MeV, the real W attenuation lies between the two codes, so neither the interface's +4–7% nor FLUKA's value is "right". For the paper:
- R4 stays an attributed model difference, now with the direction of each code's error measured.
- It is the one place where the comparison touches data, which also answers part of R5.

**Caveats.**
- This is one nucleus (²⁰⁸Pb rather than W) at one energy (96 MeV rather than 50).
- The data reach 10–60° only. The unmeasured 0–10° carries little (1 − cos θ) weight. Beyond 60° the data are ~1 mb/sr, against FLUKA's 7 mb/sr at 60°.
- A 65 MeV Pb set reaching 50° (Hjort et al. 1994) would test the energy dependence; its EXFOR entry has not been located.

## 6. BPE 100 MeV residual: the same elastic, now checked in the slab (campaign `eloff_bpe`, done 2026-11-14)

**Question.** The BPE 100 MeV residual (excess exiting protons, photons and energy deposit) was attributed to CHIPS n-p elastic through a separate 10 cm liquid-H₂ target (`results/htest`; `PAPER_FRAMING.md`). It had never been tested inside the BPE slab.

**Method.** Same switches and sizes as §2, in the 10.5 cm BPE slab at 50 / 100 / 200 MeV:
- Geant4: `allhad_c0h0_v114p_eloff`, 10 × 100k, binary `g4fluka_eloff_f6122df2e844` (env-gated additions only).
- FLUKA: `fluka_eloff`, 2 jobs × 5 cycles × 100k.
- Compared with the paper arms: v114p, and the pooled `fluka_none` reference (20 cycles).
- All 36 jobs exit 0 (OSPool 43047749 / 43047750). One FLUKA job sat in input transfer on a slow worker for ~35 min, then ran normally.
- Analysis: `analyze_eloff.py BPE` → `results/eloff_bpe/analysis.txt`.

| BPE 10.5 cm, interface / FLUKA | 50 MeV on → off | 100 MeV on → off | 200 MeV on → off |
|---|---|---|---|
| Exiting protons | 1.007 ± 0.024 → 0.986 ± 0.054 | **1.058 ± 0.007 → 0.982 ± 0.021** | 0.981 ± 0.006 → 1.000 ± 0.010 |
| Protons by T/E, 0–0.2 … 0.8–1.0 | 1.05, 0.93, 0.99, 1.06, 1.10 → flat within errors | **0.99, 1.02, 1.06, 1.14, 1.16 → 0.97, 0.97, 1.01, 0.97, 0.93 ± 0.31** | 1.02, 0.99, **0.95**, 0.99, 0.98 → 1.03, 0.98, 1.00, 1.01, 0.97 |
| Exiting photons (prompt) | 0.989 ± 0.013 → 1.023 ± 0.009 | 1.029 ± 0.017 → 1.008 ± 0.013 | 0.990 ± 0.013 → 1.001 ± 0.033 |
| Energy deposit | **0.958 ± 0.002 → 1.002 ± 0.004** | 1.016 ± 0.003 → 1.004 ± 0.006 | 0.991 ± 0.003 → 1.006 ± 0.007 |
| Exiting neutrons | 0.997 ± 0.001 → 1.001 ± 0.001 | 1.001 ± 0.001 → 1.002 ± 0.001 | 1.001 ± 0.001 → 1.000 ± 0.001 |

**Reading.**
- **Confirmed in the slab.** With elastic on, the slab protons at 100 MeV show the liquid-H₂ recoil pattern: high-T/E recoils +14–16%, low ones flat (H₂: 0.81 → 1.16). With elastic off the excess and the slope both go. The 200 MeV dip at T/E 0.4–0.6 (0.95) also goes, matching the H₂ test's 200 MeV deficit.
- **Photons are smaller than documented.** The current paper arm's 100 MeV photon excess is +2.9 ± 1.7%, not the +8% in the older docs. Those numbers predate the unified prompt configuration and NRESP71. It too goes to ≈1 with elastic off.
- **New at 50 MeV: the energy-deposit shortfall is also this elastic.** 0.958 becomes 1.002 with elastic off. So the BPE 50 MeV deposit deficit comes from the same n-p elastic difference: an angular distribution changes how much energy recoil protons deposit in 10.5 cm.
- **Statistics with elastic off.** Elastic produces most exiting protons (on/off 13.8× at 50 MeV, 5.1× at 100 MeV), so the elastic-off proton ratios carry large errors at 50 MeV.

**Status.** The BPE 100 MeV residual and the BPE 50 MeV deposit gap share R4's root: Geant4's ≥19.5 MeV `hElasticCHIPS`, which the interface does not replace. They are attributed the same way. A FLUKA elastic path in the interface would close all of them. Which code matches measured n-p elastic (R5) is a separate, data-rich question and is not addressed here; whether to mention that in the paper is the user's call.
