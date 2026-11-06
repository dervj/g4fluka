# w-photon-spectrum — findings handoff
Date range / commits:
- **Session `79ff8cde`.** 2026-11-03 → 2026-11-04. All runs and analysis were on 2026-11-03. Run logs `phase0/results/wphotsrc/run_prod.log` and `run_vtx.log` end at 2026-11-03 16:50 CST, and `phase0/results/wphotsrc/analysis.txt` was written at 2026-11-03 16:51.
- **Commit:** `076e72e` (2026-11-04 11:04 −0600) holds the code, tallies and write-ups. It changed no conclusions.
- **Filename date: 2026-11-03,** the last physics work. The manifest expected 2026-11-04, the commit date.
- **One correction found while writing this note (2026-11-05):** claim 7 below. It narrows a number but does not change the attribution. I don't count it as a material change of conclusions, so the filename date stays 2026-11-03.

## Claims

**Question.** The question was the coherent W photon ratio in `phase0/results/paper/spectra_photon.pdf`: below 1 at 1–2 MeV and above 1 at 2–4 MeV, at every W beam energy. Before 2026-11-03 it had been banded once, as a version comparison. Its cause had been assumed, not measured.

**Arms.** Unless stated otherwise, the Geant4 numbers come from the `build_gsrc` diagnostic build with the `allhad_c0h0_v114p` settings. The FLUKA numbers come from the `captally3` tally on the plain PRECISIO deck. Measured exit ratios are the paper arm `v114p` / `allhad_c0h0_v114p` against `wave2` / `fluka_none`.

### Settled

1. **Claim:** The measured W exiting-photon band ratios, Geant4/FLUKA (`v114p` vs `wave2 fluka_none`, prompt), are:

   | W beam | 0.5–1 MeV | 1–2 MeV | 2–4 MeV | 4–8 MeV |
   |---|---|---|---|---|
   | 50 MeV | 1.005±0.089 | 0.723±0.049 | 1.301±0.114 | 1.488±0.255 |
   | 200 MeV | 0.937±0.021 | 0.855±0.023 | 1.167±0.025 | 1.269±0.114 |
   | 1000 MeV | 0.951±0.014 | 0.845±0.009 | 1.175±0.017 | 1.036±0.047 |

   A band contains the BdxPhot bins whose geometric-mean centre lies inside it.
   Evidence: `phase0/results/wphotsrc/analysis.txt`, "measured G4/FLUKA" lines; `phase0/analyze_wphotsrc.py` `measured()`, which reads campaigns `v114p` and `wave2` through `analyze_wave2.collect` / `plot_wave2.stats("spec:BdxPhot")`.
   Status: settled.

