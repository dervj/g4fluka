#include "TimingBreakdown.hh"
#include "PrimaryGeneratorAction.hh"

#include "G4Step.hh"
#include "G4Track.hh"
#include "G4ParticleDefinition.hh"
#include "G4Gamma.hh"
#include "G4Electron.hh"
#include "G4Positron.hh"
#include "G4Neutron.hh"
#include "G4Proton.hh"
#include "G4PionPlus.hh"
#include "G4PionMinus.hh"
#include "G4PionZero.hh"
#include "G4SystemOfUnits.hh"

#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>

namespace {
const char* const kCatNames[TimingBreakdown::kNCat] = {
    "gamma", "e-", "e+",
    "neutron_lt1eV", "neutron_1eV-20MeV", "neutron_ge20MeV",
    "proton", "pion", "ion", "other", "event_overhead" };

double Seconds(std::chrono::steady_clock::duration d)
{
    return std::chrono::duration<double>(d).count();
}
}

// ── RunTimer ─────────────────────────────────────────────────────
RunTimer& RunTimer::Instance()
{
    static RunTimer instance;
    return instance;
}

void RunTimer::BeginRun()
{
    fWarmEvents = -1;
    fCpu0 = std::clock();
    fWall0 = Clock::now();
}

void RunTimer::MarkWarm(int eventsDone)
{
    fCpuWarm = std::clock();
    fWallWarm = Clock::now();
    fWarmEvents = eventsDone;
}

void RunTimer::EndRun(const std::string& tag, int nevents) const
{
    const auto wall1 = Clock::now();
    const std::clock_t cpu1 = std::clock();
    const double cpu = double(cpu1 - fCpu0) / CLOCKS_PER_SEC;
    const double wall = Seconds(wall1 - fWall0);
    // warm = events after the first 10% (first-use data loading excluded)
    const int nWarm = fWarmEvents >= 0 ? nevents - fWarmEvents : 0;
    const double cpuWarm = nWarm > 0 ? double(cpu1 - fCpuWarm) / CLOCKS_PER_SEC : 0.;
    const double wallWarm = nWarm > 0 ? Seconds(wall1 - fWallWarm) : 0.;

    G4cout << "[timing] event_loop nevents=" << nevents << " cpu_s=" << cpu
           << " wall_s=" << wall << " warm_nevents=" << nWarm << " warm_cpu_s=" << cpuWarm
           << " warm_wall_s=" << wallWarm << " primaries_per_event=" << PrimaryGeneratorAction::PerEvent()
           << G4endl;
    std::ofstream f("RunTiming_" + tag + ".csv");
    f << "# event-loop timing (BeginOfRunAction -> EndOfRunAction; init excluded)\n"
      << "nevents,cpu_s,wall_s,warm_nevents,warm_cpu_s,warm_wall_s,breakdown_enabled,primaries_per_event\n"
      << std::setprecision(9) << nevents << "," << cpu << "," << wall << "," << nWarm << ","
      << cpuWarm << "," << wallWarm << "," << (TimingBreakdown::Enabled() ? 1 : 0) << ","
      << PrimaryGeneratorAction::PerEvent() << "\n";
}

// ── TimingBreakdown ──────────────────────────────────────────────
const bool TimingBreakdown::fEnabled = [] {
    const char* env = std::getenv("G4FLUKA_TIMEBREAKDOWN");
    return env && std::strcmp(env, "1") == 0;
}();

const double TimingBreakdown::kEmEdgesMeV[TimingBreakdown::kNEmBins + 1]
    = {0., 0.1, 0.3, 0.5, 0.8, 1.0, 1.5, 1.8, 2.2, 3., 5., 10., 30., 100., 1.e30};

TimingBreakdown& TimingBreakdown::Instance()
{
    static TimingBreakdown instance;
    return instance;
}

