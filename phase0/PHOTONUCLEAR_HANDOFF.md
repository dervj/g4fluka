# Photonuclear source term: handoff brief

The main study compares Geant4 alone, Geant4 with the FLUKA.CERN interface (PEANUT), and standalone FLUKA. This side question was left out of it: **does the photonuclear neutron source in tungsten differ between Geant4 and FLUKA?** It's handed off here as a separate piece of work.

## Why it matters

- **It's where the muon-collider beam background starts.** In the tungsten nozzle, TeV electrons from muon decays shower, and most neutrons come from photonuclear reactions in those showers.
- **The interface doesn't cover it.** The interface replaces only hadron inelastic physics. Photonuclear reactions stay with Geant4 in both G4 setups. The interface code can do FLUKA photonuclear (its notes call this "less extensively debugged"), but the standard physics list doesn't switch it on.
- **The main study can't answer it.** It fired neutron beams, which rarely make photons above tungsten's ~7.4 MeV photonuclear threshold. The paper states this as "not tested".

## What to measure

Only compare the two codes and explain the differences. Don't try to decide which code is physically correct.

- **Geant4:** version 11.2, physics list `FTFP_BERT_HP`, with the default `G4EmExtraPhysics`.
- **FLUKA:** version 4-5.2, plain `DEFAULTS PRECISIO`, with photonuclear switched on via `PHOTONUC`. Match the MAIA beam-background deck, which uses `PHOTONUC 1`, plus `ELECTNUC` and `MUMUPAIR`. The deck is at `bib_daniele/mucoll-mdi-simulation-lattice-0.8/fluka_inputs/`.
- **Geometry:** the existing slabs, W 50 cm and BPE 10.5 cm.
- **Beams:** photons on W at about 15 MeV (the giant dipole resonance), 50 MeV, 200 MeV and 1 GeV, then electrons of a few GeV for full showers.
- **Results to compare:**
  - neutrons produced per incident particle,
  - the spectrum of neutrons leaving the slab,
  - neutrons produced per photonuclear interaction, counted where each interaction happens, in both codes.

  That last one should use matched tallies in the two codes. `fluka_prodtally/` (FLUKA side) and `src/SteppingAction.cc` (G4 side) already do this for neutron collisions and captures, and are the pattern to follow.

## Setup needed

- **G4 beam particle:** the gun is hard-coded to neutron (`src/PrimaryGeneratorAction.cc:20`). Add a `/beam/particle` command.
- **FLUKA beam particle:** the template's `BEAM` card is hard-coded to `NEUTRON` (`fluka_reference/input/slab_neutron.inp.template`). Add a substitution for it in `fluka_reference/scripts/run_case.sh`.
- **Batch jobs:** reuse the OSPool tooling in `g4fluka/phase0/`: `make_jobs.py`, `run_*_job.sh`, `*.sub`, and inputs via OSDF.
  - Commit before generating jobs.
  - Stage any new G4 binary under its own checksum name. OSDF caches by file name, so never overwrite a staged file.
  - Keep the shared OSPool area small: it holds about 1.5 GB of inputs today.

## Lessons from the main study

- **Match physics settings explicitly on both sides.** The interface switches coalescence and heavy-fragment evaporation on by default; standard FLUKA decks don't. That mismatch alone caused a ~6% neutron difference in W.
- **The interface build can quietly run without the interface.** If misconfigured, it falls back to plain Geant4 with no warning. The job wrappers now check the log for the physics actually used; keep that check.
- **Don't rely on totals alone.** An improved total can hide a redistribution between energy bands, so check spectra band by band.
- **Count at the interaction itself, in both codes.** That's what turned vague differences into identified causes.
- **Don't trust `RESNUCLEi` for capture counts.** It gave 0.416 captures per primary against the true 0.336.

## Where the context lives

- **Memory notes,** in `~/.claude/projects/-scratch-jdervan-flukastudy/memory/` (loaded automatically in this project): `paper-scope-decisions`, `wave1-flag-matching-result`, `wave2-grid-results`, `photevap-tradeoff`.
- **Code:** the g4fluka and fluka_reference repos, branch `phase0`.
