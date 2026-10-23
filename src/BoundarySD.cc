// Compiled to nothing unless G4FLUKA_BOUNDARY_SD (Celeritas build): the
// batch build in build_g4v114.sh compiles every src/*.cc without defines.
#ifdef G4FLUKA_BOUNDARY_SD
#include "BoundarySD.hh"
#include "RunTagUtil.hh"
#include "SteppingAction.hh"

#include "G4Step.hh"
#include "G4Track.hh"
#include "G4SystemOfUnits.hh"

#include <cmath>

namespace {
// DSTREG's upstream face is the world plane z = 0; a step starting there
// began at the slab boundary (geometry tolerance is 1e-9 mm).
constexpr G4double kFaceTol = 1.e-6*mm;
}

BoundarySD::BoundarySD(const G4String& name) : G4VSensitiveDetector(name) {}

G4bool BoundarySD::ProcessHits(G4Step* step, G4TouchableHistory*)
{
    const G4StepPoint* pre = step->GetPreStepPoint();
    if (std::abs(pre->GetPosition().z()) > kFaceTol) return false;
    const G4ThreeVector& dir = pre->GetMomentumDirection();
    if (dir.z() <= 0.) return false;

    SteppingAction* sa = GetSteppingAction();
    if (!sa) return false;
    sa->ScoreExit(step->GetTrack()->GetParticleDefinition(), pre->GetKineticEnergy(), dir);
    return true;
}
#endif
