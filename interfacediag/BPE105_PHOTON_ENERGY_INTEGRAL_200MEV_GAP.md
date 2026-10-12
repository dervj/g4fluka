# BPE105 total photon energy out: why G4-native is 3.6x FLUKA at 200 MeV

Scope: the LEFT panel of `plots/photon_energy_integral_comparison.png` (energy integral of the boundary photon spectrum,
MeV/primary). This is a SEPARATE question from the ~10-20 MeV photon-spectrum shoulder in
`BPE105_PHOTSPECTRUM_10MEV_KINK.md` (plot `PhotSpectrum_..._200MeV_zoom10MeV.png`); nothing here revises that doc's conclusions.
The two involve different neutron populations (this: parent KE >= 20 MeV; shoulder: sub-20 MeV NeutronHP) and different photon
bands (this: mostly 0.5-10 MeV; shoulder: 10-20 MeV). Whether they share a root cause is NOT established.

## Where the 200 MeV gap sits (band decomposition of the existing PhotSpectrum CSVs)
Energy out, MeV/primary (native | interface | FLUKA); total native/FLUKA 3.61x, interface/FLUKA 1.27x:
0.1-0.5 MeV 0.031|0.015|0.0125; 0.5-2 0.057|0.012|0.0062; 2-4 0.064|0.019|0.016; 4-10 0.142|0.046|0.047;
10-20 0.026|0.009|0.0003; >=20 0.001|0.011|0.007. Native's 0.23 MeV excess: ~42% in 0.5-4 MeV, ~41% in 4-10, ~11% in 10-20.
So the gap is broadband, dominated by 0.5-10 MeV, not by the 10-20 MeV band. At 500 MeV all three agree (0.99x) because the
pi0-decay EM shower carries ~2.1 of ~3.0 MeV.

## Production-side test: FLUKA standalone per-collision tally
Custom FLUKA USDRAW routine (`g4fluka/fluka_prodtally/`: `build/prodtally.f` + hook in `mgdraw.f`, `USERDUMP 100 49 7 1`,
`run_prodtally.sh`, `analyze_prodtally.py`, results `analysis_{50,200,500}MeV.txt`). Same definition as the G4
`ProdGammaPerCollision` tally: neutron KE >= 20 MeV, inelastic (ICODE 101), target C, gammas >= 0.1 MeV from GENSTK right after the
interaction, no transport, same bins/bands. DEFAULTS PRECISIO deck; 20 seeds x 500k events per energy (0.87M target-C collisions at
200 MeV vs ~85k in the G4 runs). Charge/baryon balance checked against RESNUC residual + GENSTK + FHEAVY.

Gammas per C collision (>= 0.1 MeV, parent bins pooled), FLUKA / native / interface:
 50 MeV 0.318 / 1.891 / 0.294;  200 MeV 0.214 / 1.818 / 0.216;  500 MeV 0.174 / 1.821 / 0.181.
By band at 200 MeV (FLUKA | native | interface): 0.1-0.5 MeV 0.017|0.673|0.018; 0.5-4 0.110|0.858|0.113; 4-5 0.030|0.026|0.028;
5-8 0.022|0.113|0.022; 8-10 0.0058|0.025|0.0057; 10-20 1e-4|0.008|1e-4.
Residual-conditioned yields agree FLUKA vs interface ion by ion (C12 -> 1.04 vs 1.05 gammas >= 4 MeV; none/Li6/Be9 -> ~0;
Li7 -> 0.25 soft; B10 -> 0.66 vs 0.70 at 0.5-4 MeV). Other species multiplicities agree within ~15% (alpha 0.998/0.937, n 1.57/1.48,
p 0.82/0.76); deuteron mean KE differs (10 vs 30 MeV), not chased.

## Conclusions
- For parent KE >= 20 MeV, FLUKA standalone == PEANUT-via-interface at production (count, spectrum, per-residual). So the
  interface returns to G4 the gammas FLUKA/PEANUT produces for this population (previously assumed, now tested).
- The native-vs-FLUKA energy-integral gap at 200 MeV is G4 Bertini/FTFP over-producing gammas: ~8.5x per collision overall
  (soft 0.1-4 MeV ~8-40x, 5-10 MeV ~5x, 4.44 MeV C-12 line ~1x). It is not an interface effect.
- Native emits ~1.8 gammas/collision nearly independent of the final state (25% of collisions have no heavy residual yet ~1.7 gammas;
  Be8 residual in 20% of collisions vs 0 in FLUKA). FLUKA's gammas are tied to an excited residual (39% "none" -> 0 gammas).

## Caveats / open
- Which code is physically right is not established; native's gammas from fully fragmented events look suspect but were not checked
  against data.
- Only ICODE 101 GENSTK gammas (emitted at the interaction) are counted; gammas emitted later would be missed (boundary-flux agreement
  between interface and FLUKA argues against a large miss, not tested directly). Sub-20 MeV neutrons (Kasneu, ICODE 300) are not tallied.
- Suggested next step: tag native G4 gammas by emitting fragment to see why Bertini emits them from unbound/no-residual events.
