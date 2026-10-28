# EM showers in W and BPE: Geant4 11.4.2 + FLUKA interface (unified configuration) vs FLUKA

This carries out `EM_SHOWER_HANDOFF.md`. The beams are photons at 15/50/200/1000 MeV and electrons at 2/5 GeV, on the W 50 cm and BPE 10.5 cm slabs. Geant4 is the unified configuration `allhad_c0h0_v114u`, compared against standalone FLUKA 4-5.2 with the MAIA photonuclear cards. The 11.2.0 interface numbers from the photonuclear campaign appear as context only. Date: 2026-10-28.

## Result in brief

- **W photonuclear interactions now match FLUKA.** The ratio is 0.98–1.00 in showers, 0.89 at 15 MeV and 1.05 at 50 MeV. 11.2.0 gave 1.95–2.55. Since 11.3, Geant4 routes the W photonuclear cross section to CHIPS, so the factor-2 difference is gone, as expected.
- **W photonuclear neutrons are 0.80–0.84 of FLUKA, with neutron track length 0.86–0.88.** This is new in 11.4.2 and comes from the de-excitation, not the cross section: the 11.4.2 de-excitation of photo-excited W emits fewer neutrons and more gammas. At 12 MeV, ~13% of interactions go entirely to gammas, against ~1% in 11.2.
- **BPE photonuclear neutrons are 0.05–0.16 of FLUKA at 15/50 MeV, 0.80–0.91 for e⁻ beams and 1.11–1.21 for γ ≥200 MeV.** Two separate causes:
  - the known boron/carbon cross sections;
  - a new 11.4.2 channel: photo-excited ¹²C breaks up into 3α in 95% of interactions at 50 MeV. The cause is Fermi break-up's excitation limit, removed in V11-03-19.
- **Electronuclear in W is 0.24–0.27% of interactions in Geant4 vs 0.74–0.77% in FLUKA.** The 11.4.2 cross section is zero for e± below 25 MeV and ~0.1× at 25–150 MeV. It is negligible for the neutron source. BPE agrees, because its rate comes from the >1 GeV primary.
- **Energy deposited:**
  - W: 0.998–1.000 at every point.
  - BPE: 1.000 for e⁻ beams; 0.984–0.996 for γ beams, which follows a ±1.5% difference in total photon attenuation in BPE.
  - The W shower shape differs by 1–7% depending on depth band. That pattern is the same on 11.2, so it is Geant4 EM physics; its mechanism is open.
- **Exiting particles (BPE; nothing EM leaves 50 cm of W):**
  - photons 0.99–1.01 (fluence and current);
  - e± current 0.986–1.025.
- **Transport thresholds differ, but only below the 100 keV scoring threshold and below the depth bins.** No matched-threshold run is needed.

## Setup

| | |
|---|---|
| Geant4 | Campaign `photonuc_v114u` (`make_jobs.py`): photonuc's `PN_GRID` with the single config `allhad_c0h0_v114u`, binary `g4fluka114u_d7132382e370`. OSPool cluster 42804281, 120/120 jobs, 2026-10-28. photonuc's events per job, but 10 seeds per point (photonuc had 1–10), for seed-spread errors. |
| FLUKA | photonuc's `flukapn` jobs (`results/photonuc/fluka_flukapn_*`, 5 cycles each), reused unchanged. |
| FLUKA e± / photon current | `run_fluka_current.py`: 10 local runs per BPE point (4×10⁶ primaries for γ, 2×10⁶ for e⁻). Plain `fluka` runs photonuc's deck with USERDUMP removed (the tally lives in `flukapn`'s user routines; physics identical) and current USRBDX added (WHAT(1) = −1, units 36/37). The deck keeps its fluence USRBDX: rerun / photonuc fluence is 0.998–1.001 for e± and photons at every point. |
| Analysis | `analyze_emshower.py` writes `results/photonuc_v114u/analysis/{pn_source,slab}.csv`; `--ctx` adds 11.2. Errors are the standard error over G4 seeds and FLUKA cycles (or reruns). G4 slab observables use the prompt scorers (`*Prompt_*.csv`). Tooling changes: `analyze_photonuc.py --ref=<campaign>` (FLUKA from another campaign); `analyze_wave2.collect()` reads particle-beam tags; `run_v114m_local.py` runs particle beams. |
| Diagnostics | `pn_finalstate.py`: photonuclear final states from `/tracking/verbose 1` with the EM photon processes off. Logs and macros are in `results/photonuc_v114u/finalstate/`. `photon_attenuation.py`: narrow-beam transmission through a thin slab in both codes, giving μ_G4/μ_FLUKA; results in `results/photonuc_v114u/attenuation/`. |

