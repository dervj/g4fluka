# 500 MeV proton-undershoot diagnostic — RESOLVED

**Resolved 2026-08-11 — see `interfacediag/W50_PROTON_UNDERSHOOT_500MEV.md`
for the full findings.** Headline: the deficit is production-side (already
present at the vertex, before transport), driven by PEANUT branching into
pion-producing channels ~21% more often than Bertini/FTFP above the ~290
MeV pion threshold — a rough energy/multiplicity balance check shows the
extra pion yield accounts for ~90% of the hard-proton shortfall.

This document is kept below as a historical record of the task brief and
the pause/resume mechanics (in case a similar diagnostic is needed again),
not as a pending item.

---

Originally paused mid-run at the user's request (2026-08-10, not out of
time budget or a problem — just deferred), then resumed and completed
2026-08-11.

## Task

Distinguish two hypotheses for the ~29-31% BdxProt (proton spectrum)
undershoot vs. FLUKA seen in both G4 builds at 500 MeV (not present at 200
MeV, which matches FLUKA closely: native/FLUKA=1.011, interface/FLUKA=1.036
vs. 500 MeV's native/FLUKA=0.714, interface/FLUKA=0.689):
- **Production/nuclear-model** (leading hypothesis): PEANUT vs. Bertini
  branch differently into pion-producing channels once the free-nucleon
  pion threshold (~290 MeV) opens, depleting the leading-proton population
  at the vertex. Supported context: the existing `PhotOrigin_*` Decay
  bucket already shows pion production switching on at 500 MeV and being
  noise-level at 200 MeV.
- **Downstream transport/coupling** (alternative): the deficit arises
  after production (dE/dx/range effects over more slab thickness, or an
  interface production→transport handoff artifact).

## What's done

1. **Task 3 (interface-engagement sanity check) — answered, no simulation
   needed:**
   - `protonInelastic`'s FLUKA model (`FLUKANuclearInelasticModel`) has
     **no artificial energy floor** —
     `PhysicsListFluka::ReplaceInelasticWithFLUKA(..., hpCutoverBelow20MeV=false)`
     for protons never registers an HP fallback model, and the FLUKA model
     itself never overrides `G4HadronicInteraction`'s default min energy.
     So every `protonInelastic` collision, at any energy, goes through
     PEANUT in the interface build — structurally, there is no gap to fall
     back from for protons.
   - `neutronInelastic` splits cleanly at the intended 20 MeV floor
     (pre-existing mechanism, `PhotNeutronKESplit_*.csv`).
   - The existing full-statistics 500 MeV interface run's `.err` log
     (`interfacediag/W50/interfacediag_W50.err`) is completely empty —
     zero exceptions/warnings across the whole 4-energy scan including 500
     MeV. No evidence of an unexpected/non-floor fallback path.

2. **New SteppingAction instrumentation**, built cleanly into both
   `build/` and `build_fluka/` (no warnings), smoke-tested at 500 events on
   both builds:
   - `VertexProt_<tag>.csv` — KE-at-creation of every proton secondary from
     a `protonInelastic`/`neutronInelastic` step, anywhere in the geometry
     (i.e. "before further transport"). Raw per-primary production count
     (dN/dE), NOT area/weight-normalized like `BdxProt` — compare shape/
     ratios only, not absolute normalization, against `BdxProt`.
   - `BdxProtRaw_<tag>.csv` — unweighted (no 1/cosTheta) companion to the
     existing boundary-crossing `BdxProt`, same convention as `VertexProt`
     so the two are directly comparable (a clean survival-fraction check).
   - `VertexProtSummary_<tag>.csv` — vertex-proton totals split by
     producing process (`protonInelastic`/`neutronInelastic`) and by which
     model handled that collision (`FLUKA`/`NativeHP`, via the parent
     nucleon's KE at the collision vs. the 20 MeV floor — always `FLUKA`
     for `protonInelastic`, per point 1 above).
   - `PionYieldPerCollision_<tag>.csv` — every `protonInelastic`/
     `neutronInelastic` step counts as one collision; tallies total π±/π0
     secondaries produced by them, split `Above290MeV`/`Below290MeV`
     (approx. free-nucleon N+N→N+Nπ threshold) by the parent nucleon's KE
     at that collision. `pions_per_collision` = the key number to compare
     native vs. interface.
   - Smoke test (500 events, both builds) already shows the threshold
     logic working correctly: 0 pions in 48,531 sub-290 MeV
     `neutronInelastic` collisions vs. a clear non-zero rate (7.8%) in the
     629 above-290 MeV collisions — a good sign the instrumentation itself
     is sound before trusting the full diagnostic run.
   - Full diff: `src/SteppingAction.cc` / `include/SteppingAction.hh`
     (search "500 MeV proton undershoot" / "BdxProt undershoot" in the
     header comments for every touched block).

3. **New macros/run scripts** (500 MeV only, 50,000 events each — see
   "Why 50,000 events" below), writing into **new** directories so the
   existing full-500k-event published numbers
   (`procdiag/W50/BdxProt_G4_W_50cm_500MeV.csv` etc.,
   `interfacediag/W50/...`) are untouched:
   - `procdiag/protdiag500_W50.mac` + `procdiag/run_protdiag500_W50.sh` →
     writes to `procdiag/W50_protdiag500/` (native build)
   - `interfacediag/interfacediag_protdiag500_W50.mac` +
     `interfacediag/run_interfacediag_protdiag500_W50.sh` → writes to
     `interfacediag/W50_protdiag500/` (interface build)

## What's NOT done (this is the resume point)

Both runs were launched, ran for ~7 minutes each, and were killed cleanly
(no partial/corrupt output left behind — `W50_protdiag500/` dirs are empty,
ready for a fresh run) per the user's "not right now" call. **Nothing else
is blocking a resume.**

### Why 50,000 events (not the project's usual 500k)

Measured throughput on this machine: ~0.053 s/event for W 50cm @ 500 MeV
(native build; `/usr/bin/time -v` on a 5000-event run → 4:25.66 wall).
500k events would be ~7.4 hours for native alone — the new `VertexProt`/
`PionYieldPerCollision` tallies don't need to reproduce any existing
published number (unlike `BdxProt`, which this run also regenerates for
free but only for a self-consistent same-run survival-fraction check, not
as a replacement for the existing full-precision numbers) and already
showed strong statistics at just 500 events in the smoke test. 50,000
events (~44 min native, interface build not separately timed but expected
similar order) is a reasonable middle ground — 10x more than the project's
"mini" convention (5000 events), 10x less than "full" (500k). Revisit
upward only if 50k turns out too sparse on `BdxProtRaw` specifically (the
sparsest new quantity — the existing full-500k `BdxProt` has only ~890 raw
crossings total, so 50k events implies roughly ~89 expected).

### Resume commands

```bash
# Native (writes procdiag/W50_protdiag500/, ~44 min)
bash /scratch/jdervan/flukastudy/g4fluka/procdiag/run_protdiag500_W50.sh

# Interface (writes interfacediag/W50_protdiag500/, similar order)
bash /scratch/jdervan/flukastudy/g4fluka/interfacediag/run_interfacediag_protdiag500_W50.sh
```

Run both in the background in parallel (as was done before pausing) --
they don't share state. `.out` files show live "`>>> Event N`" progress.

### After both finish

1. **Vertex vs. boundary, native vs. interface**: load `VertexProt_*.csv`
   and `BdxProtRaw_*.csv` for both builds (same convention, both raw
   per-primary dN/dE — see `VertexProtSummary_*.csv` for the quick
   integrated-total version). If interface's vertex total is already
   measurably below native's vertex total (by roughly the same relative
   gap as the existing 0.714 vs. 0.689 boundary ratio, i.e. ~3-4% relative
   interface-vs-native), that's production-side, favoring the
   pion-competition hypothesis. If vertex totals match between builds but
   boundary (`BdxProtRaw`) totals still show the interface-worse pattern,
   that's downstream transport -- and since post-production transport code
   is identical between the two G4 builds, would mean the "interface
   slightly worse" result is more likely statistical noise than signal
   (flag this explicitly either way).
