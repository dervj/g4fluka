# EM showers in W and BPE: Geant4 11.4.2 + FLUKA interface (unified configuration) vs FLUKA

This carries out `EM_SHOWER_HANDOFF.md`. The beams are photons at 15/50/200/1000 MeV and electrons at 2/5 GeV, on the W 50 cm and BPE 10.5 cm slabs. Geant4 is the unified configuration `allhad_c0h0_v114u`, compared against standalone FLUKA 4-5.2 with the MAIA photonuclear cards. The 11.2.0 interface numbers from the photonuclear campaign appear as context only. Date: 2026-10-28.

**How to read the attributions.** Every attribution is tagged with its basis:

| Tag | Meaning | How the paper should state it |
|---|---|---|
| **[M] measured** | A run or tally in this study shows the mechanism and accounts for the size of the difference. | As the attribution. |
| **[I] inferred** | Code history, logs, analogy with an earlier study, or a sign/size estimate. No measurement in this study isolates it. | As "consistent with" / "likely", or not at all. |
| **[O] open** | No mechanism accounts for it. | As open. |

The paper attributes differences and does not say which code is right. Whether either code agrees with measured photonuclear or EM data was not examined here.

## Result in brief

- **W photonuclear interactions match FLUKA** [M]. The ratio is 0.98–1.00 in showers, 0.89 at 15 MeV and 1.05 at 50 MeV; 11.2.0 gave 1.95–2.55. The effective cross section per photon-energy band shows it: the giant-resonance band is 0.88–0.95, from the CHIPS cross section that 11.3+ uses for Z = 74.
- **W photonuclear neutrons are 0.80–0.84 of FLUKA** (neutron track length 0.85–0.88).
  - [M] At every point except the 15 MeV beam, fewer neutrons per interaction in the giant-resonance band (photons <25 MeV) carry 81–107% of the deficit. At 15 MeV they carry 45%; the 0.89 interaction rate (giant-resonance cross section) carries the rest. 89–105% of the missing neutrons are below 1 MeV.
  - [M] At 12 MeV, 12.8% of 11.4.2's interactions emit no neutron (11.2: 0.9%), and at 15 MeV FLUKA has 9.4% (γ,2n) against Geant4's 0.8%.
  - [M] 11.4.2 vs 11.2 final states show the change is in the de-excitation, at the same model and cross section.
  - [I] Which 11.3/11.4 de-excitation change causes it is not identified.
- **BPE photonuclear neutrons** are 0.05 (γ 15 MeV), 0.14 (γ 50 MeV), 0.80–0.91 (e⁻) and 1.11–1.21 (γ ≥200 MeV). Measured mechanisms [M]:
  - the boron/carbon cross sections (known);
  - photo-excited ¹²C ends in 3α in 95% of 50 MeV interactions (11.2: 10%);
  - the Δ-region cross section, 1.23 at 200 MeV;
  - Bertini's neutrons per interaction at 1 GeV.
  - [I] That the 3α comes from the removed Fermi break-up excitation limit (V11-03-19) is code history plus log.
- **Electronuclear in W** is 0.14–0.26% of interactions vs 0.74–0.77% in FLUKA [M]. The cross section per e± track length is zero below 25 MeV and 0.1× at 25–150 MeV. It is negligible for the neutron source.
- **Energy deposited.**
  - W: 0.998–1.000 [M, matched]. BPE e⁻: 1.000 [M, matched].
  - BPE γ: 0.984–0.996. Measured attenuation accounts for about 60% at 15, 200 and 1000 MeV [M, partial]; the rest, and all of 50 MeV, is open.
  - W shower shape: differs by 1–7% depending on depth band. Geant4's total photon attenuation in W is measured 0.7–2.2% lower at 15–200 MeV, which points the right way, but the size is not shown [I]. The pattern is the same on 11.2 [M].
- **Exiting particles (BPE; nothing EM leaves 50 cm of W):**
  - photons 0.99–1.01 [matched within 1%];
  - e± current 0.986–1.025 (γ ≥200 MeV consistent with attenuation [I]; +2.5% open).
- **Transport thresholds** differ, but only below the 100 keV scoring threshold and below the depth bins [M via the BPE e⁻-beam energy deposit]. No matched-threshold run is needed.

## Setup

