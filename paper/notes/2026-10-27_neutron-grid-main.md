# neutron-grid-main — findings handoff

Date range / commits:
- **Session:** `77b64193`. The transcript runs from 2026-10-08 to 2026-11-05.
- **Filename date: 2026-10-27**, not the manifest's 2026-10-28. The last physics work in this session was on 2026-10-27:
  - the `analyze_v114.py` run;
  - the W photon band ratios on 11.4.2;
  - 11.4.2 gammas per carbon collision;
  - `fold_bib.py --g4v114`.

  On 2026-10-28 this session only reviewed figures and listed paper gaps, and its conclusions didn't change after 2026-10-27. Later reinterpretations of this session's results were made by other sessions (rows 3, 4, 6) and are recorded below as superseded.
- **Commits made by this session** (g4fluka, branch `phase0`; checked against the `git commit` calls in the transcript):
  - **2026-10-12:**
    - `e2635a8` snapshot diagnostic code and add the all-hadron interface mode;
    - `d905685` condor tooling and the interface coalescence/heavy-fragment switches;
    - `a978a68` multi-cycle FLUKA jobs, smoke and wave1 campaigns;
    - `0b175a9` wrappers;
    - `b48c622` wave 1 analysis.
  - **2026-10-13:**
    - `207416c` retry policy, native jobs without the FLUKA runtime, wave 2 grid;
    - `e48654c` OSDF inputs;
    - `1acf43e` FLUKA USRBIN reader and wave 2 analysis;
    - `bb4fd93` in the separate `fluka_reference` repo: the tab.lis parser fix.
  - **2026-10-15:**
    - `f8e16d4` wave 2 per-point figures;
    - `755eb96` capture energetics;
    - `3e61f21` gammas per carbon collision, matched;
    - `54572d1` mechanism figures.
  - **2026-10-20:**
    - `672ea7b` photon-evaporation option and wave3;
    - `47fd089` binary stage;
    - `41b3f54` capture-model figures;
    - `7f95b63` per-isotope capture tallies.
  - **2026-10-21:**
    - `f26c89d` photonuclear handoff brief;
    - `4c03387` CPU handoff brief;
    - `51ea82b` BIB folding;
    - `352d7a5` BIB_v9 spectrum.
  - **2026-10-26:**
    - `c62499c` paper framing;
    - `35645c2` dirfix A/B;
    - `fd83ef1` `build_g4v114_fluka.sh`;
    - `90468ae` v114 grid;
    - `30b8c8b` `analyze_dirfix.py`.
  - **2026-10-27:**
    - `1d611fa` `analyze_v114.py`, `fold_bib.py --g4v114`, `BPE_PHOTON_HANDOFF.md`;
    - `bdd7580` one-paper framing.
- **Not this session's work**, though the manifest lists it here:
  - **`v114m`** was made by session `d6b0a564` (commit `4e23685`) and its W half by `9073d1e2` (`81037a0`).
  - **The 11.4.2 native pilot `g4v114`** (`ed632f3`, `8c1585b`) was made by another session (manifest row 2). This session ran the 11.4.2 production grid `v114`.
- **Paths** are relative to `g4fluka/` unless written absolute.

## Claims

### Tooling and FLUKA reference

- Claim: The FLUKA neutron-beam reference is campaign `wave2`, config `fluka_none`, run on OSPool by this session.
  - Deck: `DEFAULTS PRECISIO` (plain `fluka` executable), `BEAM` NEUTRON, no PHYSICS cards. The `EMFCUT` lines are commented out.
  - The deck also has `LOW-PWXS h_polyethy 296 HYDROGEN` and `PHOTONUC 1` with blank material fields.
  - It supersedes the Mac Flair exports (`imports/*.lis`).

  Evidence: `phase0/make_jobs.py` campaign `wave2`; `phase0/results/wave2/fluka_fluka_none_*_s01/extract/*/fluka_fluka_none_*.inp` (W 200 MeV deck read on 2026-11-05: lines 27, 29, 62–64); `phase0/analyze_wave2.py`.
  Status: settled
- Claim: The cluster FLUKA rerun reproduces the Mac imports within ~2% (from memory; no file checked).
  Evidence: memory note `wave1-flag-matching-result`, "Cross-checks".
  Status: open
- Claim: `fluka_reference/scripts/postprocess.py` `parse_tab_lis_1d` appended the second, double-differential tab.lis block until the 2026-10-13 fix. Every USRBDX integral it produced before then was inflated by ~16%. The ~16% is from memory (no file checked); the fix commit is checked.
  Evidence: `fluka_reference` commit `bb4fd93` "postprocess: read only the angle-integrated tab.lis block"; memory note `wave1-flag-matching-result`.
  Status: settled (the fix); the ~16% is open (from memory)
