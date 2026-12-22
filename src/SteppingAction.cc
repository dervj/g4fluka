#include "SteppingAction.hh"
#include "RunTagUtil.hh"
#include "TimingBreakdown.hh"
#include "KillBelow.hh"
#include "TrackingAction.hh"
#include "DetectorConstruction.hh"
#include "PrimaryGeneratorAction.hh"

#include "G4Step.hh"
#include "G4Track.hh"
#include "G4VPhysicalVolume.hh"
#include "G4LogicalVolume.hh"
#include "G4ParticleDefinition.hh"
#include "G4Neutron.hh"
#include "G4Proton.hh"
#include "G4Gamma.hh"
#include "G4Electron.hh"
#include "G4Positron.hh"
#include "G4PionPlus.hh"
#include "G4PionMinus.hh"
#include "G4PionZero.hh"
#include "G4KaonPlus.hh"
#include "G4KaonMinus.hh"
#include "G4SystemOfUnits.hh"
#include "G4RunManager.hh"
#include "G4Run.hh"
#include "G4VProcess.hh"
#include "G4VUserTrackInformation.hh"
#include "G4HadronicProcess.hh"
#include "G4Nucleus.hh"
#include "G4Ions.hh"
#include "G4GammaGeneralProcess.hh"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <algorithm>
#include <sstream>
#include <set>
#include <map>
#include <utility>
#include <memory>

// ─── Sub-20 MeV cascade fraction diagnostic: G4VUserTrackInformation
// attached to a neutronInelastic-created gamma secondary at creation time,
// carrying the parent neutron's kinetic energy at that collision. Owned
// and deleted by the G4 kernel when the track it's attached to is deleted
// (standard G4VUserTrackInformation lifetime) -- see SteppingAction.hh
// header note for why this is needed instead of a simpler trackID-keyed
// map (secondary track IDs aren't assigned yet at creation time).
namespace {
class NeutronKEInfo : public G4VUserTrackInformation {
public:
    NeutronKEInfo(G4double neutronKE, G4int targetZ) : fNeutronKE(neutronKE), fTargetZ(targetZ) {}
    G4double GetNeutronKE() const { return fNeutronKE; }
    G4int GetTargetZ() const { return fTargetZ; }
private:
    G4double fNeutronKE;
    G4int fTargetZ;
};
}

// Shared category order for fPhotNeutronKESplitByEnergy{Count,Weight}'s
// outer index -- used both where it's filled (UserSteppingAction) and where
// it's written (WriteNeutronKESplitByEnergyCSV).
static const std::vector<std::string> kNeutronKECategories =
    { "Below20MeV", "Above20MeV", "Unknown" };

// ─── Helper: log-spaced bin edges ────────────────────────────────
static std::vector<double> LogEdges(double emin_GeV, double emax_GeV, int nbins)
{
    std::vector<double> v(nbins+1);
    double step = std::log10(emax_GeV/emin_GeV)/nbins;
    for(int i=0;i<=nbins;++i)
        v[i] = emin_GeV * std::pow(10., i*step);
    return v;
}

// ─── Helper: linear bin edges ────────────────────────────────────
static std::vector<double> LinEdges(double lo, double hi, int nbins)
{
    std::vector<double> v(nbins+1);
    double step = (hi-lo)/nbins;
    for(int i=0;i<=nbins;++i) v[i]=lo+i*step;
    return v;
}

// ─────────────────────────────────────────────────────────────────
SteppingAction::SteppingAction(const DetectorConstruction* det)
    : fDet(det)
{
    // FLUKA USRBDX BdxNeut: Emin=1e-9 GeV, Emax=0.5 GeV, 100 log-bins
    fNeutBins = LogEdges(1.e-9, 0.5, 100);
    // FLUKA USRBDX BdxProt/Phot/CHad/Elec: Emin=1e-4 GeV, Emax=0.5 GeV, 100 log-bins
    fCharBins = LogEdges(1.e-4, 0.5, 100);
    // FLUKA USRYIELD YldNeut: 18 angle bins [0,180] degrees, linear
    fAnglBins = LinEdges(0., 180., 18);
    fFwdBins = LinEdges(0., 60., 120);
    if (const char* w = std::getenv("G4FLUKA_YLDFWD")) {
        if (std::sscanf(w, "%lf,%lf", &fFwdEmin, &fFwdEmax) != 2 || fFwdEmin <= 0. || fFwdEmax <= fFwdEmin)
            G4Exception("SteppingAction", "BadYLDFWD", FatalException, "G4FLUKA_YLDFWD must be 'emin,emax' in GeV");
        G4cout << "SteppingAction: YldNFwd neutron window [" << fFwdEmin << "," << fFwdEmax
               << ") GeV, 120 x 0.5 deg bins 0-60 deg" << G4endl;
    }
    // Diagnostic: raw cosTheta histogram, log-spaced 1e-6 -> 1 (60 bins).
    fCosBins = LogEdges(1.e-6, 1.0, 60);
    // Photonuclear source term (same edges as pntally.f)
    fPNEBins  = LogEdges(1.e-3, 10., 40);
    fPNNBins  = LogEdges(1.e-6, 10., 70);
    fLeakBins = LogEdges(1.e-14, 10., 130);

    Reset();
}

SteppingAction::~SteppingAction() {}

void SteppingAction::Reset()
{
    fBdxNeut.assign(100, 0.);
    fBdxProt.assign(100, 0.);
    fBdxPhot.assign(100, 0.);
    fBdxPhotW2.assign(100, 0.);
    fBdxPhotN.assign(100, 0.);
    fBdxCHad.assign(100, 0.);
    fBdxElec.assign(100, 0.);
    for (auto* v : {&fBdxNeutP, &fBdxProtP, &fBdxPhotP, &fBdxCHadP, &fBdxElecP}) v->assign(100, 0.);

    fYldNeut.assign(18, std::vector<double>(100, 0.));
    fYldFwd.assign(120, 0.);
    // (for yield: 18 angle bins × 100 energy bins matching BdxNeut range)

    fCosPhot.assign(60, 0.);
    fCosElec.assign(60, 0.);
    fCosUnderflowPhot = 0.;
    fCosUnderflowElec = 0.;

    fPhotOrigin.clear();

    fPhotNeutronKESplit.clear();
    fGammaProdByTarget.clear();
    fPhotByKEandZ.clear();
    fPhotByKEandZW2.clear();
    fPhotOriginByEnergyW2.clear();
    fGammaProdFine.clear();
    fPhotVertexByEnergy.clear();
    fLowEBudget.clear();
    fLowEMissing.clear();
    fProdGammaSpec.clear();
    fProdCollisions.clear();
    fProdInventory.clear();
    fProdResidual.clear();
    fPhotOriginByEnergy.clear();
    fPhotNeutronKESplitByEnergyCount.assign(3, std::vector<double>(100, 0.));
    fPhotNeutronKESplitByEnergyWeight.assign(3, std::vector<double>(100, 0.));

    fVertexProt.assign(100, 0.);
    fVertexProtByProcess.clear();
    fVertexProtByModel.clear();
    fBdxProtRaw.assign(100, 0.);
    fInelasticCollisionCount.clear();
    fPionYieldCharged.clear();
    fPionYieldNeutral.clear();
    fNeutronYield.clear();
    fNeutronElastic.clear();

    fCaptureReactionCount = 0.;
    fCaptureProdGammaE = fCaptureProdGammaN = fCaptureProdOtherE = 0.;
    fCaptureProdGammaEHist.fill(0.);
    fCaptureGammaSpec.fill(0.);
    fCaptureByA.clear();
    fCaptureGammaEnergyAtBoundary = 0.;

    // Tail-only creator-process breakdown (Handoff 2): beam energy is
    // already set on the primary generator by the time RunAction fires
    // BeginOfRunAction -> Reset() for this run (see SteppingAction.hh
    // header note). Falls back to fCharBins' own max (0.5 GeV) if for some
    // reason the generator isn't available yet, so FindBin below never
    // sees a malformed (non-monotonic) edge vector.
    {
        auto* gen = dynamic_cast<const PrimaryGeneratorAction*>(
            G4RunManager::GetRunManager()->GetUserPrimaryGeneratorAction());
        fBeamEnergyGeV = gen ? gen->GetBeamEnergy()/GeV : 0.5;
        double tailLo = std::max(fBeamEnergyGeV/10., fCharBins.front());
        double tailHi = std::min(fBeamEnergyGeV,      fCharBins.back());
        if (tailHi <= tailLo) tailHi = fCharBins.back();   // degenerate guard
        fTailBinEdges = LogEdges(tailLo, tailHi, 5);
    }
    fPhotOriginTail.assign(5, std::map<G4String, std::pair<double,double>>());

    fPNVertex.assign(kPNClasses, std::vector<std::array<double,5>>(40, {0.,0.,0.,0.,0.}));
    fPNMultHist.assign(kPNClasses, std::vector<std::vector<double>>(kPNBands, std::vector<double>(kPNMult, 0.)));
    fPNNeutSpec.assign(kPNClasses, std::vector<std::vector<double>>(kPNBands, std::vector<double>(70, 0.)));
    fPNTarget.clear();
    fLeakNeut.assign(3, std::vector<double>(130, 0.));
    fPNTrackLen.assign(kPNClasses, std::vector<double>(40, 0.));

    fNevents = 0;
}

// ─────────────────────────────────────────────────────────────────
int SteppingAction::FindBin(const std::vector<double>& edges, double val) const
{
    if (val < edges.front() || val >= edges.back()) return -1;
    auto it = std::upper_bound(edges.begin(), edges.end(), val);
    return (int)(it - edges.begin()) - 1;
}

