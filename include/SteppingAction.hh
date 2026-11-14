#pragma once
#include "G4UserSteppingAction.hh"
#include "G4ThreeVector.hh"
#include "globals.hh"
#include <vector>
#include <string>
#include <map>
#include <utility>
#include <array>

class DetectorConstruction;
class G4ParticleDefinition;
class G4Step;

// ─────────────────────────────────────────────────────────────────
// SteppingAction
//
// Scores particles crossing the SLAB→DSTRM boundary (z = 0 plane),
// replicating the FLUKA USRBDX cards:
//   BdxNeut  – neutrons,  0 → 500 MeV, 100 log-E bins
//   BdxProt  – protons,   0.1 keV → 500 MeV, 100 log-E bins
//   BdxPhot  – photons,   0.1 keV → 500 MeV, 100 log-E bins
//   BdxCHad  – charged hadrons (pions±, kaons±, etc.)
//   BdxElec  – e+/e-
//
// Also scores the double-differential neutron yield (USRYIELD):
//   YldNeut: d²N/dEdΩ, 18 polar-angle bins [0°,180°], kinetic energy
//            from 1e-9 GeV to 0.5 GeV.
//
// Diagnostic only (not a FLUKA analogue -- FLUKA's BdxPhot/BdxElec are
// angle-integrated and there is no YldPhot/YldElec card in the .inp):
//   CosThetaPhot/CosThetaElec: raw, UNWEIGHTED histogram of |dir.z()| per
//   crossing, log-spaced. Used to check whether the photon/electron
//   fluence excess seen after the 1/cosTheta weighting fix is a real
//   grazing-angle population or an artifact of the kMinCos floor.
//   (Conclusion of that check: grazing angle does NOT explain the photon
//   excess -- its ~11% weighted-flux share is flat across 50/200/500 MeV,
//   while the G4/FLUKA photon ratio is not. Electrons, by contrast, do
//   track angle and are considered explained by MCS broadening.)
//
//   PhotOrigin/PhotOriginDetail: breakdown of scored photons by IMMEDIATE
//   creator process (G4Track::GetCreatorProcess()) at the point each
//   photon is scored -- NOT full ancestry/lineage. Follow-up to the cosTheta
//   check above: tests whether a hadronic/decay-origin sub-population (in
//   particular sub-threshold pi0 -> Decay -> 2 gamma, since free N+N->N+N+pi
//   threshold is ~290 MeV lab KE but Fermi motion can push the effective
//   onset lower) grows disproportionately around 200 MeV, which would
//   explain the ratio's non-monotonic (2.77 / 3.93 / 3.12) shape. PhotOrigin
//   gives category totals (Primary/EM/Decay/Hadronic/Other); PhotOriginDetail
//   gives the same broken out by raw process name, sorted by weighted flux,
//   so the composition of each category (esp. "Other") stays visible instead
//   of being silently swallowed by an over-eager classifier.
//
//   PhotNeutronKESplit: follow-up to the FLUKA.CERN-interface hypothesis
//   test (G4/FLUKA photon ratio drops from ~2.7-3.9 to ~1.2-1.4 with the
//   interface swapped in for neutronInelastic, but doesn't reach 1.0). The
//   interface only replaces neutronInelastic for incident-neutron KE >=
//   20 MeV; below that floor, de-excitation gammas are still produced by
//   G4's native model even inside the interface physics list. This splits
//   PhotOrigin's "neutronInelastic" bucket by whether the parent neutron's
//   kinetic energy AT THE COLLISION that produced the photon was above or
//   below 20 MeV, to test whether that sub-20-MeV population's weighted-
//   flux share tracks the shape of the residual (post-interface) ratio.
//   The KE is captured at photon-creation time via a G4VUserTrackInformation
//   attached directly to each neutronInelastic-created gamma secondary (see
//   NeutronKEInfo in SteppingAction.cc) -- by the time the photon reaches
//   the scoring boundary it's no longer possible to ask "what was your
//   parent's kinetic energy when it created you" any other way. (A
//   trackID-keyed map was tried first and doesn't work: secondary track
//   IDs are not yet assigned at the point they're visible via
//   G4Step::GetSecondaryInCurrentStep() in the creating step -- they all
//   read back as 0 -- so trackID can't be used as a correlation key here.)
//
// All data are accumulated per run and written to plain-text CSV files
// for easy comparison with FLUKA.
// ─────────────────────────────────────────────────────────────────

