# W50 neutron flux Z-profile: why 50 MeV behaves differently (Handoff 4)

Tungsten, 50 cm slab, neutron beam. Neutron track-length flux vs depth z
(entrance z = -50 cm, exit z = 0), G4-native (FTFP_BERT_HP) and
G4+FLUKA-interface (PhysicsListFluka) against standalone FLUKA.

## Conclusion

The 50 MeV-specific drift of native/FLUKA with depth is caused by the
**neutron inelastic cross section at the beam energy** (~10% lower in native
Geant4 (BGG) than in the FLUKA cross section at 50 MeV, i.e. slower removal of
the primary neutron), not by the hadronic final-state model, not by a change in
evaporation-neutron composition, and not by the 20-45 MeV cross-section
differences (step 5).

Evidence, in the order it was gathered:

1. **The anomaly is native-specific and exponential in depth.** Full-statistics
   (500k evt) ratios, fit of ln(G4/FLUKA) vs z over z in [-45, -3] cm:

   | E [MeV] | native slope [/cm] | interface slope [/cm] |
   |---|---|---|
   | 10  | -0.0010 | -0.0008 |
   | 50  | **+0.0064** | +0.0009 |
   | 200 | -0.0006 | -0.0001 |
   | 500 | -0.0001 | -0.0005 |

   At 50 MeV native/FLUKA rises from ~0.95 at entrance to ~1.33 at exit while
   interface/FLUKA stays ~1.0. At 200 and 500 MeV there is no depth trend in
   either build (only constant offsets: interface ~0.93-0.96, native ~1.0-1.07).
   **Correction to the handoff brief:** it described interface/FLUKA drifting
   to ~1.2 at 50 MeV. The data show the reverse attribution: it is native.

2. **Evaporation-neutron buildup does not explain it** (hypothesis ruled out).
   Neutron flux tagged by track origin per z-bin (see Method A). The
   evaporation-like share of the flux grows with depth at every energy
   (entrance -> exit: 10 MeV 64->100%, 50 MeV 81->97%, 200 MeV 87->94%,
   500 MeV 88->94%; a smooth trend with energy, no 50 MeV feature), and native
   and interface give the same composition curves at every energy (mean
   |difference| <= 0.3 percentage points; max 1.6 pp at 200 MeV). The
   composition does not track the native-only drift.

3. **The inelastic cross sections differ exactly where the drift occurs.**
   Direct query of each physics list's own data sets (Method B), W natural,
   per atom:

   | E [MeV] | interface/native (n,inel) | elastic |
   |---|---|---|
   | <= 19 | 1.000 (shared HP data) | 1.000 |
   | 21-25 | 1.10-1.14 | 1.000 |
   | 30 | 1.138 | 1.000 |
   | 50 | 1.098 | 1.000 |
   | 80-100 | 1.04 | 1.000 |
   | 150-200 | 0.94-0.95 | 1.000 |
   | 500 | 1.000 | 1.000 |

   The primary-neutron attenuation length in the slab (mini runs, fit over
   z in [-48, -25] cm) is ~8.1 cm native vs ~7.4 cm interface at 50 MeV
   (ratio ~1.10, matching the 1.098 cross-section ratio) and 9.7 vs 9.9 cm at
   200 MeV.

4. **Causal check.** A third physics list, `G4FLUKA_PHYSLIST=nativemodel_flukaxs`
   (native Bertini/FTFP models + `FLUKAInelasticScatteringXS` on
   `neutronInelastic` above 20 MeV, HP below; cross section verified
   bit-identical to the full interface), run at 50 MeV (50k evt):

   | 50 MeV | slope [/cm] | ratio to FLUKA at exit |
   |---|---|---|
   | native | +0.0064 | 1.315 |
   | interface | +0.0009 | 1.018 |
   | native models + FLUKA XS | +0.0010 | 1.044 |

   Changing only the cross section reproduces the interface behaviour.