// ─────────────────────────────────────────────────────────────────
void SteppingAction::UserSteppingAction(const G4Step* step)
{
    // CPU-timing benchmark: per-step wall-clock attribution by particle
    // type (runtime opt-in, G4FLUKA_TIMEBREAKDOWN=1) -- see TimingBreakdown.hh.
    if (TimingBreakdown::Enabled()) TimingBreakdown::Instance().Step(step);

    // FLUKA-like photon transport cut (timing diagnostic, runtime opt-in):
    // G4FLUKA_GAMMACUT_KEV=<E> kills photons once they are below E (FLUKA BIB
    // production: EMFCUT 100 keV). Geant4 has no macro for a photon tracking
    // cut; e+- use /process/em/lowestElectronEnergy. The killed photon's
    // energy is not added to Edep, so use for timing only.
    static const G4double kGammaCut = [] {
        const char* e = std::getenv("G4FLUKA_GAMMACUT_KEV");
        return e ? std::atof(e) * keV : 0.;
    }();
    if (kGammaCut > 0.) {
        G4Track* gt = step->GetTrack();
        if (gt->GetDefinition() == G4Gamma::Definition() && gt->GetTrackStatus() == fAlive
            && gt->GetKineticEnergy() < kGammaCut)
            gt->SetTrackStatus(fStopAndKill);
    }
    // Router-mimic timing diagnostic (KillBelow.hh): kill after the step that
    // takes a gamma/e-/e+ below its threshold.
    if (KillBelow::Get().on && step->GetTrack()->GetTrackStatus() == fAlive && KillBelow::Below(step->GetTrack()))
        step->GetTrack()->SetTrackStatus(fStopAndKill);

#ifndef G4FLUKA_LEAN
    // ── Sub-20 MeV cascade fraction diagnostic (pass 1/2): tag
    // neutronInelastic-created photon secondaries with the parent
    // neutron's KE at the collision. Deliberately NOT gated behind the
    // boundary-crossing check below -- the inelastic collision happens
    // wherever in the geometry, essentially never exactly at the
    // SLAB->DSTRM plane. See SteppingAction.hh header note.
    //
    // NB: secondary track IDs are NOT yet assigned at this point (they all
    // read back as 0 via G4Step::GetSecondaryInCurrentStep() here) -- that
    // happens later, when G4TrackingManager pops each one off the stack to
    // start tracking it. So the parent-KE tag is attached directly to the
    // G4Track object itself (SetUserInformation, callable through the
    // const G4Track* this API hands back -- it's a const method, the
    // pointed-to fpUserInformation member is mutable) rather than recorded
    // in a trackID-keyed map.
    {
        const G4Track* stepTrack = step->GetTrack();
        if (stepTrack->GetParticleDefinition() == G4Neutron::Definition()) {
            const G4VProcess* stepProc = step->GetPostStepPoint()->GetProcessDefinedStep();
            if (stepProc && stepProc->GetProcessName() == "neutronInelastic") {
                G4double neutronKE = step->GetPreStepPoint()->GetKineticEnergy();
                const auto* hpProc = dynamic_cast<const G4HadronicProcess*>(stepProc);
                const G4Nucleus* tgtNuc = hpProc ? hpProc->GetTargetNucleus() : nullptr;
                G4int tgtZ = tgtNuc ? tgtNuc->GetZ_asInt() : -1;
                const std::vector<const G4Track*>* secondaries =
                    step->GetSecondaryInCurrentStep();
                if (secondaries) {
                    for (const G4Track* sec : *secondaries) {
                        if (sec->GetParticleDefinition() == G4Gamma::Definition()) {
                            sec->SetUserInformation(new NeutronKEInfo(neutronKE, tgtZ));
                        }
                    }
                }
            }
        }
    }

    // ── Low-energy neutron interaction energy budget (W 1 MeV energy-deposit
    // check, W_DECAY_EDEP.md): per neutronInelastic / nCapture step below
    // 20 MeV, by target Z, where the energy goes -- gammas, e+-, recoil KE,
    // excitation left in the residual nucleus (de-excited later by
    // RadioactiveDecay), outgoing neutrons. Compare with captally2.f.
    {
        const G4Track* t = step->GetTrack();
        const G4VProcess* pr = step->GetPostStepPoint()->GetProcessDefinedStep();
        const G4double ein = step->GetPreStepPoint()->GetKineticEnergy();
        if (t->GetParticleDefinition() == G4Neutron::Definition() && pr && ein < 20.*MeV
            && (pr->GetProcessName() == "neutronInelastic" || pr->GetProcessName() == "nCapture")) {
            const auto* hp = dynamic_cast<const G4HadronicProcess*>(pr);
            const G4Nucleus* tgt = hp ? hp->GetTargetNucleus() : nullptr;
            auto& b = fLowEBudget[pr->GetProcessName() + "_Z" + (tgt ? std::to_string(tgt->GetZ_asInt()) : std::string("?"))];
            int ng = 0;
            b[0] += 1.; b[7] += ein/MeV;
            if (t->GetTrackStatus() == fAlive) b[8] += step->GetPostStepPoint()->GetKineticEnergy()/MeV;
            for (const G4Track* sec : *step->GetSecondaryInCurrentStep()) {
                const G4ParticleDefinition* d = sec->GetParticleDefinition();
                const double ke = sec->GetKineticEnergy()/MeV;
                if (d == G4Gamma::Definition()) { ++ng; b[3] += ke; }
                else if (d == G4Electron::Definition() || d == G4Positron::Definition()) b[4] += ke;
                else if (d == G4Neutron::Definition()) b[8] += ke;
                else if (const auto* ion = dynamic_cast<const G4Ions*>(d)) {
                    b[5] += ke; b[6] += ion->GetExcitationEnergy()/MeV;
                } else b[9] += ke;
            }
            b[2] += ng;
            if (ng > 0) b[1] += 1.;
            // per-interaction energy not carried by any secondary, 1 keV bins
            double out = (t->GetTrackStatus() == fAlive) ? step->GetPostStepPoint()->GetKineticEnergy()/MeV : 0.;
            for (const G4Track* sec : *step->GetSecondaryInCurrentStep()) {
                out += sec->GetKineticEnergy()/MeV;
                if (const auto* ion = dynamic_cast<const G4Ions*>(sec->GetParticleDefinition()))
                    out += ion->GetExcitationEnergy()/MeV;
            }
            auto& h = fLowEMissing[pr->GetProcessName()];
            if (h.empty()) h.assign(201, 0.);
            h[std::clamp(static_cast<int>((ein/MeV - out) * 1000.), 0, 200)] += 1.;
        }
    }

    // ── Gamma production by creator process and target Z (production side,
    // not boundary-gated) -- see SteppingAction.hh.
    {
        const G4Track* stepTrack = step->GetTrack();
        if (stepTrack->GetParticleDefinition() == G4Neutron::Definition()) {
            const G4VProcess* stepProc = step->GetPostStepPoint()->GetProcessDefinedStep();
            if (stepProc) {
                const G4String& pn = stepProc->GetProcessName();
                if (pn == "neutronInelastic" || pn == "nCapture") {
                    const auto* hp = dynamic_cast<const G4HadronicProcess*>(stepProc);
                    const G4Nucleus* tgt = hp ? hp->GetTargetNucleus() : nullptr;
                    const auto* secs = step->GetSecondaryInCurrentStep();
                    if (secs) {
                        for (const G4Track* sec : *secs) {
                            if (sec->GetParticleDefinition() != G4Gamma::Definition()) continue;
                            double eg = sec->GetKineticEnergy()/GeV;
                            { int jf = (int)(eg*1000./0.05); if (eg >= 0. && jf < 400) {
                                auto& fv = fGammaProdFine[pn + "_Z" + (tgt ? std::to_string(tgt->GetZ_asInt()) : std::string("?"))];
                                if (fv.empty()) fv.assign(400, 0.); fv[jf] += 1.; } }
                            if (eg < 0.005) continue;
                            int ib = FindBin(fCharBins, eg);
                            if (ib < 0) continue;
                            std::string key = pn + "_Z" + (tgt ? std::to_string(tgt->GetZ_asInt()) : std::string("?"));
                            auto& v = fGammaProdByTarget[key];
                            if (v.empty()) v.assign(100, 0.);
                            v[ib] += 1.;
                        }
                    }
                }
            }
        }
    }

    // ── Gamma production by source for the FLUKA captally3 comparison (same 0.05 MeV
    // bins, keys "src_*"): nCapture, neutronInelastic split at pre-step KE 20 MeV
    // (NeutronHP vs interface), and any other hadronic *Inelastic (FLUKA ICODE=101).
    {
        const G4VProcess* stepProc = step->GetPostStepPoint()->GetProcessDefinedStep();
        const G4ParticleDefinition* pd = step->GetTrack()->GetParticleDefinition();
        if (stepProc && pd != G4Gamma::Definition() && pd != G4Electron::Definition() && pd != G4Positron::Definition()) {
            const G4String& pn = stepProc->GetProcessName();
            std::string key;
            if (pn == "nCapture") key = "src_nCapture";
            else if (pn == "neutronInelastic")
                key = step->GetPreStepPoint()->GetKineticEnergy() < 20.*MeV ? "src_neutronInelastic_lt20" : "src_neutronInelastic_ge20";
            else if (pn.size() > 9 && pn.compare(pn.size() - 9, 9, "Inelastic") == 0) key = "src_otherInelastic";
            if (!key.empty())
                if (const auto* secs = step->GetSecondaryInCurrentStep())
                    for (const G4Track* sec : *secs) {
                        if (sec->GetParticleDefinition() != G4Gamma::Definition()) continue;
                        int jf = (int)(sec->GetKineticEnergy()/MeV/0.05);
                        if (jf < 0 || jf >= 400) continue;
                        auto& fv = fGammaProdFine[key];
                        if (fv.empty()) fv.assign(400, 0.);
                        fv[jf] += 1.;
                    }
        }
    }

    // ── Per-collision gamma multiplicity/spectrum at production, parent KE >= 20 MeV, by
    // target Z and parent-KE bin (native Bertini/FTFP vs interface PEANUT) -- see hh.
    {
        const G4Track* stepTrack = step->GetTrack();
        if (stepTrack->GetParticleDefinition() == G4Neutron::Definition()) {
            const G4VProcess* stepProc = step->GetPostStepPoint()->GetProcessDefinedStep();
            G4double pke = step->GetPreStepPoint()->GetKineticEnergy();
            if (stepProc && stepProc->GetProcessName() == "neutronInelastic" && pke >= 20.*MeV) {
                const auto* hp = dynamic_cast<const G4HadronicProcess*>(stepProc);
                const G4Nucleus* tgt = hp ? hp->GetTargetNucleus() : nullptr;
                std::string pb = pke < 50.*MeV ? "20-50" : pke < 100.*MeV ? "50-100" : pke < 150.*MeV ? "100-150" : "150+";
                std::string key = "Z" + (tgt ? std::to_string(tgt->GetZ_asInt()) : std::string("?")) + "_pKE" + pb;
                fProdCollisions[key] += 1.;
                const auto* secs = step->GetSecondaryInCurrentStep();
                if (secs) {
                    auto& v = fProdGammaSpec[key];
                    if (v.empty()) v.assign(100, 0.);
                    G4int resA = 0; std::string resName = "none";
                    double gLo = 0., gMid = 0., gHi = 0.;
                    for (const G4Track* sec : *secs) {
                        const G4ParticleDefinition* sd = sec->GetParticleDefinition();
                        double ke = sec->GetKineticEnergy();
                        auto& inv = fProdInventory[key][sd->GetParticleName()];
                        inv.first += 1.; inv.second += ke/MeV;
                        if (sd->GetAtomicMass() > 4 && sd->GetAtomicMass() > resA) { resA = (G4int)sd->GetAtomicMass(); resName = sd->GetParticleName(); }
                        if (sd != G4Gamma::Definition()) continue;
                        int ib = FindBin(fCharBins, ke/GeV);
                        if (ib >= 0) v[ib] += 1.;
                        if (ke < 0.1*MeV) continue;
                        if (ke < 0.5*MeV) gLo += 1.; else if (ke < 4.*MeV) gMid += 1.; else gHi += 1.;
                    }
                    if (tgt && tgt->GetZ_asInt() >= 0) {
                        auto& r = fProdResidual["Z" + std::to_string(tgt->GetZ_asInt()) + "_" + resName];
                        if (r.empty()) r.assign(4, 0.);
                        r[0] += 1.; r[1] += gLo; r[2] += gMid; r[3] += gHi;
                    }
                }
            }
        }
    }

    // ── Vertex-vs-boundary proton spectrum + pion-yield-per-collision
    // diagnostic (500 MeV BdxProt undershoot follow-up) -- see
    // SteppingAction.hh header note. Independent block from the
    // NeutronKEInfo tagging above (separate walk of the same secondaries
    // list) so the existing, already-validated photon-KE-tagging logic
    // stays untouched. Also deliberately NOT gated behind the boundary-
    // crossing check below -- collisions happen throughout the slab.
    {
        const G4Track* stepTrack = step->GetTrack();
        const G4ParticleDefinition* stepPdef = stepTrack->GetParticleDefinition();
        const G4VProcess* stepProc = step->GetPostStepPoint()->GetProcessDefinedStep();
        G4String stepProcName = stepProc ? stepProc->GetProcessName() : G4String("");

        bool isProtonInelastic = (stepPdef == G4Proton::Definition()  && stepProcName == "protonInelastic");
        bool isNeutronInelastic = (stepPdef == G4Neutron::Definition() && stepProcName == "neutronInelastic");

        if (isProtonInelastic || isNeutronInelastic) {
            std::string procKey = isProtonInelastic ? "protonInelastic" : "neutronInelastic";
            G4double parentKE = step->GetPreStepPoint()->GetKineticEnergy();

            // Model that actually handled THIS collision, in the interface
            // build: protonInelastic has no HP fallback registered at all
            // (PhysicsListFluka::ReplaceInelasticWithFLUKA's
            // hpCutoverBelow20MeV=false for protons), so every
            // protonInelastic collision is FLUKA-handled unconditionally.
            // neutronInelastic splits on the standard 20 MeV interface
            // floor. In the native (non-interface) build this label is
            // still computed the same way but is not physically meaningful
            // (there is no FLUKA model in that build at all) -- kept only
            // so the CSV schema matches between builds; see WriteCSV notes.
            std::string modelKey = isProtonInelastic ? "FLUKA"
                                  : (parentKE >= 20.*MeV ? "FLUKA" : "NativeHP");

            // One collision, regardless of what it produces.
            fInelasticCollisionCount[procKey] += 1.;
            fInelasticCollisionCount[procKey + "_" + (parentKE >= 290.*MeV ? "Above290MeV" : "Below290MeV")] += 1.;

            const std::vector<const G4Track*>* secondaries = step->GetSecondaryInCurrentStep();
            if (secondaries) {
                for (const G4Track* sec : *secondaries) {
                    const G4ParticleDefinition* secPdef = sec->GetParticleDefinition();
                    if (secPdef == G4Proton::Definition()) {
                        G4double secKE = sec->GetKineticEnergy();
                        int ib = FindBin(fCharBins, secKE/GeV);
                        if (ib >= 0) fVertexProt[ib] += 1.;
                        fVertexProtByProcess[procKey] += 1.;
                        fVertexProtByModel[modelKey] += 1.;
                    } else if (secPdef == G4PionPlus::Definition() || secPdef == G4PionMinus::Definition()) {
                        fPionYieldCharged[procKey] += 1.;
                        fPionYieldCharged[procKey + "_" + (parentKE >= 290.*MeV ? "Above290MeV" : "Below290MeV")] += 1.;
                    } else if (secPdef == G4PionZero::Definition()) {
                        fPionYieldNeutral[procKey] += 1.;
                        fPionYieldNeutral[procKey + "_" + (parentKE >= 290.*MeV ? "Above290MeV" : "Below290MeV")] += 1.;
                    }
                }
            }
        }
    }

    // ── Neutron yield per hadronic-inelastic collision (Handoff 4, 200/500
    // MeV constant-offset investigation) -- see SteppingAction.hh. Not gated
    // behind the boundary check: collisions happen throughout the slab.
    {
        const G4VProcess* yProc = step->GetPostStepPoint()->GetProcessDefinedStep();
        if (yProc && yProc->GetProcessName().find("Inelastic") != std::string::npos) {
            const G4double pke = step->GetPreStepPoint()->GetKineticEnergy()/MeV;
            const char* band = pke < 20.  ? "a_lt20MeV"   : pke < 50.  ? "b_20-50MeV"
                             : pke < 100. ? "c_50-100MeV" : pke < 200. ? "d_100-200MeV"
                             : pke < 500. ? "e_200-500MeV": "f_ge500MeV";
            auto& e = fNeutronYield[yProc->GetProcessName() + "|" + band];
            e[0] += 1.;
            if (const auto* secs = step->GetSecondaryInCurrentStep()) {
                for (const G4Track* sec : *secs) {
                    if (sec->GetParticleDefinition() == G4Neutron::Definition()) {
                        e[1] += 1.;
                        e[2] += sec->GetKineticEnergy()/MeV;
                    }
                }
            }
        }
    }

    // ── Neutron elastic collisions >= 20 MeV per band (Handoff 4) -- see hh.
    {
        if (step->GetTrack()->GetParticleDefinition() == G4Neutron::Definition()) {
            const G4VProcess* eProc = step->GetPostStepPoint()->GetProcessDefinedStep();
            const G4double ein = step->GetPreStepPoint()->GetKineticEnergy()/MeV;
            if (eProc && ein >= 20. && eProc->GetProcessName().find("Elastic") != std::string::npos) {
                const char* band = ein < 50. ? "20-50MeV" : ein < 100. ? "50-100MeV" : ein < 200. ? "100-200MeV"
                                 : ein < 500. ? "200-500MeV" : "ge500MeV";
                auto& e = fNeutronElastic[band];
                e[0] += 1.; e[1] += ein; e[2] += step->GetPostStepPoint()->GetKineticEnergy()/MeV;
            }
        }
    }

    // ── Capture-gamma multiplicity/energy-per-capture diagnostic (Handoff
    // 1, tungsten hard-tail follow-up) -- capture-count denominator. One
    // nCapture step = one capture reaction, wherever in the slab it
    // happens; deliberately NOT gated to the boundary crossing below (same
    // idiom as the collision-count block above). See SteppingAction.hh
    // header note.
    {
        const G4Track* stepTrack = step->GetTrack();
        if (stepTrack->GetParticleDefinition() == G4Neutron::Definition()) {
            const G4VProcess* stepProc = step->GetPostStepPoint()->GetProcessDefinedStep();
            if (stepProc && stepProc->GetProcessName() == "nCapture") {
                fCaptureReactionCount += 1.;
                // Production-side energetics of this capture's secondaries
                // (Phase 1 W energy-deposition check): what the capture
                // releases, before any transport or escape.
                double eg = 0., eo = 0.;
                int ng = 0, compoundA = 0;
                for (const G4Track* sec : *step->GetSecondaryInCurrentStep()) {
                    const double ke = sec->GetKineticEnergy() / CLHEP::MeV;
                    const G4ParticleDefinition* pd = sec->GetParticleDefinition();
                    if (pd == G4Gamma::Definition()) {
                        eg += ke; ++ng;
                        // individual gamma spectrum, log bins 1 keV - 20 MeV
                        if (ke > 0.) {
                            const int jb = static_cast<int>(std::floor(
                                std::log(ke / kGamLo) / std::log(kGamHi / kGamLo) * kGamBins));
                            if (jb >= 0 && jb < kGamBins) fCaptureGammaSpec[jb] += 1.;
                        }
                    } else {
                        eo += ke;
                        // the recoiling compound nucleus identifies the capturing isotope
                        if (pd->GetParticleType() == "nucleus" && pd->GetAtomicMass() > 4)
                            compoundA = pd->GetAtomicMass();
                    }
                }
                auto& byA = fCaptureByA[compoundA];
                byA[0] += 1.; byA[1] += eg; byA[2] += ng;
                fCaptureProdGammaE += eg;
                fCaptureProdGammaN += ng;
                fCaptureProdOtherE += eo;
                const int ib = static_cast<int>(eg / 0.1);   // 0.1 MeV bins, 0-12 MeV
                if (ib >= 0 && ib < kCapEBins) fCaptureProdGammaEHist[ib] += 1.;
            }
        }
    }

    // ── Photonuclear source term: one gamma/e-/e+ nuclear interaction per
    // step, wherever it happens -- see SteppingAction.hh.
    {
        const G4VProcess* pnProc = step->GetPostStepPoint()->GetProcessDefinedStep();
        if (const auto* gg = dynamic_cast<const G4GammaGeneralProcess*>(pnProc))
            pnProc = gg->GetSelectedProcess();
        const G4ParticleDefinition* pd = step->GetTrack()->GetParticleDefinition();
        const int tcls = pd == G4Gamma::Definition() ? 0 : pd == G4Electron::Definition() ? 1
                       : pd == G4Positron::Definition() ? 2 : -1;
        if (tcls >= 0 && step->GetPreStepPoint()->GetPhysicalVolume()
            && step->GetPreStepPoint()->GetPhysicalVolume()->GetName() == "SLABREG") {
            int jb = FindBin(fPNEBins, step->GetPreStepPoint()->GetKineticEnergy()/GeV);
            if (jb >= 0) fPNTrackLen[tcls][jb] += step->GetStepLength()/cm;
        }
        int cls = -1;
        if (pnProc) {
            const G4String& pn = pnProc->GetProcessName();
            if      (pd == G4Gamma::Definition()    && pn == "photonNuclear")   cls = 0;
            else if (pd == G4Electron::Definition() && pn == "electronNuclear") cls = 1;
            else if (pd == G4Positron::Definition() && pn == "positronNuclear") cls = 2;
        }
        if (cls >= 0) {
            const double eProj = step->GetPreStepPoint()->GetKineticEnergy()/GeV;
            const int band = eProj < 0.025 ? 0 : eProj < 0.150 ? 1 : 2;
            const auto* hp = dynamic_cast<const G4HadronicProcess*>(pnProc);
            const G4Nucleus* tgt = hp ? hp->GetTargetNucleus() : nullptr;
            int nn = 0, np = 0, npi = 0;
            double nke = 0.;
            if (const auto* secs = step->GetSecondaryInCurrentStep()) {
                for (const G4Track* sec : *secs) {
                    const G4ParticleDefinition* sd = sec->GetParticleDefinition();
                    if (sd == G4Neutron::Definition()) {
                        ++nn;
                        nke += sec->GetKineticEnergy()/MeV;
                        int jb = FindBin(fPNNBins, sec->GetKineticEnergy()/GeV);
                        if (jb >= 0) fPNNeutSpec[cls][band][jb] += 1.;
                    } else if (sd == G4Proton::Definition()) {
                        ++np;
                    } else if (sd == G4PionPlus::Definition() || sd == G4PionMinus::Definition()) {
                        ++npi;   // charged only: FLUKA may decay pi0 before USDRAW sees it
                    }
                }
            }
            int ib = FindBin(fPNEBins, eProj);
            if (ib >= 0) {
                auto& v = fPNVertex[cls][ib];
                v[0] += 1.; v[1] += nn; v[2] += nke; v[3] += np; v[4] += npi;
            }
            fPNMultHist[cls][band][std::min(nn, kPNMult - 1)] += 1.;
            auto& t = fPNTarget[{cls, tgt ? tgt->GetZ_asInt() : -1}];
            t[0] += 1.; t[1] += nn;
        }
    }
#endif  // !G4FLUKA_LEAN

#ifdef G4FLUKA_BOUNDARY_SD
    // Celeritas build: slab-exit crossings are scored by BoundarySD, since
    // tracks offloaded to Celeritas (e-/e+/gamma) never reach this action.
    return;
#endif

    // Only score at boundary crossings
    G4StepPoint* postPt = step->GetPostStepPoint();
    if (postPt->GetStepStatus() != fGeomBoundary) return;

    G4StepPoint* prePt = step->GetPreStepPoint();
    const G4VPhysicalVolume* preVol  = prePt->GetPhysicalVolume();
    const G4VPhysicalVolume* postVol = postPt->GetPhysicalVolume();

#ifndef G4FLUKA_LEAN

    // Neutron leakage through every slab face (photonuclear study), raw
    // one-way counts. Classified by exit position, as in pntally.f: the
    // slab's lateral faces coincide with the world's, so a lateral exit can
    // show up as SLABREG -> World or SLABREG -> out of world.
    if (preVol && preVol->GetName() == "SLABREG" && postVol != preVol
        && step->GetTrack()->GetParticleDefinition() == G4Neutron::Definition()) {
        const G4ThreeVector& x = postPt->GetPosition();
        const double eps = 1.e-4*cm;
        const int face = (std::abs(x.x()) >= 100.*cm - eps || std::abs(x.y()) >= 100.*cm - eps) ? 2
                       : (x.z() >= -eps) ? 1 : 0;
        int jb = FindBin(fLeakBins, postPt->GetKineticEnergy()/GeV);
        if (jb >= 0) fLeakNeut[face][jb] += 1.;
    }
#endif  // !G4FLUKA_LEAN
    if (!preVol || !postVol) return;

    // We want crossings from SLABREG (name "SLABREG") → DSTREG (name "DSTREG")
    bool fromSlab = (preVol->GetName()  == "SLABREG");
    bool toDstrm  = (postVol->GetName() == "DSTREG");
    if (!fromSlab || !toDstrm) return;

    const G4Track* track = step->GetTrack();
    const G4ParticleDefinition* pdef = track->GetParticleDefinition();
    G4double ekin = track->GetKineticEnergy();
    G4double eGeV = ekin / GeV;

    G4ThreeVector dir = track->GetMomentumDirection();
    // Polar angle w.r.t. +Z (beam direction)
    G4double theta_deg = std::acos(std::clamp(dir.z(), -1.0, 1.0)) * (180./M_PI);

    // FLUKA USRBDX WHAT(1)=99 -> i3=1: fluence scoring, i.e. each crossing
    // is weighted by 1/|cos(theta)| (theta = angle to the surface normal),
    // the standard surface-flux estimator correction (cf. MCNP F2 tally).
    // dir.z() is the cosine w.r.t. the SLABREG->DSTREG boundary normal
    // (the z-plane), same quantity already used for theta_deg above.
    // The weight diverges as theta->90 deg (grazing incidence), so it is
    // floored at kMinCos. This value is not verified against FLUKA's
    // internal regularization of the same divergence -- it simply caps
    // the maximum per-crossing weight at 1000x. If a residual G4/FLUKA
    // offset appears concentrated at large angles after this fix, retune
    // kMinCos rather than the 1/|cosTheta| weighting itself.
    G4double cosTheta = std::abs(dir.z());
    constexpr G4double kMinCos = 1.e-3;   // grazing-angle floor (see note above)
    G4double w = 1. / std::max(cosTheta, kMinCos);

#ifndef G4FLUKA_LEAN
    // Diagnostic: raw (unweighted) cosTheta histogram fill -- see header note.
    // Clamp cosTheta==1 (unscattered, straight-through) into the last bin
    // rather than dropping it (FindBin's upper_bound excludes the exact
    // upper edge).
    auto fillCosHist = [this](std::vector<double>& hist, double& underflow, double ct) {
        double ctClamped = std::min(ct, fCosBins.back() - 1.e-12);
        int ic = FindBin(fCosBins, ctClamped);
        if (ic >= 0) hist[ic] += 1.;
        else         underflow += 1.;   // ct < fCosBins.front() (~grazing to within 1e-6)
    };
#endif  // !G4FLUKA_LEAN

    // ── BdxNeut ──────────────────────────────────────────────────
    if (pdef == G4Neutron::Definition()) {
        int ib = FindBin(fNeutBins, eGeV);
        if (ib >= 0) {
            fBdxNeut[ib] += w;
            // YldNeut: d²N/dEdΩ  (same energy binning as BdxNeut)
            // NOTE: left as an unweighted count -- USRYIELD (WHAT(1)=124)
            // uses a different WHAT(1) encoding (ie + 100*ia, kinematic-axis
            // selection) unrelated to USRBDX's fluence/current sub-digit.
            int ia = FindBin(fAnglBins, theta_deg);
            if (ia >= 0) fYldNeut[ia][ib] += 1.;
            FillFwd(eGeV, theta_deg);
        }
    }
    // ── BdxProt ──────────────────────────────────────────────────
    else if (pdef == G4Proton::Definition()) {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) {
            fBdxProt[ib] += w;
#ifndef G4FLUKA_LEAN
            // Unweighted companion (see SteppingAction.hh header note) --
            // for a clean, weight-independent comparison against fVertexProt.
            fBdxProtRaw[ib] += 1.;
#endif
        }
    }
    // ── BdxPhot ──────────────────────────────────────────────────
    else if (pdef == G4Gamma::Definition()) {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) {
            fBdxPhot[ib] += w;
#ifndef G4FLUKA_LEAN
            fBdxPhotW2[ib] += w*w; fBdxPhotN[ib] += 1.;
            fillCosHist(fCosPhot, fCosUnderflowPhot, cosTheta);

            // Diagnostic: creator-process origin (sub-threshold pi0
            // investigation) -- see header note. Immediate creator process
            // only; "<primary>" sentinel covers the (not expected, for a
            // p/n beam) case of a photon with no creator process.
            const G4VProcess* creator = track->GetCreatorProcess();
            G4String procName = creator ? creator->GetProcessName()
                                         : G4String("<primary>");
            auto& entry = fPhotOrigin[procName];
            entry.first  += 1.;
            entry.second += w;
            { auto& ov = fPhotOriginByEnergy[procName]; if (ov.empty()) ov.assign(100, 0.); ov[ib] += w;
              auto& o2 = fPhotOriginByEnergyW2[procName]; if (o2.empty()) o2.assign(100, 0.); o2[ib] += w*w; }

            // Boundary photons by source x production (vertex) energy, 0.05 MeV
            // bins, for folding the captally3 per-source production ratios.
            {
                std::string src = "em";
                if (procName == "nCapture") src = "cap";
                else if (procName == "RadioactiveDecay") src = "rdm";
                else if (procName == "neutronInelastic") {
                    auto* info = dynamic_cast<NeutronKEInfo*>(track->GetUserInformation());
                    src = (info && info->GetNeutronKE() < 20.*MeV) ? "inel<20" : "had>=20";
                } else if (procName.size() > 9 && procName.compare(procName.size() - 9, 9, "Inelastic") == 0) src = "had>=20";
                int iv = std::min(399, (int)(track->GetVertexKineticEnergy()/MeV/0.05));
                auto& m = fPhotVertexByEnergy[src];
                if (m.empty()) m.assign(400*100, 0.);
                m[iv*100 + ib] += w;
            }

            // Tail-only creator-process breakdown (Handoff 2): same photon,
            // same weight, restricted to the top-decade-vs-beam-energy tail
            // and binned finer by process name per tail sub-bin -- see
            // SteppingAction.hh header note.
            int itail = FindBin(fTailBinEdges, eGeV);
            if (itail >= 0) {
                auto& tailEntry = fPhotOriginTail[itail][procName];
                tailEntry.first  += 1.;
                tailEntry.second += w;
            }

            // Capture-gamma energy-per-capture diagnostic (Handoff 1): raw
            // (unweighted -- no 1/cosTheta) KE sum of nCapture-tagged
            // boundary-crossing photons, the FLUKA-comparable "escaped
            // capture-gamma energy" numerator. See SteppingAction.hh
            // header note.
            if (procName == "nCapture") {
                fCaptureGammaEnergyAtBoundary += eGeV;
            }

            // Sub-20 MeV cascade fraction diagnostic (pass 2/2): for
            // neutronInelastic-tagged photons specifically, read back the
            // parent neutron's KE at the collision (attached above, at
            // creation time) and classify Below20MeV/Above20MeV -- see
            // SteppingAction.hh header note.
            if (procName == "neutronInelastic") {
                std::string cat = "Unknown";
                if (auto* info = dynamic_cast<NeutronKEInfo*>(track->GetUserInformation())) {
                    cat = (info->GetNeutronKE() < 20.*MeV) ? "Below20MeV" : "Above20MeV";
                }
                auto& e2 = fPhotNeutronKESplit[cat];
                e2.first  += 1.;
                e2.second += w;

                // Same classification, but also binned by the photon's own
                // energy (ib, already computed above for fBdxPhot) -- see
                // SteppingAction.hh header note.
                int catIdx = (int)(std::find(kNeutronKECategories.begin(),
                                              kNeutronKECategories.end(), cat)
                                    - kNeutronKECategories.begin());
                fPhotNeutronKESplitByEnergyCount[catIdx][ib]  += 1.;
                fPhotNeutronKESplitByEnergyWeight[catIdx][ib] += w;
                if (auto* zi = dynamic_cast<NeutronKEInfo*>(track->GetUserInformation())) {
                    std::string kz = cat + "_Z" + std::to_string(zi->GetTargetZ());
                    auto& v = fPhotByKEandZ[kz];
                    if (v.empty()) v.assign(100, 0.);
                    v[ib] += w;
                    auto& v2 = fPhotByKEandZW2[kz];
                    if (v2.empty()) v2.assign(100, 0.);
                    v2[ib] += w*w;
                }
            }
#endif  // !G4FLUKA_LEAN
        }
    }
    // ── BdxCHad (charged hadrons: π±, K±, etc.) ─────────────────
    else if (pdef->GetPDGCharge() != 0 &&
             pdef->GetParticleType() == "baryon" &&
             pdef != G4Proton::Definition()) {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) fBdxCHad[ib] += w;
    }
    else if (pdef->GetPDGCharge() != 0 &&
             pdef->GetParticleType() == "meson") {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) fBdxCHad[ib] += w;
    }
    // ── BdxElec (e+/e-) ──────────────────────────────────────────
    else if (pdef == G4Electron::Definition() ||
             pdef == G4Positron::Definition()) {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) {
            fBdxElec[ib] += w;
#ifndef G4FLUKA_LEAN
            fillCosHist(fCosElec, fCosUnderflowElec, cosTheta);
#endif
        }
    }

    // Prompt-only copies: same fills, skipping tracks that descend from a
    // ground-state radioactive decay (TrackingAction.hh).
    if (!TrackingAction::CurrentTrackDelayed()) {
        std::vector<double>* p = nullptr;
        const std::vector<double>* bins = &fCharBins;
        if (pdef == G4Neutron::Definition()) { p = &fBdxNeutP; bins = &fNeutBins; }
        else if (pdef == G4Proton::Definition()) p = &fBdxProtP;
        else if (pdef == G4Gamma::Definition()) p = &fBdxPhotP;
        else if (pdef->GetPDGCharge() != 0 && (pdef->GetParticleType() == "baryon"
                                               || pdef->GetParticleType() == "meson")) p = &fBdxCHadP;
        else if (pdef == G4Electron::Definition() || pdef == G4Positron::Definition()) p = &fBdxElecP;
        if (p) {
            int ib = FindBin(*bins, eGeV);
            if (ib >= 0) (*p)[ib] += w;
        }
    }
}

