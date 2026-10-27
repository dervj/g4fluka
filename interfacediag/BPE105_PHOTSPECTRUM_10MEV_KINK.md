# BPE105 200 MeV photon spectrum — ~1e-2 GeV kink check

Handoff 3/5. Motivating question: is the apparent kink/discontinuity near
1e-2 GeV in the BPE105 200 MeV photon spectrum the FLUKA.CERN interface's own
20 MeV hadron-inelastic activation threshold?

**Bottom line: no.** The fall-off is present in all three independently-coded
curves (G4-native, G4+FLUKA-interface, FLUKA-standalone) at the same energy,
well below 20 MeV, and the interface curve shows no separate break at
20 MeV — it tracks FLUKA-standalone smoothly through the threshold. It's a
real, shared physics feature (a low-statistics photon-production gap), not
an interface artifact.

## Task 1: confirming the threshold (source read, no simulation)

`g4fluka/src/PhysicsListFluka.cc` (the physics list actually used for the
`interfacediag/BPE105` run, `G4FLUKA_PHYSLIST=interface`):

- `kFlukaMinE = kHPMaxE = 20 MeV`, but wired in **only for `neutronInelastic`**
  (`ReplaceInelasticWithFLUKA(neutron, "neutronInelastic", /*hpCutoverBelow20MeV=*/true)`).
  Below 20 MeV neutron kinetic energy, transport reverts to G4's native
  NeutronHP inelastic model; at/above, FLUKA/PEANUT.
- `protonInelastic` is *also* swapped to FLUKA/PEANUT in this run
  (`PhysicsListFluka(verbose=1, swapProton=true)` is the default, and
  `g4fluka.cc` uses that default under `G4FLUKA_PHYSLIST=interface`), but
  with `hpCutoverBelow20MeV=false`: **no G4-native low-energy floor is
  registered for protons at all.** FLUKA/PEANUT handles proton-inelastic
  scattering down to zero kinetic energy in this configuration.
- Neutron capture (the dominant photon-production channel in
  hydrogen/boron-rich BPE) is untouched by `PhysicsListFluka` — it's
  whatever stock `FTFP_BERT_HP` does, identical in all three curves.