void TimingBreakdown::Reset()
{
    fSeconds.fill(0.);
    fSteps.fill(0);
    fTracks.fill(0);
    for (auto& a : fEmSeconds) a.fill(0.);
    for (auto& a : fEmSteps) a.fill(0);
    fEventWall = 0.;
}

void TimingBreakdown::BeginEvent()
{
    fEventStart = fLast = Clock::now();
}

// Pointer comparisons first (the common particles); ions are anything
// with baryon number > 1 (d, t, He3, alpha, GenericIon).
TimingBreakdown::Cat TimingBreakdown::Classify(const G4Step* step)
{
    const G4ParticleDefinition* pd = step->GetTrack()->GetParticleDefinition();
    if (pd == G4Gamma::Definition())    return kGamma;
    if (pd == G4Electron::Definition()) return kElectron;
    if (pd == G4Positron::Definition()) return kPositron;
    if (pd == G4Neutron::Definition()) {
        const G4double ke = step->GetPreStepPoint()->GetKineticEnergy();
        return ke < 1.*eV ? kNeutronLt1eV : ke < 20.*MeV ? kNeutron1eVto20MeV : kNeutronGe20MeV;
    }
    if (pd == G4Proton::Definition()) return kProton;
    if (pd == G4PionPlus::Definition() || pd == G4PionMinus::Definition()
        || pd == G4PionZero::Definition()) return kPion;
    if (pd->GetBaryonNumber() > 1) return kIon;
    return kOther;
}

void TimingBreakdown::Step(const G4Step* step)
{
    const auto now = Clock::now();
    const Cat c = Classify(step);
    const double dt = Seconds(now - fLast);
    fSeconds[c] += dt;
    ++fSteps[c];
    if (c == kGamma || c == kElectron || c == kPositron) {
        const double ke = step->GetPreStepPoint()->GetKineticEnergy() / MeV;
        int b = 0;
        while (b < kNEmBins - 1 && ke >= kEmEdgesMeV[b + 1]) ++b;
        fEmSeconds[c][b] += dt;
        ++fEmSteps[c][b];
    }
    if (step->GetTrack()->GetCurrentStepNumber() == 1) ++fTracks[c];
    fLast = now;
}

void TimingBreakdown::EndEvent()
{
    const auto now = Clock::now();
    fSeconds[kEventOverhead] += Seconds(now - fLast);
    fEventWall += Seconds(now - fEventStart);
}

void TimingBreakdown::Save(const std::string& tag, int nevents) const
{
    double sum = 0.;
    for (double s : fSeconds) sum += s;
    std::ofstream f("TimeBreakdown_" + tag + ".csv");
    f << "# per-step wall-clock attribution (G4FLUKA_TIMEBREAKDOWN=1); nevents=" << nevents
      << " event_wall_s=" << std::setprecision(9) << fEventWall << " sum_categories_s=" << sum << "\n"
      << "category,seconds,fraction,steps,tracks,ns_per_step\n";
    for (int c = 0; c < kNCat; ++c) {
        f << kCatNames[c] << "," << fSeconds[c] << "," << (sum > 0. ? fSeconds[c] / sum : 0.) << ","
          << fSteps[c] << "," << fTracks[c] << ","
          << (fSteps[c] > 0 ? 1.e9 * fSeconds[c] / fSteps[c] : 0.) << "\n";
    }
    std::ofstream g("TimeBreakdownEM_" + tag + ".csv");
    g << "# e-/e+/gamma step time by pre-step kinetic energy; nevents=" << nevents << "\n"
      << "particle,e_lo_MeV,e_hi_MeV,seconds,steps\n";
    for (int c : {int(kGamma), int(kElectron), int(kPositron)})
        for (int b = 0; b < kNEmBins; ++b)
            g << kCatNames[c] << "," << kEmEdgesMeV[b] << "," << kEmEdgesMeV[b + 1] << ","
              << fEmSeconds[c][b] << "," << fEmSteps[c][b] << "\n";
    G4cout << "[timing] breakdown written: TimeBreakdown_" << tag << ".csv" << G4endl;
}
