# Handoff: W photon and energy-deposit residuals (register X5, X6, X8)

Brief for a separate chat (an analysis session, not a paper session). Written 2026-11-17 by a paper session at the user's request. Read `paper/CLAUDE.md` for the evidence rules. This session **may run analysis and jobs**, so the paper-session "no analysis" rule does not apply to it. It must not edit `paper/` files other than its findings note and the manifest line (see "Report back"), and it must not edit the evidence write-ups in `phase0/*.md` except to add dated correction lines.

Paths are relative to `g4fluka/` unless absolute.

## Why

Three related tungsten residuals are open in the paper-1 register (`paper/notes/_claims_register.md`, section 8). The paper can list them as open; this brief is for closing or attributing them. They are small (1–4%), so **stop and report** if a step shows that one of them needs a large new campaign.

| Register | Residual | Status |
|---|---|---|
| X5 | Integrated W exiting photons 0.1–20 MeV: measured 0.968 ± 0.040 / 0.966 ± 0.013 / 0.961 ± 0.007 (50 / 200 / 1000 MeV); the capture-cascade fold predicts 0.935 / 0.926 / 0.940, 2–4% low (≈3σ at 200 MeV). The extra predicted deficit comes from reweighting the inelastic <20 MeV component | open [O] |
| X6 | Inelastic <20 MeV γ on W: count 0.576 / 0.590 / 0.601, energy 0.792 / 0.805 / 0.819 of FLUKA (50 / 200 / 1000 MeV). At W 200 MeV Geant4 emits 21.8 MeV per primary in these γ, FLUKA 27.1 MeV | measured; where the energy goes is untested |
| X8 | W energy deposited −1 to −2% at ≥50 MeV: G4 − FLUKA = −0.578 ± 0.009 / −2.069 ± 0.051 / −6.182 ± 0.191 MeV per primary at 50 / 200 / 1000 MeV (`paper/derived/x8_edep_scale.txt`) | open. The X1 NeutronHP level-energy loss (≈0.06 MeV per primary at 200 MeV) is ~3% of the gap, so it isn't the main cause [I] |

Context: `phase0/W_PHOTON_SPECTRUM.md` (§3–4), `phase0/W_DECAY_EDEP.md` (the W 1 MeV level-energy loss, X1), `phase0/W_ELASTIC.md` (§2: W energy deposited is unchanged by hadron elastic, so X8 is not the elastic residual X9). Register rows X1, X4–X6, X8, X9 and conflict-log entries K30, K31.

## Questions

1. **X6:** where does the ~5 MeV per primary (W 200 MeV) that Geant4 doesn't put into inelastic <20 MeV γ go? Candidates: kept by the outgoing neutrons; carried by e± (internal conversion) instead of γ; recoil; reaction Q values; or a tally-definition difference.
2. **X8:** is X6 (or something else below 20 MeV) the cause of the W energy-deposit gap at ≥50 MeV? For instance, does energy that Geant4 leaves with neutrons escape the slab instead of depositing?
3. **X5:** is the fold's extra deficit a class-definition mismatch between the two codes' "inelastic <20 MeV", or the fold's equal-transport assumption?

## What already exists (checked 2026-11-17, read-only)

No new tally code is needed for the first steps.

- **Geant4 budget tally** `LowENeutronBudget_G4_W_50cm_<E>MeV.csv` (`src/SteppingAction.cc`, written at line 922; described in `W_DECAY_EDEP.md` line 250). For `neutronInelastic` / `nCapture` steps below 20 MeV, by target Z: interactions, interactions with γ, γ count, and energy in γ, e±, ion kinetic energy, ion excitation, neutron in, neutron out and other; plus a missing-energy histogram. It is in **every** W job of the paper arms: `phase0/results/v114f/g4_allhad_c0h0_v114f_W_<E>MeV_s*/extract/` (10 seeds; 1000 MeV 20), and in `v114p`, `eloff`, `wthin`.
- **FLUKA counterpart** `cap.dat` from the `captally3` user routine (`fluka_prodtally/build_cap3/captally3.f`, `mgdraw.f`; runner `fluka_prodtally/run_captally3.sh`; plain PRECISIO deck from `fluka_reference/input/slab_neutron.inp.template`, no photonuclear). Already run for W 0.1 / 50 / 200 / 1000 MeV, 10 seeds each: `phase0/results/wphotsrc/fl/W_<E>_s<n>/cap.dat`. It holds per-run totals (`neutron_interactions`, `captures`, `capture_gamma_energy_MeV`, `scatter_interactions`, `scatter_with_gamma`, `scatter_gammas`, `scatter_gamma_energy_MeV`, `scatter_gamma_neutron_eloss_MeV`, `had_inelastic`), the γ production spectra by source (`fine` rows, 0.05 MeV bins) and `gspec`. Divide by `events`. W 1 MeV also exists from the earlier study: `phase0/results/wdecay/fluka/captally_W_1MeV/cap.dat`.
- **Matching Geant4 production tallies** (by source, 0.05 MeV bins): `phase0/results/wphotsrc/g4/W_<E>_s<n>/GammaProdFine_*.csv`, plus the boundary-by-vertex tally under `wphotsrc/vtx/`. Analysis: `phase0/analyze_wphotsrc_prod.py`, `phase0/analyze_wphotsrc.py` (classes: `src_nCapture` = cap; `src_neutronInelastic_lt20` = inel<20; `src_neutronInelastic_ge20` + `src_otherInelastic` = had≥20; FLUKA `fine` columns 0/1/2).
- **Leads from a quick read (paper session, 2026-11-17; seed s01 only, not register claims):**
  - Geant4 W 200 MeV, `neutronInelastic_Z74` per primary: 45.30 interactions, E_γ 21.61 MeV, **E_e± 3.05 MeV**, ion KE 0.43 MeV, E_n in 62.78, E_n out 29.33 MeV (n loss 33.45 MeV).
  - FLUKA W 200 MeV `cap.dat` per primary: `scatter_gamma_energy_MeV` 26.85, `scatter_gamma_neutron_eloss_MeV` 33.93. Note that FLUKA's `scatter_interactions` (609 per primary) evidently counts far more than Geant4's inelastic steps (45 per primary), so the interaction counts are not comparable as they stand.
  - So the neutron energy loss looks similar in both codes, and Geant4's 3.05 MeV in e± could be internal-conversion electrons that FLUKA books as γ. That would close part of the 5.2 MeV γ gap without any energy going missing. **Check this first.**

