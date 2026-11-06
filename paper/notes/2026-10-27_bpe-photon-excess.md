# bpe-photon-excess — findings handoff

Date range / commits:
- **Session.** `d6b0a564`. All physics work is dated 2026-10-27; the later turns are this handoff only.
- **Filename date: 2026-10-27,** the date of this session's last run and analysis: the W `v114m` analysis, the BIB fold, and the capture lookup for `W_DECAY_EDEP_HANDOFF.md`.
- **Later revisions came from other sessions.** Session `9073d1e2` revised this session's W conclusions, also on 2026-10-27 (`W_DECAY_EDEP.md`). This session's own conclusions did not change after that date.
- **Commits, all on branch `phase0`, unpushed:**
  - `4e23685`: BPE shared excess, NRESP71 + prompt-only, `v114m`.
  - `eb4ab31`: e± grazing weight; 100 MeV lead.
  - `237c1de`: BPE 100 MeV is CHIPS n-p elastic; LH2 material option.
  - `07d2a01`: comparison with published n-p data deferred.
  - `81037a0`: `v114m` W results.
- **Not this session's commits:** `1d611fa` and `bdd7580` (same morning).
- **Untracked file:** `phase0/W_DECAY_EDEP_HANDOFF.md`, written by this session, was never committed.

## Claims

### BPE shared photon excess (interface / FLUKA 1.2–1.4)

- Claim: With default settings, interface/FLUKA BPE exiting photons (`v114`) are:
  - 0.9983811681984898 (0.1 MeV), 1.0054575541919697 (1);
  - 1.195696382686286 (10), 1.257037266735486 (50), 1.39252700460591 (100), 1.3104600936420832 (200), 1.2948368175056997 (500), 1.1672164167539505 (1000).

  The excess starts at 10 MeV, below the interface's 20 MeV threshold, so it is not hadronic-swap physics.

  Evidence: `phase0/results/v114/analysis/ratios.csv` (rows `BPE,*,interface/FLUKA,BdxPhot`; file rewritten 2026-10-28 by a later session, rows unchanged).
  Status: settled

- Claim: **The ¹²C NeutronHP lines are not the cause of the integrated excess.** By photon-energy band, the excess sits mostly below 1 MeV. The 8–20 MeV band (the ¹²C lines at ~9.6, 12.7 and 15–16 MeV) carries only 2–10% of the excess count. Those lines make the 10–20 MeV *shoulder* of the spectrum.
  Evidence: `phase0/BPE_SHARED_EXCESS.md` ("What the excess is made of"); band ratios in `phase0/results/bpe_shared/analysis.txt` (row "G4 interface default"; e.g. 10 MeV 8–20 MeV band 13.523, total 1.196); `phase0/analyze_bpe_shared.py`; commit `4e23685`. The 2–10% share is stated in the write-up and is not printed in `analysis.txt`.
  Status: settled

- Claim (superseded): "BPE photons interface 1.17–1.39. Cause: G4 NeutronHP ¹²C lines below 20 MeV."
  Evidence: `git show bdd7580:phase0/PAPER_FRAMING.md` line 27; the same attribution appears in memory note `wave2-grid-results` ("BPE interface 1.15–1.37: G4 NeutronHP ¹²C lines").
  Status: superseded (by the band split and the two-mechanism attribution below, commit `4e23685`, 2026-10-27)

