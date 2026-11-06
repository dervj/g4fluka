# photonuclear-g4 — findings handoff

Date range / commits: 2026-10-21 → 2026-10-23 (session `6ef0b123`). Filename date is 2026-10-23, the date of the last physics analysis: the BPE 15/50 MeV attributions and the band-by-band spectra (`--spectra`, commit `9b9a704`). Nothing in this session revised its conclusions after that. Later sessions put some of them in a new context (11.4.2, the unified configuration); those cases are marked below.
- `g4fluka`: `d6a3297` (tallies + job plumbing), `ca238ab` (`--campaign` mode), `ceab59a` (re-unpack fix), `ed632f3` (11.4.2 pilot build + wrapper), `8c1585b` (`analyze_g4v114.py`), `c04a380` (binary rename fix), `434ecba` (depth-band fix), `9b9a704` (`--spectra`). Also `f26c89d`, the handoff brief that started this study (written by another session).
- `fluka_reference`: `3a52dee` (run_case.sh `-b/-P/-U/-x`, `user/photonuc` = flukapn).

Scope: Geant4 **11.2.0** (muoncollider release 2.9) vs FLUKA 4-5.2 photonuclear neutron source in the W 50 cm and BPE 10.5 cm slabs (campaign `photonuc`). Plus the stock **Geant4 11.4.2 native** version pilot (campaign `g4v114`). Per the brief, this compares the codes only; it never decides which is physically right.

## Claims

### Geant4 11.2.0 photonuclear defects (history for the paper: 11.4.2 is unaffected)

- Claim: In Geant4 11.2.0, `G4GammaGeneralProcess` never selects gamma-nuclear above 100 MeV. In the energy-zone-3 probability table, entry 14 is filled with `val = sigN/sum` where it should be `sigM/sum`. So in `PostStepDoIt` case 3, gamma-nuclear only receives the μ⁺μ⁻-pair probability (zero with gmumu off, the default), and those events are sampled as e⁺e⁻ conversion instead. Fixed in 11.2.1 ("G4GammaGeneralProcess: fixed sampling of muon pair production. Addressing problem report #2543.").
  Evidence: `https://raw.githubusercontent.com/Geant4/geant4/v11.2.0/source/physics_lists/constructors/electromagnetic/src/G4GammaGeneralProcess.cc` line 436 `val = sigN/sum;`; same path at `v11.2.1` line 436 `val = sigM/sum;`; `.../v11.2.1/ReleaseNotes/Patch.11.2-1.txt` lines 34–35. All re-read 2026-11-05.
  Status: settled

- Claim: The effect in tracking is a sharp edge. Local W runs with primaries at 90/99 MeV had photonNuclear interactions, while 101/110/150 MeV had zero with the general process on and ~100 with `/process/em/UseGeneralProcess false`; behaviour below 100 MeV was identical either way. The per-atom cross-section store is unaffected, so cross-section probes look normal; only tracking is. (from memory; no file checked: the run outputs in the session scratchpad `edge/` are gone)
  Evidence: none surviving; the root cause above is settled from source.
  Status: open

- Claim: In the BPE γ beams at ≥200 MeV, where photonuclear on primaries dominates, stock 11.2.0 has almost no photonuclear. FLUKA vs Geant4 native vs native with `UseGeneralProcess false`, gamma-nuclear interactions (events 20000000 each):
  - BPE γ 200 MeV: 14782 / 662 / 18195;
  - BPE γ 1000 MeV: 21441 / 1098 / 21009.
  Evidence: `phase0/results/photonuc_summary.csv` (columns pn_interactions, vertex_neutrons; configs FLUKA, native, native_nogp).
  Status: settled