| | |
|---|---|
| Geant4 | Campaign `photonuc_v114u` (`make_jobs.py`): photonuc's `PN_GRID` with the single config `allhad_c0h0_v114u`, binary `g4fluka114u_d7132382e370`. OSPool cluster 42804281, 120/120 jobs, 2026-10-28. photonuc's events per job, but 10 seeds per point (photonuc had 1–10), for seed-spread errors. |
| FLUKA | photonuc's `flukapn` jobs (`results/photonuc/fluka_flukapn_*`, 5 cycles each), reused unchanged. |
| FLUKA e± / photon current | `run_fluka_current.py`: 10 local runs per BPE point (4×10⁶ primaries for γ, 2×10⁶ for e⁻). Plain `fluka` runs photonuc's deck with USERDUMP removed (the tally lives in `flukapn`'s user routines; physics identical) and current USRBDX added (WHAT(1) = −1, units 36/37). The deck keeps its fluence USRBDX: rerun / photonuc fluence is 0.998–1.001 for e± and photons at every point. |
| Analysis | `analyze_emshower.py` writes `results/photonuc_v114u/analysis/{emshower.txt, pn_source.csv, slab.csv}`; `--ctx` adds 11.2. Tables [1]–[8]: source, n/int, cross sections, leakage, slab observables, primary attenuation, neutron budget, neutron spectrum. Errors are the standard error over G4 seeds and FLUKA cycles (or reruns). G4 slab observables use the prompt scorers (`*Prompt_*.csv`). Tooling: `analyze_photonuc.py --ref=<campaign>`; `analyze_wave2.collect()` reads particle-beam tags; `run_v114m_local.py` runs particle beams. |
| Figures | `plot_emshower.py` writes `results/photonuc_v114u/figures/*.{png,pdf}` from the CSVs above, the attenuation runs and the tracking logs: `em_observables`, `edep_depth`, `attenuation`, `pn_source`, `pn_budget`, `pn_multiplicity_W`, `vertex_n_spectrum_W`, `c12_finalstate_BPE`. |
| Diagnostics (local, same configuration) | `pn_finalstate.py`: photonuclear final states from `/tracking/verbose 1` with the EM photon processes off, on 11.4.2 and 11.2.0. BPE 50 MeV; W 12, 50 and 500 MeV. Logs, macros and `summary.txt` are in `results/photonuc_v114u/finalstate/`. `photon_attenuation.py`: narrow-beam transmission through a slab in both codes, giving μ_G4/μ_FLUKA. W 1 cm at 1–200 MeV; BPE 50 cm at 15–450 MeV. Results in `results/photonuc_v114u/attenuation/*.txt`. |

All ratios are G4 / FLUKA. Errors are 1σ.

## 1. Photonuclear source (goal 1)

### Per point

"int" = photonuclear + electronuclear interactions per primary. "n" = neutrons emitted at those vertices. "TL" = neutron track length in the slab (from USRBIN / mesh). The 11.2 column is the 11.2.0 interface's interaction ratio (2× W cross section; photonuclear lost above 100 MeV).