5. **Which part of the cross-section difference matters: the beam neutron's own.**
   Using an energy-windowed FLUKA cross section (FLUKA XS only inside the window,
   native BGG elsewhere, HP <= 20 MeV; `G4FLUKA_XSWIN="lo,hi"`), 50 MeV, 50k evt
   each. "Share" = (native slope - run slope)/(native slope - all-energy xs-only slope):

   | FLUKA XS applied in [MeV) | slope [/cm] | exit ratio | share of the effect |
   |---|---|---|---|
   | none (native) | +0.0064 | 1.315 | 0 |
   | 20-25 | +0.0059 | 1.248 | 0.08 |
   | 25-35 | +0.0068 | 1.292 | ~0 |
   | 35-45 | +0.0065 | 1.269 | ~0 |
   | 45-49 | +0.0060 | 1.305 | 0.07 |
   | **49-51** | **+0.0011** | 1.057 | **0.99** |
   | 45-51 | +0.0018 | 1.078 | 0.87 |
   | all energies | +0.0010 | 1.044 | 1 |

   The 20-45 MeV part of the difference, where the gap is largest (+14% at 30 MeV),
   does not move the slope. Essentially the whole effect comes from the cross
   section at the beam energy (49-51 MeV window = the beam neutron and its
   elastic scatters, which lose at most 2.1% of their energy each on W): 1.90 b
   native vs 2.09 b FLUKA-XS, i.e. the primary is removed ~10% faster with the
   FLUKA cross section. This also explains why the effect is specific to the 50 MeV
   beam: at 10 MeV the two builds share the HP data; at 500 MeV the cross sections
   agree; at 200 MeV the difference has the opposite sign (-6%).
   The shares are not additive (49-51 alone: 0.99; 45-51: 0.87; not resolved,
   likely run-to-run/seed correlation at the ~+-0.0005 level), so treat them as
   +-10%.