All ratios are G4 / FLUKA. Errors are 1σ.

## 1. Photonuclear source (goal 1)

### Per point

"int" = photonuclear + electronuclear interactions per primary. "n" = neutrons emitted at those vertices. "TL" = neutron track length in the slab (from USRBIN / mesh). The 11.2 column is the 11.2.0 interface's interaction ratio (2× W cross section; photonuclear lost above 100 MeV).

| Point | int | n | n/int G4 / FLUKA | leak up | leak down | TL | 11.2 int |
|---|---|---|---|---|---|---|---|
| W γ 15 | 0.888 ± 0.007 | 0.796 ± 0.007 | 0.980 / 1.094 | 0.800 ± 0.009 | 0.63 ± 0.12 | 0.798 ± 0.008 | 1.95 |
| W γ 50 | 1.052 ± 0.015 | 0.822 ± 0.014 | 1.059 / 1.356 | 0.827 ± 0.015 | 0.50 ± 0.20 | 0.836 ± 0.015 | 2.55 |
| W γ 200 | 1.001 ± 0.005 | 0.841 ± 0.010 | 1.115 / 1.327 | 0.886 ± 0.012 | 0.92 ± 0.23 | 0.878 ± 0.013 | 2.18 |
| W γ 1000 | 0.984 ± 0.005 | 0.797 ± 0.005 | 1.086 / 1.341 | 0.823 ± 0.007 | 1.20 ± 0.20 | 0.868 ± 0.010 | 2.22 |
| W e⁻ 2000 | 0.992 ± 0.005 | 0.809 ± 0.005 | 1.090 / 1.337 | 0.835 ± 0.009 | 1.12 ± 0.14 | 0.856 ± 0.010 | 2.23 |
| W e⁻ 5000 | 0.993 ± 0.004 | 0.806 ± 0.004 | 1.091 / 1.343 | 0.843 ± 0.006 | 1.00 ± 0.13 | 0.856 ± 0.007 | 2.22 |
| BPE γ 15 | 0.107 ± 0.005 | 0.054 ± 0.002 | 0.426 / 0.846 | 0.067 ± 0.011 | 0.053 ± 0.006 | 0.052 ± 0.002 | 0.114 |
| BPE γ 50 | 1.627 ± 0.018 | 0.139 ± 0.003 | 0.054 / 0.631 | 0.198 ± 0.009 | 0.159 ± 0.007 | 0.164 ± 0.006 | 1.618 |
| BPE γ 200 | 1.219 ± 0.013 | 1.206 ± 0.016 | 0.996 / 1.006 | 1.292 ± 0.026 | 1.157 ± 0.017 | 1.428 ± 0.020 | 0.041 |
| BPE γ 1000 | 0.976 ± 0.006 | 1.112 ± 0.013 | 1.123 / 0.986 | 1.166 ± 0.017 | 1.066 ± 0.014 | 1.147 ± 0.015 | 0.053 |
| BPE e⁻ 2000 | 1.059 ± 0.012 | 0.795 ± 0.012 | 0.517 / 0.689 | 0.894 ± 0.032 | 0.870 ± 0.022 | 0.895 ± 0.019 | 0.666 |
| BPE e⁻ 5000 | 1.091 ± 0.013 | 0.912 ± 0.015 | 0.601 / 0.719 | 1.048 ± 0.035 | 0.965 ± 0.017 | 1.031 ± 0.022 | 0.647 |