class SteppingAction : public G4UserSteppingAction
{
public:
    SteppingAction(const DetectorConstruction* det);
    ~SteppingAction() override;

    void UserSteppingAction(const G4Step* step) override;

    // Called by RunAction
    void Reset();
    void Save(const std::string& tag);   // tag = run label, e.g. "W_500MeV"

#ifdef G4FLUKA_BOUNDARY_SD
    // Called by BoundarySD (Celeritas build) for each slab-exit crossing
    void ScoreExit(const G4ParticleDefinition* pdef, G4double ekin,
                   const G4ThreeVector& dir);
#endif

private:
    const DetectorConstruction* fDet;

    // Energy bin edges (log-spaced, built once)
    std::vector<double> fNeutBins;   // 101 edges, 1e-9 GeV → 0.5 GeV
    std::vector<double> fCharBins;   // 101 edges, 1e-4 GeV → 0.5 GeV
    std::vector<double> fAnglBins;   // 19 edges,  0° → 180°

    // Accumulators [iAngle][iEnergy]  – for YldNeut
    std::vector<std::vector<double>> fYldNeut;
    // G4FLUKA_YLDFWD="emin_GeV,emax_GeV" (R4 thin-W angular test, W_ELASTIC.md):
    // neutrons crossing slab -> downstream with emin <= KE < emax, unweighted
    // counts in 0.5 deg polar-angle bins 0-60 deg (= FLUKA USRYIELD YldNFwd).
    std::vector<double> fFwdBins;
    std::vector<double> fYldFwd;
    double fFwdEmin = -1., fFwdEmax = -1.;
    void FillFwd(double eGeV, double theta_deg)
    {
        if (fFwdEmin < 0. || eGeV < fFwdEmin || eGeV >= fFwdEmax) return;
        int ia = FindBin(fFwdBins, theta_deg);
        if (ia >= 0) fYldFwd[ia] += 1.;
    }
    // 1-D spectra [iEnergy]
    std::vector<double> fBdxNeut;
    std::vector<double> fBdxProt;
    std::vector<double> fBdxPhot;
    std::vector<double> fBdxCHad;
    std::vector<double> fBdxElec;
    // prompt-only copies (no ground-state radioactive-decay descendants;
    // TrackingAction.hh), written as Bdx<X>Prompt_*.csv
    std::vector<double> fBdxNeutP, fBdxProtP, fBdxPhotP, fBdxCHadP, fBdxElecP;

    // ── Diagnostic: raw crossing-angle histograms (grazing-angle excess
    // investigation) ─────────────────────────────────────────────────
    // Log-spaced bins in cosTheta = |dir.z()|, 1e-6 -> 1 (60 bins, so each
    // bin is exactly one decade/10 wide; bin edge at index 30 lands exactly
    // on kMinCos = 1e-3 from SteppingAction::UserSteppingAction).
    std::vector<double> fCosBins;
    std::vector<double> fCosPhot;
    std::vector<double> fCosElec;
    double fCosUnderflowPhot = 0.;   // cosTheta < fCosBins.front() (incl. exactly 0)
    double fCosUnderflowElec = 0.;

    // ── Diagnostic: photon creator-process origin breakdown (sub-threshold
    // pi0 investigation) ─────────────────────────────────────────────
    // Keyed by G4Track::GetCreatorProcess()->GetProcessName() ("<primary>"
    // sentinel if the photon has no creator process, i.e. is itself the
    // primary particle -- not expected for a p/n beam, kept for sanity).
    // Value: {rawCount, weightedFlux} using the same 1/cosTheta weight as
    // BdxPhot, accumulated only for photons that pass the BdxPhot energy-bin
    // cut (ib >= 0), so totals here match CosThetaPhot's total_crossings.
    std::map<G4String, std::pair<double,double>> fPhotOrigin;

