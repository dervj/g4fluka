#pragma once
#include "G4VSensitiveDetector.hh"
#include "G4Step.hh"
#include <vector>
#include <string>
#include <map>
#include <array>

class G4Track;

// ─────────────────────────────────────────────────────────────────
// MeshSD  – 3-D Cartesian mesh sensitive detector
//
// Replicates two FLUKA USRBIN cards on the SAME volume:
//
//  EdepSlab: ENERGY,  x[-100,100] y[-100,100] z[-THICK,0],  50×50×300 bins
//  NeutSlab: NEUTRON, x[-100,100] y[-100,100] z[-THICK,0], 100×100×105 bins
//
// A G4LogicalVolume can only carry ONE sensitive detector, so both grids
// (which use independent binnings) are scored by a single SD instance.
//
// Diagnostic (Handoff 4, W50 50 MeV neutron-flux Z-profile anomaly):
// alongside the existing (process-blind) NeutSlab track-length tally, also
// bucket that same neutron flux by the track's ORIGIN -- primary/transport,
// inelastic-secondary, or evaporation-like -- per z-bin, XY-integrated
// (same projection as NeutFlux_Zproj_*.csv). G4-only: FLUKA doesn't expose
// an equivalent creator-process breakdown, so this has no FLUKA-comparable
// counterpart and the existing native/interface/FLUKA ratio scoring above
// is untouched.
//
// Classification (see MeshSD.cc's ClassifyNeutronOrigin for the full
// rationale): every step of a given neutron TRACK gets the same category,
// since G4Track::GetCreatorProcess() and GetVertexKineticEnergy() are both
// fixed at the track's creation and don't change as it's transported
// (elastic scattering reuses the same track, it doesn't spawn a new one).
//   PrimaryTransport   -- no creator process (the beam neutron itself,
//                         possibly after one or more elastic scatters)
//   InelasticSecondary -- created by a *Inelastic process, vertex KE at
//                         or above the evaporation-heuristic threshold
//   EvaporationLike    -- created by a *Inelastic process, vertex KE
//                         below the threshold (evaporation/HP-continuum
//                         spectra peak at ~1-2 MeV for W; this is an
//                         energy-shape heuristic, NOT a literal
//                         G4Evaporation-model tag -- GetCreatorProcess()
//                         alone can't distinguish INC/cascade knock-on
//                         neutrons from evaporation-phase neutrons within
//                         the same neutronInelastic/protonInelastic
//                         process, so this project's usual pattern
//                         (energy-threshold split, as already used for the
//                         Below20MeV/Above20MeV photon cascade split in
//                         SteppingAction.cc) stands in for it)
//   Other              -- any other creator process (Decay,
//                         RadioactiveDecay, fission, ...) -- expected
//                         near-zero for a pure neutron beam on W
// ─────────────────────────────────────────────────────────────────

class MeshSD : public G4VSensitiveDetector
{
public:
    struct GridSpec {
        G4double xmin, xmax; G4int nx;
        G4double ymin, ymax; G4int ny;
        G4double zmin, zmax; G4int nz;
    };

    MeshSD(const G4String& name,
           const GridSpec& edepGrid,
           const GridSpec& neutGrid);
    ~MeshSD() override;

    void   Initialize(G4HCofThisEvent*) override {}
    G4bool ProcessHits(G4Step* step, G4TouchableHistory*) override;
    void   EndOfEvent(G4HCofThisEvent*) override {}

    void Reset();
    // Write Z-projections (XY-integrated) of both grids to CSV
    void Save(const std::string& tag, double nprimaries) const;  // NumPrimaries()

private:
    struct Grid {
        GridSpec spec;
        G4double dx, dy, dz;
        std::vector<double> data;
        // Distributes totalValue across the z bins spanned by [z1,z2] (any order),
        // weighted by each bin's fractional overlap with that z range. x,y bin
        // is fixed at the given (x,y) since SaveZProjection integrates over it anyway.
        void AddAlongZ(G4double x, G4double y, G4double z1, G4double z2, G4double totalValue);
        void SaveZProjection(const std::string& fname, const std::string& particleTag,
                              double norm) const;
    };

    Grid fEdep;
    Grid fNeut;
    // prompt-only z profiles (no ground-state radioactive-decay
    // descendants; TrackingAction.hh): EdepPrompt_Zproj / NeutFluxPrompt_Zproj
    Grid fEdepPrompt;
    Grid fNeutPrompt;

    // W decay/Edep check (phase0/W_DECAY_EDEP.md): slab energy deposit split
    // by the step's post-step global time (<1 us, 1 us-1 s, 1 s-1 h, >1 h),
    // so prompt-only scoring can be a time cut instead of RadioactiveDecay
    // off; and RadioactiveDecay steps by decaying nuclide (count, time sum).
    std::array<double, 4> fEdepTime{};
    std::map<std::string, std::array<double, 2>> fDecays;
    void WriteEdepTimeCSV(const std::string& fname, double norm) const;

    // Diagnostic (Handoff 4): one Z-only Grid per origin category (nx=ny=1,
    // same x/y bounds and z binning as fNeut -- reuses fNeut's own
    // AddAlongZ/SaveZProjection overlap-apportionment logic unmodified;
    // see MeshSD.hh header note above and MeshSD.cc for category defs).
    std::map<std::string, Grid> fNeutByOrigin;
    void WriteByOriginCSV(const std::string& fname, double energyMeV, double norm) const;
    static std::string ClassifyNeutronOrigin(const G4Track* track);

    // Diagnostic (raw creator-process breakdown, esp. of the "Other" category):
    // GLOBAL (not per-z, unlike fNeutByOrigin) track-length flux by the raw
    // G4Track::GetCreatorProcess() name -- "<primary>" sentinel for no creator
    // process. Same idiom as SteppingAction's PhotOriginDetail_*.csv (summary
    // category + raw-process detail pair) but for the neutron origin tagging.
    std::map<std::string, double> fNeutOriginDetail;
    void WriteOriginDetailCSV(const std::string& fname, double norm) const;

    static Grid MakeGrid(const GridSpec& spec);
};
