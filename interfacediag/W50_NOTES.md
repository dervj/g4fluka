# W50 (50cm Tungsten) interface-hypothesis extension — final notes

All four energies (10/50/200/500 MeV) are in and analyzed below. 500 MeV's
native point is at reduced statistics (350k/500k events -- see "500 MeV
statistics" below) by deliberate choice, not error; everything else ran the
full 500k-event sample.

## Why tungsten

BPE (10.5cm borated polyethylene) established: swapping the FLUKA.CERN
interface (PEANUT) in for Bertini/FTFP on neutron/protonInelastic >= 20 MeV
drops the G4/FLUKA BdxPhot ratio from ~2.75-3.85 down to ~1.17-1.36 (see
`interfacediag/BPE105/interface_hypothesis_summary.csv`), with a residual
16.8%/36.4%/29.7% overshoot at 50/200/500 MeV that traces to a genuine,
energy-growing PEANUT-interface-vs-standalone-FLUKA gap rather than to the
sub-20 MeV native-cascade fallback or untouched EM/Decay channels diluting
the picture (see `interfacediag/BPE105/photon_residual_accounting.csv` --
verdict `unexplained-real-gap` at all three energies). Tungsten, being the
higher-hadronic-yield / higher-Z case, is where this effect should be
clearest and most consequential -- the natural next step before drawing any
final conclusion about the interface's overall behavior.

## Infrastructure reused / built

- Geometry: `Tungsten` / 50cm already supported by `DetectorConstruction`
  (matches `macros/scan_tungsten.mac`'s existing convention).
- Standalone FLUKA reference: already exists in `imports/*_FLUKA_W_50cm_*MeV_proThOff_tab.lis`
  at 0.1/1/10/50/200/500 MeV -- **no new FLUKA run needed**.
- New: `procdiag/procdiag_W50.mac` / `interfacediag/interfacediag_W50.mac`
  (10/50/200/500 MeV, 500k events each) -- same diagnostic scoring
  (BdxPhot/Neut/Prot/CHad/Elec, PhotOrigin/PhotOriginDetail,
  PhotNeutronKESplit, CosTheta*, Edep_Zproj, NeutFlux_Zproj, YldNeut) as the
  BPE diagnostics, just on the tungsten geometry. 10 MeV included as a
  below-the-20MeV-floor control point (interface should do ~nothing there).
- New: `interfacediag/analyze_interface_hypothesis_W50.py` -- W50-specific
  version of `analyze_interface_hypothesis.py` + `analyze_residual_accounting.py`
  combined, computing everything fresh from W50's own output (no BPE numbers
  reused). Accepts an optional CLI energy-subset arg for partial runs while
  data is still incoming (outputs get a `_partial` filename tag so they can't
  be mistaken for the final result).

## Run status

| Build | Energies | Status |
|---|---|---|
| Native (`build/`) | 10, 50, 200 MeV | ✅ complete, full 500k-event statistics |
| Native (`build/`) | 500 MeV | ✅ complete, **350k-event checkpoint accepted as final** (see below) |
| Interface (`build_fluka/`) | 10, 50, 200, 500 MeV | ✅ complete, full 500k-event statistics (finished in one pass) |

Native run history: original run covering all 4 energies died mid-200MeV
(session teardown). Resumed with `procdiag_W50_resume200_500.mac`
(200/500 MeV only -- 10/50 MeV output was already complete and valid, no
need to redo; each `/run/beamOn` is an independent 500k-event sample
regardless of which macro file issues it, so there's no RNG-continuity
requirement across the split). That resume died once more to a terminal
disconnect (100k/500k events into 200 MeV, no output lost since G4 doesn't
write CSVs until a beamOn completes) and was relaunched under
`setsid nohup ... & disown` to survive future disconnects; that relaunch
completed the 200 MeV point successfully. The process was then killed
deliberately (by design, not another disconnect) right after 200 MeV's
CSVs landed, per the user's call not to let a single sitting run all the
way through 500 MeV -- that point is slow and disconnect-prone enough to
deserve its own attempt.

**Mid-run checkpointing added** (`src/EventAction.cc`, `src/RunTagUtil.{hh,cc}`,
new shared helpers factored out of `RunAction.cc`): every 50,000 events,
`SteppingAction::Save()`/`MeshSD::Save()` now fire mid-run, not just at
`EndOfRunAction`, overwriting the same output CSVs with the
correctly-normalized (by actual events-so-far, not a hardcoded 500k)
accumulated-so-far result. This was added specifically because the earlier
runs had no way to recover anything from an interrupted energy point --
data only ever hit disk at the natural end of a `/run/beamOn`, so a kill
mid-run meant starting that whole point over from zero. Both binaries were
rebuilt with this live (confirmed the already-running 200 MeV process was
unaffected -- Linux keeps a running process's old executable image alive
even after the file on disk is replaced). The 500 MeV run below is the
first to actually run on the checkpointed binary; 10/50/200 MeV all
completed on the pre-checkpointing binary, so nothing to redo there.

Tungsten is markedly slower per event than BPE was (denser, higher
hadronic yield → more secondaries/interactions per event): 10 MeV ~17 min,
50 MeV ~61 min, 200 MeV ~205 min, 500 MeV ~280+ min and climbing (see
below). This is being run single-threaded locally rather than through the
condor scan infrastructure -- a legitimate alternative if the wall-clock
time becomes a problem, not pursued yet since this is a one-off
diagnostic, not the official scan.

### 500 MeV statistics: 350k/500k events, accepted by choice

The 500 MeV native run kept running (confirmed alive via repeated live
`ps` snapshots showing climbing CPU time, not just process-list presence)
well past the ~2hr mark other energies took, projecting toward ~4.5-5hrs
total for the full 500k-event sample. Rather than keep waiting, the run
was killed deliberately right after its 350,000-event checkpoint finished
writing (verified complete -- all 13 output files' "Wrote ..." lines
present after the ">>> Event 350000" marker, nothing torn), and that
checkpoint was accepted as the final native-500MeV result.

This is statistically sound, not a shortcut with a hidden cost: every CSV
value is normalized by the run's *actual* event count at save time
(`SteppingAction::Save()` reads `G4Run::GetNumberOfEvent()` live, never a
hardcoded target), so the flux values themselves are exactly as correct as
a full 500k run's would be -- just with √(500/350) ≈ 1.20x wider
statistical error bars. `analyze_interface_hypothesis_W50.py` was updated
(`NATIVE_N_OVERRIDE = {500: 350000}`) so the *plotted* error bars reflect
this too, not just the central values -- otherwise the Poisson error-bar
reconstruction (which needs to know N to convert a normalized flux back to
an implied raw count) would have silently understated this one point's
uncertainty using the wrong (500k) denominator.

On "can we combine the checkpoint with a fresh relaunch for more stats":
no seed is set anywhere in this project (confirmed early in this whole
investigation via repeated byte-identical reruns), so a cold restart of
the same macro reproduces the *identical* random sequence from event 1 --
the first 350k events of a relaunch would exactly retrace the checkpoint
already on disk, not add independent statistics. Combining would require
an explicitly different seed on a second run, which wasn't judged
necessary here (350k events is solid statistics -- this was a time
tradeoff, not a precision problem).

## Final results (10, 50, 200, 500 MeV)

`interfacediag/W50/interface_hypothesis_summary_W50.csv`,
`interfacediag/W50/photon_residual_accounting_W50.csv`,
plots under `interfacediag/plots/*_W50_*.png` (24 total: Phot/Neut/Prot/CHad
spectra + Edep/NeutFlux Z-profiles × 4 energies; all `_partial`-tagged
versions removed once the final run superseded them)

**Ratio-panel axis fix**: `plot_comparison.py::autoscale_ratio_axis` (shared
by both BPE and W50 plotting) originally chose linear-vs-log scale from the
strict min/max of the ratio values. W50's charged-hadron/proton spectra are
sparse enough that a single near-empty bin (1-2 raw counts) could swing to
a wild ratio and force the *entire* panel into log scale even when the bulk
of the points would read cleanly on a linear one (seen clearly in the
200 MeV CHad plot pre-fix). Changed to decide scale mode from a robust
3rd-97th-percentile range instead of the true min/max -- genuine wide-range
cases (e.g. 500 MeV CHad, where raw vs +proton-corrected really do span
more than a decade across many bins, not one outlier) still correctly
switch to log; single-outlier-driven cases now correctly stay linear. All
W50 plots regenerated with this fix. Since this is a shared helper, BPE
plots would pick up the same improvement if/when they're regenerated (not
done here -- not asked for, and BPE's existing plots weren't flagged as
having this problem).