- Claim: OSPool job tooling.
  - **Binaries** are staged to OSDF as `<name>_<md5[:12]>`.
  - **`make_jobs.py`** refuses to write jobs from a dirty repo or when the staged md5 doesn't match. Seeds are derived from campaign and tag.
  - **Wrappers** fail the job unless the G4 log proves the requested physics:
    - Geant4 version;
    - interface flags ("FLUKA coalescence … heavy-fragment evaporation …");
    - "FLUKA inelastic swapped in for";
    - photon-evaporation setting, beam particle, photonuclear cross-section dataset, general-process flag.
  - **Retries:** site failures (exit 99) are retried on a new machine.

  Evidence: `phase0/run_g4_job.sh` lines 124–147; `phase0/g4.sub`; `phase0/make_jobs.py`; commits `d905685`, `0b175a9`, `207416c`, `e48654c`.
  Status: settled

### Wave 1: interface flags (Geant4 11.2.0, W 50 cm)

- Claim: The interface's coalescence and heavy-fragment flags move W exiting neutrons by about the same amount as the corresponding standalone FLUKA cards. So the interface flags must match the standalone deck: off for plain PRECISIO.

  | | 200 MeV | 500 MeV |
  |---|---|---|
  | G4 flags on/off | 0.9465671984986942 | 0.9388383592087782 |
  | FLUKA cards on/off (`flukadpm`) | 0.9387588425446912 | 0.9439657064343435 |
  | FLUKA executable, `flukadpm` vs plain | 1.0116742290982157 | 0.9936597791427493 |
  | Interface/FLUKA, flags off | 1.006105789761716 ± 0.005914612418683602 | 0.9699918570627053 ± 0.0026920927846742124 |
  | Interface/FLUKA, flags on vs `flukadpm_both` | 1.0027677796064849 | 0.9708787289219327 |

  Evidence: campaign `wave1`; `phase0/analyze_wave1.py` → `phase0/results/wave1/wave1_summary.csv` (BdxNeut rows); commit `b48c622`.
  Status: settled
- Claim: Every pre-Phase-0 interface-vs-FLUKA comparison had mismatched settings: `fluka_interface::initialize(true,true)` against plain-PRECISIO decks. The earlier "W 200/500 MeV interface neutron deficit of 4–6%" is fully explained at 200 MeV and mostly at 500 MeV, where a ~3% residual remains (0.9699918570627053).
  Evidence: `phase0/results/wave1/wave1_summary.csv`; memory note `wave1-flag-matching-result` for the earlier deficit (from memory; no file checked for the 4–6% figure).
  Status: settled for the wave 1 ratios; open (from memory) for the size of the old deficit
- Claim: Swapping all hadrons vs n/p only does not change W neutron flux: new/old 0.994 / 1.001 (from memory; no file checked).
  Evidence: memory note `wave1-flag-matching-result`.
  Status: open

### Wave 2: full grid on Geant4 11.2.0 (muon-collider release 2.9)

All of wave 2 is superseded for the paper by 11.4.2 (`v114`, then the unified configurations made by other sessions). It is kept for the 11.2 history.

- Claim: Interface/FLUKA, wave 2 (`allhad_c0h0` vs `fluka_none`):

  | | 0.1 | 1 | 10 | 50 | 100 | 200 | 500 | 1000 MeV |
  |---|---|---|---|---|---|---|---|---|
  | W BdxNeut | 1.0094 | 1.1378 | 0.9289 | 1.0316 | 1.0120 | 0.9924 | 0.9708 | 0.9759 |
  | W Edep_total | 0.8046 | 0.8147 | 0.9006 | 0.8867 | 0.9044 | 0.9179 | 0.9360 | 0.9474 |
  | W NeutTL | 0.9984 | 0.9904 | 0.9950 | 1.0057 | 1.0026 | 1.0008 | 0.9978 | 0.9994 |
  | BPE BdxNeut | 0.6708 | 0.9626 | 0.9942 | 0.9979 | 1.0006 | 1.0009 | 1.0163 | 0.9794 |
  | BPE BdxPhot | 1.0020 | 0.9964 | 1.2119 | 1.2554 | 1.3675 | 1.2983 | 1.2872 | 1.1510 |

  Values are printed to 4 decimals from the CSV; full precision is in the file.

  Evidence: `phase0/results/wave2/analysis/ratios.csv` (written 2026-10-14), `phase0/analyze_wave2.py`; commits `207416c`, `1acf43e`.
  Status: superseded (by `v114` on 2026-10-26 and the unified configurations, rows 4/6)
