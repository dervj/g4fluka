#include "SteppingAction.hh"
#include "DetectorConstruction.hh"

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
#include "G4KaonPlus.hh"
#include "G4KaonMinus.hh"
#include "G4SystemOfUnits.hh"
#include "G4RunManager.hh"
#include "G4Run.hh"
#include "G4VProcess.hh"
#include "G4VUserTrackInformation.hh"

#include <cmath>
#include <fstream>
#include <iomanip>
#include <algorithm>
#include <sstream>
#include <set>
#include <map>
#include <utility>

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
    explicit NeutronKEInfo(G4double neutronKE) : fNeutronKE(neutronKE) {}
    G4double GetNeutronKE() const { return fNeutronKE; }
private:
    G4double fNeutronKE;
};
}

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
    // Diagnostic: raw cosTheta histogram, log-spaced 1e-6 -> 1 (60 bins).
    fCosBins = LogEdges(1.e-6, 1.0, 60);

    Reset();
}

SteppingAction::~SteppingAction() {}

void SteppingAction::Reset()
{
    fBdxNeut.assign(100, 0.);
    fBdxProt.assign(100, 0.);
    fBdxPhot.assign(100, 0.);
    fBdxCHad.assign(100, 0.);
    fBdxElec.assign(100, 0.);

    fYldNeut.assign(18, std::vector<double>(100, 0.));
    // (for yield: 18 angle bins × 100 energy bins matching BdxNeut range)

    fCosPhot.assign(60, 0.);
    fCosElec.assign(60, 0.);
    fCosUnderflowPhot = 0.;
    fCosUnderflowElec = 0.;

    fPhotOrigin.clear();

    fPhotNeutronKESplit.clear();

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
                const std::vector<const G4Track*>* secondaries =
                    step->GetSecondaryInCurrentStep();
                if (secondaries) {
                    for (const G4Track* sec : *secondaries) {
                        if (sec->GetParticleDefinition() == G4Gamma::Definition()) {
                            sec->SetUserInformation(new NeutronKEInfo(neutronKE));
                        }
                    }
                }
            }
        }
    }

    // Only score at boundary crossings
    G4StepPoint* postPt = step->GetPostStepPoint();
    if (postPt->GetStepStatus() != fGeomBoundary) return;

    G4StepPoint* prePt = step->GetPreStepPoint();
    const G4VPhysicalVolume* preVol  = prePt->GetPhysicalVolume();
    const G4VPhysicalVolume* postVol = postPt->GetPhysicalVolume();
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
        }
    }
    // ── BdxProt ──────────────────────────────────────────────────
    else if (pdef == G4Proton::Definition()) {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) fBdxProt[ib] += w;
    }
    // ── BdxPhot ──────────────────────────────────────────────────
    else if (pdef == G4Gamma::Definition()) {
        int ib = FindBin(fCharBins, eGeV);
        if (ib >= 0) {
            fBdxPhot[ib] += w;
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
            }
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
            fillCosHist(fCosElec, fCosUnderflowElec, cosTheta);
        }
    }
}

// ─────────────────────────────────────────────────────────────────
// Save results: normalise per primary, per cm² (area=40000 cm²),
//               per GeV (bin width), consistent with FLUKA USRBDX Φ1
// ─────────────────────────────────────────────────────────────────
void SteppingAction::Save(const std::string& tag)
{
    // Get number of events from run manager
    const G4Run* run = G4RunManager::GetRunManager()->GetCurrentRun();
    double N = run ? (double)run->GetNumberOfEvent() : 1.;
    double area_cm2 = 40000.;   // 200×200 cm² (FLUKA USRBDX Area)

    WriteCSV("BdxNeut_" + tag + ".csv", fNeutBins, fBdxNeut, N * area_cm2);
    WriteCSV("BdxProt_" + tag + ".csv", fCharBins, fBdxProt, N * area_cm2);
    WriteCSV("BdxPhot_" + tag + ".csv", fCharBins, fBdxPhot, N * area_cm2);
    WriteCSV("BdxCHad_" + tag + ".csv", fCharBins, fBdxCHad, N * area_cm2);
    WriteCSV("BdxElec_" + tag + ".csv", fCharBins, fBdxElec, N * area_cm2);
    Write2DCSV("YldNeut_" + tag + ".csv", fNeutBins, fAnglBins, fYldNeut, N);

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
}

void SteppingAction::WriteCSV(const std::string& fname,
                               const std::vector<double>& edges,
                               const std::vector<double>& counts,
                               double norm) const
{
    std::ofstream f(fname);
    f << "# Elow_GeV,Ehigh_GeV,dPhi_dE_per_primary_per_cm2_per_GeV\n";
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
