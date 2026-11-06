# w-prompt-edep — findings handoff

Date range / commits:
- **Session `9073d1e2`**, physics work 2026-10-27 → 2026-10-28. The filename date is **2026-10-28**: the session's last physics work was the W 1 MeV energy budget (missing-energy histogram run, `phase0/results/wdecay/g4/W_1MeV_capxshist_s01`, and commit `97ad82f`). This session made no later change to its conclusions. Later sessions superseded part of them (the `CaptureIsoSelectXS` → PR #119 swap, 2026-10-30); that is recorded below as superseded, not as a change made here.
- **Commits (all in `g4fluka`, branch `phase0`):**

  | Commit | Date | What |
  |---|---|---|
  | `af2d2c8` | 2026-10-27 | Check 1–3 write-up, capture tally, `run_wdecay.sh`, `analyze_wdecay.py` |
  | `6d9f2b6` | 2026-10-27 | `CELERITAS.md` |
  | `c824ae0` | 2026-10-27 | Decay-type prompt tagging, capxs switch, `v114u` campaigns |
  | `3837a0f` | 2026-10-27 | `CaptureIsoSelectXS` |
  | `418ccb9` | 2026-10-27 | Docs: validation |
  | `d16d91b` | 2026-10-27 | `g4.sub` staging |
  | `63fdf9f` | 2026-10-27 | EM handoff brief |
  | `824fd6a` | 2026-10-28 | `v114u` grid analysis, `collect()` prompt keys |
  | `97ad82f` | 2026-10-28 | W 1 MeV budget |
  | `76a243d` | 2026-10-28 | EM handoff brief refresh |
- **Main write-up:** `phase0/W_DECAY_EDEP.md`, unchanged since `97ad82f`.

## Claims

- Claim: In stock Geant4 11.4.2 FTFP_BERT_HP, the capturing isotope is chosen by natural abundance, not by abundance × capture cross section.
  - **Cause:** the builder pairs `G4NeutronRadCaptureHP` (which captures on the isotope `SampleZandA` hands it) with `G4NeutronHPCaptureData`, whose `GetIsoCrossSection` ignores Z/A and returns the element cross section.
  - **W at 0.1 MeV, Geant4 stock s01 vs FLUKA:** ¹⁸³W share 0.142 vs 0.235; ¹⁸⁶W 0.283 vs 0.205; gamma MeV per capture 6.033 vs 6.279. Captures per primary 0.3387 vs 0.3389, so the rate is right.
  - **Standalone `SampleZandA` test** (G4_W, thermal to 100 keV): shares equal the abundances, e.g. at 30 keV 182W 0.26599, 183W 0.143295, 184W 0.307025, 186W 0.282265. Every isotope gets the element cross section (18.343 b at 0.0253 eV).

  Evidence:
  - `phase0/results/wdecay/analysis.txt` ("Capture isotope mix" block, rows "FLUKA (captally2, RESNUC)" and "G4 stock (=v114) s01");
  - `phase0/W_DECAY_EDEP.md` "Check 1";
  - source lines `G4NeutronHPCaptureData.cc:90-106` and `G4NeutronPHPBuilder.cc:79-84` (Geant4 v11.4.2 on GitHub);
  - commit `af2d2c8`.

  The standalone test program and the fetched Geant4 sources live only in the session scratchpad (`/tmp/claude-14557/-scratch-jdervan-flukastudy/9073d1e2-085b-4c8a-8858-c5f2091ad278/scratchpad/isosel/`, `.../g4src/`), which is not durable. The standalone share numbers above are from memory of that run's printed output (from memory; no file checked); the analysis.txt numbers are checked.

  Status: settled (the selection defect). The standalone-test numbers: open (non-durable output).
- Claim: The FLUKA side is pointwise, and the data are identical.
  - FLUKA transports W pointwise: JEFF-3.3 at 296 K, natural composition, under the plain PRECISIO reference deck.
  - The G4NDL 4.7.1 and FLUKA JEFF-3.3 W capture cross-section files are numerically identical (they differ only in compression).
  - So the isotope-mix difference is not a data or group-wise/self-shielding difference.

  Evidence:
  - `phase0/results/wave2/fluka_fluka_none_W_0.1MeV_s01/extract/fluka_fluka_none_W_0.1MeV_s01/fluka_fluka_none_W_0.1MeV_s01004.out` lines 651–658 ("Low energy neutron Point Wise materials … TUNGSTEN 74 … 296.0K JEFF-3.3 1.1", isotopes 184/186/182/183/180 with 0.3064/0.2843/0.2650/0.1431/0.0012);
  - file identity: script `xscmp.py` in the same non-durable scratchpad, comparing `/cvmfs/geant4.cern.ch/share/data/G4NDL4.7.1/Capture/CrossSection/74_*_Tungsten.z` with `fluka4-5.2/data/neutron/JEFF-3.3/Capture/CrossSection/74_*_Tungsten.z`;
  - `phase0/W_DECAY_EDEP.md` "Check 1" table, 10–100 keV lethargy averages 0.302/0.539/0.213/0.167 b.

  Status: settled (pointwise, from the .out). File identity: settled in the write-up; the script itself is non-durable.