- Claim: 11.2 W energy deposited is 0.80–0.95 of FLUKA. The cause is that Geant4 11.2's default ParticleHP capture final states release too little gamma energy per W capture.
  - W 50 cm, 0.1 MeV, 100k primaries:
    - captures per primary: G4 0.338, FLUKA 0.336;
    - gamma MeV per capture: G4 default 4.88, G4 photon evaporation 6.25, FLUKA 6.29.
  - Correcting wave 2 by captures × 1.41 MeV gives 0.99–1.03 at every energy.
  - Per isotope: ¹⁸³W 4.72 vs S_n 6.19, ¹⁸⁴W 6.23 vs 7.41, ¹⁸⁵W 4.25 vs 5.75, ¹⁸⁷W 4.36 vs 5.47, with fixed integer multiplicities per isotope.

  Evidence: commits `755eb96` and `7f95b63` (messages); tallies `fluka_prodtally/build_cap`, G4 `CaptureGammaEnergetics_*.csv`; `phase0/results/figures_mechanisms/capture_model_W.csv`.
  Status: superseded as an 11.4.2 statement on 2026-10-26: the 11.4 default capture model (nRadCaptureHP) changes it. It stays valid as the 11.2 history.
- Claim: The RESNUCLEi-based FLUKA capture count (0.416 per primary) is not reliable; use the production-side tally (0.336).
  Evidence: commit `755eb96` message.
  Status: superseded (the 0.416, replaced on 2026-10-15 by the tally)
- Claim: Gammas (≥0.1 MeV) per neutron-inelastic collision on carbon (parent KE ≥20 MeV, matched plain-PRECISIO FLUKA), at 50/200/500 MeV:

  | FLUKA | Interface | Native |
  |---|---|---|
  | 0.318 / 0.213 / 0.177 | 0.318 / 0.212 / 0.174 | 1.894 / 1.827 / 1.824 |

  So the interface's vertex gammas equal FLUKA's. This is native-arm context only (interface-only scope).
  Evidence: commit `3e61f21` message; `fluka_prodtally/analyze_prodtally.py` (`PHASE0=1`), FLUKA `fluka_prodtally/runs_matched/`.
  Status: settled
- Claim: On 11.4.2, gammas per carbon collision are unchanged: native 1.888 / 1.817 / 1.831 and interface 0.320 / 0.211 / 0.173 at 50/200/500 MeV. Computed inline from `v114` `ProdGammaPerCollision_*.csv`; the script wasn't saved.
  Evidence: the numbers are recorded in `phase0/BPE_PHOTON_HANDOFF.md` as committed in `1d611fa` (`git show 1d611fa:phase0/BPE_PHOTON_HANDOFF.md`). The file has since been edited by another session. Data: `phase0/results/v114/g4_*_BPE_{50,200,500}MeV_s*/extract/ProdGammaPerCollision_*.csv`.
  Status: settled (recomputable read-only from the listed CSVs)
- Claim (superseded attribution): The 11.2 / 11.4.2 BPE interface photon excess of 1.15–1.39 is due to Geant4 NeutronHP ¹²C lines below 20 MeV.
  Evidence: `phase0/PAPER_FRAMING.md` as of `1d611fa`; memory `wave2-grid-results`.
  Status: superseded (by `phase0/BPE_SHARED_EXCESS.md`, session `d6b0a564`, 2026-10-27). The excess is NRESP71 off plus radioactive-decay photons; the ¹²C lines carry only 2–10% of the excess and make the 10–20 MeV shoulder.

### Wave 3: photon evaporation (Geant4 11.2.0, W)

- Claim: With `/process/had/particle_hp/use_photo_evaporation true` (11.2), W capture releases 6.25 MeV per capture (FLUKA 6.29, default 4.88), but in 2.75 gammas per capture (FLUKA 5.90, default 4.60).
  Evidence: commit `672ea7b` message; campaign `smoke_pe` / production-side capture tally.
  Status: settled (as 11.2 history; C22)
- Claim: Wave 3 (W grid, interface + photon evaporation, 45 jobs):
  - energy deposited 1.00–1.02 at every energy; listed in the CSV as 1.017626091656711 (0.1 MeV) … 1.009549317492355 (1000 MeV);
  - neutrons unchanged;
  - exiting photons 0.92–0.99 above 50 MeV, by redistribution. At 500 MeV the 1–2 MeV band is 0.67, 2–4 MeV 1.45–1.67 and 6–8 MeV ~15×, against the default's 1.01 / 0.67–0.74 / ~0.8.

  Evidence: campaign `wave3`; `phase0/results/figures_mechanisms/capture_model_W.csv`, `capture_model_W{,_photspec}.png`; commit `41b3f54` message.
  Status: settled (11.2 sensitivity variant; never adopted for production, decision 2026-10-20)
