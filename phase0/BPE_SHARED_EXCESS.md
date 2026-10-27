# BPE shared photon excess: two default-settings mismatches

This answers open question 3 of `BPE_PHOTON_HANDOFF.md`. The question concerns the 1.2–1.4 ratio of photons exiting the BPE slab, interface vs FLUKA (Geant4 11.4.2), which native Geant4 shares.

**Result.** The excess comes from two Geant4 default settings, and each has a switch:
1. the NeutronHP carbon de-excitation;
2. radioactive decay.

With both switched to match FLUKA, the interface's exiting photons sit at 0.95–1.01 of FLUKA at 10, 50, 200 and 500 MeV. 100 MeV was run with NRESP71 only. Exiting neutrons and energy deposited don't change.

**Reproduce.**
- Runs: `run_bpe_shared.sh` (local, about a minute per point).
- Analysis: `analyze_bpe_shared.py`, which writes `results/bpe_shared/analysis.txt`.
- Date: 2026-10-27.

## What the excess is made of

Split by photon-energy band, the interface excess sits mostly below 1 MeV (`analyze_bpe_shared.py`, "G4 interface default" row). The 8–20 MeV band, home of the ¹²C NeutronHP lines that `PAPER_FRAMING.md` gives as the cause, carries only 2–10% of the excess counts. Those lines make the 10–20 MeV *shoulder* of the spectrum, not the integrated ratio.

## Mismatch 1: carbon breakup channels de-excited by gamma (Geant4 NeutronHP)

