# bpe105-photon-diagnostics — findings handoff
Reconstructed 2026-11-06 from: `interfacediag/BPE105_PHOTON_ENERGY_INTEGRAL_200MEV_GAP.md`, `interfacediag/BPE105_PHOTSPECTRUM_10MEV_KINK.md`, `interfacediag/BPE_PHOTON_TAIL_HANDOFF2.md`, commits `bc26814..e2635a8`. No original session.

Date range / commits:
- Physics work spans 2026-08-07 to 2026-09-24. The dates come from the sources' own stated dates (2026-09-23 and 2026-09-24 in the kink note) and from the modification times of the named outputs: `interfacediag/BPE105/photon_residual_accounting.csv` 2026-08-07, `interfacediag/plots/photon_energy_integral_comparison.png` 2026-08-12, `fluka_prodtally/analysis_*MeV.txt` and `lowEneutron/*` 2026-09-24.
- The range contains one commit, `e2635a8` (2026-10-12, "Snapshot diagnostic code and add all-hadron FLUKA interface mode"). It committed all three sources, the scripts and the G4 instrumentation in bulk. The commit date is not a physics date.
- **Later amendment outside the range:** commit `4e23685` (2026-10-27) rewrote part of `BPE105_PHOTSPECTRUM_10MEV_KINK.md` (Follow-up 2 and the Follow-up 3/5 wording). It reattributes the mechanism of the carbon lines using `phase0/BPE_SHARED_EXCESS.md`. Both versions are recorded below.
- **Filename date: 2026-09-24**, the last physics work in these sources. I did not use 2026-10-27, even though the rule says a later material change sets the date. That change came from a different study, with its own new runs (manifest row 3, `bpe-photon-excess`), not from a reattribution inside this work. The manifest's decision rule ties the date to changes "in that session". The user may prefer 2026-10-27.

Scope note:
- All runs here are the old n/p-only interface mode (`G4FLUKA_PHYSLIST=interface`), not the paper's unified configuration.
- Many claims compare native Geant4 against FLUKA. They are recorded because the sources make them, but they are tagged **[native-only]**. Under the paper's interface-only scope (`paper/CLAUDE.md`) they are context at most.

## Claims

### A. Total photon energy out, BPE 10.5 cm (source: `BPE105_PHOTON_ENERGY_INTEGRAL_200MEV_GAP.md`)

- Claim A1 [native-only]: total energy carried out by boundary photons at 200 MeV is native/FLUKA 3.61x; at 500 MeV native and FLUKA agree (0.99x).
  Evidence: `interfacediag/photon_energy_integral_comparison.csv` (native 0.32098736224837615 vs FLUKA 0.08889083004684949 MeV/primary at 200 MeV; 2.9718789944009076 vs 2.9891790688552917 at 500 MeV); plot `interfacediag/plots/photon_energy_integral_comparison.png`; script `interfacediag/analyze_photon_energy_integral.py`.
  Status: settled (11.2-era spectra).
- Claim A2: interface/FLUKA total photon energy out at 200 MeV is 1.27x. The band decomposition (MeV/primary, native | interface | FLUKA) is: 0.1-0.5 MeV 0.031|0.015|0.0125; 0.5-2 0.057|0.012|0.0062; 2-4 0.064|0.019|0.016; 4-10 0.142|0.046|0.047; 10-20 0.026|0.009|0.0003; >=20 0.001|0.011|0.007. Native's excess is "~42% in 0.5-4 MeV, ~41% in 4-10, ~11% in 10-20", so the gap is broadband.
  Evidence: stated in the source as a "band decomposition of the existing PhotSpectrum CSVs" (`interfacediag/BPE105/PhotSpectrum_flukaInterface_BPE105_200MeV.csv` exists and has a `G4interface_` column). `analyze_photon_energy_integral.py` deliberately skips the interface column (its docstring, lines 19-20 and 79), and `photon_energy_integral_comparison.csv` has no interface rows. No script or saved output for the decomposition is named.
  Status: open (asserted in the source; no saved output found).
- Claim A3: at 500 MeV, the π⁰-decay EM shower carries "~2.1 of ~3.0 MeV" of the photon energy out.
  Evidence: none beyond the source sentence.
  Status: open (asserted, no evidence found).

### B. FLUKA standalone production-side γ tally vs the interface (source: same file; this is the main interface-relevant result)