    // ── Diagnostic: sub-20 MeV cascade fraction for neutronInelastic photons
    // (FLUKA.CERN-interface residual-ratio follow-up) ──────────────────
    // Populated in two passes within UserSteppingAction:
    //  1. Unconditionally, on EVERY step (not gated behind the boundary-
    //     crossing check below -- the inelastic collision itself happens
    //     wherever in the geometry, essentially never exactly at the
    //     SLAB->DSTRM plane): if the stepping track is a neutron and the
    //     step's process is "neutronInelastic", attach a NeutronKEInfo
    //     (the neutron's PreStepPoint kinetic energy, i.e. its KE going
    //     INTO the collision) to each gamma secondary produced in that
    //     same step, via G4Track::SetUserInformation() (G4's hadronic
    //     models return the full final state -- cascade + evaporation +
    //     deexcitation gammas -- as secondaries of the ONE step where the
    //     process fires, so this reliably catches them).
    //  2. At photon boundary-crossing scoring (same place PhotOrigin is
    //     filled): for photons whose creator process is exactly
    //     "neutronInelastic", read back that track's NeutronKEInfo (if
    //     any) to classify Below20MeV/Above20MeV into
    //     fPhotNeutronKESplit.
    // No per-event bookkeeping needed -- the info is owned by the G4Track
    // object itself (deleted by the G4 kernel when the track is), not by
    // any state here.

    // {rawCount, weightedFlux} (same 1/cosTheta weight as BdxPhot/
    // fPhotOrigin), keyed by "Below20MeV"/"Above20MeV"/"Unknown". "Unknown"
    // covers a neutronInelastic-tagged photon whose creating step wasn't
    // captured by pass 1 above (not expected -- see WriteNeutronKESplitCSV
    // note if it turns out non-negligible).
    std::map<G4String, std::pair<double,double>> fPhotNeutronKESplit;

    // Same classification as fPhotNeutronKESplit, but ALSO binned by the
    // photon's own energy (fCharBins, same 100 bins as fBdxPhot) instead of
    // collapsed to a single energy-integrated total -- follow-up to test
    // whether the Below20MeV (parent-neutron-KE) population's photon-energy
    // SHAPE, not just its integrated share, concentrates in a particular
    // band (see BPE105_PHOTSPECTRUM_10MEV_KINK.md: the interface curve
    // shows a localized excess over FLUKA-standalone at ~10-20 MeV that
    // isn't explained by its usual bulk normalization offset, and this
    // sub-20-MeV-neutron-KE population -- native G4 de-excitation physics,
    // shared identically by native and interface builds -- is the leading
    // candidate). Outer index: 0=Below20MeV, 1=Above20MeV, 2=Unknown
    // (kNeutronKECategories order). Inner index: fCharBins bin.
    // Production-side (NOT boundary-gated) gamma yield by creator process and
    // TARGET nucleus Z, for gammas >= 5 MeV at creation, binned in creation
    // energy (fCharBins). Key "<process>_Z<n>", raw counts. Identifies which
    // nuclide/channel makes the 10-16 MeV sub-20 MeV-neutron gammas (see
    // BPE105_PHOTSPECTRUM_10MEV_KINK.md follow-up).
    std::map<std::string, std::vector<double>> fGammaProdByTarget;
    void WriteGammaProdByTargetCSV(const std::string& fname) const;
    std::map<std::string, std::vector<double>> fPhotByKEandZ;   // weighted flux per fCharBins bin
    void WritePhotByKEandZCSV(const std::string& fname) const;
    std::map<std::string, std::vector<double>> fProdGammaSpec;   // per Z_pKE key, gamma counts per fCharBins bin
    std::map<std::string, double> fProdCollisions;
    void WriteProdGammaPerCollisionCSV(const std::string& fname) const;
    std::map<std::string, std::map<std::string, std::pair<double,double>>> fProdInventory;  // key -> species -> {count, sumKE_MeV}
    std::map<std::string, std::vector<double>> fProdResidual;   // "Z<n>_<resid>" -> {collisions, g0.1-0.5, g0.5-4, g>=4}
    std::map<std::string, std::vector<double>> fPhotOriginByEnergy;   // creator process -> weighted flux per fCharBins bin
    void WriteInventoryCSVs(const std::string& tag) const;
    std::vector<double> fBdxPhotW2, fBdxPhotN;                                 // sum w^2 and raw count per BdxPhot bin
    std::map<std::string, std::vector<double>> fPhotByKEandZW2, fPhotOriginByEnergyW2;
    std::map<std::string, std::vector<double>> fGammaProdFine;                 // key -> 400 x 0.05 MeV bins
    std::map<std::string, std::vector<double>> fPhotVertexByEnergy;            // boundary photons, src -> 400 vertex x 100 BdxPhot bins
    // <process>_Z<n> -> {interactions, with gamma, gammas, E_gamma, E_e+-, E_ion KE,
    // E_ion excitation, E_n in, E_n out, E_other} for neutronInelastic/nCapture < 20 MeV
    std::map<std::string, std::array<double, 10>> fLowEBudget;
    std::map<std::string, std::vector<double>> fLowEMissing;   // per-interaction missing energy, 1 keV bins
    void WriteStatCSVs(const std::string& tag) const;

