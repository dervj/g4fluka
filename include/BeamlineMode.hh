#pragma once
// BeamlineMode -- g4fluka on the MuColl lattice v0.8 beamline + nozzles, with
// the FLUKA BIB source (g4fluka/phase0/CELERITAS_BIB_LOG.md Q21). Enabled by
// G4FLUKA_BEAMLINE_GDML; the physics list and all other g4fluka switches are
// unchanged. Run-time settings (environment):
//   G4FLUKA_BEAMLINE_GDML      repaired lattice GDML (lattice_fix/), required
//   G4FLUKA_BEAMLINE_FIELD     field table (beamline/field_table.txt); "none"
//                              = no magnetic field (default: none, warned)
//   G4FLUKA_BEAMLINE_TRAJ      TRAJb.dat (Daniele's package), required
//   G4FLUKA_BEAMLINE_MUON      mu+ (default) or mu-
//   G4FLUKA_BEAMLINE_PEREVENT  muon decays per event (default 1); sets
//                              PrimaryGeneratorAction::PerEvent() so the
//                              per-primary normalisation stays right
//   G4FLUKA_BEAMLINE_SCORE     region whose entries are recorded (default
//                              DET_LAT, the detector black hole; FLUKA's
//                              MGDRAW used DET_BH, absent from this input)
//   G4FLUKA_BEAMLINE_TIMING=1  per-step wall time by pre-step logical volume
//                              (and its material) and particle class (e+-/gamma
//                              split at the router thresholds 6/6/5 MeV)
//   G4FLUKA_BEAMLINE_DUMP_S    wall seconds between BIB_time snapshots and
//                              hit/decay file flushes (default 60; 0 = end only)
//   G4FLUKA_BEAMLINE_MULTIUNION  union (default): rebuild each G4MultiUnion
//                              region solid as a G4UnionSolid chain (G4MultiUnion
//                              DistanceToOut can loop forever on overlapping
//                              zones with a shared surface); keep = as read
//   G4FLUKA_BEAMLINE_PRIMARIES=<csv>  replay decay products from a list
//                              (beamline/source_test output) instead of
//                              sampling; G4FLUKA_BEAMLINE_PRIM_OFFSET = first
//                              line (default 0). FLUKA twin: yieldgap/source_list.f
//   G4FLUKA_BEAMLINE_FIRSTHIT=1  kill every track on its first step from vacuum
//                              into material, writing BIB_firsthit_*.csv
//                              (showers off; SR mechanism test)
//   G4FLUKA_BEAMLINE_STUCKKILL=N kill a track after N consecutive steps < 1e-6 mm
//                              (avoids the navigator overlap check on stuck tracks)
//   G4FLUKA_BEAMLINE_ORIGIN=1  creation vertex/energy/volume/creator of every
//                              scored entry, BIB_origin_*.csv (same order as BIB_hits)
//   G4FLUKA_BEAMLINE_SYNRAD=1  synchrotron radiation (BeamlineSynRad.hh);
//                              per-event photon summary in BIB_synrad_*.csv
//   G4FLUKA_BEAMLINE_CUTS=<file>  per-region gamma/e-/e+ transport thresholds
//                              (FLUKA EMFCUT twin; BeamlineCuts.hh), Geant4 and Celeritas
//   G4FLUKA_BEAMLINE_BLACKHOLES=<glob>,...  FlukaRegion globs that are the black
//                              holes instead of the GDML FlukaBlackHole=1 volumes
//                              ('+' prefix: in addition to them)
//   G4FLUKA_BEAMLINE_TRACE=N   write the first N steps to BIB_trace.csv
//                              (flushed per step; geometry debugging; positions mm,
//                              energy MeV, last field = G4StepStatus)
// Geometry: every volume with GDML aux FlukaBlackHole=1 (or matching
// G4FLUKA_BEAMLINE_BLACKHOLES) kills tracks that enter it (FLUKA BLCKHOLE);
// entries into the scored region are written first.
// Celeritas (CPU build, CELER_DISABLE unset): a Celeritas action kills its
// tracks inside the black holes, and a sensitive detector on the scored volume
// writes their entries to BIB_hits (decay 0 with one decay per event, else -1;
// parent pdg 0; prompt 1); photons below G4FLUKA_GAMMACUT_KEV are not written,
// as Geant4 kills them. The solenoid field goes to Celeritas as a uniform field
// over its volumes; quads and dipoles are field-free there (CelerBeamline.hh).
// Outputs (run directory, tag BIB_<muon>):
//   BIB_hits_<tag>.csv    one row per entry: event, decay, pdg, parent pdg,
//                         Ekin [GeV], x y z [cm], direction cosines, time [ns]
//                         relative to the bunch crossing, prompt flag
//                         (FLUKA MGDRAW: JTRACK, JMOTHE, ETRACK-AM, XSCO...,
//                         CXTRCK..., ATRACK+AGESAMP-AGECROS)
//   BIB_decays_<tag>.csv  event, decay, decay point, s, muon age, e+- Ekin
//   BIB_time_<tag>.csv    (timing on) volume, material, class, seconds, steps
#include "TrackingAction.hh"

#include "G4ThreeVector.hh"
#include "G4UserSteppingAction.hh"
#include "G4VUserDetectorConstruction.hh"
#include "G4VUserPrimaryGeneratorAction.hh"

#include <chrono>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <unordered_map>
#include <vector>

class BibSource;
class G4GDMLParser;
class G4LogicalVolume;

namespace BeamlineMode
{
bool Enabled();
std::string Tag();
void BeginRun();
void EndRun(const std::string& tag);
// For Celeritas (CelerBeamline.hh): the FLUKA black-hole volumes, the solenoid
// as a uniform field (tesla, global frame) over its volumes (false without a
// field table or CONSTANT field), and the count of entries written by the
// Celeritas-side entry SD.
std::vector<const G4LogicalVolume*> BlackHoleVolumes();
bool SolenoidForCeleritas(G4ThreeVector& B, std::vector<const G4LogicalVolume*>& lvs);
void ReportCelerEntries();
}  // namespace BeamlineMode

class BeamlineDetector final : public G4VUserDetectorConstruction
{
public:
    G4VPhysicalVolume* Construct() override;
    void ConstructSDandField() override;
};

class BeamlinePrimaryGenerator final : public G4VUserPrimaryGeneratorAction
{
public:
    BeamlinePrimaryGenerator();
    ~BeamlinePrimaryGenerator() override;
    void GeneratePrimaries(G4Event* evt) override;

private:
    struct ListPrimary { double s, x, y, z, age, t_ns; int pdg; double ekin, dx, dy, dz; };  // cm, s, ns, GeV
    std::unique_ptr<BibSource> fSource;
    std::vector<ListPrimary> fList;
    long fOffset = 0;
    int fPerEvent = 1;
};

class BeamlineTrackingAction final : public TrackingAction
{
public:
    void PreUserTrackingAction(const G4Track* track) override;
};

class BeamlineSteppingAction final : public G4UserSteppingAction
{
public:
    BeamlineSteppingAction();
    void UserSteppingAction(const G4Step* step) override;
};