- Claim: FLUKA's capture isotope can be read directly per capture. COMMON RESNUC gives the target isotope in USDRAW ICODE 300, and it agrees with the earlier S_n-window inference on all 33,895 captures (W 0.1 MeV; the crosstab is diagonal). 98.4% of FLUKA captures at 0.1 MeV happen at 10–100 keV.
  - Evidence: `fluka_prodtally/build_cap2/captally2.f`, `fluka_prodtally/run_captally2.sh`; output `phase0/results/wdecay/fluka/captally_W_0.1MeV/cap.dat` (`iso` rows: 6958 / 9432 / 9450 / 7962 / 93 for 186/184/182/183/180W). Crosstab and energy split: `phase0/W_DECAY_EDEP.md` "Check 1".
  - The captally rerun of 2026-10-28 rewrote `cap.dat` and kept the `iso` rows. The diagonal crosstab printout is from memory of the 2026-10-27 run (from memory; no file checked); the current `cap.dat` has `iso` and `window` rows that can be compared.

  Status: settled (shares); crosstab statement open.
- Claim: Decay-off (`/process/inactivate RadioactiveDecay`, campaign `v114m`) is not a clean prompt-only definition in W.
  - **What it removes:** Geant4 hands the ¹⁸³ᵐW (309 keV, 5.3 s) and ¹⁸⁵ᵐW (197 keV, 100 s) isomers and sub-µs excited W levels to RadioactiveDecay. Decay-off therefore drops energy that FLUKA's capture cascade emits promptly.
  - **W 0.1 MeV, stock:** Edep/FLUKA below 1 s with decay on is 0.9654 vs decay-off 0.9607; below 1 h, 0.9696.
  - **W 0.1 MeV, capXS:** below 1 s 0.9945 vs decay-off 0.9892; below 1 h 0.9985.

  Evidence: `phase0/results/wdecay/analysis.txt` ("G4 slab Edep by global time" block; `EdepTime_*.csv` from the `MeshSD` time-split tally, commit `af2d2c8`); `phase0/W_DECAY_EDEP.md` "Check 2". Status: settled.
- Claim: A 1 µs time cut is not prompt-only in 50 cm W either. With decay off, 0.0087 (stock) / 0.0091 (capXS) of the deposit arrives between 1 µs and 1 s, from slow-neutron captures.
  - Evidence: `phase0/results/wdecay/analysis.txt` ("G4 stock -RadDecay" / "G4 capXS -RadDecay" rows, column "1us-1s").
  - Status: settled.
- Claim: Radioactive-decay energy above 1 h in W (¹⁸⁵W, ¹⁸⁷W, ¹⁸¹W) is not scored by the FLUKA reference. At 0.1 MeV it is 0.0875 MeV/primary (stock) and 0.0640 (capXS); per capture, 0.258 (stock), 0.189 (capXS) and 0.158 (FLUKA RADDECAY).
  - FLUKA RADDECAY/ref (same seed): energy deposited 1.0258 at 0.1 MeV, 1.0241 at 200 MeV.
  - Geant4 capXS decay-on / FLUKA decay-on: 1.003 (0.1 MeV), 0.989 (200 MeV).
  - Half-lives and Q values are from Geant4 RadioactiveDecay 6.1.2 (`z74.a185`, `a187`, `a181`).

  Evidence: `phase0/results/wdecay/analysis.txt` (">1h MeV/primary" columns; "FLUKA evrd/ref (same seed)" lines); `phase0/W_DECAY_EDEP.md` "Check 2", "Check 3"; FLUKA runs `phase0/results/wdecay/fluka/E{0.1,200}_{ref,evrd}_r54321` (`run_wdecay.sh fluka`). The per-capture values are as stated in `W_DECAY_EDEP.md`, derived there from analysis.txt values and the capture rates. Status: settled.