    std::vector<std::vector<double>> fPhotNeutronKESplitByEnergyCount;
    std::vector<std::vector<double>> fPhotNeutronKESplitByEnergyWeight;

    // ── Diagnostic: vertex-vs-boundary proton spectrum + pion-yield-per-
    // collision (500 MeV BdxProt undershoot follow-up) ──────────────────
    // Both blocks fill unconditionally, on EVERY step whose track is a
    // proton or neutron and whose PostStepPoint process is exactly
    // "protonInelastic" or "neutronInelastic" -- the two processes the
    // FLUKA.CERN interface replaces (see PhysicsListFluka.cc). No deferred
    // cross-step lookup needed here (unlike NeutronKEInfo above): every
    // quantity below is read directly off the SAME step that produces it,
    // at G4Step::GetSecondaryInCurrentStep() time.
    //
    // Distinguishes two competing explanations for the ~29-31% BdxProt
    // undershoot seen in both G4 builds at 500 MeV (not present at 200
    // MeV, where BdxProt matches FLUKA closely):
    //   - production/nuclear-model effect (leading hypothesis: PEANUT vs.
    //     Bertini branch differently into pion-producing channels once the
    //     free-nucleon pion threshold, ~290 MeV, opens up, depleting the
    //     leading-proton population at the vertex) -- diagnosed by
    //     fVertexProt / fVertexProtByProcess / fVertexProtByModel below.
    //   - downstream transport/coupling effect -- diagnosed by comparing
    //     fVertexProt's spectral shape against fBdxProtRaw's (both raw,
    //     unweighted per-primary counts, so directly comparable; fBdxProt
    //     itself stays 1/cosTheta-weighted for the FLUKA comparison and is
    //     untouched by this diagnostic).

    // Vertex (production) proton spectrum: KE-AT-CREATION of every proton
    // secondary from a protonInelastic/neutronInelastic step, anywhere in
    // the geometry (NOT gated to the SLABREG->DSTREG boundary) -- i.e.
    // "before further transport". Same fCharBins edges as BdxProt for
    // direct comparability, but this is a raw per-primary production
    // count (dN/dE), not an area/angle-weighted boundary flux -- do not
    // compare its absolute normalization to BdxProt's directly, only
    // shape/ratios (native vs. interface) and, via fBdxProtRaw, survival
    // fraction into the boundary tally.
    std::vector<double> fVertexProt;

