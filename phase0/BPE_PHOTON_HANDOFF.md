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
2. **The 1.2–1.4 that both builds share.** It starts at 10 MeV, where the interface doesn't act yet. **Resolved 2026-10-27**; see section 2.

**Status (2026-10-27).** The study only concerns the interface build. Native-vs-FLUKA (excess 1, open question 1) is out of scope. The shared excess (excess 2) is resolved. What remains is listed under "Open questions".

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

### 2. The shared 1.2–1.4: two Geant4 settings outside the hadronic swap (resolved 2026-10-27)

Full write-up: `BPE_SHARED_EXCESS.md` (`run_bpe_shared.sh`, `analyze_bpe_shared.py`).

**The ¹²C lines are not the cause.** Split by photon energy, the excess sits mostly below 1 MeV. The 8–20 MeV band carries only 2–10% of the excess count. That band holds the ¹²C lines at about 9.6, 12.7 and 15–16 MeV, found with isolated 14 and 18 MeV beams (`g4fluka/lowEneutron/`). Those lines make the 10–20 MeV shoulder of the interface spectrum, not the integrated ratio.

**Cause 1: carbon break-up channels emitted as gammas (NeutronHP, below 20 MeV).**
- The C-nat data in G4NDL4.7.1 flag the ¹²C(n,n') levels from 7.65 MeV upward and the continuum (MT 52–91) with LR=23, meaning break-up into 3α. (n,α) to ⁹Be has a cross section but no final state.
- By default `G4ParticleHPInelasticCompFS` ignores LR and de-excites the residual with gammas from the legacy level tables `Inelastic/Gammas/z6.a12` and `z4.a9`.
- This produces the ¹²C lines above. At a 10 MeV beam, where the 9.64 MeV level is closed, it also produces lines at 3.05 MeV (⁹Be*) and 0.20–0.25 MeV.
- The NRESP71 carbon model does the break-up instead. It is off by default: `/process/had/particle_hp/use_NRESP71_model true`, after `/run/initialize`.

**Cause 2: radioactive decay.**
- Geant4 decays the ¹¹C and ¹⁰C residuals, and BdxPhot has no time cut. The β⁺ annihilation then gives a 0.511 MeV line (18× at 200 MeV) and its Compton continuum.
- The FLUKA reference has no RADDECAY, so it scores prompt radiation only.
- FLUKA with RADDECAY reproduces Geant4's decay share: +11% / +33% against Geant4's +13% / +32% at 50 / 200 MeV.

**Result.** Interface exiting photons / FLUKA:

| Beam [MeV] | 10 | 50 | 200 | 500 |
|---|---|---|---|---|
| default | 1.196 | 1.257 | 1.310 | 1.295 |
| + NRESP71 | 0.987 | 1.138 | 1.248 | 1.212 |
| + NRESP71, decay off | – | 1.008 | 0.946 | 0.954 |

The 10 MeV point didn't need the decay-off arm: decay changes FLUKA there by 0.5%. Neutrons and energy deposited don't change. The 200 MeV FLUKA photon reference itself scatters about ±4% per sample.

## Open questions, in rough priority

Only the interface build is in scope (2026-10-27). The earlier questions on native's Bertini gammas, and the native closure check, are dropped. The shared-excess decomposition is done (section 2).

1. **Full grid with both settings.** BPE done (campaign `v114m`): 0.97–1.01 at all 8 energies except 100 MeV (1.08, a broad feature shared with protons and energy deposited); BIB energy-weighted 1.015. W done too: decay-off lowers W energy deposited to 0.94–0.98 and photons by ~5%, likely ¹⁸⁷W/¹⁸⁵W β⁻ decay that the FLUKA reference doesn't score (`BPE_SHARED_EXCESS.md`). This is step 1 of Part B in `PAPER_FRAMING.md`.
2. **Prompt-only scoring.** A time cut in the Geant4 scorers is cleaner than turning RadioactiveDecay off; it keeps delayed radiation available for the nozzle study.
3. **Exiting e±.** Explained (2026-10-27): the e± crossing count agrees to 1.00–1.04; the excess is the 1/cosθ weight of the few near-grazing crossings (see `PAPER_FRAMING.md` open items).
4. **NRESP71 side effect.** It also breaks up the ¹²C 15.11 MeV level, which in nature decays mainly by gamma. Small, but unchecked.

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
