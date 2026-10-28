#include "TrackingAction.hh"
#include "G4Track.hh"
#include "G4Step.hh"
#include "G4StepPoint.hh"
#include "G4VProcess.hh"
#include "G4Ions.hh"
#include "G4SystemOfUnits.hh"

bool TrackingAction::fCurrentDelayed = false;

void TrackingAction::PreUserTrackingAction(const G4Track* track)
{
    const int parent = track->GetParentID();
    if (parent == 0) {
        // primary: a new event
        fChildDelayed.clear();
        fCurrentDelayed = false;
        return;
    }
    auto it = fChildDelayed.find(parent);
    fCurrentDelayed = (it != fChildDelayed.end() && it->second);
}

void TrackingAction::PostUserTrackingAction(const G4Track* track)
{
    bool child = fCurrentDelayed;
    if (!child) {
        const G4VProcess* last = track->GetStep()
            ? track->GetStep()->GetPostStepPoint()->GetProcessDefinedStep() : nullptr;
        if (last && last->GetProcessName() == "RadioactiveDecay") {
            const auto* ion = dynamic_cast<const G4Ions*>(track->GetParticleDefinition());
            // ground state: beta/EC/alpha decay -> products delayed;
            // excited state: isomeric transition -> products prompt
            child = ion && ion->GetExcitationEnergy() < 1.*eV;
        }
    }
    fChildDelayed[track->GetTrackID()] = child;
}
