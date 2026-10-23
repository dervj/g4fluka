#pragma once
#ifdef G4FLUKA_BOUNDARY_SD
#include "G4VSensitiveDetector.hh"

class G4Step;

// ─────────────────────────────────────────────────────────────────
// BoundarySD -- slab-exit (USRBDX / USRYIELD) scoring as a sensitive
// detector on DSTREG, for the Celeritas build (G4FLUKA_CELERITAS).
//
// SteppingAction scores SLABREG -> DSTREG crossings from the crossing step,
// but tracks offloaded to Celeritas (e-/e+/gamma) never reach a user
// stepping action: Celeritas only calls sensitive detectors back, with a
// reconstructed G4Step. So the crossing is recognised from the other side,
// as a step in DSTREG that starts on its z = 0 face (the slab's downstream
// face) moving downstream, and its pre-step kinetic energy and direction --
// the same values the crossing step ends with -- go to
// SteppingAction::ScoreExit, which owns the spectra and their output.
// In a plain Geant4 run this reproduces SteppingAction's own boundary
// scoring exactly. Requires sd.ignore_zero_deposition = false in the
// Celeritas setup options (DSTREG is vacuum).
// ─────────────────────────────────────────────────────────────────
class BoundarySD : public G4VSensitiveDetector
{
public:
    explicit BoundarySD(const G4String& name);
    ~BoundarySD() override = default;

    G4bool ProcessHits(G4Step* step, G4TouchableHistory*) override;
};
#endif
