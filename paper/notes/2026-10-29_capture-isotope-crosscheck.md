# capture-isotope-crosscheck — findings handoff
Date range / commits: 2026-10-29 only. Session `4f256741`, which was asked to cross-check `phase0/CAPTURE_ISOTOPE_BUG.md` independently.
- All runs, source reading and the upstream status check were done on 2026-10-29.
- The 2026-10-30 transcript entries are a background-task notification only, and the 2026-11-05 entries are this handoff. Neither involved physics work, and the conclusions have not changed since 2026-10-29. The filename therefore uses **2026-10-29**, not the 2026-10-30 that `_manifest.md` row 7 expects.
- This session made **no `g4fluka` commits.** Its result was carried into the repository by session `05d10f7e` (paper-split-recipe):
  - `26e664c` (2026-10-29): "cite Bugzilla #2782 / PR #119";
  - the status line of `phase0/CAPTURE_ISOTOPE_BUG.md`, updated in `c4fe8ec` (2026-10-30).

## Claims

- Claim: **The defect is real at the code level, as `CAPTURE_ISOTOPE_BUG.md` describes.** In Geant4 tag `v11.4.2`, the capture data set returns the element cross section for every isotope, so the store samples the capture target isotope by natural abundance only.
  - `G4NeutronHPCaptureData` overrides `IsIsoApplicable` to return `true`.
  - It does not override `IsElementApplicable`, so the base-class `false` applies.
  - Its `GetIsoCrossSection` ignores Z, A and the isotope, and returns the element cross section.
  - `G4CrossSectionDataStore::SampleZandA` therefore takes the isotope-wise branch, with weights `abundVector[j] * GetIsoCrossSection(...)`, which reduce to the abundance.
  - `G4HadronicProcess` passes the sampled nucleus to `G4NeutronRadCaptureHP`, which reads A and Z from it.

  Evidence: `git show v11.4.2:<path>` on a blobless clone of github.com/Geant4/geant4. Locations:
  - `source/physics_lists/builders/src/G4NeutronPHPBuilder.cc:79-84` (`new G4NeutronRadCaptureHP`, `new G4NeutronHPCaptureData`);
  - `source/processes/hadronic/models/particle_hp/src/G4NeutronHPCaptureData.cc:82-88, 90-106`;
  - `source/processes/hadronic/cross_sections/src/G4VCrossSectionDataSet.cc:62-68`;
  - `source/processes/hadronic/cross_sections/src/G4CrossSectionDataStore.cc:215-266`, and its helper `GetIsoCrossSection` at `:128-160`;
  - `source/processes/hadronic/management/src/G4HadronicProcess.cc:340-341`;
  - `source/processes/hadronic/models/particle_hp/src/G4NeutronRadCaptureHP.cc:115-116` (A, Z) and `:138` (`++A`).

  One line number in the write-up is off: it cites `:137` for the compound nucleus, but `++A` is at `:138` (`:137` is `M = lab4mom.mag()`). This is cosmetic.

  Status: settled

- Claim: **The pre-11.4 capture model re-selects the isotope itself, by abundance × per-isotope σ, so the store's abundance-only choice was discarded.**
  - `G4ParticleHPCapture` is an alias of `G4NeutronHPCapture`.
  - `G4NeutronHPCapture::ApplyYourself` calls `G4ParticleHPChannel::ApplyYourself` with `isoNumber = -1`.
  - With that argument, the channel samples the isotope from `theIsotopeWiseData`, which was scaled by abundance at initialisation (`theBuffer->Times(abundance / 100.)`).
  - `G4NeutronHPCapture` then overwrites the target nucleus with that isotope.

  Evidence (tag `v11.4.2`, under `source/processes/hadronic/models/particle_hp/`):
  - `include/G4ParticleHPCapture.hh:30`;
  - `src/G4NeutronHPCapture.cc:64-120`;
  - `include/G4ParticleHPChannel.hh:103-105`;
  - `src/G4ParticleHPChannel.cc:136-138, 166, 244-289`.

  Status: settled