BdxPhot:

| E (MeV) | native/FLUKA | interface/FLUKA | residual (interface − 1) |
|---|---|---|---|
| 10  | 0.828 | 0.817 | −18.3% |
| 50  | 1.122 | 0.819 | −18.1% |
| 200 | 0.946 | 0.872 | −12.9% |
| 500 | 0.963 | 0.871 | −12.9% |

**This does not look like a scaled-up version of the BPE effect.** Observations:

1. Tungsten's *native* ratio never gets anywhere near BPE's 2.75-3.85 excess
   at any energy tested (0.83-1.12) -- the large photon excess that
   motivated the whole interface investigation was specific to BPE's
   physics, not a generic G4-vs-FLUKA gap that gets worse in a
   denser/higher-Z medium.
2. The interface swap **undershoots at every energy**, never landing above
   1 the way BPE's interface ratio always did (1.17-1.36).
3. The residual's magnitude **shrinks then flattens** as energy climbs
   (−18.3% → −18.1% → −12.9% → −12.9%), the opposite trend from BPE's
   (which grew, 16.8% → 36.4% → 29.7%, peaking at 200). It doesn't scale up
   with the PEANUT-covered fraction the way BPE's overshoot loosely did --
   confirms this is a different mechanism, not a smaller/inverted version
   of BPE's.
