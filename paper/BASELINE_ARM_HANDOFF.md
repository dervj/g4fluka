# Handoff: the swap-ready Geant4 baseline arm (FTFP_BERT_HP, matched outside the swap)

Brief for a separate chat (an analysis session, not a paper session). Written 2026-11-16 by the paper-outline session, after the user's decision D15 (`paper/DECISIONS.md`). Read `paper/CLAUDE.md` for the evidence rules. This session **runs jobs and analysis**, so the paper-session "no analysis" rule does not apply to it. It must not edit `paper/` files other than the findings note and the manifest line (see "Report back").

## Goal

Build and run a Geant4 arm that becomes the paper's **FTFP_BERT_HP baseline in every figure and table**, replacing the stock arm `v114n` / `native_v114u`. The point is a single-variable A/B: **going from the baseline to the unified configuration changes only what the FLUKA.CERN interface replaces**. That means hadron inelastic for every beam, plus γ photonuclear for photon beams.

User's framing (2026-11-16): Geant4 is a toolkit, so an "out-of-the-box" arm is not meaningful. Instead the paper shows a pre-interface configuration with the comparison conventions and Geant4-side fixes in place, then the swap.

| | Baseline (new) | Unified (paper arm, exists) |
|---|---|---|
| Physics list | stock FTFP_BERT_HP | FTFP_BERT_HP with the hadron-inelastic swap (`src/PhysicsListFluka.cc` calls `FTFP_BERT_HP::ConstructProcess()` first) |
| Hadron inelastic | Geant4 (FTFP/Bertini) | FLUKA (interface), coalescence and heavy-fragment flags off |
| γ photonuclear, photon beams | Geant4 | Geant4 (`photonuc_v114p`), then FLUKA (`pnfluka_v114p`) |
| NRESP71 (`/process/had/particle_hp/use_NRESP71_model true`) | **on** | on |
| Capture-isotope fix (Geant4 PR #119 copy, `G4FLUKA_CAPXS=pr119`) | **on** | on |
| RadioactiveDecay on, prompt scoring by decay type | yes | yes |
| Production cut 0.1 mm, EM, hadron elastic, NeutronHP | identical | identical |
| Binary | frozen `phase0/binaries/g4fluka114u` (md5 14f3acd99cf4), staged as `g4fluka114u_14f3acd99cf4` | same |

## What is already in place (checked 2026-11-16, read-only)

No new physics code or build is needed. Both switches work in native mode:
- `run_g4_job.sh` 126–138: native mode only unsets `G4FLUKA_PHYSLIST`. `CAPXS` / `NRESP` are set independently of the mode. The log checks are at lines 198 (NRESP71) and 206–214 (capture XS).
- `g4fluka.cc` 296–302: `CaptureIsoXS` is registered on whatever list was built. The PR #119 path (`g4fluka.cc` 66–70) adds `NeutronHPCaptureDataPR119` to `nCapture` via `G4PhysListUtil::FindCaptureProcess`, which exists in stock FTFP_BERT_HP.
- `g4fluka.cc` 295: the 0.1 mm cut applies to native too.
- Precedent: `v114n` already ran native on the v114u binary family (config `native_v114u` = `("native", 0, 0, 0, "g4v114,v114u")`).

**What does not exist:** the config line and both campaigns. None of the current native data has NRESP71 + the capture fix, and there is no 11.4.2 native photon-beam grid with prompt scorers. The `g4v114` pilot's W γ 15/50 MeV used `native_v114` without prompt scorers, so it is not usable here.

## Steps

1. **Config** (`phase0/make_jobs.py`, `G4_CONFIGS`, next to `native_v114u`):
   ```python
   # Paper baseline (D15): stock FTFP_BERT_HP with everything outside the
   # hadronic/photonuclear swap matched to the unified arm: NRESP71, PR #119
   # capture fix, prompt scorers. Baseline -> allhad_c0h0_v114p = the swap only.
   "native_v114p": ("native", 0, 0, 0, "g4v114,v114u,nresp71,capxs119"),
   ```
2. **Campaigns** (same sizes as the unified arms, so the statistics match):
   ```python
   CAMPAIGNS["v114b"] = [
       ("g4", "native_v114p", mat, e, *((20, 50000) if (mat, e) == ("W", 1000) else (10, 100000)), 1)
       for mat in ("W", "BPE") for e in WAVE2_ENERGIES
   ]                                                    # 170 jobs
   CAMPAIGNS["photonuc_v114b"] = [
       ("g4", "native_v114p", mat, e, max(ng, 10), nevg, 1, part)
       for (mat, part, e), (ng, nevg, nf, nevf) in PN_GRID.items() if part == "gamma"
   ]                                                    # 80 jobs (W, BPE x gamma 15/50/200/1000)
   ```
   - The user asked for neutron and photon guns. The e⁻ beams (2/5 GeV) are supporting material only (register P14). **Ask the user** before adding them (dropping the `part == "gamma"` filter adds 40 jobs).
   - Smoke campaign: `CAMPAIGNS["smoke_v114b"] = [("g4", "native_v114p", "W", 0.1, 1, 2000, 1), ("g4", "native_v114p", "W", 50, 1, 2000, 1, "gamma"), ("g4", "native_v114p", "BPE", 200, 1, 2000, 1, "gamma")]`.
3. **Smoke test** on OSPool. `make_jobs.py` routes native + `v114u` to `jobs/<campaign>_g4v114u.txt`; submit with `condor_submit g4.sub JOBLIST=jobs/smoke_v114b_g4v114u.txt G4V114=1 G4V114U=1`, as `v114n` was. Native jobs on that list also receive the FLUKA runtime tarball, which is harmless. Check in each `g4.log`:
   - the "running STOCK FTFP_BERT_HP" banner, and **no** "FLUKA inelastic swapped in for" line;
   - `Use NRESP71Model 1`;
   - first `nCapture` cross section is `NeutronHPCaptureXS_PR119:`;
   - the photon jobs write the photonuclear tallies (`PNVertex_*.csv`) and the prompt scorers (`*Prompt_*.csv`).
4. **Confirm with the user before the full submission** (250 jobs, or 290 with e⁻). Then submit `v114b` and `photonuc_v114b` the same way. Commit the `make_jobs.py` change on branch `phase0` first, so the job lines carry the commit.
5. **Analysis.**
   - Neutron beams: in `phase0/paper_figures.py`, set `NATIVE = ("v114b", "native_v114p")` and relabel it, e.g. "Geant4 11.4.2 FTFP_BERT_HP". The caption, not the label, says NRESP71 + capture fix. Rerun `paper_figures.py --native`. This regenerates the `_native` drafts and `bib_folded_native.csv` in `results/paper/`, which is intended; the `v114n` data stays untouched.
   - Photon beams: add `"photonuc_v114b": "native_v114p"` to `G4CFG` in `analyze_emshower.py` (line ~51) and to `CFG` in `plot_emshower.py` (line ~49). Then run `analyze_emshower.py --campaign=photonuc_v114b`. Check that the script does not assume interface-only log lines or tallies; it has only run on interface campaigns so far.
   - In `paper_figures_em.py`, add the baseline as the orange arm. The photon-beam ladder is then FLUKA (black) / baseline (orange) / interface with Geant4 photonuclear (`photonuc_v114p`, grey mechanism arm) / interface with FLUKA photonuclear (`pnfluka_v114p`, blue). Each step changes one thing:
     - baseline → `photonuc_v114p`: hadron inelastic only;
     - `photonuc_v114p` → `pnfluka_v114p`: photonuclear, plus `UseGeneralProcess false`, which is a process wrapper, not a physics change.
     Before drawing, check that the arms are consistent: `photonuc_v114p` and the baseline both run with GammaGeneralProcess on (the 11.4.2 default).
   - Keep the figure convention (`paper/CLAUDE.md`): no titles, no campaign codes in labels, and off-scale baseline points drawn as labelled arrows.

## Built-in validation (report it)

1. **Below the interface threshold, baseline and unified should be identical up to statistics.** At the 0.1, 1 and 10 MeV neutron beams no hadron reaches 20 MeV, so the swap has nothing to act on. The exception is proton/light-ion inelastic at a few MeV, which is expected to be negligible but is untested. Compare `v114b` with `v114p` at those points for every observable. Expect agreement within ~2σ. A failure means the arms differ in something other than the swap, and it must be explained before anything else is reported.
2. **Size of the Geant4-side corrections on the native arm:** `v114b` vs `v114n`, per point. Expect BPE photons down at ≥10 MeV (NRESP71), and in W a capture-isotope shift in energy deposited at low energy and in the photon spectrum. This is a by-product for the record, not a paper figure unless the user asks.
3. Same check for photon beams, where stock data exist: at W γ 15/50 MeV, `photonuc_v114b` vs the `g4v114` pilot `native_v114`. It is only qualitative, since the pilot has no prompt scorers.

## Report back

Write a findings note `paper/notes/2026-11-DD_baseline-arm.md` in the `paper/notes/HANDOFF_REQUEST.md` template, and add one line to `paper/notes/_manifest.md`. Include:
- configs, campaigns, OSPool cluster numbers, commit, and binary md5;
- the validation results above;
- baseline/FLUKA ratios for every observable `compare_v114u.txt` carries, at every neutron point, and the BIB-weighted values (`bib_folded_native.csv`);
- photon beams: `pn_source.csv` and `slab.csv` ratios for the baseline;
- the regenerated figure paths.

The paper session then updates the register. The rows affected are M12, N7, B3, P15 (its "no native photon grid is needed" is superseded) and P16.

## Rules

- Copy numbers exactly, with file and line; dates are absolute.
- Don't edit `phase0/*.md` write-ups or other `paper/notes/` files.
- Don't change the unified arm, the FLUKA reference or the frozen binary.
- The baseline is a **control**, not a subject (interface-only scope, `paper/CLAUDE.md`). Report its ratios, but don't investigate why Bertini/FTF differ from FLUKA.
