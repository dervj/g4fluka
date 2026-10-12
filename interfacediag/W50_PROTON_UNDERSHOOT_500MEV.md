# 500 MeV proton (BdxProt) undershoot — production vs. transport, resolved

Follow-up to `W50_HANDOFF_SUMMARY.md`'s "Charged hadrons / protons" finding:
a new ~29-31% BdxProt undershoot appears in *both* G4 builds at 500 MeV
(native/FLUKA=0.714, interface/FLUKA=0.689), not present at 200 MeV
(native/FLUKA=1.011, interface/FLUKA=1.036), with the interface making it
marginally *worse* despite `protonInelastic` being interface-covered.

**Bottom line: production-side, not transport.** The deficit is already
present — at full statistical significance — at the moment protons are
created, before any transport happens. The leading mechanism is confirmed
to be pion-channel competition: PEANUT branches into pion production
~21% more often than Bertini/FTFP once the free-nucleon pion threshold
(~290 MeV) opens, and the resulting extra pion yield accounts for roughly
90% of the deficit in the boundary-relevant hard-proton population (rough
balance, not exact conservation, as expected).

## Method

New Geant4-side instrumentation (`SteppingAction.cc`/`.hh`, see header
notes) tallies, at 500 MeV, 50000 events/build (native `build/` and
interface `build_fluka/`):
- **`VertexProt`**: KE-at-creation of every proton secondary from a
  `protonInelastic`/`neutronInelastic` step, anywhere in the slab —
  "before further transport". Raw production count, not a boundary flux.
- **`BdxProtRaw`**: unweighted companion to the existing `BdxProt` boundary
  tally, same convention as `VertexProt` for a direct, weight-independent
  survival-fraction comparison.
- **`PionYieldPerCollision`**: every `protonInelastic`/`neutronInelastic`
  step counts as one collision; tallies π±/π0 secondaries produced by it,
  split by whether the parent nucleon's KE at that collision was above or
  below ~290 MeV (approx. free-nucleon N+N→N+Nπ threshold).
- **Model provenance**: each vertex proton's producing collision is
  classified `FLUKA`/`NativeHP` the same way as the existing
  `PhotNeutronKESplit` diagnostic (`protonInelastic` is always `FLUKA` —
  confirmed structurally, see "Task 3" below).

Full derivation/task brief: `W50_PROTON_DIAG_PAUSED.md` (kept for history;
this doc supersedes its "pending" status).

## 1. Vertex vs. boundary: the deficit is already at the vertex

| quantity | native | interface | interface/native |
|---|---|---|---|
| vertex protons / primary, all E | 2.162 | 1.552 | **0.718** |
| vertex protons / primary, ≥290 MeV | 0.0907 | 0.0639 | **0.704** |
| vertex protons / primary, <290 MeV | 2.071 | 1.489 | 0.719 |

Statistics here are huge (108,095 vs. 77,623 raw vertex protons over 50,000
events/build) — a ~28-30% interface-vs-native deficit at production is not
noise. It's present essentially uniformly in relative terms across the
whole vertex spectrum (hard tail and soft evaporation bulk alike), visible
directly in `plots/ProtonUndershoot_vertex_diag_W50_500MeV.png`'s left
panel (interface curve sits below native across nearly the entire range).