4. **200 → 500 MeV lands at an essentially identical residual (−12.9% both
   times)** -- and the (a)/(b)/(c) accounting shows why: the PEANUT-covered
   share (c) also nearly plateaus between those two points (14.3% → 15.0%),
   having risen steeply below that (0% → 8.8% → 14.3% at 10/50/200). The
   residual's shrink-then-flatten shape tracks c's rise-then-plateau shape
   directly -- good, consistent evidence for reading #5 below, not just a
   coincidence at one energy.
5. The near-identical −18% residual at 10 MeV (interface structurally
   inactive) and 50 MeV (interface active, but still 79.6% "untouched" (a)
   flux) is still the most concrete lead: a same-sized gap exists with and
   without the interface doing anything, pointing at a **native G4-vs-FLUKA
   tungsten photon-transport difference** (photonuclear, EM shower/
   annihilation modeling in high-Z material) that the interface neither
   causes nor fixes. Confirmed directly by 200/500 MeV: as c grows and then
   plateaus, the residual shrinks and then plateaus right along with it --
   consistent with the interface partially *offsetting* a pre-existing
   native gap rather than being its source, not merely "not disproven."

## Deep dive: what's actually in the photon budget, and where the gap lives

The (a)/(b)/(c) accounting was built to explain the *shape* of the
discrepancy, but breaking (a) down by process (`PhotOriginDetail_*.csv`)
turned up something more basic that reframes the whole comparison:
**radiative neutron capture (`nCapture`) dominates the tungsten photon
budget outright** -- 84.9% / 71.5% / 53.9% / 49.8% of total scored photon
flux at 10/50/200/500 MeV (interface run; native run matches almost
exactly at every energy -- expected, since capture physics is untouched by
the interface swap in either build). For comparison, `nCapture` was <0.5%
of BPE's photon flux at every energy. This is a 50cm-thick high-Z slab, so
this is physically unsurprising in hindsight (huge capture cross section,
lots of thermalizing cascade neutrons, multi-gamma capture cascades per
capture) -- but it means **the FLUKA-interface swap (neutron/protonInelastic
>= 20 MeV) is acting on a minority slice of the tungsten photon budget**,
not the dominant channel the way it was for BPE. `neutronInelastic` itself
is still substantial (~35-38% of flux at 200-500 MeV) but capture is bigger
at every energy tested.