Against the brief's expectation:
- **W ≈ 1:** holds for the interaction rate, which matches the 11.2 `pnxs` variant (0.90 / 1.04 / 1.00 at 15 / 50 / 200 MeV). The neutrons do not follow.
- **BPE unchanged from 11.2:** holds for the 15/50 MeV interaction rates, but not for the neutrons at 50 MeV or in the e⁻ showers (11.4.2 carbon break-up, §1.3). At ≥200 MeV, 11.4.2 has the photonuclear interactions that 11.2.0's general-process bug dropped.

### 1.1 Cross section per photon-energy band

Effective cross section = photonuclear interactions / (atom density × photon track length), from the vertex tally. In W it is per atom; in BPE it is per cm (macroscopic). Photon track length agrees to 1–10% in every band (the largest differences are below 10 MeV).

| Photon energy [MeV] | <10 | 10–25 (GDR) | 25–150 | 150–500 | >500 |
|---|---|---|---|---|---|
| W, ratio | 1.67–1.85 | 0.88–0.95 | 0.95–1.08 | 1.18–1.40 | 0.96–1.07 |
| W, FLUKA (mb) | 0.6–1.5 | 243–407 | 17–22 | 28–43 | 32–34 |
| BPE, ratio | — | 0.97–1.05 (≥50 MeV beams); 0.107 at the 15 MeV beam | 1.11–1.64 | 1.03–1.23 | 0.97–1.06 |

- **W GDR.** At 0.88–0.95 this is the CHIPS cross section that 11.3+ uses for Z = 74. It is the same as the 11.2 `pnxs` variant; 11.2 default gave 2.0.
- **W <10 MeV.** This band is sub-threshold absorption that Geant4 samples and FLUKA does not record (photonuclear study). It has n/int 0.17 and carries ~10% of the W γ 50 MeV interactions. It shifts n/int but not the neutrons.
- **W 150–500 MeV** (Δ region, Bertini in Geant4) is 1.2–1.4 but carries only 0.5–2% of interactions.
- **BPE 15 MeV.** Boron dominates, and FLUKA has ~9× the B cross section (known, unchanged).
- **BPE 25–150 MeV.** The carbon 1.65× at the 50 MeV beam is also known and unchanged. The broader e⁻-shower spectra dilute it to 1.1.

### 1.2 Neutrons per interaction in W: the 11.4.2 de-excitation

By photon-energy band, all W points:

| | <25 MeV | 25–150 MeV | ≥150 MeV |
|---|---|---|---|
| FLUKA | 1.13–1.15 | 3.5–4.0 | 7.0–9.8 |
| G4 11.4.2 | 0.87–0.91 | 2.79–3.16 | 6.9–8.4 |
| G4 11.2 (context) | 1.04–1.08 | 4.1–4.5 | — |

The neutron spectrum and leakage carry the same deficit:
- Below 1 MeV, G4 has 0.67–0.75× FLUKA's vertex neutrons per interaction.
- Leakage at 1 eV–100 keV is 0.56–0.71 and at 0.1–20 MeV 0.83–0.91.

**Direct check** (`pn_finalstate.py`; 2000 photons at 12 MeV on W, EM photon processes off; ~1180 interactions per version):

| | n / int | γ / int | secondary KE / int | residual = target (no neutron) |
|---|---|---|---|---|
| 11.4.2 | 0.872 | 4.25 | 5.39 MeV | ¹⁸⁴W, ¹⁸⁶W appear (58 events) |
| 11.2.0 | 0.991 | 2.95 | 4.44 MeV | none |