- Claim: **Mechanism 1: NeutronHP de-excites carbon break-up channels by gamma emission.**
  - The data: BPE carbon uses the natural-carbon file `6_nat_Carbon` in G4NDL4.7.1. It flags the (n,n') levels from 7.65 MeV and the continuum (MT 52–91) with LR=23 (3α break-up). (n,α) to ⁹Be has a cross section but no final state.
  - What Geant4 does: `G4ParticleHPInelasticCompFS` ignores LR by default and emits gammas from the legacy tables `Inelastic/Gammas/z6.a12` and `z4.a9`.
  - The switch: `/process/had/particle_hp/use_NRESP71_model true` (only after `/run/initialize`; default off) does the break-up instead.
  - Signature at 10 MeV (production per primary, Z=6): 0.054 at 0.20–0.25 MeV, 0.032 at 3.00–3.05 MeV (⁹Be 3.049 MeV level), 0.006 at 1.55–1.65 MeV; the physical 4.44 MeV line is 0.081.

  Evidence: `phase0/BPE_SHARED_EXCESS.md` ("Mismatch 1"); local runs `phase0/results/bpe_shared/g4/` (`run_bpe_shared.sh g4 nr1 <E>`); commit `4e23685`. The G4NDL file inspection and the `G4ParticleHPInelasticCompFS` source reading were done in-session and are recorded only in the write-up (no saved file listing; source file paths not re-checked).
  Status: settled

- Claim: Effect of NRESP71 on interface/FLUKA BPE exiting photons:

  | | 10 MeV | 50 | 100 | 200 | 500 |
  |---|---|---|---|---|---|
  | Default | 1.196 | 1.257 | 1.393 | 1.310 | 1.295 |
  | + NRESP71 | 0.987 | 1.138 | 1.248 | 1.248 | 1.212 |

  - At 10 MeV energy deposited goes 0.988 → 0.999.
  - Neutrons go 1.001 → 1.003.

  Evidence: `phase0/results/bpe_shared/analysis.txt` (TOTAL column and the BdxPhot / Edep_total block per energy).
  Status: settled

- Claim: **Mechanism 2: radioactive decay.**
  - Geant4 registers RadioactiveDecay (lifetime cut 1 y) and the BdxPhot scorer has no time cut. So ¹¹C (20.4 min) and ¹⁰C (19 s) β⁺ give a 0.511 MeV line and its Compton continuum.
  - The FLUKA reference has no RADDECAY, so it is prompt only.
  - G4 + NRESP71 − decay: 1.008 (50 MeV), 0.946 (200), 0.954 (500).
  - FLUKA + RADDECAY (`RADDECAY 2`, `DCYSCORE -1`, `PHYSICS EVAPORAT`): 1.120 (50), 1.233 (200), against a local FLUKA no-decay rerun of 1.013 / 0.925.
  - The 0.511 MeV bin, G4 + NRESP71 / FLUKA + RADDECAY: 6.344 / 6.171 at 50 MeV and 18.851 / 17.405 at 200 MeV. The write-up rounds these to 6.34 / 6.17 and 18.9 / 17.4.
  - The decay share agrees between codes: +13% / +32% in Geant4 vs +11% / +33% in FLUKA at 50 / 200 MeV.

  Evidence: `phase0/results/bpe_shared/analysis.txt`; `phase0/BPE_SHARED_EXCESS.md` ("Mismatch 2"); `run_bpe_shared.sh g4 nr1nordm <E>` and `run_bpe_shared.sh fluka ref|evrd <E>`; outputs in `phase0/results/bpe_shared/{g4,fluka}/`.
  Status: settled

- Claim: **Full BPE grid with both settings** (campaign `v114m`, config `allhad_c0h0_v114m`, g4opts `g4v114,nresp71,nordm`). Interface/FLUKA BPE photons at 0.1–1000 MeV:
  1.0086023912283626, 0.9995436926925314, 0.9903283678150663, 1.0116739845651217, **1.07672498108652** (100 MeV), 0.9854326155049986, 0.9685351590699098, 0.9880265663607498.
  Evidence: `phase0/results/v114/analysis/ratios.csv` (rows `BPE,*,interface matched/FLUKA,BdxPhot`); `phase0/analyze_v114.py`; figure `phase0/results/v114/analysis/matched_BPE.png`. The BPE runs were local through `run_g4_job.sh` (`run_v114m_local.py`), 40 jobs, provenance `g4fluka_commit=bdd7580536-dirty-local`, binary md5 `bd08e1f8a495d47b19961ff420f70fbf`.
  Status: settled (as a `v114m` result; the configuration itself is superseded, see the prompt-scoring claims below)

- Claim: BIB_v9-weighted BPE photons, interface default → `v114m`:
  - energy-weighted 1.2649 ± 0.0107 → 1.0149 ± 0.0072;
  - count-weighted 1.0517 ± 0.0057 → 1.0008 ± 0.0046.

  BPE neutrons and energy deposited are unchanged (energy-weighted `v114m`: BdxNeut 1.0033, Edep_total 0.9910).
  Evidence: `phase0/results/figures_mechanisms/bib_folded_ratios_g4v114.csv` (rows `BPE,allhad_c0h0_v114,…` and `BPE,allhad_c0h0_v114m,…`); `phase0/fold_bib.py --g4v114`.
  Status: settled (for `v114m`; the paper's BIB table is from the unified configuration, not this session)

- Claim: The FLUKA 200 MeV BPE photon reference scatters more than its 1.9% error suggests.
  - An unchanged local rerun (500k primaries) gives 0.925 of the `wave2` reference at 200 MeV, against 1.016 / 1.013 at 10 / 50 MeV.
  - The `wave2` per-sample range at 200 MeV is 0.948–1.076.

  Evidence: `phase0/results/bpe_shared/analysis.txt` ("FLUKA local ref" rows); `phase0/BPE_SHARED_EXCESS.md` ("Reference scatter at 200 MeV").
  Status: settled

- Claim (physicality; this session's own reading, not for the paper):
  - Mechanism 1 gammas are unphysical: ¹²C levels ≥ 7.65 MeV break up into 3α, ⁹Be above 1.665 MeV is neutron-unbound, and the evaluated data flag these levels for break-up.
  - Mechanism 2: both treatments are physical; they score different things.

  Evidence: `phase0/BPE_SHARED_EXCESS.md` ("Physicality").
  Status: settled as an interpretation; outside the paper's "not claimed" list

- Claim (superseded): the "evaluated photon data" explanation of the ~10 MeV BPE kink, and the "¹²C(n,n'γ)" wording, in `interfacediag/BPE105_PHOTSPECTRUM_10MEV_KINK.md`.
  Evidence: commit `4e23685` (that note corrected to the LR-ignored mechanism).
  Status: superseded (by mechanism 1, 2026-10-27)

### Prompt-only scoring choice

- Claim (superseded): Prompt-only scoring in the matched configuration is `/process/inactivate RadioactiveDecay` (g4opt `nordm`). `BPE_SHARED_EXCESS.md` and `BPE_PHOTON_HANDOFF.md` call a scorer time cut "cleaner".
  Evidence: `phase0/run_g4_job.sh` (g4opt `nordm`); `phase0/BPE_SHARED_EXCESS.md` ("Physicality", Mechanism 2); `phase0/BPE_PHOTON_HANDOFF.md` (open question 2).
  Status: superseded (2026-10-27, `W_DECAY_EDEP.md`, commits `af2d2c8`, `c824ae0`, `418ccb9`):
  - decay-off also drops prompt W isomer and sub-µs level energy;
  - no single time cut works for both W and BPE;
  - the unified configuration keeps decay on and tags prompt by decay type.

### BPE exiting e±

- Claim: The BPE e± fluence excess is a scoring artefact of the 1/cosθ weight, not physics.
  - Default interface e± fluence/FLUKA: 1.4169733748342135–3.8061558155035264 (`v114`; 0.1 MeV 1.7178778164271187).
  - The e± *current* (raw crossings) agrees to 1.00–1.04 at 10, 50, 100, 200 and 1000 MeV.
  - Geant4's mean 1/cosθ for e± is 2.6–6.9, against FLUKA's 1.6–2.2.
  - The excess comes from the 2–5% of crossings with cosθ < 0.1, weighted up to 1000× (`kMinCos` = 1e-3, `src/SteppingAction.cc` line 640).
  - Photons are unaffected (current and fluence both ≈ 1).

  Evidence:
  - FLUKA current reruns: `phase0/results/elec_current/E{10,50,100,200,1000}/` (USRBDX `ElecCur` unit 36 and `PhotCur` unit 37, WHAT(1) = −1.0, 1M primaries, seed 24680).
  - Comparison script: `phase0/results/elec_current/compare.py`, against `v114m` BPE `CosThetaElec_*.csv` `# total_crossings`. It prints per-energy current/fluence ratios and mean 1/cosθ, but the output was not saved to a file.
  - Text: `phase0/PAPER_FRAMING.md` (open items, "BPE e± exiting"); commit `eb4ab31`; fluence ratios in `phase0/results/v114/analysis/ratios.csv` (BdxElec).
  - The 2–5% share and the floor scan (below) were ad-hoc in-session computations, recorded only in `PAPER_FRAMING.md`.

  Status: settled (current agreement and mean 1/cosθ); open for the 2–5% share and the floor scan (no saved output; from memory of the computation, text in `PAPER_FRAMING.md`)

- Claim: No single grazing floor reproduces FLUKA's fluence (the required floor is 0.13–0.33 depending on energy). So FLUKA's grazing-angle handling, in its tally or its charged-particle stepping, is not pinned down.
  Evidence: `phase0/PAPER_FRAMING.md` (open items). No saved output (from memory; no file checked beyond the text).
  Status: open

- Claim (superseded): "Exiting e± are still 1.27–2.2× FLUKA after both switches … a separate, uninvestigated mismatch."
  Evidence: `phase0/BPE_SHARED_EXCESS.md` as committed in `4e23685`; the numbers are in `phase0/results/bpe_shared/analysis.txt` (BdxElec 1.272 / 2.165 / 1.267).
  Status: superseded (by the 1/cosθ artefact, commit `eb4ab31`, 2026-10-27; the text was corrected in `81037a0`)

- Claim (superseded): an in-conversation statement that "the e± energy is the same" in both codes. Only the crossing count was ever compared; e± energy spectra were not.
  Evidence: none (from memory; no file checked).
  Status: superseded (self-corrected in-session, 2026-10-27)

- Claim: e± statistics per BPE `v114m` point (5 seeds × 100k primaries):
  - e± crossings: 718 (10 MeV), 283 (50), 250 (100), 646 (200), 2565 (500), 7701 (1000);
  - photon crossings: 98110, 28005, 18548, 13142, 19651, 42398.

  So e± are a small fraction of exiting photons at ≤ 200 MeV and a larger one at 500–1000 MeV. No ratio is quoted here, to avoid re-deriving numbers; compute it from the counts. An e± energy-spectrum comparison was not done: with a few hundred crossings per point at ≤ 200 MeV, per-band errors would be large. The in-session estimate was ~10–20%, from memory, with no saved computation.
  Evidence: sum of `# total_crossings` in `phase0/results/v114m/g4_allhad_c0h0_v114m_BPE_<E>MeV_s0*/extract/CosTheta{Elec,Phot}_*.csv`.
  Status: settled (counts); the e± energy comparison remains open (not done)

### BPE 100 MeV residual

- Claim: The BPE 100 MeV residual is a broad feature, seen with or without the switches:
  - photons 1.07672498108652 (matched);
  - protons 1.0607196105465349 (default) / 1.0722109373537372 (matched);
  - energy deposited 1.017215315170139 / 1.0178625669543708.

  All photon bands are at 1.02–1.12, and all five Geant4 seeds sit at 1.06–1.09 against FLUKA's 0.98–1.03.
  Evidence: `phase0/results/v114/analysis/ratios.csv` (`BPE,100,…`); seed spread and band range from `phase0/BPE_SHARED_EXCESS.md` (Full grid section).
  Status: settled

- Claim (superseded): "So it is a broad 100 MeV interface-vs-FLUKA feature, not this mechanism. Not investigated."
  Evidence: `phase0/BPE_SHARED_EXCESS.md` line 84 (still present; not updated in that file).
  Status: superseded (by the CHIPS n-p elastic attribution below, commit `237c1de`, 2026-10-27)

- Claim: **Cause: Geant4's n-p elastic (`hElasticCHIPS` above 19.5 MeV), which the interface does not replace.**
  - Test: 10 cm liquid H₂, 1M neutrons. Recoil-proton crossings G4/FLUKA by recoil KE / beam energy, from bin 0–0.2 to bin 0.8–1.0:
    - 0.89 → 1.06 at 50 MeV;
    - 0.81 → **1.16** at 100 MeV;
    - 0.87 in the 0.6–0.8 bin at 200 MeV.
  - Totals agree to 0.97–1.02.
  - This is the same energy-dependent pattern as BPE: high-KE recoils +13–17% at 100 MeV, −5% at 200 MeV.

  Evidence:
  - Runs: `phase0/results/htest/` (G4 `g4_E{50,100,200}_s{1..4}`, 4 × 250k, native 11.4.2 private build `build_htest/`; FLUKA `fluka_E*`, USRBDX `ProtCur` unit 38, WHAT(1) = −1.0, 1M primaries, seed 13579, `MATERIAL 1.0 … 0.0708 HYDROGEN`).
  - Script: `phase0/results/htest/compare.py` (its output was not saved to a file).
  - Code: `/det/setMaterial LH2` (G4_lH2) added in `src/DetectorConstruction.cc` and `src/DetectorMessenger.cc`, commit `237c1de`.
  - Text: `phase0/PAPER_FRAMING.md` (open items, "BPE 100 MeV").

  Status: settled (as an attribution of the recoil-spectrum shape to CHIPS vs FLUKA n-p elastic)

- Claim: The BPE 100 MeV photon (+8%) and energy-deposit (+2%) excesses follow from the n-p elastic difference (more energy transferred to protons, faster neutron moderation).
  Evidence: `phase0/PAPER_FRAMING.md` ("plausibly follow … not shown").
  Status: open (inferred, not measured)

- Claim: Which code is closer to measured n-p dσ/dΩ is deferred; the paper states the attribution only.
  Evidence: commit `07d2a01`; `phase0/PAPER_FRAMING.md`.
  Status: settled (as a scope decision, user 2026-10-27)

### W with the matched settings (`v114m`)

- Claim: W `v114m` (OSPool cluster 42728012, 45/45 jobs, exit 0, provenance `g4fluka_commit=4e23685b17`).
  - Interface/FLUKA W energy deposited, default → matched, at 0.1–1000 MeV:

    | Beam [MeV] | Default | Matched |
    |---|---|---|
    | 0.1 | 1.0117315310492818 | 0.9629428571295502 |
    | 1 | 0.9852359825744167 | 0.9398976115277758 |
    | 10 | 1.008732757655322 | 0.9834340947849188 |
    | 50 | 0.990451335816263 | 0.9586899301879572 |
    | 100 | 0.9999072330294873 | 0.9619205143484549 |
    | 200 | 1.0030655020303914 | 0.9664518870558111 |
    | 500 | 1.004278422394661 | 0.9743363184872141 |
    | 1000 | 1.0045251805266684 | 0.9794840083921204 |

  - W photons, default → matched: 200 MeV 0.9709488823715567 → 0.9247641291711216; 500 MeV 0.9954617723745587 → 0.9597901040419693; 1000 MeV 0.9909277289584075 → 0.9429361726168477.
  - Neutrons and neutron track length are unchanged.
  - BIB energy-weighted W: Edep 0.9983 → 0.9636; photons 1.0049 ± 0.0408 → 0.9138 ± 0.0247.

  Evidence: `phase0/results/v114/analysis/ratios.csv` (W rows); `phase0/results/figures_mechanisms/bib_folded_ratios_g4v114.csv`; commit `81037a0`; figure `phase0/results/v114/analysis/matched_W.png`.
  Status: settled (as the `v114m` measurement; the attribution below is superseded)

- Claim (superseded): The W drop is all β⁻ decay of capture products (¹⁸⁷W, ¹⁸⁵W) that the FLUKA reference does not score. A back-of-envelope estimate gave about 0.3 MeV of decay energy per capture, about 5%.
  Evidence: commit `81037a0` message; `phase0/W_DECAY_EDEP_HANDOFF.md` (untracked), section 2.
  Status: superseded (2026-10-27, `phase0/W_DECAY_EDEP.md`, commit `af2d2c8`). The measured split at W 0.1 MeV:
  - the capture isotope mix (−0.029, a Geant4 defect);
  - decay-off removing prompt isomer and level energy (−0.009);
  - decay energy above 1 h (+0.042 in stock, 0.258 MeV per capture).

- Claim: 11.4.2 stock capture at W 0.1 MeV (`v114m` s01):
  - `capture_reaction_count` 3.399000e+04 for `N_events` 100000;
  - `prod_gamma_energy_per_capture_MeV` 6.030244e+00;
  - `byA` lines (A, captures, gamma MeV per capture), keyed by compound nucleus A, with per-isotope energies on S_n:
    - 181, 47, 5.239803;
    - 183, 8846, 6.128280;
    - 184, 4825, 7.378574;
    - 185, 10425, 5.807277;
    - 187, 9847, 5.521322.

  An older FLUKA tally (`cap.dat`) gave `captures` 3.36470000E+04 and `capture_gamma_energy_MeV` 2.11712117E+05. Its per-capture-energy histogram, read by S_n window, gave 8200 captures for ¹⁸⁴W (bins 7.40–7.60). In-session I converted these to shares and quoted them as 27.7% / 24.4% / 27.1% / 20.6% (A = 183 / 184 / 185 / 187); those percentages are derived, not copied.
  Evidence: `phase0/results/v114m/g4_allhad_c0h0_v114m_W_0.1MeV_s01/extract/CaptureGammaEnergetics_G4_W_50cm_0.1MeV.csv`. The FLUKA `cap.dat` was in a previous session's scratchpad (`/tmp/claude-14557/-scratch-jdervan-flukastudy/77b64193-d152-412d-853c-8b5db7f17c0b/scratchpad/isotest/fluka/cap.dat`, `run_captally.sh`, 2026-10-15). That location is not durable; the durable FLUKA numbers are in `W_DECAY_EDEP.md` (captally2: 6.279 MeV, ¹⁸³W share 0.235).
  Status: settled (Geant4 numbers); the FLUKA side here is superseded by captally2 (`W_DECAY_EDEP.md`, 2026-10-27)

- Claim (superseded): the hypothesis in `W_DECAY_EDEP_HANDOFF.md` that the isotope-mix difference comes from FLUKA's W treatment (group-wise transport, missing resonance self-shielding).
  Evidence: `phase0/W_DECAY_EDEP_HANDOFF.md` (Check 1, "What decides").
  Status: superseded (2026-10-27, `W_DECAY_EDEP.md`):
  - FLUKA uses pointwise JEFF-3.3 for W;
  - the files are identical to G4NDL's;
  - Geant4 picks the capturing isotope by abundance.

- Claim (superseded): "W energy deposited 0.99–1.01 for both builds … The 11.4 default capture model fixes it", stated as a like-for-like agreement.
  Evidence: `PAPER_FRAMING.md` row "W energy deposited" before commit `81037a0`.
  Status: superseded (caveat added in `81037a0`; explained as a cancellation in `W_DECAY_EDEP.md`, 2026-10-27)

### Scope decisions recorded in this session

- Claim: The study and paper concern only the interface build vs FLUKA. Native vs FLUKA is neither investigated nor commented on.
  Evidence: user statement in this session, 2026-10-27; memory note `interface-only-scope.md`; `phase0/BPE_PHOTON_HANDOFF.md` ("Status (2026-10-27)").
  Status: settled

- Claim: One paper, not two (user, 2026-10-27).
  Evidence: `phase0/PAPER_FRAMING.md` as of `bdd7580` (made outside this session, but the user's statement came in this session).
  Status: superseded (2026-10-28, a split is being explored, `phase0/PAPER_SPLIT_ROADMAP.md`; open item U1 per `paper/CLAUDE.md`)

## Methods details worth stating in the paper

- **Binary and runtime.** Geant4 11.4.2 + interface binary `build_g4v114_fluka/g4fluka`, md5 `bd08e1f8a495d47b19961ff420f70fbf`, for all `v114`/`v114m` and local A/B runs. The interface env (`G4FLUKA_PHYSLIST=interface_allhad`, `G4FLUKA_COALESCE=0`, `G4FLUKA_HEAVYFRAG=0`, `FLUKA_PATH`) is set above 20 MeV. Below 20 MeV the local A/B runs used native mode, which has identical physics there (`run_bpe_shared.sh`).
- **NRESP71.** `/process/had/particle_hp/use_NRESP71_model true` exists only after `/run/initialize`; before it the command is not found. `run_g4_job.sh` g4opt `nresp71` sets it post-init and checks the log for `Use NRESP71Model 1`.
- **Decay off.** `/process/inactivate RadioactiveDecay`, post-init, g4opt `nordm`. The log is checked for the echoed command and for the absence of "illegal process".
- **FLUKA RADDECAY.**
  - It needs `PHYSICS EVAPORAT`, which is a no-op under PRECISIO: the same seed gives identical prompt results.
  - `DCYSCORE -1` must come after the detector cards it names, in 10-column fields.
  - In BPE it was applied to the USRBDX BdxNeut…BdxElec only. For energy deposited it must also cover the USRBIN.
  - Builder: `run_bpe_shared.sh fluka evrd`.
- **Statistics.**
  - `v114m`: 5 seeds × 100k per point, the `v114` job sizes, with W 1000 MeV at 10 × 50k.
  - Local A/B runs: Geant4 5 seeds × 100k with the `v114` seeds; FLUKA 500k primaries in one cycle at a fixed seed.
  - e± current and LH2 tests: 1M primaries per point.
- **Scoring definitions.**
  - G4 BDX fluence weights each crossing by 1/|cosθ| with floor `kMinCos` = 1e-3 (`src/SteppingAction.cc`).
  - The e± current is the raw crossing count (`# total_crossings` in `CosTheta*.csv`).
  - The FLUKA current uses USRBDX WHAT(1) = −1.0.
  - For e±, report the current, or the fluence restricted to cosθ > 0.1 in both codes.
- **LH2 n-p elastic test.**
  - Geant4 side: `/det/setMaterial LH2` → `G4_lH2`, 10 cm.
  - FLUKA side: `MATERIAL 1.0 … 0.0708 HYDROGEN` (WHAT(2), the atomic weight, is deprecated and aborts).
  - Recoil crossings binned by T_p/E = cos²θ_p.
  - Below the pion threshold pure H has only n-p elastic plus capture.
- **Physics-list fact behind the 100 MeV attribution.** The interface's reference physics list keeps `G4HadronElasticPhysicsHP`, so neutron elastic above 19.5 MeV stays `hElasticCHIPS` (`PAPER_FRAMING.md`). The physics-list source check was done in-session and the file location was not recorded (from memory; no file checked).

## Caveats and unverified assumptions

- **Unsaved script outputs.** The per-energy e± current ratios and the LH2 band ratios come from `compare.py` scripts whose printed output was not saved. Only the ranges in `PAPER_FRAMING.md` and the commit messages are durable. The raw inputs are all saved.
- **Ad-hoc e± computations.** The e± floor scan (0.13–0.33) and the "2–5% of crossings with cosθ < 0.1" share were ad-hoc in-session computations with no saved script.
- **Local BPE `v114m` provenance.** The local BPE `v114m` jobs carry `g4fluka_commit=bdd7580536-dirty-local`: the tree was dirty with this session's uncommitted edits to `run_g4_job.sh` / `make_jobs.py`, committed minutes later in `4e23685`. The binary md5 matches production.
- **FLUKA reference statistics.** The FLUKA 200 MeV BPE photon reference scatters by about ±4% per sample (0.948–1.076). Matched-G4 ratios at 200 MeV (0.946 in the A/B run, 0.985 on the grid) carry that reference uncertainty.
- **NRESP71 side effect.** NRESP71 also breaks up the ¹²C 15.11 MeV level, which in nature decays mainly by gamma emission. Unchecked; expected small.
- **The 100 MeV mechanism is partly inferred.** Only the recoil-spectrum shape was measured. The "cross section agrees to 2–3%" is inferred from total recoil crossings (0.97–1.02), not a direct cross-section comparison. The link to the BPE photon and energy-deposit excess is inferred.
- **Stale text in a committed write-up.** `phase0/BPE_SHARED_EXCESS.md` still says "Not investigated" for BPE 100 MeV (line 84). It also predates the decay-type prompt scoring: its "a time cut in the scorer is cleaner" is superseded.
- **Non-durable artefacts.**
  - `phase0/W_DECAY_EDEP_HANDOFF.md` is untracked.
  - The `build_htest` build script lived in this session's scratchpad (`/tmp/claude-14557/-scratch-jdervan-flukastudy/d6b0a564-8173-4c2c-b270-2644047631e0/scratchpad/build_htest.sh`), not in the repo. The build was a copy of the `build_g4v114.sh` method.

## Open questions

- **e± energy spectra** were never compared. Low statistics at ≤ 200 MeV (250–718 crossings per point); feasible at 500/1000 MeV (2565/7701). It would need an unweighted G4 e± energy tally.
- **Which code's n-p elastic angular distribution matches measured dσ/dΩ:** deferred (R5).
- **W 50–100 MeV exiting-neutron excess:** is it also CHIPS elastic, on W? Raised in this session, untested (from memory; recorded as R4 in `phase0/PAPER_SPLIT_ROADMAP.md`). A thin-W elastic test analogous to `htest` would settle it.
- **NRESP71 and the ¹²C 15.11 MeV γ branch** (see caveats).
- **FLUKA's e± grazing-angle handling:** why no single floor reproduces it.

## Claim check

- C1: confirm, for Geant4 11.4.2 (LCG_110a) and FLUKA 4-5.2 PRECISIO.
  - My runs used `build_g4v114_fluka` (md5 bd08e1f8…), the LCG_110a view in `run_bpe_shared.sh`, `FLUKA_DIR=…/fluka4-5.2`, and `DEFAULTS PRECISIO` in the `wave2` inputs.
  - The interface tag FlukaCern-V11-03-04 was not checked by me.
- C2: not-my-area.
- C3: confirm. The CHIPS n-p elastic attribution rests on it (`results/htest/`, `PAPER_FRAMING.md` BPE 100 MeV item). That the interface list keeps `G4HadronElasticPhysicsHP` is from an in-session source check (from memory; no file checked).
- C4: not-my-area.
- C5: not-my-area.
- C6: not-my-area for the configuration as a whole. The NRESP71 component comes from this session (`BPE_SHARED_EXCESS.md`, commit `4e23685`).
- C7: confirm, BPE side. ¹¹C/¹⁰C β⁺ photons are delayed and absent from the FLUKA reference: the 0.511 MeV bin is 6.344 / 18.851 in G4 + NRESP71 vs 0.724 / 0.959 with decay off, at 50 / 200 MeV (`results/bpe_shared/analysis.txt`). The W isomer side is not mine.
- C8: confirm. All my FLUKA ratios are to `wave2 fluka_none`. My local reruns of that input reproduce it at 1.016 / 1.013 (10 / 50 MeV) and 0.925 (200 MeV, within its sample scatter) (`results/bpe_shared/analysis.txt`).
- C9: not-my-area.
- C10: confirm, for the 0.5 GeV upper edge only: the `wave2` USRBDX cards have upper limit 0.5 (GeV), e.g. `results/wave2/fluka_fluka_none_W_0.1MeV_s01/extract/.../*.inp`. The ~88% transmitted-beam figure was not checked by me.
- C11: not-my-area.
- C12: not-my-area.
- C13: not-my-area.
- C14: not-my-area.
- C15: confirm.
  - Default interface BPE photons are 1.1672164167539505–1.39252700460591 at 10–1000 MeV, and 0.998 / 1.005 at 0.1 / 1 MeV.
  - Matched (`v114m`) gives 0.9685351590699098–1.0116739845651217 except at 100 MeV (1.07672498108652) (`results/v114/analysis/ratios.csv`).
  - Mechanisms: `BPE_SHARED_EXCESS.md`.
- C16: confirm, with caveats. Protons at 100 MeV are 1.0607196105465349 (default) and 1.0722109373537372 (matched); photons are 1.07672498108652 (matched), i.e. "+7% / +8%" (`results/v114/analysis/ratios.csv`). Two parts are inferred rather than measured:
  - "cross section agrees to 2–3%" comes from total LH₂ recoil crossings at 0.97–1.02, not from a direct cross-section comparison;
  - the photon link is inferred, not measured (`results/htest/`).
- C17: confirm, with the e± current agreement at 1.00–1.04 for 10/50/100/200/1000 MeV only (`results/elec_current/`, `compare.py`; output not saved). Fluence default 1.4169733748342135–3.8061558155035264, `ratios.csv` BdxElec; `kMinCos` = 1e-3 at `src/SteppingAction.cc:640`.
- C18: not-my-area.
- C19: confirm the Geant4 side. In `v114m` s01 (`CaptureGammaEnergetics_G4_W_50cm_0.1MeV.csv`), `byA,184` has 4825 captures out of `capture_reaction_count` 3.399000e+04, and `prod_gamma_energy_per_capture_MeV` is 6.030244e+00. That is consistent with C19's 0.142 / 6.033, which come from the local `v114`-seed s01 runs in `W_DECAY_EDEP.md`, not from this `v114m` file. My FLUKA comparison used the older `cap.dat` tally, superseded by captally2's 6.279 / 0.235. The bug mechanism is not mine.
- C20: not-my-area.
- C21: not-my-area.
- C22: not-my-area.
- C23: confirm the first part. `v114m` W energy deposited is 0.9398976115277758–0.9834340947849188 (cluster 42728012, `results/v114/analysis/ratios.csv`). The isomer / sub-µs part is from `W_DECAY_EDEP.md`, not my work.
- C24: not-my-area.
- C25: not-my-area.
- C26: not-my-area.
- C27–C34: not-my-area.
- C35: not-my-area.
- C36: not-my-area.
- C37: confirm. The user stated it in this session on 2026-10-27 ("we only care about the FLUKA interface"; memory note `interface-only-scope.md`; `BPE_PHOTON_HANDOFF.md` status line).
- C38: confirm R5 (deferred in commit `07d2a01`). R4: this session raised "CHIPS elastic on W?" but did not test it. R3: not-my-area.