So the "20 MeV interface activation threshold" is real, but it is a
**neutron-transport-model split** (G4 NeutronHP vs. FLUKA/PEANUT, on the
*neutron's own* kinetic-energy axis), not a general hadron-inelastic floor,
and it does not apply to protons in this run. There's no direct mechanism by
which "neutron KE crosses 20 MeV" would carve a hole specifically at
*photon* energy ≈ 10-20 MeV — these are different axes.

## Task 2: zoomed comparison (0.004-0.10 GeV)

Data: `interfacediag/BPE105/PhotSpectrum_flukaInterface_BPE105_200MeV.csv`
(100 uniform log bins, 1e-4–0.5 GeV; G4-native / G4+FLUKA-interface / FLUKA-
standalone on the same bin grid). Plot:
`interfacediag/plots/PhotSpectrum_flukaInterface_BPE105_200MeV_zoom10MeV.png`
(script: `interfacediag/analyze_photspectrum_10MeV_kink_BPE.py`).

- **(a) Not interface-only.** The steep ~2-decade fall-off happens in all
  three curves together, roughly between 0.007-0.015 GeV. Below ~0.01 GeV
  native/interface/FLUKA already track each other reasonably (interface and
  FLUKA closely, native systematically higher — the known/documented
  native-vs-FLUKA normalization offset, not new here). FLUKA-standalone
  (no G4 code at all) and G4-native (no FLUKA interface at all) show the
  *same* qualitative drop, which a G4↔FLUKA interface artifact cannot cause
  in either of those two curves individually.
- **(b) Doesn't line up with 20 MeV.** The last robustly-populated bin
  before the desert is ~0.008-0.01 GeV (8-10 MeV) in all three curves; the
  20 MeV line sits *inside* the already-sparse desert, roughly a factor ~2
  past where the curves have already fallen ~2 decades. No curve shows a
  break, kink, or step exactly at 0.02 GeV — the interface (purple) curve
  crosses the red 20 MeV line with no visible discontinuity, still tracking
  FLUKA-standalone.
- Beyond ~0.015-0.10 GeV all three curves are in a genuine low-statistics
  desert (many exact-zero bins, large Poisson error bars on the nonzero
  ones) before recovering into a noisy shoulder above ~0.05 GeV.

## Task 3: alternate explanation — binning/group-structure ruled out

Checked the bin grid itself: 100 bins, constant `ehi/elo` ratio
(1.088904…) across every consecutive pair, `elo[i+1] == ehi[i]` everywhere
— no missing or merged bins near 0.01-0.02 GeV. So this is not a resolution
artifact; the desert reflects genuinely low photon yield there, not a
gap in scoring.

Most likely physical reading (not separately confirmed here, offered as the
natural alternate explanation the task asked for if the threshold didn't
line up): a real spectral gap between the falling low-energy photon
continuum (nuclear/atomic de-excitation and capture-gamma lines, exhausted
by ~10 MeV) and the onset of higher-energy production channels (π0-decay /
NN-bremsstrahlung photons, picking back up above ~50 MeV) — a genuine
"quiet zone" in photon production between ~10 and ~50 MeV that all three
independent engines reproduce, rather than a numerical artifact of any one
of them.

## Scope

Read-only diagnostic on existing data (`interfacediag/BPE105/*.csv`,
`procdiag/BPE105/*.csv`, `imports/*_tab.lis`). No new runs — the binning
check ruled out the one condition that would have required one.

## Follow-up: why does FLUKA-standalone's drop-off sit at a visibly lower
## energy than either G4 curve?

Not closed by the above — the plots showed *that* all three curves fall off
together, but FLUKA's cliff is visibly earlier (lower energy) than either G4
curve's. Quantified with
`interfacediag/analyze_photspectrum_dropoff_shift.py` (plot:
`interfacediag/plots/PhotSpectrum_flukaInterface_BPE105_200MeV_dropoffshift.png`):

**Method:** each G4 curve already has a known, well-converged baseline
offset vs. FLUKA in the bulk 0.5-4 MeV band (native/FLUKA = 9.4x,
interface/FLUKA = 1.3x — consistent with this project's previously
documented normalization gaps). If the drop-off-location shift were
*entirely* that same constant multiplicative offset acting through an
otherwise-identical steep power-law decline (FLUKA's own local slope here:
flux ~ E^-3.5, fit 6-9.6 MeV), the energy at which a curve crosses a fixed
absolute value should shift by (offset)^(1/slope) relative to FLUKA's own
crossing energy.

**Result, at the 1e-7 cm⁻² GeV⁻¹ primary⁻¹ crossing:**

| curve | baseline offset (bulk) | predicted shift | observed shift |
|---|---|---|---|
| native | 9.38x | 1.89x | 1.86x — **matches** |
| interface | 1.30x | 1.08x | 1.68x — **does not match** |

**Native's shift is fully explained** by its already-known bulk
normalization offset — no separate mechanism needed; it's a mathematical
consequence of comparing a curve that's ~9x higher everywhere against a
steeply-falling reference on a log-log plot.

**Interface's shift is not.** Its bulk offset (1.3x) predicts almost no
shift, but the observed shift matches native's (~1.7-1.9x) — meaning there's
a **localized excess specific to the interface curve**, concentrated in the
~0.01-0.02 GeV (10-20 MeV) photon-energy band, on top of its otherwise close
(~1.3x) agreement with FLUKA everywhere else. Visually obvious in the
dropoffshift plot's right panel: FLUKA×1.30 (dotted) tracks FLUKA almost
exactly (small offset) and clearly undershoots the interface curve (purple)
by close to an order of magnitude right in that band. Statistically robust,
not noise: reconstructed raw counts there are O(100+) for both G4 curves vs.
O(1) for FLUKA (FLUKA's own reported relative error jumps to 99% exactly
where its value craters).

**Working hypothesis (not yet directly tested):** `PhysicsListFluka.cc`
swaps `neutronInelastic`/`protonInelastic` to FLUKA/PEANUT only for neutron
KE ≥ 20 MeV; below that, BOTH the native and interface runs use identical
G4 NeutronHP capture/inelastic de-excitation physics (untouched by the
swap). If G4's NeutronHP gamma-production model has a harder high-energy
tail (up to ~15-20 MeV) than FLUKA's own low-energy-neutron gamma treatment
for this same sub-20-MeV-neutron-KE population, that excess would appear
identically in both native and interface — plausible for native too, but
masked there by its already-large 9x offset. This would also be a concrete,
localized lead on the interface/FLUKA "unexplained-real-gap" residual
flagged in `photon_residual_accounting.csv` (16-36% overshoot at 50/200/500
MeV, previously not attributable to the sub-20-MeV-neutron-KE flux share
alone).

**PARTIALLY IDENTIFIED (2026-09-23; downgraded 2026-09-24).** Established:
the interface shoulder is carried by the sub-20 MeV-neutron (G4 NeutronHP)
component once the PEANUT component (which matches FLUKA's ~10 MeV drop)
cuts off. NOT established: why FLUKA standalone lacks that shoulder -- FLUKA
was never decomposed by parent-neutron KE; candidates are FLUKA's gamma
group structure below 20 MeV vs G4 NeutronHP discrete lines, or C-12
9.6/12.7/15.1 MeV lines. The "PEANUT tail cuts off harder than G4-native"
statement below compares PEANUT to Bertini, not to FLUKA, and does not by
itself explain the FLUKA-vs-interface gap. Per-bin counts are low.
Original text follows. Instrumented and reran to test this directly:
`SteppingAction.cc`/`.hh` gained `fPhotNeutronKESplitByEnergy{Count,Weight}`
— the existing Below20MeV/Above20MeV parent-neutron-KE classification, now
also binned by the photon's own energy (same 100 `fCharBins` as `BdxPhot`),
written to a new `PhotNeutronKESplitByEnergy_<tag>.csv`. Rebuilt both
`build/` (native) and `build_fluka/` (interface) binaries, reran the 200 MeV
BPE105 point only (500k events each, matching original statistics) via new
`procdiag_BPE_200only.mac` / `interfacediag_BPE_200only.mac`.

Result (`interfacediag/analyze_photspectrum_neutronKE_decomposition.py`,
plot `..._neutronKEdecomp.png`): the mechanism is real and exactly as
hypothesized, but the picture is a **shape effect, not a magnitude excess**:

- In the **interface** run, the Above20MeV (PEANUT-handled) component of
  neutronInelastic photons falls to *exactly zero* by ~0.0104 GeV (10.4 MeV)
  — a hard cutoff. The Below20MeV (native G4 NeutronHP, **identical code in
  both builds**, untouched by the swap) component persists further, so its
  share of the *total* interface `BdxPhot` balloons from single-digit % in
  the bulk region to 80-100% by ~0.0104-0.0159 GeV — it's the only thing
  left once PEANUT's contribution has vanished.
- In the **native** run, the equivalent Above20MeV (Bertini/FTFP-handled)
  component doesn't crash nearly as hard — it persists out to ~0.019 GeV —
  so Below20MeV stays a minor contributor (mostly <10-40%, noisy) and never
  takes over the curve's shape the same way.
- Net effect: once PEANUT's Above20MeV contribution dies (~10 MeV), the
  interface curve's decline flattens into a shoulder held up by the
  Below20MeV/NativeHP floor alone — shallower than FLUKA-standalone's own
  smooth decline, which is exactly the "not explained by a constant offset"
  shift quantified earlier. Native's Above20MeV component doesn't die in
  this range at all, so no such shoulder forms there — consistent with its
  shift being fully explained by the plain normalization offset.

This is also energy-resolved confirmation, and a mechanistic explanation,
of what `analyze_residual_accounting.py`'s docstring had already flagged in
integrated form only ("(a)'s share roughly doubles in relative terms under
the interface swap") and left as an "unexplained-real-gap" in
`photon_residual_accounting.csv`: **FLUKA/PEANUT's own gamma de-excitation
tail for the ≥20 MeV-neutron-KE cascade cuts off substantially harder
(~10 MeV) than G4-native's does for the same population (~19 MeV)** — a
genuine FLUKA-vs-G4 nuclear de-excitation modeling difference, not an
interface artifact, not noise, and not attributable to the 20 MeV floor
itself (which is just where the two populations are *defined* to split,
not why one's gamma tail is longer than the other's).

**Not yet explained further:** *why* PEANUT's ≥20 MeV-triggered gamma tail
is softer than G4-native's for this same population is still open (nuclear
level-density/evaporation-model difference between PEANUT and G4's
Bertini/FTFP+G4PhotonEvaporation chain, most likely) — not pursued here.

## Follow-up 2 (2026-09-24): isolated sub-20 MeV neutron test -- cause identified

Test: monoenergetic 14 and 18 MeV NEUTRON beams (the project's beam is neutrons, not
protons) on the same 10.5 cm BPE slab. No PEANUT, no cascade, no 20 MeV split: native G4
(FTFP_BERT_HP, 5M events; the interface build is identical below 20 MeV) vs FLUKA
(DEFAULTS PRECISIO / pointwise JEFF-3.3, 10 x 500k). Files: `g4fluka/lowEneutron/`
(`analyze_lowE_neutron_photons.py`, `lowE_neutron_photons_G4_vs_FLUKA.png`).
New G4 instrumentation: `GammaProdByTarget_*.csv` (production-side gammas >=5 MeV by
creator process and target Z).

Result (boundary photon fluence, G4/FLUKA): 2-5 MeV 1.6-2.2x; 5-8 MeV 3-5x;
8-10 MeV 34x (14 MeV beam) / 115x (18 MeV); 10-14 MeV 22-320x; 14-20 MeV ~1000x (18 MeV).
G4 has discrete lines near 9.6, 12.7 and 15-16 MeV that FLUKA does not reproduce (FLUKA
falls smoothly); the 4.44 MeV C-12 line agrees. G4 production-side: >99% of >=5 MeV
gammas come from neutronInelastic on Z=6 (carbon); boron ~1e-1 of that, capture negligible.
Line energies coincide with C-12 levels (9.64, 12.71, 15.11, 16.1 MeV). At 14 MeV the 15-16
MeV lines are absent (threshold ~16.4/17.4 MeV), at 18 MeV they appear -- consistent.

So the interface-curve shoulder at ~10-16 MeV is discrete G4 NeutronHP gammas from 12C(n,n')
on neutrons < 20 MeV, which FLUKA does not produce. Not PEANUT-vs-Bertini, not the 20 MeV split,
not a FLUKA gamma-group edge (pointwise mode generates gammas via FLUKA's own de-excitation
model, not the 42-group matrix).

**Mechanism (resolved 2026-10-27, `phase0/BPE_SHARED_EXCESS.md`).**
- These lines are not evaluated photon-production data. The C-nat file in G4NDL4.7.1 flags the
  12C(n,n') levels from 7.65 MeV upward (MT 52-91) with LR=23, meaning break-up into 3 alpha. Its
  photon data cover only the 4.44 MeV line.
- By default G4ParticleHPInelasticCompFS ignores LR and de-excites the residual with gammas from
  the legacy level table Inelastic/Gammas/z6.a12. That gives the 9.64, 12.71, 15.11 and 16.1 MeV lines.
- The NRESP71 carbon model does the break-up instead
  (/process/had/particle_hp/use_NRESP71_model true; off by default). With it, the interface
  8-20 MeV band goes from 2.49 / 1.62 to 1.07 / 0.81 of FLUKA at 50 / 200 MeV, so the
  shoulder goes away.
- These lines are NOT the cause of the integrated 1.2-1.4 interface/FLUKA BPE photon ratio: they
  carry only 2-10% of the excess count. Cause there: the same break-up issue at lower energies,
  plus radioactive decay (see BPE_SHARED_EXCESS.md).

## Follow-up 3 (2026-09-24): 200 MeV attribution link -- confirmed for the interface build

Tagged each neutronInelastic photon with parent-neutron KE class AND target Z (SteppingAction
`NeutronKEInfo` now carries Z; new `PhotByKEandZ_*.csv`), reran BPE105 200 MeV, 2M events each,
native and interface (`g4fluka/lowEneutron/g4_200MeV_{native,interface}`,
`analyze_link200.py`, `link200_carbon_attribution.png`). Share of FULL BdxPhot flux:

| band | interface: parent<20MeV & C | interface: parent>=20 (PEANUT) | native: parent<20 & C | native: parent>=20 & C |
|---|---|---|---|---|
| 10-20 MeV | 94% | 1.6% | 21% | 67% |
| 12-14 MeV | 100% | 0% | 0% | 72% |

Interface: the 10-20 MeV photons are ~94% neutronInelastic on carbon from parent neutrons
< 20 MeV (G4 NeutronHP), with peaks at ~9.6, ~12.7 and ~14-16.6 MeV (same lines as the 14/18
MeV isolated test). PEANUT-handled carbon photons vanish above ~10 MeV. This closes the
attribution: the interface shoulder = G4 NeutronHP carbon lines (break-up levels emitted as
gammas; see the mechanism note in Follow-up 2). FLUKA standalone lacks them (isolated test).
Native: carbon also dominates 10-20 MeV (~89%), but mostly from parent >= 20 MeV (Bertini /
G4 de-excitation, 67%), not HP lines (21%) -- a different G4 mechanism. So "shared G4 shoulder"
has two sources: HP lines (interface) vs. Bertini-driven carbon de-excitation (native).
Caveats: 10-12 MeV interface band has 42% non-neutronInelastic flux at low counts; the
'other' column is full minus tagged (includes any untagged photons).

Closure check (2026-09-24, 2M interface run vs imports FLUKA 200 MeV): interface full curve crosses
1e-7 at 17.7 MeV; with the parent<20MeV-on-carbon (HP) component subtracted it crosses at 10.4 MeV;
FLUKA crosses at 11.0 MeV. Band ratios to FLUKA, full vs minus-HP-carbon: 8-10 MeV 1.42 -> 0.95;
14-20 MeV 22.7 -> 0.64; 12-14 MeV 25 -> 5.3 (low counts, FLUKA near zero; 10-12 MeV FLUKA bin is 0).
Native curve NOT covered by this: its shift vs FLUKA is set by the ~9.4x bulk offset plus
Bertini-carbon from parents >= 20 MeV, offset origin not investigated here.

Native check (2026-09-24, 2M runs): native/interface photon flux by parent-KE class. Below20
(identical G4 HP physics in both builds): 1.03-1.24 in every band (sanity check passes).
Above20 (Bertini/FTFP vs PEANUT): 6.8x (0.5-4 MeV), 5.4x (5-8), 4.3x (8-10), 87x (10-20).
Native/FLUKA full: 6.9x, 4.6x, 4.2x, 70x in the same bands. So native's excess over both the
interface and FLUKA, including its later drop-off, sits in the parent >= 20 MeV component
(Bertini-driven carbon de-excitation), not in the HP lines. Attribution is to the component;
the mechanism inside Bertini/FTFP (multiplicity vs. spectrum hardness) is not resolved here.
The 4-5 MeV band (C-12 4.44 MeV line) agrees at ~1x across all three curves.

## Follow-up 4 (2026-09-24): multiplicity vs spectrum for the parent >= 20 MeV carbon component

Production-side (no transport) tally per neutronInelastic collision on carbon, parent KE >= 20 MeV,
BPE 200 MeV runs, 1M events, native (Bertini/FTFP) vs interface (PEANUT):
`ProdGammaPerCollision_*.csv`, `lowEneutron/analyze_mult.py`, dirs `mult_{native,interface}`.
Gammas (E>=0.1 MeV) per collision, native vs interface: 1.81 vs 0.35 (parent 20-50 MeV), 1.83 vs 0.24
(50-100), 1.83 vs 0.23 (100-150), 1.81 vs 0.21 (150+): multiplicity ratio 5.1-8.8x.
By gamma band (150+ MeV parents, native/interface per collision): 0.1-0.5 MeV 35x (0.67 vs 0.019);
0.5-4 MeV 7.6x; 5-8 MeV 5.7x; 8-10 MeV 5.2x; 10-20 MeV 0.0088 vs 0 (interface none, ~195 native gammas).
Reading: the bulk offset is primarily MULTIPLICITY (G4 emits ~7x more 0.5-4 MeV gammas per carbon
collision, plus a large soft 0.1-0.5 MeV population, 37% of native gammas vs ~1-9%), matching the
boundary bulk ratio (6.8x) so it is not a transport effect. Above 5 MeV the per-collision ratio
(3-6x) is similar to the total multiplicity ratio, so the hard part is scaled up rather than
reshaped; the 10-20 MeV tail is the one qualitative difference (present in native, absent in PEANUT),
at small absolute yield (<=1e-2/collision). Caveats: compares G4 with PEANUT-via-interface, not FLUKA
standalone; not verified that the interface returns all soft gammas PEANUT's model produces (the
0.1-0.5 MeV gap and the interface's 4-5 MeV share 10-36% vs native 1-1.5% could partly reflect what
the interface hands back to G4); low-collision-count bins (20-150 MeV parents: 460-1450 collisions).

## Follow-up 5 (2026-09-24): 50 / 500 MeV mechanism check + why PEANUT changes the shapes

Runs: 1M events, native + interface, 50/200/500 MeV (`lowEneutron/all_<E>_<mode>/`, `analyze_all.py`).
New tallies: `PhotOriginByEnergy` (boundary photons by creator process vs energy), `ProdInventory`
(per-collision species multiplicity and mean KE), `ProdResidual` (gammas per collision by residual ion),
all for neutronInelastic on carbon, parent >= 20 MeV.

### Check 1: is the shoulder mechanism the same at 50 MeV, and why is it absent at 500?
Share of full BdxPhot in 10-20 MeV (interface): 50 MeV: 97.4% HP-carbon (parent < 20 MeV);
200 MeV: 95.2%; 500 MeV: 9.8% HP-carbon, 75.6% eBrem, 12.9% annihilation.
Native 10-20 MeV: 50 MeV 71.8% HP-carbon; 200 MeV 20% HP-C / 70% Bertini-C (parent >= 20 MeV); 500 MeV 5.6% HP-C, 47% Bertini-C, 30% eBrem.
=> Same mechanism at 50 MeV (HP carbon break-up levels emitted as gammas, from sub-20 MeV neutrons); at 50 MeV even native's shoulder is HP-driven.
Absolute 10-20 MeV interface fluence per primary [cm^-2]: HP-carbon 2.8e-8 (50), 9.1e-9 (200), 9.9e-9 (500) --
roughly constant -- while all other sources go 1.3e-9, 6.3e-10, 3.2e-8: at 500 MeV the pion-decay-fed EM shower
(eBrem/annihilation) raises the band ~50x and swamps the HP lines. FLUKA's own 10-20 MeV flux rises 4.6e-10 -> 3.4e-8
(200 -> 500). Interface/FLUKA there: 25x, 25x, 1.0x (50, 200, 500); native/FLUKA 52x, 49x, 2.5x.

### Check 2: why the below-shoulder shapes differ (native vs PEANUT-via-interface, carbon, parent >= 20 MeV)
Gammas per collision (>=0.1 MeV): native 1.97 / 1.91 / 1.92 (50/200/500 MeV beam) -- flat; interface
0.29 / 0.22 / 0.18 -- ratio 6.9 / 8.8 / 10.9. Mean gamma KE: native 1.7-1.8 MeV, interface 2.5-3.6 MeV.
By residual nucleus (200 MeV; same pattern at 50 and 500):
 - native: ~0.70 gammas (0.1-0.5 MeV) + ~0.85 (0.5-4 MeV) per collision for EVERY residual (Be8, B11, C12, B10, no-heavy-residual...),
   i.e. a channel-independent soft background of ~1.5 gammas/collision, plus a channel-dependent >=4 MeV part (C12 0.68, B11 0.44, Be8 0.001).
 - interface: gammas tied to the residual identity and line-like: no heavy residual (37% of collisions) -> 0 gammas;
   C12 -> 1.05 gammas >= 4 MeV (4.44 line); B10 -> 0.71 (0.5-4 MeV; 0.718 line); Li7/Be7 -> 0.25-0.34 (0.1-0.5 MeV; 478 keV-type);
   B11 -> 0.10 + 0.19.
Fragment inventory differs too: native leaves Be8 as residual in ~20% of collisions (interface: 0; PEANUT gives more alphas,
0.93 vs 0.67, and more d/t/He3/Li6/Li7); neutron/proton multiplicities agree to ~15%.
Reading: the shape difference below the shoulder is the multiplicity/channel structure of the gamma emission: native emits a
roughly fixed ~1.9 gammas per collision regardless of the outgoing channel (soft-dominated, smooth), while the interface's
gammas exist only where the final state has an excited residual with a gamma branch (line-structured, fewer, harder).
Caveats / open: (i) native's channel-independent soft gammas, including with unbound Be8 residuals, is not explained here
and not judged; verifying that these are true collision secondaries of the hadronic model (vs. e.g. an accounting artifact)
is a worthwhile sanity check; (ii) the interface hands G4 a ground-state residual ion (G4IonTable::GetIon(Z,A), no excitation),
so all PEANUT gammas must come from FLUKA's internal de-excitation; (iii) FLUKA standalone not tallied, PEANUT-via-interface
stands in; (iv) 500 MeV interface tally has only 4777 carbon collisions with parent >= 20 MeV.