At 12 MeV (above S_n, below the 2n threshold), about 13% of 11.4.2's interactions de-excite W entirely by gamma emission, carrying the full ~12 MeV in gammas. That costs a neutron and adds ~1 MeV of gamma energy per interaction on average.

Three mechanisms make up the W n/int ratio of 0.80–0.90:
1. this radiative de-excitation (new in 11.4.2);
2. the (γ,2n) channel at 15 MeV, which is 0.8% in Geant4 vs 9.4% in FLUKA (11.2: 0.4%; already known);
3. at 50 MeV, the sub-threshold bookkeeping above. G4's P(0n) is 18.5% at 50 MeV, of which ~10 points are sub-threshold.

**Version change.** The 11.2 → 11.4.2 de-excitation History has many changes:
- emission-probability integration (V11-03-03/04/16);
- the evaporation factory (V11-03-22);
- the pre-compound upper limit (V11-03-24);
- the defaults the log prints: the pre-compound inverse cross section went from 3 to 1, and the discrete residual excitation flag from 1 to 0.

None of these has a UI switch, and this study has not pinned the change to one of them (open item 4).

### 1.3 Neutrons per interaction in BPE: ¹²C → 3α

At 25–150 MeV photon energy, 11.4.2 gives 0.053–0.058 neutrons and 0.007 protons per interaction. FLUKA gives 0.42–0.64 n and 0.69 p; 11.2 gave 0.66 n and 0.66 p.

**Direct check** (30k photons at 50 MeV on BPE, EM photon processes off):

| | Final states | n / int | Secondary KE |
|---|---|---|---|
| 11.4.2 (133 interactions) | 127 are exactly 3α | 0.04 | 42.5 MeV = 50 − 7.27 MeV (the 3α Q value) |
| 11.2.0 (126 interactions) | n, p, d, ⁶Li, α mixtures; 3α in 10% | 0.64 | 23.1 MeV |

**Cause.** The de-excitation History entry V11-03-19 (2025-08-31) reads: `G4FermiBreakUpVI` "removed the limit on excitation energy from the condition of the model applicability". The same entry raises the Fermi break-up range to Z ≤ 9, A ≤ 17.

The 11.2 log prints "Limit excitation energy for Fermi BreakUp 20 MeV"; the 11.4.2 log has no such line and shows Fermi break-up `ModelVI`. So in 11.4.2, a ¹²C excited to ~40 MeV goes straight to Fermi break-up instead of pre-compound/evaporation. Fermi break-up of excited ¹²C favours 3α.

The <25 MeV band was already low in 11.2 (0.05–0.07 vs FLUKA 0.34–0.38) because Fermi break-up applied there in both versions. Boron (Z = 5) is affected too: at 50 MeV, n/int on B is 0.68 vs 1.02 in 11.2.

Consequences for the energy deposit:
- The alphas stop within a mm, while neutrons escape. This is the +10.6% energy deposited in the first BPE cm at γ 50 MeV, where the EM deposit is still small.
- In BIB terms, BPE (and any light-nucleus material) photonuclear neutrons below the Δ region are nearly absent in 11.4.2.

**Attribution: from the code history plus the log; not tested with a switch.** There is no UI command for the limit, and testing it needs a diagnostic build (open item 5).

**This study's view, not the paper's.** Measured ¹²C photodisintegration at 20–50 MeV is dominated by (γ,p) and (γ,n). The 3α channel is a small fraction. So 95% 3α looks like a model regression worth reporting upstream.

### 1.4 Above 150 MeV in BPE

At γ 200 MeV the interactions are 1.22 (cross section 1.23 in the 150–500 band) and n/int matches. Leaked neutrons at 1 eV–20 MeV are 1.5–2.3× FLUKA, giving track length 1.43.

At 1 GeV: interactions 0.98, n/int 1.14×, leakage 1.07–1.17, track length 1.15. This is the same pattern as the 11.2 `nogp` variant: Bertini (199 MeV – 6 GeV) gives 1.5–1.8× more <10 MeV vertex neutrons than FLUKA.