// ─────────────────────────────────────────────────────────────────
// Save results: normalise per primary, per cm² (area=40000 cm²),
//               per GeV (bin width), consistent with FLUKA USRBDX Φ1
// ─────────────────────────────────────────────────────────────────
#ifdef G4FLUKA_BOUNDARY_SD
// ─────────────────────────────────────────────────────────────────
// Slab-exit scoring for BoundarySD (Celeritas build): one SLABREG -> DSTREG
// crossing, with the track's kinetic energy and direction at the crossing.
// Same fills, weights and binning as the lean path of the boundary block in
// UserSteppingAction.
void SteppingAction::ScoreExit(const G4ParticleDefinition* pdef, G4double ekin,
                               const G4ThreeVector& dir)
{
    G4double eGeV = ekin / GeV;
    G4double theta_deg = std::acos(std::clamp(dir.z(), -1.0, 1.0)) * (180./M_PI);
    G4double cosTheta = std::abs(dir.z());
    constexpr G4double kMinCos = 1.e-3;
    G4double w = 1. / std::max(cosTheta, kMinCos);

    // Prompt-only copies (Bdx<X>Prompt), as in the lean path of
    // UserSteppingAction. CurrentTrackDelayed() is valid here only for tracks
    // Geant4 itself steps (all of them with CELER_DISABLE=1); for tracks
    // offloaded to Celeritas it still refers to the last Geant4 track.
    const bool prompt = !TrackingAction::CurrentTrackDelayed();
    if (pdef == G4Neutron::Definition()) {
        int ib = FindBin(fNeutBins, eGeV);
        if (ib >= 0) {
            fBdxNeut[ib] += w;
            if (prompt) fBdxNeutP[ib] += w;
            int ia = FindBin(fAnglBins, theta_deg);
            if (ia >= 0) fYldNeut[ia][ib] += 1.;
            FillFwd(eGeV, theta_deg);
        }
        return;
    }
    std::vector<double>* bdx = nullptr;
    std::vector<double>* bdxP = nullptr;
    if (pdef == G4Proton::Definition()) {
        bdx = &fBdxProt; bdxP = &fBdxProtP;
    } else if (pdef == G4Gamma::Definition()) {
        bdx = &fBdxPhot; bdxP = &fBdxPhotP;
    } else if (pdef->GetPDGCharge() != 0 && (pdef->GetParticleType() == "baryon"
                                             || pdef->GetParticleType() == "meson")) {
        bdx = &fBdxCHad; bdxP = &fBdxCHadP;
    } else if (pdef == G4Electron::Definition() || pdef == G4Positron::Definition()) {
        bdx = &fBdxElec; bdxP = &fBdxElecP;
    }
    if (!bdx) return;
    int ib = FindBin(fCharBins, eGeV);
    if (ib >= 0) {
        (*bdx)[ib] += w;
        if (prompt) (*bdxP)[ib] += w;
    }
}
#endif