| Point | int | n | n/int G4 / FLUKA | leak up | leak down | TL | 11.2 int |
|---|---|---|---|---|---|---|---|
| W γ 15 | 0.888 ± 0.007 | 0.796 ± 0.007 | 0.980 / 1.094 | 0.800 ± 0.009 | 0.63 ± 0.12 | 0.798 ± 0.008 | 1.95 |
| W γ 50 | 1.052 ± 0.015 | 0.822 ± 0.014 | 1.059 / 1.356 | 0.827 ± 0.015 | 0.50 ± 0.20 | 0.836 ± 0.015 | 2.55 |
| W γ 200 | 1.001 ± 0.005 | 0.841 ± 0.010 | 1.115 / 1.327 | 0.886 ± 0.012 | 0.92 ± 0.23 | 0.878 ± 0.013 | 2.18 |
| W γ 1000 | 0.984 ± 0.005 | 0.797 ± 0.005 | 1.087 / 1.341 | 0.823 ± 0.007 | 1.16 ± 0.19 | 0.868 ± 0.010 | 2.22 |
| W e⁻ 2000 | 0.992 ± 0.004 | 0.807 ± 0.005 | 1.087 / 1.337 | 0.832 ± 0.009 | 1.11 ± 0.13 | 0.851 ± 0.011 | 2.23 |
| W e⁻ 5000 | 0.992 ± 0.004 | 0.806 ± 0.004 | 1.091 / 1.343 | 0.842 ± 0.006 | 1.04 ± 0.13 | 0.856 ± 0.007 | 2.22 |
| BPE γ 15 | 0.107 ± 0.005 | 0.054 ± 0.002 | 0.426 / 0.846 | 0.067 ± 0.011 | 0.053 ± 0.006 | 0.052 ± 0.002 | 0.114 |
| BPE γ 50 | 1.627 ± 0.018 | 0.139 ± 0.003 | 0.054 / 0.631 | 0.198 ± 0.009 | 0.159 ± 0.007 | 0.164 ± 0.006 | 1.618 |
| BPE γ 200 | 1.219 ± 0.013 | 1.206 ± 0.016 | 0.996 / 1.006 | 1.292 ± 0.026 | 1.157 ± 0.017 | 1.428 ± 0.020 | 0.041 |
| BPE γ 1000 | 0.976 ± 0.006 | 1.112 ± 0.013 | 1.123 / 0.986 | 1.166 ± 0.017 | 1.066 ± 0.014 | 1.147 ± 0.015 | 0.053 |
| BPE e⁻ 2000 | 1.059 ± 0.012 | 0.795 ± 0.012 | 0.517 / 0.689 | 0.894 ± 0.032 | 0.870 ± 0.022 | 0.895 ± 0.019 | 0.666 |
| BPE e⁻ 5000 | 1.091 ± 0.013 | 0.912 ± 0.015 | 0.601 / 0.719 | 1.048 ± 0.035 | 0.965 ± 0.017 | 1.031 ± 0.022 | 0.647 |

Against the brief's expectation:
- **W ≈ 1:** holds for the interaction rate, which matches the 11.2 `pnxs` variant (0.90 / 1.04 / 1.00 at 15 / 50 / 200 MeV). The neutrons do not follow.
- **BPE unchanged from 11.2:** holds for the 15/50 MeV interaction rates, but not for the neutrons at 50 MeV or in the e⁻ showers (§1.3). At ≥200 MeV, 11.4.2 has the photonuclear interactions that 11.2.0's general-process bug dropped.

### 1.1 Cross section per photon-energy band [M]

Effective cross section = photonuclear interactions / (atom density × photon track length), from the vertex tally. In W it is per atom; in BPE it is per cm (macroscopic). Photon track length agrees to 1–10% per band.

| Photon energy [MeV] | <10 | 10–25 (GDR) | 25–150 | 150–500 | >500 |
|---|---|---|---|---|---|
| W, ratio | 1.67–1.85 | 0.88–0.95 | 0.95–1.08 | 1.18–1.40 | 0.96–1.07 |
| W, FLUKA (mb) | 0.6–1.5 | 243–407 | 17–22 | 28–43 | 32–34 |
| BPE, ratio | — | 0.97–1.05 (≥50 MeV beams); 0.107 at the 15 MeV beam | 1.11–1.64 | 1.03–1.23 | 0.97–1.06 |

- **W GDR.** 0.88–0.95, the same as the 11.2 `pnxs` variant (CHIPS); 11.2 default gave 2.0.
- **W <10 MeV.** Sub-threshold absorption that Geant4 samples and FLUKA does not record (photonuclear study). It has n/int 0.17 and carries ~10% of the W γ 50 MeV interactions. It shifts n/int but not the neutron count.
- **W 150–500 MeV.** Δ region, Bertini in Geant4: 1.2–1.4, but only 0.5–2% of interactions.
- **BPE.** At 15 MeV boron dominates, and FLUKA has ~9× the B cross section. At 50 MeV the carbon cross section is 1.65×. Both are known and unchanged from 11.2.

### 1.2 W neutrons: budget, spectrum and final states [M]

**Budget.** Table [7] splits each point's vertex-neutron deficit by projectile class and photon-energy band, into a rate part and an n/int part:

| W point | G4/FLUKA − 1 | <25 MeV γ: rate / n/int | 25–150 MeV γ: rate / n/int | ≥150 MeV γ: rate / n/int |
|---|---|---|---|---|
| γ 15 | −0.204 | −0.112 / −0.093 | — | — |
| γ 50 | −0.178 | +0.041 / −0.185 | +0.024 / −0.055 | — |
| γ 200 | −0.159 | −0.000 / −0.170 | +0.001 / −0.019 | +0.037 / −0.002 |
| γ 1000 | −0.203 | −0.011 / −0.165 | −0.002 / −0.022 | +0.017 / −0.014 |
| e⁻ 2000 | −0.193 | −0.006 / −0.166 | +0.005 / −0.025 | +0.013 / −0.009 |
| e⁻ 5000 | −0.194 | −0.006 / −0.169 | +0.005 / −0.022 | +0.013 / −0.010 |