- Claim B1: for neutron inelastic collisions on carbon with parent KE >= 20 MeV, FLUKA standalone and PEANUT-via-interface produce the same gammas per collision. Pooled parent bins, γ >= 0.1 MeV, FLUKA / native / interface:
  - 50 MeV 0.318 / 1.891 / 0.294;
  - 200 MeV 0.214 / 1.818 / 0.216;
  - 500 MeV 0.174 / 1.821 / 0.181.

  At 200 MeV the per-band ratios int/FL are 1.07 (0.1-0.5), 1.03 (0.5-4), 0.93 (4-5), 0.96 (5-8), 0.97 (8-10), 1.06 (10-20).
  Evidence: `fluka_prodtally/analysis_{50,200,500}MeV.txt` ("parent KE pooled" blocks). FLUKA side: `fluka_prodtally/build/prodtally.f` + `mgdraw.f`, `run_prodtally.sh`, `analyze_prodtally.py`. G4 side: `ProdGammaPerCollision` tally (`SteppingAction`, commit `e2635a8`).
  Status: settled.
- Claim B2: the yields conditioned on the residual nucleus agree ion by ion, FLUKA vs interface. At 200 MeV:
  - C12 → 1.039 vs 1.048 gammas >= 4 MeV;
  - none / Li6 / Be9 → 0;
  - Li7 → 0.252 vs 0.258 (0.1-0.5 MeV);
  - B10 → 0.663 vs 0.703 (0.5-4 MeV).

  The source rounds these to 1.04 vs 1.05, 0.25 and 0.66 vs 0.70.
  Evidence: `fluka_prodtally/analysis_200MeV.txt`, "residual ion for C target" table.
  Status: settled.
- Claim B3: other species multiplicities per C collision agree within ~15%, FLUKA vs interface at 200 MeV:
  - α 0.998 / 0.937;
  - n 1.568 / 1.475;
  - p 0.824 / 0.756.

  The deuteron mean KE differs: 10.24 vs 30.43 MeV. The source says "not chased".
  Evidence: `fluka_prodtally/analysis_200MeV.txt`, species table.
  Status: settled (multiplicities). The deuteron KE difference is open, not investigated.
- Claim B4 [native-only]: native Bertini/FTFP over-produces gammas by ~8.5x per collision (1.818 vs 0.214 at 200 MeV): soft 0.1-4 MeV ~8-40x, 5-10 MeV ~5x, 4.44 MeV line ~1x. Native emits ~1.8 γ/collision almost independent of the final state; FLUKA's gammas are tied to an excited residual.
  Evidence: `fluka_prodtally/analysis_200MeV.txt` (nat/FL columns, residual table).
  Status: settled as a measurement; out of paper scope.

### C. The ~1e-2 GeV kink in the BPE 200 MeV photon spectrum (source: `BPE105_PHOTSPECTRUM_10MEV_KINK.md`)

- Claim C-1: the kink is not the interface's 20 MeV activation threshold. The 20 MeV split applies only to neutronInelastic (FLUKA at >= 20 MeV, NeutronHP below). In this mode protonInelastic goes to FLUKA/PEANUT with no low-energy floor. Neutron capture is stock FTFP_BERT_HP. No curve shows a break at 0.02 GeV.
  Evidence: `src/PhysicsListFluka.cc` at `e2635a8` (`kFlukaMinE = kHPMaxE = 20 MeV`, lines 69-70; neutron call with `true` line 136, proton call with `false` line 138); plot `interfacediag/plots/PhotSpectrum_flukaInterface_BPE105_200MeV_zoom10MeV.png`; script `interfacediag/analyze_photspectrum_10MeV_kink_BPE.py`.
  Status: settled (the hypothesis is rejected).
- Claim C-2: the spectrum binning is not the cause. There are 100 log bins over 1e-4–0.5 GeV, with a constant ratio of 1.088904 and no gaps.
  Evidence: `interfacediag/BPE105/PhotSpectrum_flukaInterface_BPE105_200MeV.csv` (first rows 1.000000e-04 → 1.088904e-04 → 1.185713e-04). Uniformity across all 100 bins is asserted in the source; I did not recheck it.
  Status: settled.
