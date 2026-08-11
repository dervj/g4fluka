#include "RunAction.hh"
#include "RunTagUtil.hh"
#include "SteppingAction.hh"
#include "MeshSD.hh"

#include "G4Run.hh"
#include "G4UImanager.hh"

// GetSteppingAction()/GetSlabMeshSD()/BuildRunTag() live in RunTagUtil.cc,
// shared with EventAction's mid-run checkpointing (see EventAction.cc) --
// both call sites must build the identical tag or a checkpoint and the
// final Save() would land in different files.

RunAction::RunAction() {}
RunAction::~RunAction() {}

void RunAction::BeginOfRunAction(const G4Run*)
{
    SteppingAction* sa = GetSteppingAction();
    if (sa) sa->Reset();

    // Scan macros issue multiple /run/beamOn calls in one process; the mesh
    // must be cleared each time or successive energy points accumulate.
    MeshSD* sdSlab = GetSlabMeshSD();
    if (sdSlab) sdSlab->Reset();
}

void RunAction::EndOfRunAction(const G4Run* run)
{
    std::string tag = BuildRunTag();

    SteppingAction* sa = GetSteppingAction();
    if (sa) sa->Save(tag);

    // Save mesh SD (scores both Edep and NeutFlux grids)
    int nev = run->GetNumberOfEvent();
    MeshSD* sdSlab = GetSlabMeshSD();
    if (sdSlab) sdSlab->Save(tag, nev);
}