- Claim: **The switch to the affected capture model came in 11.4.0, as part of fixing problem report #2660.**
  - `G4NeutronPHPBuilder` uses `G4ParticleHPCapture` + `G4ParticleHPCaptureData` at v11.2.0, v11.2.2, v11.3.0 and v11.3.2.
  - It uses `G4NeutronRadCaptureHP` + `G4NeutronHPCaptureData` at v11.4.0, v11.4.1, v11.4.2, v11.4.3 and master.
  - The builders History entry "2025-06-16 Vladimir Ivanchenko (phys-builders-V11-03-00)" reads: "G4ParticleHPCapture and G4ParticleHPCaptureData are substituted by G4NeutronRadCaptureHP and G4NeutronHPCaptureData … the second is only change of the name, the data are the same. Fixed problem report #2660."

  Evidence: `git show <tag>:source/physics_lists/builders/src/G4NeutronPHPBuilder.cc` for each tag; `git show master:source/physics_lists/builders/History`.

  Status: settled

- Claim: **The `capsel` reproducer reproduces, rebuilt independently.** I rebuilt the user's `phase0/capsel/capsel.cc` against Geant4 11.4.2 (LCG_110a) and reran it with `G4_Gd 50000`. At 0.0253 eV, ¹⁵⁷Gd: abundance 0.1565, sampled 0.1579, abund × σ 0.8249.

  Evidence: the output was written to `/tmp/claude-14557/-scratch-jdervan-flukastudy/4f256741-47b0-44fa-a036-812bdb49875e/scratchpad/xcheck/capsel_Gd.txt`. That is session scratch and **not durable**. It matches the user's committed `phase0/capsel/capsel_G4_Gd.txt` (sampled 0.1570, abund × σ 0.8249) within sampling.

  Status: settled. The durable evidence is the user's `phase0/capsel/` outputs; my rerun only corroborates them.

- Claim: **The effect is real in transport, not an artefact of calling `SampleZandA` directly.** In an independent tally of the capture target A over full neutron transport, stock 11.4.2 FTFP_BERT_HP gives abundance shares. The two stock controls give cross-section-weighted shares:
  - 11.4.2 QGSP_BERT_HP, which uses `G4NeutronHPCaptureXS`;
  - 11.3.2 FTFP_BERT_HP, which uses the old model.

  | Case | 11.4.2 FTFP_BERT_HP | 11.4.2 QGSP_BERT_HP | 11.3.2 FTFP_BERT_HP |
  |---|---|---|---|
  | W, 0.1 MeV, ¹⁸³W | 0.1436 ± 0.0042 | 0.2404 ± 0.0054 | 0.2424 ± 0.0054 |
  | Gd, thermal, ¹⁵⁷Gd | 0.1585 ± 0.0028 | 0.8111 ± 0.0064 | 0.8187 ± 0.0064 |
  | Cd, thermal, ¹¹³Cd | 0.1179 ± 0.0024 | 0.9989 ± 0.0071 | not run |
  | W, thermal, ¹⁸³W | 0.1404 ± 0.0027 | 0.0780 ± 0.0020 | not run |

  Full outputs are reproduced under Methods below. The W 0.1 MeV ¹⁸³W shares from both controls (0.2404, 0.2424) agree with the project's FLUKA RESNUC tally, 0.235 (`phase0/results/wdecay/analysis.txt:27`), and with the stock 11.4.2 value in the full simulation, 0.142 (`:28`).

  Evidence: tool `captally.cc` (md5 `a8e3a9d85f3a1b5bf348e688772d56c9`) and outputs `t_*.txt`, `v1132/t_*.txt` in the same scratch directory as above, **not durable**. The raw numbers are copied verbatim below. This was a stock-Geant4-only program, with no g4fluka code.

  Status: settled. The numbers are recorded in this file. The scratch files may vanish, and the tool can be rebuilt from its description below.