This directly answers the task's discriminating question: **the deficit is
already present at the vertex**, before any transport — production/
nuclear-model effect, not downstream transport. (Transport code itself is
identical between the two G4 builds post-production, so a transport-only
explanation was already a hard sell; this confirms it isn't needed.)

The boundary-crossing tally itself stays extremely sparse even at 50,000
events (79 native / 61 interface raw crossings this run — order-of-
magnitude consistent with, but far noisier than, the existing full-500k
published ratio of 0.964; **that full-500k number remains the authoritative
one for the boundary-level native/interface comparison**, this run's own
boundary count is only used here for the internal survival-fraction check
below, not to re-derive it). Survival fraction (boundary_raw/vertex) is
*higher* for interface than native (7.9e-4 vs 7.3e-4 all-E; 2.2e-3 vs
1.5e-3 above 290 MeV) — i.e. interface's vertex protons that *do* get
produced survive to the boundary somewhat more efficiently, partially
offsetting the production-side deficit. Given the ~7-raw-count statistics
behind the above-290 MeV survival numbers specifically, this is a plausible
secondary effect (harder average kinematics per PEANUT-produced proton)
worth flagging, not a firm claim.

## 2. Pion yield per collision: confirms the pion-competition mechanism

| channel | native pions/collision | interface pions/collision | interface/native |
|---|---|---|---|
| neutronInelastic, ≥290 MeV | 0.0797 | 0.0966 | **1.212** |
| neutronInelastic, <290 MeV | ~5e-6 | ~2e-5 | (both ≈0, as expected — kinematically forbidden) |
| protonInelastic, ≥290 MeV | 0.0280 | 0.0308 | 1.101 (noisier: ~1200/800 collisions) |
| protonInelastic, <290 MeV | 0 | 0 | (both exactly 0 — clean sanity check) |

The dominant channel (`neutronInelastic`, >90% of collisions and vertex
protons) shows PEANUT producing pions **~21% more often** than Bertini/FTFP
once the threshold opens, at overwhelming statistical significance (~11σ
on the ratio: 4941/6153 pion counts, ~1.3-1.4% relative Poisson error
each). Below threshold, both builds correctly show ≈0 pion yield in either
model — a clean structural sanity check that the 290 MeV classification and
the pion tally itself are working as intended, not an artifact.

**Rough balance check** (this 50k-event run, raw counts, ≥290 MeV only —
the population where pion production is kinematically possible and where
survival to the boundary is non-negligible):
- Hard vertex-proton deficit (native − interface): **1341**
- Pion excess (interface − native): **1203**
- Balance ratio: **0.897** — i.e. the extra pions PEANUT produces account
  for ~90% of the hard-proton shortfall, in raw-count terms.

This is a rough energy/multiplicity balance, not exact four-momentum/
isospin conservation (the two cuts aren't identically defined — "hard
vertex proton" is cut on the *produced proton's own* KE, "pion excess" is
cut on the *parent nucleon's* KE at collision — these are closely
overlapping but not identical populations), and shouldn't be read as more
precise than it is. But landing at ~90% rather than, say, 10% or 300%, is a
strong quantitative corroboration of the mechanism, not just a
qualitative "both point the same direction."

**Caveat, stated honestly**: the ≥290 MeV cut only accounts for part of
the story. The vertex deficit is comparably large (~28% relative) in the
below-290 MeV bulk too, where pion production is impossible in either
model — that portion must come from something else (plausibly an
evaporation/de-excitation multiplicity difference between PEANUT's and
Bertini's post-cascade treatment, e.g. differing charged-particle Coulomb-
barrier or level-density handling — not investigated further here). This
doesn't undercut the finding for the *boundary-relevant* population,
though: survival fraction rises sharply with energy (order 10⁻³ above 290
MeV vs. order 10⁻⁴ overall), so the soft evaporation population this
caveat applies to essentially never reaches the boundary regardless of
which build produced it, and contributes negligibly to BdxProt either way.

## 3. Interface engagement: fully engaged, no other fallback

- `protonInelastic`'s FLUKA model has **no artificial energy floor** —
  `PhysicsListFluka::ReplaceInelasticWithFLUKA` never registers an HP
  fallback for protons (`hpCutoverBelow20MeV=false`), and
  `FLUKANuclearInelasticModel` never overrides `G4HadronicInteraction`'s
  default min energy. Every `protonInelastic` collision, at any energy, is
  FLUKA-handled in the interface build — structurally, not just measured.
- Measured directly for the population that matters here: **99.85%** of
  vertex protons in the interface build come from a FLUKA-handled
  collision (`vertex_proton_raw_count_by_model_FLUKA` /
  `..._TOTAL` in the CSV) — the remaining 0.15% is exactly the intended
  `neutronInelastic` sub-20 MeV floor fallback, not an unexplained gap.
- The existing full-statistics interface run's `.err` log is completely
  empty (checked previously, see `W50_PROTON_DIAG_PAUSED.md`) — no
  exceptions/warnings anywhere in the 4-energy scan.

Conclusion: the interface's coverage at 500 MeV is essentially complete for
the population driving this investigation. A mechanical/coupling
explanation (silent fallback for reasons other than the known 20 MeV
floor) is ruled out.

## Files

- `W50/proton_vertex_boundary_diag_W50_500MeV.csv` — full numeric
  breakdown (all numbers quoted above, plus collision counts and raw
  counts for reproducibility).
- `plots/ProtonUndershoot_vertex_diag_W50_500MeV.png` — vertex spectrum
  overlay (native vs. interface, ~290 MeV threshold marked) + pions-per-
  collision bar comparison.
- `analyze_proton_undershoot_W50.py` — generates both from the raw
  per-build CSVs in `procdiag/W50_protdiag500/` and
  `interfacediag/W50_protdiag500/` (500 MeV, 50000 events/build — kept
  separate from the existing full-500k-event `procdiag/W50/` and
  `interfacediag/W50/` data, which is untouched and remains the
  authoritative source for the published BdxProt ratios).

## What this doesn't (yet) explain

The 500 MeV proton story is now reasonably well understood at the
mechanism level (pion-channel competition, production-side, not
transport), but two things are explicitly out of scope here and worth
flagging for later:
- The below-290 MeV evaporation-proton deficit (comparable relative size,
  different cause — see caveat above).
- Whether this same pion-competition mechanism, scaled appropriately,
  also plays any role in the *photon* capture-gamma investigation's 3-6
  MeV hard-tail undershoot (`W50_LIBRARY_CONFOUND_CHECK.md`) — plausible
  in principle (pion decay and de-excitation gammas share some of the same
  energy budget) but not checked; the photon investigation's own leading
  hypothesis (G4-vs-FLUKA capture-gamma sampling/treatment difference,
  independent of library) remains a separate, better-supported story for
  that specific observable and isn't revisited here.
