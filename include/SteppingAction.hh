#pragma once
#include "G4UserSteppingAction.hh"
#include "globals.hh"
#include <vector>
#include <string>
#include <map>
#include <utility>

class DetectorConstruction;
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

private:
    const DetectorConstruction* fDet;

    // Energy bin edges (log-spaced, built once)
    std::vector<double> fNeutBins;   // 101 edges, 1e-9 GeV → 0.5 GeV
    std::vector<double> fCharBins;   // 101 edges, 1e-4 GeV → 0.5 GeV
    std::vector<double> fAnglBins;   // 19 edges,  0° → 180°

    // Accumulators [iAngle][iEnergy]  – for YldNeut
    std::vector<std::vector<double>> fYldNeut;
    // 1-D spectra [iEnergy]
    std::vector<double> fBdxNeut;
    std::vector<double> fBdxProt;
    std::vector<double> fBdxPhot;
    std::vector<double> fBdxCHad;
    std::vector<double> fBdxElec;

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

    // Helpers
    int  FindBin(const std::vector<double>& edges, double val) const;
    void WriteCSV(const std::string& filename,
                  const std::vector<double>& edges,
                  const std::vector<double>& counts,
                  double norm) const;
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

    G4double fSlabExitZ = 0.;   // z position of slab downstream face (cm)
    G4int    fNevents   = 0;
};