**The data.** BPE carbon uses the natural-carbon file `6_nat_Carbon` in G4NDL4.7.1; there is no ¹²C file.
- Its (n,n') levels from 7.65 MeV upward and its continuum (MT 52–91) carry ENDF breakup flag LR=23, meaning they break up into 3α.
- Its photon data cover only the 4.439 MeV line.
- (n,α) (F27, MT 107) has a cross section but no final state.

**What Geant4 does by default.** `G4ParticleHPInelasticCompFS` ignores LR and de-excites the residual using the legacy level tables `Inelastic/Gammas/z6.a12` and `z4.a9`. The model that does the breakup correctly, NRESP71, is off by default:

```
/process/had/particle_hp/use_NRESP71_model true   # Idle state, i.e. after /run/initialize
```

**Signature at a 10 MeV beam** (production per primary, `GammaProdFine`, Z=6):
- 0.054 at 0.20–0.25 MeV;
- 0.032 at 3.00–3.05 MeV (the ⁹Be 3.049 MeV level, which is neutron-unbound);
- 0.006 at 1.55–1.65 MeV;
- for comparison, the physical 4.44 MeV line is at 0.081.

At 10 MeV the ¹²C 9.64 MeV level is closed (lab threshold ≈ 10.4 MeV), so these lines are not the earlier 9.6 MeV line.

**Effect of turning NRESP71 on** (exiting photons / FLUKA):

| Beam [MeV] | 10 | 50 | 100 | 200 | 500 |
|---|---|---|---|---|---|
| default | 1.196 | 1.257 | 1.393 | 1.310 | 1.295 |
| + NRESP71 | **0.987** | 1.138 | 1.248 | 1.248 | 1.212 |

- At 10 MeV it closes the excess: every band below 5 MeV lands at 0.88–1.02. Energy deposited moves from 0.988 to 0.999.
- At ≥50 MeV it takes the 8–20 MeV band from 1.1–2.5 down to 0.8–1.07. The other bands above 1 MeV land at 0.8–1.3, mostly within errors of 1. The excess left is below 1 MeV.

## Mismatch 2: radioactive decay on in Geant4, off in the FLUKA reference

**Geant4.** `RadioactiveDecay` is registered for GenericIon, with a lifetime cut of 1 year. The BdxPhot scorer has no time cut. So β⁺ residuals from cascades on carbon, ¹¹C (half-life 20.4 min) and ¹⁰C (19 s), add a 0.511 MeV line and its Compton continuum.

**FLUKA.** The reference input has no `RADDECAY`, so residuals never decay.

**Test.** Two arms:
- Geant4 + NRESP71 with `/process/inactivate RadioactiveDecay`;
- FLUKA with `RADDECAY 2` (semi-analogue) and `DCYSCORE -1` on all USRBDX. FLUKA refuses RADDECAY without `PHYSICS EVAPORAT`, which plain PRECISIO already implies: the same seed gives the same prompt physics.

Exiting photons / FLUKA reference:

| Beam [MeV] | 50 | 200 | 500 |
|---|---|---|---|
| G4 + NRESP71 | 1.138 | 1.248 | 1.212 |
| G4 + NRESP71 − decay | **1.008** | **0.946** | **0.954** |
| FLUKA local rerun, no decay | 1.013 | 0.925 | – |
| FLUKA + RADDECAY | 1.120 | 1.233 | – |
| 0.511 MeV bin: G4 + NRESP71 / FLUKA + RADDECAY | 6.34 / 6.17 | 18.9 / 17.4 | – |

The decay contribution agrees between the codes: it adds 13% / 32% in Geant4 and 11% / 33% in FLUKA at 50 / 200 MeV.

## Full grid with both settings (campaign `v114m`, 2026-10-27)

Config `allhad_c0h0_v114m` (`run_g4_job.sh` g4opts `nresp71,nordm`). BPE ran locally through the production job script (`run_v114m_local.py`), with the `v114` job sizes. Figures: `analyze_v114.py` → `results/v114/analysis/matched_BPE.png`, the per-point spectra in `results/v114/figures/BPE/`, and `fold_bib.py --g4v114`.

| Beam [MeV] | 0.1 | 1 | 10 | 50 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| default | 0.998 | 1.005 | 1.196 | 1.257 | 1.393 | 1.310 | 1.295 | 1.167 |
| matched | 1.009 | 1.000 | 0.990 | 1.012 | **1.077** | 0.985 | 0.969 | 0.988 |

BIB-weighted BPE photons: from 1.265 to 1.015 (energy-weighted), and from 1.052 to 1.001 (count-weighted). Neutrons, neutron track length and energy deposited are unchanged at every point.

**100 MeV** is the one exception. The excess is spread across all photon bands (1.02–1.12), and all five Geant4 seeds sit at 1.06–1.09 against FLUKA's 0.98–1.03. Exiting protons (1.07) and energy deposited (1.017) peak at the same point, with or without the switches. So it is a broad 100 MeV interface-vs-FLUKA feature, not this mechanism. Not investigated.

**W** (OSPool cluster 42728012, 45/45 jobs). NRESP71 can't act in W (no carbon), so only decay-off matters there. Interface / FLUKA, default → matched:

| Beam [MeV] | 0.1 | 1 | 10 | 50 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| Energy deposited, default | 1.012 | 0.985 | 1.009 | 0.990 | 1.000 | 1.003 | 1.004 | 1.005 |
| Energy deposited, matched | 0.963 | 0.940 | 0.983 | 0.959 | 0.962 | 0.966 | 0.974 | 0.979 |
| Photons, default | – | – | 0.96 | 0.987 | 0.944 | 0.971 | 0.995 | 0.991 |
| Photons, matched | – | – | 0.81 | 0.930 | 0.995 | 0.925 | 0.960 | 0.943 |

Energy-deposited errors are ≤0.003; photon errors are ±0.01–0.04 from 50 MeV up, and larger below. Neutrons and neutron track length don't change. BIB energy-weighted, W: energy deposited 0.998 → 0.964, photons 1.005 → 0.914.

So in W, prompt-only scoring opens a 2–6% energy-deposit gap instead of closing one. The likely source is β⁻ decay of neutron-capture products (¹⁸⁷W, ¹⁸⁵W), which the FLUKA reference never scores. Nuclides unchecked; tracked in `PAPER_FRAMING.md` open items.

## Reference scatter at 200 MeV

The unchanged FLUKA input rerun locally (500k primaries) gives 0.925 of the wave2 reference at 200 MeV, against 1.016 / 1.013 at 10 / 50 MeV. The wave2 reference's per-sample range at 200 MeV is 0.948–1.076, so FLUKA's 200 MeV exiting-photon count scatters more than its 1.9% standard error suggests. The fully matched Geant4 sits at 0.946 of the wave2 reference and 1.02 of the local rerun.

## Physicality (our own reading, not the paper's)

- **Mismatch 1.** The levels involved are particle-unbound: ¹²C ≥ 7.65 MeV breaks up into 3α, and ⁹Be above 1.665 MeV emits a neutron. The evaluated data flag them for breakup. So the gammas Geant4 makes by default are unphysical, and FLUKA, or Geant4 with NRESP71, is closer to correct.
  - This confirms the doubts about the 9.6 MeV line in `BPE105_PHOTSPECTRUM_10MEV_KINK.md`.
  - Not checked: NRESP71 also breaks up the ¹²C 15.11 MeV level, which in reality decays mainly by gamma.
- **Mismatch 2.** Both treatments are physical; they score different things. Decay photons arrive minutes after the collision, which is outside any BIB timing window. For a detector-background comparison the prompt-only scoring of the FLUKA reference is the relevant one. In Geant4, a time cut in the scorer is cleaner than turning decay off.

## Not covered

- **W decay share by nuclide.** See the W paragraph above. FLUKA with RADDECAY has not been run on W.
- **Exiting e±** are still 1.27–2.2× FLUKA after both switches. This is a fluence-weight (1/cosθ) scoring artifact, not physics: the e± current agrees to 1.00–1.04 (`PAPER_FRAMING.md` open items).
