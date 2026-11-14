# W exiting-neutron excess (R4): Geant4's ≥20 MeV neutron elastic on W

This closes residual R4 in `PAPER_SPLIT_ROADMAP.md`. In the 50 cm W slab, interface / FLUKA exiting neutrons are +7.4% at 50 MeV, +3.9% at 100 MeV and +2.0% at 200 MeV. The question was whether this comes from Geant4's hadron elastic, which the FLUKA interface does not replace.

**Result (2026-11-13; 200 MeV and the thin-W angular test pending).**
- **The excess is elastic.** With hadron elastic off above 20 MeV in both codes, interface / FLUKA exiting neutrons are **0.993 ± 0.022 at 50 MeV and 0.998 ± 0.006 at 100 MeV**, and the depth ramp in the neutron field flattens.
- **It comes from the angular distribution, not the collision rate.** The ≥20 MeV elastic collision rates agree, yet FLUKA's elastic removes about twice as many exiting neutrons as Geant4's. So FLUKA scatters to larger angles.
- **It sits outside the interface.** The shipped interface (FlukaCern, Geant4 11.4.2) replaces hadron *inelastic* only: cross section, model and constructor. Elastic stays on the FTFP_BERT_HP default, `hElasticCHIPS` above 19.5 MeV, so R4 is a Geant4-side residual by design.
- **Decision (2026-11-13): attribute, don't tune.** The paper baseline keeps the shipped configuration. The excess is reported as attributed to Geant4's elastic, which leaves room for a future FLUKA elastic path in the interface. A Geant4 elastic-model swap that matches FLUKA, if one is found, is at most a sensitivity note.
- **Energy deposit is unaffected.** W Edep is 0.98 with elastic on and off, so the ≥50 MeV −1–2% Edep gap (R3) is separate.

## 1. Where the excess is (no new runs)

These diagnostics come from the paper arms: `allhad_c0h0_v114p` against the pooled wave2 + wave2_ext `fluka_none`.

- **A depth ramp, not a fast-neutron excess.** Interface / FLUKA neutron flux rises steadily with depth, from about 1.00 at the front to 1.057 at 45–50 cm (50 MeV). At 100 MeV it reaches 1.030, and at 200 MeV 1.020. Geant4's neutron field attenuates more slowly.
- **The leaking neutrons carry it.** Most of the exiting-neutron excess sits at keV–MeV energies: 1–100 keV gives +3.1% of the total and 0.1–1 MeV +3.2% at 50 MeV. These are slowed neutrons leaking out of the back face. They are the end product of the slower attenuation, not where it starts.
- **The ≥20 MeV elastic collision rates agree.** They are 1.27 (Geant4) and 1.32 (FLUKA) per primary in 50 cm W at 50 MeV, from SteppingAction `NeutronElastic` and the FLUKA collision count. A rate difference would push the other way, so the cause has to be in what each collision does.

## 2. Elastic off in both codes (campaign `eloff`)

**Switches.** Each switch was checked in its job log, and both were smoke-tested on OSPool.
- **Geant4.** `G4FLUKA_ELASTIC_OFF=1` (g4opt `eloff`, binary `build_eloff.sh`) puts a zero cross-section data set on top of every hadElastic store. For neutrons the zero set applies only at ≥20 MeV. Below that, `G4CrossSectionDataStore` falls through to the stock sets, so NeutronHP elastic is unchanged. The log shows 60 elastic processes zeroed, and the `NeutronElastic` ≥20 MeV table is empty.
- **FLUKA.** `THRESHOLd 0 0 2.0` (`run_case.sh -p eloff`): no hadron elastic below 2 GeV. The `.out` shows "Threshold kinetic energy for elastic interactions: 2.000E+00GeV" and "Total number of elastic interactions: 0". Low-energy neutron transport below 20 MeV is unaffected; it was bitwise identical in the local check. The deck differs from the reference only by that line, `RANDOMIZ` and `START`.

**Statistics.** Geant4: 10 seeds × 100k. FLUKA: 2 jobs × 5 cycles × 100k. Compute: OSPool clusters 43045667 (Geant4) and 43045668 (FLUKA). Analysis: `analyze_eloff.py` → `results/eloff/analysis.txt`.

