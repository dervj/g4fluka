# BIB validation campaign (OSPool): FLUKA vs matched Geant4 + interface at DET_LAT

> **Terminology (2026-12-02):** decays are split by decay position into **near** (z ≥ −50 m, 22.91% of decays) and **far** (z < −50 m). Earlier text called these "hot" and "cold"; file, list and arm names keep that spelling (`prim_hot*.csv` = near, `prim_cold.csv` = far, `*_hot` / `*_cold` runs and outputs).

Status: **done 2026-12-01** (campaign `bibval1`, 100/100 jobs; clusters 43742235 G4, 43742236 FLUKA, 43755897 G4 retries). Result: `phase0/CELERITAS_BIB_LOG.md` Q28. Context:
`phase0/CELERITAS_BIB_LOG.md` Q24–Q26.

## Question

Does matched G4 + interface reproduce the FLUKA BIB production simulation at the
detector boundary (DET_LAT), by species, in time (−5…15 ns) and late? This is
question 2 of `phase0/BIB_YIELD_GAP_HANDOFF.md`.

Q26 showed what limits the answer: per-decay DET_LAT energy has CV ≈ 4, because
it comes from rare GeV photonuclear bursts. 80 paired decays fix the energy ratio
only to about ±50%, so we need more decays.

## Design

- **Paired decays.** Both codes replay the same muon-decay e⁺ lists, sampled once
  from Daniele's TRAJb with the validated Geant4 BibSource (Q20, Q25). Decay *i*
  is the same e⁺ in both codes. Pairing narrows the counts to ±10% (Q26); it does
  not help the energy.
- **Stratified by decay z.**
  - Near: decay z ≥ −50 m, 22.91% of decays. This stratum carried about 85% of the
    DET_LAT energy in Q24.
  - Far: z < −50 m.
  - Both lists come from the same 200,000-decay sample (seed 20261201,
    `src_all.csv`).
  - `analyze_bibval.py` recombines the strata with weights 0.2291 / 0.7709. The
    result is an unbiased per-decay comparison, not just the near stratum.

| | decays per code | jobs per code | decays per job |
|---|---|---|---|
| Near (`prim_hot6k.csv`, lines 80–1679) | 1600 | 40 | 40 |
| Far (`prim_cold.csv`, lines 0–399) | 400 | 10 | 40 |

Near decays 0–79 were already run locally in the same configuration (Q26/Q27). They
can be pooled with `--include-local`, giving 1680 near decays.

## Configurations

- **FLUKA.** Daniele's production input (`fluka_bib_timing/bibtime.inp`:
  PHYSICS_DECAY, 100 keV e±/γ, SYRASTEP 1E-4, PHOTONUC incl. ELECTNUC/MUMUPAIR,
  fields, no time cut).
  - The only changes are the list source (`source_list.f`, SOURCE WHAT(1) =
    offset), START and RANDOMIZ, all via `list_sron.inp`.
  - User routines:
    - `mgdraw_origin.f`: DET_LAT entries plus origin;
    - `stuprf_origin.f`: creation and root tags, and the hard-root tally.
  - Executable: `fluka_list_org.x`.
- **G4 + interface, matched.** Binary `build_g4v114u_celer_syn2`, the CPU
  Celeritas build with Celeritas disabled in these jobs.
  - Physics: unified config with FLUKA photonuclear, FLUKA 100 keV e±/γ cuts,
    fields and black holes. The macro and environment are those of
    `yieldgap/run_g4.sh`.
  - `G4FLUKA_BEAMLINE_SYNRAD=1`: FLUKA SYRASTEP twin (Q25).
  - `G4FLUKA_BEAMLINE_STUCKKILL=15`: stops the navigator's run-time overlap check
    (Q26). In the local 80-decay run it killed 25 MeV per decay.
  - `G4FLUKA_BEAMLINE_ORIGIN=1`: creation and root tags plus the hard-root tally,
    the same definitions as FLUKA.
- **Seeds** depend only on stratum and offset, and are unique per job.
  - G4: 12345 + s, 67890 + 7s.
  - FLUKA: RANDOMIZ 5000 + s.
  - s = offset for near, 500000 + offset for far.

## Cost

CPU per decay, measured locally on near decays:

