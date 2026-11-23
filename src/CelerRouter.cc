// Compiled to nothing unless G4FLUKA_CELERITAS (the other builds compile
// every src/*.cc without that define). See include/CelerRouter.hh.
#ifdef G4FLUKA_CELERITAS
#include "CelerRouter.hh"
#include "TrackingAction.hh"

#include "G4Electron.hh"
#include "G4EventManager.hh"
#include "G4Gamma.hh"
#include "G4Positron.hh"
#include "G4ProcessManager.hh"
#include "G4StackManager.hh"
#include "G4SteppingManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4TrackingManager.hh"
#include "G4UserTrackingAction.hh"
#include "G4ios.hh"

#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

namespace
{
// [particle][celeritas, geant4, demoted]; serial run manager only
std::array<std::array<long long, 3>, 3> gCount{};
// [particle] kinetic energy (MeV) handed to Celeritas (fresh + demoted); it
// never comes back, so this is what Celeritas deposits or lets escape
std::array<double, 3> gEnergyToCeler{};
const char* const kNames[3] = {"gamma", "e-", "e+"};

int Index(const G4ParticleDefinition* pd)
{
    if (pd == G4Gamma::Definition()) return 0;
    if (pd == G4Electron::Definition()) return 1;
    return 2;
}

std::array<double, 3> Thresholds()
{
    std::array<double, 3> t{6.0, 6.0, 5.0};  // CelerRouter.hh
    if (const char* env = std::getenv("G4FLUKA_CELER_ROUTE_MEV")) {
        double g, e, p;
        if (std::sscanf(env, "%lf,%lf,%lf", &g, &e, &p) == 3) t = {g, e, p};
        else G4cerr << "g4fluka: ignoring malformed G4FLUKA_CELER_ROUTE_MEV=" << env << G4endl;
    }
    return t;
}
}  // namespace

CelerRouter::CelerRouter(G4VTrackingManager* celer, double thresholdMeV)
    : fCeler(celer), fThreshold(thresholdMeV * MeV)
{}

void CelerRouter::HandOverOneTrack(G4Track* track)
{
    const bool delayed = TrackingAction::WouldBeDelayed(track);
    const int ip = Index(track->GetParticleDefinition());
    if (!delayed && track->GetKineticEnergy() < fThreshold) {
        ++gCount[ip][0];
        gEnergyToCeler[ip] += track->GetKineticEnergy() / MeV;
        fCeler->HandOverOneTrack(track);  // Celeritas takes ownership
        return;
    }
    ++gCount[ip][1];
    TrackInGeant4(track, delayed);
}

// Geant4's own track loop (G4TrackingManager::ProcessOneTrack, as in
// examples/extended/runAndEvent/RE07), plus the demotion check.
void CelerRouter::TrackInGeant4(G4Track* track, bool delayed)
{
    G4EventManager* em = G4EventManager::GetEventManager();
    G4TrackingManager* tm = em->GetTrackingManager();
    G4SteppingManager* sm = tm->GetSteppingManager();
    G4TrackVector* secondaries = tm->GimmeSecondaries();
    for (auto* s : *secondaries) delete s;
    secondaries->clear();

    sm->SetInitialStep(track);
    G4UserTrackingAction* uta = tm->GetUserTrackingAction();
    if (uta) uta->PreUserTrackingAction(track);
    sm->GetProcessNumber();
    track->SetStep(sm->GetStep());
    G4ProcessManager* pm = track->GetDefinition()->GetProcessManager();
    pm->StartTracking(track);

    while (track->GetTrackStatus() == fAlive || track->GetTrackStatus() == fStopButAlive) {
        track->IncrementCurrentStepNumber();
        sm->Stepping();
        if (!delayed && track->GetTrackStatus() == fAlive && track->GetKineticEnergy() < fThreshold) {
            // Below threshold: hand to Celeritas on the next pop. The post-step
            // touchable becomes current, as Geant4 does at the next step.
            track->SetTouchableHandle(track->GetNextTouchableHandle());
            track->SetTrackStatus(fSuspend);
        }
    }

    pm->EndTracking();
    if (uta) uta->PostUserTrackingAction(track);
    em->StackTracks(secondaries);

    if (track->GetTrackStatus() == fSuspend) {
        ++gCount[Index(track->GetParticleDefinition())][2];
        track->SetTrackStatus(fAlive);
        em->GetStackManager()->PushOneTrack(track);
    } else {
        delete track;
    }
}

void CelerRouter::Report()
{
    const auto t = Thresholds();
    G4cout << "[celer-router] thresholds (MeV): gamma " << t[0] << ", e- " << t[1] << ", e+ " << t[2]
           << G4endl;
    for (int i = 0; i < 3; ++i)
        G4cout << "[celer-router] " << kNames[i] << ": to_celeritas " << gCount[i][0]
               << " geant4_tracked " << gCount[i][1] << " demoted " << gCount[i][2]
               << " energy_to_celeritas_MeV " << gEnergyToCeler[i] << G4endl;
}

bool CelerRouter::Enabled()
{
    const char* env = std::getenv("G4FLUKA_CELER_ROUTE");
    return !(env && std::strcmp(env, "off") == 0);
}

namespace
{
G4ParticleDefinition* Particle(int i)
{
    if (i == 0) return G4Gamma::Definition();
    if (i == 1) return G4Electron::Definition();
    return G4Positron::Definition();
}
CelerRouter* gRouter[3] = {nullptr, nullptr, nullptr};
G4VTrackingManager* gCelerTM[3] = {nullptr, nullptr, nullptr};
}  // namespace

void CelerRouter::Install()
{
    if (!Enabled()) return;
    const auto t = Thresholds();
    int n = 0;
    for (int i = 0; i < 3; ++i) {
        G4ParticleDefinition* pd = Particle(i);
        G4VTrackingManager* tm = pd->GetTrackingManager();
        if (!tm || tm == gRouter[i]) continue;  // Celeritas disabled, or installed
        if (!gRouter[i] || gCelerTM[i] != tm) {
            delete gRouter[i];
            gRouter[i] = new CelerRouter(tm, t[i]);
            gCelerTM[i] = tm;
        }
        pd->SetTrackingManager(gRouter[i]);
        ++n;
    }
    if (n > 0)
        G4cout << "\n*** g4fluka: celer-router active -- e-/e+/gamma to Celeritas only below "
               << t[0] << " / " << t[1] << " / " << t[2] << " MeV (gamma / e- / e+), prompt only ***\n"
               << G4endl;
}

void CelerRouter::Uninstall()
{
    for (int i = 0; i < 3; ++i) {
        G4ParticleDefinition* pd = Particle(i);
        if (gRouter[i] && pd->GetTrackingManager() == gRouter[i]) pd->SetTrackingManager(gCelerTM[i]);
    }
}
#endif
