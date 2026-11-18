#ifndef TrackingAction_h
#define TrackingAction_h 1

#include "G4UserTrackingAction.hh"
#include <unordered_map>

// Prompt/delayed tagging for the unified matched configuration
// (phase0/W_DECAY_EDEP.md): RadioactiveDecay stays ON in the physics, and
// the scorers decide what is "prompt" by decay type, not by time.
//
// A track is DELAYED if it descends from a RadioactiveDecay of a
// ground-state nucleus (beta-, beta+, EC, alpha: 11C/10C in BPE,
// 185W/187W/181W in W), including the daughter's excited levels and
// everything those produce. Decays of excited states (isomeric
// transitions such as 183mW 5.3 s, 185mW 100 s, and the sub-us levels the
// HP capture cascade leaves to RadioactiveDecay) stay PROMPT, as in the
// FLUKA reference (no RADDECAY), whose capture cascade emits them
// promptly. Everything else is prompt.
//
// The flag is inherited parent -> child per event; serial run manager only.
class TrackingAction : public G4UserTrackingAction
{
public:
    void PreUserTrackingAction(const G4Track* track) override;
    void PostUserTrackingAction(const G4Track* track) override;

    // Is the track currently being stepped delayed?
    static bool CurrentTrackDelayed() { return fCurrentDelayed; }
    // Would this (not yet tracked) track be delayed? Same rule as
    // PreUserTrackingAction; used by the Celeritas router, which decides
    // before tracking starts.
    static bool WouldBeDelayed(const G4Track* track);

private:
    // track ID -> whether its secondaries are delayed
    static std::unordered_map<int, bool> fChildDelayed;
    static bool fCurrentDelayed;
};

#endif