void SteppingAction::Save(const std::string& tag)
{
    // Get number of events from run manager
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    double area_cm2 = 40000.;   // 200×200 cm² (FLUKA USRBDX Area)

    WriteCSV("BdxNeut_" + tag + ".csv", fNeutBins, fBdxNeut, N * area_cm2);
    WriteCSV("BdxProt_" + tag + ".csv", fCharBins, fBdxProt, N * area_cm2);
    WriteCSV("BdxPhot_" + tag + ".csv", fCharBins, fBdxPhot, N * area_cm2);
    WriteCSV("BdxCHad_" + tag + ".csv", fCharBins, fBdxCHad, N * area_cm2);
    WriteCSV("BdxElec_" + tag + ".csv", fCharBins, fBdxElec, N * area_cm2);
    WriteCSV("BdxNeutPrompt_" + tag + ".csv", fNeutBins, fBdxNeutP, N * area_cm2);
    WriteCSV("BdxProtPrompt_" + tag + ".csv", fCharBins, fBdxProtP, N * area_cm2);
    WriteCSV("BdxPhotPrompt_" + tag + ".csv", fCharBins, fBdxPhotP, N * area_cm2);
    WriteCSV("BdxCHadPrompt_" + tag + ".csv", fCharBins, fBdxCHadP, N * area_cm2);
    WriteCSV("BdxElecPrompt_" + tag + ".csv", fCharBins, fBdxElecP, N * area_cm2);
    Write2DCSV("YldNeut_" + tag + ".csv", fNeutBins, fAnglBins, fYldNeut, N);
    if (fFwdEmin > 0.) {
        std::ofstream f("YldNFwd_" + tag + ".csv");
        f << "# neutrons crossing slab->downstream, KE in [" << fFwdEmin << "," << fFwdEmax
          << ") GeV, unweighted, per primary\n# theta_lo_deg,theta_hi_deg,count_per_primary\n";
        for (size_t i = 0; i < fYldFwd.size(); ++i)
            f << fFwdBins[i] << "," << fFwdBins[i + 1] << "," << std::setprecision(8) << fYldFwd[i] / N << "\n";
    }
#ifdef G4FLUKA_LEAN
    // Lean (CPU-timing) build: only the FLUKA-matched scorers above exist.
    return;
#endif

    // Diagnostic: raw crossing-angle distributions (grazing-angle excess
    // investigation; not a FLUKA-comparable output, see SteppingAction.hh).
    WriteCosCSV("CosThetaPhot_" + tag + ".csv", fCosBins, fCosPhot, fCosUnderflowPhot);
    WriteCosCSV("CosThetaElec_" + tag + ".csv", fCosBins, fCosElec, fCosUnderflowElec);

    // Diagnostic: photon creator-process origin breakdown (sub-threshold
    // pi0 investigation, follow-up to the cosTheta check above; not a
    // FLUKA-comparable output, see SteppingAction.hh).
    WritePhotOriginCSV("PhotOrigin_" + tag + ".csv", "PhotOriginDetail_" + tag + ".csv");

    // Diagnostic: sub-20 MeV cascade fraction for neutronInelastic-tagged
    // photons (FLUKA.CERN-interface residual-ratio follow-up; not a
    // FLUKA-comparable output, see SteppingAction.hh).
    WriteNeutronKESplitCSV("PhotNeutronKESplit_" + tag + ".csv");
    WriteNeutronKESplitByEnergyCSV("PhotNeutronKESplitByEnergy_" + tag + ".csv");
    WriteGammaProdByTargetCSV("GammaProdByTarget_" + tag + ".csv");
    WritePhotByKEandZCSV("PhotByKEandZ_" + tag + ".csv");
    WriteProdGammaPerCollisionCSV("ProdGammaPerCollision_" + tag + ".csv");
    WriteInventoryCSVs(tag);
    {
        std::ofstream f("LowENeutronBudget_" + tag + ".csv");
        f << "# Low-energy (<20 MeV) neutronInelastic / nCapture energy budget per primary, by target Z.\n"
             "# key,interactions,interactions_with_gamma,gammas,E_gamma_MeV,E_epm_MeV,E_ion_KE_MeV,"
             "E_ion_excitation_MeV,E_n_in_MeV,E_n_out_MeV,E_other_MeV\n";
        for (const auto& [k, b] : fLowEBudget) {
            f << k;
            for (double x : b) f << "," << std::scientific << std::setprecision(6) << x / N;
            f << "\n";
        }
        // missing energy per interaction (in - all outgoing KE and excitation), 1 keV bins, 200 = overflow
        for (const auto& [k, h] : fLowEMissing)
            for (int i = 0; i < (int)h.size(); ++i)
                if (h[i] > 0) f << "missing_" << k << "," << i << "," << std::scientific << h[i] / N << "\n";
    }
    WriteStatCSVs(tag);

    // Diagnostic: vertex-vs-boundary proton spectrum + pion-yield-per-
    // collision (500 MeV BdxProt undershoot follow-up; not FLUKA-comparable
    // in absolute normalization -- production counts, not boundary flux --
    // see SteppingAction.hh header note).
    WriteCSV("VertexProt_" + tag + ".csv", fCharBins, fVertexProt, N,
             "dN_dE_per_primary_per_GeV_AT_CREATION_no_area_no_weight");
    WriteCSV("BdxProtRaw_" + tag + ".csv", fCharBins, fBdxProtRaw, N,
             "dN_dE_per_primary_per_GeV_AT_BOUNDARY_no_area_no_weight");
    WriteVertexProtSummaryCSV("VertexProtSummary_" + tag + ".csv");
    WritePionYieldCSV("PionYieldPerCollision_" + tag + ".csv");
    WriteNeutronYieldCSV("NeutronYieldPerCollision_" + tag + ".csv");
    WriteNeutronElasticCSV("NeutronElastic_" + tag + ".csv");

    // Diagnostic: capture-gamma multiplicity/energy-per-capture
    // reconstruction (Handoff 1, tungsten hard-tail follow-up; not a
    // FLUKA-comparable output on its own -- see SteppingAction.hh header
    // note and CSV comments for how it pairs with FLUKA's own boundary
    // spectrum).
    WriteCaptureGammaEnergeticsCSV("CaptureGammaEnergetics_" + tag + ".csv");

    // Diagnostic: tail-only (top decade vs. beam energy) creator-process
    // breakdown (Handoff 2 -- BPE >200 MeV photon tail follow-up; not a
    // FLUKA-comparable output, see SteppingAction.hh header note).
    WriteTailOriginCSV("PhotOriginTail_" + tag + ".csv");

    // Photonuclear source term + neutron leakage (raw counts, matched to
    // fluka_reference/user/photonuc/pntally.f).
    WritePhotoNuclearCSVs(tag);
}

