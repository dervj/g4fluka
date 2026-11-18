#include "EventAction.hh"
#include "RunTagUtil.hh"
#include "SteppingAction.hh"
#include "MeshSD.hh"
#include "TimingBreakdown.hh"

#include "G4Event.hh"
#include "G4RunManager.hh"

EventAction::EventAction() {}
EventAction::~EventAction() {}

void EventAction::BeginOfEventAction(const G4Event*)
{
    if (TimingBreakdown::Enabled()) TimingBreakdown::Instance().BeginEvent();
}

void EventAction::EndOfEventAction(const G4Event* event)
{
    if (TimingBreakdown::Enabled()) TimingBreakdown::Instance().EndEvent();

    // CPU-timing benchmark: warm-rate mark after the first 10% of events (at
    // least one event: runs with many primaries per event have few events).
    G4int evtNo = event->GetEventID();
    const G4int nToBeProcessed = G4RunManager::GetRunManager()->GetNumberOfEventsToBeProcessed();
    const G4int nMark = nToBeProcessed / 10 > 0 ? nToBeProcessed / 10 : 1;
    if (evtNo + 1 == nMark && nToBeProcessed > 1) RunTimer::Instance().MarkWarm(evtNo + 1);

    // Progress printout + checkpoint every 50k events.
    if (evtNo > 0 && evtNo % 50000 == 0) {
        G4cout << ">>> Event " << evtNo << G4endl;

        // Mid-run checkpoint: flush the current accumulated results to CSV
        // so a killed/disconnected run (session teardown, terminal drop --
        // has happened repeatedly with the long tungsten W50 points) leaves
        // a usable partial-statistics result behind instead of nothing.
        // Safe to call here: SteppingAction::Save()/MeshSD::Save() are pure
        // dump-the-live-accumulators-to-file calls (no Reset() involved),
        // so calling them mid-run doesn't disturb the ongoing accumulation
        // -- the natural EndOfRunAction call still fires at the end with
        // the full event count and simply overwrites these files with the
        // complete-statistics result. Each checkpoint overwrites the
        // previous one (same tag/filenames), so only the most recent
        // checkpoint's disk footprint matters.
        //
        // Normalization note: SteppingAction::Save() reads the event count
        // via G4Run::GetNumberOfEvent(), which G4RunManager increments via
        // RecordEvent() AFTER EndOfEventAction returns for a given event --
        // so a checkpoint here normalizes by (evtNo - 1) rather than evtNo.
        // A 1-event offset at a 50k-event checkpoint is a ~2e-5 relative
        // effect, well under statistical noise; not worth complicating the
        // Save() API to close.
        SteppingAction* sa = GetSteppingAction();
        MeshSD* sdSlab = GetSlabMeshSD();
        if (sa || sdSlab) {
            std::string tag = BuildRunTag();
            if (sa) sa->Save(tag);
            if (sdSlab) sdSlab->Save(tag, NumPrimaries(long(evtNo)));
        }
    }
}