- Claim C-3: the first reading was that all three curves (native, interface, FLUKA) fall off together, that this is "a real, shared physics feature", and that the gap is a "quiet zone" between de-excitation/capture lines and π⁰/bremsstrahlung photons.
  Evidence: kink note, "Bottom line" and Task 3. The quiet-zone reading is "not separately confirmed here".
  Status: superseded (by the drop-off-shift follow-up in the same note, 2026-09-23). That follow-up found an excess at 10-20 MeV specific to the interface (C-4).
- Claim C-4: FLUKA's drop-off sits at lower energy. At the 1e-7 cm⁻² GeV⁻¹ primary⁻¹ crossing:
  - native: predicted shift 1.89x from its bulk offset (9.38x), observed 1.86x;
  - interface: predicted 1.08x from its bulk offset (1.30x), observed 1.68x.

  So the interface has an excess at 10-20 MeV that its bulk offset does not explain.
  Evidence: plot `interfacediag/plots/PhotSpectrum_flukaInterface_BPE105_200MeV_dropoffshift.png` (the numbers are printed in the panel titles and legends); script `interfacediag/analyze_photspectrum_dropoff_shift.py`.
  Status: settled.
- Claim C-5: with photons split by parent-neutron KE, the interface's Above20MeV (PEANUT) neutronInelastic component falls to zero by ~0.0104 GeV. The Below20MeV (NeutronHP) component then carries 80-100% of the interface spectrum at ~0.0104-0.0159 GeV. Native's Above20MeV (Bertini) component persists to ~0.019 GeV.
  Evidence: `interfacediag/BPE105/PhotNeutronKESplitByEnergy_FlukaBPE_10.5cm_200MeV.csv`; plot `interfacediag/plots/PhotSpectrum_flukaInterface_BPE105_200MeV_neutronKEdecomp.png`; script `interfacediag/analyze_photspectrum_neutronKE_decomposition.py`; new tally `fPhotNeutronKESplitByEnergy{Count,Weight}` (`include/SteppingAction.hh`, commit `e2635a8`); macros `procdiag/procdiag_BPE_200only.mac`, `interfacediag/interfacediag_BPE_200only.mac`.
  Status: settled as an observation.
- Claim C-6: the interface shoulder is explained because "FLUKA/PEANUT's own gamma de-excitation tail for the ≥20 MeV-neutron-KE cascade cuts off substantially harder (~10 MeV) than G4-native's does for the same population (~19 MeV)", described as "a genuine FLUKA-vs-G4 nuclear de-excitation modeling difference".
  Evidence: kink note, section after C-4.
  Status: superseded. The same note downgraded it on 2026-09-24: it "compares PEANUT to Bertini, not to FLUKA, and does not by itself explain the FLUKA-vs-interface gap". Follow-ups 2-3 (2026-09-24, below) replaced it.
- Claim C-7: the alternative candidates for why FLUKA lacks the shoulder were FLUKA's γ group structure below 20 MeV, and the C-12 9.6/12.7/15.1 MeV lines.
  Evidence: kink note, "PARTIALLY IDENTIFIED" paragraph.
  Status: superseded (2026-09-24, Follow-up 2). The group-edge candidate was rejected ("pointwise mode generates gammas via FLUKA's own de-excitation model, not the 42-group matrix"). The carbon-line candidate was confirmed (C-8).
- Claim C-8: isolated 14 and 18 MeV neutron beams on BPE 10.5 cm (no PEANUT, no 20 MeV split) give G4 (FTFP_BERT_HP / NeutronHP) discrete lines near 9.6, 12.7 and 15-16 MeV. FLUKA (PRECISIO, pointwise JEFF-3.3) does not reproduce them. The 4.44 MeV C-12 line agrees. The 15-16 MeV lines are absent at 14 MeV and present at 18 MeV. Over 99% of G4 gammas >= 5 MeV come from neutronInelastic on Z=6. The stated boundary-fluence ratios G4/FLUKA are:
  - 2-5 MeV 1.6-2.2x;
  - 5-8 MeV 3-5x;
  - 8-10 MeV 34x (14 MeV beam) / 115x (18 MeV);
  - 10-14 MeV 22-320x;
  - 14-20 MeV ~1000x (18 MeV).

  Evidence: plot `lowEneutron/lowE_neutron_photons_G4_vs_FLUKA.png` (the lines and the 4.44 MeV agreement are visible); script `lowEneutron/analyze_lowE_neutron_photons.py`; data `lowEneutron/g4_14MeV/`, `g4_18MeV/`, `fluka_csv/`, `fluka_lis/`; new tally `GammaProdByTarget_*.csv`; macros `lowEneutron/lowE_14MeV.mac`, `lowE_18MeV.mac`.
  Status: settled for the line structure and the 4.44 MeV agreement (plot). The band-ratio numbers are open: the script prints them and no output is saved.
