#pragma once
// CelerBeamline -- what Celeritas needs to run the beamline + nozzles BIB setup
// (BeamlineMode.hh; phase0/CELERITAS_BIB_LOG.md Q30+). Celeritas build only
// (G4FLUKA_CELERITAS); nothing here acts when CELER_DISABLE is set or outside
// beamline mode, so those runs are unchanged.
//
// * Black holes. Celeritas 0.7 has no "kill in volume" option, and the
//   stepping action that kills Geant4 tracks entering the 7 FLUKA black holes
//   never sees a Celeritas track. A Celeritas step action (order user_pre,
//   added through SetupOptions::add_user_actions) applies the tracking cut to
//   every alive track whose current volume is a black hole: the along-step
//   action is cleared and the post-step action set to the tracking cut, so the
//   track is killed in the first step it starts inside the volume, with zero
//   step length. The same action applies the region thresholds of
//   BeamlineCuts.hh (kill when the kinetic energy is below the volume's value),
//   one table: black holes are rows with an infinite threshold
//   (CelerBlackHole.hh). Host and, in a CUDA build, device (CelerBeamline.cu).
// * DET_LAT entries. The pre-step point of that first step is the entry point
//   (energy, position, direction, time), i.e. what BeamlineSteppingAction
//   writes for a Geant4 track at its crossing step. BeamlineMode attaches a
//   sensitive detector to the scored volume that writes the same BIB_hits row
//   from it (BeamlineMode::AttachCelerEntrySD).
// * Field. The 5 T solenoid is CONSTANT over the IP100 lattice cell, so it is
//   represented exactly by a uniform field restricted to the field-flagged
//   volumes inside that cell (BeamlineMode::SolenoidForCeleritas). Quad and
//   dipole fields are not representable without covfie: Celeritas transports
//   its tracks field-free there.
#ifdef G4FLUKA_CELERITAS
#include <vector>

class G4LogicalVolume;
namespace celeritas
{
class CoreParams;
}

namespace CelerBeamline
{
// beamline mode and Celeritas not disabled (CELER_DISABLE / CELER_KILL_OFFLOAD)
bool Active();
// SetupOptions::add_user_actions callback: inserts the black-hole action
void AddUserActions(const celeritas::CoreParams& params);
// kills by volume, printed at the end of the job
void Report();
}  // namespace CelerBeamline
#endif