- Claim: **Affected stock lists in 11.4.2:**
  - FTFP_BERT_HP and Shielding, through `G4NeutronPHPBuilder` (`G4HadronPhysicsFTFP_BERT_HP.cc:89`, `G4HadronPhysicsShielding.cc:129`);
  - the INCLXX hadron physics when it uses HP (`G4HadronPhysicsINCLXX.cc:139`);
  - QGSP_BIC_HP, which adds `G4NeutronHPCaptureData` and `G4NeutronRadCaptureHP` directly (`G4HadronPhysicsQGSP_BIC_HP.cc:132, 136`).

  **QGSP_BERT_HP is not affected.** It uses `G4NeutronHPCaptureXS` (`G4HadronPhysicsQGSP_BERT_HP.cc:129`), whose `G4CrossSectionHP::SelectIsotope` (`G4CrossSectionHP.cc:219-`) weights isotopes by cached per-isotope cross sections. The transport control above confirms this.

  Evidence: `git grep` at `v11.4.2` under `source/physics_lists/`; the README at `source/physics_lists/constructors/hadron_inelastic/README`, under G4HadronPhysicsQGSP_BERT_HP.

  Status: settled for the lists named. Lists using LEND, and LBE (which uses `G4ParticleHPCapture` directly, `LBE.cc:798`), were not examined beyond that grep.

- Claim: **If NuDEX is enabled, the NuDEX capture model would inherit the wrong isotope**, because it also takes A from the passed nucleus (`models/nudex/src/G4NuDEXNeutronCaptureModel.cc:114`, `theNucleus.GetA_asInt()`). It is selected in place of `G4NeutronRadCaptureHP` when `EnableNUDEX()` is set (`G4HadronPhysicsQGSP_BIC_HP.cc:133-137`). NuDEX is off by default.
  Evidence: source reading only; not run. [I]
  Status: open (inferred)

- Claim: **The defect was already reported and fixed upstream.**
  - Geant4 Bugzilla **#2782**, "G4NeutronHPCaptureData samples the capture target isotope by natural abundance only (wrong isotope, wrong gamma cascade)", was filed 2026-10-11 by another user.
  - It is RESOLVED FIXED. Gabriele Cosmo, 2026-10-27: "Fixed in the master development branch. Will be available in the next coming release."
  - **#2786** (the fallback-mixing remark on the PR) was closed as a duplicate of #2782 on 2026-10-21.
  - GitHub PR **Geant4/geant4#119** (the patch) was open, with 5 comments, as of 2026-10-29.

  Evidence:
  - https://bugzilla-geant4.kek.jp/show_bug.cgi?id=2782 (XML view: `bug_status` RESOLVED, `resolution` FIXED, `delta_ts` 2026-10-27 10:32:24 +0100);
  - https://bugzilla-geant4.kek.jp/show_bug.cgi?id=2786;
  - https://github.com/Geant4/geant4/pull/119 (GitHub API: `state` open, `merged_at` null);
  - the status line of `phase0/CAPTURE_ISOTOPE_BUG.md`, which records this in a later session's words.

  These statuses are as read on 2026-10-29 and were not re-checked for this handoff.

  Status: settled as of 2026-10-29. Release status is open (see Open questions).

- Claim: **No released Geant4 version contains the fix as of 2026-10-29.**
  - `git diff v11.4.2 v11.4.3` touches none of these files: `G4NeutronHPCaptureData.{hh,cc}`, `G4CrossSectionDataStore.cc`, `G4NeutronRadCaptureHP.cc`, `G4NeutronPHPBuilder.cc`, `G4HadronicProcess.cc`.
  - The public GitHub `master` (`f3d5293d`, "Import Geant4 11.5.0.beta source tree", 2026-06-26) changes `G4NeutronHPCaptureData` only by reformatting; the logic is identical.
  - The 2026-10-27 fix is in Geant4's internal master, which is not visible on GitHub.

  Evidence: `git diff --stat` and `git diff` on the clone; `git log v11.4.2..master -- …/G4NeutronHPCaptureData.cc`.

  Status: settled (as of 2026-10-29)

