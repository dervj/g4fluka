# em-photonuclear-swap — findings handoff
Date range / commits: session `e087cbea`, 2026-11-04 (all runs, analysis, attribution and figures that day). Filename date 2026-11-04 = last physics work (`pnfluka_v114p` analysis, R7 attribution, `paper_figures_em.py` figures); no conclusion changed afterwards (2026-11-05 activity was this note only). Commit produced: `7823631` (2026-11-04 16:51 −0600, "EM section: FLUKA photonuclear through the interface adopted (pnfluka_v114p), W 50 MeV excess attributed, EM paper figures"). Builds on `246648a` (2026-10-28, session `05d10f7e`, row 6: the `G4FLUKA_PHOTONUC=fluka` switch) and `c4fe8ec` (2026-10-30, the PR #119 paper binary). All numbers below were re-read from the saved files on 2026-11-05 unless marked "from memory".

Paths relative to `g4fluka/`. "Swap" = FLUKA photonuclear through the interface (`G4FLUKA_PHOTONUC=fluka`); "Geant4 photonuclear arm" = campaign `photonuc_v114p` (same unified configuration, stock Geant4 photonuclear). Ratios are Geant4 / FLUKA, error = standard error over Geant4 seeds and FLUKA cycles.

## Claims

### Decisions taken in this session (user, 2026-11-04)

- Claim (E1): The paper's photon-beam section compares Geant4 11.4.2 + FLUKA.CERN interface **with FLUKA photonuclear through the interface** against FLUKA. Geant4's own photonuclear appears only as a mechanism arm.
  Evidence: `phase0/PAPER_SPLIT_ROADMAP.md` status line ("EM section decided 2026-11-04"), §2 first EM bullet, R1′ row ("adopted (2026-11-04)"); commit `7823631` message.
  Status: settled (decision). Conditional on O1 (author confirmation that γ is supported).

- Claim (E2): Variants are run only where the physics being swapped is expected to change the result. Hence (a) no electron-beam runs with the swap, and (b) no native 11.4.2 photon/electron grid. Native and unified share EM and photonuclear (photonuclear is Geant4 in both unless swapped). So for the photon-beam source term, the Geant4-photonuclear arm already *is* what default Geant4 gives.
  Evidence: roadmap §2, second EM bullet; commit `7823631` is silent on (b), the roadmap carries it. Rationale numbers in E10.
  Status: settled (decision).

- Claim (E3): The photon-beam swap results must use the upstream capture-isotope fix (PR #119), to match what Geant4 is expected to ship. So the earlier `CaptureIsoSelectXS` swap set was rerun as `pnfluka_v114p`.
  Evidence: roadmap R1′ row ("frozen paper binary … `CAPXS=pr119`"); campaign `phase0/results/pnfluka_v114p/`.
  Status: settled (decision).

- Claim (E4): Supplementary figures go to an appendix. Mechanism figures for the Geant4-photonuclear shortfall (neutron budget, W multiplicity, ¹²C → 3α), the attenuation μ table and the e⁻-beam EM results are planned as appendix material.
  Evidence: roadmap §4 figure table, appendix row ("To do (restyle)").
  Status: settled (decision); the restyle is not done (O5).

### Photonuclear source with the swap (paper numbers)

- Claim (E5): Campaign `pnfluka_v114p`, photonuclear source, ratio to FLUKA (`ratio_to_FLUKA ± ratio_err`), photon beams 15 / 50 / 200 / 1000 MeV:

  | | Quantity | 15 MeV | 50 MeV | 200 MeV | 1000 MeV |
  |---|---|---|---|---|---|
  | W | interactions | 1.0088251737081704 ± 0.010646953291722166 | 1.0581048867699638 ± 0.019556455109556784 | 1.0244222976672874 ± 0.009258115317205875 | 1.0141669343039645 ± 0.0050140871179065955 |
  | W | vertex neutrons | 1.003613930057677 ± 0.011219319979754732 | 1.0640931731614414 ± 0.024676109310929294 | 1.0239051496478875 ± 0.014232215321176245 | 1.016281792061296 ± 0.0063518794992928965 |
  | W | neutrons leaking upstream | 1.0057352388115832 ± 0.012701285349844323 | 1.0754660848869497 ± 0.027284346179863753 | 1.0308813584792247 ± 0.01763352477861218 | 1.0172137045441965 ± 0.009378696437481859 |
  | BPE | interactions | 1.0017830609212481 ± 0.01970523501924944 | 0.9970403129783979 ± 0.011669100258743499 | 1.005114328237045 ± 0.011126474128610016 | 1.0012219579310664 ± 0.00722672462488336 |
  | BPE | vertex neutrons | 0.9892888498683056 ± 0.021416339887756583 | 0.9742953472690495 ± 0.01565865039395127 | 0.9922420168067227 ± 0.012498830530750592 | 0.9951736538279551 ± 0.012250388676017026 |
  | BPE | leaking upstream | 1.020168067226891 ± 0.05792046156212846 | 0.9386603995299648 ± 0.034112351948603604 | 1.0170399221032134 ± 0.022967401862100577 | 1.0015981290196845 ± 0.017131596041414805 |
  | BPE | leaking downstream | 0.9916114790286976 ± 0.04597806342821221 | 0.9873790879778902 ± 0.023767599121949465 | 1.0152692740222415 ± 0.015152128933312692 | 1.0016839889488227 ± 0.014254094845233434 |

  Evidence: `phase0/results/pnfluka_v114p/analysis/pn_source.csv` (rows `sample = G4 11.4.2`, `particle = gamma`); full tables in `phase0/results/pnfluka_v114p/analysis.txt`; `FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 phase0/analyze_emshower.py --campaign=pnfluka_v114p`.
  Status: settled. The roadmap R1′ row quotes these rounded to 3 decimals.

- Claim (E6): W downstream leakage is statistics-dominated in both arms and is not used: swap 0.5714285714285715 ± 0.13317531939082922 … 1.0794701986754967 ± 0.19249709086778727. Almost nothing crosses 50 cm of W.
  Evidence: same `pn_source.csv`, `leak_downstream` rows.
  Status: settled (exclusion).

- Claim (E7): The Geant4-photonuclear arm (`photonuc_v114p`), for comparison. Vertex neutrons:
  - W: 0.7965685916624081 / 0.8125549370055669 / 0.8332141285211268 / 0.8018835798659145;
  - BPE: 0.054082528533801584 / 0.1380984490896831 / 1.2020974789915968 / 1.1115737673890413.

  Interactions:
  - W: 0.8906796581742674 / 1.0447556615017874 / 0.9983718468221809 / 0.9882667808585804;
  - BPE: 0.10787518573551264 / 1.6185065487327779 / 1.2308212691110811 / 0.9819877804206891.

  (Each list is 15 / 50 / 200 / 1000 MeV.)
  Evidence: `phase0/results/photonuc_v114p/analysis/pn_source.csv`.
  Status: settled. The mechanisms are in `phase0/EM_SHOWER.md` (row 5): W de-excitation, B/C cross sections, ¹²C → 3α, Δ-region cross section, Bertini n/int at 1 GeV. Not re-derived here.

- Claim (E8): The swap removes every Geant4-photonuclear source discrepancy, including those at BPE 200 / 1000 MeV, which were caused by the Δ-region cross section (interactions 1.2308… at 200 MeV) and by neutrons per interaction (vertex neutrons 1.1115… at 1 GeV). With the swap, BPE neutron track length is 0.9822853591612796 / 1.004129190970612 at 200 / 1000 MeV, against 1.4153085998184356 / 1.1635946889984539 with Geant4 photonuclear.
  Evidence: `pn_source.csv` and `slab.csv` (`NeutTL_total`) in `pnfluka_v114p/analysis/` and `photonuc_v114p/analysis/`.
  Status: settled.

- Claim (E9): The capture-fix choice does not matter for the photon-beam swap results. `pnfluka_v114p` (PR #119) vs `pnfluka_test` (`CaptureIsoSelectXS`):
  - 16 source pairs (interactions, vertex neutrons and upstream/downstream leakage at 8 points) agree within 1.4σ;
  - 96 slab-observable pairs: none beyond 2σ.
  Evidence: both campaigns' `analysis/pn_source.csv` and `analysis/slab.csv`. The pull comparison was printed in-session by an ad-hoc command and not saved; it can be recomputed from these four files.
  Status: settled.

### Electron beams (supporting material only)

- Claim (E10): W electron beams add nothing to the photonuclear source beyond a 1 GeV photon beam. With Geant4 photonuclear, W vertex neutrons are:
  - e⁻ 2000 MeV: 0.807 ± 0.005;
  - e⁻ 5000 MeV: 0.808 ± 0.004;
  - γ 1000 MeV: 0.802 ± 0.005.

  Electronuclear share of W vertex neutrons:

  | Beam | FLUKA | Geant4 |
  |---|---|---|
  | e⁻ 2000 MeV | 0.78% | 0.29% |
  | e⁻ 5000 MeV | 0.83% | 0.30% |
  | γ 1000 MeV | 0.72% | 0.24% |

  The swap acts on γ only: `fluka_interface.cc` returns a zero cross section for e± (kproj 3/4, line 305). So electronuclear stays Geant4.
  Evidence: `phase0/results/photonuc_v114p/analysis/emshower.txt`, "W e- 2000", "W e- 5000" and "W gamma 1000" blocks, rows "vertex neutrons" and "electronuclear share". `/scratch/jdervan/flukastudy/FlukaInterface_v114/source/fluka5/hadronic_interactions/interface_to_G4/fluka_interface.cc` lines 305–314.
  Status: settled as the reason for not rerunning. The statement "with the swap, W e⁻ neutrons ≈ the γ 1000 MeV result" is a prediction, not a measurement (O6).

- Claim (E11): In BPE, the primary electron does a large share of the nuclear interactions (the slab is ~0.2 X0). Electronuclear share of interactions / of vertex neutrons:

  | Beam | FLUKA | Geant4 |
  |---|---|---|
  | e⁻ 2000 MeV | 21.18% / 20.05% | 20.46% / 23.63% |
  | e⁻ 5000 MeV | 22.77% / 22.23% | 22.32% / 25.08% |

  That electronuclear part is untouched by the swap. Geant4's electronuclear interaction share there matches FLUKA's.
  Evidence: `phase0/results/photonuc_v114p/analysis/emshower.txt`, "BPE e- 2000" and "BPE e- 5000" blocks.
  Status: settled. "~0.2 X0" is from memory (BPE X0 ≈ 47 cm assumed; no file checked), so treat as open.

### EM observables with the swap

- Claim (E12): The swap does not change the EM transport (it needs `/process/em/UseGeneralProcess false`). BPE photon current, swap vs Geant4-photonuclear arm, at 15 / 50 / 200 / 1000 MeV:
  - swap: 1.002100007351655, 1.0013563733169903, 1.0044818196730214, 1.0054221339872793;
  - Geant4-photonuclear arm: 1.0021740120937044, 1.0008777512640206, 1.0050490752438956, 1.0067919334373414.

  BPE e± current, same order:
  - swap: 1.0220172918536201, 0.9952797126570666, 0.9855522391849316, 0.9910806204119839;
  - Geant4-photonuclear arm: 1.0244244572007357, 0.995636129135811, 0.984655646186951, 0.9911840644542024.

  Evidence: `slab.csv` (`curPhot`, `curElec`) in `pnfluka_v114p/analysis/` and `photonuc_v114p/analysis/`.
  Status: settled for the currents.
  - **Correction to the roadmap wording:** R1′ says "EM observables unchanged by the swap (photon/e± currents, shallow energy deposit within ~1σ)". That held in the `pnfluka_test` comparison for the currents. It does **not** hold for energy deposit at every point: see E13. The deposit shifts are photonuclear energy (binding, neutrons, 3α), not EM.

- Claim (E13): Total energy deposited, swap (`pnfluka_v114p`) vs Geant4-photonuclear arm, at 15 / 50 / 200 / 1000 MeV:

  | | Swap | Geant4-photonuclear arm |
  |---|---|---|
  | W | 0.9974965844550083, 0.997251325144119, 0.9985412126787933, 0.999075730763112 | 0.99985355380345, 0.9976227451897648, 0.9987989238530309, 0.999494370984894 |
  | BPE | 0.9904324257852667, 0.9837559473035471, 0.9804326876117347, 0.9857489763660834 | 0.9908050581179965, 0.9958205823871178, 0.9831307774912548, 0.9848762862514383 |

  Evidence: `slab.csv` `Edep_total` rows in both campaigns.
  Status: settled.
  - The W 15 MeV shift (0.99985… → 0.99749…) is attributed [I] to more photonuclear neutrons taking energy into binding and leakage; there is no energy budget.
  - BPE stays 1–2% low with the swap: the open EM residual of `EM_SHOWER.md` §3.1 / open item 2 (attenuation accounts for ~60% there; not re-examined here).

- Claim (E14): The swap removes the BPE γ 50 MeV first-centimetre energy-deposit excess. `Edep_0-1` is 1.1068699938585933 ± 0.0044998523533078694 with Geant4 photonuclear and 0.9888075724120673 ± 0.0028496807068496034 with the swap. This turns `EM_SHOWER.md`'s "+10.6% in the first cm goes with the 3α [I, not budgeted]" into a measured photonuclear effect [M]. The 3α channel itself is measured in `EM_SHOWER.md` §1.3 (row 5). Its *cause* (Fermi break-up limit, V11-03-19) stays [I].
  - BPE γ 50 MeV total deposit moves 0.9958205823871178 → 0.9837559473035471, in line with the other BPE photon points. So `EM_SHOWER.md`'s statement that the 50 MeV point did not fit the attenuation picture was masked by the 3α deposit [I].
  Evidence: `slab.csv` `Edep_0-1` and `Edep_total`, BPE γ 50, both campaigns.
  Status: settled ([M] for the excess removal; [I] for the "masked" reading).
  - The roadmap R1′ row quotes "1.107 → 0.988", from the superseded `pnfluka_test` (0.9877…). The paper-set value is 0.9888075724120673.

- Claim (E15): The deepest W depth band (14–50 cm) is driven by photonuclear neutrons [M]. `Edep_14-50` at 15 / 50 / 200 / 1000 MeV:
  - Geant4-photonuclear arm: 0.8300 ± 0.0219, 0.9105 ± 0.0212, 0.9202 ± 0.0240, 0.9806 ± 0.0254;
  - swap: 1.0205 ± 0.0361, 1.0608 ± 0.0352, 1.0117 ± 0.0305, 1.0327 ± 0.0307.

  Evidence: `slab.csv` `Edep_14-50`, W γ, both campaigns (values printed to 4 decimals from the CSV).
  Status: settled. This upgrades `EM_SHOWER.md`'s "[I, not budgeted]" for that band.
  - **Correction:** the roadmap R1′ row says "brings the deepest W band from 0.83–0.92 to 1.00–1.07". The "1.00–1.07" is from superseded `pnfluka_test` (0.9985…, 1.0656…, 1.0041…, 1.0608…). The paper set gives 1.0117–1.0608. "0.83–0.92" covers 15/50/200 MeV only (1000 MeV: 0.9806).

### Residual R7: the W photon-beam interaction excess with the swap

- Claim (E16): The W photonuclear interaction excess with the swap (interactions 1.0581048867699638 at 50 MeV, 1.0244222976672874 at 200 MeV, 1.0141669343039645 at 1000 MeV; 1.0088251737081704 at 15 MeV; E5) is Geant4's EM shower, not the interface cross section [M].
  - In the giant-resonance band (photons 10–25 MeV), σ_eff Geant4 / FLUKA is 1.006 / 1.018 / 1.004 / 0.996 at 15 / 50 / 200 / 1000 MeV.
  - The photon track length in that band ("L-ratio") is 1.003 / 1.042 / 1.027 / 1.024.
  - FLUKA's σ_eff there is 407 ± 0.8%, 246 ± 1.2%, 243 ± 0.5% and 244 ± 0.4% mb per W atom.
  - Neutrons per interaction in the photon <25 MeV class: FLUKA 1.133 vs Geant4 1.117 at 50 MeV, 1.145 vs 1.145 at 200 MeV, 1.146 vs 1.147 at 1000 MeV.
  - This class holds most interactions, e.g. at 50 MeV 9.24e-03 vs 7.78e-04 per primary in the 25–150 MeV class (FLUKA).

  Evidence: `phase0/results/pnfluka_v114p/analysis.txt`, "W gamma" blocks, tables [2] and [3] (σ_eff in mb per W atom; "L-ratio" = Geant4 / FLUKA photon track length in the band). Roadmap R7.
  Status: settled for the decomposition (σ vs track length). The EM-side cause of the extra track length is open (O3).

- Claim (E17): R7 goes in the same direction as the W shower-depth residual. With the swap, W γ 50 MeV deposits 1.0631 ± 0.0034 (3.5–7 cm) and 1.0720 ± 0.0071 (7–14 cm) of FLUKA, against 0.9795 ± 0.0015 (0–0.7 cm) and 0.9832 ± 0.0015 (0.7–1.75 cm). The Geant4-photonuclear arm gives 1.0670 / 1.0599 / 0.9800 / 0.9822 in the same bands, so this shape does not come from the swap.
  Evidence: `slab.csv` `Edep_*` bands, W γ 50, both campaigns.
  Status: open as a link ([I]: same direction, no quantitative connection).
  - **Correction:** roadmap R7 says "Geant4 deposits +5–8% at 5–12 cm at 50 MeV (`em_depth_profile`)". That was read off the figure. The tabulated bands are those above.

### Figures and table (drafts)

- Claim (E18): The draft EM paper figures are made by `phase0/paper_figures_em.py` (committed in `7823631`; unchanged since, `git diff 7823631` empty on 2026-11-05):
  - `phase0/results/paper/em_photonuclear_swap.{pdf,png}`: interactions and vertex neutrons vs photon energy, W | BPE. Geant4-photonuclear arm in grey `#8c8b86` open squares, dotted; swap in the unified blue. Off-scale points (0.11, 1.62, 0.05, 0.14) are drawn as labelled short arrows.
  - `em_depth_profile.{pdf,png}`: (1/E0) dE/dz at γ 50/200/1000 MeV, W and BPE, swap vs FLUKA, ratio panels.
  - `em_neutron_leakage.{pdf,png}`: neutrons leaving the slab, all faces summed, E dN/dE per photon, same energies.
  - `em_summary.csv`: the single numbers for a text table.

  Evidence: those files; `FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 phase0/paper_figures_em.py`.
  Status: settled as drafts.
  - They replace, in the main text, `photonuc_v114p/figures/{em_observables,pn_source,pn_budget,edep_depth,vertex_n_spectrum_W}.png` (roadmap §4).
  - The arm labels are long and the legend has two lines; open to restyling.

### Superseded in or by this session

- Claim (S1): "FLUKA photonuclear via the interface" evidence set `pnfluka_test`:
  - 6 points (W 15–1000, BPE 15/50) on 2026-10-28, row 6;
  - BPE γ 200/1000 MeV added in this session on 2026-11-04 (seeds 1061–1080, 5×10⁶ events each);
  - all with `build_pnfluka/g4fluka` and `CAPXS=hp` (`CaptureIsoSelectXS`).

  Evidence: `phase0/results/pnfluka_test/analysis.txt` and `analysis/*.csv`.
  Status: superseded by `pnfluka_v114p` (2026-11-04, E3/E5); agrees within 1.4σ (E9).

- Claim (S2): `EM_SHOWER.md`'s "The interface does not help: photonuclear stays with Geant4 models."
  Evidence: `phase0/EM_SHOWER.md`, "Consequences for the paper".
  Status: superseded. First by the row-6 feasibility test (2026-10-28), then by adoption in the paper (2026-11-04, E1).

- Claim (S3): R1, "W photonuclear neutrons 0.80–0.84" as the paper's most MDI-relevant open residual.
  Evidence: roadmap R1 row (now "Superseded by R1′").
  Status: superseded 2026-11-04 by E1/E5. It stays a Geant4 11.4.2 finding for the appendix (`EM_SHOWER.md`; the de-excitation mechanism is from row 5).

- Claim (S4): "W γ 50 MeV +6% is the open 1.03–1.05 interaction-rate item."
  Evidence: roadmap R1′ open column before `7823631`.
  Status: superseded 2026-11-04 by the R7 attribution (E16).

- Claim (S5): My first plan for the EM figures (2026-11-04, before the user's direction). It had:
  - a summary figure with an energy-deposit row and exiting-neutron rows for all 6 beams, γ and e⁻ on one axis;
  - a native 11.4.2 γ/e⁻ grid;
  - a swap grid including e⁻.

  Evidence: this conversation only (from memory; no file).
  Status: superseded 2026-11-04 by E2 and the figure set in E18. Recorded only to explain why there is no e⁻ swap or native EM data.

- Claim (S6): "Unified (G4 photonuclear) vs native" as an EM modification ladder.
  Evidence: none needed: by construction the two share EM and photonuclear (E2).
  Status: superseded 2026-11-04. The meaningful ladder for photon beams is Geant4 photonuclear → FLUKA photonuclear (E18, figure 1).

## Methods details worth stating in the paper

- **How the swap is implemented.** `g4fluka.cc` lines 94–118, class `FlukaPhotoNuclear`, enabled by `G4FLUKA_PHOTONUC=fluka` (lines 225–229; interface modes only, otherwise fatal `pn002`).
  - It removes the stock γ `photonNuclear` process and registers a `G4HadronInelasticProcess("photonNuclear")` for γ, with the interface's `FLUKAInelasticScatteringXS` data set and `FLUKANuclearInelasticModel`.
  - FLUKA therefore provides the γ-nuclear cross section and final state at **all** photon energies; there is no energy split.
  - It needs `/process/em/UseGeneralProcess false`, set pre-init; otherwise fatal `pn001`.
  - About 35 lines of our code; same caveat as our hadron-swap wrapper.
- **Interface source path used.** `/scratch/jdervan/flukastudy/FlukaInterface_v114/source/fluka5/hadronic_interactions/interface_to_G4/fluka_interface.cc`:
  - line 305: e± (kproj 3/4) get a zero cross section;
  - lines 309–314: photon (kproj 7) cross section via `pphcho_`.

  The shipped `source/fluka_G4_physics_list/FLUKAHadronInelasticPhysicsConstructor.cc` attaches the interface to hadrons only. The final-state routine (`eventv_`) and the PHOTONUC common being set come from the roadmap R1′ text and the `g4fluka.cc` comment (line 97); I did not re-read those parts of `fluka_interface.cc` in this session.
- **Configuration of `pnfluka_v114p`.**
  - Binary: `phase0/binaries/g4fluka114u`. `md5sum` printed `14f3acd99cf4…` on 2026-11-04, and `strings` found both `G4FLUKA_PHOTONUC` and the PR #119 class in it.
  - Environment: LCG_110a view; `FLUKA_PATH=/scratch/jdervan/flukastudy/fluka4-5.2`; `G4FLUKA_PHYSLIST=interface_allhad`, `G4FLUKA_COALESCE=0`, `G4FLUKA_HEAVYFRAG=0`, `G4FLUKA_CAPXS=pr119`, `G4FLUKA_PHOTONUC=fluka`.
  - Macro: `UseGeneralProcess false` before `/run/initialize`; NRESP71 on after.
  - Runner: `phase0/run_pnfluka_local.sh`, with `BIN` and `CAPXS` taken from the environment.
  - Each job's log is checked like `phase0/run_g4_job.sh`. Checks: Geant4 version `geant4-11-04-patch-02`; general process 0; NRESP71 1; interface flags off; allhad swap; `G4FLUKA_CAPXS=pr119` banner and first nCapture data set `NeutronHPCaptureXS_PR119:`; photonuclear-swap banner. A failure writes `CHECK_FAILED` into the job tarball. All 90 tarballs had none.
- **Statistics, `pnfluka_v114p`** (Geant4 seeds × events per seed):

  | Point | Geant4 | FLUKA reference (`photonuc` `flukapn`, samples / primaries) |
  |---|---|---|
  | W 1000 MeV | 20 × 1×10⁴ | 20 / 2e+05 |
  | W 200 MeV | 10 × 5×10⁴ | 10 / 5e+05 |
  | W 50 MeV | 10 × 1×10⁵ | 5 / 5e+05 |
  | W 15 MeV | 10 × 1×10⁵ | 5 / 5e+05 |
  | BPE 15–1000 MeV | 10 × 5×10⁶ each | 20 / 2e+07 |

  Seeds `2000 + 100·point + s` / `6000 + 100·point + s`.
  Evidence: the "samples" lines of `phase0/results/pnfluka_v114p/analysis.txt`, and `run.mac` inside each `out_*.tar.gz`. The job list itself was in the session scratchpad and is not durable.
  - The Geant4 statistics were chosen to roughly match or exceed FLUKA's per point. They are higher than the earlier swap set at W 200 and 1000 MeV and at BPE 15/50 MeV.
- **FLUKA e± / photon currents** come from the local reruns in `phase0/results/photonuc_v114u/fluka_current/` (the `CUR` path in `analyze_emshower.py`). See `EM_SHOWER.md` Setup.
- **Slab observables** use the Geant4 prompt scorers, like the rest of the paper.
- **Local runs.** `pnfluka_v114p` ran locally, not on OSPool, 2026-11-04. The login session is capped at 4 cores (`/sys/fs/cgroup/user.slice/user-14557.slice/cpu.max` = `400000 100000`), so wall times are throttled about 10×. This does not affect physics; CPU-time numbers from these jobs must not be used.
- **Analysis.** `FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 phase0/analyze_emshower.py --campaign=pnfluka_v114p`. `analyze_emshower.py` needed the campaign mapping `pnfluka_test` / `pnfluka_v114p` → config added; it had been dropped in `cbaf524`. Committed in `7823631`.
- **Figure construction** (`paper_figures_em.py`).
  - Depth profiles merge whole scoring bins (300 per slab: W 0.167 cm, BPE 0.035 cm):
    - W: full resolution over 0–5 cm, ×3 over 5–15 cm, ×15 over 15–50 cm;
    - BPE: ×3 throughout.
  - Ratio bins with relative error >10% (depth) or >25% (leakage, as `paper_figures.py`) are not drawn.
  - Leakage spectra use the matched vertex/leak tallies: Geant4 `LeakNeut_*.csv`, FLUKA `*_pn_leak.csv`. Both have the same 130 log bins from 1e-14 to 10 GeV (headers checked 2026-11-04). Faces are summed, rebinned ×2 (W) and ×4 (BPE); errors are over Geant4 seeds and FLUKA cycles.
- **W total energy deposit** is close to an energy-conservation check: Edep/E0 (FLUKA) is 0.969–0.995 (`EM_SHOWER.md` §3.1 table). The W shower comparison is therefore carried by the depth profile, not by the total.

## Caveats and unverified assumptions

- **γ support is unconfirmed (O1).** The interface backend handles photons, but the shipped constructor never registers them. Using that path is our extension until the authors confirm it.
- **The PHOTONUC settings inside the interface are not compared.** I did not check which photonuclear energy regions the interface's FLUKA initialisation enables, against the MAIA PHOTONUC cards of the `flukapn` reference. Agreement of the source term (E5) suggests they match, but it is not shown directly (O2).
- **Intermittent init crash.** One of 90 jobs (`g4_allhad_c0h0_v114p_gamma_W_200MeV_s01`) aborted during initialisation with `malloc(): unaligned fastbin chunk detected 3`, before any event. It ran cleanly on rerun with the same seed (2201 / 6201). This is the same symptom as the one crash in 20 runs in the shipped-list test (roadmap §3e).
  - Crash log: `/tmp/claude-14557/-scratch-jdervan-flukastudy/e087cbea-8fff-4dac-8923-5bdb867f644d/scratchpad/crash_W200_s01_work/g4.err`. Scratch space, not durable.
- **W photon-beam FLUKA statistics are thin:** 5 cycles at 15/50 MeV. This limits the W depth-ratio panels past ~12 cm and the W 50 MeV errors.
- **Electron beams with the swap are predicted, not measured** (E10, E11).
- **The swap leaves electronuclear in Geant4.** `EM_SHOWER.md` §2 reports Geant4's W electronuclear rate is low (row 5), but it is <1% of W vertex neutrons in either code (E10).
- **The figures are drafts.** Label wording, legend layout and the noisy W deep-tail ratio may change.
- **Some in-session pull comparisons were not saved:** stock vs swap, and `pnfluka_v114p` vs `pnfluka_test`. Their inputs are the cited CSVs.

## Open questions

- **O1. Is the γ path a supported use of the interface?** Ask the FLUKA.CERN interface authors / Geant4 developers. The user has a contact (2026-11-04). The question as framed in-session:
  - `fluka_interface.cc` handles photons (kproj 7, via `pphcho_`), but `FLUKAHadronInelasticPhysicsConstructor` registers hadrons only.
  - Is attaching `FLUKAInelasticScatteringXS` and `FLUKANuclearInelasticModel` to γ `photonNuclear` supported?
  - Why do the hadron-only constructors leave it out?
  - Are there caveats (energy ranges, thread safety)?

  If supported, the paper describes it as intended use; if not, as our extension in the methods.
- **O2.** Does the interface's FLUKA initialisation enable the same PHOTONUC regions as the `flukapn` reference cards? Resolve by reading the interface initialisation code. No runs needed.
- **O3.** What makes Geant4's W shower deliver 2–4% more photon track length in 10–25 MeV, and deposit more at 3.5–14 cm (E16, E17)? This is `EM_SHOWER.md` open item 1. The candidates proposed there are a thin-W narrow-beam e⁻ test and propagating μ(E) through the shower.
- **O4.** BPE photon-beam energy deposit is 0.9804–0.9904 with the swap. Is the part not explained by attenuation an EM residual? (`EM_SHOWER.md` open item 2.)
- **O5.** Restyle the appendix figures (Geant4-photonuclear mechanism, attenuation table, e⁻-beam EM results). Not started.
- **O6.** If a referee asks, one local W e⁻ 2 GeV swap point would turn the E10 prediction into a measurement. The user's rule (E2) currently says no.

## Claim check
- C1: confirm (partly). `pnfluka_v114p` used the LCG_110a view, `geant4-11-04-patch-02` (checked in every job log) and `fluka4-5.2` (`phase0/run_pnfluka_local.sh`). I did not check the interface tag FlukaCern-V11-03-04 or DEFAULTS PRECISIO.
- C2: not-my-area
- C3: contradict (incomplete for photon beams). It holds for the neutron-beam grid. In the paper's photon-beam configuration (`pnfluka_v114p`, E1), γ photonuclear (cross section and final state) also comes from the interface (`g4fluka.cc` 94–118, `G4FLUKA_PHOTONUC=fluka`). e± electronuclear and EM stay Geant4 (`fluka_interface.cc` line 305). Suggested statement: "The interface replaces hadron inelastic (all hadrons), and for photon beams also γ photonuclear; hadron elastic, NeutronHP <20 MeV, EM and electronuclear stay Geant4."
- C4: not-my-area
- C5: not-my-area
- C6: confirm. The paper binary `phase0/binaries/g4fluka114u`: md5 prefix `14f3acd99cf4` printed 2026-11-04; config settings as in the `pnfluka_v114p` log checks. For photon beams the paper configuration adds `G4FLUKA_PHOTONUC=fluka` + `UseGeneralProcess false` (E1, Methods).
- C7: not-my-area (photon-beam slab ratios here use the prompt scorers, consistent with it)
- C8: not-my-area
- C9: not-my-area
- C10: not-my-area (the photon-beam leakage figure uses the vertex/leak tally up to 10 GeV, not the BDX exit spectra)
- C11: not-my-area
- C12: not-my-area
- C13: not-my-area
- C14: not-my-area
- C15: not-my-area
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area
- C19: not-my-area
- C20: not-my-area. Related evidence for photon beams: `pnfluka_v114p` vs `pnfluka_test` (PR #119 vs `CaptureIsoSelectXS`, both with the swap) show 16 source pairs within 1.4σ and 96 slab pairs none beyond 2σ (E9).
- C21: not-my-area
- C22: not-my-area
- C23: not-my-area
- C24: not-my-area
- C25: not-my-area
- C26: not-my-area
- C27: contradict (wrong arm for the paper's photon-beam configuration). The quoted ranges (W 0.998–1.000, BPE 0.984–1.000) are from `photonuc_v114p` (Geant4 photonuclear, γ and e⁻ beams). With the swap, the photon-beam energy deposit is W 0.997251325144119–0.999075730763112 and BPE 0.9804326876117347–0.9904324257852667 (`phase0/results/pnfluka_v114p/analysis/slab.csv`; E13). The current part still holds: BPE photon current 1.0013563733169903–1.0054221339872793 and e± current 0.9855522391849316–1.0220172918536201, i.e. ≤2.5% (E12). Suggested statement: quote energy deposit from `pnfluka_v114p` for photon beams, and keep e⁻-beam values (`photonuc_v114p`, BPE 0.9997965046000641 / 0.9999207545082939) as supporting.
- C28: confirm for the numbers, from `photonuc_v114p` (E7): interactions 0.8906796581742674 / 1.0447556615017874 / 0.9983718468221809 / 0.9882667808585804; vertex neutrons 0.7965685916624081–0.8332141285211268. The 15 MeV value is just below the quoted "0.80". The de-excitation mechanism (12.8%) is not-my-area (row 5). In the paper this is the mechanism arm, not the result (E1).
- C29: confirm (supporting evidence). Removing Geant4 photonuclear removes the BPE γ 50 MeV first-cm deposit excess, 1.1068699938585933 → 0.9888075724120673 (E14). The Fermi break-up cause stays inferred.
- C30: not-my-area
- C31: confirm. Exact values in E5 (`phase0/results/pnfluka_v114p/analysis/pn_source.csv`); the 3-decimal values quoted match. Still not confirmed with the authors (O1).
- C32: confirm (E16; `phase0/results/pnfluka_v114p/analysis.txt` tables [2]/[3]). At 15 MeV the GDR band gives σ_eff 1.006 and L-ratio 1.003.
- C33: not-my-area for the "0 below 25 MeV" cross-section statement. Confirm "negligible for the neutron source": electronuclear ≤0.83% (FLUKA) / ≤0.30% (Geant4) of W vertex neutrons for e⁻ 2/5 GeV (E10).
- C34: confirm (E10; `phase0/results/photonuc_v114p/analysis/emshower.txt`): 0.807 ± 0.005 (e⁻ 2000), 0.808 ± 0.004 (e⁻ 5000) vs 0.802 ± 0.005 (γ 1000); electronuclear 0.72–0.83% (FLUKA), 0.24–0.30% (Geant4) of vertex neutrons.
- C35: not-my-area
- C36: not-my-area
- C37: confirm (the session worked under it; the photon-beam comparison is interface vs FLUKA, E1/E2)
- C38: contradict (incomplete). Besides R3/R4/R5, the photon-beam section has open EM-side residuals:
  - the cause of R7, i.e. the extra W 10–25 MeV photon track length (E16, O3);
  - the W shower-depth shape: at γ 50 MeV, 1.0631 ± 0.0034 at 3.5–7 cm and 1.0720 ± 0.0071 at 7–14 cm (E17, O3);
  - BPE photon-beam energy deposit 0.98–0.99 beyond attenuation (E13, O4).

  R7's decomposition is settled; its EM cause is open.
