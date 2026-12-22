#include "RunAction.hh"
#include "RunTagUtil.hh"
#include "SteppingAction.hh"
#include "MeshSD.hh"
#include "TimingBreakdown.hh"
#include "BeamlineMode.hh"

#include "G4Run.hh"
#ifdef G4FLUKA_CELERITAS
#include "CelerRouter.hh"
#endif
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

    // CPU-timing benchmark: physics tables are built by now, so the
    // event-loop clock starts here (see TimingBreakdown.hh).
    if (TimingBreakdown::Enabled()) TimingBreakdown::Instance().Reset();
#ifdef G4FLUKA_CELERITAS
    // After Celeritas's begin-of-run tracking-manager check (CelerRouter.hh)
    CelerRouter::Install();
#endif
    if (BeamlineMode::Enabled()) BeamlineMode::BeginRun();
    RunTimer::Instance().BeginRun();
}

void RunAction::EndOfRunAction(const G4Run* run)
{
    std::string tag = BuildRunTag();
#ifdef G4FLUKA_CELERITAS
    CelerRouter::Uninstall();
#endif

    // Stop the event-loop clock before any CSV writing.
    RunTimer::Instance().EndRun(tag, run->GetNumberOfEvent());
    if (TimingBreakdown::Enabled()) TimingBreakdown::Instance().Save(tag, run->GetNumberOfEvent());
    if (BeamlineMode::Enabled()) BeamlineMode::EndRun(tag);

    SteppingAction* sa = GetSteppingAction();
    if (sa) sa->Save(tag);

    // Save mesh SD (scores both Edep and NeutFlux grids)
    MeshSD* sdSlab = GetSlabMeshSD();
    if (sdSlab) sdSlab->Save(tag, NumPrimaries(run));  // events x /beam/perEvent
}