- Claim: **Bugzilla #2759 is a different issue.** "Neutron capture cross-section issues using Shielding in G4.11.4" (version 11.4, ASSIGNED, filed 2026-08-20) is about loading capture cross sections in Shielding and QGSP_BIC_HP, from the forum thread at geant4-forum.web.cern.ch/t/…/15082. It is not about isotope selection.
  Evidence: https://bugzilla-geant4.kek.jp/show_bug.cgi?id=2759 (XML view), read 2026-10-29. I read only the first comment, so I cannot rule out that the two issues are related.
  Status: open (low priority; only the first comment read)

- Claim (superseded): **"This is a new Geant4 bug to report upstream."** This was the premise of `CAPTURE_ISOTOPE_BUG.md` as written on 2026-10-29: "Draft for independent cross-checking before anything is reported upstream".
  Status: superseded by the finding above that Bugzilla #2782 already existed (filed 2026-10-11, fixed 2026-10-27). Found by this session on 2026-10-29. The write-up's status line was changed to "Do not file a new report; cite #2782" in commit `26e664c` / `c4fe8ec`.

- Claim (superseded): **"11.4.2 is the current 11.4 release"**, implicit in the draft's scope.
  Status: superseded on 2026-10-29. Tag v11.4.3 exists and has the same behaviour (see above).

## Methods details worth stating in the paper

- **Geant4 sources:** a blobless bare clone of https://github.com/Geant4/geant4, read with `git show <tag>:<path>`. Tags examined: v11.2.0, v11.2.2, v11.3.0, v11.3.2, v11.4.0, v11.4.1, v11.4.2, v11.4.3, and master (`f3d5293d`, 11.5.0.beta import, 2026-06-26).
- **Binaries:**
  - Geant4 11.4.2 from `/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt` (`geant4-config --version` → 11.4.2; banner "geant4-11-04-patch-02 [MT] (12-June-2026)");
  - Geant4 11.3.2 from `LCG_108`;
  - built and run inside `/cvmfs/singularity.opensciencegrid.org/opensciencegrid/osgvo-el9:latest`, with the user's `phase0/capsel/build.sh` flags (`geant4-config --libs-without-gui`, dropping `-lG4interfaces`).
- **Transport tally (`captally.cc`), stock Geant4 only:**
  - Geometry and source: a 2 m cube (half-width 1 m) of a NIST material (`G4_W`, `G4_Gd`, `G4_Cd`, default temperature), with a monoenergetic neutron gun at the centre pointing along +z.
  - List: `FTFP_BERT_HP(0)` or `QGSP_BERT_HP(0)`, with no thermal-scattering add-on, in a sequential `G4RunManager`.
  - Stacking: all secondaries are killed (`fKill` for ParentID ≠ 0), so only primary neutrons are transported.
  - Tally: on each step whose post-step process has subtype `fCapture`, record the A of the heaviest secondary whose Z equals the element's Z (the compound nucleus), and store A − 1 as the target A.
  - Errors: √n / N_captures per bin.
  - Statistics: 20 000 events at 0.0253 eV; 10 000 events at 1e5 eV, of which 8260 / 8274 / 8255 captured. The rest presumably leaked or escaped; not checked.
  - Process names: `nCapture` (FTFP_BERT_HP), `nCaptureHP` (QGSP_BERT_HP).
- **Raw outputs, copied verbatim** (the scratch files are not durable):