- Claim (overturned): "W 10 MeV exiting photons 0.68 → 0.26 with photon evaporation" (50k-event local test).
  Evidence: full statistics in `capture_model_W.csv`: wave3 W 10 MeV BdxPhot 0.8959882933010711 ± 0.13024446104329518 (wave2 0.76394010643743).
  Status: superseded (statistical noise; corrected 2026-10-20)

### BIB spectrum and folding

- Claim: BIB_v9 (gregorypenn, `sim_mp`/`sim_mm`, 300 random files each), read with the Key4hep stack (release 2.9 misreads podio 1.x / edm4hep 0.99+). In-time neutrons peak at ~0.9 MeV; 7.2% are above 20 MeV and carry 76% of the in-time neutron energy. The μ⁺ and μ⁻ folding weights agree to 0.01. The older larsonma sample is not used.
  Evidence: commit `352d7a5` message; `phase0/bib/extract_bib_spectrum.py`; `phase0/bib/bib_neutron_spectrum_v9_{mp,mm}_intime.csv`.
  Status: settled
- Claim (superseded): The provisional eye-read BIB spectrum (`phase0/bib/bib_neutron_spectrum_digitized.csv`, ±50%).
  Evidence: commit `51ea82b`; `phase0/fold_bib.py` comment: "its 0.2-0.5 GeV tail was ~4-6x too high".
  Status: superseded (by BIB_v9, 2026-10-21, `352d7a5`)
- Claim: Folding method. Each grid energy stands for the log-energy interval between the geometric midpoints to its neighbours; the lowest point extends to the spectrum's first point, the highest to 2× its energy. There are count and energy weights, and errors are propagated. It is a figure of merit, not a BIB simulation.
  Evidence: `phase0/fold_bib.py` docstring.
  Status: settled