Apart from the 15 MeV beam, which also has the 0.888 rate, the deficit is n/int in the giant-resonance band (−0.165 to −0.185). The 25–150 MeV band adds −0.02 to −0.055.

**Spectrum.** Table [8] gives vertex neutrons by neutron energy. Below 1 MeV they are 0.67–0.72; at 1–3 MeV 0.96–1.01. The missing neutrons are low-energy evaporation neutrons. Leakage at 1 eV–100 keV is 0.56–0.71, and at 0.1–20 MeV 0.83–0.91.

**Neutrons per interaction by band:**

| | <25 MeV | 25–150 MeV | ≥150 MeV |
|---|---|---|---|
| FLUKA | 1.13–1.15 | 3.5–4.0 | 7.0–9.8 |
| G4 11.4.2 | 0.87–0.91 | 2.79–3.16 | 6.9–8.4 |
| G4 11.2 (context) | 1.04–1.08 | 4.1–4.5 | — |

**Final states** (`pn_finalstate.py`; photons on 50 cm W, EM photon processes off; same model names and same CHIPS cross section in both versions; ~420–1190 interactions per entry):

| E_γ | Version | n / int | p / int | γ / int | Secondary KE / int |
|---|---|---|---|---|---|
| 12 MeV | 11.4.2 | 0.872 | 0 | 4.25 | 5.4 MeV |
| 12 MeV | 11.2.0 | 0.991 | 0 | 2.95 (+0.67 e⁻, ⟨KE⟩ 60 keV) | 4.4 MeV |
| 50 MeV | 11.4.2 | 3.35 (⟨KE⟩ 2.9 MeV) | 0.26 (⟨KE⟩ 25 MeV) | 6.0 | 22.8 MeV |
| 50 MeV | 11.2.0 | 4.72 (⟨KE⟩ 2.0 MeV) | 0 | 5.7 (+0.86 e⁻, ⟨KE⟩ 120 keV) | 14.4 MeV |
| 500 MeV | 11.4.2 | 9.55 | 1.24 | 3.19 | 353 MeV |
| 500 MeV | 11.2.0 | 9.11 | 1.19 | 3.13 | 368 MeV |

- **At 12 MeV** (all S_n below 12 MeV, every (γ,2n) threshold above it), 12.8% of 11.4.2's interactions emit no neutron, and so de-excite by gammas: 1 − 0.872. In 11.2 it is 0.9%; FLUKA's GDR band has n/int 1.13–1.15. This accounts for the giant-resonance-band deficit:
  - the 0n fraction (~−0.12);
  - plus (γ,2n) at 15 MeV, 0.8% in Geant4 vs 9.4% in FLUKA (from the multiplicity tally; 11.2: 0.4%), together give n/int 0.98 vs 1.09 at the 15 MeV beam.
- **At 50 MeV** 11.4.2 emits fast pre-equilibrium protons (Ta residuals appear) and fewer, harder neutrons than 11.2. FLUKA's n/int in this band (3.5–4.0) lies between the two Geant4 versions. So the 25–150 MeV deficit relative to FLUKA is the net of an 11.2 excess and a larger 11.4.2 reduction.
- **At 500 MeV** (Bertini) the versions agree, matching the small ≥150 MeV term in the budget.

**Code-level cause [I, not identified].** The 11.2 → 11.4.2 de-excitation History has many candidate changes:
- emission-probability integration (V11-03-03/04/16);
- the evaporation factory (V11-03-22);
- the pre-compound upper limit (V11-03-24);
- defaults visible in the log: the pre-compound inverse cross section went from 3 to 1, and the discrete residual excitation flag from 1 to 0.

None has a UI switch (open item 3).

### 1.3 BPE neutrons below 150 MeV: ¹²C → 3α [M], cause [I]

At 25–150 MeV photon energy, 11.4.2 gives 0.053–0.058 neutrons and 0.007 protons per interaction. FLUKA gives 0.42–0.64 n and 0.69 p; 11.2 gave 0.66 n and 0.66 p.

