# Tungsten (W50) library-confound check — ENDF vs. JEFF

Follow-up to `W50_HANDOFF_SUMMARY.md` / `W50_NOTES.md`. Motivating question:
is the tungsten capture-gamma photon undershoot (13-18%, concentrated in the
3-6 MeV hard tail) actually a **G4NDL(ENDF) vs. FLUKA(JEFF) nuclear-data
library mismatch** rather than a genuine G4-vs-FLUKA code/model difference?

**Bottom line: no.** Task 1 (confirm the production library) found that
FLUKA and the Geant4 install this project actually uses are **both running
JEFF-3.3** for tungsten neutron capture. There is no library confound to
remove. The planned Task 2 rerun (FLUKA on an ENDF variant) was skipped —
running it would no longer test the question it was designed to test — per
explicit sign-off; see "Decision" below. The genuine G4-vs-FLUKA
capture-gamma-treatment hypothesis (already the fallback in
`W50_HANDOFF_SUMMARY.md`) stands as the leading explanation.

## Task 1: confirming the production library (no simulation)

### FLUKA side: JEFF-3.3, confirmed

- `fluka4-5.2/data/neutron/` has **only `JEFF-3.3` installed** — no ENDF
  variant present on this machine's FLUKA install at all.
- The canonical `.inp` template
  (`fluka_reference/input/slab_neutron.inp.template`), confirmed
  byte-identical in physics content to `g4fluka3.inp` for **both** the BPE
  and tungsten/W50 cases (`fluka_reference/README.md`'s "Physics-identity
  check"), uses `DEFAULTS PRECISIO` and has an explicit `LOW-PWXS` card only
  for `HYDROGEN` (`h_polyethy`, BPE's bound-thermal S(α,β) treatment) — no
  explicit `LOW-PWXS` card for `TUNGSTEN`, `BORON`, or `CARBON`.
- That does **not** mean tungsten falls back to non-JEFF or group-wise
  data. Per the FLUKA manual's `LOW-PWXS` documentation:
  - *Note 1*: `DEFAULTS PRECISIO`/`NEW-DEFAults`/`DAMAGE` enable the
    pointwise low-energy neutron treatment **by default, for all
    materials** — not only ones with an explicit card.
  - `SDUM` (the database selector) **defaults to `JEFF-3.3`**.
  - *Note 8*: "The default subdirectory currently is a symbolic link to
    the JEFF 3.3 library."
  - So every material in this template, tungsten included, is pointwise
    JEFF-3.3 by default — confirmed further by the fact that JEFF-3.3 is
    the *only* pointwise library actually installed.

**Why JEFF ended up as the default** (per `fluka_reference/INSTALL.md`
step 4): it wasn't a deliberate "JEFF matched some reference better"
finding. JEFF-3.3 was installed because BPE's `h_polyethy` S(α,β) card
needed it, and JEFF-3.3 is simply FLUKA's factory-default pointwise
database. Its effect on tungsten (via the `DEFAULTS PRECISIO`
implicit-global-default mechanism) looks like an underappreciated side
effect of that install decision, not a considered choice — there's no
documentation anywhere in this project of an explicit JEFF-vs-ENDF
evaluation for the tungsten or BPE FLUKA reference specifically.

### G4 side: also JEFF-3.3 — this is the part that changes the picture

The task brief carried over an assumption from an earlier, separate BPE
library investigation: "Geant4's low-energy neutron data (G4NDL) is
derived from ENDF/B." That's true for *some* G4NDL versions, but **not**
for the one this project's G4 build actually uses:

- `g4fluka/build*/CMakeCache.txt` → `Geant4_DIR` points at the
  muoncollider CVMFS stack's Geant4 **11.2.0**, which bundles **G4NDL
  4.7** (`.../geant4-data-11.2.0-.../share/geant4-data-11.2.0/G4NDL4.7`,
  symlinked from the standalone `g4ndl-4.7` package). No `G4NEUTRONHPDATA`
  override exists anywhere in this project's scripts — this is the data
  set in effect.
- G4NDL4.7's own `README` states its cross sections and final states are
  carried over **unchanged from G4NDL4.6**, except for `ThermalScattering`.
- G4NDL4.6's own `README.old3` states explicitly: *"G4NDL4.6 neutron cross
  sections and final states have been obtained from JEFF-3.3. The previous
  release, G4NDL4.5, was based mainly on ENDF/B-VII.1."*
- Tungsten's capture data (`Capture/FSMF6/74_*_Tungsten.z`, the exact
  channel driving this whole investigation) is **not** among the small set
  of channels G4NDL4.6 kept from the older, ENDF/B-VII.1-based G4NDL4.5
  (those exceptions are limited to `IsotopeProduction`, `JENDL_HE`,
  `ThermalScattering`, `Inelastic/Gammas`, `Fission/FF`) — so it's part of
  the JEFF-3.3-derived set.
- A further, striking corroboration: FLUKA's own `JEFF-3.3/README.g4`
  (bundled inside the FLUKA JEFF-3.3 package specifically to explain how to
  set up the matching Geant4 side) cites the **same conversion authors and
  reference** (E. Mendoza, D. Cano-Ott, *IEEE Trans. Nucl. Sci.* 61 (2014)
  2357) as G4NDL4.6's own README. FLUKA's JEFF-3.3 pointwise library and
  G4NDL4.6/4.7's JEFF-3.3 data trace to the **same conversion effort**, not
  merely "two different implementations of the same named evaluation."

**Net finding**: in this investigation's actual G4 and FLUKA installs,
there is no ENDF-vs-JEFF split — both sides already draw on JEFF-3.3 for
tungsten neutron capture, via a closely related conversion pedigree. The
premise motivating this whole check does not hold here.

This also means the earlier BPE library investigation's "G4NDL is
ENDF-based" premise should be re-verified against *its own* G4 build
before its "run FLUKA on ENDF" conclusion is trusted for that investigation
too — flagged here, not resolved (out of scope; BPE isn't touched by this
task; see "Open follow-up" below).

## Decision: Task 2 (FLUKA-ENDF rerun) skipped

Presented this finding before committing to the multi-hour rerun + new
library install it implied. Explicit direction received: skip the rerun
and write up Task 1's finding rather than run a comparison that would no
longer test the G4-vs-FLUKA confound question (it would instead test
"how sensitive is FLUKA's own tungsten capture-gamma spectrum to JEFF vs.
ENDF as a library choice" — a different, secondary question). An
ENDF/B-VIII.0 FLUKA point-wise package
(`fluka_neutronstudy_old/neutron_libraries/fluka-pw-endf-viii0_1-0_all.deb`)
is already available locally if that secondary question is ever wanted.

## Task 3: decomposition (using existing data only)

`W50/library_confound_check.csv` — per energy, computed fresh from the
already-existing G4-native / G4-interface / FLUKA-JEFF W50 BdxPhot spectra
(no new simulation):

| E (MeV) | native/FLUKA-JEFF (full) | native/FLUKA-JEFF (3-6 MeV band) | interface/FLUKA-JEFF (3-6 MeV band) |
|---|---|---|---|
| 10  | 0.828 | **0.200** | 0.588 |
| 50  | 1.122 | **0.704** | 0.591 |
| 200 | 0.946 | **0.628** | 0.565 |
| 500 | 0.963 | **0.594** | 0.517 |

(Full-spectrum column reproduces `W50_HANDOFF_SUMMARY.md`'s published
native/FLUKA ratios to <0.05% — cross-checked in the CSV's own
`..._crosscheck_vs_handoff_pct` column, confirming the band-integral
methodology is consistent with the existing analysis.)

The 3-6 MeV band ratio is dramatically lower than the full-spectrum ratio
at every energy — G4-native undershoots FLUKA by **40-80%** specifically in
the hard tail, vs. the 4-17% (and even a >1 excess at 50 MeV) seen
full-spectrum. This is a much sharper, more quantitative confirmation of
`W50_NOTES.md`'s qualitative observation that "the systematic dip is
concentrated in the harder tail (~3-6 MeV)" — the hard tail alone accounts
for essentially all of the interesting structure; the bulk of the spectrum
(the ~0.3-2 MeV capture-cascade bump) tracks FLUKA much more closely, which
is exactly why the full-spectrum ratio looks so much milder.

See `plots/PhotSpectrum_library_confound_W50.png` for the overlaid
spectra (G4-native / G4-interface / FLUKA-JEFF, 3-6 MeV band shaded) across
all four energies — the FLUKA curve sitting visibly above both G4 curves
specifically inside the shaded band, at every energy, is directly visible.

## What this rules in / rules out

- **Ruled out** (for tungsten, in this investigation): an ENDF-vs-JEFF
  library mismatch between G4 and FLUKA as the explanation for the
  capture-gamma hard-tail undershoot. Both codes are on JEFF-3.3.
- **Still standing, now the leading hypothesis**: a genuine difference in
  how G4NDL's JEFF-3.3-derived tungsten capture final-state files
  (`Capture/FSMF6/74_*_Tungsten.z`) get sampled/transported by G4's own HP
  code vs. how FLUKA's internal capture-gamma treatment consumes the
  (same-evaluation, independently-converted) JEFF-3.3 pointwise data —
  i.e. a code/sampling-implementation difference downstream of a shared
  nuclear-data evaluation, not a data-source difference. Comparing G4NDL's
  own tungsten capture branching/final-state data against FLUKA's internal
  treatment directly (independent of any pointwise-library swap) is the
  next concrete step, as originally flagged in `W50_HANDOFF_SUMMARY.md`.

## Open follow-up (not acted on — flagged per scope)

The earlier BPE library-scan investigation's "FLUKA should run ENDF, not
JEFF, to match G4" conclusion assumed G4NDL is ENDF-based. Given this
task's finding that this project's actual G4 build (G4NDL 4.7) is
JEFF-3.3-based, that premise is worth re-checking against whichever G4
build the BPE investigation itself used before trusting its conclusion —
and, separately, before deciding whether to retroactively re-run any part
of the BPE reference set. Both are bigger decisions than this task's scope
(tungsten only) and deserve their own explicit go-ahead.

## Files

- `W50/library_confound_check.csv` — per-energy full-spectrum and 3-6 MeV
  band-integral ratios, library confirmation fields, ENDF columns marked
  `not_run` with reasoning in the `notes` column.
- `plots/PhotSpectrum_library_confound_W50.png` — 2×2 grid (one panel per
  energy), G4-native / G4-interface / FLUKA-JEFF overlaid, 3-6 MeV band
  shaded.
- `analyze_library_confound_W50.py` — generates both of the above from the
  existing W50 photon-spectrum CSVs (no new simulation; reuses
  `analyze_interface_hypothesis_W50.py`'s data loaders).