- Claim: BIB_v9 energy-weighted ratio to FLUKA, Geant4 11.4.2 default settings (not the unified configuration):

  | | Exiting neutrons | Track length | Energy deposited | Photons |
  |---|---|---|---|---|
  | W interface | 1.0259 ± 0.0090 | 1.0055 | 0.9983 | 1.0049 ± 0.0408 |
  | W native | 1.1398 | | | |
  | BPE interface | 1.0006 | | 0.9914 | 1.2649 ± 0.0107 |
  | BPE native | | | 0.8977 | 2.6588 |

  Evidence: `phase0/results/figures_mechanisms/bib_folded_ratios_g4v114.csv` (configs `allhad_c0h0_v114`, `native_v114`; regenerated 2026-10-28 by another session with extra arms, default-arm values identical to this session's 2026-10-27 run); `fold_bib.py --g4v114`; commit `1d611fa`.
  Status: superseded for the paper (by the unified configuration's fold, `phase0/results/paper/bib_folded.csv`, rows 4/6)
- Claim: 11.2 energy-weighted fold (BIB_v9):

  | | Exiting neutrons | Energy deposited | Photons |
  |---|---|---|---|
  | W interface | 1.0117 | 0.8946 | |
  | W native | 1.1051 | | |
  | BPE interface | | 0.9936 | 1.2568 |
  | BPE native | | 0.8999 | 2.6613 |

  Evidence: `phase0/results/figures_mechanisms/bib_folded_ratios.csv`.
  Status: superseded (11.2 history)

### Geant4 version and the interface direction bug

- Claim: The interface copy in our original `FlukaInterface/` is the Geant4 11.2.0 example (FlukaCern-V11-01-00). It passes `projectile.GetMomentumDirection()` (lab frame) to FLUKA (`tzz = projectileDirection.z()`, line 403), and `G4HadronicProcess::FillResult` rotates the secondaries again. So the final state of every interface interaction with a non-+z projectile is rotated twice.
  - FlukaCern-V11-02-01 (2024-11-15) sets the direction to +z.
  - The 11.4.2 copy carries the fix (`tzz = 1.`, line 395) and is tagged FlukaCern-V11-03-04 (2025-11-10). It also includes V11-03-02 (2025-03-21), the FLUKA 4-5.x COMMON blocks.

  Evidence: `/scratch/jdervan/flukastudy/FlukaInterface/source/fluka5/hadronic_interactions/interface_to_G4/fluka_interface.cc:403`; `/scratch/jdervan/flukastudy/FlukaInterface_v114/source/fluka5/hadronic_interactions/interface_to_G4/fluka_interface.cc:395`; `/cvmfs/sft.cern.ch/lcg/releases/Geant4/11.4.2-3e5c4/x86_64-el9-gcc13-opt/share/Geant4/examples/extended/hadronic/FlukaCern/History` lines 9, 17, 21; patch `phase0/patches/fluka_interface_dirfix.patch`.
  Status: settled
- Claim: Direction-fix A/B on 11.2.0 (campaign `dirfix`, 30 jobs, OSPool cluster 42682511, binary `g4fluka_dirfix_e3ce20f02be9`). Ratios are fix/old; for exiting neutrons old/FLUKA → fix/FLUKA is also given.

  | Point | Exiting neutrons fix/old | old/FLUKA → fix/FLUKA | >20 MeV fix/old | Edep fix/old | NeutTL fix/old |
  |---|---|---|---|---|---|
  | W 200 | 1.0242 ± 0.0038 | 0.9924 → 1.0165 | 1.0583 ± 0.0230 | 1.0006 | 1.0013 |
  | W 500 | 1.0345 ± 0.0039 | 0.9708 → 1.0043 | 1.0708 ± 0.0119 | 1.0003 | 1.0017 |
  | W 1000 | 1.0252 ± 0.0040 | 0.9759 → 1.0005 | 1.0681 ± 0.0082 | 1.0004 | 1.0009 |
  | BPE 200 | 0.9996 ± 0.0015 | | | | |
  | BPE 1000 | 1.0169 ± 0.0068 | 0.9794 → 0.9960 | | | |

  - Back depth band (front → back fix/old): Edep +1–3%, neutron flux +2%.

  Evidence: `phase0/results/dirfix/analysis.txt` (written 2026-10-26 18:06, all 30 jobs); `phase0/analyze_dirfix.py`; `build_dirfix.sh`; commits `35645c2`, `30b8c8b`.
  Status: settled (C5)
- Claim: The direction fix (exiting neutrons) and the 11.4 default capture model (W energy deposited and photons) together explain the 11.2 → 11.4.2 shift of the interface. About 1% of the W exiting-neutron shift at 500 and 1000 MeV remains unattributed: fix/FLUKA 1.0043 / 1.0005 vs 11.4.2 1.0159 / 1.0113.
  Evidence: `phase0/results/dirfix/analysis.txt`; `phase0/results/v114/analysis/ratios.csv` (comparisons `interface 11.2.0 dirfix/FLUKA` and `interface/FLUKA`); figure `phase0/results/v114/analysis/version_{W,BPE}.png`.
  Status: settled for the attribution of most of the shift; open for the ~1% remainder
- Claim: The 11.4.2 build. `build_g4v114_fluka.sh` builds the interface shipped with 11.4.2 against FLUKA 4-5.2 and links g4fluka against LCG_110a Geant4 11.4.2 (x86_64-el9-gcc13-opt) inside the OSPool EL9 apptainer image.
  - It uses the geant4-config route without G4interfaces; LCG's CMake config needs X11/Motif.
  - Binary md5 `bd08e1f8a495…`, staged as `g4fluka114_bd08e1f8a495`.
  - The shared `fluka4-5.2/lib/libfluka_no_random.a` is checked, not rebuilt.

  Evidence: `build_g4v114_fluka.sh`; `phase0/g4.sub` (G4V114 block); commits `fd83ef1`, `90468ae`.
  Status: settled as a build; superseded as the paper binary (by `g4fluka114u`, md5 14f3acd99cf4…, made by other sessions)
- Claim: 11.4.2 grid (`v114`, 170 jobs, clusters 42682594 interface and 42682595 native, all exit 0), default settings, interface/FLUKA:

  | | 0.1 | 1 | 10 | 50 | 100 | 200 | 500 | 1000 MeV |
  |---|---|---|---|---|---|---|---|---|
  | W BdxNeut | 0.7283 | 1.0152 | 0.9590 | 1.0758 ± 0.0209 | 1.0332 | 1.0202 | 1.0159 | 1.0113 |
  | W Edep_total | 1.0117 | 0.9852 | 1.0087 | 0.9905 | 0.9999 | 1.0031 | 1.0043 | 1.0045 |
  | W NeutTL | 1.0047 | 0.9999 | 1.0040 | 1.0080 | 1.0062 | 1.0062 | 1.0039 | 1.0035 |
  | W BdxPhot | 0.6484 | 1.3116 | 0.9597 | 0.9870 | 0.9444 | 0.9709 | 0.9955 | 0.9909 |
  | BPE BdxNeut | 1.1121 | 0.9925 | 1.0012 | 0.9990 | 1.0012 | 1.0021 | 1.0105 | 0.9914 |
  | BPE BdxPhot | 0.9984 | 1.0055 | 1.1957 | 1.2570 | 1.3925 | 1.3105 | 1.2948 | 1.1672 |
  | BPE Edep_total | 1.0004 | 0.9996 | 0.9877 | 0.9617 | 1.0172 | 0.9887 | 1.0082 | 0.9866 |

  Evidence: `phase0/results/v114/analysis/ratios.csv` (comparison `interface/FLUKA`; regenerated 2026-10-28 by another session with extra arms, these rows unchanged); `phase0/analyze_v114.py`; commit `1d611fa`.
  Status: settled as the "default settings" arm; superseded as the paper's main result (by the unified configuration)
- Claim (superseded): "On 11.4.2 the W energy-deposition gap is gone (0.985–1.012)."
  Evidence: as above.
  Status: superseded (by `phase0/W_DECAY_EDEP.md`, session `9073d1e2`, 2026-10-27/28). It was a cancellation: abundance-only capture-isotope selection (low) offset by radioactive-decay energy the FLUKA reference doesn't score (high).
- Claim (superseded): "The 11.4 default capture model already behaves like the wave 3 photon-evaporation variant."
  Evidence: `phase0/PAPER_FRAMING.md` as of `c62499c` (2026-10-26); memory `g4v114-pilot`.
  Status: superseded (2026-10-27, this session) for the spectrum; it holds for energy only. W 500 MeV photon bands, ratio to FLUKA:

  | | 1–2 MeV | 2–4 MeV | 6–8 MeV |
  |---|---|---|---|
  | 11.4.2 default | 0.89 | 1.24 | 1.32 ± 0.36 |
  | 11.2 default | 1.01 | 0.73 | 0.79 |
  | 11.2 photon evaporation | 0.67 | 1.46 | 13.99 |

  Computed by an unsaved inline script over `v114`/`wave2`/`wave3` `spec:BdxPhot`; quoted in `phase0/PAPER_FRAMING.md` ("W photon spectrum" table, commit `1d611fa`). The later explanation of the 11.4.2 shape (nRadCaptureHP 4.43 vs 5.95 γ per capture) is row 8's.

### Paper framing (history)

- Claim: The framing went through three stages:
  1. **2026-10-26 (`c62499c`):** two papers ("Paper 1" defaults comparison, "Paper 2" matched G4 + handoff + Celeritas).
  2. **2026-10-27 (`bdd7580`):** one paper with Part A and Part B, after the user said "I think both the G4-FLUKA comparison and the G4 BIB setup modeling with celeritas we should treat as a single paper. I did not mean for these to be separated" (transcript `77b64193`, 2026-10-27).
  3. **From 2026-10-28:** another session (row 6) explores a two-paper split (`phase0/PAPER_SPLIT_ROADMAP.md`).

  Evidence: commits `c62499c`, `bdd7580`; `phase0/PAPER_FRAMING.md`.
  Status: open (U1)
- Claim: Scope decided 2026-10-12: slabs only; energies 0.1–500 MeV, no 1–5 GeV extension. The 100 MeV and 1 GeV points were added after the BIB spectrum was seen, giving the grid 0.1, 1, 10, 50, 100, 200, 500, 1000 MeV.
  Evidence: `phase0/make_jobs.py` `WAVE2_ENERGIES`; user decision in transcript `77b64193` (2026-10-12); memory `paper-scope-decisions`.
  Status: settled (C11). "Slabs only" is Part A / paper-1 scope.
- Claim: The exit spectra stop at 0.5 GeV. Decided 2026-10-21: no rerun; state it in the paper.
  - W 1 GeV: the unscored part above 0.5 GeV is ~0.2% (≲1–2% with forward secondaries).
  - BPE 1 GeV: the transmitted beam is ~88% of primaries and ~4× the scored fluence.

  The 0.2% / 88% / 4× numbers are from memory; no file checked.
  Evidence: wave2 FLUKA deck `USRBDX … 0.5 1.0E-9 100` / `0.5 1.0E-4 100` (lines 69–80); memory `paper-scope-decisions`.
  Status: settled (0.5 GeV upper edge); open (the 0.2% / 88% / 4× figures, from memory)

## Methods details worth stating in the paper

- **Statistics:**
  - Wave 2 / `v114` G4: 5 seeds × 100k events per point (W 1 GeV: 10 × 50k).
  - FLUKA reference: 1 job × 5 chained cycles × 100k primaries (W 1 GeV: 2 jobs × 5 × 50k).
  - Errors are the standard error over G4 seeds / FLUKA cycles.
  - Wave 1: G4 5 × 100k, FLUKA 1 × 5 × 100k.

  Source: `phase0/make_jobs.py` `CAMPAIGNS`.
- **Exit scoring:** USRBDX on SLABREG → DSTREG, fluence (1/cosθ-weighted), 100 log bins.
  - Neutrons 1e-9 to 0.5 GeV; protons, photons, e± and HAD-CHAR 1e-4 to 0.5 GeV.
  - FLUKA's HAD-CHAR includes protons; G4's BdxCHad doesn't, so the per-point figures add G4 BdxProt.
  - G4 NeutFlux_Zproj sums raw voxel densities and is normalised with a 4 cm² voxel area.

  Source: wave2 deck lines 69–80; `phase0/analyze_wave2.py` (`SPECTRA`, `G4_NEUT_VOXEL_AREA`); `phase0/plot_wave2.py` docstring.
- **Interface runtime:** the interface build silently falls back to stock FTFP_BERT_HP unless `G4FLUKA_PHYSLIST` and `FLUKA_PATH` are set. Jobs therefore verify the swap from the log. Source: `phase0/run_g4_job.sh` lines 38–40, 144–146.
- **Interface flags:** `G4FLUKA_COALESCE` / `G4FLUKA_HEAVYFRAG`, both 0 for plain-PRECISIO matching. Source: `phase0/run_g4_job.sh` line 88; wave 1.
- **11.2.0 runs:** Geant4 from `/cvmfs/muoncollider.cern.ch/release/2.9/…/geant4-11.2.0-…`, the muon-collider release 2.9. Source: `phase0/run_g4_job.sh` line 71.
- **Direction-fix patch** (for an 11.2 appendix, if kept): `phase0/patches/fluka_interface_dirfix.patch`, `build_dirfix.sh`.
- **BIB folding:** `phase0/fold_bib.py` docstring, as quoted in the claims.

## Caveats and unverified assumptions

- **W exit observables at 0.1 and 1 MeV** (neutrons, photons) are low-statistics in every campaign; for example `v114` W 0.1 MeV BdxNeut 0.7283 ± 0.2298. W exiting protons and e± are also noisy.
- **Exiting e± fluence** carries the 1/cosθ grazing-weight artefact. This was found by row 3; this session's figures still plot fluence.
- **Photon statistics:** 5 G4 seeds may underestimate the photon seed spread (2–3%). The FLUKA BPE 200 MeV photon reference was reported to scatter ±4% per sample, and a local rerun gave 0.925 of `wave2`. Both are from other sessions' memory notes (`bpe-shared-excess-band-split`, `w-matched-decay-edep`); no file checked here. This session raised the concern on 2026-10-28 but didn't measure it.
- **Native arm 1:1 FLUKA reference:** the FLUKA reference is shared across the 11.2 and 11.4.2 arms. FLUKA wasn't rerun, and nothing in the Geant4 change affects it.
- **Version history:** `dirfix` exists only on 11.2.0. The remaining ~1% W neutron shift between 11.2.0 + fix and 11.4.2 wasn't isolated.
- **Unsaved inline numbers:** the W photon band table and the 11.4.2 gammas per collision came from inline Python whose code wasn't saved. Both can be recomputed read-only from the cited CSVs.

## Open questions

- Does any 11.2 content go in the paper (version-sensitivity appendix built on `version_{W,BPE}.png` and `dirfix`)? The user's call; it was still open on 2026-10-27.
- What causes the remaining ~1% W exiting-neutron difference between 11.2.0 + direction fix and 11.4.2 at 500/1000 MeV? Resolving it needs an 11.4.2 vs 11.2.0 + fix comparison of interface-swapped final states, or of elastic, at the same seeds.
- The W 50 MeV exiting neutrons are 1.0758 ± 0.0209 on 11.4.2 default (R4 in the roadmap). This session didn't investigate.
- Photon-statistics adequacy for 1–3% claims (see caveats). It needs more FLUKA cycles at the photon points, a user decision.
- Recover file evidence for the memory-only numbers: the 0.5 GeV-cut sizes (0.2%, 88%, 4×), the Mac-vs-cluster 2%, the ~16% parser inflation, and the n/p-only vs all-hadron 0.994 / 1.001.

## Claim check

- C1: confirm. This session built it: `build_g4v114_fluka.sh` (LCG_110a, `geant4-config --version` == 11.4.2), interface copied from the 11.4.2 example, whose History top entry is FlukaCern-V11-03-04 (2025-11-10). FLUKA 4-5.2 PRECISIO per the wave2 deck (`DEFAULTS PRECISIO`, line 27).
- C2: not-my-area.
- C3: confirm (inelastic part). `interface_allhad` swaps hadron inelastic, verified per job by "FLUKA inelastic swapped in for" (`phase0/run_g4_job.sh` line 145), and the A/B touched only `fluka_interface.cc`. Elastic CHIPS, NeutronHP <20 MeV and EM staying Geant4: not-my-area for the measurements.
- C4: confirm, with two nuances. (a) The requirement is to *match* the interface flags to the FLUKA deck; flags on vs `flukadpm` with the corresponding cards also matches (1.0027677796064849 / 0.9708787289219327, `wave1_summary.csv`). For plain PRECISIO that means off. (b) The old deficit is fully explained at 200 MeV but leaves a ~3% residual at 500 MeV (0.9699918570627053). The size of the old deficit is from memory (`wave1-flag-matching-result`).
- C5: confirm. `phase0/results/dirfix/analysis.txt`: W BdxNeut fix/old 1.0242 ± 0.0038, 1.0345 ± 0.0039, 1.0252 ± 0.0040. The 11.4.2 interface source has `tzz = 1.` (`FlukaInterface_v114/…/fluka_interface.cc:395`).
- C6: not-my-area.
- C7: not-my-area.
- C8: confirm. This session ran `wave2` `fluka_none` on OSPool and used it as the reference throughout (`phase0/analyze_wave2.py`, `make_jobs.py` campaign `wave2`). The "within ~2% of the Mac imports" cross-check is from memory.
- C9: not-my-area. The wave2 FLUKA deck has `PHOTONUC 1` with blank material/region fields (line 64), following `LOW-PWXS … HYDROGEN`; the hydrogen-only conclusion is row 2's.
- C10: confirm for the 0.5 GeV edge (wave2 deck USRBDX upper limit 0.5 GeV). The "~88% transmitted" figure is from memory (`paper-scope-decisions`, decided in this session 2026-10-21); no file found.
- C11: confirm. User decision 2026-10-12 in this session: 0.1–500 MeV, no 1–5 GeV. The 100 MeV and 1000 MeV points were added afterwards, which gives the 0.1–1000 MeV grid (`phase0/make_jobs.py` `WAVE2_ENERGIES`).
- C12: not-my-area. The `v114` default-settings W exiting neutrons at 50–1000 MeV (1.0758 / 1.0332 / 1.0202 / 1.0159 / 1.0113) are consistent with the same pattern.
- C13: not-my-area.
- C14: not-my-area.
- C15: confirm the default-settings range: `v114` BPE BdxPhot interface/FLUKA 10–1000 MeV 1.1957, 1.2570, 1.3925, 1.3105, 1.2948, 1.1672 (`phase0/results/v114/analysis/ratios.csv`). The mechanism and the matched 0.97–1.01: not-my-area. This session's earlier ¹²C-lines attribution is superseded by row 3 (see Claims).
- C16: not-my-area.
- C17: not-my-area.
- C18: not-my-area. This session's W 500 MeV band ratios on 11.4.2 default (1–2 MeV 0.89, 2–4 MeV 1.24; inline, in `PAPER_FRAMING.md`) are consistent with the stated shape.
- C19: not-my-area.
- C20: not-my-area.
- C21: not-my-area.
- C22: confirm. Commit `672ea7b` message: "photon evaporation gives 6.25 MeV/capture (FLUKA 6.29, default 4.88) but 2.75 gammas/capture (FLUKA 5.90, default 4.60)".
- C23: not-my-area (`v114m` was run by sessions `d6b0a564` / `9073d1e2`).
- C24: confirm. Commit `352d7a5` message: "7.2% are above 20 MeV, carrying 76% of the in-time neutron energy"; Key4hep needed, release 2.9 misreads.
- C25: not-my-area. For reference, the default-settings 11.4.2 fold is W neutrons 1.0259 (`bib_folded_ratios_g4v114.csv`); this is a different configuration, not a contradiction.
- C26: not-my-area. The default-settings `native_v114` fold in `bib_folded_ratios_g4v114.csv` (W neutrons 1.1398, energy deposited 0.9978; BPE 0.8977, photons 2.6588) is total, not prompt-scored, so it is not comparable to C26's prompt values.
- C27: not-my-area.
- C28: not-my-area.
- C29: not-my-area.
- C30: not-my-area.
- C31: not-my-area.
- C32: not-my-area.
- C33: not-my-area.
- C34: not-my-area.
- C35: not-my-area. This session wrote only the CPU handoff brief (`f26c89d`/`4c03387`), not the measurement.
- C36: not-my-area.
- C37: not-my-area. The decision was recorded in another session on 2026-10-27; this session followed it on 2026-10-28.
- C38: not-my-area. R4 is consistent with `v114` default W 50 / 100 MeV exiting neutrons 1.0758 / 1.0332.