**Final states** (30k photons at 50 MeV on BPE, EM photon processes off):

| | Final states | n / int | Secondary KE |
|---|---|---|---|
| 11.4.2 (133 interactions) | 127 are exactly 3α | 0.04 | 42.5 MeV = 50 − 7.27 MeV (the 3α Q value) |
| 11.2.0 (126 interactions) | n, p, d, ⁶Li, α mixtures; 3α in 10% | 0.64 | 23.1 MeV |

Boron (Z = 5) is reduced too: at 50 MeV, n/int on B is 0.68 vs 1.02 in 11.2. The <25 MeV band was already low in 11.2 (0.05–0.07 vs FLUKA 0.34–0.38).

**Likely cause [I].** The de-excitation History entry V11-03-19 (2025-08-31) reads: `G4FermiBreakUpVI` "removed the limit on excitation energy from the condition of the model applicability", with the Fermi break-up range raised to Z ≤ 9, A ≤ 17. The 11.2 log prints "Limit excitation energy for Fermi BreakUp 20 MeV"; the 11.4.2 log has no such line. That would send ¹²C excited to ~40 MeV straight to Fermi break-up instead of pre-compound/evaporation. It also fits the low <25 MeV band in both versions, since Fermi break-up applied there before as well. It has not been tested with a switch (open item 4).

### 1.4 BPE neutron budgets [M]

| BPE point | G4/FLUKA − 1 | Main terms (from table [7]) |
|---|---|---|
| γ 15 | −0.946 | rate −0.893 (B cross section), n/int −0.053 |
| γ 50 | −0.861 | 25–150 MeV: rate +0.633 (C cross section 1.65×), n/int −1.485 (3α) |
| γ 200 | +0.206 | ≥150 MeV: rate +0.227 (Δ-region cross section 1.23), n/int −0.007 |
| γ 1000 | +0.112 | ≥150 MeV: rate −0.029, n/int +0.156 (Bertini n/int 1.18 vs 1.01) |
| e⁻ 2000 | −0.205 | <25 n/int −0.090 · 25–150 n/int −0.180 · ≥150 rate +0.045 · e⁻-nuclear −0.015 |
| e⁻ 5000 | −0.088 | <25 n/int −0.071 · 25–150 n/int −0.153 · ≥150 rate +0.065, n/int +0.046 |

- **e⁻ beams.** The deficit is n/int below 150 MeV (§1.3). It is partly offset by the ≥150 MeV interaction rate (cross section 1.12–1.15 there). It is **not** Bertini neutron yield, which is +1.5% / +4.6% at these points.
- **γ 200 MeV track length 1.43** (vs vertex neutrons 1.21) comes from a softer vertex spectrum: 1.85–1.93× FLUKA below 10 MeV, 0.83× at 20–100 MeV. γ 1 GeV is similar (1.37–1.64× below 10 MeV), which gives track length 1.15.

## 2. Electronuclear share (goal 2) [M]

| | G4 share of int (of n) | FLUKA share of int (of n) | e⁻-nuclear rate | e⁺-nuclear rate |
|---|---|---|---|---|
| W γ 200 | 0.14% (0.09%) | 0.76% (0.66%) | 0.23 ± 0.03 | 0.16 ± 0.03 |
| W γ 1000 | 0.25% (0.25%) | 0.75% (0.72%) | 0.34 ± 0.04 | 0.32 ± 0.05 |
| W e⁻ 2000 | 0.26% (0.26%) | 0.77% (0.78%) | 0.44 ± 0.03 | 0.23 ± 0.03 |
| W e⁻ 5000 | 0.25% (0.36%) | 0.74% (0.83%) | 0.40 ± 0.04 | 0.27 ± 0.03 |
| BPE e⁻ 2000 | 20.2% (23.2%) | 21.2% (20.1%) | 1.010 ± 0.027 | 0.90 ± 0.22 |
| BPE e⁻ 5000 | 22.1% (24.8%) | 22.8% (22.2%) | 1.062 ± 0.025 | 0.66 ± 0.16 |

The rate columns are G4/FLUKA. 11.2 gave 0.56–1.07 in W (photonuclear study: 0.64% of interactions).

**Cross section per e± track length** (W e⁻ 5 GeV):

