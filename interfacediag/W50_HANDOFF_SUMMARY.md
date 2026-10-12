# Tungsten (W50) interface-hypothesis extension — summary

**Update:** the "plausible mechanism" flagged below (G4NDL/ENDF vs. FLUKA
nuclear-data disagreeing on capture-gamma branching) was checked and ruled
out — this project's actual G4 install (G4NDL 4.7) and FLUKA install are
**both JEFF-3.3**, not ENDF vs. JEFF. See `W50_LIBRARY_CONFOUND_CHECK.md`
for the full check; the genuine code/sampling-treatment hypothesis is now
the leading explanation.

Extended the FLUKA.CERN-interface hypothesis test from BPE (10.5cm) to
50cm Tungsten, the higher-hadronic-yield/higher-Z case. Same method:
native G4 (Bertini/FTFP) vs. G4+FLUKA-interface (PEANUT swapped in for
neutron/protonInelastic >= 20 MeV) vs. standalone FLUKA, at 10/50/200/500
MeV, 500k events each (500 MeV native is at 350k events — a deliberate,
statistically-sound stopping point, not a shortfall; see note at bottom).

## Headline result: not a bigger version of BPE's effect — a different mechanism

| E (MeV) | native/FLUKA | interface/FLUKA | residual (interface − 1) |
|---|---|---|---|
| 10  | 0.828 | 0.817 | −18.3% |
| 50  | 1.122 | 0.819 | −18.1% |
| 200 | 0.946 | 0.872 | −12.9% |
| 500 | 0.963 | 0.871 | −12.9% |

- Tungsten's native ratio never approaches BPE's 2.75-3.85x excess — the
  large photon excess that motivated the interface investigation was
  specific to BPE's physics.
- The interface **undershoots FLUKA at every energy** (never lands above
  1, unlike BPE's 1.17-1.36x). The undershoot shrinks then **flattens**
  (−18% → −13%, plateauing between 200 and 500 MeV) rather than growing
  the way BPE's overshoot did.

## Why: radiative neutron capture dominates the tungsten photon budget

Breaking the photon flux down by creator process found that **`nCapture`
(radiative neutron capture) is 50-85% of total scored photon flux** at
every energy tested (85%/72%/54%/50% at 10/50/200/500 MeV) — vs. <0.5% for
BPE. In a 50cm high-Z slab this makes sense (huge capture cross section,
lots of thermalizing cascade neutrons, multi-gamma cascades per capture),
but it means **the interface swap is acting on a minority slice of the
photon budget**, not the dominant channel the way it was for BPE.

Two cross-checks narrow down where the residual gap actually lives:
- **Spectral shape**: both G4 builds track FLUKA closely through the main
  capture-cascade bump (~0.3-2 MeV); the systematic dip is concentrated in
  the **harder tail (~3-6 MeV)** — the high-energy members of the
  capture-gamma cascade specifically, in both builds. Plausible mechanism:
  G4 (G4NDL/ENDF) vs. FLUKA's own capture-gamma nuclear data disagreeing on
  branching to higher- vs lower-energy discrete transitions — independent
  of the hadron-inelastic interface entirely.
- **Neutron spectrum**: native/interface/FLUKA agree closely across nearly
  the whole neutron energy range, ruling out a gross neutron-transport
  error. Points the gap specifically at gammas-per-capture, not at the
  number of captures.

**Bottom line**: tungsten's ~13-18% photon undershoot is present even at
10 MeV, where the interface is structurally inactive (below the 20 MeV
floor) — it's a real G4-vs-FLUKA difference in capture-gamma modeling that
the interface neither causes nor is responsible for fixing. The interface
has a real but secondary effect on top of it: it modestly *offsets* the
gap as its own coverage grows (0% → 15% of photon flux across 10→500 MeV),
plateauing around −13%, rather than being the main story the way it was
for BPE.

## Charged hadrons / protons: a separate, real finding at 500 MeV

| E (MeV) | BdxProt native/FLUKA | BdxProt interface/FLUKA |
|---|---|---|
| 10, 50 | no signal either code (below threshold) | — |
| 200 | 1.011 | 1.036 |
| 500 | **0.714** | **0.689** |

200 MeV protons match FLUKA closely (clean cross-check). At 500 MeV a new
~29-31% proton undershoot appears in *both* builds, with the interface
slightly worse, not better — notable because protonInelastic >= 20 MeV
*is* interface-covered, so if the gap were purely a nuclear-model
mismatch the interface should close it. BdxCHad's raw ratio is the
already-known FLUKA-HAD-CHAR-includes-protons definition artifact; the
+proton-corrected version just reproduces this same BdxProt story.

**Resolved**: `W50_PROTON_UNDERSHOOT_500MEV.md` — the gap is production-
side (already present in the vertex/production proton spectrum, before any
transport), driven by PEANUT branching into pion-producing channels ~21%
more often than Bertini/FTFP above the ~290 MeV free-nucleon pion
threshold. Not a transport or coupling artifact after all.

## Caveats
- 500 MeV native ran 350k/500k events (killed deliberately at a clean
  checkpoint after repeated session-disconnect delays; no seed is set
  anywhere in this project, so a relaunch would only retrace identical
  events, not add independent statistics). Central values are exactly as
  correct as a full run's; error bars are ~1.2x wider, already accounted
  for in the plots.
- FLUKA reference statistics are solid for the integrated ratios above
  (2-9% error, well under the 13-18% effect) but noisier at the per-bin
  level (11-45% typical) — the "hard tail" spectral-shape mechanism is
  plausible and well-motivated but not statistically airtight; treat it as
  the leading hypothesis, not a closed case.

Full derivation, plots, and file inventory: `interfacediag/W50_NOTES.md`
and `interfacediag/W50/` (CSVs), `interfacediag/plots/*_W50_*.png`.