## 2. Electronuclear share (goal 2)

| | G4 share of int (of n) | FLUKA share of int (of n) | e⁻-nuclear rate | e⁺-nuclear rate |
|---|---|---|---|---|
| W γ 200 | 0.14% (0.09%) | 0.76% (0.66%) | 0.23 ± 0.03 | 0.16 ± 0.03 |
| W γ 1000 | 0.26% (0.26%) | 0.75% (0.72%) | 0.35 ± 0.05 | 0.34 ± 0.05 |
| W e⁻ 2000 | 0.27% (0.28%) | 0.77% (0.78%) | 0.45 ± 0.03 | 0.24 ± 0.03 |
| W e⁻ 5000 | 0.24% (0.35%) | 0.74% (0.83%) | 0.37 ± 0.05 | 0.27 ± 0.03 |
| BPE e⁻ 2000 | 20.2% (23.2%) | 21.2% (20.1%) | 1.010 ± 0.027 | 0.90 ± 0.22 |
| BPE e⁻ 5000 | 22.1% (24.8%) | 22.8% (22.2%) | 1.062 ± 0.025 | 0.66 ± 0.16 |

The rate columns are G4/FLUKA. 11.2 gave 0.56–1.07 in W (photonuclear study: 0.64% of interactions).

**Cause.** It is in the cross section per e± track length (W e⁻ 5 GeV).
- Above 25 MeV the e± track lengths agree to 2–7%.
- Below 25 MeV the e⁻ track length (as tallied, ≥1 MeV) is 1.3× in Geant4 (90 vs 69 cm per primary), while e⁺ agrees. Energy deposited matches, so this is probably tally-side; it is not investigated here and doesn't change the conclusion.

| e± energy | FLUKA | G4 11.4.2 | G4 11.2 |
|---|---|---|---|
| <25 MeV | 0.17–0.24 mb | **0** (0 of ~100 expected) | 0.15–0.26 mb |
| 25–150 MeV | 4.7–4.8 mb | **0.46–0.49 mb** | 3.4–4.2 mb |
| 150 MeV–1 GeV | 8.0–8.6 mb | 8.0–8.9 mb | 7.7 mb |
| >1 GeV | 7.7–14 mb | 11.5–14 mb | 8.9–12.6 mb |

- Process, model and data-set names are the same in both versions (`electronNuclear`, `G4ElectroVDNuclearModel`, `ElectroNuclearXS`), so the change is inside the 11.4.2 electronuclear cross section at low energy. Which change it is is open (item 6).
- BPE agrees because its electronuclear rate is carried by the primary above 1 GeV. BPE shows the same low-energy drop, on a handful of events: 25–150 MeV is 0.17–0.30×.
- **Impact.** In W it removes ~0.5% of photonuclear-type interactions, so it is negligible for the neutron source, as the brief expected for the share.

## 3. Slab EM observables (goal 3)

Prompt G4 scorers throughout. Decay products change the BPE e± and photon totals by <0.05%, and W energy deposited by <0.03% overall (2–3% only in the 14–50 cm band, which is neutron-dominated).

### 3.1 Energy deposited