| e± energy | FLUKA | G4 11.4.2 | G4 11.2 |
|---|---|---|---|
| <25 MeV | 0.17–0.24 mb | **0** (0 of ~100 expected) | 0.15–0.26 mb |
| 25–150 MeV | 4.7–4.8 mb | **0.46–0.49 mb** | 3.4–4.2 mb |
| 150 MeV–1 GeV | 8.0–8.6 mb | 8.0–8.9 mb | 7.7 mb |
| >1 GeV | 7.7–14 mb | 11.5–14 mb | 8.9–12.6 mb |

- Above 25 MeV the e± track lengths agree to 2–7%.
- Below 25 MeV the tallied e⁻ track length (≥1 MeV) is 1.3× in Geant4 (90 vs 69 cm per primary), while e⁺ agrees. This is not investigated (open item 5) and doesn't affect the conclusion, since Geant4 has zero interactions there.
- Process, model and data-set names are the same in both versions, so the change is inside the 11.4.2 electronuclear cross section at low e± energy. Which code change it is is open (item 6).
- BPE's rate agrees because it is carried by the primary above 1 GeV. BPE shows the same low-energy drop on a handful of events.
- **Impact.** In W it removes ~0.5% of photonuclear-type interactions: negligible for the neutron source.

## 3. Slab EM observables (goal 3)

Prompt G4 scorers throughout. Decay products change the BPE e± and photon totals by <0.05%, and W energy deposited by <0.03% overall (2–3% only in the neutron-dominated 14–50 cm band).

### 3.1 Energy deposited

| Point | Total | Edep / E0 (FLUKA) | Depth bands (ratio) |
|---|---|---|---|
| W γ 15 | 1.000 ± 0.000 | 0.969 | 0–0.7 cm 0.988 · 0.7–1.75 0.996 · 1.75–3.5 1.019 · 3.5–7 1.043 · 7–14 0.99 · 14–50 0.83 |
| W γ 50 | 0.998 | 0.986 | 0.981 · 0.982 · 1.026 · 1.068 · 1.062 · 0.90 |
| W γ 200 | 0.999 | 0.992 | 0.997 · 0.986 · 1.002 · 1.036 · 1.055 · 0.93 |
| W γ 1000 | 1.000 | 0.994 | 1.020 · 0.997 · 0.993 · 1.013 · 1.035 · 1.02 |
| W e⁻ 2000 | 0.999 | 0.994 | 1.011 · 0.994 · 0.993 · 1.020 · 1.042 · 0.95 |
| W e⁻ 5000 | 1.000 | 0.995 | 1.034 · 1.005 · 0.992 · 1.004 · 1.032 · 0.94 |
| BPE γ 15 | 0.990 ± 0.001 | 0.103 | 0.987–0.993, flat |
| BPE γ 50 | 0.996 ± 0.001 | 0.044 | 0–1 cm 1.106 · 1–2.5 1.023 · then 1.002 → 0.989 |
| BPE γ 200 | 0.984 ± 0.001 | 0.014 | 0.982–0.992 |
| BPE γ 1000 | 0.984 ± 0.001 | 0.0034 | 0.962–0.985 |
| BPE e⁻ 2000 | 1.000 ± 0.000 | 0.012 | 0.999–1.000 |
| BPE e⁻ 5000 | 1.000 ± 0.000 | 0.005 | 1.000 |

W depth bands are cm from the upstream face (X0 = 0.35 cm): 0–2, 2–5, 5–10, 10–20, 20–40 and 40–143 X0.

**Total photon attenuation, μ_G4/μ_FLUKA** (`photon_attenuation.py`, narrow beam, 2×10⁶ photons per code and energy, survivors in the exit-spectrum bin holding E0):

| | 1 MeV | 2 | 3.5 | 6 | 10 | 15 | 50 | 200 | 450 |
|---|---|---|---|---|---|---|---|---|---|
| W 1 cm | 1.015 ± 0.002 | 1.002 ± 0.001 | 1.0007 ± 0.0008 | 1.008 ± 0.002 | 1.015 ± 0.001 | 0.993 ± 0.002 | 0.978 ± 0.002 | 0.990 ± 0.001 | — |
| BPE 50 cm | — | — | — | — | — | 0.994 ± 0.001 | 1.002 ± 0.001 | 0.989 ± 0.002 | 0.989 ± 0.001 |