- Claim: The default 11.4.2 W energy deposited (≈1.00 of FLUKA) was a cancellation:
  - a capture-isotope shortfall (−0.029 at 0.1 MeV);
  - decay-off-style loss of isomer energy (not present in the default, but relevant to `v114m`);
  - about +0.04 of decay energy that FLUKA doesn't score.

  The pre-2026-10-27 framing, "11.4 capture model fixes W energy deposited 0.99–1.01", is therefore superseded. Per isotope, Geant4's capture energy sits on S_n (minus isomer energy); only the selection is wrong.
  - Evidence: `phase0/W_DECAY_EDEP.md` "Result" and "What this means for the paper"; `phase0/results/wdecay/analysis.txt` (stock 1.0117 total; <1h 0.9696).
  - Status: settled (the cancellation). The old claim: superseded (by this analysis, 2026-10-27).
- Claim: The prompt definition is by decay type, not by time.
  - **Delayed:** a track descending from a RadioactiveDecay of a ground-state nucleus (G4Ions excitation < 1 eV), plus everything it produces.
  - **Prompt:** everything else, including isomeric transitions.
  - **Why not a time cut:** none works for both materials. BPE ¹¹C (20.4 min) and ¹⁰C (19 s) β⁺ must be delayed, while W ¹⁸³ᵐW (5.3 s) and ¹⁸⁵ᵐW (100 s) must be prompt.
  - **Implementation:** `TrackingAction` (serial run manager), with `*Prompt_*.csv` copies of every FLUKA-matched scorer (`Bdx<X>Prompt`, `EdepPrompt_Zproj`, `NeutFluxPrompt_Zproj`).

  Evidence: `include/TrackingAction.hh`, `src/TrackingAction.cc`, commit `c824ae0`; `phase0/W_DECAY_EDEP.md` "Update 2026-10-27". Status: settled (as the method). User decision 2026-10-27, from this conversation: "Keeping decay ON should accomplish this" / "score equivalently" (from memory; no file checked beyond the write-up's "Decision (with the user)" line).
- Claim: The validation found a second Geant4 defect in the first capture fix.
  - **The first fix:** add `G4NeutronHPCaptureXS` on top of the capture data store.
  - **The defect:** that dataset's thermal Doppler treatment underestimates capture on light nuclei. H in polyethylene: 0.134 b vs 0.332 b at 0.0253 eV.
  - **Effect in BPE:** −17% H captures (10 MeV: ~726 → ~604 per 100k primaries).
  - **Seen in validation try 1:** BPE 200 MeV prompt photons 0.9329 ± 0.0159, against `v114m` 0.9854 ± 0.0115.

  Evidence:
  - `phase0/results/v114u_val_try1/analysis.txt` ("BPE 200 MeV", "v114u PROMPT" row);
  - `phase0/W_DECAY_EDEP.md` "The validation caught a second Geant4 defect";
  - commit message `3837a0f` ("H in polyethylene 0.134 b vs 0.332 b at 0.0253 eV; -17% H captures in BPE").

  The H cross-section table came from the non-durable standalone test (scratchpad `isosel`). The capture counts are per-seed `CaptureGammaEnergetics` byA rows in `v114m` and `v114u_val_try1` (the 726/604 averages are from memory; no file checked; the individual seeds' rows are in those extracts).

  Status: the first fix: superseded (by `CaptureIsoSelectXS`, 2026-10-27, `3837a0f`). The H-thermal defect of `G4NeutronHPCaptureXS`: settled via the commit message and write-up; the standalone numbers are non-durable.
- Claim: `CaptureIsoSelectXS` keeps the stock element capture rate and chooses the isotope by abundance × `G4NeutronHPCaptureXS` at 0 K (Doppler off for the weights; with it on, ²H was overweighted ~400×).
  - Standalone check: element rates equal stock for H and W. W shares follow cross section (thermal 186W 0.59, 182W 0.29, 183W 0.08, 184W 0.03).
  - In W at 0.1 MeV: ¹⁸³W share 0.237 (s01), 6.210 MeV per capture.

  Evidence: `include/CaptureIsoSelectXS.hh`, `src/CaptureIsoSelectXS.cc`, `g4fluka.cc` (`CaptureIsoXS` constructor), commit `3837a0f`; `phase0/results/wdecay/analysis.txt` "G4 capXS s01" row (from the first-fix build, but W keV captures are unaffected; see Caveats); `phase0/W_DECAY_EDEP.md` "The corrected fix". The standalone numbers are non-durable (scratchpad).

  Status: superseded (by the PR #119 renamed copy, config `allhad_c0h0_v114p`, 2026-10-30, another session; see memory note `turnkey-shipped-list.md` and the "G4 PR #119" rows added to `phase0/results/wdecay/analysis.txt` on 2026-10-29). Its results remain valid as a cross-check.
- Claim: The unified configuration `allhad_c0h0_v114u` passed local validation on criteria fixed before the runs (campaign `v114u_val`, rerun with the corrected fix):

  | Point | Criterion | Result |
  |---|---|---|
  | BPE 10 MeV | Prompt photons = `v114m` (0.9903 ± 0.0060) | 0.9847 ± 0.0038 |
  | BPE 200 MeV | Prompt photons = `v114m` (0.9854 ± 0.0115) | 0.9973 ± 0.0391 |
  | W 0.1 MeV | Prompt energy deposited | 1.0003 ± 0.0005 |
  | W 0.1 MeV | Total / FLUKA RADDECAY | 1.0063 ± 0.0005 |
  | W 200 MeV | Prompt energy deposited | 0.9860 ± 0.0009 |
  | W 200 MeV | Total / FLUKA RADDECAY | 0.9888 ± 0.0008 |
  | All | Delayed share of neutrons and track length | 0.0000 |

  Evidence: `phase0/results/v114u_val/analysis.txt` (`analyze_v114u_val.py`, criteria in its docstring); `phase0/W_DECAY_EDEP.md` validation table; commit `418ccb9`. Status: settled.
- Claim: The `v114u` grid (OSPool cluster 42755568, 85/85, binary `g4fluka114u_d7132382e370`, commit `d16d91b`) gives, prompt, interface/FLUKA:
  - **W energy deposited** at 0.1/1/10/50/100/200/500/1000 MeV: 0.9979264297314948, 0.9730667021091435, 1.0072001168444493, 0.9834384552775024, 0.9819849995884781, 0.9857278445757061, 0.9895418181141117, 0.9920980357902244 (`v114m`: 0.94–0.98);
  - **W exiting neutrons** at ≥50 MeV: 1.034125708280914, 1.040286159859967, 1.0246702265277259, 1.0158119906736953, 1.014480022347606;
  - **W exiting photons** at ≥50 MeV: 0.9116461924375123, 1.0221377195915387, 0.9652156937734527, 0.9671809950153767, 0.9703736212895521;
  - **W neutron track length:** 0.9972671403383535–1.0088051645777178.

  5 seeds per point (W 1000 MeV: 10 jobs).

  Evidence: `phase0/results/v114/analysis/ratios.csv` (comparison "interface unified/FLUKA"), `summary.csv` (dated 2026-10-28, n=5 / 10); `analyze_v114.py` (commit `824fd6a`); `phase0/W_DECAY_EDEP.md` "Update 2026-10-28: the unified grid". Status: settled for `v114u`; superseded as the paper's arm by `v114p` (2026-10-30, another session).
- Claim: The grid's BPE 1 GeV prompt photons (1.040 vs `v114m` 0.988) were opposite ~2σ fluctuations, not a configuration effect.
  - Photons above 20 MeV (π⁰), which no setting here touches: 0.462 (`v114`), 0.462 (`v114u`), 0.446 (`v114m`).
  - 10 fresh local seeds each: unified 1.011 ± 0.005, `v114m` setup 1.000 ± 0.010, ratio 1.010 ± 0.011.
  - Photon seed-to-seed spread is 2–3%, which 5 seeds estimate poorly.

  Evidence: `phase0/W_DECAY_EDEP.md` "Update 2026-10-28: the unified grid" (BPE bullet); `phase0/PAPER_FRAMING.md` (open item "Done (2026-10-28)"); grid tarballs `phase0/results/{v114,v114m,v114u}/g4_*_BPE_1000MeV_s*`. The 10+10 local runs are only in the non-durable scratchpad (`.../scratchpad/bpe1000/{m,u}_{1..10}/`, script `run.sh`; seeds 1000+s / 7000+s). Status: settled (the conclusion); the 10-seed raw outputs are non-durable.
- Claim: A first hypothesis for the BPE 1 GeV shift, that the decay-type scoring restores gammas from levels longer-lived than Geant4's 1 ns isomer limit (e.g. ¹⁰B 718 keV), was refuted. The excess was not at 0.70–0.74 MeV but spread over 2 to >20 MeV.
  - Evidence: band breakdown printed in this session (from memory; no file checked; recomputable from the grid tarballs).
  - Status: superseded (refuted, 2026-10-28).
- Claim: BIB energy-weighted fold of `v114u` (5 seeds), prompt:
  - **W:** neutrons 1.0210 ± 0.0084, track length 1.0049, energy deposited 0.9863 ± 0.0004, photons 1.0253 ± 0.0650;
  - **BPE:** neutrons 0.9980, track length 0.9970 (energy deposited and photons are in the same file).

  Evidence: `phase0/results/figures_mechanisms/bib_folded_ratios_g4v114.csv`, rows `allhad_c0h0_v114u`, weighting `energy` (`fold_bib.py --g4v114`, 2026-10-28). Status: settled for `v114u` 5 seeds; superseded as the paper's figure by `phase0/results/paper/bib_folded.csv` (`v114p`, 2026-10-30, another session).
- Claim: The W 1 MeV energy-deposit residual is accounted for by Geant4's NeutronHP inelastic final state on W.
  - **Gap:** Geant4 2.8309 vs FLUKA 2.9092 MeV/primary, −0.078 ± 0.007.
  - **Inelastic budget:** Geant4 inelastic loses 0.0726 MeV/primary (5-seed mean). Neutron energy loss 0.5011, outlets 0.4285: γ 0.2093, e± 0.2011, recoil 0.0181, ion excitation 0. FLUKA: neutron loss 0.501 (50061.2352/1e5) vs γ 0.483 (48260.2271/1e5); the 0.018 difference is not in GENSTK (recoils).
  - **Rates match:** inelastic interactions per primary 2.79 vs 2.78.
  - **Capture conserves energy:** 2.404 vs 2.400 MeV/primary; 0 missing per interaction.
  - **Mechanism:** sharp missing-energy lines at W level energies, in shares of interactions: 46–47 keV 3.6%, 99–101 keV 2.2%, 111–112 keV 0.4%, 122–123 keV 1.9%, ≥200 keV 5.1%. About 13% of interactions are affected.

  Evidence:
  - G4: `phase0/results/wdecay/g4/W_1MeV_capxs_s0{1..5}/LowENeutronBudget_*.csv` (budget), `W_1MeV_capxshist_s01/LowENeutronBudget_*.csv` (`missing_*` histogram rows), `run_wdecay.sh g4 capxs 1`, build `build_wdecay` (CaptureIsoSelectXS);
  - FLUKA: `phase0/results/wdecay/fluka/captally_W_1MeV/cap.dat` (`scatter_*` rows);
  - absolute energy deposited: `phase0/results/v114/analysis/summary.csv` (W 1 MeV);
  - write-up `phase0/W_DECAY_EDEP.md` "Update 2026-10-28: W 1 MeV …"; commit `97ad82f`.

  The s01 file shows per-seed values (e.g. inelastic E_gamma 0.2105802); the 5-seed means above are as printed in this session and in `W_DECAY_EDEP.md`.

  Status: settled [M].
- Claim: Hypotheses for the W 1 MeV loss that were tested and rejected:
  - **Missing conversion-electron binding energy** (atomic relaxation off). Refuted: no missing energy at W K/L binding energies (5–15 keV and 60–75 keV bins empty).
  - **`/process/had/particle_hp/use_photo_evaporation true` as a switch.** No effect: bit-identical budget and Edep.
  - **`/process/em/fluo true` + `auger` + `deexcitationIgnoreCut`.** No effect: bit-identical. Whether the option actually reached these processes was not established (see Caveats).
  - **Capture as the cause.** Rejected: at 1 MeV, FLUKA 0.3715 captures/primary, 6.461 MeV/capture; Geant4 0.3705, 6.384; capture-gamma energy ratio 0.9853, the same as at 0.1 MeV (0.9875), where energy deposited closes.

  Evidence: `phase0/results/wdecay/g4/W_1MeV_capxshist_s01/LowENeutronBudget_*.csv`; `W_1MeV_capxspe_s0*`, `W_1MeV_capxsfluo_s0*` (identical `LowENeutronBudget` and `EdepPrompt` totals to `W_1MeV_capxs_s0*`); `phase0/results/wdecay/fluka/captally_W_1MeV/cap.dat`; `phase0/W_DECAY_EDEP.md`. The capture ratios were printed in this session (from memory; no file checked; recomputable from `cap.dat` and the `v114u` `CaptureGammaEnergetics_*.csv`).

  Status: superseded (refuted hypotheses, 2026-10-28). The "no switch" conclusion: settled for these two options only.
- Claim: Electronuclear is <1% of the hadronic source in W showers (Geant4 11.2 `native_nogp_pnxs`, W 5 GeV e⁻, single seed s01):

  | | Interactions | Neutrons |
  |---|---|---|
  | Geant4: e⁻ / e⁺ / γ | 55 / 35 / 14041 | 88 / 40 / 17556 |
  | FLUKA (s01, cycle 001): e⁻ / e⁺ / γ | 12 / 9 / 2710 | 14 / 10 / 3580 |

  This matches the equivalent-photon expectation (suppression ~α/π).
  - Evidence: `phase0/results/photonuc/g4_native_nogp_pnxs_em_W_5000MeV_s01/out_*.tar.gz` (`PNVertex_G4_W_50cm_5000MeV_e-.csv`, classes 0/1/2); `phase0/results/photonuc/fluka_flukapn_em_W_5000MeV_s01/out_*.tar.gz` (`*001_pn_vertex.csv`).
  - Status: settled for 11.2, one seed. Superseded for the paper by the EM-shower study's 11.4.2 numbers (`phase0/EM_SHOWER.md`, another session).
- Claim: Celeritas status as written to `phase0/CELERITAS.md` (commit `6d9f2b6`), compiled in this session from memory note `celeritas-integration.md` and commit `607847f`, not measured here. Paper 2.
  - Status: not this session's finding (see manifest row 10).

## Methods details worth stating in the paper

- **Unified configuration as built in this session** (`allhad_c0h0_v114u`):
  - g4opts `g4v114,v114u,nresp71,capxs`;
  - env `G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=hp`;
  - RadioactiveDecay on;
  - binary `build_g4v114u.sh`, md5 `d7132382e3707ce631826921b5d22eea`, staged as `g4fluka114u_d7132382e370`.

  This differs from the paper's frozen `v114p` binary (md5 14f3acd99cf4…, another session).
- **Job wrapper checks** (`phase0/run_g4_job.sh`, from `c824ae0` / `3837a0f`): a job fails unless its log shows the capture data set leading the nCapture cross-section list (`CaptureIsoSelectXS:`), NRESP71 on, and `Process: RadioactiveDecay` registered when decay is on.
- **Prompt definition (TrackingAction):**
  - per event, a parent → child flag;
  - "delayed" is set when a track ends in RadioactiveDecay as a ground-state ion (G4Ions excitation < 1 eV), or when its parent was delayed;
  - excited-state RadioactiveDecay (isomeric transition) stays prompt.
- **Analysis plumbing** (`analyze_wave2.collect`, `824fd6a`): jobs with `EdepPrompt_Zproj_*.csv` are stored with the prompt sample under the config name and the decay-included sample under `<config>_total`.
- **FLUKA capture/scatter tally** (`captally2.f`, USDRAW ICODE 300):
  - a capture is a low-energy-neutron interaction with no neutron among the secondaries;
  - the target isotope comes from RESNUC (`IBRES`−1);
  - neutron KE at capture is histogrammed per isotope;
  - scattering interactions (with an outgoing neutron) are tallied for gamma count, energy and neutron energy loss.

  Run: `run_captally2.sh TUNGSTEN <E> 100000 1 <dir>`; plain PRECISIO deck.
- **FLUKA RADDECAY arm** (`run_wdecay.sh fluka evrd`): `PHYSICS EVAPORAT`, `RADDECAY 2` (semi-analogue), `DCYSCORE -1` on the USRBDX range BdxNeut…BdxElec **and** on USRBIN EdepSlab (both after the detector cards). One cycle, seed 54321; ref arm same seed.
- **Time-split tally:** `EdepTime_*.csv` (MeshSD; post-step global time bins <1 µs, 1 µs–1 s, 1 s–1 h, >1 h, plus RadioactiveDecay steps by nuclide).
- **Energy-budget tally:** `LowENeutronBudget_*.csv` (SteppingAction, `97ad82f`), for neutronInelastic/nCapture < 20 MeV by target Z. It was added after the `v114u` binary was staged, so it is not in the grid outputs.
- **Statistics:** the photon exit tally's seed-to-seed spread is 2–3% (heavy-tailed 1/cosθ weights). Use ≥10 seeds before attributing a photon difference under ~5%.

## Caveats and unverified assumptions

- **First-fix build in two arms.** The `wdecay` arms "capXS" / "capXS -RadDecay" at 0.1 and 200 MeV (in `phase0/results/wdecay/analysis.txt`) ran with the *first* fix (`G4NeutronHPCaptureXS` added outright, thermal H defect). The W numbers are taken as unaffected because W captures happen at keV energies (98.4% at 10–100 keV in FLUKA). This was not re-run with `CaptureIsoSelectXS`; the later `v114u_val` W 0.1 MeV (1.0003) and `v114u` grid (0.9979) are consistent with it. The W 1 MeV budget runs (`W_1MeV_capxs*`) used `build_wdecay` built after `3837a0f`, i.e. with `CaptureIsoSelectXS`.
- **Prompt rule verified for capture only.** It assumes FLUKA (no RADDECAY) emits isomeric-transition energy promptly. That was checked for capture cascades only: FLUKA per-isotope capture gamma sums include the isomer energy (¹⁸²W 6.26 vs Geant4 6.13 MeV/capture). It is not verified for spallation residuals at ≥50 MeV. At 200 MeV the 1 s–1 h window holds spallation-product decays, so the decay-type rule and a time cut differ there (`v114u_val` 200 MeV prompt 0.9860 vs time-cut values 0.984 / 0.991 in `wdecay/analysis.txt`).
- **Edge case of the tag.** Excited-state ions that β-decay (rather than undergo IT) would be tagged prompt. Assumed rare; not quantified.
- **Fluorescence test.** It gave bit-identical results, which is itself odd: enabling fluorescence should at least change the random sequence through photoelectric vacancies. So whether the option took effect is not established.
- **FLUKA recoils.** The 0.018 MeV/primary FLUKA scatter-budget gap is assumed to be recoil kinetic energy (not in GENSTK). Not verified.
- **Formerly non-durable artefacts, copied on 2026-11-05 to `phase0/results/wdecay/scratch_9073d1e2/`** (byte-identical to the session scratchpad; gitignored like the rest of `results/`). Wherever this note cites the scratchpad, read this directory:
  - `isosel` (standalone `SampleZandA` test, used for the abundance-selection, H-thermal and wrapper checks);
  - `xscmp.py` (G4NDL vs FLUKA file identity);
  - `g4src/` (fetched Geant4 sources);
  - `bpe1000/` (10+10 BPE 1 GeV seeds).
- **Sporadic crash.** One `capxs` W 200 MeV job (s04) aborted once at start-up with a glibc heap assertion and reran cleanly with the same seeds. The crashed copy is in `phase0/results/wdecay/g4/crash_W_200MeV_capxs_s04_try1/`.
- **Provenance flag.** Local validation provenance carries `-dirty` from the user's unrelated uncommitted files (`plot_wave2.py`, `interfacediag/`, `procdiag/` CSVs). The OSPool `v114u` jobs record clean `d16d91b`.

## Open questions

- **W energy deposited at ≥50 MeV is 1–2% low** (`v114u` 0.9820–0.9921). Plausibly partly the same NeutronHP inelastic loss, via cascade neutrons below 20 MeV. To test: one W 200 MeV run with the `LowENeutronBudget` tally (needs a build with `97ad82f`).
- **W 1 MeV missing energy ≥200 keV** (5.1% of interactions) is not resolved into levels; the histogram overflows at 200 keV.
- **Reporting upstream.** Should the NeutronHP inelastic level-energy loss on W, and the `G4NeutronHPCaptureXS` thermal light-nucleus defect, go upstream (Bugzilla)? Not done in this session. Whether PR #119 (which Doppler-broadens isotope cross sections) inherits the H-thermal issue is for the PR #119 session (C20 suggests not).
- **Isomer treatment for spallation residuals:** does FLUKA without RADDECAY emit isomer energy promptly there? This decides whether the decay-type rule is exact at ≥50 MeV.
- **Decay energy per capture:** FLUKA 0.158 vs Geant4 (fixed) 0.189 MeV/capture at W 0.1 MeV. 0.4% of energy deposited, not chased.

## Claim check
- C1: confirm — `build_g4v114u.sh` / `build_g4v114_fluka.sh` (LCG_110a, `FlukaInterface_v114` copied from the 11.4.2 examples); FLUKA `.out` "FLUKA Version 4-5.2" (`phase0/results/wave2/fluka_fluka_none_W_0.1MeV_s01/.../*004.out`); template `DEFAULTS PRECISIO`. The FlukaCern-V11-03-04 tag is from the build-script header, not re-checked.
- C2: confirm — W pointwise JEFF-3.3 at 296 K in the FLUKA reference `.out` (lines 651–658). G4NDL 4.7.1 and FLUKA JEFF-3.3 W capture files numerically identical (`W_DECAY_EDEP.md` Check 1; script non-durable).
- C3: confirm (partly) — below 20 MeV, capture is NeutronHP `nRadCaptureHP` and inelastic is NeutronHP (`LowENeutronBudget` rows for `neutronInelastic_Z74` < 20 MeV; g4.log process list "nRadCaptureHP: 0 eV ---> 20 MeV"). Elastic and EM not examined here.
- C4: not-my-area.
- C5: not-my-area.
- C6: confirm for the components this session built (flags off, NRESP71, decay on, prompt by decay type: `allhad_c0h0_v114u`). The PR #119 copy, `allhad_c0h0_v114p` and md5 14f3acd99cf4 are not-my-area.
- C7: confirm — `W_DECAY_EDEP.md` "Why not a time cut"; `TrackingAction`; validation `phase0/results/v114u_val/analysis.txt` (BPE prompt photons = `v114m`).
- C8: confirm (used as the reference throughout: `wave2` / `fluka_none`); provenance history not-my-area.
- C9: not-my-area.
- C10: not-my-area.
- C11: not-my-area.
- C12: not-my-area (`v114p`). For comparison, my `v114u` (5 seeds) W exiting neutrons ≥50 MeV are 1.034125708280914 (±0.0164), 1.040286159859967, 1.0246702265277259, 1.0158119906736953, 1.014480022347606 (`phase0/results/v114/analysis/ratios.csv`). That is lower than the quoted `v114p` 1.0706 at 50 MeV (~2σ with my errors; different seeds and configuration build).
- C13: confirm — the `v114u` (5 seeds) W energy deposited 0.9979264297314948 / 0.9730667021091435 / 1.0072001168444493 / 0.9834384552775024 / 0.9819849995884781 / 0.9857278445757061 / 0.9895418181141117 / 0.9920980357902244 (`phase0/results/v114/analysis/ratios.csv`) agrees with the quoted `v114p` values within ~0.003. BPE values not checked point by point.
- C14: confirm — `phase0/W_DECAY_EDEP.md` "Update 2026-10-28: W 1 MeV …"; `phase0/results/wdecay/g4/W_1MeV_capxs*_s0*/LowENeutronBudget_*.csv`; `phase0/results/wdecay/fluka/captally_W_1MeV/cap.dat`; commit `97ad82f`.
- C15: not-my-area — the default excess and the `v114m` BPE numbers are from the BPE session. This session's `v114u_val` shows BPE prompt photons 0.9847 (10 MeV) and 0.9973 (200 MeV) with the unified configuration.
- C16: not-my-area.
- C17: not-my-area.
- C18: not-my-area.
- C19: confirm — `phase0/results/wdecay/analysis.txt`: "G4 stock (=v114) s01 … 183W 0.142/7.38", "FLUKA (captally2, RESNUC) … 183W 0.235/7.48", MeV/capture 6.033 vs 6.279. The statement about the pre-11.4 capture model is not-my-area.
- C20: confirm (the share part) — `phase0/results/wdecay/analysis.txt`: "G4 PR #119 s01 … 183W 0.240" vs "G4 capXS s01 … 183W 0.237". The 74/149 pair counts are not-my-area.
- C21: not-my-area. Note: in this session's unified physics, `use_photo_evaporation true` had no effect on NeutronHP inelastic at W 1 MeV (bit-identical, `W_1MeV_capxspe_s0*`). That is consistent with it acting on capture only in the shipped list, which keeps the pre-11.4 capture model.
- C22: not-my-area.
- C23: confirm — `phase0/results/wdecay/analysis.txt`. W 0.1 MeV stock: <1 s 0.9654 / <1 h 0.9696 vs decay-off 0.9607. capXS: 0.9945 / 0.9985 vs 0.9892. Hence ~0.009 of FLUKA's energy deposited is isomer and sub-second level energy that decay-off removes. `v114m` 0.94–0.98 from campaign `v114m` (commit `81037a0` message).
- C24: not-my-area (spectrum used, not made).
- C25: contradict (in part) — for `v114u` this session's fold gives energy-weighted W neutrons 1.0210 ± 0.0084 and photons 1.0253 ± 0.0650 (`phase0/results/figures_mechanisms/bib_folded_ratios_g4v114.csv`, rows `W,allhad_c0h0_v114u,{BdxNeut,BdxPhot},energy`; `fold_bib.py --g4v114`, 2026-10-28, 5 seeds), not 1.035 / 1.016. Likely the quoted values pool `v114u` with `v114u_ext` (10 seeds; `paper_figures.py`, another session); not verified. The `v114p` values are not-my-area.
- C26: not-my-area.
- C27: not-my-area.
- C28: not-my-area.
- C29: not-my-area.
- C30: not-my-area.
- C31: not-my-area.
- C32: not-my-area.
- C33: not-my-area.
- C34: confirm (the electronuclear <1% part, at 11.2) — `phase0/results/photonuc/g4_native_nogp_pnxs_em_W_5000MeV_s01` `PNVertex` classes 1+2: 90 of 14131 interactions, 128 of 17684 neutrons; FLUKA `fluka_flukapn_em_W_5000MeV_s01` cycle 001: 21 of 2731, 24 of 3604. The 11.4.2 numbers (0.807 vs 0.802) are not-my-area.
- C35: not-my-area.
- C36: not-my-area (`CELERITAS.md` was written in this session, but from the integration session's memory note and commit `607847f`, not measured here).
- C37: confirm — this session operated under it (memory note `interface-only-scope.md`).
- C38: confirm (R3) — `v114u` W energy deposited ≥50 MeV 0.9820–0.9921 (`phase0/results/v114/analysis/ratios.csv`); open, plausibly partly NeutronHP inelastic (untested). R4 is consistent: `v114u` W neutrons 1.034 / 1.040 at 50 / 100 MeV. R5 not-my-area.
