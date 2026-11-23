#pragma once
// Per-track routing between Celeritas and Geant4 for e-/e+/gamma
// (Celeritas build only, G4FLUKA_CELERITAS; see phase0/CELERITAS.md).
//
// Celeritas 0.7 transports only EM processes and cannot hand a track back to
// Geant4, so photo- and electro-nuclear are silently lost for every track it
// receives (and for everything those tracks produce). The router sits in
// front of Celeritas's tracking manager and decides once per track, at
// HandOverOneTrack:
//   * prompt track below its particle threshold  -> Celeritas
//   * otherwise (above threshold, or delayed)    -> stepped here by Geant4
// A Geant4-stepped prompt track that falls below its threshold is suspended
// and pushed back on the stack (same G4Track, same ID); Geant4 hands it over
// again and it then goes to Celeritas. Delayed tracks (TrackingAction.hh)
// never go to Celeritas, so every hit Celeritas reports is prompt.
//
// Default thresholds (threshold scan, CELERITAS.md 2026-11-23): gamma and
// e- < 6 MeV, e+ < 5 MeV. FLUKA photonuclear made no photoneutron from a
// photon below 6.31 MeV in any paper-grid W or BPE run (W (gamma,n)
// threshold 6.2 MeV), so no photon Celeritas receives could have made one;
// bremsstrahlung photons stay below the electron energy and in-flight
// annihilation photons below about T + 1 MeV. Measured on gamma 200 MeV, W
// 50 cm: n flux 0.989 +- 0.025 of Geant4, Edep 1.000; H100 speed-up x19.3
// vs x13.6 at the earlier 1.8/1.8/0.8 MeV default.
// Installation: Celeritas checks at the start of each run (GeomClosed state
// change, before the user BeginOfRunAction) that every offloaded particle's
// tracking manager is its own final TrackingManager class, so the router is
// installed in RunAction::BeginOfRunAction, after that check, and removed
// again in EndOfRunAction.
// Runtime: G4FLUKA_CELER_ROUTE=off disables the router (everything
// offloaded, as before); G4FLUKA_CELER_ROUTE_MEV="g,e-,e+" overrides the
// thresholds.
#ifdef G4FLUKA_CELERITAS
#include "G4VTrackingManager.hh"

class G4ParticleDefinition;

class CelerRouter final : public G4VTrackingManager
{
public:
    CelerRouter(G4VTrackingManager* celer, double thresholdMeV);

    void PreparePhysicsTable(const G4ParticleDefinition& p) override { fCeler->PreparePhysicsTable(p); }
    void BuildPhysicsTable(const G4ParticleDefinition& p) override { fCeler->BuildPhysicsTable(p); }
    void HandOverOneTrack(G4Track* track) override;
    void FlushEvent() override { fCeler->FlushEvent(); }

    // Wrap / unwrap the tracking managers Celeritas installed on e-, e+,
    // gamma (none when CELER_DISABLE=1: then nothing happens).
    static void Install();
    static void Uninstall();
    // false if G4FLUKA_CELER_ROUTE=off
    static bool Enabled();
    // Routing statistics over the job: tracks handed to Celeritas, tracks
    // stepped in Geant4, and of those the ones demoted to Celeritas.
    static void Report();

private:
    void TrackInGeant4(G4Track* track, bool delayed);

    G4VTrackingManager* fCeler;
    double fThreshold;  // internal energy units
};

#endif