- **W cross-check.** The production runs give an independent measurement: in the 50 cm W slab every primary is absorbed, so its track length in the vertex tally is 1/μ (table [6]). It gives 0.995 ± 0.002, 0.976 ± 0.002 and 0.992 ± 0.002 at 15, 50 and 200 MeV, in agreement. The W 1 GeV value is not usable, because the E0 bin there also collects bremsstrahlung photons.
- **BPE method note.** In the 10.5 cm production slab (μx ≈ 0.15), survivors and track length disagree by ~1.2% in μ (survivors 0.986 / 1.011 / 0.984; track length 0.998 / 1.000 / 0.990 at 15 / 50 / 200 MeV). At that thickness, the photons scattered into the E0 bin matter at the 1% level. The 50 cm values above (μx = 0.66–0.87) supersede both.

**W.**
- **Totals match** to ≤0.2% [M]. The 0.5–3% of E0 that leaves the slab (upstream albedo, neutrons) or goes into nuclear binding is not scored separately.
- **Shape:**
  - Up to 200 MeV, Geant4 deposits 1–2% less in the first 5 X0 and 2–7% more at 5–40 X0. At 1–5 GeV it is +1–4% at the face and +3–4% at 20–40 X0.
  - [M] It is not 11.4.2-specific: the 11.2 `pnxs` run gives the same bands to ≤0.5% at γ 15 and 50 MeV (0.991 · 0.994 · 1.014 · 1.043 and 0.980 · 0.980 · 1.026 · 1.072).
  - [I] Geant4's total μ in W is 0.7–2.2% lower at 15–200 MeV, which delays conversion and points the right way: the largest deficit, at 50 MeV, goes with the largest mid-depth excess (+6–7%). But μ is higher by 0.8–1.5% at 1 and 6–10 MeV, and the minimum agrees to 0.1%. No calculation here shows that the attenuation differences produce the measured band ratios (open item 1).
- **Deepest band** (40–143 X0, ≤0.1% of the total) is 0.83–0.96. It is neutron-driven, and its direction follows the photonuclear neutron deficit [I, not budgeted].

**BPE γ beams.**
- Energy deposited is dominated by the photons that interact, so δEdep/Edep ≈ 0.9 δμ/μ. With the 50 cm μ values that predicts −0.5% (15 MeV) and −1.0% (200 MeV, and 1 GeV using 450 MeV), against −1.0% / −1.6% / −1.6% observed. Attenuation accounts for about 60% [M, partial]; −0.4 to −0.6% is open (item 2).
- At 50 MeV μ predicts +0.2%, and the locally stopped 3α add deposit [I], against −0.4% observed (open item 2).
- The +10.6% in the first cm at γ 50 MeV goes with the 3α (§1.3) [I, not budgeted].

**BPE e⁻ beams** agree to 0.02% in every band [M].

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
- **Photons** agree to ≤1%. The +0.5–0.8% at γ 200/1000 MeV exceeds the ~+0.2% that lower μ adds to the survivors; not attributed.
- **e± current.**
  - At γ 200 and 1000 MeV (−1.0 to −1.4%) it goes the same way as the ~1.1% fewer conversions [I].
  - The e⁻ beams and γ 15 MeV are +2.3–2.5%, the same size as the neutron-beam study's 1.00–1.04. Not a threshold effect (§4); open (item 2).
- **e± fluence** is the known grazing-angle artifact (1/cosθ weight, `kMinCos`) and is not used.

## 4. EM transport thresholds (goal 4) [M]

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
- both codes score exiting particles only above 100 keV.

The BPE e⁻-beam energy deposit (1.000 ± 0.0002 in every band) is the direct check. No matched-threshold run is proposed.

## 5. Attribution summary