```
## 11.4.2  t_FTFP_BERT_HP_W_100k.txt
RESULT FTFP_BERT_HP G4_W E=100000 eV N=10000 captures=8260 processes: nCapture=8260
   180    0.0010 +- 0.0003
   182    0.2615 +- 0.0056
   183    0.1436 +- 0.0042
   184    0.3044 +- 0.0061
   186    0.2896 +- 0.0059
## 11.4.2  t_QGSP_BERT_HP_W_100k.txt
RESULT QGSP_BERT_HP G4_W E=100000 eV N=10000 captures=8274 processes: nCaptureHP=8274
   180    0.0022 +- 0.0005
   182    0.2821 +- 0.0058
   183    0.2404 +- 0.0054
   184    0.2766 +- 0.0058
   186    0.1987 +- 0.0049
## 11.3.2  v1132/t_W_100k.txt
RESULT FTFP_BERT_HP G4_W E=100000 eV N=10000 captures=8255 processes: nCapture=8255
   180    0.0023 +- 0.0005
   182    0.2832 +- 0.0059
   183    0.2424 +- 0.0054
   184    0.2664 +- 0.0057
   186    0.2057 +- 0.0050
## 11.4.2  t_FTFP_BERT_HP_W_th.txt
RESULT FTFP_BERT_HP G4_W E=0.0253 eV N=20000 captures=20000 processes: nCapture=20000
   180    0.0011 +- 0.0002
   182    0.2675 +- 0.0037
   183    0.1404 +- 0.0027
   184    0.3036 +- 0.0039
   186    0.2873 +- 0.0038
## 11.4.2  t_QGSP_BERT_HP_W_th.txt
RESULT QGSP_BERT_HP G4_W E=0.0253 eV N=20000 captures=20000 processes: nCaptureHP=20000
   180    0.0097 +- 0.0007
   182    0.2899 +- 0.0038
   183    0.0780 +- 0.0020
   184    0.0290 +- 0.0012
   186    0.5932 +- 0.0054
## 11.4.2  t_FTFP_BERT_HP_Gd_th.txt
RESULT FTFP_BERT_HP G4_Gd E=0.0253 eV N=20000 captures=20000 processes: nCapture=20000
   152    0.0023 +- 0.0003
   154    0.0204 +- 0.0010
   155    0.1482 +- 0.0027
   156    0.2041 +- 0.0032
   157    0.1585 +- 0.0028
   158    0.2485 +- 0.0035
   160    0.2180 +- 0.0033
## 11.4.2  t_QGSP_BERT_HP_Gd_th.txt
RESULT QGSP_BERT_HP G4_Gd E=0.0253 eV N=20000 captures=20000 processes: nCaptureHP=20000
   152    0.0001 +- 0.0001
   154    0.0001 +- 0.0001
   155    0.1887 +- 0.0031
   156    0.0001 +- 0.0001
   157    0.8111 +- 0.0064
   158    0.0001 +- 0.0001
## 11.3.2  v1132/t_Gd_th.txt
RESULT FTFP_BERT_HP G4_Gd E=0.0253 eV N=20000 captures=20000 processes: nCapture=20000
   154    0.0001 +- 0.0001
   155    0.1812 +- 0.0030
   157    0.8187 +- 0.0064
## 11.4.2  t_FTFP_BERT_HP_Cd_th.txt
RESULT FTFP_BERT_HP G4_Cd E=0.0253 eV N=20000 captures=20000 processes: nCapture=20000
   106    0.0123 +- 0.0008
   108    0.0086 +- 0.0007
   110    0.1263 +- 0.0025
   111    0.1267 +- 0.0025
   112    0.2407 +- 0.0035
   113    0.1179 +- 0.0024
   114    0.2879 +- 0.0038
   116    0.0796 +- 0.0020
## 11.4.2  t_QGSP_BERT_HP_Cd_th.txt
RESULT QGSP_BERT_HP G4_Cd E=0.0253 eV N=20000 captures=20000 processes: nCaptureHP=20000
   110    0.0006 +- 0.0002
   111    0.0003 +- 0.0001
   112    0.0003 +- 0.0001
   113    0.9989 +- 0.0071
```