void SteppingAction::WritePhotoNuclearCSVs(const std::string& tag) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    // "# events" = primaries (events x /beam/perEvent): readers normalise by it
    const long nev = run ? long(NumPrimaries(run)) : 0;
    auto openCsv = [&](const std::string& stem, const char* columns) {
        auto f = std::make_unique<std::ofstream>(stem + "_" + tag + ".csv");
        *f << "# events " << nev << "\n# " << columns << "\n"
           << std::scientific << std::setprecision(6);
        return f;
    };
    {
        auto f = openCsv("PNVertex", "class,Elo_GeV,Ehi_GeV,interactions,neutrons,neutron_KE_MeV,protons,pions,tracklen_cm");
        for (int c = 0; c < kPNClasses; ++c)
            for (int i = 0; i < 40; ++i) {
                const auto& v = fPNVertex[c][i];
                *f << c << "," << fPNEBins[i] << "," << fPNEBins[i+1];
                for (double x : v) *f << "," << x;
                *f << "," << fPNTrackLen[c][i] << "\n";
            }
    }
    {
        auto f = openCsv("PNMult", "class,band,n_neutrons,interactions");
        for (int c = 0; c < kPNClasses; ++c)
            for (int b = 0; b < kPNBands; ++b)
                for (int n = 0; n < kPNMult; ++n)
                    *f << c << "," << b << "," << n << "," << fPNMultHist[c][b][n] << "\n";
    }
    {
        auto f = openCsv("PNNeutSpec", "class,band,Elo_GeV,Ehi_GeV,neutrons");
        for (int c = 0; c < kPNClasses; ++c)
            for (int b = 0; b < kPNBands; ++b)
                for (int i = 0; i < 70; ++i)
                    *f << c << "," << b << "," << fPNNBins[i] << "," << fPNNBins[i+1] << ","
                       << fPNNeutSpec[c][b][i] << "\n";
    }
    {
        auto f = openCsv("PNTarget", "class,Z,interactions,neutrons");
        for (const auto& [k, v] : fPNTarget)
            *f << k.first << "," << k.second << "," << v[0] << "," << v[1] << "\n";
    }
    {
        auto f = openCsv("LeakNeut", "face(0=upstream 1=downstream 2=lateral),Elo_GeV,Ehi_GeV,neutrons");
        for (int k = 0; k < 3; ++k)
            for (int i = 0; i < 130; ++i)
                *f << k << "," << fLeakBins[i] << "," << fLeakBins[i+1] << "," << fLeakNeut[k][i] << "\n";
    }
    G4cout << "[SteppingAction] Wrote PN*/LeakNeut CSVs for " << tag << G4endl;
}