| Difference | Size | Mechanism | Basis |
|---|---|---|---|
| W photonuclear interactions | 0.98–1.05 (0.89 at 15 MeV) | Cross section; GDR band 0.88–0.95 (CHIPS) | M |
| W photonuclear neutrons | 0.80–0.84 (TL 0.85–0.88) | Fewer neutrons per GDR interaction: 12.8% no-neutron decays at 12 MeV (11.2: 0.9%), (γ,2n) 0.8% vs 9.4%; plus −0.02 to −0.055 from 25–150 MeV (pre-equilibrium protons, fewer neutrons) | M |
| … which Geant4 code change | — | 11.3/11.4 de-excitation; candidates listed | O |
| BPE neutrons, γ 15 MeV | 0.054 | B cross section (rate −0.89) | M (cross section from the photonuclear study) |
| BPE neutrons, γ 50 MeV | 0.14 | C cross section 1.65×; ¹²C → 3α (n/int −1.49) | M |
| … 3α from Fermi break-up limit removal | — | V11-03-19 + log | I |
| BPE neutrons, e⁻ beams | 0.80–0.91 | n/int below 150 MeV (3α); offset by ≥150 MeV rate | M |
| BPE neutrons, γ 200 MeV | 1.21 (TL 1.43) | Δ-region cross section 1.23; softer vertex spectrum → TL | M |
| BPE neutrons, γ 1 GeV | 1.11 (TL 1.15) | Bertini n/int 1.18, softer spectrum | M |
| Electronuclear in W | rate 0.16–0.44 | Cross section 0 below 25 MeV, 0.1× at 25–150 MeV | M (code change: O) |
| W energy deposited | 0.998–1.000 | — | matched |
| W shower shape | 1–7% by band | Geant4 EM (same in 11.2); W μ 0.7–2.2% lower at 15–200 MeV points the right way | M that it's EM; I for μ; size O |
| W deepest band | 0.83–0.96 | Photonuclear neutron deficit | I |
| BPE γ energy deposited | 0.984–0.996 | Attenuation ~60% at 15/200/1000 MeV | M partial; rest and 50 MeV O |
| BPE γ 50 MeV first cm | +10.6% | 3α stop locally | I |
| BPE e⁻ energy deposited | 1.000 | — | matched |
| BPE photons exiting | 0.99–1.01 | +0.5–0.8% at γ ≥200 MeV not attributed | matched within 1%; residual O |
| BPE e± current, γ ≥200 MeV | 0.986–0.990 | Fewer conversions (μ −1.1%) | I |
| BPE e± current, e⁻ beams and γ 15 MeV | 1.023–1.025 | — | O |
| Thresholds | — | Below scoring threshold and bins | M |

## Open items

1. **W shower depth shape.** The size of the band ratios is not accounted for. Next steps:
   - a narrow-beam e⁻ test in thin W (bremsstrahlung spectrum and e± transport);
   - a calculation that propagates the measured μ(E) differences through the shower.
2. **BPE residuals.**
   - Energy deposited: −0.4 to −0.6% beyond attenuation at 15/200/1000 MeV, and the 50 MeV point.
   - e± current +2.5% for e⁻ beams and γ 15 MeV.
   - Photons +0.5–0.8% at γ ≥200 MeV.
   - The process split of μ (pair on nuclei vs electrons, Compton) is not separated.
3. **The W de-excitation code change.** Which 11.3/11.4 change makes 12.8% of W GDR decays neutron-less and moves energy to pre-equilibrium protons at 50 MeV. A test needs a diagnostic build that sets `G4DeexPrecoParameters` (pre-compound inverse cross section 3, discrete residual excitation on, Fermi break-up limit 20 MeV) before initialisation. This is a variant, so it is **proposed, not run**.
4. **Fermi break-up limit (V11-03-19) as the cause of ¹²C → 3α.** Confirm with the same diagnostic build. Proposed, not run.
5. **G4 e⁻ track length below 25 MeV**, 1.3× FLUKA's in the vertex tally (tally-side?).
6. **11.4.2 electronuclear cross section below 150 MeV.** Read `G4ElectroNuclearCrossSection` in 11.4.2 and compare with 11.2.0.

## Consequences for the paper

- **The W photonuclear neutron source is the BIB-relevant number.**
  - In 11.4.2 + interface + unified configuration, it is 0.80–0.84 of FLUKA with the interaction rate matched.
  - The difference is measured to be fewer neutrons per interaction in Geant4's de-excitation, mostly in the giant resonance.
  - There is no UI switch; it is a new Part B knob gap ("photonuclear final state, 11.4.2 de-excitation").
  - The interface does not help: photonuclear stays with Geant4 models.
- **Light materials (BPE):** below the Δ region, 11.4.2 photonuclear interactions on ¹²C produce almost no neutrons (3α). For the nozzle (W) this is minor; for BPE shielding or light detector materials it is not.
- **The EM shower itself** matches to ≤0.2% (W energy deposited), ≤1.6% (BPE), and ≤1% (exiting photons); the thresholds are immaterial. The W depth shape (1–7%) and the BPE residuals of ≤0.6% are stated residuals whose sizes are not accounted for.