    // Same protons as fVertexProt, split by the process that produced
    // them ("protonInelastic" vs "neutronInelastic") -- {rawCount} only,
    // no weight (this is a production count, not a flux).
    std::map<std::string, double> fVertexProtByProcess;

    // Same protons as fVertexProt, classified by whether the PARENT
    // nucleon's KE at the collision that produced them was handled by the
    // FLUKA interface or by native G4 -- i.e. whether that specific
    // vertex-proton-producing collision was actually interface-covered.
    // protonInelastic collisions are ALWAYS FLUKA-handled in the interface
    // build (no HP fallback model is registered for protonInelastic at
    // all -- see PhysicsListFluka::ReplaceInelasticWithFLUKA's
    // hpCutoverBelow20MeV=false branch for protons -- so every
    // protonInelastic-produced vertex proton lands in "FLUKA"
    // unconditionally); neutronInelastic collisions split on the standard
    // 20 MeV interface floor, same convention as fPhotNeutronKESplit
    // above. Native (non-interface) build: every entry lands in
    // "NativeG4" regardless of process/energy (there is no FLUKA model to
    // fall into at all in that build) -- included for symmetry/sanity,
    // not expected to vary.
    std::map<std::string, double> fVertexProtByModel;

    // Companion, UNWEIGHTED (no 1/cosTheta) raw-count version of the
    // SLABREG->DSTREG boundary proton crossing tally, same gate and same
    // fCharBins edges as fBdxProt -- exists purely so it can be compared
    // apples-to-apples (raw per-primary dN/dE, same convention) against
    // fVertexProt without the flux-estimator weighting complicating the
    // production-vs-transport shape comparison. fBdxProt itself is
    // unchanged and remains the FLUKA-comparable quantity.
    std::vector<double> fBdxProtRaw;

    // Pion-yield-per-inelastic-collision: every protonInelastic/
    // neutronInelastic step counts as one "collision" (regardless of
    // what it produces), tallied by process name; every pi+/pi-/pi0
    // secondary produced in that same step is tallied alongside it.
    // pions-per-collision = fPionYieldCharged[...]+fPionYieldNeutral[...])
    // / fInelasticCollisionCount[...] -- a rough mean multiplicity, not
    // exact per-event bookkeeping. Each map is further split
    // Above290MeV/Below290MeV (approx. free-nucleon N+N->N+N+pi threshold,
    // same PARENT-KE-at-collision convention as fVertexProtByModel) via a
    // combined key "<processName>_<Above290MeV|Below290MeV>", since most
    // of a cascade's collisions are far below threshold and would dilute
    // an all-energy multiplicity into something that just tracks the
    // above/below-threshold collision fraction rather than model
    // branching. Also keeps an "<processName>_All" key with no energy
    // split, as a sanity-check baseline.
    std::map<std::string, double> fInelasticCollisionCount;
    std::map<std::string, double> fPionYieldCharged;   // pi+ and pi- combined
    std::map<std::string, double> fPionYieldNeutral;   // pi0

    // Neutron yield per hadronic-inelastic collision (Handoff 4, offset
    // investigation at 200/500 MeV). Key = "<creatorProcessName>|<parentKE band>",
    // value = {collisions, neutron secondaries, sum of their KE [MeV]}. Every step
    // whose post-step process name contains "Inelastic" is one collision; only
    // neutron secondaries are counted (no gammas/charged). Independent of, and
    // added next to, the pion-yield block above -- that one is untouched.
    std::map<std::string, std::array<double,3>> fNeutronYield;

    // Neutron elastic collisions per parent-KE band (Handoff 4): key = band label,
    // value = {collisions, sum KE_in [MeV], sum KE_out [MeV]}; neutron projectiles
    // with pre-step KE >= 20 MeV, any process whose name contains "Elastic".
    std::map<std::string, std::array<double,3>> fNeutronElastic;

