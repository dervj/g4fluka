#pragma once
#include <string>

// ─────────────────────────────────────────────────────────────────
// RunTagUtil -- shared helpers for building the per-run output tag
// (material_thickness_energy, e.g. "G4_W_50cm_200MeV") and for reaching
// the current run's SteppingAction/MeshSD instances.
//
// Originally private statics inside RunAction.cc (which calls these at
// EndOfRunAction to do the *final* Save()). Factored out here so
// EventAction can call the exact same tag/lookup logic for mid-run
// checkpointing (see EventAction.cc) -- both call sites must agree on the
// tag or a checkpoint and the final save would write to different
// filenames.
// ─────────────────────────────────────────────────────────────────

class SteppingAction;
class MeshSD;
class G4Run;

std::string BuildRunTag();
SteppingAction* GetSteppingAction();
MeshSD* GetSlabMeshSD();

// Number of primaries in the run so far = events x /beam/perEvent: the
// per-primary normalisation of every tally (1 when run is null).
double NumPrimaries(const G4Run* run);
double NumPrimaries(long nevents);