6. **Comparison with evaluated data** (documentation of where each framework sits,
   not a claim about correct values). Natural-W nonelastic cross section [b],
   abundance-weighted over W-182/183/184/186. Sources: JENDL/HE-2007
   (Kosako et al., JAEA-Data/Code 2010-032; nonelastic = MT1 - MT2 since MT3 is
   not given) and TENDL-2023 (Koning et al., MT3), both retrieved as ENDF-6 files from
   the IAEA-NDS ENDF download area
   (https://www-nds.iaea.org/public/download-endf/JENDL-HE-2007/n/ and
   .../TENDL-2023/n/). The exact library versions are as served on 2026-09-25; the
   reference wording above should be checked against the library
   documentation before citing.

   | E [MeV] | G4 native | interface | JENDL/HE | TENDL-2023 |
   |---|---|---|---|---|
   | 19 | 2.419 | 2.419 | 2.408 | 2.366 |
   | 21 | 2.323 | 2.559 | 2.520 | 2.496 |
   | 30 | 2.150 | 2.447 | 2.386 | 2.385 |
   | 40 | 2.010 | 2.257 | 2.250 | 2.283 |
   | 50 | 1.900 | 2.086 | 2.136 | 2.189 |
   | 100 | 1.681 | 1.754 | 1.799 | 1.880 |
   | 200 | 1.640 | 1.537 | 1.543 | 1.635 |

   Native is 7-14% below both evaluations at 21-100 MeV; the interface is within
   about +-3% up to 40 MeV and 3-9% below above 50 MeV. Both frameworks agree with
   the evaluations at 19 MeV (HP). The two evaluations differ from each other by up
   to ~4% at 100 MeV. Full table: `xs/xs_vs_evaluated.csv`.

   Channel content (TENDL-2023, `xs/channel_breakdown_TENDL2023.csv`; exclusive
   channels are only tabulated up to ~30 MeV, above that TENDL lumps everything
   into one residual-production reaction): the nonelastic cross section is dominated
   by multi-neutron emission, with (n,2n), (n,3n), (n,4n) thresholds at 7.5, 13.7
   and 21.8 MeV. Shares of the nonelastic cross section: 20 MeV: (n,n') 15%,
   (n,2n) 33%, (n,3n) 50%; 30 MeV: 16%, 13%, 33%, with (n,4n) 32%. Geant4 provides
   only the total, so which channel makes native low cannot be resolved here.
   Native has a ~4% step down at the 20 MeV HP-to-BGG handover (19 -> 21 MeV), at
   about the (n,4n) threshold; the evaluations show no such step. This coincidence
   is not tested.

7. **The 200/500 MeV offsets (interface vs native) track total neutron production.**
   Existing full-stat data first: at 200/500 MeV the neutron-flux ratios to FLUKA are
   flat from the entrance bin onward (native 1.07 / 1.00, interface 0.96 / 0.94 as
   depth-third averages), the exit-spectrum offset of the interface is spread over
   all bands carrying the flux (0.92-0.95 over 10 keV - 5 MeV), so it is an overall
   scale, not a spectral distortion. (At 10 MeV the integrated flux agrees to ~1%:
   native 0.993, interface 0.994; the exit ratio 0.96-0.97 is a depth-dependent
   tail effect, not a shared constant baseline, correcting an earlier remark.)
   `Edep_Zproj` is 0.90 of FLUKA already at 10 MeV in both builds (identical
   physics), so a constant G4-vs-FLUKA energy-deposition accounting difference
   exists; the deposition ratio is not a usable cross-check of the neutron offset.

   New instrumentation (`SteppingAction::WriteNeutronYieldCSV`, `NeutronYieldPerCollision_*.csv`):
   neutrons produced per hadronic-inelastic collision by process and parent KE
   band (20k evt, 200 and 500 MeV, native vs interface; `analyze_neutron_yield.py`,
   `neutron_yield_summary.csv`). Interface/native, per primary:

   | E [MeV] | collisions | neutrons produced | neutron KE produced | neutron-flux ratio (from above) |
   |---|---|---|---|---|
   | 200 | 0.904 | **0.902** | 0.880 | 0.960/1.066 = 0.90 |
   | 500 | 0.942 | **0.939** | 0.986 | 0.940/1.000 = 0.94 |

   The interface/native neutron-flux offset equals the ratio of neutrons produced per
   primary. Where it comes from: fewer collisions per primary (0.90, 0.94), with
   per-collision multiplicity in the >=20 MeV bands only 2-9% lower (e.g. 200 MeV,
   n-inelastic 100-200 MeV parent: 7.32 native vs 7.08 interface). At 200 MeV the
   n/p-inelastic collisions with parent >=20 MeV emit 13% less neutron kinetic energy
   per primary (147.8 vs 169.8 MeV) and there are markedly fewer collisions in the
   20-50 MeV parent band (0.70 vs 0.85 per primary) despite the +10-14% cross section
   there, i.e. PEANUT delivers fewer 20-100 MeV neutrons than Bertini from the
   200 MeV cascade. At 500 MeV the cross sections are equal yet the interface still
   produces 6% fewer neutrons per primary, so that part is final-state yield.
   Sub-20 MeV (HP, shared model) collisions per primary are also lower (0.90/0.94),
   simply following the smaller neutron population. Statistical uncertainty of the
   ratios was not quantified (~1% expected at 20k events; same default seed in all runs).

8. **FLUKA-side check: absolute offsets track neutron production too.** The existing
   FLUKA-standalone production tally (`fluka_prodtally/`, USERDUMP `mgdraw`/`prodtally`,
   originally for gammas on C) was adapted to W (`build_W/prodtally.f`: 5 parent-KE
   bands; `run_prodtally_W.sh`; runs in `runs_W/`; neutron secondaries from GENSTK
   at ICODE 101, neutron parents >= 20 MeV, 10 jobs x 20k events per energy) and
   compared with G4 `neutronInelastic` on the same quantities
   (`compare_neutron_yield_fluka.py`, `fluka_neutron_yield_comparison.csv`; bands
   merged so the beam energy is not on a band edge). Neutrons produced per primary by
   >= 20 MeV neutron collisions, and ratio to FLUKA:

   | E [MeV] | FLUKA | native | interface | native/FLUKA | interface/FLUKA | flux ratio to FLUKA (native, interface) |
   |---|---|---|---|---|---|---|
   | 50  | 5.27  | 5.38  | 5.24  | 1.021 | 0.994 | 1.044, 0.997 |
   | 200 | 15.33 | 16.64 | 14.69 | 1.085 | 0.958 | 1.066, 0.960 |
   | 500 | 30.28 | 30.86 | 28.41 | 1.019 | 0.938 | 1.000, 0.940 |

   The interface offsets (-4%, -6%) equal its production deficit; the native 200 MeV
   excess (+6.6% flux) matches its +8.5% production. At 50 MeV the extra native flux
   (+4.4%) is the cross-section effect (steps 3-5) on top of +2% production.
   Per collision the interface reproduces FLUKA (multiplicity and mean neutron energy
   agree within ~2-3%, e.g. 200 MeV, 100-500 MeV parent: 7.26 vs 7.40 neutrons per
   collision, <E_n> 12.9 vs 13.1 MeV); the deficit is in the number of >=20 MeV neutron
   collisions per primary (200 MeV: 2.53 vs 2.65; 500 MeV: 4.52 vs 4.82), and it grows
   toward low parent energy (500 MeV: -13% in 20-50 MeV, -8% in 50-100, -2% in
   100-200, ~0 above 200 MeV). Native has slightly higher multiplicity in the top
   bands (500 MeV, 200+ MeV parents: 10.3 vs 9.8) and more collisions at 200 MeV.
   Scope of this check: neutron parents only; neutron production by proton/pion
   parents is not in the FLUKA tally. In G4 it is small for the non-swapped
   processes (pion/kaon/ion: <0.3 neutrons per primary at 500 MeV). Statistics:
   FLUKA 200k events, G4 20k; uncertainties on the ratios were not quantified (~1-2%
   expected for G4).

   Not identified: why the interface has fewer >=20 MeV neutron collisions than FLUKA
   despite equal per-collision production, when both should use the same PEANUT
   cross section and final state. Candidates not tested: neutron elastic scattering
   above 20 MeV (G4 hadElastic vs FLUKA; the G4 elastic cross section is identical
   in native and interface, FLUKA's was not extracted), differences in how the
   >= 20 MeV neutron population is degraded, and the interface's treatment of
   proton-parent collisions.

9. **Per-process absolute Z-profiles.** Companion to step 2's fraction-of-flux
   panel: the same origin-tagged data plotted as absolute value_per_primary vs z,
   one curve per category, native (solid) vs interface (dashed), log scale
   (`analyze_neutron_origin_absolute.py`, `plots/NeutOriginAbs_W50_<E>MeV.png`).
   No new information beyond steps 2 and 7-8 -- same 5000-evt mini runs, no error
   bars -- provided because the fraction view alone doesn't show the absolute
   scale of each category or make the native/interface offset at 200/500 MeV
   visible category-by-category.

10. **Reference cross-section plot.** `xs/plot_xs_reference.py` renders
    `xs_vs_evaluated.csv` (steps 3, 6) as `plots/XS_reference_W_nonelastic.png`:
    G4 native and interface against JENDL/HE-2007 and TENDL-2023, with a
    ratio-to-evaluated panel. Same numbers as step 6's table, plotted for citation.
    Check the library citation strings in the script's docstring against each
    library's own documentation before using them in a publication -- they were
    written from memory of the retrieval, not copied from a citable source.

11. **Attempted: FLUKA's own elastic cross section, to compare directly against
    G4's hadElastic (which is identical in native and interface -- step 8's elastic
    check already established this). Two methods tried; neither worked; the question
    is left open.**

    First, checked whether FLUKA's elastic cross section is queryable at all:
    `fluka_interface.hh` exposes exactly one function, `computeInelasticScatteringXS`
    -- no elastic equivalent. No cross-section-dump utility exists among the FLUKA
    binaries or in the manual either. So there is no direct query path, unlike
    inelastic (which IS real FLUKA physics -- `FLUKAInelasticScatteringXS::
    GetIsoCrossSection` calls `fluka_interface::computeInelasticScatteringXS`
    directly, confirmed by reading both files).

    Considered writing a new FlukaInterface wrapper mirroring
    `computeInelasticScatteringXS` for elastic (edits the shared bridge library,
    not just this project) -- set aside as more invasive than trying a
    transport-based method first.

    Tried deriving an effective cross section from FLUKA's standard `USRCOLL` +
    `USRTRACK` scoring cards (`fluka_prodtally/make_xscheck_input.py`,
    `run_xscheck.sh`, `runs_xscheck/`, 10 jobs x 20k events per energy, NEUTRON in
    SLABREG, stock `fluka` executable -- no source modification needed, which is
    why this was tried first). The intended identity was
    Sigma_tot(E) = collision-density-fluence(E) / track-length-fluence(E), by
    analogy with the standard MC "collision density / flux = macroscopic cross
    section" technique used in other codes. **This was a misreading of the FLUKA
    manual.** USRCOLL and USRTRACK are two independent ESTIMATORS OF THE SAME
    QUANTITY (fluence) -- USRCOLL's "collisions weighted by the mean free path at
    the collision point" is a variance-reduction technique for estimating fluence
    via collisions, not a collision-rate tally to divide against track length. The
    output confirms this: raw per-bin USRCOLL and USRTRACK values are consistent
    with each other (not with a ratio implying a cross section), and taking their
    ratio gave ~16 barn/atom for tungsten's total neutron cross section --
    physically impossible (known values are a few barn). Caught by a physical
    sanity check on the output, not before running the campaign; the wrong
    approach was only found out AFTER the 30 FLUKA jobs completed.

    Left open: FLUKA's own elastic cross section on W is not established by this
    investigation. What IS established (step 8's elastic check, G4-only): G4's
    hadElastic is identical in native and interface, and interface has a smaller
    >=20 MeV elastic collision count than FLUKA by roughly the same fraction as its
    inelastic deficit -- consistent with a smaller >=20 MeV neutron population
    driving both, but not a confirmed cross-section-level cause.

12. **G4-side statistical error bars, native vs interface (5-seed batch method).**
    Ran 5 independent-seed repeats of both builds (`/random/setSeeds`, confirmed to
    actually change the RNG stream and be reproducible for a fixed seed --
    `seeds/run_seeded.sh`) for the two G4 diagnostics compared most directly in
    this study: origin composition (5000 evt/seed, 50/200/500 MeV,
    `seeds/origin_{native,interface}_{E}/seed1..5`) and neutron yield/elastic
    (20000 evt/seed, 200/500 MeV, `seeds/yield_{native,interface}_{E}/seed1..5`).
    Error = standard error of the mean across the 5 seeds (same batch idea as the
    FLUKA errors in steps 8/11).

    Origin composition (`analyze_neutron_origin_witherr.py`,
    `plots/NeutOriginErr_W50_<E>MeV.png`, `neutron_origin_witherr_summary.csv`):
    native/interface differences in the exit-most 10 z-bins' fraction-of-flux are
    small but some are now formally significant (|diff|/sigma up to ~14 at
    200 MeV, PrimaryTransport fraction 0.0025 vs 0.0040) -- real, repeatable
    differences, but still sub-percentage-point in size and not a qualitative
    change to step 2's conclusion (composition shape doesn't explain the flux
    ratio drift/offsets).

    Neutron yield and elastic collisions per primary (>=20 MeV parent), with
    proper errors now (`analyze_yield_elastic_witherr.py`,
    `yield_elastic_witherr_summary.csv`) -- confirms step 8's single-seed point
    estimates were not a statistical fluke:

    | E [MeV] | quantity | native | interface | ratio | significance |
    |---|---|---|---|---|---|
    | 200 | neutrons/primary | 16.709+/-0.024 | 14.703+/-0.019 | 0.880+/-0.002 | 65 sigma |
    | 200 | elastic coll/primary | 2.905+/-0.009 | 2.433+/-0.005 | 0.838+/-0.003 | 47 sigma |
    | 500 | neutrons/primary | 30.703+/-0.036 | 28.370+/-0.026 | 0.924+/-0.001 | 53 sigma |
    | 500 | elastic coll/primary | 4.888+/-0.008 | 4.348+/-0.009 | 0.889+/-0.002 | 44 sigma |

    (A first version of this comparison had a tuple-unpacking bug that silently
    produced nonsense near-zero neutron/primary values; caught by comparing
    against step 8's already-known point estimate before trusting it -- worth
    remembering as a general check when aggregating multi-seed results.)

13. **"Other" category breakdown** (raw creator-process name behind the coarse
    origin categories, esp. "Other" -- new `MeshSD::WriteOriginDetailCSV`,
    `NeutFluxByOriginDetail_<tag>.csv`, global total not per-z, same idiom as
    SteppingAction's PhotOriginDetail_*.csv). "Other" is confirmed negligible
    (~0.03% of total flux, unchanged from step 2's estimate) and NOT a hidden
    physics channel: at 500 MeV it's dominated by `hBertiniCaptureAtRest`
    (stopped-particle nuclear capture emitting a neutron; ~0.09-0.15% of total
    flux by itself, an order of magnitude above anything else in the bucket),
    with `photonNuclear` a distant second (~0.001-0.002%) and a long tail of
    further minor channels (`Radioactivation`, `muMinusCaptureAtRest`, ...).
    `InelasticSecondary`/`EvaporationLike` aren't separable in this file (the KE
    split isn't recorded per raw process), only distinguishable from `Other`.

## Caveats and open items

- **200 MeV control (20k evt): cross-section-only is not interface-like there**
  (slope +0.0018/cm, exit ratio 1.13, vs native -0.0006 and interface -0.0001).
  FLUKA's cross section is ~6% lower at 150-200 MeV; PEANUT's final state
  appears to offset that in the full interface. So the cross-section
  explanation is established for the 50 MeV anomaly, not as a general rule.
- The 50 MeV residual at the exit (1.044 vs 1.018) is not quantified; it is
  plausibly low-statistics noise in the steeply falling exit bins but that
  was not tested.
- The interface cross section is compared with native and with evaluated data
  directly, and with standalone FLUKA only indirectly (through the flux
  agreement). Standalone FLUKA's own (n,inel) cross section for W was not
  extracted.
- The constant offsets at 200 and 500 MeV are accounted for at the level of neutron
  production (steps 7-8); what makes the interface run fewer >=20 MeV neutron
  collisions per primary than FLUKA (-4%/-6%) is not yet identified.
- The composition diagnostic (Method A) used 5000-event runs, so its
  differences of ~1 pp are near the noise floor. That is enough to show there
  is no large native-vs-interface composition difference, not to show they
  are identical.
- "EvaporationLike" is an energy heuristic, not a model tag (below).
- **No statistical error bars anywhere in this study (steps 1-10 plots), except
  where noted below.** Reasons differ by data type:
    - Z-profile / origin / yield tallies (G4, all steps): single-seed runs, and
      track-length or per-collision accumulations rather than simple Poisson
      counts, so the existing `plot_comparison.py` Poisson-reconstruction
      (`g4_bdx_stat_error`, used only for the pre-existing BdxNeut/Prot/Phot/CHad
      boundary-crossing spectra) does not apply. Getting a real G4 error needs
      several independent-seed sub-runs (batch method); not done.
    - FLUKA cross section (steps 3-6, `xsprobe`): deterministic data-set query,
      not a Monte Carlo result -- no statistical error exists to report.
    - **FLUKA neutron-yield/elastic tally (steps 8, this update): CAN be
      error-barred for free**, since it was already run as 10 independent-seed
      jobs (`runs_W/<E>MeV/s1..s10`) that were summed rather than kept separate.
      `compare_neutron_yield_fluka_err.py` computes the batch-to-batch standard
      error of the mean: neutrons/primary (>=20 MeV n collisions) is
      5.270+/-0.003 (50 MeV), 15.335+/-0.009 (200 MeV), 30.277+/-0.027 (500 MeV)
      -- 0.1% in all three cases. This confirms the native/interface deficits and
      excesses reported in step 8 (2-9%) are far outside FLUKA's own statistical
      noise; it does not give a G4-side error to compare against.
- **FLUKA's own elastic cross section is not established** (step 11) -- two methods
  tried (USRCOLL/USRTRACK ratio, wrong approach per manual re-read; a new
  FlukaInterface wrapper, not attempted, higher risk/blast-radius). The reason
  interface has fewer >=20 MeV neutron collisions than FLUKA remains open.
- Not done: energy-banded z-profiles, G4-side statistical errors (batch method, all
  diagnostics), and a native-cross-section-in-interface-model run (the reverse
  of step 4).

## Method

**A. Origin-tagged flux** (`MeshSD::ClassifyNeutronOrigin`, `MeshSD.cc`).
Every step of every neutron in the slab is binned by the track's category,
XY-integrated, on the same 105 z-bins as the existing tally (the existing
NeutFlux_Zproj output is unchanged). Categories:
- `PrimaryTransport`: no creator process (the beam neutron, incl. elastic scatters).
- `InelasticSecondary`: creator process name contains "Inelastic", vertex KE >= 4 MeV.
- `EvaporationLike`: same creator process, vertex KE < 4 MeV.
- `Other`: any other creator process (mean fraction 0.03%).

`GetCreatorProcess()` cannot separate cascade from evaporation neutrons
(one `*Inelastic` process returns the whole final state), so the 4 MeV
split is a spectral heuristic (evaporation spectra off W peak at ~1-2 MeV).
`G4Track::GetCreatorModelName()` exists in Geant4 11.2 but would only
identify the top-level model (Bertini / FTFP / `FLUKANuclearInelasticModel`
/ HP); each returns cascade and de-excitation products under one model ID.
It is not used here.

**B. Cross-section probe** (`probe/xsprobe.cc`, CMake target `xsprobe`).
Builds the physics list, then queries `G4HadronicProcessStore` for the
inelastic, elastic and capture cross section per W atom. Outputs in `xs/`.

**C. Cross-section isolation** (`PhysicsListFluka`, `xsOnly` mode;
`analyze_xsonly_check.py`) and energy-windowed variant (`WindowedFlukaXS`,
`G4FLUKA_XSWIN="lo,hi"`; runs in `xswin_*/`, summary `xswindow_summary.csv`).
Window edges create step discontinuities in the cross section, by design.

**D. Evaluated data** (`xs/endf_mf3.py` minimal ENDF-6 MF3 reader,
`xs/compare_evaluated.py`; raw ENDF files in `xs/evaluated/`).

## Files

| Path (under `g4fluka/`) | Content |
|---|---|
| `zprofdiag/W50_{native,interface}/NeutFluxByOrigin_Zproj_G4_W_50cm_<E>MeV.csv` | origin-tagged flux per z-bin (5000 evt) |
| `zprofdiag/NeutFluxByOrigin_tidy_W50.csv` | long-form: z_cm, energy, build, process_tag, fraction_of_flux |
| `zprofdiag/plots/NeutOrigin_W50_<E>MeV.png` | flux profile + ratio panel + composition |
| `zprofdiag/analyze_neutron_origin_W50.py` | produces the two items above |
| `zprofdiag/xs/xs_{native,interface,nativemodel_flukaxs}.csv` | cross-section probe output |
| `zprofdiag/xsonly_{50,200}/`, `zprofdiag/xswin_*/` | cross-section-isolation and windowed runs |
| `zprofdiag/xswindow_summary.csv` | window slopes |
| `fluka_prodtally/{build_W,runs_W,run_prodtally_W.sh}`, `zprofdiag/compare_neutron_yield_fluka.py`, `fluka_neutron_yield_comparison.csv` | FLUKA-side neutron production tally on W and comparison |
| `zprofdiag/xs/xs_vs_evaluated.csv`, `channel_breakdown_TENDL2023.csv`, `evaluated/` | evaluated-data comparison |
| `zprofdiag/analyze_neutron_origin_absolute.py`, `plots/NeutOriginAbs_W50_*.png` | absolute per-process Z-profiles |
| `zprofdiag/xs/plot_xs_reference.py`, `plots/XS_reference_W_nonelastic.png` | cross-section reference plot |
| `zprofdiag/compare_neutron_yield_fluka_err.py` | FLUKA batch-to-batch statistical error on neutron yield |
| `fluka_prodtally/make_xscheck_input.py`, `run_xscheck.sh`, `runs_xscheck/`, `parse_usrcoll_track.py`, `zprofdiag/xs/compare_elastic_xs.py` | attempted (unsuccessful) FLUKA elastic-XS extraction, step 11 -- kept for the negative result, do not reuse the Sigma=coll/track method |
| `zprofdiag/seeds/run_seeded.sh`, `seeds/{origin,yield}_{native,interface}_<E>/seed1..5/` | 5-seed G4 batch runs (step 12) |
| `zprofdiag/analyze_neutron_origin_witherr.py`, `plots/NeutOriginErr_W50_*.png`, `neutron_origin_witherr_summary.csv` | origin composition with error bars |
| `zprofdiag/analyze_yield_elastic_witherr.py`, `yield_elastic_witherr_summary.csv` | neutron yield/elastic with error bars |
| `NeutFluxByOriginDetail_<tag>.csv` (in each `W50_{native,interface}`/`seeds/.../seed*` dir) | raw creator-process detail behind "Other" (step 13) |
| `zprofdiag/analyze_xsonly_check.py`, `xsonly_check_summary.csv`, `plots/XSonly_W50_*.png` | isolation comparison |
| `interfacediag/W50/NeutFlux_Zproj_flukaInterface_W50_<E>MeV.csv` | existing full-stat native/interface/FLUKA reference |

## Running the interface build (not documented elsewhere)

`build_fluka/g4fluka` needs, at runtime: the `fluka` binary on `PATH`,
`source FlukaInterface/env_FLUKA.sh` (sets `FLUKA_PATH`, `FLUKADATA`), and
`G4FLUKA_PHYSLIST=interface` (or `nativemodel_flukaxs`). With
`G4FLUKA_PHYSLIST` unset it silently runs stock FTFP_BERT_HP, bit-identical
to the native build, with no warning; with `FLUKA_PATH` unset it aborts.
The first interface batch of this study hit exactly that. Run tags do not
distinguish builds, so use separate output directories, and check a fresh
interface run against native (e.g. `md5sum` a shared CSV) before trusting it.