2. **If production-side**: pull `PionYieldPerCollision_*.csv`'s
   `neutronInelastic_Above290MeV` and `protonInelastic_Above290MeV` rows,
   native vs. interface. Test whether interface's `pions_per_collision`
   exceeds native's by roughly the magnitude needed to balance the
   observed proton deficit (rough energy/multiplicity balance, not exact
   conservation, per the task). Cross-check against the already-existing
   `PhotOrigin_G4_W_50cm_500MeV.csv` "Decay" bucket (both builds, already
   on disk in `procdiag/W50/` and `interfacediag/W50/`) as an independent,
   indirect corroboration.
3. Deliverable: CSV + plot in the same convention as
   `interfacediag/W50/library_confound_check.csv` and its plot (see that
   file for the format this project uses for a "decomposition" deliverable).

## Files touched so far (safe to build on, nothing needs undoing)

- `include/SteppingAction.hh`, `src/SteppingAction.cc` — new
  instrumentation (see point 2 above)
- `procdiag/protdiag500_W50.mac`, `procdiag/run_protdiag500_W50.sh`
- `interfacediag/interfacediag_protdiag500_W50.mac`,
  `interfacediag/run_interfacediag_protdiag500_W50.sh`
- `procdiag/W50_protdiag500/`, `interfacediag/W50_protdiag500/` — empty,
  ready-to-write output dirs
- `build/`, `build_fluka/` — both rebuilt with the new code, ready to run
  as-is (no rebuild needed to resume)
