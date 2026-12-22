# Handoff: BIB energy gap at the detector boundary (FLUKA vs Geant4 + interface, beamline mode)

> **Terminology (2026-12-02):** decays are split by decay position into **near** (z ≥ −50 m, 22.91% of decays) and **far** (z < −50 m). Earlier text called these "hot" and "cold"; file, list and arm names keep that spelling (`prim_hot*.csv` = near, `prim_cold.csv` = far, `*_hot` / `*_cold` runs and outputs).

Brief for a separate analysis chat. Written 2026-12-01 at the user's request. Start with: "Investigate the BIB yield gap from `g4fluka/phase0/BIB_YIELD_GAP_HANDOFF.md`."

Paths are relative to `/scratch/jdervan/flukastudy/g4fluka/` unless absolute.

## Outcome (2026-12-02, written by the investigating chat)

Full record: `CELERITAS_BIB_LOG.md` Q25–Q29. Memory: `beamline-time-budget.md`, `beamline-matched-config.md`.

| Handoff item | Status | Where |
|---|---|---|
| Q1: is the 2.3× gap real? | **No: a fluctuation.** Per-decay DET_LAT energy has CV ≈ 4 (rare GeV photonuclear bursts in the W nozzles); 100 vs 100 decays of the same physics give ≥ 2.3× with p ≈ 0.17. SR (H1) shifts where hard roots occur but was not the cause | Q25, Q26 |
| Matched setup | G4: budget `cut` arm + `G4FLUKA_BEAMLINE_SYNRAD=1` + `G4FLUKA_BEAMLINE_STUCKKILL=15` (N = 5 is biased). Stuck tracks triggered Geant4's run-time overlap check (one decay took 35 min) | Q26, `beamline-matched-config.md` |
| Q2: matched comparison | **Answered at the per-decay level** (OSPool `bibval1`, 2080 paired decays per code): counts agree (n 0.99, γ 1.04); energy 1.12 [1.00, 1.24]. **Not by decay location:** near ×1.21, far ×0.65 (non-hadronic photons ×1.25 / ×0.50), 1.5–2σ each. Allowed wording: "per-decay DET_LAT counts agree within 5% and energy within 12 ± 12% (68%)" | Q27, Q28, `beamline/yieldgap/ospool/README.md` |
| Q3: timing redo (step 6) | **Done 2026-12-02** (in the Celeritas beamline session): with SR + STUCKKILL=15, 100 paired unbiased decays, G4 + int 52.7 s and k6 19.3 s per decay (FLUKA 99.5 s, Q23) | Q32 |
| Slab vs beamline summary | Done | Q29 |
| Poster wording | Only the per-decay wording above; no claim by decay location; no Celeritas-in-beamline claim (never run) | Q28, Q29 |
| Code | **Uncommitted** (ask before committing): `src/BeamlineMode.cc`, `include/BeamlineMode.hh` (SYNRAD, STUCKKILL, ORIGIN), `build_g4v114u_celer_syn.sh`; everything in `beamline/yieldgap/` (FLUKA user routines `source_list.f`, `stuprf_origin.f`, `mgdraw_origin.f`, run/analysis scripts, `ospool/` campaign) | Q25–Q28 |

Open leads: origin of the non-hadronic photon split (FLUKA STUPRE not instrumented); G4 fewer 10–100 GeV hard roots; far-stratum STUCKKILL energy (67 MeV/decay); slab γ 1–100 GeV on W as a direct test. Follow-on: Celeritas beamline run, `CELERITAS_BEAMLINE_HANDOFF.md`.

## Why

In the full beamline + nozzles BIB setup (μ⁺ decays, 100 keV e±/γ cuts), Geant4 + FLUKA interface puts **2.3× more kinetic energy per decay into `DET_LAT`** than FLUKA, and **3.1× more in time** (−5..15 ns). Almost all of the excess is in-time fast neutrons. The slab comparisons agree to a few percent, so a gap this large most likely comes from the beamline port, from missing physics specific to the beamline, or from a rare-decay fluctuation. It blocks two things:
- any statement on the paper-2 poster or paper that the two codes give the same BIB;
- the timing headline. Q23 has G4 + interface 1.8× faster than FLUKA per decay, but that holds only if both codes simulate the same physics. **H1 below says they don't.**

Questions:
1. Is the gap real (not a 100-decay fluctuation), and where does it come from?
2. After fixing whatever setup difference causes it, do G4 + interface and FLUKA agree at `DET_LAT` (energy-weighted, by species, in time and late)?
3. With the fix in place, what is the corrected time per decay for G4 + interface, the corrected router-mimic ratio, and so the corrected Celeritas cap and FLUKA comparison (Q21, Q23)?

