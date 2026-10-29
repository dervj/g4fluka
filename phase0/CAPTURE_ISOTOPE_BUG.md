# Geant4 11.4.2: neutron capture picks the target isotope by abundance alone

Draft for independent cross-checking **before** anything is reported upstream. Written 2026-10-29.

## Claim

In stock `FTFP_BERT_HP` (Geant4 11.4.2), below 20 MeV the nCapture process chooses which isotope of a multi-isotope element captures the neutron. It weights each isotope by natural abundance only, not by abundance × that isotope's capture cross section. The element capture *rate* is correct. The capture final state is then built on the wrongly chosen isotope.

## Code path (tag `v11.4.2`, github.com/Geant4/geant4)

1. `source/physics_lists/builders/src/G4NeutronPHPBuilder.cc:79–84`: the capture process gets `G4NeutronRadCaptureHP` (model) and `G4NeutronHPCaptureData` (data set).
2. `source/processes/hadronic/models/particle_hp/src/G4NeutronHPCaptureData.cc`:
   - `:82–88`: `IsIsoApplicable` returns `true`. `IsElementApplicable` is not overridden, so it keeps the base-class `false` (`cross_sections/src/G4VCrossSectionDataSet.cc:63–67`).
   - `:90–106`: `GetIsoCrossSection` ignores its Z, A and isotope arguments (commented out in the signature) and returns `GetCrossSection(dp, element, T)`, i.e. the element value.
3. `source/processes/hadronic/cross_sections/src/G4CrossSectionDataStore.cc:215–268` (`SampleZandA`): because `IsElementApplicable` is false, it takes the isotope-wise branch (`:231–266`). That branch weights isotope j by `abundance[j] × GetIsoCrossSection(...)`. Since the cross section is the same for every isotope, the weights reduce to abundance.
4. `source/processes/hadronic/management/src/G4HadronicProcess.cc:341`: the sampled isotope goes into `targetNucleus`.
5. `source/processes/hadronic/models/particle_hp/src/G4NeutronRadCaptureHP.cc:115–116, 137`: the model takes A and Z from that nucleus and de-excites the compound nucleus (A+1, Z).

## Minimal reproducer (no project code)

`phase0/capsel/capsel.cc`. It builds stock `FTFP_BERT_HP` on a NIST material and, at 0.0253 eV / 10 eV / 1 keV / 30 keV / 100 keV, prints for each isotope:
- `store iso XS`: what the last nCapture data set returns from `GetIsoCrossSection`;
- `HPCaptureXS iso`: the per-isotope value from the stock `G4NeutronHPCaptureXS` (same G4NDL files), as a reference;
- `sampled`: the share of 200k `SampleZandA` calls that select this isotope;
- `abund x sigma`: the share expected if selection were cross-section-weighted.

```
cd phase0/capsel && ./build.sh            # Geant4 11.4.2, LCG_110a, OSPool EL9 image
source /cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh
./capsel G4_W 200000 > capsel_G4_W.txt    # also G4_Gd, G4_Cd
```

Physics tables are built by a zero-event `BeamOn(0)`. Without it, `GetCrossSection` segfaults on unbuilt tables.

**Output we got** (`capsel_G4_*.txt`, thermal rows):

| Element | Isotope | Abundance | Store XS (every isotope) | Per-isotope XS | Sampled share | abund × σ share |
|---|---|---|---|---|---|---|
| W | ¹⁸³W | 0.143 | 18.34 b | 10.3 b | 0.143 | 0.078 |
| W | ¹⁸⁶W | 0.284 | 18.34 b | 41.7 b | 0.283 | 0.624 |
| Gd | ¹⁵⁷Gd | 0.157 | 48 630 b | 271 900 b | 0.157 | 0.825 |
| Gd | ¹⁵⁸Gd | 0.248 | 48 630 b | 2.4 b | 0.250 | 0.000 |
| Cd | ¹¹³Cd | 0.122 | 2 494 b | 19 690 b | 0.123 | 0.999 |

At every energy and in every element tested, `sampled` equals the abundance to within statistics.

## Consequence seen in a full simulation (W slab, 0.1 MeV neutrons)

Project code (`W_DECAY_EDEP.md`); the cross-check doesn't need it.
- Capture tally: ¹⁸³W captures 14% of the time in Geant4 vs about 24% in FLUKA 4-5.2 (pointwise JEFF-3.3, read from RESNUC).
- Mean energy released per capture: 6.03 MeV in Geant4 vs 6.28 MeV in FLUKA.
- Energy deposited is about 3% low at 0.1 MeV.
- Per isotope, Geant4's capture energies sit on S_n, so the model itself is fine; only the selection is wrong.

## What to cross-check

1. Re-read the five code locations at tag `v11.4.2`. Confirm the logic, particularly that `IsElementApplicable` is false for `G4NeutronHPCaptureData` (base-class default), so `SampleZandA` takes the isotope-wise branch.
2. Rebuild and rerun `capsel`. Does `sampled` track abundance and not `abund x sigma`?
3. Check that the effect is real in transport, not an artefact of calling `SampleZandA` directly. For example, tally the A of `G4NeutronRadCaptureHP` targets in a short Gd or W run.
4. Is this already known or fixed? Check:
   - Geant4 Bugzilla and the forum;
   - the `particle_hp` History file;
   - `G4NeutronHPCaptureData.cc` on the master branch.
5. Do other `_HP` lists (QGSP_BIC_HP, Shielding) use the same builder and data set?

## Not claimed

- That anything is wrong with the element capture rate, the G4NDL data, or `G4NeutronRadCaptureHP`'s per-isotope physics.
- That `G4NeutronHPCaptureXS` is the intended replacement. Using it as the capture rate changed thermal hydrogen capture in polyethylene from 0.332 b to 0.134 b in our tests (Doppler treatment). That may be a separate issue; it is not tested by `capsel`.
- Anything about Geant4 versions other than 11.4.2.