- **For the appendix ("Geant4 issues found"):** this defect should be credited as already reported (Bugzilla #2782, 2026-10-11) and fixed upstream (2026-10-27), not as our discovery. Our contributions are:
  - its consequence for W energy deposition;
  - the observation that it appeared with the 11.4.0 model switch;
  - the observation that the interface's shipped example list, which uses the old model, is immune.

## Caveats and unverified assumptions

- **The fix that landed upstream may not be identical to PR #119.** Bugzilla #2782 says "fixed in the master development branch", but the internal commit is not public. I did not verify that it is the PR #119 code, which the paper compiles in as a renamed copy (C6). For the same reason, the paper should not say "identical to the upstream fix" unless that is confirmed.
- **PR #119 has a reviewer remark on the fallback case** (#2786, closed as a duplicate). When only *some* isotopes of an element lack their own data and fall back to the element cross section, the weights mix element and isotope cross sections. I read only the first ~800 characters of that comment (from memory of this session's tool output; no file saved). I did not check whether any isotope of the paper's materials falls in that case: W, and BPE's H, B, C and O.
- The transport tally uses an idealised block: the source is at the centre, there is no thermal-scattering law, and secondaries are killed. It isolates target selection; it does not reproduce the slab observables.
- The thermal W rows differ between QGSP_BERT_HP (¹⁸³W 0.0780) and the capsel 293 K abund × σ (0.0778), and the control lists differ in elastic and inelastic data. I used the controls only to show cross-section weighting, not to reproduce FLUKA.
- The upstream statuses (Bugzilla, PR) are a snapshot from 2026-10-29.

## Open questions

- Which release will carry the #2782 fix: 11.5.0, or a later 11.4 patch? Is it the PR #119 code? Resolving this needs the Geant4 release notes or a developer.
- Does the PR #119 fallback-mixing case occur for any isotope in G4NDL for W, H, B, C or O? Resolving this would need a read-only listing of which isotopes have their own capture files in the G4NDL version in use, with no rerun.
- NuDEX inheriting the wrong isotope is inferred only.
- #2759 vs #2782: unrelated as far as the first comment shows.

## Claim check
- C1: not-my-area. This session only used the stock LCG_110a Geant4 11.4.2 (confirmed by `geant4-config --version` and the run banner), not the interface or FLUKA.
- C2: not-my-area
- C3: not-my-area
- C4: not-my-area
- C5: not-my-area
- C6: not-my-area for the configuration itself. One component checked: PR #119 is the public patch attached to Bugzilla #2782 (PR thread: the Bugzilla link comment). Whether the copy matches the upstream fix as committed is unverified (see Caveats).
- C7: not-my-area
- C8: not-my-area
- C9: not-my-area
- C10: not-my-area
- C11: not-my-area
- C12: not-my-area
- C13: not-my-area
- C14: not-my-area
- C15: not-my-area
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area
- C19: confirm.
  - Mechanism: verified in the v11.4.2 source (Claims 1–3).
  - Transport: stock 11.4.2 FTFP_BERT_HP gives W 0.1 MeV ¹⁸³W 0.1436 ± 0.0042 in my independent tally, against 0.2404 (QGSP_BERT_HP) and 0.2424 (11.3.2 old model).
  - The 0.142 / 0.235 and 6.033 / 6.279 values are as quoted in `phase0/results/wdecay/analysis.txt:27-28`.
  - "Pre-11.4 model re-selects the isotope": confirmed in source and by the 11.3.2 tally.
  - Additions: also unfixed in v11.4.3. Also affects QGSP_BIC_HP, Shielding and INCLXX. QGSP_BERT_HP is unaffected.
- C20: not-my-area for the 74 / 149 pair comparison. The ¹⁸³W values 0.240 (PR #119) and 0.237 (capXS) appear in `phase0/results/wdecay/analysis.txt:30,32`, not in `compare_v114u.txt` as cited. That is a pointer correction, not a contradiction.
- C21: not-my-area for the numbers; they are not my runs. The mechanism behind them is supported: the shipped example list uses `G4ParticleHPCapture`, which re-selects the isotope (Claim 2). The quoted values 0.999 / 1.007 and 0.779 / 0.890 / 0.892 appear in `phase0/results/shipped_test/analysis.txt` lines 6–12.
- C22: not-my-area
- C23: not-my-area
- C24: not-my-area
- C25: not-my-area
- C26: not-my-area
- C27: not-my-area
- C28: not-my-area
- C29: not-my-area
- C30: not-my-area
- C31: not-my-area
- C32: not-my-area
- C33: not-my-area
- C34: not-my-area
- C35: not-my-area
- C36: not-my-area
- C37: not-my-area
- C38: not-my-area
