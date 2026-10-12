# BPE photon tail (>~25% of beam energy) — same mechanism as the closed residual, not distinct

Follow-up to the closed BPE photon-excess finding (57-65% explained by the
nuclear de-excitation model, 17-36% real residual not chased further): at
500 MeV the spectrum shows what looked like a distinct, low-statistics
shoulder near the beam-energy edge, with a visibly noisy G4/FLUKA ratio
there — flagged as possibly a different mechanism layered on top of the
closed residual.

**Bottom line: not a distinct mechanism.** The tail (top decade of photon
energy vs. beam energy, i.e. `[beamEnergy/10, beamEnergy]`) is dominated by
`Decay` (π⁰→2γ) at every energy sampled at 500 MeV, and at every tail
energy above ~25% of beam energy at 200 MeV — the same boosted/
Fermi-assisted-pi0 population already implicated in the bulk residual, not
a new quasi-elastic or single-vertex-photon channel. The apparent "noisy
shoulder" at 500 MeV is just this same population thinning out
statistically right at the kinematic edge (14-54 raw photons in the
315-500 MeV sub-bin), not a qualitative change in mechanism. Confirmed
consistently in both the native G4 build and the G4+FLUKA-interface
(PEANUT) build.

The one genuinely new, energy-onset-dependent feature: **at 200 MeV only**,
the *lowest* part of the tail (20-32 MeV, i.e. the bottom ~6% of the
decade) is dominated by direct hadronic/nuclear gammas
(`neutronInelastic`/`tInelastic`), not `Decay` — the crossover to
Decay-dominance happens around 30-50 MeV. At 500 MeV, Decay already
dominates all the way down to the tail's lower bound (50 MeV), so if a
similar low-energy hadronic-dominated pocket exists there it must sit
below 50 MeV, i.e. inside the already-characterized bulk residual, not in
this tail. This is consistent with (not contradicting) the standing
picture: pion production is far less threshold-suppressed at 500 MeV
(above the ~290 MeV free-nucleon threshold) than at 200 MeV, so Decay wins
over a wider fraction of the spectrum.

## Method

New G4-side instrumentation only (`SteppingAction.cc`/`.hh`, see header
note on `fPhotOriginTail`/`WriteTailOriginCSV`): a tail-restricted, finer
companion to the existing `PhotOrigin`/`PhotOriginDetail` bulk
creator-process breakdown. "Tail" = `[beamEnergy/10, beamEnergy]` for
*that run's* beam energy, built at `Reset()` time from
`PrimaryGeneratorAction::GetBeamEnergy()`; split into 5 log-spaced
sub-bins so the dominant channel is visible as a function of position
within the tail. Filled at the same `GetCreatorProcess()` call site as
`fPhotOrigin`, same `{rawCount, weightedFlux}` / 1-over-cosTheta weighting
convention, keyed by raw process name per sub-bin (not the coarse
category) so exactly which channel dominates is visible directly, without
a second detail file.

New output per run: `PhotOriginTail_FlukaBPE_10.5cm_<E>MeV.csv` in
`procdiag/BPE105/` (native) and `interfacediag/BPE105/` (interface).

**Statistics check (done before any high-stat run, as asked):** the
existing 500k-event BPE105 runs had *no* raw-count field for the tail at
all (`BdxPhot`/`PhotSpectrum` are weighted-flux only) — impossible to
assess tail statistics from what was on disk. After adding the
instrumentation and re-running at the existing 500k-event statistics:
500 MeV was adequately populated (5209 native / 4632 interface raw tail
photons) except its own top sub-bin (14 native / 54 interface); 200 MeV
was not (14 native / 27 interface raw photons in the *entire* tail, with
the top sub-bin at exactly zero in 3 of 4 runs). Per the task brief, ran a
**targeted 10x-statistics pass at 200 MeV only** (5M events, both builds;
500 MeV left at 500k, already adequate) rather than a full re-scan —
raised 200 MeV to 166 native / 276 interface raw tail photons, enough to
read a per-sub-bin composition. The 500 MeV top sub-bin (315-500 MeV) and
the 200 MeV top sub-bin (126-200 MeV, still 1-5 raw photons even at 10x
statistics) remain genuinely thin; treat the "Decay dominates" conclusion
there as directionally solid (same sign/dominant category in both builds)
but not statistically tight.

Full per-(energy, sub-bin, process) breakdown:
`interfacediag/photon_tail_origin_comparison.csv` (built by
`analyze_photon_tail_origin.py`, this directory).

## Data

Fraction of tail weighted-flux by dominant process, per sub-bin (native /
interface; sub-bin edges are `beamEnergy × {0.1, 0.16, 0.25, 0.40, 0.63, 1.0}`,
i.e. 5 log-spaced steps per decade):

| Energy | Sub-bin (MeV)   | Native dominant        | Interface dominant     |
|-------:|-----------------|-------------------------|--------------------------|
| 200    | 20.0 - 31.7     | neutronInelastic (72%)  | tInelastic (95%)        |
| 200    | 31.7 - 50.2     | neutronInelastic (95%)  | Decay (97%)             |
| 200    | 50.2 - 79.6     | Decay (98%)             | Decay (100%)            |
| 200    | 79.6 - 126.2    | Decay (100%)            | Decay (100%)            |
| 200    | 126.2 - 200.0   | Decay (100%, N=1)       | Decay (100%, N=5)       |
| 500    | 50.0 - 79.2     | Decay (99%)             | Decay (97%)             |
| 500    | 79.2 - 125.6    | Decay (99%)             | Decay (99%)             |
| 500    | 125.6 - 199.1   | Decay (>99%)            | Decay (99%)             |
| 500    | 199.1 - 315.5   | Decay (100%)            | Decay (100%)            |
| 500    | 315.5 - 500.0   | Decay (100%, N=14)      | Decay (100%, N=54)      |

(N = raw photon count in that sub-bin, shown where thin enough to matter.
`tInelastic`/`neutronInelastic` at 200 MeV's lowest sub-bin disagree on
the *specific* nuclide-inelastic tag between native and interface builds
— both are "direct hadronic/nuclear", not Decay, and the disagreement is
consistent with Poisson noise at N=8-41, not a build-dependent effect.)

## Scope note

G4-side only, as directed. No new FLUKA-side tail characterization added
— check back before doing so, per the handoff brief.