2. **Claim:** Per neutron capture in W, Geant4 11.4.2 (`nRadCaptureHP` with the PR #119 isotope fix) emits fewer γ than FLUKA 4-5.2 for almost the same energy:

   | W beam | Geant4 | FLUKA |
   |---|---|---|
   | 0.1 MeV | 4.35 γ, 6.22 MeV | 5.90 γ, 6.29 MeV |
   | 50 MeV | 4.43 γ, 6.34 MeV | 5.95 γ, 6.41 MeV |
   | 200 MeV | 4.43 γ, 6.33 MeV | 5.95 γ, 6.41 MeV |
   | 1000 MeV | 4.42 γ, 6.33 MeV | 5.95 γ, 6.41 MeV |

   Capture γ count per primary, Geant4/FLUKA: 0.739 / 0.744 / 0.742 / 0.737. Capture γ energy: 0.991 / 0.989 / 0.985 / 0.980.
   Evidence: `phase0/results/wphotsrc/analysis.txt` ("cap … per capture" lines). Geant4: `GammaProdFine_*.csv` key `src_nCapture` in `phase0/results/wphotsrc/g4/W_<E>_s<1-10>/`. FLUKA: `cap.dat` rows `fine` and `captures` in `phase0/results/wphotsrc/fl/W_<E>_s<1-10>/`.
   Status: settled.

3. **Claim:** The capture γ spectrum is harder in Geant4, and the per-band production ratio is independent of beam energy. Geant4/FLUKA capture γ production at 0.1–0.5 / 0.5–1 / 1–2 / 2–4 / 4–8 MeV:

   | W beam | 0.1–0.5 | 0.5–1 | 1–2 | 2–4 | 4–8 |
   |---|---|---|---|---|---|
   | 0.1 MeV | 0.607±0.002 | 0.796±0.003 | 0.527±0.002 | 1.297±0.004 | 1.264±0.011 |
   | 50 MeV | 0.634±0.001 | 0.812±0.002 | 0.520±0.001 | 1.275±0.002 | 1.269±0.006 |
   | 200 MeV | 0.630±0.001 | 0.808±0.002 | 0.519±0.001 | 1.274±0.002 | 1.248±0.005 |
   | 1000 MeV | 0.626±0.001 | 0.805±0.001 | 0.515±0.001 | 1.265±0.002 | 1.252±0.004 |

   Evidence: `phase0/results/wphotsrc/analysis.txt` ("production ratio G4/FLUKA per band", row `cap`).
   Status: settled.

4. **Claim:** Captures per primary agree:

   | W beam | Geant4 | FLUKA | Ratio |
   |---|---|---|---|
   | 0.1 MeV | 0.3386 | 0.3378 | 1.002 |
   | 50 MeV | 2.882 | 2.88 | 1.001 |
   | 200 MeV | 9.477 | 9.51 | 0.997 |
   | 1000 MeV | 33.73 | 34.02 | 0.991 |

   So the neutron population that feeds capture is not the cause.
   Evidence: `phase0/results/wphotsrc/analysis.txt` ("captures/primary" lines).
   Status: settled.

5. **Claim:** Folding the per-source production ratios through the Geant4 exiting photons, tallied by source × production (vertex) energy, reproduces the measured band ratios:
   - **All sources reweighted,** at 0.5–1 / 1–2 / 2–4 / 4–8 MeV:
     - 50 MeV: 0.905 / 0.786 / 1.224 / 1.236;
     - 200 MeV: 0.926 / 0.826 / 1.147 / 1.106;
     - 1000 MeV: 0.940 / 0.837 / 1.137 / 1.131.
   - **Capture only reweighted:**
     - 50 MeV: 0.895 / 0.787 / 1.243 / 1.261;
     - 200 MeV: 0.911 / 0.835 / 1.213 / 1.183;
     - 1000 MeV: 0.924 / 0.843 / 1.195 / 1.190.
   - **Compared with claim 1:** the all-source prediction agrees within 1.3σ at 1–2 MeV at all three energies. At 2–4 MeV it agrees within 1σ at 50 and 200 MeV and is 2.2σ low at 1000 MeV.
     - The σ counts are my arithmetic from the numbers above, as written in `phase0/W_PHOTON_SPECTRUM.md` §3.
     - The predictions have no error bars; only the measured σ is used.
   - **Attribution:** capture alone gives the whole shape.
     - Reweighting only inelastic <20 MeV gives 0.998 / 0.988 / 0.994 at 1–2 MeV (50 / 200 / 1000 MeV) and 0.988 / 0.954 / 0.961 at 2–4 MeV.
     - Reweighting only had ≥20 gives 0.997–1.002.

   Evidence: `phase0/results/wphotsrc/analysis.txt` (sections "(30 G4 seeds for the boundary-by-vertex tally)"); `phase0/analyze_wphotsrc.py`; Geant4 `PhotVertexByEnergy_*.csv` in `phase0/results/wphotsrc/vtx/W_<E>_s<1-30>/`; `phase0/W_PHOTON_SPECTRUM.md` §3; commit `076e72e`.
   Status: settled. [M]

6. **Claim:** Composition of the exiting Geant4 photons (prompt; decay photons excluded), at 0.5–1 / 1–2 / 2–4 / 4–8 MeV:

   | W beam | Capture | Inelastic <20 MeV | Had ≥20 MeV | EM |
   |---|---|---|---|---|
   | 50 MeV | 0.51/0.73/0.93/0.98 | 0.21/0.18/0.03/0.01 | 0.06/0.06/0.03/0.01 | 0.22/0.03/0.01/0.00 |
   | 200 MeV | 0.35/0.52/0.80/0.89 | 0.35/0.29/0.11/0.04 | 0.12/0.17/0.09/0.07 | 0.18/0.02/0.01/0.00 |
   | 1000 MeV | 0.31/0.49/0.78/0.83 | 0.36/0.30/0.10/0.03 | 0.13/0.17/0.09/0.06 | 0.21/0.04/0.03/0.08 |

   Evidence: `phase0/results/wphotsrc/analysis.txt` ("G4 boundary composition (prompt)" lines).
   Status: settled.

7. **Claim (as corrected here):** The γ production of hadronic collisions above 20 MeV (FLUKA's model through the interface; Geant4 `neutronInelastic` ≥20 MeV plus other `*Inelastic`, against FLUKA USDRAW ICODE 101) matches FLUKA at 50 and 200 MeV, but is 2–3% low at 1000 MeV.
   - Per band, 0.1–0.5 / 0.5–1 / 1–2 / 2–4 / 4–8 MeV:
     - 50 MeV: 0.999±0.002 / 0.997±0.003 / 0.994±0.003 / 1.005±0.005 / 1.000±0.015;
     - 200 MeV: 1.002±0.002 / 1.000±0.004 / 0.998±0.004 / 1.006±0.005 / 1.014±0.017;
     - 1000 MeV: 0.976±0.002 / 0.984±0.003 / 0.982±0.003 / 0.973±0.004 / 1.001±0.013.
   - Totals, γ count / energy: 0.998 / 0.999 at 50 MeV, 1.001 / 1.003 at 200 MeV, 0.977 / 0.979 at 1000 MeV.
   - In the exiting photons this component changes nothing: reweighting it alone gives 0.997–1.002 (claim 5).

   Evidence: `phase0/results/wphotsrc/analysis.txt` (row `had>=20`).
   Status: settled for the numbers. **The write-up overstates it** (see claim 13).

8. **Claim:** Inelastic interactions below 20 MeV (Geant4 NeutronHP on W) produce fewer γ than FLUKA's low-energy interactions with an outgoing neutron.
   - γ count, Geant4/FLUKA: 0.576 / 0.590 / 0.601 at 50 / 200 / 1000 MeV.
   - γ energy: 0.792 / 0.805 / 0.819 (Geant4 21.77 vs FLUKA 27.06 MeV per primary at 200 MeV).
   - Per band at 200 MeV, 0.1–0.5 / 0.5–1 / 1–2 / 2–4 / 4–8 MeV: 0.550 / 1.093 / 0.986 / 0.711 / 0.392.
   - In the exiting photons it is a minority, and it slightly offsets the 2–4 MeV excess (claim 5).

   Evidence: `phase0/results/wphotsrc/analysis.txt` (row `inel<20`).
   Status: settled as a measured difference. Its consequences are open (open questions 2 and 3).

9. **Claim:** This is a Geant4 low-energy-neutron difference below the interface, with no switch. The interface's own γ are not the cause (claims 5 and 7). Two related Geant4 options don't help:
   - `use_photo_evaporation` changes nothing measurable in W energy deposited on 11.4.2. Its effect on the photon spectrum was not checked.
   - The older `G4ParticleHPCapture` (11.2 default, as in the shipped list) has the opposite distortion: 1.01 at 1–2 MeV and 0.73 at 2–4 MeV, for W at 500 MeV.

   Evidence:
   - the no-switch conclusion: `phase0/W_PHOTON_SPECTRUM.md` (top, "Paper consequence");
   - the 1.01 / 0.73: `phase0/PAPER_FRAMING.md` "W photon spectrum" table, row "11.2 default capture". That is another session's number, quoted here.
   - the photon-evaporation statement: memory note `g4v114-pilot` ("With use_photo_evaporation set in 11.4.2, nothing changes (0.997 vs wave3)"). (from memory; no file checked)

   Status: settled that the interface is not the cause. **Open** for the photon-evaporation detail, which is memory-only.

10. **Claim:** The stock 11.4.2 grid (`v114`, no capture-isotope fix) shows the same pattern: 0.78–0.89 at 1–2 MeV and 1.20–1.29 at 2–4 MeV for W ≥50 MeV. So the isotope fix neither causes nor removes it.
    - Per energy at 1–2 / 2–4 MeV: 50 MeV 0.78±0.06 / 1.26±0.12; 100 MeV 0.82±0.04 / 1.29±0.07; 200 MeV 0.85±0.02 / 1.20±0.03; 500 MeV 0.89±0.02 / 1.24±0.03; 1000 MeV 0.86±0.01 / 1.21±0.02. The same script gives `v114p` 0.69 / 0.81 / 0.87 / 0.85 / 0.85 and 1.29 / 1.34 / 1.20 / 1.20 / 1.20.
    - This script uses a different band membership (bins wholly inside the band edges) from claim 1.

    Evidence: `phase0/W_PHOTON_SPECTRUM.md` §1, line 35. The numbers come from a scratchpad script, `/tmp/claude-14557/-scratch-jdervan-flukastudy/79ff8cde-4103-441b-9461-fc167209c2be/scratchpad/wbands.py`, run 2026-11-03; it is not in the repository and its output was not saved. (from memory; per-energy values are from this conversation's context, no file checked)
    Status: open. Rerunning a read-only analysis of `v114` vs `wave2` with the claim-1 band definition would settle it.

### Superseded

11. **Claim:** An earlier approach weighted each source's production ratio by the composition of the exiting photons *in the same photon band*. It predicted 1–2 / 2–4 MeV = 0.598 / 1.237 (50 MeV), 0.666 / 1.167 (200 MeV) and 0.691 / 1.135 (1000 MeV).
    - That under-predicts the 1–2 MeV ratio, which was measured at 0.855 for 200 MeV.
    - The flaw: a Compton-scattered photon keeps its track and creator process, so a capture γ born at 3 MeV can exit in the 1–2 MeV band.

    Evidence: `phase0/results/wphotsrc/analysis.txt`, "predicted boundary G4/FLUKA" lines in the first (production) sections.
    Status: superseded (by the production-energy fold, claim 5, 2026-11-03).

12. **Claim:** "`G4NeutronRadCaptureHP` (the 11.4 default) gives the right cascade, but only on the right isotope." (`phase0/PAPER_SPLIT_ROADMAP.md`, before this session).
    Evidence: corrected in commit `076e72e` to "gives the right energy per capture …", with a pointer to R6 and `W_PHOTON_SPECTRUM.md`. Claims 2 and 3 are why.
    Status: superseded (by claims 2–3, 2026-11-03).

13. **Claim:** The write-up `phase0/W_PHOTON_SPECTRUM.md` says the interface's ≥20 MeV γ production is "**1.00 ± 0.003** of FLUKA's γ production in every band". So do roadmap R6 ("The interface's ≥20 MeV γ are 1.00 of FLUKA's"), the `PAPER_FRAMING.md` addition and memory note `w-photon-spectrum-capture-cascade`.
    - This holds at 50 and 200 MeV only. At 1000 MeV the bands are 0.973–0.984 (4–8 MeV: 1.001); see claim 7.
    - Found 2026-11-05 while writing this note; not edited in the sources, per the paper rules.

    Evidence: `phase0/results/wphotsrc/analysis.txt`, `had>=20` rows.
    Status: superseded (by claim 7, 2026-11-05). The attribution is unaffected, since reweighting this component moves exiting photons by ≤0.3%.

14. **Claim:** Before 2026-11-03, `PAPER_FRAMING.md` "W photon spectrum" put the 11.4.2 W shape between the 11.2 default capture model and the 11.2 photon-evaporation option, at W 500 MeV: 0.89 / 1.24 / 1.3 ± 0.4 at 1–2 / 2–4 / 6–8 MeV. It concluded that the 11.4 model "distorts less". The cause against FLUKA was not measured.
    Evidence: `phase0/PAPER_FRAMING.md` "W photon spectrum" table (another session); the paragraph "Measured 2026-11-03" was appended in commit `076e72e`.
    Status: superseded as an explanation (by claims 2–5, 2026-11-03). Its numbers remain as a version comparison.

### Open

15. **Claim:** The integrated exiting-photon count, 0.1–20 MeV, is over-predicted low by the fold.
    - Measured: 0.968 ± 0.040 / 0.966 ± 0.013 / 0.961 ± 0.007 at 50 / 200 / 1000 MeV.
    - Fold, all sources: 0.935 / 0.926 / 0.940. Capture only: 0.944 / 0.955 / 0.964.
    - So the all-source prediction is 2–4% low (about 3σ at 200 MeV). The extra predicted deficit comes from reweighting the inelastic <20 MeV component.

    Evidence: `phase0/W_PHOTON_SPECTRUM.md` §4. The numbers were printed on 2026-11-03 by an ad-hoc command that was not saved to `analysis.txt`, run in `phase0/`:
    `python3 -c "import analyze_wphotsrc as f; f.BANDS=[(0.1,20.0)]; f.main(['50','200','1000'])"`
    Status: open. [M, open]

## Methods details worth stating in the paper

**Source definitions, the same in both codes** (production side, 0.05 MeV linear bins, 0–20 MeV):
- **Capture.** Geant4: process `nCapture`. FLUKA: a low-energy neutron interaction (USDRAW ICODE 300) with no neutron among the secondaries.
- **Inelastic <20 MeV.** Geant4: `neutronInelastic` with pre-step kinetic energy below 20 MeV. FLUKA: ICODE 300 with a neutron among the secondaries.
- **Had ≥20 MeV.** Geant4: `neutronInelastic` at ≥20 MeV plus any other process named `*Inelastic`. FLUKA: USDRAW ICODE 101 (hadron inelastic, any projectile).

**Tools:**
- **FLUKA:** `fluka_prodtally/build_cap3/captally3.f` (`captally2.f` plus three histograms, `cpcm3.inc`, `mgdraw.f` calling CTHAD on ICODE 101), run with `fluka_prodtally/run_captally3.sh`.
  - Deck: `fluka_reference/input/slab_neutron.inp.template`, the plain PRECISIO deck of the wave2 reference, with the USERDUMP and RANDOMIZ cards added. No RADDECAY.
- **Geant4:** `src/SteppingAction.cc` `src_*` keys in `GammaProdFine_*.csv`, and `PhotVertexByEnergy_*.csv`: exiting photons by source × `G4Track::GetVertexKineticEnergy()` (0.05 MeV) × BdxPhot bin, weighted as BdxPhot. Committed in `076e72e`.
  - Build: `build_gsrc/g4fluka`, `build_wdecay.sh` with `build_wdecay` replaced by `build_gsrc`. It is untracked and is **not** the frozen paper binary.
  - Settings, as in `allhad_c0h0_v114p`: `G4FLUKA_PHYSLIST=interface_allhad`, `G4FLUKA_COALESCE=0`, `G4FLUKA_HEAVYFRAG=0`, `G4FLUKA_CAPXS=pr119`, `/process/had/particle_hp/use_NRESP71_model true`, RadioactiveDecay on. Geant4 11.4.2 (LCG_110a), interface FlukaInterface_v114, FLUKA 4-5.2.
  - Check: logs show `G4FLUKA_CAPXS=pr119` and NRESP71 enabled (`phase0/results/wphotsrc/g4/*/g4.log`).

**Statistics** (`phase0/run_wphotsrc.sh`):

| Run | 0.1 MeV | 50 MeV | 200 MeV | 1000 MeV |
|---|---|---|---|---|
| `prod`, Geant4, 10 seeds × events | 50000 | 20000 | 5000 | 3000 |
| `prod`, FLUKA, 10 seeds × primaries | 50000 | 20000 | 10000 | 4000 |
| `vtx`, Geant4 only, 30 seeds × events | — | 30000 | 8000 | 4000 |

- Local EL9 login node, 2026-11-03. Seeds are listed in `run_wphotsrc.sh`; they are independent of the grid's.

**Fold:**
- Each exiting Geant4 photon is reweighted by the FLUKA/Geant4 production ratio of its source at its production energy.
- Ratios are grouped in 0.25 MeV steps to 4 MeV, 0.5 MeV steps to 8 MeV, then 8–20 MeV, so that discrete lines don't fall off the bin grid.
- EM-created photons (annihilation, bremsstrahlung, other) take weight 1. Decay photons are excluded, to match the prompt scorers.
- Band membership: BdxPhot bins whose geometric-mean centre lies in the band.

**Analysis:**
- `phase0/analyze_wphotsrc_prod.py`: production by source.
- `phase0/analyze_wphotsrc.py`: fold vs measured.
- Output: `phase0/results/wphotsrc/analysis.txt`. The data in `phase0/results/wphotsrc/` is local; `phase0/results/` is gitignored.

## Caveats and unverified assumptions

- **The fold assumes identical photon transport in both codes.** That is supported only at the ≤2.5% level of exiting photons in γ/e⁻ beams (`phase0/EM_SHOWER.md`). It is not tested inside 50 cm W for 0.1–8 MeV photons. It may be behind open claim 15.
- **The source classes are not exactly equivalent.**
  - FLUKA's "capture" also contains low-energy (n,p) / (n,α) on W, which Geant4 counts under `neutronInelastic`. I argued these are negligible on W, but did not count them.
  - FLUKA's ICODE 101 covers all hadron projectiles. Geant4's "had ≥20" covers `neutronInelastic` ≥20 MeV plus any `*Inelastic`, which includes ion inelastic.
  - Photons from Geant4 processes like `hBertiniCaptureAtRest` fall into "had ≥20" at the boundary (`*Capture*` match in `analyze_wphotsrc.py`), but not on the production side, where the key requires `*Inelastic`. They are 0.1–1.5% of exiting photons at 500–1000 MeV.
- **Prompt approximation.** The vertex tally excludes photons created directly by `RadioactiveDecay`. Photons created by decay descendants (bremsstrahlung or annihilation from β±) count as EM. The paper's prompt scorers tag by ancestry, so the two differ slightly. Not quantified.
- **Not the paper binary.** The diagnostic build has the same physics source plus tallies, but it is not the frozen `phase0/binaries/g4fluka114u`. The seeds also differ from the `v114p` grid.
- **Not judged:** which capture cascade is physically right. FLUKA is the reference by construction.
- **Unreconciled band definitions.** Claim 1 (centre in band) differs from claim 10 (bins wholly inside the band) and from the earlier `PAPER_FRAMING.md` table.

## Open questions

1. **Integrated count, 2–4% (claim 15).** To resolve it, compare the fold without inelastic-<20 reweighting against a direct FLUKA source split at the boundary. That would need a FLUKA boundary tally by creator, which doesn't exist. Alternatively, test equal transport in W with monoenergetic γ sources in both codes. Both need new runs, which is the user's call.
2. **Inelastic <20 MeV γ energy 0.80× FLUKA (claim 8).** Where does the energy go?
   - Geant4's `LowENeutronBudget` shows only ≈0.06 MeV per primary missing at W 200 MeV (from memory of `phase0/results/v114p/.../LowENeutronBudget_*.csv`, 0.046 MeV × 1.29 interactions; no file re-checked). So the energy presumably stays with the outgoing neutrons.
   - Its link to R3 (W energy deposited −1 to −2% at ≥50 MeV) is untested.
3. **Had ≥20 MeV γ production 2–3% low at 1000 MeV (claim 7).** It doesn't matter for the exiting photons, but it is not explained. Candidates, untested:
   - a different projectile mix reaching ICODE 101 versus Geant4's `*Inelastic`;
   - a class-definition mismatch, such as pions, ions or capture at rest.
4. **Physical correctness.** Which capture cascade is right is out of scope. G4CASCADE (arXiv:2408.02774) is the data-driven alternative and is untested here.
5. **Paper text.** The write-up, roadmap R6, the `PAPER_FRAMING.md` addition and the memory note carry the "1.00 of FLUKA" overstatement (claim 13). A later session or the user should decide how to log or fix it. I did not edit them.

## Claim check
- **C1:** not-my-area. My runs used Geant4 11.4.2 (LCG_110a view), the interface in `FlukaInterface_v114` and FLUKA 4-5.2 with a plain PRECISIO deck. That is consistent, but I didn't verify the interface tag.
- **C2:** not-my-area.
- **C3:** confirm, partially. My source split assumes NeutronHP handles neutrons below 20 MeV and the interface handles inelastic above, and the result agrees: ≥20 MeV γ production equals FLUKA's at 50/200 MeV, while <20 MeV differs (claims 7 and 8). I did not check elastic or EM.
- **C4:** not-my-area.
- **C5:** not-my-area.
- **C6:** confirm the settings. `phase0/run_wphotsrc.sh` uses `interface_allhad`, `COALESCE=0`, `HEAVYFRAG=0`, `CAPXS=pr119`, NRESP71 and decay on. I used a diagnostic build (`build_gsrc`), not the frozen md5 14f3acd99cf4 binary, so I can't confirm the binary.
- **C7:** not-my-area. I approximated prompt by excluding `RadioactiveDecay`-created photons; see Caveats.
- **C8:** confirm. My measured ratios use `wave2` / `fluka_none` (`phase0/analyze_wphotsrc.py` `measured()`).
- **C9:** not-my-area.
- **C10:** not-my-area.
- **C11:** not-my-area.
- **C12:** not-my-area.
- **C13:** not-my-area.
- **C14:** not-my-area.
- **C15:** not-my-area.
- **C16:** not-my-area.
- **C17:** not-my-area.
- **C18:** contradict, in part.
  - The attribution is confirmed (claims 2, 3, 5): 4.43 vs 5.95 γ per capture at the same energy, 50/200/1000 MeV.
  - "1–2 MeV ≈0.85, 2–4 MeV ≈1.2 at every W energy ≥50 MeV" holds for 200 and 1000 MeV. At 50 MeV the measured values are 0.723±0.049 / 1.301±0.114 (claim 1).
  - "The interface's own (≥20 MeV) γ production is 1.00 ± 0.003 of FLUKA's" is true at 50 and 200 MeV only. At 1000 MeV the bands are 0.976±0.002 / 0.984±0.003 / 0.982±0.003 / 0.973±0.004 / 1.001±0.013 (`phase0/results/wphotsrc/analysis.txt`, row `had>=20`).
  - Suggested statement: "… the interface's ≥20 MeV γ production is 0.994–1.014 of FLUKA's at 50–200 MeV and 0.973–1.001 at 1000 MeV, and reweighting it moves exiting photons by ≤0.3%."
- **C19:** confirm. `phase0/results/wdecay/analysis.txt`, "Capture isotope mix": FLUKA 183W 0.235, 6.279 MeV/capture; G4 stock (=v114) 183W 0.142, 6.033 MeV/capture. I read it on 2026-11-03; the pre-11.4 model statement is not my area.
- **C20:** not-my-area. The same file shows the G4 PR #119 ¹⁸³W share at 0.240, but I didn't check the 2σ comparison.
- **C21:** not-my-area.
- **C22:** not-my-area. I quoted it from the `photevap-tradeoff` memory note only (from memory; no file checked).
- **C23:** not-my-area.
- **C24:** not-my-area.
- **C25:** not-my-area.
- **C26:** not-my-area.
- **C27:** not-my-area. My fold relies on its "exiting photons agree to ≤2.5%" as an assumption.
- **C28:** not-my-area.
- **C29:** not-my-area.
- **C30:** not-my-area.
- **C31:** not-my-area.
- **C32:** not-my-area.
- **C33:** not-my-area.
- **C34:** not-my-area.
- **C35:** not-my-area.
- **C36:** not-my-area.
- **C37:** confirm. This study compared only the interface arm with FLUKA; native Geant4 was not run.
- **C38:** contradict, as incomplete. `phase0/PAPER_SPLIT_ROADMAP.md` §3b also has:
  - **R6** (W photon spectrum shape): "Accounted, 2026-11-03", but with two open sub-items: the integrated 0.1–20 MeV count, predicted 2–4% low (claim 15), and the inelastic <20 MeV γ energy at 0.80× FLUKA (claim 8);
  - **R7** (W photonuclear interactions, another session).

  Suggested statement: the open residuals are R3, R4 and R5, plus the open parts of R6.