| W 50 cm | Elastic on (paper arms) | Elastic off (both codes) |
|---|---|---|
| 50 MeV exiting n, interface / FLUKA | 1.074 ± 0.014 | **0.993 ± 0.022** |
| 50 MeV n flux at 45–50 cm | 1.057 ± 0.007 | 1.012 ± 0.007 |
| 100 MeV exiting n | 1.039 ± 0.004 | **0.998 ± 0.006** (9/10 seeds) |
| 100 MeV n flux at 45–50 cm | 1.030 ± 0.004 | 0.994 ± 0.004 |
| 200 MeV exiting n | 1.020 ± 0.004 | *pending* |
| Edep, interface / FLUKA, 50 / 100 MeV | 0.983 / 0.982 | 0.980 / 0.982 |
| Neutron track length, 50 / 100 MeV | 1.009 / 1.004 | 1.005 / 1.004 |

**Energy bands.** With elastic off, every band returns to ≈1. At 50 MeV the 1–100 keV band goes from 1.064 to 1.017 and 0.1–1 MeV from 1.072 to 0.962 ± 0.041. At 100 MeV the bands go from 1.035 / 1.034 to 0.993 / 1.003.

**What elastic does in each code** (exiting neutrons, elastic on / off):

| | 50 MeV | 100 MeV |
|---|---|---|
| Geant4 (CHIPS) | 0.916 ± 0.011 | 0.945 ± 0.004 |
| FLUKA | 0.848 ± 0.020 | 0.907 ± 0.005 |

Elastic scattering costs FLUKA 15% of its exiting neutrons at 50 MeV and Geant4 8%, from nearly the same number of collisions. So FLUKA's elastic deflects neutrons further out of the beam. This is the same family of effect as the CHIPS n-p angular distribution behind the BPE 100 MeV proton residual (`interface-residuals` notes; `results/htest`).

## 3. Thin-W angular test (campaign `wthin`, running)

This measures the elastic angular distribution of each code directly instead of inferring it.

- **Geometry.** 2 mm W, so about 3% of the beam scatters elastically and double scattering is negligible.
- **Tally.** `YldNFwd`: neutrons crossing the back face with KE in [0.9 E, E + 0.5 MeV), unweighted, in 0.5° bins over 0–60°. In Geant4 it is `G4FLUKA_YLDFWD` (g4opt `yfwd`); in FLUKA it is a stock `USRYIELD` on unit 42 (`run_case.sh -Y`, so no user routine).
- **Subtraction.** Elastic on minus elastic off, in the same code, is that code's elastic angular distribution. θ < 1° holds the unscattered beam, and its on/off drop gives the total elastic probability.
- **Arms.**

  | Code | Arm | Elastic above 19.5 MeV |
  |---|---|---|
  | Geant4 | `thin_v114p` | CHIPS (paper) |
  | Geant4 | `thin_v114p_eloff` | off |
  | Geant4 | `thin_v114p_eldiff` | `G4DiffuseElastic`, the model in the shipped `G4HadronDElasticPhysics` |
  | Geant4 | `thin_v114p_ellhep` | `G4HadronElastic` |
  | FLUKA | `fluka_thin` | paper |
  | FLUKA | `fluka_thin_eloff` | off |

  The Geant4 swaps use `G4FLUKA_NELMODEL`, which replaces the model only; cross sections stay as they are.
- **Statistics.** W at 50, 100 and 200 MeV, 10⁷ neutrons per arm and energy.
- **Key number.** The ratio of ⟨1 − cos θ⟩ × elastic yield between the codes. This is the transport weight that sets the thick-slab ramp.
- **Analysis.** `analyze_wthin.py` → `results/wthin/analysis.txt`, `elastic_angular.png`.
- **Code.** g4fluka `1b0ef38`, fluka_reference `d13181d`. Binary: `g4fluka_eloff_c159902270c9` on OSDF. The additions only switch on through their environment variables, so `eloff` jobs would run identically on it.

*Results: to be filled in.*

## 4. Unified-setup options considered (2026-11-13)

1. **FLUKA elastic through the interface.** This is not available: the wrapper exposes no FLUKA elastic routine, so it would be development work for the FLUKA.CERN team. It is a candidate question for the interface authors, alongside the photonuclear one.
2. **Swap Geant4's ≥20 MeV neutron elastic for another shipped model.** Possible, and tested as arms in §3. But matching FLUKA is not the same as matching data, and a swapped arm is no longer the shipped configuration. So it would be a sensitivity variant at most.
3. **Attribute.** Chosen: see the decision above.