| Point | Total | Edep / E0 (FLUKA) | Depth bands (ratio) |
|---|---|---|---|
| W γ 15 | 1.000 ± 0.000 | 0.969 | 0–0.7 cm 0.988 · 0.7–1.75 0.996 · 1.75–3.5 1.019 · 3.5–7 1.043 · 7–14 0.99 · 14–50 0.83 |
| W γ 50 | 0.998 | 0.986 | 0.981 · 0.982 · 1.026 · 1.068 · 1.062 · 0.90 |
| W γ 200 | 0.999 | 0.992 | 0.997 · 0.986 · 1.002 · 1.036 · 1.055 · 0.93 |
| W γ 1000 | 0.999 | 0.994 | 1.020 · 0.997 · 0.993 · 1.012 · 1.035 · 1.02 |
| W e⁻ 2000 | 0.999 | 0.994 | 1.011 · 0.993 · 0.993 · 1.020 · 1.043 · 0.96 |
| W e⁻ 5000 | 1.000 | 0.995 | 1.036 · 1.006 · 0.992 · 1.003 · 1.030 · 0.93 |
| BPE γ 15 | 0.990 ± 0.001 | 0.103 | 0.987–0.993, flat |
| BPE γ 50 | 0.996 ± 0.001 | 0.044 | 0–1 cm 1.106 · 1–2.5 1.023 · then 1.002 → 0.989 |
| BPE γ 200 | 0.984 ± 0.001 | 0.014 | 0.982–0.992 |
| BPE γ 1000 | 0.984 ± 0.001 | 0.0034 | 0.962–0.985 |
| BPE e⁻ 2000 | 1.000 ± 0.000 | 0.012 | 0.999–1.000 |
| BPE e⁻ 5000 | 1.000 ± 0.000 | 0.005 | 1.000 |

W depth bands (cm from the upstream face; X0 = 0.35 cm): 0–2, 2–5, 5–10, 10–20, 20–40 and 40–143 X0.

**W.** The totals match to ≤0.2%. The 0.5–3% of E0 that leaves the slab (upstream albedo and neutrons) or goes into nuclear binding is not scored separately.

The shape differs. Up to 200 MeV, Geant4 deposits 1–2% less in the first 5 X0 and 2–7% more at 5–40 X0. At 1–5 GeV the pattern moves to +1–4% at the face and +3–4% at 20–40 X0.

The 40–143 X0 band (≤0.1% of the total) is neutron-driven and follows the photonuclear neutron deficit (0.83–0.96).

Mechanism:
- **Not 11.4.2-specific.** The 11.2 `pnxs` run (same cross-section class, 11.2 EM and de-excitation) gives the same bands to ≤0.5% at γ 15 and 50 MeV: 0.991 · 0.994 · 1.014 · 1.043 and 0.980 · 0.980 · 1.026 · 1.072.
- **Not total attenuation at the W minimum.** Narrow-beam μ_G4/μ_FLUKA through 1 cm W (`photon_attenuation.py`, 2×10⁶ photons per code and energy):

| Energy [MeV] | 1 | 2 | 3.5 | 6 | 10 | 15 |
|---|---|---|---|---|---|---|
| μ_G4/μ_FLUKA | 1.015 ± 0.002 | 1.002 ± 0.001 | 1.0007 ± 0.0008 | 1.008 ± 0.002 | 1.015 ± 0.001 | 0.993 ± 0.002 |

  The minimum agrees to 0.1%, and the higher G4 μ at 6–10 MeV would make the shower shallower, not deeper. The extra depth must come from the photon spectrum the shower produces (bremsstrahlung, pair, e± transport), not from attenuation. Not pinned down (open item 1).

**BPE γ beams.** The deficit follows the total photon attenuation in BPE. From the unscattered survivors in the slab exit spectrum, μ_G4/μ_FLUKA is 0.986 ± 0.001 at 15 MeV, 1.011 ± 0.001 at 50 MeV and 0.984 ± 0.001 at 200 MeV.
- Here energy deposited ∝ conversions, with δEdep/Edep ≈ 0.9 δμ/μ. That gives −1.3% at 15 MeV and −1.5% at 200 MeV, against the observed −1.0% and −1.6%.
- 1 GeV survivors are above the 0.5 GeV upper edge of the exit spectrum, so they can't be measured there; the −1.6% is consistent by analogy.
- At 50 MeV the prediction (+1.0%), plus the extra deposit from 3α (~+1%), does not match the observed −0.4% (open item 2).
- The process split behind the μ difference (pair on nuclei vs electrons, Compton) is not separated. The sign change between 15, 50 and 200 MeV points to different pair-production parametrisations in an H-rich material.

