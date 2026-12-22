// Compiled to nothing unless G4FLUKA_CELERITAS. See include/CelerBeamline.hh.
#ifdef G4FLUKA_CELERITAS
#include "CelerBeamline.hh"

#include "BeamlineMode.hh"

#include <corecel/sys/ActionRegistry.hh>
#include <geocel/GeantGeoParams.hh>
#include <celeritas/global/ActionInterface.hh>
#include <celeritas/global/ActionLauncher.hh>
#include <celeritas/global/CoreParams.hh>
#include <celeritas/global/CoreState.hh>
#include <celeritas/global/CoreTrackView.hh>
#include <celeritas/global/TrackExecutor.hh>
#include <celeritas/user/ActionDiagnostic.hh>
#include <celeritas/user/StepDiagnostic.hh>

#include "G4LogicalVolume.hh"
#include "G4ios.hh"

#include <array>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace
{
// per black-hole volume (index into gNames): [gamma, e-, e+] tracks killed and kinetic energy (MeV)
struct Tally {
    std::array<long long, 3> n{};
    std::array<double, 3> e{};
};
std::vector<std::string> gNames;
std::vector<Tally> gTally;

// Celeritas canonical VolumeId -> index into gNames + 1 (0: not a black hole). Host only.
std::vector<int> gSlot;

struct BlackHoleExecutor {
    const int* slot;
    std::size_t nslot;
    Tally* tally;

    void operator()(celeritas::CoreTrackView& track) const
    {
        auto sim = track.sim();
        if (sim.status() != celeritas::TrackStatus::alive) return;
        auto geo = track.geometry();
        if (geo.is_outside()) return;
        const celeritas::VolumeId v = geo.volume_id();
        if (!v || v.unchecked_get() >= nslot) return;
        const int s = slot[v.unchecked_get()];
        if (s == 0) return;
        auto par = track.particle();
        const double q = par.charge().value();
        const int ip = q == 0 ? 0 : (q < 0 ? 1 : 2);
        Tally& t = tally[s - 1];
        ++t.n[ip];
        t.e[ip] += par.energy().value();  // MeV
        // Kill in this step: no along-step (no movement, no MSC/eloss), and
        // the tracking cut as the post-step action (deposits the energy
        // locally and sets the status to killed). Step length stays zero, so
        // the pre-step point the SD sees is the volume entry.
        sim.along_step_action({});
        sim.post_step_action(track.tracking_cut_action());
    }
};

class BlackHoleAction final : public celeritas::CoreStepActionInterface, public celeritas::ConcreteAction
{
public:
    explicit BlackHoleAction(celeritas::ActionId id)
        : celeritas::ConcreteAction(id, "g4fluka-black-hole", "kill tracks inside FLUKA black-hole volumes")
    {}

    void step(const celeritas::CoreParams& params, celeritas::CoreState<celeritas::MemSpace::host>& state) const final
    {
        celeritas::launch_core(this->label(), params, state,
                               celeritas::make_active_track_executor(
                                   params.ptr<celeritas::MemSpace::native>(), state.ptr(),
                                   BlackHoleExecutor{gSlot.data(), gSlot.size(), gTally.data()}));
    }
    void step(const celeritas::CoreParams&, celeritas::CoreState<celeritas::MemSpace::device>&) const final
    {
        throw std::runtime_error("g4fluka-black-hole: no device implementation (CPU Celeritas only)");
    }
    celeritas::StepActionOrder order() const final { return celeritas::StepActionOrder::user_pre; }
};

bool Flag(const char* name)
{
    const char* v = std::getenv(name);
    return v && *v && std::strcmp(v, "0") != 0;
}
}  // namespace

bool CelerBeamline::Active()
{
    return BeamlineMode::Enabled() && !Flag("CELER_DISABLE") && !Flag("CELER_KILL_OFFLOAD");
}

void CelerBeamline::AddUserActions(const celeritas::CoreParams& params)
{
    auto geo = celeritas::global_geant_geo().lock();
    if (!geo) throw std::runtime_error("g4fluka-black-hole: no Geant4 geometry registered with Celeritas");
    gNames.clear();
    gTally.clear();
    gSlot.clear();
    for (const G4LogicalVolume* lv : BeamlineMode::BlackHoleVolumes()) {
        const celeritas::VolumeId id = geo->geant_to_id(*lv);
        if (!id) throw std::runtime_error("g4fluka-black-hole: no Celeritas volume for " + lv->GetName());
        if (gSlot.size() <= id.unchecked_get()) gSlot.resize(id.unchecked_get() + 1, 0);
        gNames.push_back(lv->GetName());
        gSlot[id.unchecked_get()] = (int)gNames.size();
        G4cout << "[celer-beamline] black hole " << lv->GetName() << " -> Celeritas volume " << id.unchecked_get()
               << G4endl;
    }
    gTally.resize(gNames.size());
    auto& reg = *params.action_reg();
    reg.insert(std::make_shared<BlackHoleAction>(reg.next_id()));
    G4cout << "[celer-beamline] black-hole action added (" << gNames.size() << " volumes, order user_pre)" << G4endl;
    // G4FLUKA_CELER_DIAG=1: post-step action counts by particle and steps per
    // track (celeritas.out.json); timing diagnostic only
    if (Flag("G4FLUKA_CELER_DIAG")) {
        celeritas::ActionDiagnostic::make_and_insert(params);
        celeritas::StepDiagnostic::make_and_insert(params, 200);
        G4cout << "[celer-beamline] action and step diagnostics on" << G4endl;
    }
}

void CelerBeamline::Report()
{
    const char* kN[3] = {"gamma", "e-", "e+"};
    for (std::size_t i = 0; i < gNames.size(); ++i)
        for (int p = 0; p < 3; ++p)
            if (gTally[i].n[p])
                G4cout << "[celer-beamline] killed in " << gNames[i] << ": " << kN[p] << " " << gTally[i].n[p]
                       << " tracks, " << gTally[i].e[p] << " MeV" << G4endl;
    BeamlineMode::ReportCelerEntries();
}
#endif