- Claim C-9: the original mechanism reading, as committed in `e2635a8`. The shoulder is "G4 NeutronHP 12C(n,n'g) discrete gammas … which FLUKA's pointwise treatment does not produce at that level". The untested guess was that FLUKA's light-nucleus de-excitation (Fermi break-up) sends excited C-12 to α/3α, while "NeutronHP uses evaluated photon-production data". The note added that "the C-12 9.64 MeV level is essentially a 3-alpha emitter (gamma branch ~1e-6), so a large 9-10 MeV G4 line may itself be unphysical".
  Evidence: `git show e2635a8:interfacediag/BPE105_PHOTSPECTRUM_10MEV_KINK.md`, Follow-up 2.
  Status: superseded (by commit `4e23685`, 2026-10-27, via `phase0/BPE_SHARED_EXCESS.md`; see C-10).
- Claim C-10: revised mechanism (2026-10-27). The lines are not evaluated photon-production data:
  - The C-nat file in G4NDL4.7.1 flags the 12C(n,n') levels from 7.65 MeV upward (MT 52-91) with LR=23, which means break-up into 3α. Its photon data cover only the 4.44 MeV line.
  - By default `G4ParticleHPInelasticCompFS` ignores LR and de-excites with γ from the legacy table `Inelastic/Gammas/z6.a12`.
  - NRESP71 (`/process/had/particle_hp/use_NRESP71_model true`, off by default) does the break-up instead. With it, the interface 8-20 MeV band goes from 2.49 / 1.62 to 1.07 / 0.81 of FLUKA at 50 / 200 MeV, and the shoulder disappears.

  Evidence: kink note as amended in commit `4e23685`. The named file `phase0/BPE_SHARED_EXCESS.md` states the LR=23 and `z6.a12` mechanism (lines 23, 27). For the NRESP71 effect it gives a range, "from 1.1–2.5 down to 0.8–1.07" for ≥50 MeV (line 49). I did not find the exact pairs 2.49 / 1.62 → 1.07 / 0.81 in that file.
  Status: settled as the current attribution. The evidence belongs to the BPE shared-excess study (manifest row 3), outside this range, so the synthesis should take the numbers from that row. The exact 2.49/1.62/1.07/0.81 values are open here.
- Claim C-11: in the 200 MeV run, the interface's 10-20 MeV photons are ~94% neutronInelastic on carbon from parent neutrons below 20 MeV (NeutronHP); PEANUT carbon photons contribute 1.6%. At 12-14 MeV the shares are 100% / 0%. Native's 10-20 MeV photons are 21% HP-carbon and 67% from parent >= 20 MeV carbon (Bertini).
  Evidence: plot `lowEneutron/link200_carbon_attribution.png`; script `lowEneutron/analyze_link200.py`; data `lowEneutron/g4_200MeV_{native,interface}/` (2M events each); new tally `PhotByKEandZ_*.csv`; macro `lowEneutron/link200_2M.mac`.
  Status: settled (attribution, plot exists). The table numbers are open: the script prints them and no output is saved. The source's caveat: the 10-12 MeV interface band has 42% non-neutronInelastic flux at low counts.
- Claim C-12: closure check, 2M interface run vs FLUKA 200 MeV (`imports`). The interface full curve crosses 1e-7 at 17.7 MeV. With the HP-carbon component subtracted it crosses at 10.4 MeV; FLUKA crosses at 11.0 MeV. Band ratios to FLUKA, full → minus HP-carbon:
  - 8-10 MeV 1.42 → 0.95;
  - 14-20 MeV 22.7 → 0.64;
  - 12-14 MeV 25 → 5.3 (low counts).

  Evidence: kink note, Follow-up 3 closure paragraph. No script or saved output is named for these numbers (presumably `analyze_link200.py`).
  Status: open (asserted; no saved output found).
- Claim C-13 [native-only]: native/interface photon flux by parent-KE class at 200 MeV:
  - Below20 1.03-1.24 in every band (sanity check, identical HP physics);
  - Above20 6.8x (0.5-4 MeV), 5.4x (5-8), 4.3x (8-10), 87x (10-20).

  The 4-5 MeV band agrees at ~1x across all three curves.
  Evidence: kink note, "Native check" paragraph. No saved output named.
  Status: open (asserted). Out of paper scope.
- Claim C-14 [native-only]: per carbon collision with parent >= 20 MeV, native emits 1.81-1.83 γ against 0.21-0.35 from the interface (ratio 5.1-8.8x). The offset is mainly multiplicity, with a soft 0.1-0.5 MeV population that is 37% of native gammas.
  Evidence: `lowEneutron/mult_{native,interface}/`, `lowEneutron/analyze_mult.py`, `ProdGammaPerCollision_*.csv`, macro `lowEneutron/mult200_1M.mac`.
  Status: settled as a measurement (data dirs exist). The numbers are printed by the script, not saved. Out of paper scope.
- Claim C-15: the shoulder mechanism is the same at 50 MeV: 97.4% of the interface's 10-20 MeV flux is HP-carbon (200 MeV: 95.2%). At 500 MeV the band is swamped by the π⁰-fed EM shower (interface: 9.8% HP-carbon, 75.6% eBrem, 12.9% annihilation). The absolute HP-carbon 10-20 MeV fluence is 2.8e-8, 9.1e-9 and 9.9e-9 cm⁻²/primary (50/200/500 MeV). Interface/FLUKA in the 10-20 MeV band is 25x, 25x, 1.0x (50, 200, 500); native/FLUKA is 52x, 49x, 2.5x.
  Evidence: `lowEneutron/all_{50,200,500}_{native,interface}/` (1M events), `lowEneutron/analyze_all.py`, macros `lowEneutron/all_*MeV_1M.mac`; tallies `PhotOriginByEnergy`, `ProdInventory`, `ProdResidual` (commit `e2635a8`).
  Status: settled as a measurement on the pre-NRESP71 configuration. The numbers are printed by the script, not saved. The interface 25x factors are superseded in practice by C-10 (NRESP71 removes the shoulder).
- Claim C-16: below the shoulder, the interface's gammas are tied to the residual and line-like:
  - no heavy residual (37% of collisions) → 0 γ;
  - C12 → 1.05 γ >= 4 MeV;
  - B10 → 0.71 (0.5-4 MeV);
  - Li7/Be7 → 0.25-0.34 (0.1-0.5 MeV).

  [native-only part] Native emits a channel-independent ~1.5 γ/collision soft background, plus a channel-dependent part above 4 MeV. Native leaves Be8 in ~20% of collisions (interface 0). PEANUT gives more α (0.93 vs 0.67).
  Evidence: as C-15 (`ProdResidual`, `ProdInventory`, `analyze_all.py`). The FLUKA-standalone counterpart is B2.
  Status: settled (interface part, consistent with B2's saved FLUKA numbers). The native part is out of scope.
- Claim C-17: the shoulder was offered as "a concrete, localized lead on the interface/FLUKA 'unexplained-real-gap' residual". The integrated BdxPhot interface/FLUKA ratio is 1.1679635077135295 / 1.363758223340408 / 1.2973361902743725 at 50 / 200 / 500 MeV, with every verdict "unexplained-real-gap".
  Evidence: `interfacediag/BPE105/photon_residual_accounting.csv` (2026-08-07; FLUKA column `BdxIntegral_FLUKA_proThOff`); script `interfacediag/analyze_residual_accounting.py`.
  Status: the ratios are settled for that 11.2-era configuration. The "lead" reading is superseded (commit `4e23685`, 2026-10-27): the carbon lines "carry only 2-10% of the excess count". The integrated 1.2-1.4 ratio comes from the same break-up issue at lower energies plus radioactive decay. `phase0/BPE_SHARED_EXCESS.md` line 18 states the 2–10%.

### D. Photon tail near the beam energy (source: `BPE_PHOTON_TAIL_HANDOFF2.md`, undated; outputs dated 2026-09-23/24)

- Claim D1: the photon tail `[E_beam/10, E_beam]` is not a distinct mechanism. It is dominated by `Decay` (π⁰→2γ) in every sub-bin at 500 MeV (97-100%), and above ~50 MeV at 200 MeV. This holds in both the native and interface builds. The "noisy shoulder" at 500 MeV is the same population thinning out at the kinematic edge: 14 native / 54 interface raw photons in 315-500 MeV.
  Evidence: `interfacediag/photon_tail_origin_comparison.csv` (e.g. interface 500 MeV bins 0.9735221 … 1.0 Decay; native 500 MeV 0.9878246 … 1.0); script `interfacediag/analyze_photon_tail_origin.py`; per-run `interfacediag/BPE105/PhotOriginTail_FlukaBPE_10.5cm_{200,500}MeV.csv`, `procdiag/BPE105/PhotOriginTail_…`; tally `fPhotOriginTail` (commit `e2635a8`); 200 MeV 5M-event pass via `interfacediag/run_interfacediag_BPE_200only_highstat.sh` / `procdiag/run_procdiag_BPE_200only_highstat.sh`.
  Status: settled. The top sub-bins are thin (200 MeV 126-200 MeV: N=1 native / N=5 interface), so the source calls those bins "directionally solid … not statistically tight".
- Claim D2: at 200 MeV only, the lowest tail sub-bin (20.0-31.7 MeV) is dominated by direct hadronic gammas: native neutronInelastic 0.7188579 (N=89), interface tInelastic 0.9500772 (N=41). At 31.7-50.2 MeV native is still neutronInelastic (0.9462726) and the interface is Decay (0.9720598).
  Evidence: `interfacediag/photon_tail_origin_comparison.csv`.
  Status: settled. The source attributes the native vs interface tag difference to Poisson noise; that is not tested.
- Claim D3: the tail handoff describes a "closed BPE photon-excess finding (57-65% explained by the nuclear de-excitation model, 17-36% real residual not chased further)". It places the tail's π⁰ population as "already implicated in the bulk residual".
  Evidence: none. No file is named for the 57-65% / 17-36% figures or for the π⁰ attribution of the bulk residual.
  Status: open (asserted, no evidence found). It may conflict with C-17's later attribution (break-up + radioactive decay); see Open questions.

### E. Interface handling of residuals

- Claim E1: the interface hands Geant4 a ground-state residual ion (`G4IonTable::GetIon(Z,A)`, no excitation). All PEANUT gammas must therefore come from FLUKA's internal de-excitation.
  Evidence: kink note, Follow-up 5 caveat (ii). No code path or file is cited. B1/B2 (FLUKA standalone = interface per collision) agree with it, but do not test it directly.
  Status: open (asserted from a code reading, no pointer).

## Methods details worth stating in the paper

- **Interface mode in this work:** `G4FLUKA_PHYSLIST=interface`, which swaps neutronInelastic (FLUKA XS + PEANUT at >= 20 MeV, NeutronHP below; `kFlukaMinE = kHPMaxE = 20 MeV`) and protonInelastic (FLUKA with no HP floor) on top of FTFP_BERT_HP. Capture, EM and the rest are stock (`src/PhysicsListFluka.cc` at `e2635a8`).
- Commit `e2635a8` introduced `G4FLUKA_PHYSLIST=interface_allhad`. It swaps inelastic for every hadron on the interface's reference list and keeps "EM/decay/elastic/ion/stopping physics stock FTFP_BERT_HP". It also made the binary print a notice when it runs stock FTFP_BERT_HP, so a missing `G4FLUKA_PHYSLIST` is no longer silent. None of this topic's results use `interface_allhad`.
- **FLUKA production tally (useful methods template for "same definition in both codes"):**
  - USDRAW routine `fluka_prodtally/build/prodtally.f`, hooked in `mgdraw.f`, card `USERDUMP 100 49 7 1`.
  - Counts neutron KE >= 20 MeV, inelastic (ICODE 101), target C, γ >= 0.1 MeV taken from GENSTK right after the interaction, no transport.
  - Charge/baryon balance checked against RESNUC residual + GENSTK + FHEAVY.
  - DEFAULTS PRECISIO; 20 jobs x 500k = 10M events per energy (`analysis_*MeV.txt` headers).
  - Mirrors the G4 `ProdGammaPerCollision` tally.
  - Known blind spot: only ICODE 101 gammas; sub-20 MeV neutrons (ICODE 300) are not tallied.
- **G4 instrumentation added in `e2635a8` (`SteppingAction`):** `PhotNeutronKESplitByEnergy`, `GammaProdByTarget`, `PhotByKEandZ`, `ProdGammaPerCollision`, `ProdInventory`, `ProdResidual`, `PhotOriginByEnergy`, `PhotOriginTail`.
- **Boundary photon flux:** 1/cosθ-weighted (tail handoff, "same `{rawCount, weightedFlux}` / 1-over-cosTheta weighting convention"). Spectra on 100 log bins over 1e-4–0.5 GeV, ratio 1.088904.
- **Data libraries:**
  - FLUKA PRECISIO uses pointwise JEFF-3.3 (kink note, Follow-up 2). In pointwise mode FLUKA generates gammas with its own de-excitation model, not the 42-group matrix.
  - Geant4 C-nat neutron data is G4NDL4.7.1 (kink note, as amended 2026-10-27).
- **NRESP71 switch:** `/process/had/particle_hp/use_NRESP71_model true` (off by default).
- **Statistics:**
  - G4 BPE runs: 500k events (original); 2M for the link/closure runs; 1M for the mult/all runs; 5M for 14/18 MeV and for the 200 MeV tail pass.
  - FLUKA 14/18 MeV runs: 10 x 500k.

## Caveats and unverified assumptions

- **Geant4 version not stated in the sources.** The manifest calls this work 11.2-era, and the paper uses 11.4.2. Later work, especially the BPE shared-excess study (manifest row 3, `phase0/BPE_SHARED_EXCESS.md`, campaign `v114m`), likely supersedes the quantitative interface/FLUKA photon numbers here. I recorded the sources as written and did not decide supersession beyond what `4e23685` wrote into the kink note.
- All interface results use the n/p-only `interface` mode. Pions, kaons and other hadrons go through native Geant4. At 200 and 500 MeV this can matter for the π⁰/EM-shower content (A1, C-15, D1).
- The FLUKA reference for the spectra is `imports/*_tab.lis` (kink note "Scope"; Follow-up 3 "imports FLUKA 200 MeV"). The residual-accounting reference column is `BdxIntegral_FLUKA_proThOff`. These are not the paper's cluster reference (`wave2 fluka_none`), and the sources do not explain `proThOff`.
- Many numbers (C-8 ratios, C-11 tables, C-12 closure, C-13, C-14, C-15) are printed by analysis scripts with no saved text output. The data directories exist, so they could be recomputed read-only, but I have not done so.
- Low counts: 200 MeV parent 20-150 MeV bins have 460-1450 collisions (Follow-up 4); the 500 MeV interface tally has 4777 carbon collisions with parent >= 20 MeV (Follow-up 5); the tail top sub-bins have N=1-54.
- The FLUKA tally counts only gammas emitted at the interaction. Interface vs FLUKA boundary-flux agreement "argues against a large miss, not tested directly" (energy-integral note).
- Which code is physically right is not established (energy-integral note; kink note). The 2026-10-27 amendment says the G4 default lines come from ignoring an ENDF break-up flag, which points to G4's default as wrong for these lines. That judgement comes from row 3's evidence, not from this work.

## Open questions

- **Possible conflict, D3 vs C-17.**
  - The tail handoff (undated, committed 2026-10-12) says the bulk BPE photon residual involves a π⁰ population, and that the excess is "57-65% explained by the nuclear de-excitation model".
  - The 2026-10-27 amendment attributes the integrated 1.2-1.4 ratio to carbon break-up de-excitation plus radioactive decay.
  - The 57-65% / 17-36% figures have no file in my sources. The "closed finding" they refer to is presumably documented elsewhere (`phase0/BPE_PHOTON_HANDOFF.md` is named in commit `4e23685`'s message, outside my range). A synthesis session should check whether this is a conflict for `_conflicts.md`.
- **A2: interface/FLUKA total photon energy at 200 MeV (1.27x).** The band decomposition can be recomputed read-only from `interfacediag/BPE105/PhotSpectrum_flukaInterface_BPE105_200MeV.csv`. It needs user approval, and is probably moot given later grids.
- **C-10: exact NRESP71 8-20 MeV values.** The pairs 2.49 / 1.62 → 1.07 / 0.81 should be located in row 3's outputs (`analyze_bpe_shared.py` per the `4e23685` message). `phase0/BPE_SHARED_EXCESS.md` gives only the range 1.1–2.5 → 0.8–1.07.
- **Deuteron mean KE: FLUKA 10.24 vs interface 30.43 MeV** at 200 MeV (`fluka_prodtally/analysis_200MeV.txt`). The source did not chase it. It is a direct FLUKA-standalone vs interface difference, so it is in scope if it propagates.
- **Possible π± swap in the FLUKA tally, noticed while reading `fluka_prodtally/analysis_500MeV.txt`.** The sources do not mention it. The species table gives FLUKA π⁻ 0.009 / π⁺ 0.087 against interface π⁻ 0.087 / π⁺ 0.010. This looks like a π⁺/π⁻ label swap in one of the two tallies. It does not affect the γ results, but a user should know before the tally is cited for pions.
- **E1 (interface returns ground-state residuals)** needs a code pointer into the interface source before it can be stated in the paper.
- **Is any of this needed for paper 1?** The interface-relevant content that survives is B1/B2 (FLUKA standalone = interface at production, carbon, ≥20 MeV) and the shoulder → NRESP71 story (C-8, C-10, C-11). The rest is native-only or superseded.
- **Non-source files that look relevant (not used as evidence):** `interfacediag/BPE105/photon_residual_accounting.csv` is named, but its generating analysis has more context in `analyze_residual_accounting.py`; `phase0/BPE_PHOTON_HANDOFF.md`; `phase0/PAPER_FRAMING.md` (its 12C-line attribution was corrected in `4e23685`). The `lowEneutron/err_*` directories and macros are not named in any source.

## Claim check
- C1: not-my-area — sources do not state versions; this work predates the 11.4.2 setup.
- C2: confirm (FLUKA half only) — kink note Follow-up 2: FLUKA "DEFAULTS PRECISIO / pointwise JEFF-3.3". The G4NDL basis is not addressed; the sources name G4NDL4.7.1 without its evaluation.
- C3: confirm — commit `e2635a8` message: `interface_allhad` swaps inelastic only and keeps "EM/decay/elastic/ion/stopping physics stock FTFP_BERT_HP". `src/PhysicsListFluka.cc` at `e2635a8` keeps NeutronHP below 20 MeV (`kHPMaxE`). The kink note says capture is untouched. The CHIPS >19.5 MeV detail is not addressed.
- C4: not-my-area
- C5: not-my-area
- C6: not-my-area
- C7: not-my-area
- C8: not-my-area — note: this work used `imports/*_tab.lis` FLUKA references (kink note "Scope"), consistent with those later being superseded.
- C9: not-my-area
- C10: not-my-area — the 11.2-era interfacediag spectra also stop at 0.5 GeV (1e-4–0.5 GeV grid), but these are not the paper's spectra.
- C11: not-my-area
- C12: not-my-area
- C13: not-my-area
- C14: not-my-area
- C15: confirm (mechanism) — `interfacediag/BPE105_PHOTSPECTRUM_10MEV_KINK.md` as amended in `4e23685` (2026-10-27): the integrated 1.2-1.4 interface/FLUKA ratio comes from carbon break-up de-excitation by γ (NRESP71 off) plus radioactive decay. The 11.2-era integrated ratios in `interfacediag/BPE105/photon_residual_accounting.csv` are 1.1679635077135295 / 1.363758223340408 / 1.2973361902743725 at 50/200/500 MeV (a different configuration and FLUKA column). The matched 0.97-1.01 values are not in my sources.
- C16: not-my-area
- C17: not-my-area
- C18: not-my-area
- C19: not-my-area
- C20: not-my-area
- C21: not-my-area
- C22: not-my-area
- C23: not-my-area
- C24: not-my-area
- C25: not-my-area
- C26: not-my-area
- C27: not-my-area
- C28: not-my-area
- C29: not-my-area
- C30: not-my-area
- C31: not-my-area
- C32: not-my-area
- C33: not-my-area
- C34: not-my-area
- C35: not-my-area
- C36: not-my-area
- C37: not-my-area — note: these sources contain extensive native-vs-FLUKA analysis (tagged [native-only] above). That is consistent with the scope rule postdating this work, not a contradiction.
- C38: not-my-area
