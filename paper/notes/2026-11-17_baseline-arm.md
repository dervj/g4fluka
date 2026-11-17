# baseline-arm — findings handoff
Date range / commits: 2026-11-16 → 2026-11-17, session `2c166086`. Filename date 2026-11-17: the last physics work (validation of the photonuclear-everywhere arms, `compare_pnfluka.py`, and regeneration of all neutron-beam figures against them) ran on 2026-11-17. `g4fluka` commits, branch `phase0`:
- `a269e62` (2026-11-16): `native_v114p` config and the `v114b` / `photonuc_v114b` / `smoke_v114b` campaigns;
- `81be28f` (2026-11-16): `compare_baseline.py`; `paper_figures.py` `NATIVE = v114b native_v114p`; `paper_figures_em.py` baseline arm;
- `5ba8d67` (2026-11-16): FLUKA photonuclear everywhere: `run_g4_job.sh` option `pnfluka`, config `allhad_c0h0_v114f`, FLUKA config `fluka_pn`, campaigns `v114f`, `flukapn_ref`, `smoke_v114f`;
- `ad9832c` (2026-11-17): `paper_figures.py` arms switched (`UNIFIED = v114f`, `REF = flukapn_ref`); `compare_pnfluka.py`.

Scope: the D15 baseline arm (`paper/BASELINE_ARM_HANDOFF.md`), **and** a user decision taken during this session that changes the unified arm and the FLUKA neutron reference (claim A1). The brief's rule "don't change the unified arm or the FLUKA reference" was overridden by the user on 2026-11-16 (A1). The frozen binary was not changed.

All paths below are relative to `g4fluka/`. "pull" = difference of two means over their combined standard error (seeds; FLUKA: cycles).

## Claims

### A. Decision: FLUKA photonuclear in the unified configuration for every beam