- Claim: Geant4 G4PARTICLEXS 4.0 (used by 11.2's default `GammaNuclearXS`) has a W giant-resonance peak of 8.752710e-23 mm² (875 mb) at 15.3 MeV. Earlier releases are about half that:
  - G4PARTICLEXS 1.0: 4.050230e-23 mm² at 14.43 MeV;
  - 1.1–2.1: 3.962268e-23 mm²;
  - 3.0–3.1.1: 4.163385e-23 mm² at 14.16 MeV;
  - 4.1, 4.2, 4.3: unchanged from 4.0.
  Per isotope in 4.0: ¹⁸²W 7.903240e-23 mm² at 15.5 MeV, ¹⁸³W 8.245500e-23 at 15.5, ¹⁸⁴W 8.843970e-23 at 15.5, ¹⁸⁶W 9.969290e-23 at 15.05. Neighbours in 4.0: Ta (`inel73`) 4.158290e-23 at 13 MeV, Re (`inel75`) 3.955270e-23 at 13 MeV, ²⁰⁸Pb 6.176350e-23 at 13.5 MeV.
  Evidence: `/cvmfs/geant4.cern.ch/share/data/G4PARTICLEXS<v>/gamma/inel74`, `inel74_<A>`, `inel73`, `inel75`, `inel82_208` (maximum of column 2, re-read 2026-11-05).
  Status: settled

- Claim: These derived quantities were computed inline on 2026-10-21 from the same files, but the outputs weren't saved (from memory; no file checked):
  - the 4.0 element file `inel74` equals the abundance-weighted sum of the isotope files;
  - the W isotopes integrate (<30 MeV) to 2.87–2.96× the TRK sum rule, while other nuclei in 4.0 give 0.7–1.5×;
  - the W integral grew 2.47× from 3.1.1 to 4.0, the largest change of any Z (median 0.99);
  - against the IAEA-2019 paper's recommended SLO fits to Gurevich 1981 photoabsorption, G4 4.0 is 2.17–2.28× in integral and peaks at 15.05–15.5 MeV vs 12.2–13.3 MeV for the fits.
  Evidence: data files as above; SLO parameters from arXiv:1908.00471 TeX source lines 4869–4874 and 5161–5166 (e.g. ¹⁸⁴W 11.92 / 4.52 / 347.68 and 15.05 / 3.87 / 233.17, 1981Gur). Re-read 2026-11-05.
  Status: open (derived numbers); the input values are settled

- Claim: IAEA/PD-2019 replaced all W isotopes (180, 182, 183, 184, 186) with new CIAE evaluations, replacing 1999's CIAE/JAERI/LANL files. ENDF/B-VIII.1 kept the old ones:
  - ¹⁸⁰W, ¹⁸²W, ¹⁸³W, ¹⁸⁶W: "CNDC EVAL-DEC97 B.YU, Y,HAN, J.ZHANG";
  - ¹⁸⁴W: "LANL EVAL-APR98 M.CHADWICK,P.YOUNG".
  So the doubling enters with G4PARTICLEXS 4.0's use of IAEA 2019. Whether the factor of 2 is in the CIAE evaluation or in Geant4's processing of it was **not** resolved: the IAEA site blocks automated downloads.
  Evidence: arXiv:1908.00471 TeX, lines 4590–4594; ENDF/B-VIII.1 `gammas-version.VIII.1.tar.gz` (NNDC `endf-releases/releases/B-VIII.1/gammas/`, md5 5b5f1144f0d5e2408b41f42111b90f40), file headers. Both re-read 2026-11-05.
  Status: settled (provenance); open (evaluation vs processing)

- Claim: Upstream knows. From Geant4 11.3, `G4GammaNuclearXS::ElementCrossSection` routes Z=74 (and Z=40) to the CHIPS parameterisation at all energies, and the isotope cross section is the element value scaled by `A/aeff[Z]`. So 11.4.2's W photonuclear cross section is CHIPS. The 11.4.2 probe gives W 430.25 mb at 14 MeV and 371.36 mb at 15 MeV. The forum thread "G4GNXS photonuclear cross section for ¹⁸⁶W" (April 2026) points to Bugzilla #2609.
  Evidence: `https://raw.githubusercontent.com/Geant4/geant4/v11.4.2/source/processes/hadronic/cross_sections/src/G4GammaNuclearXS.cc` lines 145 and 202 (re-read 2026-11-05); `build_g4v114/probe.log` (`gnxsprobe`, banner "geant4-11-04-patch-02"; lines `W,14,430.25,-1` and `W,15,371.36,-1`); `https://geant4-forum.web.cern.ch/t/g4gnxs-photonuclear-cross-section-for-w/15063`. The 11.3 release-note wording "Use CHIPS parameterisation for Zr and W at all energies" is second-hand (quoted in the forum thread, not read in the release notes; no file checked).
  Status: settled (code); open (release-note wording)

- Claim: The W results follow from these two defects. Gamma-nuclear interactions / vertex neutrons per primary, as printed by `analyze_g4v114.py`:

  | W γ beam | 11.2.0 stock | 11.2.0 `nogp+pnxs` | FLUKA |
  |---|---|---|---|
  | 15 MeV | 4.942e-02 (1.97) / 4.933e-02 (1.80) | 2.242e-02 (0.90) / 2.235e-02 (0.82) | 2.504e-02 / 2.739e-02 |
  | 50 MeV | 2.613e-02 (2.60) / 4.872e-02 (3.57) | 1.043e-02 (1.04) / 1.315e-02 (0.96) | 1.007e-02 / 1.365e-02 |

  Raw counts for all W points are in `photonuc_summary.csv`, e.g. W γ 1000 MeV, 200000 events: FLUKA 56046 interactions / 75176 vertex n; native 123710 / 172927; native_nogp_pnxs 55893 / 69668. Ratios at the other points were printed on 2026-10-21 by `analyze_photonuc.py --campaign=photonuc` (stdout not saved): vertex n native 2.22–2.33 and nogp_pnxs 0.93–0.94 at W γ 200/1000 MeV and e⁻ 2/5 GeV.
  Evidence: `phase0/results/g4v114/analysis.txt` lines 74–86; `phase0/results/photonuc_summary.csv`.
  Status: settled (table, counts); open for the unsaved printed ratios (reproducible from the CSV)

- Claim: `allhad_c0h0` (the 11.2 interface on hadrons) tracks native within about 1% at every photonuclear point, as expected: the interface didn't touch photonuclear in 11.2. For example W γ 50 MeV interactions are allhad 12812 vs native 13067.
  Evidence: `phase0/results/photonuc_summary.csv`.
  Status: settled

### FLUKA reference deck

- Claim: The template's bare `PHOTONUC 1` (no WHAT(4–5)) applies only to material 3 (HYDROGEN). So photonuclear was off in the W/BPE slab in every main-study FLUKA run. `run_case.sh -P` renders the MAIA BIB-deck form instead: `PHOTONUC 1.0`, `ELECTNUC`, `MUMUPAIR 1111.0`, over BLCKHOLE..@LASTMAT.
  Evidence: `fluka_reference` commit `3a52dee` message; `fluka_reference/scripts/run_case.sh` `-P`.
  Status: settled

- Claim: The effect on neutron-beam results is negligible. At 1 GeV n on W, Geant4's photonuclear neutrons were 0.0325 per primary against 16.9 leaking neutrons per primary (~0.2%), and none were seen at 200 MeV. (from memory; no file checked: scratch `nb/` outputs are gone)
  Evidence: none surviving. It could be re-measured from any neutron-beam job's `PNVertex_*.csv`.
  Status: open

### Photonuclear tallies (methods-level claims)

- Claim: The Geant4 and FLUKA tallies are matched and counted at the vertex.
  - Geant4: `SteppingAction` records gamma/e∓-nuclear vertices. It unwraps `G4GammaGeneralProcess::GetSelectedProcess()`, so photonNuclear is identified inside the general process.
  - FLUKA: `USDRAW` ICODE 101 with JTRACK 7 (γ) or 3/4 (e∓) in `user/photonuc/mgdraw.f` + `pntally.f`.
  - Both score interactions, vertex neutrons and their KE, protons and π±, target Z, γ/e∓ track length per projectile-KE bin (40 log bins, 1 MeV–10 GeV), multiplicity, the vertex neutron spectrum (70 log bins, 1 keV–10 GeV), and leaking neutrons per face (130 log bins, 1e-14–10 GeV).
  - FLUKA's BXDRAW is called only with USERDUMP WHAT(3) ≤ 6 (7 disables it).
  Evidence: commits `d6a3297` and `3a52dee` messages; `src/SteppingAction.cc`; `fluka_reference/user/photonuc/`. JTRACK/ICODE and WHAT(3) behaviour from memory (verified empirically on 2026-10-21; no file checked).
  Status: settled (tally set); open (JTRACK/WHAT(3) empirical notes)

### BPE 15 and 50 MeV (11.2.0; resolved 2026-10-23)

- Claim: BPE γ 15 MeV (Geant4 ≈0.05× FLUKA in vertex neutrons). Boron dominates in both codes. Target-Z sums over all jobs (20000000 events each):
  - FLUKA: B 2465 interactions / 2054 n, C 224 / 221, H 3 / 3;
  - Geant4 native: B 298 / 110;
  - Geant4 nogp_pnxs: B 270 / 93.
  In the top projectile bin (12.59–15.85 MeV) the photon track lengths agree (FLUKA 1.925248e+08 cm, native 1.925535e+08 cm), with interactions 2686 vs 298. So FLUKA's boron cross section is ≈9× Geant4's there, and its neutrons per interaction are 0.83 (2054/2465) vs 0.37 (110/298).
  Evidence: raw sums of `results/photonuc/{fluka_flukapn,g4_native,g4_native_nogp_pnxs}_gamma_BPE_15MeV_s0*/out/**/{PNTarget_*,*pn_target.csv}` and `{PNVertex_*,*pn_vertex.csv}` (summed read-only on 2026-11-05; they match the per-primary values printed on 2026-10-23).
  Status: settled

- Claim: The effective boron cross section (all-Z interactions / n_B / track length, n_B = 2.646e21 cm⁻³) in the 12.59–15.85 MeV bin was 5.273 mb in FLUKA vs 0.585 mb (native) and 0.528 mb (nogp_pnxs). (from memory; printed inline on 2026-10-23, not saved). Geant4's own data file gives 5.17469e-26 mm² (0.517 mb) at 15 MeV.
  Evidence: inputs as above; `/cvmfs/geant4.cern.ch/share/data/G4PARTICLEXS4.0/gamma/inel5` (re-read 2026-11-05).
  Status: open (the mb values); the data-file value is settled

- Claim: Neither evaluated library has boron photonuclear data: no B isotope appears in the IAEA 2019 evaluation table, and ENDF/B-VIII.1 `gammas` has no `g-005_*` file. Geant4's `inel5` is an element-only file with no isotope files. In 4.0 it rises from 0.36 mb at 14 MeV to a ~13 mb peak near 23 MeV (carbon-like shape); this shape description is from memory. In G4PARTICLEXS 1.1 it was 1.32292359519e-25 mm² at 7.29 MeV, falling to 1.14304512984e-25 mm² at 20 MeV, where that file ends.
  Evidence: arXiv:1908.00471 TeX (0 B rows); the ENDF/B-VIII.1 tarball listing (re-read 2026-11-05); `/cvmfs/geant4.cern.ch/share/data/G4PARTICLEXS{1.1,4.0}/gamma/inel5`.
  Status: settled (absence, 1.1 values); open (4.0 shape description)

- Claim: In Geant4, C-13 never undergoes photonuclear below 16 MeV. The 4.0 carbon element file `inel6` has the same values as `inel6_12` (zero from 12.5 to 16 MeV; only the header threshold differs, 7.996 vs 7.5). The `inel6_13` file (4.50326e-25 mm² = 4.50 mb at 15 MeV) exists but isn't used, because the element cross section decides whether carbon interacts. FLUKA records 224 carbon interactions at 15 MeV (about 8% of its total), consistent with C-13. In 11.4.2 the isotope cross section is still the element value × A/aeff (see the 11.4.2 source above), so this persists.
  Evidence: `/cvmfs/geant4.cern.ch/share/data/G4PARTICLEXS4.0/gamma/inel6`, `inel6_12`, `inel6_13` (re-read 2026-11-05); FLUKA target sums above.
  Status: settled (data files, FLUKA counts); the "persists in 11.4.2" part is inferred from source, not run

- Claim: BPE γ 50 MeV (Geant4 ≈1.65× FLUKA in vertex neutrons; 11.2.0). Almost all interactions are on carbon at the beam energy. Top bin 39.81–50.12 MeV: track length FLUKA 1.962196e+08 cm vs native 1.962120e+08 cm; interactions 11384 vs 18850 (nogp_pnxs 18205). Target sums:
  - FLUKA: C 11384 / 7023 n, B 356 / 386;
  - native: C 18041 / 11294, B 1221 / 1247;
  - nogp_pnxs: C 17419 / 10847, B 1246 / 1279.
  Neutrons per carbon interaction: FLUKA 0.617, native 0.626.
  Evidence: raw sums of `results/photonuc/*_gamma_BPE_50MeV_s0*/out/**` target and vertex files (summed read-only on 2026-11-05).
  Status: settled

- Claim: Geant4 4.0's C-12 is the LANL 1999 evaluation: same values as ENDF/B-VIII.1 C-12 MT3, e.g. 2.60 mb at 50 MeV and 20.50 mb at 23 MeV. FLUKA's effective carbon cross section at 50 MeV was ≈1.6 mb (1.66 mb per C atom with B included). (from memory; inline comparison on 2026-10-23, not saved)
  Evidence: `/cvmfs/geant4.cern.ch/share/data/G4PARTICLEXS4.0/gamma/inel6`; ENDF/B-VIII.1 `g-006_C_012.endf` header "LANL EVAL-OCT99 M.CHADWICK,P.YOUNG" (re-read 2026-11-05; MT3 values not re-read).
  Status: open

- Claim: In the carbon giant-resonance region (photons 16–40 MeV) the codes' interaction rates agree within 10–20%. Geant4 11.2 emits far fewer neutrons per interaction there; e.g. in the 25.12–31.62 MeV bin of the BPE γ 50 MeV run, FLUKA has 111 interactions / 41 n and native 125 / 12.
  Evidence: raw vertex sums above (that bin read 2026-11-05). The 10–20% range and the n/int range quoted on 2026-10-23 (FLUKA 0.25–0.37, Geant4 0.05–0.16) are from memory.
  Status: settled (the bin quoted); open (the ranges)

### Band-by-band spectra (11.2.0; 2026-10-23)

- Claim: W, Geant4 with the cross section matched (`native_nogp_pnxs`) vs FLUKA, leaking neutrons per primary, all faces:
  - 0.1–20 MeV (the bulk): 1.01 (γ 200), 0.97 (γ 1000), 0.98 (e⁻ 2000), 0.99 (γ 50), 0.85 (γ 15);
  - 1 eV–100 keV: 0.75, 0.80, 0.78, 0.70, 0.57;
  - >20 MeV: 1.01 (γ 200), 0.81 (γ 1000), 0.94 (e⁻ 2000).
  Vertex neutrons per interaction: <1 MeV 0.82–0.84 at γ ≥200 MeV / e⁻ (0.76 at 15, 0.81 at 50); 1–3 MeV 1.09–1.18; 3–10 MeV 1.09–1.16.
  Evidence: `phase0/results/photonuc_spectra.txt` (W sections from line 162; ratios in parentheses), produced by `analyze_photonuc.py --campaign=photonuc --spectra` (commit `9b9a704`).
  Status: settled

- Claim: W multiplicity, nogp_pnxs vs FLUKA:
  - P(2n): 0.110–0.112 vs 0.143–0.147 (γ 200/1000, e⁻); 0.081 vs 0.131 at γ 50; 0.002 vs 0.094 at γ 15;
  - P(0n): 0.091–0.094 vs 0.001 (γ ≥50 MeV, e⁻), and 0.006 vs 0.000 at γ 15.
  The 0n events are photon absorptions at or below the neutron threshold. In the W γ 50 MeV run, Geant4 has 102 interactions with 0 n in the 6.31–7.94 MeV bin and 477 / 205 n in 7.94–10.0 MeV, while FLUKA has 34 / 34 and 305 / 304. FLUKA records only interactions that emit a neutron. For **11.2**, therefore, this is bookkeeping, not a difference in the neutron source.
  Evidence: `phase0/results/photonuc_spectra.txt`; raw vertex sums of `results/photonuc/{fluka_flukapn,g4_native_nogp_pnxs}_gamma_W_50MeV_s0*` (read 2026-11-05).
  Status: settled (for 11.2.0). Superseded in part for 11.4.2: there, 12.8% of 12 MeV interactions emit no neutron, which is a real de-excitation change (`phase0/EM_SHOWER.md`, 2026-10-28, not my work).

- Claim: BPE, nogp (GP fixed), vs FLUKA. At γ 200/1000 MeV:
  - vertex n per interaction: <1 MeV 1.67/1.77, 1–3 MeV 1.61/1.50, 3–10 MeV 1.53/1.44, 20–100 MeV 0.67/0.56, >100 MeV 0.71/1.37;
  - leakage: <1 eV 2.03/1.56, 1 eV–100 keV 1.75/1.25, 0.1–20 MeV 1.61/1.14, >20 MeV 0.94/1.07.
  At BPE γ 50 MeV, Geant4 makes almost no >20 MeV neutrons: vertex 20–100 MeV 0.02–0.05×, leaking >20 MeV 0.07–0.09× FLUKA.
  Evidence: `phase0/results/photonuc_spectra.txt` (BPE sections).
  Status: settled

### Geant4 11.4.2 version pilot (campaign `g4v114`, 2026-10-21)

- Claim: The pilot used stock 11.4.2 FTFP_BERT_HP, native, with a batch-only binary (LCG_110a `x86_64-el9-gcc13-opt`, OSPool EL9 image). It ran 37 jobs, OSPool cluster 42509584, all exit 0, compared against the 11.2.0 results already in hand:
  - neutron beams, 5×100k events at W 1/10/50/200 MeV and BPE 10/200 MeV, vs `wave2` native and `fluka_none`;
  - W 10 MeV photon evaporation vs `wave3` `allhad_c0h0_pe`;
  - W γ 15/50 MeV vs `photonuc`.
  Evidence: `build_g4v114.sh`; `phase0/make_jobs.py` `CAMPAIGNS["g4v114"]`; `phase0/results/g4v114/*/job.log` (cluster 42509584); provenance `binary_md5=f56ea12cafa3fdc73f096f6d304f859a`, `g4fluka_commit=c04a3803b7`.
  Status: settled

- Claim: Energy deposited in W rises in 11.4.2. 11.4.2/11.2.0 = 1.204 ±0.003 (1 MeV), 1.122 ±0.002 (10), 1.121 ±0.001 (50), 1.099 ±0.001 (200). 11.4.2/FLUKA = 0.984 ±0.002, 1.011 ±0.001, 1.009 ±0.001, 0.983 ±0.000, against 11.2.0/FLUKA 0.817, 0.901, 0.900, 0.894.
  The cause is the capture model: in 11.4, `G4HadronPHPBuilder` replaced `G4ParticleHPCapture` with `G4NeutronRadCaptureHP` (PhotonEvaporation-based), problem report #2660. The 11.4.2 job log shows `Model: nRadCaptureHP` where 11.2.0 shows `Model: NeutronHPCapture`. With photon evaporation on, 11.4.2/11.2.0 is 0.997 ±0.001 in W energy deposited at 10 MeV.
  Evidence: `phase0/results/g4v114/analysis.txt` lines 5–31 and 47–54; `phase0/results/g4v114/g4_native_v114_W_10MeV_s01/extract/g4.log` vs `phase0/results/wave2/g4_native_W_10MeV_s01/extract/g4.log` (`Process: nCapture`); `https://raw.githubusercontent.com/Geant4/geant4/v11.4.2/ReleaseNotes/ReleaseNotes.11.4.html` lines 1346–1349 (re-read 2026-11-05).
  Status: settled

- Claim: Everything else in the pilot is unchanged to about 1–2%:
  - neutron track length (W 1.003–1.012, BPE 0.999–1.002);
  - W ≥50 MeV exiting neutrons (1.008 ±0.010, 1.005 ±0.010);
  - the W 50 MeV neutron depth profile (11.4.2/11.2.0 1.000–1.017 by band);
  - BPE photons (0.998 ±0.007, 0.994 ±0.014) and BPE energy deposited (0.993 ±0.002, 1.005 ±0.011).
  W 1/10 MeV exiting neutrons (1.100 ±0.049, 1.060 ±0.041) and photons are low-statistics.
  Evidence: `phase0/results/g4v114/analysis.txt`.
  Status: settled (native arm, pilot statistics)

- Claim: For W γ, 11.4.2 stock interactions match the 11.2.0 `nogp+pnxs` emulation: 2.213e-02 (0.88) vs 2.242e-02 (0.90) at 15 MeV, and 1.060e-02 (1.05) vs 1.043e-02 (1.04) at 50 MeV. Its vertex neutrons are lower: 2.162e-02 (0.79) vs 2.235e-02 (0.82) at 15 MeV, and 1.124e-02 (0.82) vs 1.315e-02 (0.96) at 50 MeV. So the emulation reproduces 11.3+'s cross section, but not 11.4's final states.
  Evidence: `phase0/results/g4v114/analysis.txt` lines 74–86.
  Status: settled. The mechanism (11.4.2 de-excitation) was later measured by the em-shower session (`phase0/EM_SHOWER.md`).

### Superseded / dead ends

- Claim: "The W 2× could be double counting when Geant4 converts the ENDF files (summing MT3 with its partials, MT4 with MT50–91)."
  Evidence: in-session test 2026-10-21 against the ENDF/B-VIII.1 W files (from memory; no file checked). Geant4's excess grows with energy (≈1.7× at 11 MeV to ≈2.9× at 30 MeV), whereas MT4 double counting would fall off. ¹⁸⁴W (LANL) has only MT5 and is still ≈2× high.
  Status: superseded (2026-10-21) by the IAEA-2019 CIAE provenance and upstream #2609 above

- Claim: "ENDF/B-VIII.1's W photonuclear files are the IAEA-2019 ones" (assumed when the comparison started).
  Evidence: the ENDF/B-VIII.1 headers above (1997/98 evaluations) and the IAEA-2019 table (CIAE).
  Status: superseded (2026-10-21)

- Claim: "The 11.4.x builds on CVMFS are Ubuntu-only, so 11.4.2 would need a container" (said to the user 2026-10-21).
  Evidence: wrong. That was one build hash only; LCG_110a has `x86_64-el9-gcc13-opt`, which `build_g4v114.sh` uses. The EL9 image is still needed, for X11/Motif runtime libraries.
  Status: superseded (2026-10-21)

- Claim: "In 11.4 the default capture model is effectively our 11.2 photon-evaporation variant."
  Evidence: it holds for energy (W 10 MeV energy deposited/FLUKA 1.011 ±0.001 default 11.4.2 vs 1.013 ±0.001 for 11.2 pe, `g4v114/analysis.txt`). For the photon spectrum shape it was corrected 2026-10-27 by the main session (memory note `g4v114-pilot`: W 500 MeV bands 1–2/2–4/6–8 MeV = 0.89 / 1.24 / 1.3±0.4 for 11.4.2 vs 0.67 / 1.46 / 14 for 11.2 pe; from memory; no file checked).
  Status: superseded in part (by row 1 / neutron-grid-main, 2026-10-27)

- Claim: "Keep 11.2.0 for the paper and compensate with the two UI switches (`UseGeneralProcess false`, `UseGammaNuclearXS false`), citing #2543 / #2609" (my recommendation, 2026-10-21).
  Evidence: the user later decided the paper uses 11.4.2 (memory `g4v114-pilot`, 2026-10-26; from memory; no file checked). The pilot also showed the switches don't reproduce 11.4's photonuclear final states.
  Status: superseded (2026-10-26, user decision via the main session)

- Claim: The earlier "Geant4 boron cross section was flat 1.14 mb before G4PARTICLEXS 3.x".
  Evidence: re-read 2026-11-05, `G4PARTICLEXS1.1/gamma/inel5` falls 1.32292359519e-25 → 1.14304512984e-25 mm² over 7.29–20 MeV (see above).
  Status: superseded (corrected 2026-11-05 in this note)

- Claim: "Six W e⁻ 5 GeV jobs have no photonuclear output" (first full-campaign analysis, 2026-10-21).
  Evidence: a stale unpack of failed first attempts; fixed in `ceab59a`. The final CSV has 100000 events for every W e⁻ 5 GeV config.
  Status: superseded (2026-10-21)

## Methods details worth stating in the paper

- **Geant4 11.2.0** (muoncollider release 2.9; `G4PARTICLEXS4.0`) FTFP_BERT_HP. The EM log shows "Use general process 1". Photonuclear models: GammaNPreco up to 200 MeV, Bertini 199 MeV–6 GeV, FTF above 3 GeV; cross section `GammaNuclearXS`.
  - Variants are pre-init UI commands, checked from each job's log by `phase0/run_g4_job.sh`:
    - `/process/em/UseGeneralProcess false` (`nogp`);
    - `/physics_lists/em/UseGammaNuclearXS false` (`pnxs`, i.e. `G4PhotoNuclearCrossSection`/CHIPS).
  - gmumu is off by default in Geant4; FLUKA has MUMUPAIR on (negligible).
- **FLUKA 4-5.2**, plain DEFAULTS PRECISIO, plus the MAIA photonuclear cards (`run_case.sh -P`) and the `flukapn` executable (md5 3258e691ad9a3750498319b84844cea5, staged `flukapn_3258e691ad9a`; `fluka_reference` commit `3a52dee`), 5 cycles per job.
  - This `photonuc` `flukapn` run is the paper's FLUKA photon reference (per `paper/CLAUDE.md`).
  - Its USRBDX tallies are fluence (WHAT(1)=99); e∓ current needed separate reruns (EM_SHOWER_HANDOFF, not my work).
- **Grid** (`phase0/make_jobs.py` `PN_GRID`, campaign `photonuc`; G4 configs `native`, `native_nogp`, `native_nogp_pnxs`, `allhad_c0h0`). Each entry gives G4 jobs × events, then FLUKA jobs × primaries per cycle:
  - W γ 15/50: 1×500000, 1×100000;
  - W γ 200: 2×250000, 2×50000;
  - W γ 1000: 4×50000, 4×10000;
  - W e⁻ 2000: 10×20000, 10×4000;
  - W e⁻ 5000: 10×10000, 10×2000;
  - BPE γ (all): 4×5000000, 4×1000000;
  - BPE e⁻: 4×2500000, 4×500000.
  - 260 jobs, all exit 0: OSPool clusters 42508204 (G4 interface), 42508205 (G4 native), 42508206 (FLUKA).
  - G4 binary md5 5f7332869b677be440dd476d09d35fff (`g4fluka_commit=ca238ab27c` in provenance).
- **BPE composition** (`src/DetectorConstruction.cc`): 0.95 g/cm³; mass fractions B 0.050, polyethylene 0.856, H 0.094 (matches the FLUKA COMPOUND).
- **Effective cross section** = interactions / (n_atoms × photon track length) per projectile-energy bin. The codes' track lengths agree to 0.03% in the BPE top bins, so interaction ratios there are cross-section ratios.
- **Analysis tools:**
  - `phase0/analyze_photonuc.py`: dir mode `label=dir`; `--campaign=<name> [--csv=]`; `--campaign=<name> --spectra`.
  - `phase0/analyze_g4v114.py` (the pilot, reusing `analyze_wave2.py` collectors).
  - `probe/gnxsprobe.cc`: per-atom photonuclear cross section from the store and from the process.
- **11.4.2 batch build** (`build_g4v114.sh`): LCG's Geant4Config.cmake needs X11/Motif development files, so the binary is linked with `geant4-config --libs-without-gui` minus `G4interfaces` (the only library needing `libXm`), with `-DG4FLUKA_BATCH`. It runs in the `osgvo-el9` image (X11/GL runtime libraries). Every G4 job checks the "Geant4 version Name:" banner (`run_g4_job.sh`).

## Caveats and unverified assumptions

- **11.2.0 results are history.** The photonuclear numbers here (W 1.8–3.6×, BPE 0.05/1.65×, the spectra) are Geant4 11.2.0. The paper's photon arm is 11.4.2 with FLUKA photonuclear through the interface (`pnfluka_v114p`, not my work). The BPE 15/50 MeV attributions (boron cross section and n/int, missing C-13, carbon at 50 MeV) describe the 11.2.0 comparison. In 11.4.2, BPE γ 50 MeV neutrons are 0.14 of FLUKA because of the ¹²C → 3α change (`phase0/EM_SHOWER.md`). The cross-section part should carry over (same data files), but I did not run it.
- **Unverified cause of the W doubling.** Whether it lies in the CIAE evaluation or in Geant4's processing was not checked: the IAEA files are behind a Cloudflare wall. Needed: one W file downloaded from `www-nds.iaea.org/photonuclear` by hand.
- **Correctness not judged.** No comparison with measured data (EXFOR) was made for boron or carbon. That FLUKA's carbon at 50 MeV is below the LANL evaluation is a code-to-code observation only.
- **Lost outputs.** The scratch outputs behind several numbers are gone (GP edge test, 1 GeV n impact check, inline cross-section derivations). They are marked open above.
- **Lost binaries.** The staged binaries `g4fluka_5f7332869b67` and `g4fluka114_f56ea12cafa3` are no longer in the OSDF area (only `flukapn_3258e691ad9a` remains, checked 2026-11-05). The local `phase0/binaries/g4fluka` still has md5 prefix 5f7332869b67. The 11.4.2 pilot binary would have to be rebuilt from commit `c04a380` with `build_g4v114.sh`.
- **Pilot statistics.** The pilot was 5 seeds × 100k events per neutron point and one 500k-event job per W γ point, so the γ-point ratios carry no seed-to-seed error.
- **Failed first submission.** The first pilot submission (cluster 42509582) failed on the binary rename (`g4fluka114_*` vs `g4fluka_*`); it was removed and resubmitted as 42509584 after the fix (`c04a380`).

## Open questions

- Is the W giant-resonance doubling in IAEA/PD-2019's CIAE W evaluations themselves, or in G4PARTICLEXS 4.0's processing? Needed: the IAEA ENDF file, fetched manually.
- Does the 11.3 release note read as quoted ("Use CHIPS parameterisation for Zr and W at all energies")? Needed: read `ReleaseNotes.11.3.html` for problem report #2609.
- Is the C-13 omission (element file pure C-12) still present in 11.4.2 in tracking, as the source suggests? Needed: one 11.4.2 BPE γ 15 MeV target-Z breakdown. It may already exist in `photonuc_v114u` or `pnfluka_v114p` (not checked).
- Should the paper mention the 11.2 photonuclear history at all (appendix "11.2 version sensitivity": the user's call per `paper/CLAUDE.md`)?

## Claim check

- C1: confirm (partial). The pilot's 11.4.2 is LCG_110a (`build_g4v114.sh`; banner "geant4-11-04-patch-02" in `build_g4v114/probe.log`). FLUKA is 4-5.2 with DEFAULTS PRECISIO (`photonuc` provenance `fluka_version=4-5.2`; that deck adds the MAIA PHOTONUC cards). The interface version (FlukaCern-V11-03-04) is not my area.
- C2: not-my-area
- C3: not-my-area
- C4: not-my-area
- C5: not-my-area
- C6: not-my-area
- C7: not-my-area
- C8: not-my-area. The pilot did use `wave2` `fluka_none` as its FLUKA neutron reference (`analyze_g4v114.py`).
- C9: confirm. `fluka_reference` commit `3a52dee` message: bare `PHOTONUC 1` → material 3 (HYDROGEN) only. "Negligible for neutron beams" rests on my 1 GeV n on W check (0.0325 vs 16.9 per primary), from memory, outputs lost.
- C10: not-my-area
- C11: not-my-area
- C12: not-my-area
- C13: not-my-area
- C14: not-my-area
- C15: not-my-area
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area. The pilot only shows that 11.4.2's capture model is `nRadCaptureHP`, from the `g4v114` g4.log.
- C19: not-my-area. Consistent: the 11.4 release notes (lines 1346–1349) confirm the switch from `G4ParticleHPCapture` to `G4NeutronRadCaptureHP` (#2660).
- C20: not-my-area
- C21: not-my-area
- C22: not-my-area. The pilot used wave3's W 10 MeV energy deposited (11.2.0 pe / FLUKA 1.013 ±0.001), not its γ per capture.
- C23: not-my-area
- C24: not-my-area
- C25: not-my-area
- C26: not-my-area
- C27: not-my-area
- C28: confirm (consistent, different arm). Stock 11.4.2 native gives W γ interactions 0.88 / 1.05 and vertex n 0.79 / 0.82 at 15 / 50 MeV (`phase0/results/g4v114/analysis.txt` lines 76, 83). The 11.2 "0.9% no-neutron at 12 MeV" is not my measurement. My 11.2 W data show no-neutron interactions concentrated below 10 MeV (6.31–7.94 MeV bin: 102 interactions, 0 n).
- C29: not-my-area (11.4.2). Related 11.2.0 observation: Geant4 n/int in the carbon giant resonance was already low (BPE γ 50 MeV, 25.12–31.62 MeV bin: 12 n / 125 interactions vs FLUKA 41 / 111).
- C30: confirm, with precision:
  - The GP defect is fixed from 11.2.1 (#2543; `v11.2.0` vs `v11.2.1` `G4GammaGeneralProcess.cc` line 436).
  - The W cross-section doubling is in the data from G4PARTICLEXS 4.0 through 4.3 (peak 8.752710e-23 mm² at 15.3 MeV). It is bypassed in code from 11.3, where Z=74 goes to CHIPS (`G4GammaNuclearXS.cc` v11.4.2 line 145; #2609). So "11.4.2 fixes both" holds; the 4.x data file itself is unchanged.
  - "~2× FLUKA's" holds: FLUKA effective ≈435 mb is from memory; the interaction ratios 1.97 / 2.60 at W γ 15 / 50 MeV are in `g4v114/analysis.txt`.
- C31: not-my-area
- C32: not-my-area
- C33: not-my-area
- C34: not-my-area
- C35: not-my-area
- C36: not-my-area
- C37: not-my-area. This study's brief likewise compared the codes without deciding which is correct.
- C38: not-my-area