    // ── Diagnostic: tungsten capture-gamma multiplicity/energy-per-capture
    // reconstruction (Handoff 1 -- 3-6 MeV hard-tail G4/FLUKA undershoot
    // follow-up) ─────────────────────────────────────────────────────
    // Tests whether G4's per-capture gamma-cascade energetics differ from
    // FLUKA's, from the same JEFF-3.3 data (library confound already ruled
    // out -- see W50_LIBRARY_CONFOUND_CHECK.md). Two pieces, combined at
    // analysis time into mean_gammas_per_capture and mean_energy_per_capture:
    //  - fCaptureReactionCount: number of nCapture reactions, counted
    //    production-side (unconditional, not gated to the SLABREG->DSTREG
    //    boundary -- same idiom as fInelasticCollisionCount above; a
    //    capture can happen anywhere in the 50cm slab).
    //  - fCaptureGammaEnergyAtBoundary: sum of KE (GeV, raw/unweighted --
    //    NOT the 1/cosTheta flux weight used by fBdxPhot/fPhotOrigin) of
    //    every SLABREG->DSTREG-crossing photon whose immediate creator
    //    process is "nCapture". This is the FLUKA-comparable quantity:
    //    FLUKA's own USRBDX tally likewise only sees what crosses the
    //    boundary, so both sides report "escaped capture-gamma energy",
    //    not raw production energy (self-absorption in 50cm W is
    //    substantial and affects both codes' boundary tally alike).
    //    Paired with fPhotOrigin["nCapture"].first (already-tracked raw
    //    boundary photon count) for the gammas-per-capture numerator.
    G4double fCaptureReactionCount = 0.;
    // Production-side capture energetics (Phase 1): summed over captures.
    static constexpr int kCapEBins = 120;   // 0.1 MeV bins, 0-12 MeV
    double fCaptureProdGammaE = 0.;          // MeV, gamma KE at creation
    double fCaptureProdGammaN = 0.;          // gamma count
    double fCaptureProdOtherE = 0.;          // MeV, non-gamma secondaries (e-, recoil ion)
    std::array<double, kCapEBins> fCaptureProdGammaEHist{};
    // individual capture-gamma energies, 100 log bins 1 keV - 20 MeV (same
    // binning as fluka_prodtally/build_cap/captally.f)
    static constexpr int kGamBins = 100;
    static constexpr double kGamLo = 1.0e-3, kGamHi = 20.;   // MeV
    std::array<double, kGamBins> fCaptureGammaSpec{};
    // compound-nucleus A -> {captures, gamma MeV, gamma count}
    std::map<int, std::array<double, 3>> fCaptureByA;
    G4double fCaptureGammaEnergyAtBoundary = 0.;

