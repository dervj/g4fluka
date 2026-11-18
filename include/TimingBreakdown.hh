#pragma once
#include "globals.hh"
#include <array>
#include <chrono>
#include <ctime>
#include <string>

class G4Step;

// ─────────────────────────────────────────────────────────────────
// CPU-timing benchmark (phase0/CPU_TIMING_HANDOFF.md): where does G4 spend
// its time, as input to the Celeritas (GPU EM offload) estimate.
//
// RunTimer (always on, every build): process CPU (std::clock) and wall
//   (steady_clock) of the event loop, BeginOfRunAction -> EndOfRunAction,
//   i.e. after physics-table building, so initialisation is excluded. A
//   second mark at the end of the first 10% of events gives a "warm" rate
//   free of first-use data loading. Written to RunTiming_<tag>.csv and
//   echoed to the log as "[timing] ...".
//
// TimingBreakdown (opt-in, G4FLUKA_TIMEBREAKDOWN=1 at run time): wall-clock
//   time between consecutive UserSteppingAction calls is charged to the
//   step just taken, by particle and (neutrons) pre-step kinetic energy.
//   The interval covers that step's physics, SD scoring and, for a track's
//   first step, the tracking/stacking overhead of starting it -- G4 tracks
//   one track at a time (secondaries are stacked), so intervals never
//   overlap. Time from BeginOfEvent to the first step and from the last
//   step to EndOfEvent goes to "event_overhead". Costs one steady_clock
//   read (vDSO, ~20 ns) per step; the overhead is measured by comparing
//   RunTiming with and without it. Written to TimeBreakdown_<tag>.csv.
//
//   Categories: gamma, e-, e+ are what Celeritas offloads; everything else
//   (neutron HP below 20 MeV, hadrons, ions) stays on the CPU.
// ─────────────────────────────────────────────────────────────────

class RunTimer
{
public:
    static RunTimer& Instance();
    void BeginRun();
    void MarkWarm(int eventsDone);   // call once, at the end of event nWarm
    void EndRun(const std::string& tag, int nevents) const;

private:
    using Clock = std::chrono::steady_clock;
    Clock::time_point fWall0, fWallWarm;
    std::clock_t fCpu0 = 0, fCpuWarm = 0;
    int fWarmEvents = -1;
};

class TimingBreakdown
{
public:
    enum Cat { kGamma, kElectron, kPositron,
               kNeutronLt1eV, kNeutron1eVto20MeV, kNeutronGe20MeV,
               kProton, kPion, kIon, kOther, kEventOverhead, kNCat };

    static bool Enabled() { return fEnabled; }
    static TimingBreakdown& Instance();

    void Reset();
    void BeginEvent();
    void Step(const G4Step* step);
    void EndEvent();
    void Save(const std::string& tag, int nevents) const;

private:
    using Clock = std::chrono::steady_clock;
    static const bool fEnabled;
    static Cat Classify(const G4Step* step);

    // e-/e+/gamma time and steps by pre-step kinetic energy (Celeritas
    // routing study: what fraction of EM time is below a photonuclear-safe
    // offload threshold). Written to TimeBreakdownEM_<tag>.csv.
    static constexpr int kNEmBins = 14;
    static const double kEmEdgesMeV[kNEmBins + 1];
    std::array<std::array<double, kNEmBins>, 3> fEmSeconds{};
    std::array<std::array<long long, kNEmBins>, 3> fEmSteps{};

    Clock::time_point fLast, fEventStart;
    std::array<double, kNCat> fSeconds{};
    std::array<long long, kNCat> fSteps{};
    std::array<long long, kNCat> fTracks{};
    double fEventWall = 0.;
};
