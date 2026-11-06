# paper-split-recipe — findings handoff
Date range / commits: 2026-10-28 → 2026-10-30 (physics work); 2026-11-05 (paper scaffolding only, no conclusions changed). Dated 2026-10-30, the last physics work. Session `05d10f7e`. Commits: `b5ce7d3`, `246648a`, `774bcb1`, `e2a2d88`, `26e664c`, `cb5a15b`, `cbaf524`, `c4fe8ec` (plus `ebf41d3`, which committed the EM-shower session's leftovers unchanged). Paths are relative to `g4fluka/`.

## Claims

**Paper structure and figures**
- Claim: a self-contained first paper can stand on slab results alone (Geant4 + interface vs FLUKA, slabs, neutron and photon beams, BIB folding). The nozzle hybrid and Celeritas would go to a second paper. Exploration only: the user has not confirmed the split, and `phase0/PAPER_FRAMING.md` (one paper) was deliberately left unedited.
  Evidence: `phase0/PAPER_SPLIT_ROADMAP.md` §1 (commit `b5ce7d3`)
  Status: open (user decision U1)
- Claim: CPU timing belongs to paper 2, because it informs the Celeritas study (user decision, 2026-10-28).
  Evidence: `phase0/PAPER_SPLIT_ROADMAP.md` §3a row B4
  Status: settled
- Claim: paper figures compare FLUKA vs the unified configuration only, with Geant4 default optional (`--native`). Fixed styles: FLUKA black, open diamond, dashed; unified `#2a78d6`, circle, solid; default `#eb6834`, square, dotted. No titles in figures; off-scale points drawn as labelled arrows; spectrum ratio bins with >25% relative error masked; PDF + PNG.
  Evidence: `phase0/paper_figures.py` (STYLE, MAX_REL_ERR, `clip_errorbar`); outputs `phase0/results/paper/ratios_vs_energy[_native].{pdf,png}`, `spectra_{neutron,photon,proton}[_native].{pdf,png}`
  Status: settled
- Claim: the BIB-folded summary is a table, not a figure. The user found the folded figure overloaded: W and BPE, counts and energy, count- and energy-weighting in one plot.
  Evidence: `phase0/paper_figures.py` `bib_folded()` → `phase0/results/paper/bib_folded.csv`, `bib_folded_native.csv` (commit `e2a2d88`)
  Status: settled. The earlier figure `phase0/results/paper/bib_folded.{pdf,png}` is superseded (2026-10-29); the files are stale and should not be used.

**Statistics and the default arm**
- Claim: the unified arm was raised to 10 seeds per point by pooling `v114u` with `v114u_ext` (5 more seeds; seeds hash the campaign name, so they are new).
  Evidence: `phase0/make_jobs.py` CAMPAIGNS["v114u_ext"]; OSPool cluster 42829326, 85/85 jobs
  Status: superseded (by `v114p`, 2026-10-30, which has 10 seeds in one campaign)
- Claim: the Geant4-default arm was rerun with prompt scorers (stock FTFP_BERT_HP on the unified binary, 10 seeds per point; W 1000 MeV 20 × 50k events). Prompt-only, default-Geant4 W energy deposited is 0.95–0.99 (≈1.00 with decay included).
  Evidence: campaign `v114n`, config `native_v114u`; OSPool cluster 42829327, 170/170; `phase0/PAPER_SPLIT_ROADMAP.md` B1
  Status: settled. The "0.95–0.99" range is as written in the roadmap; I did not recheck it against a results file here.
- Claim: Geant4 default, BIB_v9 energy-weighted (prompt):
  - W: neutrons 1.129 ± 0.008, track length 1.040, energy deposited 0.966, photons 1.085 ± 0.031;
  - BPE: neutrons 1.018, track length 1.003, energy deposited 0.887, photons 2.475 ± 0.021.
  Evidence: `phase0/results/paper/bib_folded_native.csv`
  Status: settled

**Capture-isotope defect (Geant4 11.4.2)**
- Claim: in stock FTFP_BERT_HP 11.4.2, `G4NeutronHPCaptureData::GetIsoCrossSection` returns the element value for every isotope. So `G4CrossSectionDataStore::SampleZandA` picks the capturing isotope by abundance alone, and `G4NeutronRadCaptureHP` builds the final state on it. Thermal shares from the standalone reproducer:
  - W ¹⁸³W sampled 0.143 vs abund × σ 0.078; ¹⁸⁶W 0.283 vs 0.624;
  - Gd ¹⁵⁷Gd 0.157 vs 0.825;
  - Cd ¹¹³Cd 0.123 vs 0.999.
  Evidence: `phase0/CAPTURE_ISOTOPE_BUG.md` (code path at tag v11.4.2); `phase0/capsel/capsel.cc`, `phase0/capsel/capsel_G4_{W,Gd,Cd}.txt` (commit `774bcb1`)
  Status: settled. Independently verified by session `4f256741`; already reported upstream as Bugzilla #2782.
- Claim: the pre-11.4 capture model was not affected because it re-selects the isotope itself. `G4NeutronHPCapture::ApplyYourself` calls `G4ParticleHPChannel::ApplyYourself` with `isoNumber = -1`, which samples from its own isotope-wise data and overwrites the target nucleus.
  Evidence: `phase0/CAPTURE_ISOTOPE_BUG.md`, "Why the older model was not affected"; `capsel` column `ParticleHPCaptureData` (also the element value for every isotope)
  Status: settled
- Claim (dead end): the old data set `G4ParticleHPCaptureData` was isotope-aware, and that is why 11.2 was unaffected.
  Evidence: `capsel` output shows it also returns the element value for every isotope (`phase0/capsel/capsel_G4_W.txt`)
  Status: superseded (by the model re-selection explanation above, 2026-10-29)

**The capture fix used in the paper**
- Claim: the paper uses the upstream fix itself: the version of `G4NeutronHPCaptureData` patched by public PR Geant4/geant4#119, renamed to `NeutronHPCaptureDataPR119` and switched on with `G4FLUKA_CAPXS=pr119`.
  - The PR applies to the master-branch file; master and v11.4.2 differ only in formatting (token comparison).
  - One functional edit: `MakePhysicsVector` is passed `static_cast<G4NeutronHPCaptureData*>(nullptr)` as its type tag; `G4ParticleHPElementData::GetData` ignores the pointer.
  - Registered last on nCapture, so it replaces the stock data set at every energy (`G4CrossSectionDataStore` consults only its last data set).
  Evidence: `src/NeutronHPCaptureDataPR119.cc`, `include/NeutronHPCaptureDataPR119.hh`, `g4fluka.cc` class `CaptureIsoXS` (commit `cb5a15b`); config `allhad_c0h0_v114p`; binary `phase0/binaries/g4fluka114u`, staged as `g4fluka114u_14f3acd99cf4`
  Status: settled
- Claim: the copied class reproduces the PR's own Gd numbers at thermal energy (¹⁵⁷Gd 0.8169, ¹⁵⁵Gd 0.1830), and the sampled isotope follows the class's own isotope cross sections at 0.0253 eV–100 keV.
  Evidence: `phase0/capsel/capsel_pr119_G4_{Gd,W,Cd}.txt` (`capsel <mat> 100000 pr119`, built with `phase0/capsel/build.sh pr119`)
  Status: settled
- Claim: in the resonance region the PR's Doppler-broadened isotope weights differ from 0 K / `G4NeutronHPCaptureXS` weights at single energies. At 1 keV, W ¹⁸³W abund × store is 0.4876 (sampled 0.5188) vs abund × HPCaptureXS 0.3928; Cd ¹¹³Cd 0.5956 vs 0.2175. In the slab this averages out (next claim).
  Evidence: `phase0/capsel/capsel_pr119_G4_W.txt`, `capsel_pr119_G4_Cd.txt`, E = 1000 eV rows
  Status: settled
- Claim: W 0.1 MeV capture tally with the PR #119 copy:
  - ¹⁸³W share 0.240 (`CaptureIsoSelectXS` 0.237, stock 0.142, FLUKA 0.235);
  - 6.215 MeV per capture (`CaptureIsoSelectXS` 6.210, stock 6.033, FLUKA 6.279);
  - energy deposited <1 h / FLUKA 0.9980 (`CaptureIsoSelectXS` 0.9985).
  Evidence: `phase0/run_wdecay.sh g4 pr119 0.1 100000 1-5`; `phase0/analyze_wdecay.py` (arm "G4 PR #119"); `phase0/results/wdecay/g4/W_0.1MeV_pr119_s0*`
  Status: settled
- Claim: the full grids rerun with the PR #119 copy agree with the `CaptureIsoSelectXS` grids.
  - Neutron beams (`v114p` vs `v114u` + `v114u_ext`): 74 point × observable pairs, |pull| > 2: 0; largest W 200 MeV Edep_total 1.76.
  - γ/e⁻ beams (`photonuc_v114p` vs `photonuc_v114u`): 149 pairs, none beyond 2σ, largest 1.5.
  Evidence: `phase0/compare_capfix.py` → `phase0/results/v114p/compare_v114u.txt`; `phase0/analyze_emshower.py --campaign=photonuc_v114p [--ctx]` → `phase0/results/photonuc_v114p/analysis/{slab,pn_source}.csv`, `emshower.txt`; OSPool clusters 42907196 (170/170), 42907197 (120/120)
  Status: settled
- Claim: our own fix `CaptureIsoSelectXS` (stock element rate, isotope chosen by abundance × 0 K `G4NeutronHPCaptureXS`) was the recipe's capture fix.
  Evidence: `src/CaptureIsoSelectXS.cc`, `G4FLUKA_CAPXS=hp`; config `allhad_c0h0_v114u`
  Status: superseded. The user decided on 2026-10-29 to keep it and disclose it; on 2026-10-30 they replaced it with the PR #119 copy so that the paper's results match later Geant4 releases. It is kept for history only.

**Unified neutron grid (paper numbers, `v114p` vs FLUKA `wave2 fluka_none`)**
- Claim: ratios to FLUKA per point are as listed in `phase0/results/v114p/compare_v114u.txt`, "PR #119" column. Exiting neutrons:
  - W: 1.0455, 1.1786, 0.9902, 1.0706, 1.0374, 1.0211, 1.0119, 1.0096 at 0.1–1000 MeV;
  - BPE: 1.1064, 0.9952, 1.0034, 0.9989, 1.0012, 1.0022, 1.0133, 1.0041.
  Energy deposited:
  - W: 1.0007, 0.9742, 1.0062, 0.9821, 0.9823, 0.9848, 0.9895, 0.9918;
  - BPE: 1.0006, 0.9993, 0.9984, 0.9581, 1.0204, 0.9885, 1.0005, 0.9865.
  Evidence: `phase0/results/v114p/compare_v114u.txt`; figure `phase0/results/paper/ratios_vs_energy.{pdf,png}` (`phase0/paper_figures.py`, UNIFIED = `v114p`)
  Status: settled
- Claim: BIB_v9 energy-weighted, unified (`v114p`):
  - W: neutrons 1.049 ± 0.013, track length 1.005, energy deposited 0.986, photons 1.039 ± 0.049;
  - BPE: 1.001 ± 0.002, 0.997, 0.992 ± 0.002, 1.004 ± 0.008.
  The W neutron and photon values lean on the W 1 MeV point (exiting n 1.1786 ± 0.1011, photons 1.5388 ± 0.4054).
  Evidence: `phase0/results/paper/bib_folded.csv`; `phase0/results/v114p/compare_v114u.txt` (W 1 MeV rows)
  Status: settled (numbers); open (how to present the 1 MeV sensitivity)
- Claim: BIB energy-weighted with the earlier unified arm: W neutrons 1.035, photons 1.016; track length 1.006; energy deposited 0.987.
  Evidence: `phase0/results/v114p/compare_v114u.txt`, "BIB energy-weighted" block, `CaptureIsoSelectXS` column
  Status: superseded (by `v114p`, 2026-10-30; the shift is statistical, see the grid comparison above)

**Zero-physics-code path: the interface's shipped example list**
- Claim: `G4_HP_CernFLUKAHadronInelastic_PhysicsList` as shipped with 11.4.2, with its two flag constants set off, plus NRESP71, gives W energy deposited / FLUKA 0.779 / 0.890 / 0.892 at 0.1 / 10 / 200 MeV. Cause: its older capture model, `G4ParticleHPCapture`.
  Evidence: `build_shipped.sh` (generates `build_shipped/gen/ShippedFlukaList.{hh,cc}` by sed), `G4FLUKA_PHYSLIST=interface_shipped`; `phase0/run_shipped_local.sh`; `phase0/analyze_shipped.py` → `phase0/results/shipped_test/analysis.txt` (commit `e2a2d88`)
  Status: settled
- Claim: adding `/process/had/particle_hp/use_photo_evaporation true` gives W energy deposited 0.999 ± 0.003 / 1.007 ± 0.001 at 0.1 / 10 MeV, with no capture fix and no physics code of ours. BPE and neutron observables match unified within errors.
  Evidence: `phase0/results/shipped_test/analysis.txt` (rows "shipped + PE"; `SHIPPED_PE=1 run_shipped_local.sh`)
  Status: settled. W 200 MeV with photon evaporation was not run.
- Claim (rejected alternative): use the shipped list + photon evaporation as the paper's recipe, avoiding all own code except the photonuclear swap. Rejected by the user on 2026-10-29: photon evaporation gets the energy right but not the capture cascade (2.75 vs 5.90 γ per capture on 11.2), whereas `G4NeutronRadCaptureHP` gives the right energy once the isotope is right. Kept as an independent no-code cross-check of W energy deposited.
  Evidence: `phase0/PAPER_SPLIT_ROADMAP.md` §3e "Decision"; the γ-per-capture figure is from the `photevap-tradeoff` memory note (from memory; no file checked)
  Status: superseded (as a recipe, 2026-10-29); settled (as a cross-check)

**FLUKA photonuclear through the interface (feasibility, γ only)**
- Claim: the 11.4.2 interface backend has a photon path: projectile code kproj 7, cross section from `pphcho_`, the PHOTONUC common set, final state from `eventv_`. The shipped physics constructor registers hadrons only, and e± get a zero cross section (kproj 3/4).
  Evidence: code reading of `/scratch/jdervan/flukastudy/FlukaInterface_v114` (from memory of that reading; no file:line recorded); `g4fluka.cc` class `FlukaPhotoNuclear` (commit `246648a`)
  Status: open (whether γ is a supported projectile is not confirmed with the interface authors; the code reading has no line references in any file)
- Claim: swapping gamma's photonNuclear to `G4HadronInelasticProcess` + `FLUKAInelasticScatteringXS` + `FLUKANuclearInelasticModel` works. It needs `/process/em/UseGeneralProcess false`. Feasibility set `pnfluka_test` (`CAPXS=hp`), ratios to FLUKA at W γ 15/50/200/1000 MeV:
  - interactions 1.006 / 1.054 / 1.031 / 1.012;
  - vertex neutrons 0.998 / 1.036 / 1.014 / 1.022.
  BPE γ 15/50: interactions 1.036 / 1.006, vertex neutrons 1.007 / 0.994.
  Evidence: `G4FLUKA_PHOTONUC=fluka`; `build_pnfluka.sh`; `phase0/run_pnfluka_local.sh`; `phase0/results/pnfluka_test/analysis.txt` (`analyze_emshower.py --campaign=pnfluka_test`; that file was later regenerated by session `e087cbea` with BPE 200/1000 added)
  Status: superseded (as paper numbers, by `pnfluka_v114p`, session `e087cbea`, 2026-11-04); settled (as feasibility)
- Claim (overturned): `phase0/EM_SHOWER.md`'s statement that the interface does not help with photonuclear.
  Evidence: the feasibility claim above
  Status: superseded (2026-10-28/29)

**Own code inventory (for the methods / code appendix)**
- Claim: the physics code that is ours:
  - the hadron inelastic swap wrapper (`PhysicsListFluka`, ~120 lines);
  - the photonuclear swap (`FlukaPhotoNuclear`, ~35 lines).
  Not ours:
  - the PR #119 copy (Geant4 code under the Geant4 licence).
  Scoring only, no physics:
  - prompt tagging by decay type (~100 lines).
  `CaptureIsoSelectXS` (~150 lines) is history only. Line counts are approximate (from memory; not recounted).
  Evidence: `src/PhysicsListFluka.cc`, `g4fluka.cc`, `src/NeutronHPCaptureDataPR119.cc`, `src/CaptureIsoSelectXS.cc`
  Status: settled (inventory); open (exact line counts)

## Methods details worth stating in the paper
- Capture fix: cite Bugzilla #2782 and PR #119. Say the copied class is unnecessary once the fix is released. The copy differs from the PR only in names, a provenance comment and the `MakePhysicsVector` type tag. Its isotope cross sections are Doppler-broadened at the material temperature by the same Monte Carlo integration as the element table (3% convergence tolerance, so per-call values fluctuate at that level).
- The unified arm's job script checks the log that the intended capture data set leads the nCapture list (`phase0/run_g4_job.sh`, the `capxs119` check on "NeutronHPCaptureXS_PR119:"). The NRESP71, general-process, decay and interface checks are in the same script.
- Campaigns and clusters:
  - `v114p`: 170 jobs, 10 seeds per point, W 1000 MeV 20 × 50k, OSPool 42907196;
  - `photonuc_v114p`: 120 jobs, 42907197;
  - `v114n`: 42829327;
  - `v114u_ext`: 42829326 (history).
  - Binary: `phase0/binaries/g4fluka114u`, md5 14f3acd99cf4…. The earlier unified binary is preserved as `phase0/binaries/g4fluka114u_d7132382e370`.
- Per-job CPU with the PR #119 copy was comparable to the old fix (node-to-node variation dominates); no slowdown noticed. Not measured systematically.
- `compare_capfix.py` pulls use each arm's ratio error, which includes the shared FLUKA error, so the pulls are conservative (rms 0.60).
- The shipped example list differs from our wrapper in Livermore EM, the older capture model, and 0.7 mm cuts with a 0 proton cut.

## Caveats and unverified assumptions
- Geant4's internal-master fix for #2782 is not public. That PR #119 is the same code is inferred (same reporter); confirm by a one-file diff when the next release ships. Until then write "the fix proposed in PR #119".
- The shipped list was not tested at W 200 MeV with photon evaporation, and the EM study was not repeated with its Livermore EM.
- Non-reproducible init-time heap crashes: one shipped-list run (W 10 MeV s02, "corrupted double-linked list") reran clean with the same seed. Session `e087cbea` saw a similar one in `pnfluka_v114p`.
- The BIB-weighted W neutron and photon ratios are sensitive to the noisy W 1 MeV point (they moved 1.035 → 1.049 and 1.016 → 1.039 between statistically equivalent grids).
- Whether γ is a supported projectile of the interface is unconfirmed with the authors.

## Open questions
- U1: one paper or the split?
- B2: drop exiting e± from the neutron-beam figures and quote the current agreement in one sentence (recommended), or rerun FLUKA with current scoring?
- Whether to double FLUKA's 5 cycles in the neutron reference.
- Whether any 11.2 content stays (a version-sensitivity paragraph).
- Figures still to make: depth profiles; the settings-step table (default → +NRESP71 → +capture fix → prompt); restyled mechanism figures (W capture on 11.4.2, BPE photon). Optional: angular yields (`YldNeut`, scored but never analysed); 1-MeV-neq fluence.
- Contact the interface authors about γ support.

## Claim check
- C1: confirm — `build_g4v114_fluka.sh`, `build_g4v114u.sh` (LCG_110a, 11.4.2, `FlukaInterface_v114`). Library versions in roadmap B6 not rechecked here.
- C2: not-my-area
- C3: confirm — consistent with the code wrapper (`PhysicsListFluka` swaps inelastic only), though the CHIPS >19.5 MeV detail is from `PAPER_FRAMING.md`, not my work
- C4: confirm — `phase0/results/wave1/wave1_summary.csv` rows "interface/FLUKA, flags off", BdxNeut: 1.006105789761716 (200 MeV), 0.9699918570627053 (500 MeV), located 2026-11-05
- C5: not-my-area
- C6: confirm — `phase0/make_jobs.py` G4_CONFIGS["allhad_c0h0_v114p"] = interface_allhad, coal 0, heavy 0, g4opts `g4v114,v114u,nresp71,capxs119`; binary md5 14f3acd99cf4
- C7: not-my-area
- C8: confirm — `phase0/paper_figures.py` REF = ("wave2", "fluka_none")
- C9: not-my-area
- C10: not-my-area
- C11: not-my-area
- C12: confirm — `phase0/results/v114p/compare_v114u.txt`
- C13: confirm — `phase0/results/v114p/compare_v114u.txt`
- C14: not-my-area
- C15: not-my-area
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area
- C19: confirm — `phase0/capsel/capsel_G4_W.txt`; `analyze_wdecay.py` output (stock 183W 0.142, 6.033 MeV; FLUKA 0.235, 6.279)
- C20: confirm — `phase0/results/v114p/compare_v114u.txt`; `analyze_wdecay.py` (0.240 vs 0.237)
- C21: confirm — `phase0/results/shipped_test/analysis.txt`
- C22: not-my-area (cited from the `photevap-tradeoff` memory note)
- C23: not-my-area
- C24: confirm (source located 2026-11-05) — commit `352d7a5` message
- C25: confirm — `phase0/results/paper/bib_folded.csv`; `compare_v114u.txt` (1.035 / 1.016 for `v114u`)
- C26: confirm — `phase0/results/paper/bib_folded_native.csv`
- C27: confirm for `photonuc_v114p` energy deposited — `phase0/results/photonuc_v114p/analysis/slab.csv` (W Edep_total 0.9976–0.9999, BPE 0.9831–0.9999); the current and threshold statements are not-my-area
- C28: not-my-area
- C29: not-my-area
- C30: not-my-area
- C31: confirm feasibility only (`pnfluka_test`, see Claims); the `pnfluka_v114p` numbers are session `e087cbea`'s, not-my-area
- C32: not-my-area
- C33: not-my-area
- C34: not-my-area
- C35: not-my-area
- C36: not-my-area
- C37: confirm — user instruction during this session; `phase0/PAPER_SPLIT_ROADMAP.md` §3 scope rule
- C38: confirm as listed in the roadmap §3b (R3–R5 untested in this session)
