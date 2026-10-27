# BPE photon excess: handoff brief

The main study compares Geant4 alone ("native"), Geant4 with the FLUKA.CERN interface (PEANUT), and standalone FLUKA on slabs hit by neutron beams. The paper uses Geant4 11.4.2 (campaign `v114`). This side question is for a separate chat. The paper only compares codes and attributes differences; it does not say which code is right. This study may go further and ask which code is right, but must label any such conclusion as its own.

## The numbers

Photons exiting the BPE slab (10.5 cm), ratio to FLUKA, Geant4 11.4.2 (`results/v114/analysis/ratios.csv`):

| Beam [MeV] | 0.1 | 1 | 10 | 50 | 100 | 200 | 500 | 1000 |
|---|---|---|---|---|---|---|---|---|
| Native | 1.00 | 1.00 | 1.20 | 2.81 | 3.17 | 3.70 | 3.13 | 2.34 |
| Interface | 1.00 | 1.01 | 1.20 | 1.26 | 1.39 | 1.31 | 1.30 | 1.17 |

Errors are 1–4%. Geant4 11.2.0 gives the same numbers within errors. Weighted by the BIB_v9 neutron spectrum (energy-weighted), the ratios are 2.66 for native and 1.27 for the interface.

There are two separate excesses:
1. **Native's factor of 2–3.7 at ≥50 MeV.** This is the bulk of the "2–3× in BPE" question.
2. **The 1.2–1.4 that both builds share.** It starts at 10 MeV, where the interface doesn't act yet.

## What is already established

### 1. Native factor of 2–3.7: Bertini de-excitation gammas on carbon

There is a production-side tally of gammas emitted right at the inelastic vertex: neutron with ≥20 MeV kinetic energy on carbon, gammas ≥0.1 MeV, no transport. It is identical in G4 (`ProdGammaPerCollision_*.csv`, every phase0 job writes it) and in FLUKA (`g4fluka/fluka_prodtally/`, custom `mgdraw.f` hook, `analyze_prodtally.py`, run with `PHASE0=1`).

Gammas per carbon collision:

| Beam | FLUKA | Interface 11.2 / 11.4.2 | Native 11.2 / 11.4.2 |
|---|---|---|---|
| 50 MeV | 0.318 | 0.318 / 0.320 | 1.894 / 1.888 |
| 200 MeV | 0.213 | 0.212 / 0.211 | 1.827 / 1.817 |
| 500 MeV | 0.177 | 0.174 / 0.173 | 1.824 / 1.831 |

- **The interface reproduces FLUKA at the vertex.** The difference is in the de-excitation model native G4 uses for the cascade (Bertini), not in transport or scoring.
- **Native's ~1.8 gammas per collision don't depend on the channel.** It stays ~1.8 at every beam energy and whatever the residual nucleus, even with an unbound ⁸Be residual or a fully fragmented event. They are soft and the spectrum is smooth.
- **PEANUT's gammas follow the residual nucleus.** They are line-like, and a residual with no bound excited states gives none.
- The ⁸Be result in particular looks unphysical and has not been checked.

**Write-ups:**
- `interfacediag/BPE105_PHOTON_ENERGY_INTEGRAL_200MEV_GAP.md`: band decomposition and the FLUKA tally. Of the energy native emits in excess at 200 MeV, about 42% is at 0.5–4 MeV and 41% at 4–10 MeV.
- `interfacediag/BPE_PHOTON_TAIL_HANDOFF2.md`: an earlier closure found 57–65% of the excess explained by the de-excitation model, leaving 17–36% unexplained. The π⁰ tail is the same population, not a new mechanism.

**Figures:** `phase0/results/figures_mechanisms/gammas_per_collision_C.png` and `photon_energy_out.png`.

### 2. The shared 1.2–1.4: NeutronHP carbon lines below 20 MeV

Below 20 MeV both G4 builds run the same physics (NeutronHP).
- Isolated 14 and 18 MeV neutron beams on BPE (`g4fluka/lowEneutron/`) show G4 emitting discrete ¹²C lines from (n,n'γ) at about 9.6, 12.7 and 15–16 MeV. FLUKA's pointwise treatment does not emit them. Above 8 MeV, G4/FLUKA is 34–1000×; the 4.44 MeV line agrees.
- The lines come from G4NDL4.7 `Inelastic/Gammas/z6.a12`, a legacy table that is not JEFF-3.3.
- The 9.64 MeV level of ¹²C decays almost entirely by α emission (3α), so a strong 9.6 MeV gamma line is suspect.
- In the interface, these lines make the 10–20 MeV shoulder of the photon spectrum.
- Write-up: `interfacediag/BPE105_PHOTSPECTRUM_10MEV_KINK.md`, including its later follow-ups.
- Not quantified: how much of the integrated 1.2–1.4 comes from these lines and how much from other bands. For example, the capture lines at 2.2 MeV (H) and 0.48 MeV (B) agree at 0.1–1 MeV.

## Open questions, in rough priority

1. **Is native's ~1.8 gammas per carbon collision real?**
   - Find which G4 class emits them in Bertini's light-nucleus de-excitation: G4BertiniCascade → G4PreCompound / G4ExcitationHandler → G4PhotonEvaporation or Fermi break-up.
   - Explain why the count doesn't depend on the residual.
   - Check G4 11.4 options that affect it, such as `G4DeexPrecoParameters` and Bertini's own precompound switch.
2. **Data.** Measured ¹²C(n,xγ) cross sections, especially the 4.44 MeV line, from threshold up to ~200 MeV would arbitrate questions 1 and 3. LANSCE/GEANIE measurements are the obvious first search, then EXFOR.
3. **Shared excess.** Decompose the integrated 1.2–1.4 by band and by origin. The phase0 outputs `PhotOriginByEnergy_*`, `PhotNeutronKESplitByEnergy_*` and `GammaProdByTarget_*` should be enough without new runs. Then judge the 9.6 MeV line against the ¹²C level scheme.
4. **Closure.** Does (gammas per collision × collisions) plus NeutronHP plus capture reproduce the exiting-photon ratios across the grid? An earlier pass left 17–36% of the 200 MeV native excess unexplained.

## Practicalities

**Data.** The 11.4.2 grid is in `phase0/results/v114/` and the FLUKA reference in `phase0/results/wave2/` (`fluka_none`).
- `analyze_wave2.collect(campaign)` loads either, and `extract/` holds every CSV per job.
- The figures are `analyze_v114.py`'s `results/v114/figures/BPE/PhotSpectrum_*`.

**Binaries.**
- `build_g4v114_fluka.sh` builds the 11.4.2 binary, with native and interface modes. It runs inside the OSPool EL9 apptainer image with LCG_110a.
- The FLUKA tally build is in `fluka_prodtally/`. BPE runs are cheap: 20k FLUKA events take about 4 s, and a G4 BPE point at ≥50 MeV takes minutes.

**Tooling.** `make_jobs.py`, `run_g4_job.sh` and `g4.sub` (`G4V114=1`) handle new OSPool campaigns. `make_jobs.py` refuses to run unless the repo is clean and the staged binary's md5 matches.

**Constraints.**
- Keep additions to the shared OSPool area (`/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy/`) small.
- Don't rebuild the shared build directories (`build_fluka`, `FlukaInterface*`, `fluka4-5.2`). Make your own copy instead.
- Commit locally on branch `phase0`; never push.
- Use Geant4 11.4.2. An 11.2 result needs a check that it still holds on 11.4.2. So far nothing in BPE has differed.