## Rules for this session

- Interface-only scope: G4 + FLUKA interface vs FLUKA. No native-Geant4 investigation.
- Record each question and answer in `phase0/CELERITAS_BIB_LOG.md` as Q25, Q26, … with evidence paths, in the existing style.
- **Local node:** the user slice is capped at 4 cores. Run at most 4 jobs at once, and use CPU time (`RunTiming` `cpu_s` / `warm_cpu_s`, FLUKA "CPU time used to follow all primary particles"), not wall time.
- **Ask the user before** submitting OSPool or GPU campaigns, and before committing to the g4fluka repo. The beamline-mode and diagnostic code is uncommitted.
- Never overwrite the reference runs: `beamline/runs/budget/` and `beamline/fluka_bib_timing/runs/s{1..4}_n25/`. Put new runs in new directories.
- Figures: FLUKA vs G4 + interface with fixed colours, following `phase0/paper_figures.py`.
- Don't put an agreement claim on the poster or in the paper until question 2 is answered.

## What is known (CELERITAS_BIB_LOG.md Q20–Q24)

Reference runs: 4 seeds × 25 μ⁺ decays per code, same node (AMD EPYC 7543).

| Per decay | FLUKA | G4 + int | G4/FLUKA [68% bootstrap over decays] |
|---|---|---|---|
| CPU time (event loop) | 99.5 ± 7.2 s | 55.9 ± 3.8 s | 0.56 |
| DET_LAT entries, no ν | 15.0 (n 10.3, γ 4.6) | 37.5 (n 28.6, γ 8.8) | 2.5 [1.3, 5.0] |
| KE, all times | 25.6 MeV | 57.9 MeV | 2.3 [1.3, 3.7] |
| KE in time, n | 7.5 MeV | 31.1 MeV | 4.1 [2.2, 7.4] |
| KE in time, γ | 5.8 MeV | 10.0 MeV | 1.7 [0.8, 3.3] |
| n > 1 MeV, in time | 7.2 MeV | 30.1 MeV | ≈4 |
| n > 1 MeV, late | 8.3 MeV | 7.0 MeV | ≈0.85 |