- **A1.** Claim: User decision 2026-11-16 (option "B"): FLUKA photonuclear through the interface (`G4FLUKA_PHOTONUC=fluka`, γ only, with `/process/em/UseGeneralProcess false`) is part of the unified configuration for **every** beam, neutron beams included. The FLUKA neutron reference is rerun with photonuclear in all materials. User's reasoning (2026-11-16): "when I go to a real BIB test I'm going to want both FLUKA photonuclear and FLUKA hadronics turned on, so I see no reason we shouldn't also have photonuclear in the non-EM tests". The earlier split (Geant4 photonuclear for neutron beams) had no recorded principled justification; this session found none beyond register G8 (photonuclear negligible in neutron beams). User's words: "go with B, and rerun the FLUKA reference too."
  Evidence: this session's conversation (user messages, 2026-11-16); implementation commit `5ba8d67`.
  Status: settled (decision). Proposed record: `paper/DECISIONS.md` D16 (added by this session at the user's request "update the documentation when complete and validated").

- **A2.** Claim: New paper neutron-beam arms, live in `phase0/paper_figures.py` since 2026-11-17 (`ad9832c`):
  - unified: campaign `v114f`, config `allhad_c0h0_v114f` = `("interface_allhad", 0, 0, 0, "g4v114,v114u,nresp71,capxs119,pnfluka")`. The same as `allhad_c0h0_v114p` plus g4opt `pnfluka`. OSPool cluster 43097600, 170/170 jobs exit 0. 10 seeds × 100k per point (W 1000 MeV 20 × 50k);
  - FLUKA reference: campaign `flukapn_ref`, config `fluka_pn` = `("none", "fluka", 1)`. Plain FLUKA executable; `photonuc=1` renders the MAIA PHOTONUC / ELECTNUC / MUMUPAIR cards on all materials (`fluka_reference/scripts/run_case.sh -P`, lines 136–140; `phase0/run_fluka_job.sh` line 19). Same deck otherwise as `wave2` / `wave2_ext`. OSPool cluster 43097601, 50/50 jobs exit 0. Cycles per point as the pooled `wave2+wave2_ext`: W 10, W 1000 MeV 20, BPE 20.

  They replace `v114p` / `allhad_c0h0_v114p` and `wave2+wave2_ext` / `fluka_none`.
  Evidence: `phase0/make_jobs.py` (`G4_CONFIGS`, `FLUKA_CONFIGS`, `CAMPAIGNS["v114f"]`, `CAMPAIGNS["flukapn_ref"]`); `phase0/paper_figures.py` lines `REF =`, `UNIFIED =`; `condor_history 43097600`, `43097601`.
  Status: settled.

- **A3.** Claim: Smoke tests passed before the full submission (OSPool smoke clusters 43097590 G4, 43097591 FLUKA; campaign `smoke_v114f`):
  - G4: the log shows "G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface"; `FLUKANuclearInelasticModel` under "Hadronic Processes for gamma"; cross section `FLUKAInelasticScatteringXS`; GammaGeneralProcess 0. 5 photonuclear interactions in 200 events at W 1 GeV.
  - FLUKA: the cards are rendered and photonuclear is active for slab media 23 (W) and 28 (BPE).

  `run_g4_job.sh` fails a job unless its log proves this; non-`pnfluka` jobs fail if the swap line appears.
  Evidence: `phase0/run_g4_job.sh` (option `pnfluka`, `PNF` checks), commit `5ba8d67`; smoke outputs under `phase0/results/smoke_v114f/`.
  Status: settled. The log lines and medium numbers are from this session's checks, not re-read for this note.

- **A4.** Claim: **Validation: the photonuclear swap does not change the unified neutron-beam arm beyond statistics.** `v114f` vs `v114p`, Geant4/Geant4, every point and observable: "all points: 75 point x observable pairs, |pull| > 2: 4, > 3: 0; rms pull 0.99; largest: BPE 50 MeV BdxNeut -2.61; BPE 1000 MeV BdxNeut -2.28; W 10 MeV BdxNeut -2.18; BPE 0.1 MeV Edep_total -2.04".
  Evidence: `phase0/results/v114f/compare_pnfluka.txt` section A summary (`FLUKA_DIR=… python3 phase0/compare_pnfluka.py`).
  Status: settled.

- **A5.** Claim: **Validation: FLUKA with photonuclear in all materials vs the old reference:** "all points: 74 point x observable pairs, |pull| > 2: 9, > 3: 0; rms pull 1.14; largest: W 1000 MeV BdxPhot -2.89; W 100 MeV BdxProt -2.70; W 500 MeV BdxPhot -2.47; BPE 200 MeV BdxPhot -2.26".
  - The one coherent shift is W exiting photons at 500 / 1000 MeV, 0.9833 ± 0.0067 / 0.9809 ± 0.0065 of the old reference.
  - The Geant4 side shows no counterpart (section A, W 500 / 1000 MeV BdxPhot 1.0096 ± 0.0105 / 0.9986 ± 0.0087). That is consistent with W photonuclear being newly switched on in FLUKA only: Geant4 had it in both arms. [I], not tested further.
  - The unified/FLUKA W photon ratio moves toward 1: 500 MeV 0.9488 ± 0.0104 → 0.9742 ± 0.0057; 1000 MeV 0.9585 ± 0.0084 → 0.9758 ± 0.0065.
  - 9 of 74 beyond 2σ is above the ~3.4 expected for independent pairs, but none is beyond 3σ.
  - W 100 MeV BdxProt (0.2179 ± 0.0957) is a near-empty bin.

  Evidence: `phase0/results/v114f/compare_pnfluka.txt` sections B and C.
  Status: settled (numbers); the mechanism for the W photon shift is [I].

- **A6.** Claim: BIB energy-weighted ratio to FLUKA, unified, new pair (`v114f` / `flukapn_ref`) vs old pair (`v114p` / `wave2+wave2_ext`): "W: BdxNeut 1.027/1.054, NeutTL_total 1.004/1.006, Edep_total 0.986/0.986, BdxPhot 0.977/1.030"; "BPE: BdxNeut 0.998/1.002, NeutTL_total 0.997/0.997, Edep_total 0.992/0.992, BdxPhot 1.006/1.000".
  - With errors (`phase0/results/paper/bib_folded.csv`, lines 2–10): W BdxNeut 1.027 ± 0.007, NeutTL 1.004, Edep 0.986, BdxPhot 0.977 ± 0.030; BPE 0.998 ± 0.001, 0.997, 0.992 ± 0.002, 1.006 ± 0.005.
  - The W neutron and photon moves (−0.027, −0.053) come from the W 1 MeV point (energy weight 0.110):
    - In the old `v114p`, one of the 10 seeds is an outlier: W 1 MeV exiting neutrons 1.6e-07 against 7.53e-08 to 9.97e-08 for the other nine. A different seed has exiting photons 2.29e-08 against 2.05e-09 to 7.65e-09.
    - `v114f` has no such seed (neutrons 7.2e-08 to 1.1e-07; photons 2.27e-09 to 1.01e-08).
    - W 1 MeV exiting n vs FLUKA: 1.1523 ± 0.0973 (old) → 0.9933 ± 0.0438 (new).
  - This is seed statistics of a heavy-tailed observable, not photonuclear. At 1 MeV no photon can exceed the W photoneutron threshold [I].
  - Old-to-new differences are 1.9σ (neutrons, errors 0.012 and 0.007) and 1.0σ (photons, 0.045 and 0.030).
  Evidence: `phase0/results/v114f/compare_pnfluka.txt` (BIB line, section C W 1 MeV rows); `phase0/results/paper/bib_folded.csv`; per-seed values printed 2026-11-17 by `pf.Data([arm]).get(arm, "W", 1.0)` from the `v114p`, `v114f` and `v114b` outputs.
  Status: settled (numbers). The threshold argument is [I].

### B. The D15 baseline arm

- **B1.** Claim: Baseline config `native_v114p` = `("native", 0, 0, 0, "g4v114,v114u,nresp71,capxs119")`: stock FTFP_BERT_HP with Geant4 photonuclear, NRESP71, the PR #119 capture fix, RadioactiveDecay with prompt scorers, on the frozen binary `phase0/binaries/g4fluka114u` (md5 prefix 14f3acd99cf4, re-checked 2026-11-17 with `md5sum`).
  - Neutron beams: campaign `v114b`, OSPool cluster 43093183, 170/170 jobs exit 0 (all returned 2026-11-16 20:58 CST); 10 seeds × 100k per point, W 1000 MeV 20 × 50k.
  - Photon beams: campaign `photonuc_v114b`, γ 15/50/200/1000 MeV on W and BPE, OSPool cluster 43093184, 80 jobs, all returned with exit 0.
  - e⁻ beams were not run (user's choice, 2026-11-16).
  - With the A1 decision, baseline → unified changes exactly what the interface replaces, for every beam: hadron inelastic and γ photonuclear. The one non-physics difference is the GammaGeneralProcess wrapper: on in the baseline (11.4.2 default), off in `pnfluka`.
  Evidence: `phase0/make_jobs.py`; commit `a269e62`; `condor_history 43093183`.
  Status: settled. Cluster 43093184 read from `phase0/results/photonuc_v114b/g4_native_v114p_gamma_W_15MeV_s01/job.log` on 2026-11-17.

- **B2.** Claim: Smoke test (`smoke_v114b`) passed, and the full jobs carry the same log checks:
  - "running STOCK FTFP_BERT_HP" banner, with no "FLUKA inelastic swapped in for" line;
  - `Use NRESP71Model 1`;
  - first `nCapture` cross section `NeutronHPCaptureXS_PR119:`;
  - general process 1;
  - photon jobs write `PNVertex_*.csv` and the `*Prompt_*.csv` scorers.

  GammaGeneralProcess is on in `photonuc_v114p` as in the baseline (consistent mechanism arm).
  Evidence: `phase0/run_g4_job.sh` log checks; `phase0/results/smoke_v114b/`.
  Status: settled. The individual log lines were checked on 2026-11-16 and not re-read for this note.

- **B3.** Claim: **Validation 1, below the interface threshold the baseline equals the unified arm.** Against the paper's unified arm `v114f`: "< 20 MeV: 26 point x observable pairs, |pull| > 2: 1, > 3: 0; rms pull 0.86; largest: BPE 10 MeV BdxProt 2.21; W 1 MeV BdxPhot 1.58; W 0.1 MeV BdxPhot 1.57; W 0.1 MeV BdxNeut -1.53".
  - Against the earlier unified arm `v114p` (run 2026-11-16, before the switch): 26 pairs, |pull| > 2: 0, rms 0.84, largest BPE 10 MeV BdxNeut −1.66. That output file was overwritten by the 2026-11-17 rerun: from this session's output, no file kept.
  Evidence: `phase0/results/v114b/compare_baseline.txt` line 80.
  Status: settled (`v114f` comparison); the `v114p` numbers are open (from memory, no file found).

- **B4.** Claim: **Validation 2, Geant4-side corrections on the native arm** (`v114b` vs the old stock arm `v114n` / `native_v114u`): "< 20 MeV: 26 point x observable pairs, |pull| > 2: 5, > 3: 5; rms pull 8.61; largest: BPE 10 MeV BdxPhot -30.90; W 10 MeV Edep_total 19.06; W 1 MeV Edep_total 16.58; W 0.1 MeV Edep_total 14.75". All points: "76 point x observable pairs, |pull| > 2: 20, > 3: 13; rms pull 10.48; largest: W 100 MeV Edep_total 40.01; W 50 MeV Edep_total 35.33; W 1000 MeV Edep_total 34.65; W 200 MeV Edep_total 34.22".
  - The ratios behind these: W energy deposited 1.0323, 1.0270, 1.0185 at 0.1, 1 and 10 MeV (capture-isotope fix); BPE 10 MeV photons 0.8245 (NRESP71); BPE 10 MeV energy deposited 1.0117.
  - These ratios are as read on 2026-11-16 from section B of the same file. Its section B is unchanged by the arm switch, since it involves neither UNIFIED nor REF.
  - Matches the brief's expectation: BPE photons down from 10 MeV (NRESP71); W energy deposited up at low energy (capture isotope).
  Evidence: `phase0/results/v114b/compare_baseline.txt` lines 83–163.
  Status: settled.

- **B5.** Claim: **Validation 3, qualitative photon check** against the `g4v114` pilot (`native_v114`, no prompt scorers, 1 seed × 500k), photonuclear tally class 0 per primary, baseline mean of 10 seeds:
  - W γ 15 MeV: interactions 0.0223008 ± 6.9e-05 vs 0.02213 (1.0077); vertex neutrons 0.021834 ± 6.9e-05 vs 0.021618 (1.0100);
  - W γ 50 MeV: interactions 0.0104942 ± 5.4e-05 vs 0.010602 (0.9898); vertex neutrons 0.011047 ± 7e-05 vs 0.011236 (0.9832).

  These agree within the pilot's ~1–1.4% Poisson error (11065 and 5301 interactions).
  Evidence: `phase0/results/g4v114/g4_native_v114_gamma_W_{15,50}MeV_s01/extract/PNVertex_*.csv`, `phase0/results/photonuc_v114b/g4_native_v114p_gamma_W_{15,50}MeV_s*/extract/PNVertex_*.csv`. Computed 2026-11-17 by an inline script (sum of class-0 `interactions` / `neutrons` columns over `# events`), not saved.
  Status: settled (qualitative, as the brief asks).

- **B6.** Claim: Baseline photon beams match the Geant4-photonuclear interface arm `photonuc_v114p` within ~1σ for photonuclear interactions and vertex neutrons. Baseline → `photonuc_v114p` changes hadron inelastic only, which barely acts on the photonuclear source.
  Evidence: `phase0/results/photonuc_v114b/analysis/pn_source.csv` vs `phase0/results/photonuc_v114p/analysis/pn_source.csv`.
  Status: open (from this session's comparison on 2026-11-16; the per-point pulls were not saved to a file).

- **B7.** Claim: Baseline/FLUKA, neutron beams, every observable `compare_v114u.txt` carries, at every point. FLUKA = `flukapn_ref fluka_pn`. Copied from `phase0/results/v114b/compare_baseline.txt` section C, lines 167–241. Columns: baseline, unified (`v114f`), old stock arm (`v114n`).

  | point | BdxNeut | NeutTL_total | Edep_total | BdxPhot | BdxProt |
  |---|---|---|---|---|---|
  | W 0.1 | 0.6075±0.1028 | 1.0051±0.0019 | 1.0010±0.0015 | 1.8728±0.8930 | – |
  | W 1 | 1.0029±0.0336 | 0.9980±0.0014 | 0.9713±0.0017 | 1.5619±0.2944 | – |
  | W 10 | 1.0101±0.0299 | 1.0038±0.0016 | 1.0064±0.0011 | 0.8406±0.0911 | – |
  | W 50 | 1.3589±0.0136 | 1.0454±0.0007 | 0.9998±0.0004 | 1.2670±0.0374 | – |
  | W 100 | 1.1970±0.0085 | 1.0574±0.0009 | 0.9773±0.0006 | 1.1409±0.0252 | 2.3923±1.4387 |
  | W 200 | 1.0409±0.0031 | 1.0676±0.0007 | 0.9633±0.0004 | 0.9923±0.0177 | 0.6982±0.0900 |
  | W 500 | 0.9859±0.0029 | 0.9966±0.0006 | 0.9820±0.0003 | 0.9542±0.0076 | 0.8761±0.0377 |
  | W 1000 | 0.8579±0.0021 | 0.9448±0.0006 | 0.9896±0.0003 | 0.8313±0.0044 | 0.7432±0.0234 |
  | BPE 0.1 | 0.8695±0.2271 | 0.9856±0.0007 | 0.9992±0.0007 | 0.9999±0.0027 | – |
  | BPE 1 | 0.9967±0.0081 | 0.9911±0.0007 | 1.0000±0.0005 | 0.9992±0.0037 | 1.0166±1.2347 |
  | BPE 10 | 0.9960±0.0022 | 0.9970±0.0005 | 0.9988±0.0009 | 0.9780±0.0060 | 1.0039±0.0306 |
  | BPE 50 | 1.0235±0.0009 | 1.0141±0.0006 | 0.9352±0.0024 | 2.5177±0.0194 | 0.9621±0.0143 |
  | BPE 100 | 1.0198±0.0012 | 1.0032±0.0006 | 0.8406±0.0025 | 2.7586±0.0217 | 0.9907±0.0117 |
  | BPE 200 | 1.0131±0.0007 | 1.0025±0.0004 | 0.7580±0.0026 | 3.4111±0.0320 | 0.7803±0.0052 |
  | BPE 500 | 1.0365±0.0041 | 1.0104±0.0008 | 0.8599±0.0032 | 2.8248±0.0353 | 0.9380±0.0060 |
  | BPE 1000 | 1.1999±0.0081 | 1.0329±0.0011 | 0.9594±0.0046 | 2.1542±0.0241 | 1.0350±0.0064 |

  The unified and stock columns are in the same lines of the file.
  Evidence: `phase0/results/v114b/compare_baseline.txt` lines 165–241.
  Status: settled. Baseline is a control; per the brief, no attribution of baseline/FLUKA differences is attempted.

- **B8.** Claim: BIB energy-weighted ratio to FLUKA (`flukapn_ref`), baseline / unified / stock: "W: BdxNeut 1.138/1.027/1.131, NeutTL_total 1.038/1.004/1.039, Edep_total 0.984/0.986/0.966, BdxPhot 1.131/0.977/1.084"; "BPE: BdxNeut 1.016/0.998/1.018, NeutTL_total 1.004/0.997/1.003, Edep_total 0.888/0.992/0.887, BdxPhot 2.383/1.006/2.497".
  - Baseline with errors (`phase0/results/paper/bib_folded_native.csv`, lines 2–10): W 1.138 ± 0.007, 1.038, 0.984, 1.131 ± 0.037; BPE 1.016 ± 0.001, 1.004, 0.888 ± 0.001, 2.383 ± 0.010.
  - Count-weighted W exit values are dominated by the W 1 MeV point (count weight 0.708) and its seed outliers (A6; the baseline's own W 1 MeV photons include one seed at 1.56e-08 against 3.5e-09 to 9.93e-09). They should not be quoted.
  Evidence: `phase0/results/v114b/compare_baseline.txt` lines 243–245; `phase0/results/paper/bib_folded_native.csv`.
  Status: settled.

- **B9.** Claim: Baseline photon-beam ratios to FLUKA (`photonuc` / `flukapn`).
  - Photonuclear source, `phase0/results/photonuc_v114b/analysis/pn_source.csv`, G4 rows (line numbers):

    | | Interactions (`int`) | Vertex neutrons (`vn`) |
    |---|---|---|
    | W 15 | 0.8905358996885233 ± 0.0077 (106) | 0.7970358472658248 ± 0.0076 (108) |
    | W 50 | 1.0423321414382198 ± 0.0157 (125) | 0.8091854673307939 ± 0.0134 (127) |
    | W 200 | 1.0039718176176395 ± 0.0046 (151) | 0.8410596390845069 ± 0.0094 (153) |
    | W 1000 | 0.9912571816008279 ± 0.0050 (182) | 0.8046184952644461 ± 0.0052 (184) |
    | BPE 15 | 0.10490341753343241 ± 0.0053 (3) | 0.05496049165935031 ± 0.0042 (5) |
    | BPE 50 | 1.6273175710154792 ± 0.0183 (22) | 0.14236008091706 ± 0.0034 (24) |
    | BPE 200 | 1.2215126505209037 ± 0.0144 (46) | 1.2052436974789917 ± 0.0161 (48) |
    | BPE 1000 | 0.9797677347138658 ± 0.0068 (75) | 1.1204883126715248 ± 0.0129 (77) |

  - Slab observables, `phase0/results/photonuc_v114b/analysis/slab.csv` (line numbers):
    - energy deposited: W 0.999844554214841 (57), 0.9976204256984664 (69), 0.9987851418349781 (81), 0.999476128968196 (93); BPE 0.9905631707081994 (2), 0.9956000246960266 (16), 0.9829869287738396 (30), 0.983782116494987 (44);
    - BPE exiting photons: 1.0010488816643224 (8), 1.0001179517850987 (22), 1.006122121014065 (36), 1.0084837382402136 (50);
    - BPE e⁻ current: 1.0240797973685252 (12), 0.9955660106744366 (26), 0.9850441444273674 (40), 0.9900442096270903 (54);
    - neutron track length: W 0.811023803646347 (67), 0.8377649429062253 (79), 0.8789566579986757 (91), 0.8754919714898332 (103); BPE 0.0549304655993445 (11), 0.17330662988254292 (25), 1.4361428025615368 (39), 1.1776204426279835 (53);
    - W exiting photons and neutrons at γ beams are statistics-limited (errors 0.25–0.68) and not quoted.

  All lists are at 15 / 50 / 200 / 1000 MeV. Baseline numbers also in `phase0/results/paper/em_summary_native.csv`.
  Evidence: as cited; `analyze_emshower.py --campaign=photonuc_v114b`.
  Status: settled.

### C. Superseded

- **C-H1.** Claim: The paper's unified neutron-beam arm is `v114p` / `allhad_c0h0_v114p` (Geant4 photonuclear), against FLUKA `wave2+wave2_ext` / `fluka_none` (bare `PHOTONUC 1`: HYDROGEN only).
  Evidence: `phase0/paper_figures.py` before `ad9832c`.
  Status: superseded (by A1/A2, 2026-11-17). The numbers agree within statistics (A4, A5). Figures as they stood are archived in `phase0/results/paper/archive_v114p_wave2_2026-11-17/` (23 files + README).
- **C-H2.** Claim: The Geant4 arm in the figures is the stock `v114n` / `native_v114u`.
  Evidence: `phase0/paper_figures.py` before `81be28f`.
  Status: superseded (by B1, 2026-11-16). Old figures in `phase0/results/paper/archive_stock_v114n_2026-11-16/`.
- **C-H3.** Claim (this session, provisional, 2026-11-16): BIB energy-weighted, against the old pair, unified / baseline: W BdxNeut 1.054/1.143, NeutTL 1.006/1.039, Edep 0.986/0.984, BdxPhot 1.030/1.121; BPE BdxNeut 1.002/1.016, NeutTL 0.997/1.004, Edep 0.992/0.887, BdxPhot 1.000/2.354.
  Evidence: `compare_baseline.txt` as of 2026-11-16 (overwritten).
  Status: superseded (by A6/B8, 2026-11-17).

## Methods details worth stating in the paper

- The baseline differs from the unified configuration only in what the interface replaces: hadron inelastic for all hadrons and γ photonuclear, for all beams (A1, B1). Both arms share:
  - NRESP71;
  - the PR #119 capture fix;
  - RadioactiveDecay with decay-type prompt scoring;
  - the 0.1 mm production cut;
  - EM, hadron elastic and NeutronHP;
  - the binary.
- The photonuclear swap needs GammaGeneralProcess off (`UseGeneralProcess false`), a process wrapper, not physics. The baseline keeps the 11.4.2 default (on).
- The FLUKA neutron reference now carries the MAIA photonuclear cards on all materials (`PHOTONUC 1.0`; `PHOTONUC 1.0 ELECTNUC`; `PHOTONUC 1111 MUMUPAIR`, BLCKHOLE..@LASTMAT). The old reference's bare `PHOTONUC 1` reached HYDROGEN only (register G8). Evidence: `/scratch/jdervan/flukastudy/fluka_reference/scripts/run_case.sh` lines 22–25 (option `-P`) and 136–140 (card rendering).
- Statistics: Geant4 10 seeds per point (W 1000 MeV 20); FLUKA 10 cycles (W 1000 MeV 20) and BPE 20 cycles.

## Caveats and unverified assumptions

- The W BIB-weighted exiting-neutron and photon values are statistics-limited, through the W 1 MeV point (A6). Seed outliers there moved the unified value by 0.027 (n) and 0.053 (γ) between equivalent arms. D10's footnote numbers become W 1 MeV exiting n 0.9933 ± 0.0438, γ 1.1204 ± 0.2138 (`compare_baseline.txt` lines 168, 192).
- FLUKA side: 9 of 74 pairs beyond 2σ (A5), more than independent statistics predict. FLUKA cycle errors may be slightly underestimated, or the W photon shift is real physics ([I], A5).
- EM figures: another session added the `--mats` option to `paper_figures_em.py` (one-material layouts `_W`, `_BPE`). On 2026-11-17 this session fixed the depth-profile layout (no "0" label on the BPE energy axis, which sat on the ratio panel's label; tighter legend gap for one-material figures), committed the file with the `--mats` change, and regenerated all 18 variants (3 figures × {both, W, BPE} × {plain, `_native`}). `em_summary.csv` and `em_summary_native.csv` came out byte-identical to the earlier ones: the EM data (`photonuc`, `pnfluka_v114p`, `photonuc_v114p`, `photonuc_v114b`) are untouched by the arm switch.
- `phase0/results/paper/bib_folded.{pdf,png}` were stale (2026-10-28, manifest flag F). Regenerated 2026-11-17 at the user's request; `paper_figures.py` now draws the figure in both modes. The paper uses the table `bib_folded.csv`.
- Registers not updated by this session (paper sessions do that): see "Open questions".

## Open questions

- **Register rows to update** (for the paper session):
  - M6 and K1/D2 wording: the interface replaces γ photonuclear for neutron beams too;
  - M12: baseline arm (`v114b`);
  - C6, C8, C9 of the claim check (configuration, reference, PHOTONUC);
  - G8: now history; the mismatch it sized no longer exists;
  - N1–N3, N5, N7: neutron-beam numbers from the new pair, `compare_baseline.txt` section C;
  - B2, B3: BIB values (A6, B8);
  - P15 superseded (a native photon grid now exists);
  - P16: baseline EM drafts;
  - the D10 footnote numbers;
  - every pointer to `phase0/results/v114p/compare_v114u.txt` for neutron-beam ratios should become `phase0/results/v114b/compare_baseline.txt` section C (unified column) or `phase0/results/v114f/compare_pnfluka.txt` section C.
- S13 rerun at the user's request (2026-11-17): `paper/derived/make_s13_bpe_switch.py` defaults to `flukapn_ref` / `fluka_pn` and adds step S3 (+ FLUKA photonuclear, `v114f`) = unified configuration; S2 → S3 within statistics (`paper/derived/s13_settings_steps.md`). Register S13 needs the new values. `recover_g7_g8.py` still reads `v114p`: G8 sizes the photonuclear share in the Geant4-photonuclear arm, which is what it should measure, so it is not rerun.
- Resolved 2026-11-17 (user): the W photon shift in FLUKA (A5) gets one brief methods sentence (the PHOTONUC material-range note), no mechanism, no test (`paper/DECISIONS.md` D16).

## Claim check
- C1: not-my-area — versions unchanged; the binary md5 prefix 14f3acd99cf4 re-checked 2026-11-17.
- C2: not-my-area.
- C3: contradict — since 2026-11-16 (A1) the interface also replaces γ photonuclear for neutron beams. Correct statement: "hadron inelastic (all hadrons) and γ photonuclear, for every beam; hadron elastic, NeutronHP < 20 MeV, EM and e± electronuclear stay Geant4". Evidence: `phase0/make_jobs.py` `allhad_c0h0_v114f`; `run_g4_job.sh` `pnfluka` check.
- C4: not-my-area.
- C5: not-my-area.
- C6: contradict — the unified neutron-beam config is now `allhad_c0h0_v114f` = C6's list plus `G4FLUKA_PHOTONUC=fluka` (γ photonuclear from the interface, GammaGeneralProcess off). Evidence: A2.
- C7: confirm — all arms in this session use the `*Prompt_*.csv` scorers.
- C8: contradict — the neutron-beam reference is now `flukapn_ref` / `fluka_pn` (OSPool 43097601); `wave2+wave2_ext` / `fluka_none` is superseded and agrees within statistics. Evidence: A2, A5.
- C9: contradict — true of the old reference only. `flukapn_ref` has PHOTONUC in all materials. Evidence: A2.
- C10: not-my-area.
- C11: confirm — 0.1–1000 MeV grid used throughout.
- C12: contradict (values updated, not physics) — the new pair gives exiting n W 1.0704, 1.0389, 1.0228, 1.0122, 1.0132 (50–1000 MeV); BPE 0.9854–1.0163 (1–1000 MeV); track length W 0.9975–1.0078, BPE 0.9862–1.0011. Evidence: `phase0/results/v114b/compare_baseline.txt` unified column, lines 167–218.
- C13: contradict (values updated) — energy deposited W 1.0011, 0.9728, 1.0068, 0.9828, 0.9820, 0.9855, 0.9899, 0.9918; BPE 0.9986, 1.0002, 0.9982, 0.9628, 1.0095, 0.9913, 1.0078, 0.9867. Evidence: same file, lines 183–190, 219–226.
- C14–C24: not-my-area.
- C25: contradict (values updated) — W 1.027 ± 0.007 / 1.004 / 0.986 / 0.977 ± 0.030; BPE 0.998 ± 0.001 / 0.997 / 0.992 ± 0.002 / 1.006 ± 0.005. Evidence: `phase0/results/paper/bib_folded.csv`; caveat A6.
- C26: contradict — the Geant4 arm is now the baseline (B1): W neutrons 1.138, energy deposited 0.984; BPE energy deposited 0.888, photons 2.383. Evidence: `phase0/results/paper/bib_folded_native.csv`.
- C27–C30: not-my-area.
- C31: confirm — `pnfluka_v114p` is unchanged and is the same physics as `allhad_c0h0_v114f` for photon beams.
- C32–C36: not-my-area.
- C37: confirm — the baseline is a control; no native-vs-FLUKA investigation was done.
- C38: not-my-area.
