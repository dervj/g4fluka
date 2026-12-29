//------------------------------ -*- cuda -*- -------------------------------//
// CelerBeamline.cu -- device half of the volume kill (include/CelerBlackHole.hh).
// Compiled with nvcc only in the CUDA build (G4FLUKA_CELERITAS_CUDA, see
// build_g4v114u_celer_bl.sh KIND=cuda); the CPU build has stubs in CelerBeamline.cc.
// Same executor as the host step, launched over the active track slots the way
// Celeritas launches its own core actions (e.g. TrackingCutAction.cu). The kill
// tables live in device memory: the volume -> row map and the thresholds are uploaded once, the
// per-volume counts and energies are accumulated with atomics and copied back in
// CelerBeamline::Report.
#if defined(G4FLUKA_CELERITAS) && defined(G4FLUKA_CELERITAS_CUDA)
#include "CelerBlackHole.hh"

#include <corecel/DeviceRuntimeApi.hh>
#include <corecel/Assert.hh>
#include <celeritas/global/ActionLauncher.device.hh>
#include <celeritas/global/CoreParams.hh>
#include <celeritas/global/CoreState.hh>
#include <celeritas/global/TrackExecutor.hh>

namespace g4fluka_celer
{
void BlackHoleAction::step(const celeritas::CoreParams& params,
                           celeritas::CoreState<celeritas::MemSpace::device>& state) const
{
    CELER_VALIDATE(device_.slot && device_.cut && device_.count && device_.energy,
                   << "g4fluka-black-hole: device tables were not uploaded");
    auto execute = celeritas::make_active_track_executor(params.ptr<celeritas::MemSpace::native>(), state.ptr(),
                                                         BlackHoleExecutor{device_});
    static const celeritas::ActionLauncher<decltype(execute)> launch_kernel(*this);
    launch_kernel(state, execute);
}

BlackHoleRef UploadDevice(const int* slot, std::size_t nslot, const double* cut, std::size_t ntally)
{
    BlackHoleRef r;
    int* s = nullptr;
    double* c = nullptr;
    unsigned long long* n = nullptr;
    double* e = nullptr;
    CELER_DEVICE_API_CALL(Malloc(&s, nslot * sizeof(int)));
    CELER_DEVICE_API_CALL(Memcpy(s, slot, nslot * sizeof(int), CELER_DEVICE_API_SYMBOL(MemcpyHostToDevice)));
    CELER_DEVICE_API_CALL(Malloc(&c, ntally * sizeof(double)));
    CELER_DEVICE_API_CALL(Memcpy(c, cut, ntally * sizeof(double), CELER_DEVICE_API_SYMBOL(MemcpyHostToDevice)));
    CELER_DEVICE_API_CALL(Malloc(&n, ntally * sizeof(unsigned long long)));
    CELER_DEVICE_API_CALL(Memset(n, 0, ntally * sizeof(unsigned long long)));
    CELER_DEVICE_API_CALL(Malloc(&e, ntally * sizeof(double)));
    CELER_DEVICE_API_CALL(Memset(e, 0, ntally * sizeof(double)));
    r.slot = s;
    r.nslot = nslot;
    r.cut = c;
    r.count = n;
    r.energy = e;
    return r;
}

void DownloadDevice(const BlackHoleRef& dev, std::size_t ntally, unsigned long long* count, double* energy)
{
    CELER_DEVICE_API_CALL(DeviceSynchronize());
    CELER_DEVICE_API_CALL(
        Memcpy(count, dev.count, ntally * sizeof(unsigned long long), CELER_DEVICE_API_SYMBOL(MemcpyDeviceToHost)));
    CELER_DEVICE_API_CALL(
        Memcpy(energy, dev.energy, ntally * sizeof(double), CELER_DEVICE_API_SYMBOL(MemcpyDeviceToHost)));
}
}  // namespace g4fluka_celer
#endif