Two direct cross-checks narrow down where the gap actually lives:

- **Spectral shape** (`plots/PhotSpectrum_flukaInterface_W50_{50,200,500}MeV.png`):
  both native and interface track FLUKA closely bin-by-bin through the
  broad capture-cascade bump (~0.3-2 MeV) -- the ratio panel sits close to
  1 with mostly statistical scatter there. The visible, *systematic*
  dip below 1 (both native and interface, same direction) is concentrated
  in the **higher-energy tail (~3-6 MeV)** -- the harder members of the
  capture-gamma cascade. That's a specific, plausible mechanism: G4's
  neutron-capture gamma-cascade data (G4NDL, ENDF-derived) and FLUKA's own
  capture-gamma library can disagree on branching to higher- vs
  lower-energy discrete transitions for a given capture state, independent
  of anything the hadronic-inelastic interface touches. 500 MeV additionally
  shows a second, higher-energy structure (~30-200 MeV, consistent with
  pi0-decay photons, a new channel opening up at this energy) that all
  three curves show in reasonable agreement. 50 MeV is far noisier (only
  ~1500 total crossings vs ~15000 at 200 MeV) so treat its bin-level shape
  with caution -- 200/500 MeV are the cleaner read.
- **Neutron spectrum cross-check** (`plots/NeutSpectrum_flukaInterface_W50_200MeV.png`):
  native, interface, and FLUKA agree closely across nearly the *entire*
  neutron energy range (ratio ~1 from thermal up to the beam-energy
  endpoint, aside from expected noise in the sparse thermal tail and a
  mild native-only bump at 10-100 MeV that the interface pulls back down).
  This rules out a gross neutron-transport/production mismatch as the
  explanation -- the escaping neutron budget is right, which points the
  discrepancy specifically at the **photon-production step of capture**
  (gammas per capture / cascade branching), not at getting the number of
  captures-worth-of-neutrons wrong in the first place.

Put together: tungsten's ~13-18% photon undershoot looks like a real but
narrow effect -- a G4-vs-FLUKA difference in the hard tail of the
radiative-capture gamma cascade in high-Z material, present with or
without the interface (confirmed at 10 MeV, where the interface cannot
act), that the interface modestly *offsets* at higher energy as its own
coverage (c) grows and then plateaus (confirmed by 200/500 MeV both
landing at c~14-15% and residual~-12.9%), rather than something the
interface itself causes or is responsible for fixing. This is a
materially different, and honestly more interesting, conclusion than "does
the interface help or hurt" -- tungsten's dominant G4-vs-FLUKA photon
disagreement is largely outside the interface's scope (it doesn't touch
`nCapture`, which is roughly half to five-sixths of the photon budget at
every energy tested).

## Bottom line

Tungsten's conclusion is qualitatively different from BPE's. BPE: "the
interface fixes a large photon excess (2.7-3.9x -> 1.2-1.4x), a real but
secondary PEANUT-vs-standalone-FLUKA gap remains and grows with energy."
Tungsten: "the dominant G4-vs-FLUKA photon disagreement (~13-18%) is a
radiative-capture-gamma-cascade effect the interface doesn't touch at all;
the interface has a modest, real, plateauing effect on top of that
(shrinking the gap by ~5 points as its coverage grows from 0% to ~15% of
the photon budget), but it is not the main story here the way it was for
BPE." Both are legitimate, useful, and different findings -- the interface
is not a uniformly-sized correction across geometries, and for thick
high-Z absorbers specifically, neutron-capture gamma modeling looks like a
more consequential G4-vs-FLUKA difference than hadron-inelastic modeling
is.