**BPE e⁻ beams** agree to 0.02% in every band. These are the observables most sensitive to electron transport and thresholds.

### 3.2 Exiting photons and e± (downstream face, 0.1 MeV – 0.5 GeV)

In W, nothing EM exits 50 cm (143 X0): ≤10⁻¹⁰ photons/cm² per primary in either code. W exit tallies test only neutrons.

| BPE point | Photon fluence | Photon current | e± current | e± fluence (not comparable) |
|---|---|---|---|---|
| γ 15 | 1.001 | 1.002 | 1.023 ± 0.002 | 1.30 |
| γ 50 | 1.000 | 1.001 | 0.995 ± 0.002 | 1.12 |
| γ 200 | 1.006 | 1.005 | 0.986 ± 0.001 | 1.07 |
| γ 1000 | 1.008 ± 0.001 | 1.006 ± 0.002 | 0.990 ± 0.002 | 1.11 |
| e⁻ 2000 | 0.991 | 0.992 | 1.025 ± 0.001 | 1.30 |
| e⁻ 5000 | 0.998 | 0.998 | 1.023 ± 0.002 | 1.31 |

Errors ≤0.001 where not given.
- **Photons** agree to ≤1%.
- **e± current.** At γ 200 and 1000 MeV (−1.0 to −1.4%) it follows the fewer conversions (μ −1.6%). The e⁻ beams and γ 15 MeV are +2.3–2.5%. That is the same size as the 1.00–1.04 of the neutron-beam study, and not a threshold effect (§4). Open item 3.
- **e± fluence** is the known grazing-angle artifact (1/cosθ weight, `kMinCos`) and is not used.

## 4. EM transport thresholds (goal 4)

| | FLUKA (DEFAULTS PRECISIO; EMFCUT cards commented out) | Geant4 (0.1 mm range cut) |
|---|---|---|
| W, e± production (δ rays) | 100 keV (Ae = 0.611 MeV total) | e⁻ 352 keV, e⁺ 338 keV |
| W, e± transport cut | 100 keV (Ecut 0.611 MeV total) | none above 1 keV ("Lowest e+e- kinetic energy") |
| W, photon production / transport | 33.3 keV / 33.3 keV (Ap, Pcut) | 36.3 keV / none |
| BPE, e± production | 100 keV | e⁻ 90 keV, e⁺ 89 keV |
| BPE, e± transport cut | 100 keV | 1 keV |
| BPE, photon production / transport | 33.3 keV / 33.3 keV | 0.99 keV / none |
| Both | fluorescence on | fluorescence + Auger on |
| Both | same mean excitation energy (W 727 eV, BPE 48.39 eV) and radiation length (W 3.504 mm, BPE 48.83 cm) | |

Sources: FLUKA `.out` (EMF region table, "Quantities/Biasing associated with each media"); Geant4 `/run/dumpCouples` after `/run/beamOn 0`, and the EM parameter block of the job log.