void SteppingAction::WriteCSV(const std::string& fname,
                               const std::vector<double>& edges,
                               const std::vector<double>& counts,
                               double norm,
                               const std::string& columnLabel) const
{
    std::ofstream f(fname);
    f << "# Elow_GeV,Ehigh_GeV," << columnLabel << "\n";
    for (int i=0; i<(int)counts.size(); ++i) {
        double dE = edges[i+1] - edges[i];
        double val = (norm > 0 && dE > 0) ? counts[i]/(norm*dE) : 0.;
        f << std::scientific << std::setprecision(6)
          << edges[i] << "," << edges[i+1] << "," << val << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: raw (unweighted) crossing-angle histogram, cosTheta = |dir.z()|.
// Reports both the raw count and the fraction of crossings per bin so shapes
// can be compared directly across energy points (and, if FLUKA ever adds an
// analogous USRYIELD card for this species, against FLUKA's raw yield).
void SteppingAction::WriteCosCSV(const std::string& fname,
                                  const std::vector<double>& edges,
                                  const std::vector<double>& counts,
                                  double underflow) const
{
    double total = underflow;
    for (double c : counts) total += c;

    std::ofstream f(fname);
    f << "# Raw unweighted cos(theta) crossing-angle histogram (diagnostic;"
         " NOT 1/cosTheta fluence-weighted)\n";
    f << "# cosTheta = |dir.z()| at SLABREG->DSTREG crossing\n";
    f << "# underflow_count (cosTheta < " << edges.front() << "),"
      << underflow << "\n";
    f << "# underflow_fraction," << (total > 0 ? underflow/total : 0.) << "\n";
    f << "# total_crossings," << total << "\n";
    f << "# coslo,coshi,rawCount,fraction_of_crossings\n";
    for (int i=0; i<(int)counts.size(); ++i) {
        f << std::scientific << std::setprecision(6)
          << edges[i] << "," << edges[i+1] << "," << counts[i] << ","
          << (total > 0 ? counts[i]/total : 0.) << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// ─────────────────────────────────────────────────────────────────
// Photon creator-process origin classification (diagnostic; see header).
// Buckets the *immediate* G4Track::GetCreatorProcess() name into a coarse
// category. Deliberately conservative: anything not recognised falls into
// "Other" rather than being silently mis-bucketed as EM or Hadronic --
// check PhotOriginDetail_*.csv if "Other" turns out to be non-negligible.
// ─────────────────────────────────────────────────────────────────
std::string SteppingAction::ClassifyCreatorProcess(const G4String& procName)
{
    if (procName == "<primary>") return "Primary";
    if (procName == "Decay")     return "Decay";

    // Hadronic inelastic / capture / nuclear processes -- the channels
    // through which a sub-threshold pi0 (-> Decay -> 2 gamma, caught above)
    // or a direct nuclear/photonuclear de-excitation gamma would enter the
    // photon population. Substring match to catch the full FTFP_BERT_HP
    // process-name family (protonInelastic, neutronInelastic, pi+Inelastic,
    // pi-Inelastic, kaon+-Inelastic, alphaInelastic, ionInelastic,
    // anti_protonInelastic, nCapture, hBertiniCaptureAtRest, photonNuclear,
    // muonNuclear, ...).
    if (procName.find("Inelastic") != std::string::npos ||
        procName.find("Capture")   != std::string::npos ||
        procName.find("Nuclear")   != std::string::npos ||
        procName == "hadElastic"        ||
        procName == "neutronElastic"    ||
        procName == "RadioactiveDecay"  ||
        procName == "Radioactivation")  // residual-nucleus de-excitation/isomeric
                                         // transition gammas from inelastic
                                         // reactions -- nuclear, not EM (seen in
                                         // PhotOriginDetail_*.csv at the ~0.2-1.4%
                                         // level; previously fell through to "Other")
        return "Hadronic";

    // Known EM-cascade photon sources.
    static const std::set<G4String> kEMProcs = {
        "eBrem", "annihil", "eplusAnnihil", "compt", "conv", "phot", "Rayl",
        "muBrems", "muPairProd", "hBrems", "ionBrems"
    };
    if (kEMProcs.count(procName)) return "EM";

    return "Other";
}

// Diagnostic: photon creator-process origin breakdown (sub-threshold pi0
// investigation, see header note). Writes two companion CSVs:
//   fnameSummary -- category totals (Primary/EM/Decay/Hadronic/Other), the
//                   primary deliverable, one fixed-order row per category
//                   so it's trivial to diff/compare across energy points.
//   fnameDetail  -- same data broken out by raw creator-process name,
//                   sorted by weightedFlux descending, so the composition
//                   of each category (esp. "Other") stays visible.
void SteppingAction::WritePhotOriginCSV(const std::string& fnameSummary,
                                         const std::string& fnameDetail) const
{
    struct Agg { double count = 0.; double weight = 0.; };
    std::map<std::string, Agg> byCategory;
    double totalCount = 0., totalWeight = 0.;

    // Fixed category order so the summary CSV has a stable row order across
    // energy points for easy diffing; ensure every category is present even
    // if it received zero photons.
    static const std::vector<std::string> kCatOrder =
        { "Primary", "EM", "Decay", "Hadronic", "Other" };
    for (const auto& cat : kCatOrder) byCategory[cat];

    for (const auto& kv : fPhotOrigin) {
        const G4String& procName = kv.first;
        double rawCount = kv.second.first;
        double weight   = kv.second.second;
        totalCount  += rawCount;
        totalWeight += weight;
        std::string cat = ClassifyCreatorProcess(procName);
        byCategory[cat].count  += rawCount;
        byCategory[cat].weight += weight;
    }

    // ── Summary (category) CSV ──────────────────────────────────
    {
        std::ofstream f(fnameSummary);
        f << "# Photon creator-process CATEGORY breakdown at SLABREG->DSTREG crossing\n"
             "# (diagnostic; classifies each scored photon by its IMMEDIATE\n"
             "# G4Track::GetCreatorProcess()->GetProcessName() at the point it is scored --\n"
             "# NOT full ancestry. Only photons passing the BdxPhot energy-bin cut are\n"
             "# counted, so totals here match CosThetaPhot_*.csv's total_crossings. See\n"
             "# PhotOriginDetail_*.csv for the raw per-process breakdown behind each\n"
             "# category, and SteppingAction.hh header note.)\n"
             "# category legend: Primary=no creator process (photon was itself the primary\n"
             "#   particle; expect ~0 for a p/n beam); EM=eBrem/annihil/compt/conv/phot/Rayl/...;\n"
             "#   Decay=G4Decay (\"Decay\", e.g. pi0->2gamma -- the bucket to watch for a\n"
             "#   sub-threshold-pi0 signature); Hadronic=inelastic/capture/nuclear processes;\n"
             "#   Other=unclassified process name (see detail file)\n";
        f << "# total_crossings," << std::scientific << std::setprecision(6) << totalCount << "\n";
        f << "# total_weightedFlux," << totalWeight << "\n";
        f << "# category,rawCount,fraction_of_crossings,weightedFlux,fraction_of_weightedFlux\n";
        for (const auto& cat : kCatOrder) {
            const Agg& a = byCategory[cat];
            f << cat << ","
              << std::scientific << std::setprecision(6)
              << a.count << ","
              << (totalCount  > 0 ? a.count /totalCount  : 0.) << ","
              << a.weight << ","
              << (totalWeight > 0 ? a.weight/totalWeight : 0.) << "\n";
        }
        f.close();
        G4cout << "[SteppingAction] Wrote " << fnameSummary << G4endl;
    }

    // ── Detail (raw process name) CSV, sorted by weightedFlux desc ──
    {
        std::vector<std::pair<G4String, std::pair<double,double>>> rows(
            fPhotOrigin.begin(), fPhotOrigin.end());
        std::sort(rows.begin(), rows.end(),
                  [](const std::pair<G4String, std::pair<double,double>>& a,
                     const std::pair<G4String, std::pair<double,double>>& b) {
                      return a.second.second > b.second.second;
                  });

        std::ofstream f(fnameDetail);
        f << "# Photon creator-process RAW breakdown at SLABREG->DSTREG crossing (diagnostic;\n"
             "# companion to PhotOrigin_*.csv -- one row per distinct\n"
             "# G4Track::GetCreatorProcess()->GetProcessName() string actually observed,\n"
             "# sorted by weightedFlux descending, so the composition of each category\n"
             "# (esp. \"Other\") is visible. category column uses the same classification\n"
             "# as PhotOrigin_*.csv.)\n";
        f << "# total_crossings," << std::scientific << std::setprecision(6) << totalCount << "\n";
        f << "# total_weightedFlux," << totalWeight << "\n";
        f << "# category,processName,rawCount,fraction_of_crossings,weightedFlux,fraction_of_weightedFlux\n";
        for (const auto& row : rows) {
            const G4String& procName = row.first;
            double rawCount = row.second.first;
            double weight   = row.second.second;
            f << ClassifyCreatorProcess(procName) << "," << procName << ","
              << std::scientific << std::setprecision(6)
              << rawCount << ","
              << (totalCount  > 0 ? rawCount/totalCount  : 0.) << ","
              << weight << ","
              << (totalWeight > 0 ? weight/totalWeight : 0.) << "\n";
        }
        f.close();
        G4cout << "[SteppingAction] Wrote " << fnameDetail << G4endl;
    }
}

// Diagnostic: sub-20 MeV cascade fraction for neutronInelastic-tagged
// photons (see header note). "Unknown" should be ~0 -- it would mean a
// photon classified as neutronInelastic-origin whose creating step wasn't
// captured by the pass-1 tagging logic (e.g. if a future G4/model change
// stops returning de-excitation gammas as direct secondaries of the
// neutron's own step); a non-negligible Unknown count means this
// diagnostic's assumption about how the hadronic final state is returned
// no longer holds and the Below/Above split below it should not be trusted
// as complete.
void SteppingAction::WriteNeutronKESplitCSV(const std::string& fname) const
{
    static const std::vector<std::string> kCatOrder =
        { "Below20MeV", "Above20MeV", "Unknown" };

    double totalCount = 0., totalWeight = 0.;
    for (const auto& kv : fPhotNeutronKESplit) {
        totalCount  += kv.second.first;
        totalWeight += kv.second.second;
    }

    std::ofstream f(fname);
    f << "# Sub-20 MeV cascade fraction for neutronInelastic-tagged photons at\n"
         "# SLABREG->DSTREG crossing (diagnostic; FLUKA.CERN-interface residual-ratio\n"
         "# follow-up -- see SteppingAction.hh header note). Below20MeV/Above20MeV\n"
         "# classify by the KE the parent neutron had AT THE COLLISION that produced\n"
         "# the photon (captured at creation time), NOT the photon's own energy.\n"
         "# Restricted to photons whose immediate creator process is exactly\n"
         "# \"neutronInelastic\" -- this is a subset of PhotOrigin_*.csv's \"Hadronic\"\n"
         "# category and should sum to (approximately) PhotOriginDetail_*.csv's\n"
         "# neutronInelastic row.\n";
    f << "# total_crossings," << std::scientific << std::setprecision(6) << totalCount << "\n";
    f << "# total_weightedFlux," << totalWeight << "\n";
    f << "# category,rawCount,fraction_of_crossings,weightedFlux,fraction_of_weightedFlux\n";
    for (const auto& cat : kCatOrder) {
        auto it = fPhotNeutronKESplit.find(cat);
        double count  = (it != fPhotNeutronKESplit.end()) ? it->second.first  : 0.;
        double weight = (it != fPhotNeutronKESplit.end()) ? it->second.second : 0.;
        f << cat << ","
          << std::scientific << std::setprecision(6)
          << count << ","
          << (totalCount  > 0 ? count /totalCount  : 0.) << ","
          << weight << ","
          << (totalWeight > 0 ? weight/totalWeight : 0.) << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

void SteppingAction::WriteStatCSVs(const std::string& tag) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    {
        std::ofstream f("BdxPhotStat_" + tag + ".csv");
        f << "# Elow_GeV,Ehigh_GeV,rawCount,dPhi_dE,err_dPhi_dE (err = sqrt(sum w^2)/(N*area*dE), w = 1/cosTheta weight)\n";
        for (int i = 0; i < 100; ++i) {
            double d = N*40000.*(fCharBins[i+1]-fCharBins[i]);
            f << std::scientific << std::setprecision(6) << fCharBins[i] << "," << fCharBins[i+1] << "," << fBdxPhotN[i] << ","
              << fBdxPhot[i]/d << "," << std::sqrt(fBdxPhotW2[i])/d << "\n";
        }
    }
    {
        std::ofstream f("GammaProdFine_" + tag + ".csv");
        f << "# key,Elow_MeV,Ehigh_MeV,gammas_per_primary (production, 0.05 MeV bins, 0-20 MeV)\n";
        for (const auto& kv : fGammaProdFine)
            for (int i = 0; i < 400; ++i)
                if (kv.second[i] > 0)
                    f << kv.first << "," << std::fixed << std::setprecision(2) << i*0.05 << "," << (i+1)*0.05 << ","
                      << std::scientific << std::setprecision(6) << kv.second[i]/N << "\n";
    }
    {
        std::ofstream f("PhotVertexByEnergy_" + tag + ".csv");
        f << "# src,Evtx_low_MeV,Elow_GeV,Ehigh_GeV,dPhi_dE (BdxPhot normalization): boundary photons by source and\n"
             "# production (vertex) kinetic energy, 0.05 MeV vertex bins (last bin = >=19.95 MeV)\n";
        for (const auto& kv : fPhotVertexByEnergy)
            for (int iv = 0; iv < 400; ++iv)
                for (int ib = 0; ib < 100; ++ib)
                    if (kv.second[iv*100 + ib] > 0)
                        f << kv.first << "," << std::fixed << std::setprecision(2) << iv*0.05 << ","
                          << std::scientific << std::setprecision(6) << fCharBins[ib] << "," << fCharBins[ib+1] << ","
                          << kv.second[iv*100 + ib]/(N*40000.*(fCharBins[ib+1]-fCharBins[ib])) << "\n";
    }
}

// Per-collision secondary inventory (parent KE >= 20 MeV) and gamma yield by residual nucleus;
// plus boundary photon flux by creator process and energy bin.
void SteppingAction::WriteInventoryCSVs(const std::string& tag) const
{
    {
        std::ofstream f("ProdInventory_" + tag + ".csv");
        f << "# key,collisions,species,count_per_collision,mean_KE_MeV\n";
        for (const auto& kv : fProdInventory) {
            double nc = fProdCollisions.count(kv.first) ? fProdCollisions.at(kv.first) : 0.;
            if (nc <= 0) continue;
            for (const auto& sp : kv.second)
                f << kv.first << "," << nc << "," << sp.first << "," << sp.second.first/nc << ","
                  << (sp.second.first > 0 ? sp.second.second/sp.second.first : 0.) << "\n";
        }
    }
    {
        std::ofstream f("ProdResidual_" + tag + ".csv");
        f << "# key(Ztarget_residualIon),collisions,gammas_0.1-0.5MeV_per_coll,gammas_0.5-4MeV_per_coll,gammas_ge4MeV_per_coll (parent KE>=20 MeV, all parent bins)\n";
        for (const auto& kv : fProdResidual) {
            double n = kv.second[0]; if (n <= 0) continue;
            f << kv.first << "," << n << "," << kv.second[1]/n << "," << kv.second[2]/n << "," << kv.second[3]/n << "\n";
        }
    }
    {
        const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
        double N = NumPrimaries(run);  // events x /beam/perEvent
        std::ofstream f("PhotOriginByEnergy_" + tag + ".csv");
        f << "# process,Elow_GeV,Ehigh_GeV,dPhi_dE (BdxPhot normalization), boundary photons by creator process\n";
        for (const auto& kv : fPhotOriginByEnergy)
            for (int i = 0; i < (int)kv.second.size(); ++i)
                if (kv.second[i] > 0)
                    f << kv.first << "," << std::scientific << std::setprecision(6) << fCharBins[i] << "," << fCharBins[i+1]
                      << "," << kv.second[i]/(N*40000.*(fCharBins[i+1]-fCharBins[i])) << ","
                      << std::sqrt(fPhotOriginByEnergyW2.at(kv.first)[i])/(N*40000.*(fCharBins[i+1]-fCharBins[i])) << "\n";
    }
    G4cout << "[SteppingAction] Wrote inventory CSVs for " << tag << G4endl;
}

// Production-side gammas per neutronInelastic collision (parent KE >= 20 MeV), by target Z and
// parent-KE bin. Rows: key,collisions,Elow,Ehigh,gammas_in_bin_per_collision.
void SteppingAction::WriteProdGammaPerCollisionCSV(const std::string& fname) const
{
    std::ofstream f(fname);
    f << "# key,collisions,Elow_GeV,Ehigh_GeV,gammas_per_collision_in_bin (production, no transport)\n";
    for (const auto& kv : fProdGammaSpec) {
        double nc = fProdCollisions.count(kv.first) ? fProdCollisions.at(kv.first) : 0.;
        for (int i = 0; i < (int)kv.second.size(); ++i)
            if (kv.second[i] > 0 && nc > 0)
                f << kv.first << "," << std::scientific << std::setprecision(6) << nc << ","
                  << fCharBins[i] << "," << fCharBins[i+1] << "," << kv.second[i]/nc << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Boundary-crossing neutronInelastic photons by parent-KE class and target Z
// (dPhi/dE normalization as BdxPhot). key = "<Below20MeV|Above20MeV>_Z<n>".
void SteppingAction::WritePhotByKEandZCSV(const std::string& fname) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    double norm = N * 40000.;
    std::ofstream f(fname);
    f << "# key,Elow_GeV,Ehigh_GeV,dPhi_dE (BdxPhot normalization), boundary photons, neutronInelastic-tagged\n";
    for (const auto& kv : fPhotByKEandZ)
        for (int i = 0; i < (int)kv.second.size(); ++i)
            if (kv.second[i] > 0)
                f << kv.first << "," << std::scientific << std::setprecision(6)
                  << fCharBins[i] << "," << fCharBins[i+1] << ","
                  << kv.second[i]/(norm*(fCharBins[i+1]-fCharBins[i])) << ","
                  << std::sqrt(fPhotByKEandZW2.at(kv.first)[i])/(norm*(fCharBins[i+1]-fCharBins[i])) << "\n";
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: production-side gamma yield (>= 5 MeV at creation) by creator
// process and target Z. Raw counts per primary; one row per (key, bin).
void SteppingAction::WriteGammaProdByTargetCSV(const std::string& fname) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    std::ofstream f(fname);
    f << "# Gamma production (>=5 MeV at creation, NOT boundary-gated) by creator process\n"
         "# and target Z. key,Elow_GeV,Ehigh_GeV,gammas_per_primary_per_bin\n";
    for (const auto& kv : fGammaProdByTarget)
        for (int i = 0; i < (int)kv.second.size(); ++i)
            if (kv.second[i] > 0)
                f << kv.first << "," << std::scientific << std::setprecision(6)
                  << fCharBins[i] << "," << fCharBins[i+1] << "," << kv.second[i]/N << "\n";
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: photon-energy-binned sub-20 MeV cascade fraction for
// neutronInelastic-tagged photons -- same classification as
// WriteNeutronKESplitCSV, but broken out per fCharBins bin (same 100 bins
// as BdxPhot_*.csv) instead of collapsed to one energy-integrated total, so
// the Below20MeV/Above20MeV populations' own photon-energy SHAPE can be
// compared directly against BdxPhot's. Same normalization convention as
// WriteCSV (dPhi/dE per primary per cm^2 per GeV), so
// Below20MeV+Above20MeV+Unknown sums back to the neutronInelastic-tagged
// subset of BdxPhot bin-for-bin.
void SteppingAction::WriteNeutronKESplitByEnergyCSV(const std::string& fname) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    double area_cm2 = 40000.;
    double norm = N * area_cm2;

    std::ofstream f(fname);
    f << "# Photon-energy-binned sub-20 MeV cascade fraction for neutronInelastic-\n"
         "# tagged photons at SLABREG->DSTREG crossing (diagnostic; follow-up to\n"
         "# PhotNeutronKESplit_*.csv, which only gives an energy-integrated total --\n"
         "# see SteppingAction.hh header note). Below20MeV/Above20MeV classify by the\n"
         "# KE the parent neutron had AT THE COLLISION that produced the photon, NOT\n"
         "# the photon's own energy (that's the column axis here). Same fCharBins\n"
         "# edges and dPhi/dE normalization as BdxPhot_*.csv.\n";
    f << "# Elow_GeV,Ehigh_GeV,Below20MeV_dPhi_dE,Above20MeV_dPhi_dE,Unknown_dPhi_dE\n";
    for (int i = 0; i < (int)fCharBins.size() - 1; ++i) {
        double dE = fCharBins[i+1] - fCharBins[i];
        f << std::scientific << std::setprecision(6)
          << fCharBins[i] << "," << fCharBins[i+1];
        for (int c = 0; c < (int)kNeutronKECategories.size(); ++c) {
            double val = (norm > 0 && dE > 0)
                       ? fPhotNeutronKESplitByEnergyWeight[c][i] / (norm * dE) : 0.;
            f << "," << val;
        }
        f << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: tail-only (top decade vs. beam energy) creator-process
// breakdown (Handoff 2 -- BPE >200 MeV photon tail follow-up, see
// SteppingAction.hh header note). One row per (tail sub-bin, raw creator-
// process name) actually observed in that sub-bin, sorted within each
// sub-bin by weightedFlux descending -- same idiom as PhotOriginDetail_*.csv
// so composition is directly visible. fraction_of_bin_flux is relative to
// that sub-bin's own total (identifies the dominant process IN that part
// of the tail); fraction_of_tail_flux is relative to the grand total across
// all tail sub-bins (identifies which sub-bin dominates the tail overall).
void SteppingAction::WriteTailOriginCSV(const std::string& fname) const
{
    double grandCount = 0., grandWeight = 0.;
    std::vector<double> binCount(fPhotOriginTail.size(), 0.);
    std::vector<double> binWeight(fPhotOriginTail.size(), 0.);
    for (size_t ib = 0; ib < fPhotOriginTail.size(); ++ib) {
        for (const auto& kv : fPhotOriginTail[ib]) {
            binCount[ib]  += kv.second.first;
            binWeight[ib] += kv.second.second;
        }
        grandCount  += binCount[ib];
        grandWeight += binWeight[ib];
    }

    std::ofstream f(fname);
    f << "# Tail-only (top decade of photon energy vs. THIS run's beam energy)\n"
         "# creator-process breakdown at SLABREG->DSTREG crossing (diagnostic;\n"
         "# Handoff 2 -- BPE >200 MeV photon tail follow-up, separate from the\n"
         "# already-closed bulk photon residual in PhotOrigin_*.csv. Same\n"
         "# GetCreatorProcess()/weighting convention as PhotOrigin_*.csv, but\n"
         "# restricted to photons with E in [beamEnergy/10, beamEnergy] and binned\n"
         "# by raw process name PER tail sub-bin so the dominant channel in each\n"
         "# part of the tail is visible -- see SteppingAction.hh header note.)\n";
    f << "# beamEnergy_GeV," << std::scientific << std::setprecision(6) << fBeamEnergyGeV << "\n";
    f << "# tail_range_GeV," << fTailBinEdges.front() << "," << fTailBinEdges.back() << "\n";
    f << "# tail_total_rawCount," << grandCount << "\n";
    f << "# tail_total_weightedFlux," << grandWeight << "\n";
    f << "# energy_bin_index,Elow_GeV,Ehigh_GeV,category,process_tag,rawCount,"
         "fraction_of_bin_flux,fraction_of_tail_flux,weightedFlux\n";
    for (size_t ib = 0; ib < fPhotOriginTail.size(); ++ib) {
        std::vector<std::pair<G4String, std::pair<double,double>>> rows(
            fPhotOriginTail[ib].begin(), fPhotOriginTail[ib].end());
        std::sort(rows.begin(), rows.end(),
                  [](const std::pair<G4String, std::pair<double,double>>& a,
                     const std::pair<G4String, std::pair<double,double>>& b) {
                      return a.second.second > b.second.second;
                  });
        for (const auto& row : rows) {
            const G4String& procName = row.first;
            double rawCount = row.second.first;
            double weight   = row.second.second;
            f << ib << ","
              << std::scientific << std::setprecision(6)
              << fTailBinEdges[ib] << "," << fTailBinEdges[ib+1] << ","
              << ClassifyCreatorProcess(procName) << "," << procName << ","
              << rawCount << ","
              << (binWeight[ib]  > 0 ? weight/binWeight[ib]  : 0.) << ","
              << (grandWeight    > 0 ? weight/grandWeight    : 0.) << ","
              << weight << "\n";
        }
        if (rows.empty()) {
            // Keep the sub-bin visible even with zero photons, so a thin-
            // statistics gap in the tail shows up as an explicit empty bin
            // rather than silently disappearing from the CSV.
            f << ib << ","
              << std::scientific << std::setprecision(6)
              << fTailBinEdges[ib] << "," << fTailBinEdges[ib+1] << ","
              << "None,None,0.000000e+00,0.000000e+00,0.000000e+00,0.000000e+00\n";
        }
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: production-side summary for vertex protons (500 MeV BdxProt
// undershoot follow-up, see header note). Raw counts only (production
// tally, not a flux) -- total vertex-proton yield per primary, split by
// creating process and by which model (FLUKA vs native G4 HP) handled the
// collision that produced each one. Compare fVertexProtByModel's "FLUKA"
// share here against fInelasticCollisionCount's, since they answer
// different questions: this is "what fraction of ACTUAL vertex protons
// came from a FLUKA-handled collision" (weighted toward whatever energy
// regime happens to produce protons), not "what fraction of ALL
// collisions (of any outcome) were FLUKA-handled".
void SteppingAction::WriteVertexProtSummaryCSV(const std::string& fname) const
{
    double totalVertexProt = 0.;
    for (double c : fVertexProt) totalVertexProt += c;

    std::ofstream f(fname);
    f << "# Vertex (production) proton summary -- 500 MeV BdxProt undershoot follow-up\n"
         "# (diagnostic; production-side counts, NOT a boundary flux -- see\n"
         "# SteppingAction.hh header note and VertexProt_*.csv for the full spectrum).\n"
         "# total_vertex_protons_per_primary," << std::scientific << std::setprecision(6)
      << (totalVertexProt) << "\n"
         "# --- by creating process ---\n"
         "# processName,rawCount,fraction_of_total\n";
    for (const auto& kv : fVertexProtByProcess) {
        f << kv.first << "," << std::scientific << std::setprecision(6) << kv.second << ","
          << (totalVertexProt > 0 ? kv.second/totalVertexProt : 0.) << "\n";
    }
    f << "# --- by model that handled the producing collision "
         "(FLUKA=interface-covered, NativeHP=below interface's 20 MeV floor; "
         "in the native/non-interface build this label is not physically "
         "meaningful -- there is no FLUKA model in that build -- kept only "
         "for schema symmetry) ---\n"
         "# model,rawCount,fraction_of_total\n";
    for (const auto& kv : fVertexProtByModel) {
        f << kv.first << "," << std::scientific << std::setprecision(6) << kv.second << ","
          << (totalVertexProt > 0 ? kv.second/totalVertexProt : 0.) << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: pion yield per protonInelastic/neutronInelastic collision
// (500 MeV BdxProt undershoot follow-up -- pion-competition hypothesis
// test, see header note). One row per (process, energy-split) key;
// pions-per-collision = (charged+neutral)/collisions is the primary
// number to compare native vs. interface. The "_Above290MeV"/
// "_Below290MeV" suffix classifies by the PARENT nucleon's KE at the
// collision against the approximate free-nucleon N+N->N+N+pi threshold;
// rows with no suffix ("<processName>" alone) are the all-energy baseline
// (mostly diluted by far-below-threshold cascade collisions that can't
// produce a pion in either model -- see header note on why the energy
// split is the more diagnostic number).
void SteppingAction::WritePionYieldCSV(const std::string& fname) const
{
    std::ofstream f(fname);
    f << "# Pion yield per protonInelastic/neutronInelastic collision -- 500 MeV\n"
         "# BdxProt undershoot follow-up, pion-competition hypothesis test\n"
         "# (diagnostic; see SteppingAction.hh header note). pions_per_collision =\n"
         "# (chargedPionCount+neutralPionCount)/collisionCount. \"_Above290MeV\"/\n"
         "# \"_Below290MeV\" classify by the parent nucleon's KE AT THE COLLISION\n"
         "# against the approximate free-nucleon pion-production threshold; rows\n"
         "# with no suffix are the all-energy (undiluted-by-nothing) baseline.\n"
         "# key,collisionCount,chargedPionCount,neutralPionCount,pions_per_collision\n";
    // Collect the union of keys across all three maps so a key present in
    // one (e.g. a process that produced a pion but happens to have a zero
    // count in another map -- not expected, since collisions are always
    // tallied, but defensive) still gets a complete row.
    std::set<std::string> keys;
    for (const auto& kv : fInelasticCollisionCount) keys.insert(kv.first);
    for (const auto& kv : fPionYieldCharged)        keys.insert(kv.first);
    for (const auto& kv : fPionYieldNeutral)        keys.insert(kv.first);
    for (const auto& key : keys) {
        auto getOr0 = [](const std::map<std::string,double>& m, const std::string& k) {
            auto it = m.find(k);
            return it != m.end() ? it->second : 0.;
        };
        double nColl = getOr0(fInelasticCollisionCount, key);
        double nChg  = getOr0(fPionYieldCharged, key);
        double nNeu  = getOr0(fPionYieldNeutral, key);
        f << key << "," << std::scientific << std::setprecision(6)
          << nColl << "," << nChg << "," << nNeu << ","
          << (nColl > 0 ? (nChg+nNeu)/nColl : 0.) << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

// Diagnostic: capture-gamma multiplicity/energy-per-capture reconstruction
// (Handoff 1 -- tests whether G4's capture-gamma sampling differs from
// FLUKA's from the same JEFF-3.3 data, see SteppingAction.hh header note).
// capture_gamma_rawCount is read back from fPhotOrigin's existing "nCapture"
// entry (already-tracked boundary photon count by creator process) rather
// than duplicated here. mean_gammas_per_capture and mean_energy_per_capture
// are per-primary-normalization-independent ratios (N cancels); only
// total_capture_gamma_energy_MeV_per_primary needs N explicitly.
void SteppingAction::WriteCaptureGammaEnergeticsCSV(const std::string& fname) const
{
    double captureGammaRawCount = 0.;
    auto it = fPhotOrigin.find("nCapture");
    if (it != fPhotOrigin.end()) captureGammaRawCount = it->second.first;

    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent

    double meanGammasPerCapture = (fCaptureReactionCount > 0)
        ? captureGammaRawCount / fCaptureReactionCount : 0.;
    double totalEnergyMeV = fCaptureGammaEnergyAtBoundary * 1000.;   // GeV -> MeV
    double meanEnergyPerCaptureMeV = (fCaptureReactionCount > 0)
        ? totalEnergyMeV / fCaptureReactionCount : 0.;
    double totalEnergyMeVPerPrimary = (N > 0) ? totalEnergyMeV / N : 0.;

    std::ofstream f(fname);
    f << "# Capture-gamma multiplicity/energy-per-capture reconstruction --\n"
         "# Handoff 1 (tungsten 3-6 MeV hard-tail G4/FLUKA undershoot follow-up).\n"
         "# capture_reaction_count: nCapture reactions counted PRODUCTION-side\n"
         "# (anywhere in the slab, not gated to the boundary). capture_gamma_rawCount\n"
         "# and total_capture_gamma_energy_MeV are both BOUNDARY-scored (only photons\n"
         "# that survive transport out of the slab, immediate creator process ==\n"
         "# \"nCapture\") -- the FLUKA-comparable quantity, since FLUKA's own USRBDX\n"
         "# tally is likewise boundary-only. total_capture_gamma_energy_MeV is a raw\n"
         "# (unweighted, no 1/cosTheta) KE sum, NOT the fPhotOrigin flux-weighted total.\n"
         "# N_events," << (long long)N << "\n";
    f << "# metric,value\n";
    f << std::scientific << std::setprecision(6)
      << "capture_reaction_count," << fCaptureReactionCount << "\n"
      << "capture_gamma_rawCount," << captureGammaRawCount << "\n"
      << "total_capture_gamma_energy_MeV," << totalEnergyMeV << "\n"
      << "mean_gammas_per_capture," << meanGammasPerCapture << "\n"
      << "mean_energy_per_capture_MeV," << meanEnergyPerCaptureMeV << "\n"
      << "total_capture_gamma_energy_MeV_per_primary," << totalEnergyMeVPerPrimary << "\n";
    // Production-side (at the capture vertex, before transport): what each
    // capture releases. Compare with S_n of the compound nucleus.
    const double nc = fCaptureReactionCount > 0 ? fCaptureReactionCount : 1.;
    f << "prod_gamma_energy_per_capture_MeV," << fCaptureProdGammaE / nc << "\n"
      << "prod_gammas_per_capture," << fCaptureProdGammaN / nc << "\n"
      << "prod_other_secondary_energy_per_capture_MeV," << fCaptureProdOtherE / nc << "\n";
    f << "# per-capture total gamma energy histogram (production side): lo_MeV,hi_MeV,fraction_of_captures\n";
    for (int i = 0; i < kCapEBins; ++i)
        if (fCaptureProdGammaEHist[i] > 0)
            f << "hist," << 0.1 * i << "," << 0.1 * (i + 1) << "," << fCaptureProdGammaEHist[i] / nc << "\n";
    f << "# per-capturing-isotope (compound nucleus A from the recoil ion; 0 = none found):"
         " byA,A,captures,gamma_MeV_per_capture,gammas_per_capture\n";
    for (const auto& [A, v] : fCaptureByA)
        if (v[0] > 0)
            f << "byA," << A << "," << v[0] << "," << v[1] / v[0] << "," << v[2] / v[0] << "\n";
    f << "# individual capture-gamma spectrum (production side), log bins: gspec,lo_MeV,hi_MeV,gammas_per_capture\n";
    for (int i = 0; i < kGamBins; ++i)
        if (fCaptureGammaSpec[i] > 0)
            f << "gspec," << kGamLo * std::pow(kGamHi / kGamLo, double(i) / kGamBins) << ","
              << kGamLo * std::pow(kGamHi / kGamLo, double(i + 1) / kGamBins) << ","
              << fCaptureGammaSpec[i] / nc << "\n";
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

void SteppingAction::WriteNeutronYieldCSV(const std::string& fname) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    std::ofstream f(fname);
    f << "# Neutron yield per hadronic-inelastic collision (Handoff 4 offset study).\n"
         "# key = creatorProcess|parentKEband (parent KE at the collision). neutrons_per_collision =\n"
         "# neutron secondaries / collisions; meanKE = mean KE of those neutrons [MeV].\n"
         "# Also per primary: collisions_per_primary, neutrons_per_primary, neutronKE_per_primary_MeV.\n"
         "# process,band,collisions,neutrons,neutronKE_sum_MeV,neutrons_per_collision,meanKE_MeV,"
         "collisions_per_primary,neutrons_per_primary,neutronKE_per_primary_MeV\n";
    for (const auto& kv : fNeutronYield) {
        auto bar = kv.first.find('|');
        const auto& e = kv.second;
        f << kv.first.substr(0, bar) << "," << kv.first.substr(bar+1) << ","
          << std::scientific << std::setprecision(6)
          << e[0] << "," << e[1] << "," << e[2] << ","
          << (e[0] > 0 ? e[1]/e[0] : 0.) << "," << (e[1] > 0 ? e[2]/e[1] : 0.) << ","
          << e[0]/N << "," << e[1]/N << "," << e[2]/N << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

void SteppingAction::WriteNeutronElasticCSV(const std::string& fname) const
{
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = NumPrimaries(run);  // events x /beam/perEvent
    std::ofstream f(fname);
    f << "# Neutron elastic collisions with pre-step KE >= 20 MeV (Handoff 4)\n"
         "# band,collisions,sumKEin_MeV,sumKEout_MeV,collisions_per_primary,meanKEin_MeV,meanFracEnergyLoss\n";
    for (const auto& kv : fNeutronElastic) {
        const auto& e = kv.second;
        f << kv.first << "," << std::scientific << std::setprecision(6) << e[0] << "," << e[1] << "," << e[2]
          << "," << e[0]/N << "," << (e[0] > 0 ? e[1]/e[0] : 0.) << "," << (e[1] > 0 ? (e[1]-e[2])/e[1] : 0.) << "\n";
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}

void SteppingAction::Write2DCSV(const std::string& fname,
                                 const std::vector<double>& eEdges,
                                 const std::vector<double>& aEdges,
                                 const std::vector<std::vector<double>>& counts,
                                 double norm) const
{
    std::ofstream f(fname);
    f << "# theta_lo_deg,theta_hi_deg,Elow_GeV,Ehigh_GeV,d2N_dEdOmega_per_primary\n";
    for (int ia=0; ia<(int)counts.size(); ++ia) {
        // solid angle of ring: dΩ = 2π sin(θ) dθ
        double tlo = aEdges[ia]   * M_PI/180.;
        double thi = aEdges[ia+1] * M_PI/180.;
        double dOmega = 2.*M_PI*(std::cos(tlo) - std::cos(thi));
        for (int ie=0; ie<(int)counts[ia].size(); ++ie) {
            double dE = eEdges[ie+1] - eEdges[ie];
            double val = (norm > 0 && dE > 0 && std::abs(dOmega) > 0)
                         ? counts[ia][ie]/(norm*dE*std::abs(dOmega))
                         : 0.;
            f << std::scientific << std::setprecision(6)
              << aEdges[ia] << "," << aEdges[ia+1] << ","
              << eEdges[ie] << "," << eEdges[ie+1] << ","
              << val << "\n";
        }
    }
    f.close();
    G4cout << "[SteppingAction] Wrote " << fname << G4endl;
}