- About the same number of decays reach `DET_LAT` in each code (n: 24 vs 21 of 100; γ: 29 vs 25). Geant4's loud decays are 2–3× louder (top-5 n entries per decay: G4 1052/668/391/280/224, FLUKA 476/274/163/35/20).
- In each code the top 2 decays carry 35–45% of the energy, so the bootstrap intervals are probably too narrow.
- **Ruled out:** duplicate rows in the Geant4 dump. `DET_LAT` is a black hole in both codes, so tracks are counted once, on entry. Both dumps take time from the bunch crossing (`include/BibSource.hh` line 19 copies FLUKA's ATRACK + AGESAMP − AGECROS).

**Already validated, so don't redo:**
- Source (Q20): decay z, x/y offsets and the e⁺ Michel spectrum agree, KS p 0.42–0.68.
- Magnetic fields (Q18): muon orbit through the chicane < 0.01 µm, quad optics ≤ 3 µm vs TRAJb. This is muon tracking only; **e⁺ synchrotron loss was never tested.**
- Geometry: repaired GDML vs FLUKA RAY 99.6% (`/scratch/jdervan/flukastudy/g4_neutrinocomparison/lattice_fix/VALIDATION.md`).
- Slab physics in the unified configuration matches FLUKA to a few percent (see memory / paper 1).

## Hypotheses, in priority order

**H1 (lead): synchrotron radiation is on in FLUKA and absent in Geant4.**
- **FLUKA:** the production input has `SYRASTEP 1E-4` in the PHYSICS_DECAY block (`/scratch/jdervan/flukastudy/bib_daniele/mucoll-mdi-simulation-lattice-0.8/fluka_inputs/lattice_v_0p8_EU_BIB_.inp` line 108). That turns on SR emission above 100 keV in all vacuum regions with a field (manual: `fluka4-5.2/doc/html/chapters/description_input/description_options/syrastep.html`). The Q20 crash in `synstp.f` with EMF-OFF is this module.
- **Geant4:** g4fluka has no `G4SynchrotronRadiation` anywhere (grep `src/ include/`), so decay e⁺ in the 8–10 T dipoles, the quads and the 5 T solenoid keep their energy.
- **Size:** dE/ds = 88.5 keV·E⁴/(2πρ²), with E in GeV and ρ = E/(0.3 B). For E = 843 GeV at 9 T, ρ ≈ 312 m: ~70 GeV/m, critical energy ~4 GeV. For E = 1.75 TeV (the mean e⁺): ~300 GeV/m, critical energy ~18 GeV. So in FLUKA a large fraction of the e⁺ energy turns into forward, GeV-scale photons that travel straight while the e⁺ curves. That changes where and how deep the showers start.
- **Sign:** the direction of the effect on `DET_LAT` is not obvious, so measure it.
- **Timing:** SR photons are extra work, so G4 + interface time per decay should rise once SR is added. Q23 must be redone.

**H2: statistics.** Rare loud decays dominate. Settled by paired decays (step 3) and more decays (step 5).

**H3: other setup differences.** Check only if H1 doesn't close the gap. Inventory:
- G4 launches only the e⁺ (FLUKA also loads ν_e and ν̄_μ, which it doesn't transport).
- G4 photon kill at 100 keV (`G4FLUKA_GAMMACUT_KEV`) vs FLUKA EMFCUT.
- Field accuracy: FLUKA `MGNFIELD 30 1e-4 0.01`; G4 default chord / intersection settings (δchord 0.25 mm, δintersection 1 µm, δone-step 10 µm).
- FLUKA `STEPSIZE 1 cm` everywhere.
- G4 union-chain rebuild of multi-unions; ~130 stuck-track pushes per decay; one aborted event (cut s1).
- FLUKA `MUMUPAIR` / `ELECTNUC` vs G4 electro-nuclear (G4 W electro-nuclear cross section is low, which would push G4 the other way).
- Black-hole list (7 FLUKA black holes, aux `FlukaBlackHole`).
- Region-to-field assignment (73 field-flagged regions in `beamline/field_table.txt` vs the input's MGNFIELD / ASSIGNMA field flags).

## Steps

1. **Read first:** `phase0/CELERITAS_BIB_LOG.md` Q17–Q24; `include/BeamlineMode.hh`, `src/BeamlineMode.cc`, `src/BibSource.cc`; both run scripts and analysis scripts (below).

2. **Mechanism test for H1, single particles (local, minutes).** Take a few loud decays and fire their e⁺ through the beamline with showers off. FLUKA's verbose source gives exact kinematics: SOURCE WHAT(1) = 1 writes `fort.84` with a "Particles in stack" block per event (id 4 = e⁺: total energy in GeV, position, direction cosines). Example: `beamline/fluka_src_ref/bibsrc001_fort.84`.
   - For each e⁺, record where it first enters non-vacuum material (z, region) and its energy there.
   - Compare: Geant4 without SR; Geant4 with SR; FLUKA with SR; FLUKA with SR disabled (`SYRASTEP … WHAT(3) = -1`).
   - For FLUKA, the source-only trick from `fluka_src_ref/bibsrc.inp` (10 TeV EMFCUT) kills secondaries but also the e⁺, so use a BXDRAW on the primary instead.
   - Also record the SR energy emitted, and where the SR photons hit.
   - **Geant4 SR implementation:** add `G4SynchrotronRadiation` to e± behind an opt-in env var such as `G4FLUKA_BEAMLINE_SYNRAD=1`. Restrict it to vacuum volumes with a field, as FLUKA does, and use FLUKA's 100 keV emission threshold if possible. Look at Geant4's own SR example (`extended/field/field04` / `G4SynchrotronRadiation` docs) for the setup.
   - Outcome: does SR move the impact points and energies enough to plausibly explain a 2–4× in-time fast-neutron difference?

3. **Paired-decay comparison (local, the main test).** This removes the source-sampling noise.
   - Run FLUKA with SOURCE WHAT(1) = 1 (verbose) to get each decay's e⁺ from `fort.84`.
   - Replay exactly those e⁺ in Geant4 through a list-reading primary option (new, e.g. `G4FLUKA_BEAMLINE_PRIMARIES=<file>`; position, direction, energy and time relative to the crossing as in BibSource).
   - Compare `DET_LAT` energy decay by decay (G4 − FLUKA per decay, and the ratio of sums), with Geant4 SR off and on.
   - Reuse `beamline/fluka_bib_timing/run_one.sh` and `beamline/runs/budget/run_one.sh` as templates, in new run directories.
   - Note: same-seed Geant4 replay is not fully reliable (Q22), so each pair must come from the list, not from seeds.

4. **Where the extra neutrons come from (only if step 3 still shows a gap).**
   - Maps of `DET_LAT` entry points (z, r) and arrival time for in-time n > 1 MeV, both codes.
   - Energy per decay vs decay z; which decays are loud, and the e⁺ energy of each.
   - If needed, ancestry: in Geant4, the creation volume of entering neutrons (vertex logical volume); in FLUKA, carry production region and position through the user stack variables (ISPUSR/SPAUSR).

5. **Statistics (OSPool, ask first).** Once the setup is matched: a few thousand decays per code, ideally paired. Cost: FLUKA ≈ 100 s/decay, G4 ≈ 56 s/decay (more with SR).
   - FLUKA packaging: `fluka_bibtime.x` + input + `TRAJb.dat`.
   - Geant4 packaging: the beamline binary + GDML + field table + TRAJb. Stage as in `phase0/binaries/` + `run_g4_job.sh`. Scratch is not visible on workers.
   - Turn the per-step timers off for timing (`G4FLUKA_TIMEBREAKDOWN`, `G4FLUKA_BEAMLINE_TIMING`).

6. **Redo the timing with the matched setup (local, 4 × 25 per arm):**
   - G4 + interface `cut` and router-mimic `k6` arms, with SR on and timers off;
   - the new k6/cut ratio → Celeritas cap;
   - against the FLUKA 99.5 s/decay.
   - Notes: SR photons above 6 MeV stay on Geant4 under the router. Celeritas has no SR, but that only matters for sub-threshold e±, which is negligible. Update Q21/Q23 numbers in a new Q entry; don't edit the old entries.

## Existing setup

**Geant4 + interface, beamline mode** (reference `beamline/runs/budget/run_one.sh <cut|k6> <seed> [n]`):
- Binary: `build_g4v114u_celer_gcut/g4fluka`, a diagnostic build with `G4FLUKA_GAMMACUT_KEV` and `G4FLUKA_KILLBELOW_MEV`. Runs in the osgvo-el9 apptainer with the LCG_110a view and `fluka4-5.2`.
- Env: `G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=pr119 G4FLUKA_PHOTONUC=fluka CELER_DISABLE=1 G4FLUKA_GAMMACUT_KEV=100`.
- Beamline inputs: `G4FLUKA_BEAMLINE_GDML=…/lattice_fix/mucoll_mdi_lattice_v0p8.gdml`, `G4FLUKA_BEAMLINE_FIELD=beamline/field_table.txt`, `G4FLUKA_BEAMLINE_TRAJ=…/bib_daniele/…/fluka_inputs/run/TRAJb.dat`.
- Macro: 100 keV cuts set after init, NRESP71 on, `deexcitationIgnoreCut false`. See the script.
- Outputs:
  - `BIB_hits_BIB_mu+.csv`: event, decay, pdg, parent_pdg, ekin_GeV, x/y/z_cm, cx/cy/cz, t_ns, prompt;
  - `BIB_decays_*.csv`;
  - `RunTiming_*.csv`;
  - `BIB_time_*.csv`: per-step time by volume / material / class.
- Conditioned decays for single-event studies: `G4FLUKA_BEAMLINE_ZWINDOW`, `G4FLUKA_BEAMLINE_EMIN_GEV` (`beamline/runs/display/window.sh`).

**FLUKA** (reference `beamline/fluka_bib_timing/run_one.sh <seed> [n]`):
- Executable: `fluka_bibtime.x`, built from Daniele's source and `usrglo.f` plus `mgdraw_detlat.f`. The MGDRAW dumps `DET_LAT` entries as text: NCASE JTRACK EKIN[GeV] x y z t[s] zdecay. Rebuild with `fff` + `lfluka -m fluka`, with fluka4-5.2/bin on PATH.
- Input: `bibtime.inp` = the production input with START changed.
- Output: `runs/s<seed>_n<N>/bib001_DET_LAT_hits.txt`.

**Analysis:**
- `beamline/fluka_bib_timing/analyze_fluka_time.py`: timing, and entries per decay by species.
- `beamline/fluka_bib_timing/compare_detlat_energy.py`: energy per decay by species, in time and all times, with bootstrap.
- `beamline/runs/budget/analyze_budget.py`: G4 time budget.

## Report back

- Log entries Q25+ in `phase0/CELERITAS_BIB_LOG.md`.
- A short summary for the user covering:
  - what caused the gap;
  - the matched-setup `DET_LAT` comparison;
  - the corrected time per decay, Celeritas cap and FLUKA ratio;
  - whether the poster wording needs to change.
- Update memory: `beamline-time-budget.md` and its MEMORY.md line.