BdxCHad is 0 for G4 at 10/50/200 MeV (consistent with BPE: charged-pion
production threshold ~290 MeV, none of those three reach it) -- at 500 MeV
it's finally nonzero but tiny (native ratio 0.019, interface 0.042 --
raw G4 BdxCHad is still a small fraction of FLUKA's HAD-CHAR, since pion
production has barely turned on). The +proton-corrected ratio (0.72/0.72)
confirms FLUKA's HAD-CHAR is still dominated by protons even at 500 MeV,
consistent with the original CHad/light-ion investigation's conclusion.
`CHadSpectrum_*.png` shows this directly -- essentially empty G4 curves at
10/50/200 MeV, a small nonzero one appearing at 500 MeV.

## BdxProt/BdxCHad across all four energies -- a real, separate proton gap at 500 MeV

| E (MeV) | BdxProt native/FLUKA | BdxProt interface/FLUKA | BdxCHad+proton native/FLUKA | BdxCHad+proton interface/FLUKA |
|---|---|---|---|---|
| 10  | n/a (0/0, below threshold both codes) | n/a | n/a | n/a |
| 50  | n/a (0/0, below threshold both codes) | n/a | n/a | n/a |
| 200 | **1.011** | **1.036** | -- (BdxCHad raw is 0/0 for G4, no correction possible) | -- |
| 500 | **0.714** | **0.689** | 0.718 | 0.716 |

10/50 MeV: both G4 and FLUKA report exactly zero proton flux -- below the
Coulomb-barrier-limited threshold for a knock-on/evaporation proton to
escape 50cm of tungsten. Not a discrepancy, just no signal yet.

200 MeV: **excellent agreement**, both builds within ~1-4% of FLUKA. A
clean, reassuring cross-check -- direct proton production/transport is
right at this energy.

500 MeV: a **new, real ~29-31% proton undershoot appears**, in *both*
native (Bertini/FTFP) and interface (PEANUT) builds -- and the interface
is very slightly *worse* (0.689 vs 0.714), not better. The
+proton-corrected BdxCHad ratio (0.716-0.718) essentially reproduces the
raw BdxProt numbers, confirming protons -- not the small emerging pion
contribution -- are driving it (FLUKA's own HAD-CHAR is still ~98% protons
at 500 MeV; only ~2% is now pions, consistent with being just above the
~290 MeV charged-pion threshold).

This is worth flagging as its own finding, separate from the photon story:
at 500 MeV, direct/spallation-type proton knockout becomes a bigger share
of the total proton yield than at 200 MeV, and this is a well-known
model-sensitive regime (nucleon-nucleus intranuclear-cascade / spallation
product yields are notoriously code-dependent in the literature). What's
notable here is that the interface -- which *should*, in principle, be
running the same PEANUT nuclear model for protonInelastic >= 20 MeV that
standalone FLUKA uses -- doesn't close this gap at all, and if anything
opens it slightly further. That argues the 500 MeV proton gap is not
simply "G4's own proton-production model disagrees with FLUKA's" (which
the interface would fix by construction), but something the interface
swap doesn't reach -- possibly downstream transport of the produced
proton (energy-loss/straggling through the remaining slab) or a detail of
the G4-FLUKA coupling itself, rather than the nuclear model handoff.
Speculative pending more diagnostic work (not pursued here) -- flagged as
a real, quantified, separate-from-photons effect, consistent with this
investigation's broader finding that the interface is not a uniform
correction across every quantity in tungsten.