**They don't matter for goal 3.** Every difference sits below 100 keV in energy and below ~0.15 mm in space:
- the CSDA range of a 100 keV electron is ~0.15 mm in BPE and ~10 µm in W;
- a 352 keV δ-ray in W travels ~0.1 mm;
- the depth bins are 0.35 mm (BPE) and 1.67 mm (W);
- both codes score exiting particles only above 100 keV;
- the energy carried by <33 keV photons is negligible (one or two Compton scatters can't reach it from MeV energies).

The BPE e⁻-beam energy deposit (1.000 ± 0.0002 in every band) is the direct check. No matched-threshold run is proposed.

## 5. Attribution summary

| Difference | Size | Mechanism | Status |
|---|---|---|---|
| W photonuclear interactions | 0.98–1.05 (0.89 at 15 MeV) | 11.3+ CHIPS for Z = 74; GDR band 0.88–0.95 | matched; small CHIPS-vs-FLUKA GDR residual |
| W photonuclear neutrons | 0.80–0.84 (TL 0.86–0.88) | 11.4.2 de-excitation: ~13% radiative GDR decays, fewer n at all energies; (γ,2n) 0.8% vs 9.4% | attributed by final states; code change not pinned |
| BPE neutrons, γ 15 MeV | 0.054 | B cross section 9× lower (known) + B n/int 0.43 vs 0.85 | attributed |
| BPE neutrons, γ 50 MeV | 0.14 | ¹²C cross section 1.6× (known) × 3α break-up (11.4.2 Fermi break-up, V11-03-19) | attributed (history + log) |
| BPE neutrons, e⁻ beams | 0.80–0.91 | 3α in the GDR / quasi-deuteron range; Bertini excess above 200 MeV partly cancels | attributed |
| BPE neutrons, γ ≥200 MeV | 1.11–1.21 (TL 1.15–1.43) | Bertini low-energy neutron excess; Δ-region cross section 1.03–1.23 | attributed (as 11.2 `nogp`) |
| Electronuclear in W | rate 0.16–0.45 | 11.4.2 cross section 0 below 25 MeV, 0.1× at 25–150 MeV | attributed to the cross section; negligible |
| W energy deposited | 0.998–1.000 | — | matched |
| W shower shape | 1–7% by band | Geant4 EM, same in 11.2; not attenuation at the minimum | open (1) |
| BPE γ energy deposited | 0.984–0.996 | total photon μ in BPE ±1.5% | 15/200 MeV attributed; 50 MeV open (2) |
| BPE e⁻ energy deposited | 1.000 | — | matched |
| BPE photons exiting | 0.99–1.01 | — | matched |
| BPE e± current | 0.986–1.025 | γ ≥200 MeV: conversions; +2.5% for e⁻ / γ 15 MeV | partly open (3) |

## Open items

1. **W shower depth shape.** Test with narrow-beam bremsstrahlung and pair spectra, or e± transport, in thin W: the same thin-slab method, with an e⁻ beam and the exit photon spectrum.
2. **BPE γ 50 MeV energy deposited** (−0.4% vs the +1% that μ predicts).
3. **BPE e± current +2.5%** for e⁻ beams and γ 15 MeV.
4. **The W de-excitation change.**
   - Which 11.3/11.4 change makes ~13% of W GDR decays radiative.
   - A test needs a diagnostic build that sets `G4DeexPrecoParameters` (pre-compound inverse cross section 3, discrete residual excitation on, Fermi break-up limit 20 MeV) before initialisation. This would be a variant, so it is **proposed to the user, not run**.
   - This study's view: the GDR (γ,γ) branch in W is ~1% in data, so 13% looks too high.
5. **The Fermi break-up limit** (V11-03-19) as the cause of ¹²C → 3α: confirm with the same diagnostic build (limit 20 MeV). Proposed, not run.
6. **11.4.2 electronuclear cross section below 150 MeV.** Read `G4ElectroNuclearCrossSection` in 11.4.2 and compare with 11.2.0.

## Consequences for the paper

- **The W photonuclear neutron source is the BIB-relevant number.**
  - In 11.4.2 + interface + unified configuration, it is 0.80–0.84 of FLUKA, with the interaction rate matched.
  - The gap is now in Geant4's own de-excitation, with no UI switch. It is a new Part B knob gap ("photonuclear final state, 11.4.2 de-excitation").
  - The interface does not help: photonuclear stays with Geant4 models.
- **Light materials (BPE)** lose almost all photonuclear neutrons below the Δ region (3α). For the nozzle (W) this is minor; for BPE shielding or light detector materials it is not.
- **The EM shower itself is not a gap:**
  - W energy deposited is ≤0.2%, BPE ≤1.6%;
  - photon exit agrees to ≤1%;
  - the thresholds are immaterial;
  - the W depth shape (1–7%) is a stated residual.