| | near | far |
|---|---|---|
| FLUKA | 75 s | ≈ 107 s (inferred from Q23's 99.5 s unbiased) |
| G4 + int matched | 52.8 s | ≈ 57 s (inferred from Q21's 55.9 s unbiased) |

- Total ≈ 57 CPU-h near + 18 CPU-h far ≈ **75 CPU-h, 100 jobs**.
- Each job runs 35–75 min on one core. FLUKA adds about 30 s of initialisation.

Resources:
- G4: 8 GB memory. Local peak RSS is 5.0–6.0 GB; the origin bookkeeping adds about
  4%. A memory hold (code 34) is released automatically with 1.5× the measured
  usage, up to 3 times.
- FLUKA: 2 GB memory (allocates 680 MB).
- Disk: 4 GB (G4), 8 GB (FLUKA: the full runtime with the JEFF-3.3 pointwise data
  that LOW-PWXS needs).

## Expected precision

With CV ≈ 4 per code, the ratio of near means from 1680 decays has about ±14% at
68%. The far stratum carries about 15% of the energy, so its larger relative error
adds little. Overall, expect about ±15% on the unbiased energy ratio, and a few %
on the counts.

Extending to ±10% needs about 3000 near decays per code. That is one more call of
`make_bibval_jobs.py` with `--hot 1680:1400 --cold 0:0` under a new campaign name;
the near list has 6000 decays.

## Verified before review

- `stage_bibval.sh` is deterministic: two runs give the same md5-prefixed names.
- `condor_submit -dry-run` expands correctly for both job lists: images,
  requirements, memory expression, OSDF inputs.
- Mock worker sandboxes ran `run_bibval_job.sh` inside the osgvo-el9 image from the
  staged files, for near and far, in both codes, 2 decays each. All exited 0 and all
  configuration checks passed.
  - The near outputs are identical to the local runs for the same decays: FLUKA
    origin file, and G4 hits vs `org_g4_sr1sk15`.
  - The far seeds are correct and distinct.
- `collect_bibval.py` → `analyze_bibval.py` ran end to end on those four outputs.

## Each job checks itself

Exit 4 means the configuration was not what this README says, judged from the logs.

- **G4:**
  - Geant4 11.4.2;
  - the interface active and FLUKA photonuclear on;
  - SR on, STUCKKILL 15, the right primaries list and offset;
  - 7 black holes, DET_LAT scoring, 14 lattice fields;
  - 100 keV e± and de-excitation respecting cuts;
  - Celeritas disabled;
  - RunTiming and decays counts equal to N;
  - hits and origin line counts equal.
- **FLUKA:**
  - SYRASTEP 1E-4 present and not disabled;
  - SOURCE offset applied and confirmed in the output;
  - DET_LAT region found;
  - run finished;
  - hits and origin line counts equal.

## Commands (after approval)

```bash
cd g4fluka/beamline/yieldgap/ospool
./stage_bibval.sh --osdf                  # copies 4 new files (~153 MB) to /ospool/.../flukastudy
./make_bibval_jobs.py bibval1             # re-checks md5 names on stage/ and OSDF
condor_submit bibval.sub JOBLIST=jobs/bibval1_g4.txt
condor_submit bibval.sub JOBLIST=jobs/bibval1_fluka.txt FLUKA=1
# when done:
./collect_bibval.py bibval1
python3 analyze_bibval.py bibval1 --include-local
python3 ../analyze_origin.py bibval1_fluka_hot,bibval1_g4_hot   # origin / hard-root tables
```

## Celeritas arm: `bibval1c` (prepared 2026-12-26)

Handoff step 6 of `phase0/CELERITAS_BEAMLINE_HANDOFF.md`: G4 + interface + Celeritas
directly against FLUKA, on the decays of `bibval1`.

- **Same decays, inputs and seeds** as `bibval1`: `stage_bibval_celer.sh` reuses the
  bibval1 inputs tarball (`bibval_inputs_4a78d7f9bf27`), so GDML, field table and decay
  lists are byte-identical. Seeds depend only on stratum and offset, as before.
- **Near decays 0–1679 and far 0–399** (52 jobs × 40), including near 0–79, which
  bibval1 ran locally. The whole arm uses one binary; the local Celeritas runs of
  Q30–Q36 mixed patch v1 and v2.
- **Binary** `g4fluka114ucb_c005ac5e2a52` = `build_g4v114u_celer_bls2` (the Q30–Q36
  binary; source unchanged since except comments), with the Celeritas libraries
  `install-0.7.0-g4v1142-cpu-safety2` (ORANGE patch 0002). Celeritas on the host CPU,
  router 6/6/5 MeV, 64 slots.
- **Independent shower sample.** Celeritas cannot change DET_LAT output in expectation
  (Q30), and the Geant4 random sequence diverges at the first track handed to
  Celeritas. So besides Celeritas vs FLUKA, this arm is a second Geant4-side sample
  of the same e⁺, which tests how much of the bibval1 energy ratio (1.12) and its
  near/far split is shower-to-shower fluctuation.
- **Job checks** (exit 4 otherwise): everything of the g4 arm except "Celeritas
  disabled", plus Celeritas 0.7.0 active on CPU, patch 0002 active (0 of 211 world
  volumes without safety), router 6/6/5, solenoid field in Celeritas, Celeritas
  DET_LAT SD, 7 black holes in Celeritas. The summary keeps the `[celer-router]` and
  `[celer-beamline]` counters, and `celeritas.out.json` is kept.
- **Cost:** about 48 CPU s per unbiased decay (Q32) → about 28 CPU-h, 35–60 min per
  job. Memory as the g4 arm (8 GB requested).

```bash
cd g4fluka/beamline/yieldgap/ospool
./stage_bibval_celer.sh --osdf               # copies 2 new files (~56 MB) to /ospool/.../flukastudy
./make_bibval_jobs.py bibval1c --codes celer --hot 0:1680 --cold 0:400
condor_submit bibval.sub JOBLIST=jobs/bibval1c_celer.txt CELER=1
# when done:
./collect_bibval.py bibval1c
```

Analysis: pair `bibval1c_celer_{hot,cold}` with `bibval1_fluka_*` and `bibval1_g4_*`
(near 0–79: `fl_sron`, `g4_sr1sk15`), recombined with W_hot = 0.2291.

## Not covered by this campaign

- **Celeritas on a GPU.** The `bibval1c` arm runs Celeritas on the host CPU, which
  has the same physics as the GPU build (slab check: 1.000). GPU jobs need the CUDA
  build with patch 0002 and a device black-hole action (handoff step 5).
- **μ⁻ beam and other BIB sources** (pairs, halo): the campaign is μ⁺ decays only,
  as in the FLUKA production input.
- **The timing redo** (Q21/Q23 with SR + STUCKKILL=15) runs locally, as handoff
  step 6.