    // ── Diagnostic: tail-only creator-process breakdown (Handoff 2 --
    // BPE >200 MeV photon tail follow-up) ────────────────────────────
    // The bulk photon residual (fPhotOrigin above) is already characterized
    // and closed; this targets a separate, suspected-distinct feature near
    // the beam-energy edge of the BPE105 photon spectrum at 500 MeV (and
    // possibly 200 MeV) -- a shoulder with a visibly noisy G4/FLUKA ratio,
    // which may be a different, lower-statistics phenomenon layered on top
    // of the closed residual rather than the same mechanism.
    //
    // "Tail" = top decade of photon energy relative to THIS run's beam
    // energy, i.e. [beamEnergy/10, beamEnergy]. Built in Reset() (beam
    // energy is already set on the primary generator by the time
    // RunAction::BeginOfRunAction calls Reset(), since /beam/energy runs
    // before /run/beamOn in the .mac) as fTailBinEdges: 5 log-spaced
    // sub-bins spanning the decade, coarser than fCharBins's ~27 bins/decade
    // so each sub-bin collects more statistics.
    //
    // Filled at the same point as fPhotOrigin (BdxPhot energy-cut boundary
    // crossing), same {rawCount, weightedFlux} convention, but keyed by the
    // RAW creator-process name per tail sub-bin (not the coarse category --
    // the point here is exactly which process dominates each part of the
    // tail, e.g. "neutronInelastic" (quasi-elastic/direct nuclear) vs.
    // "Decay" (pion-decay photons) vs. "eBrem" (bremsstrahlung)).
    // ── Photonuclear source term (phase0/PHOTONUCLEAR_HANDOFF.md) ──────
    // Matched to fluka_reference/user/photonuc/pntally.f (same binning, same
    // CSV layout), counted at the vertex, not boundary-gated. A vertex is a
    // step whose process is photonNuclear / electronNuclear / positronNuclear
    // (unwrapped from G4GammaGeneralProcess if that is active); FLUKA's
    // equivalent is USDRAW ICODE 101 with JTRACK 7 / 3 / 4. Projectile
    // class kPN*: 0 gamma, 1 e-, 2 e+; projectile KE band: 0 <25 MeV (GDR),
    // 1 25-150 MeV (quasi-deuteron), 2 >=150 MeV (Delta and above).
    static constexpr int kPNClasses = 3, kPNBands = 3, kPNMult = 31;
    std::vector<double> fPNEBins;     // projectile KE, 40 log bins 1 MeV - 10 GeV
    std::vector<double> fPNNBins;     // vertex neutron KE, 70 log bins 1 keV - 10 GeV
    std::vector<double> fLeakBins;    // leaking neutron KE, 130 log bins 1e-14 - 10 GeV
    // [class][Ebin] -> {interactions, neutrons, neutron KE [MeV], protons, charged pions}
    std::vector<std::vector<std::array<double,5>>> fPNVertex;
    std::vector<std::vector<std::vector<double>>> fPNMultHist;   // [class][band][n, last = overflow]
    std::vector<std::vector<std::vector<double>>> fPNNeutSpec;   // [class][band][fPNNBins bin]
    std::map<std::pair<int,int>, std::array<double,2>> fPNTarget;  // (class, Z) -> {interactions, neutrons}
    std::vector<std::vector<double>> fLeakNeut;   // [0 upstream, 1 downstream, 2 lateral][fLeakBins bin]
    // gamma/e-/e+ track length in the slab [cm], binned in pre-step KE
    // (fPNEBins): interactions / (n_atoms * length) per bin is the
    // photonuclear cross section each code effectively used.
    std::vector<std::vector<double>> fPNTrackLen;
    void WritePhotoNuclearCSVs(const std::string& tag) const;

    G4double fBeamEnergyGeV = 0.;
    std::vector<double> fTailBinEdges;
    std::vector<std::map<G4String, std::pair<double,double>>> fPhotOriginTail;

    // Helpers
    int  FindBin(const std::vector<double>& edges, double val) const;
    void WriteCSV(const std::string& filename,
                  const std::vector<double>& edges,
                  const std::vector<double>& counts,
                  double norm,
                  const std::string& columnLabel = "dPhi_dE_per_primary_per_cm2_per_GeV") const;
    void Write2DCSV(const std::string& filename,
                    const std::vector<double>& eEdges,
                    const std::vector<double>& aEdges,
                    const std::vector<std::vector<double>>& counts,
                    double norm) const;
    void WriteCosCSV(const std::string& filename,
                      const std::vector<double>& edges,
                      const std::vector<double>& counts,
                      double underflow) const;
    static std::string ClassifyCreatorProcess(const G4String& procName);
    void WritePhotOriginCSV(const std::string& fnameSummary,
                             const std::string& fnameDetail) const;
    void WriteNeutronKESplitCSV(const std::string& fname) const;
    void WriteNeutronKESplitByEnergyCSV(const std::string& fname) const;
    void WriteVertexProtSummaryCSV(const std::string& fname) const;
    void WritePionYieldCSV(const std::string& fname) const;
    void WriteNeutronYieldCSV(const std::string& fname) const;
    void WriteNeutronElasticCSV(const std::string& fname) const;
    void WriteCaptureGammaEnergeticsCSV(const std::string& fname) const;
    void WriteTailOriginCSV(const std::string& fname) const;

    G4double fSlabExitZ = 0.;   // z position of slab downstream face (cm)
    G4int    fNevents   = 0;
};
