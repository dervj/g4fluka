#pragma once
// KillBelow -- timing diagnostic that mimics what the CelerRouter takes off
// the CPU (celeritas/validation/offload/run_tbkill.sh, 2026-11-24).
//
// G4FLUKA_KILLBELOW_MEV="g,e-,e+" (runtime opt-in): prompt and delayed alike,
//   * a new gamma / e- / e+ below its threshold is killed when it is stacked
//     (the router hands it to Celeritas before it takes a step), and
//   * a Geant4-stepped one is killed after the step that takes it below its
//     threshold (the router suspends it there and hands it over).
// Plain Geant4 with this set runs only the work that stays on the CPU, so its
// event-loop time / the unset time = 1 - f(T), without the per-step timing
// attribution. Energy is not deposited: timing only.
#include "G4Electron.hh"
#include "G4Gamma.hh"
#include "G4Positron.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4UserStackingAction.hh"

#include <cstdio>
#include <cstdlib>

namespace KillBelow
{
struct Thresholds {
    bool on = false;
    double g = 0., em = 0., ep = 0.;  // internal units
};

inline const Thresholds& Get()
{
    static const Thresholds t = [] {
        Thresholds r;
        if (const char* e = std::getenv("G4FLUKA_KILLBELOW_MEV")) {
            double g, em, ep;
            if (std::sscanf(e, "%lf,%lf,%lf", &g, &em, &ep) == 3) {
                r.on = true;
                r.g = g * MeV;
                r.em = em * MeV;
                r.ep = ep * MeV;
            }
        }
        return r;
    }();
    return t;
}

inline bool Below(const G4Track* t)
{
    const Thresholds& th = Get();
    const auto* d = t->GetDefinition();
    const double ke = t->GetKineticEnergy();
    if (d == G4Gamma::Definition()) return ke < th.g;
    if (d == G4Electron::Definition()) return ke < th.em;
    if (d == G4Positron::Definition()) return ke < th.ep;
    return false;
}

class StackingAction final : public G4UserStackingAction
{
public:
    G4ClassificationOfNewTrack ClassifyNewTrack(const G4Track* t) override
    {
        return Below(t) ? fKill : fUrgent;
    }
};
}  // namespace KillBelow