## Steps

1. **Class definitions (code reading, no runs; answers part of X5).**
   - Read `captally3.f` + `mgdraw.f` (which USDRAW/MGDRAW calls, ICODEs, energy cuts and particles feed `scatter_*` and the `fine` inel<20 column) against `src/SteppingAction.cc` lines 262, 339, 722, 758 (Geant4 classes).
   - Record exactly what each code counts as "inelastic <20 MeV γ" and "neutron energy loss": elastic included or not; secondary γ only, or also later de-excitation; whether e⁻ from internal conversion are counted; per interaction or per γ-producing interaction.
   - Output: a table of definitions, with file:line for each side.
2. **Energy budget at W 200 MeV from existing outputs (no runs; X6).**
   - Geant4: mean over the 10 `v114f` seeds of every `LowENeutronBudget` column for `neutronInelastic_Z74` (and `nCapture_Z74`), with standard errors.
   - FLUKA: mean over the 10 `wphotsrc/fl/W_200_s*` `cap.dat` files of the `scatter_*` and `capture_*` totals per primary.
   - Compare only what step 1 shows to be defined the same way. Test the e± lead: does E_γ + E_e± (Geant4) match FLUKA's γ energy?
   - Repeat at 50 and 1000 MeV if 200 MeV is informative.
   - Note: the FLUKA `cap.dat` runs use the old deck (no photonuclear), the Geant4 `v114f` runs have FLUKA photonuclear. Below 20 MeV in neutron beams this should not matter (photonuclear ≤0.07% of exiting neutrons, register G8), but say so in the note.
3. **X8 link (existing outputs first).**
   - Where along the slab is the energy-deposit gap? `Edep_Zproj` / `EdepPrompt_Zproj` depth profiles for `v114f` vs `flukapn_ref` at W 200 MeV (the reference's USRBIN, `phase0/fluka_usrbin.py`).
   - Do the neutrons that leave the slab carry the missing energy? Compare the exiting-neutron energy current (from the `BdxNeut` spectra, energy-weighted) between the arms. W exiting neutrons are high by 2–7% at 50–200 MeV (X9, attributed to Geant4 ≥19.5 MeV elastic). **Subtract or control for that**, e.g. with the existing elastic-off pair (`phase0/results/eloff/`, OSPool 43045667/43045668), where W energy deposited is unchanged (0.980 / 0.982 / 0.986).
   - Output: an energy balance per primary at W 200 MeV (deposited + leaving by particle type, each code), with which terms differ.
4. **Only if steps 1–3 leave a gap that needs it:** a FLUKA W 200 MeV `captally3` run on the current reference deck (`fluka_pn`, photonuclear on all materials), or a Geant4 run with a finer budget split. **Ask the user before submitting.** Small local runs, as for `wphotsrc`, are fine without asking.
5. **X5 equal-transport assumption:** only if step 1 doesn't explain the fold's extra deficit. Propose a test to the user rather than running one.

## Report back

- **Findings note:** `paper/notes/2026-11-DD_w-photon-residuals.md` (date = the last physics work), in the format of `paper/HANDOFF_REQUEST.md`: claims with evidence pointers (file, campaign, script, commit), status `settled` / `open`, and [M] / [I] / [O] tags. Numbers copied from files, with their sources.
- **Manifest:** in `paper/notes/_manifest.md`, set row 20 (topic `w-photon-residuals`) to `received` and fill in the session ID and dates.
- **Commits:** any analysis script under `phase0/` with its output (`phase0/results/<name>/analysis.txt`), on branch `phase0`, before writing the note.
- **Don't edit:** the register, `_conflicts.md` or `DECISIONS.md` (a paper session applies the note). Name the register rows the note affects (X5, X6, X8, possibly X1 and N3) in its "Open questions".
