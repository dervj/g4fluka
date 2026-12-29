// Compiled to nothing unless G4FLUKA_CELERITAS. See include/CelerBeamline.hh.
#ifdef G4FLUKA_CELERITAS
#include "CelerBeamline.hh"

#include "BeamlineMode.hh"
#include "CelerBlackHole.hh"

#include <corecel/sys/ActionRegistry.hh>
#include <corecel/sys/Device.hh>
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
using g4fluka_celer::BlackHoleRef;
std::vector<std::string> gNames;
// Celeritas canonical VolumeId -> index into gNames + 1 (0: not a black hole)
std::vector<int> gSlot;
// per black-hole volume i and particle p (0 gamma, 1 e-, 2 e+): tracks killed
// and kinetic energy (MeV), index 3 * i + p; host tables, and copies on the
// device when Celeritas runs there (summed in Report)
std::vector<unsigned long long> gCount;
std::vector<double> gEnergy;
BlackHoleRef gDevice;

bool Flag(const char* name)
{
    const char* v = std::getenv(name);
    return v && *v && std::strcmp(v, "0") != 0;
}
}  // namespace

namespace g4fluka_celer
{
void BlackHoleAction::step(const celeritas::CoreParams& params,
                           celeritas::CoreState<celeritas::MemSpace::host>& state) const
{
    celeritas::launch_core(this->label(), params, state,
                           celeritas::make_active_track_executor(params.ptr<celeritas::MemSpace::native>(),
                                                                 state.ptr(), BlackHoleExecutor{host_}));
}
#ifndef G4FLUKA_CELERITAS_CUDA
void BlackHoleAction::step(const celeritas::CoreParams&, celeritas::CoreState<celeritas::MemSpace::device>&) const
{
    throw std::runtime_error("g4fluka-black-hole: no device implementation (build without G4FLUKA_CELERITAS_CUDA)");
}
BlackHoleRef UploadDevice(const int*, std::size_t, std::size_t) { return {}; }
void DownloadDevice(const BlackHoleRef&, std::size_t, unsigned long long*, double*) {}
#endif
}  // namespace g4fluka_celer

bool CelerBeamline::Active()
{
    return BeamlineMode::Enabled() && !Flag("CELER_DISABLE") && !Flag("CELER_KILL_OFFLOAD");
}

void CelerBeamline::AddUserActions(const celeritas::CoreParams& params)
{
    auto geo = celeritas::global_geant_geo().lock();
    if (!geo) throw std::runtime_error("g4fluka-black-hole: no Geant4 geometry registered with Celeritas");
    gNames.clear();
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
    const std::size_t ntally = 3 * gNames.size();
    gCount.assign(ntally, 0);
    gEnergy.assign(ntally, 0.0);
    const BlackHoleRef host{gSlot.data(), gSlot.size(), gCount.data(), gEnergy.data()};
    if (celeritas::device()) {
        gDevice = g4fluka_celer::UploadDevice(gSlot.data(), gSlot.size(), ntally);
        G4cout << "[celer-beamline] black-hole tables on the device" << G4endl;
    }
    auto& reg = *params.action_reg();
    reg.insert(std::make_shared<g4fluka_celer::BlackHoleAction>(reg.next_id(), host, gDevice));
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
    std::vector<unsigned long long> n(gCount);
    std::vector<double> e(gEnergy);
    if (gDevice.count) {
        std::vector<unsigned long long> dn(n.size());
        std::vector<double> de(e.size());
        g4fluka_celer::DownloadDevice(gDevice, n.size(), dn.data(), de.data());
        for (std::size_t k = 0; k < n.size(); ++k) n[k] += dn[k], e[k] += de[k];
    }
    for (std::size_t i = 0; i < gNames.size(); ++i)
        for (int p = 0; p < 3; ++p)
            if (n[3 * i + p])
                G4cout << "[celer-beamline] killed in " << gNames[i] << ": " << kN[p] << " " << n[3 * i + p]
                       << " tracks, " << e[3 * i + p] << " MeV" << G4endl;
    BeamlineMode::ReportCelerEntries();
}
#endif
