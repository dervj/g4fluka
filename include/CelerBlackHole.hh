#pragma once
// CelerBlackHole -- the per-track volume kill of CelerBeamline.hh (black holes and
// the region thresholds of BeamlineCuts.hh), shared by
// the host action (src/CelerBeamline.cc, g++) and the device action
// (src/CelerBeamline.cu, nvcc; only in a CUDA build, G4FLUKA_CELERITAS_CUDA).
// Celeritas headers only, no Geant4, so it compiles in both.
#ifdef G4FLUKA_CELERITAS
#include <corecel/Macros.hh>
#include <corecel/math/Atomics.hh>
#include <celeritas/global/ActionInterface.hh>
#include <celeritas/global/CoreTrackView.hh>

#include <cstddef>

namespace g4fluka_celer
{
// What the kernel needs, all in the memory space it runs in.
//   slot[v]: Celeritas canonical VolumeId v -> kill-table row + 1 (0: none)
//   cut[3 * i + p]: row i, p = 0 gamma, 1 e-, 2 e+: kill below this kinetic
//     energy (MeV); +inf for a black hole, 0 for no threshold
//   count[3 * i + p], energy[3 * i + p]: tracks killed and their energy (MeV)
struct BlackHoleRef {
    const int* slot{nullptr};
    std::size_t nslot{0};
    const double* cut{nullptr};
    unsigned long long* count{nullptr};
    double* energy{nullptr};  // MeV
};

struct BlackHoleExecutor {
    BlackHoleRef ref;

    CELER_FUNCTION void operator()(celeritas::CoreTrackView& track) const
    {
        auto sim = track.sim();
        if (sim.status() != celeritas::TrackStatus::alive) return;
        auto geo = track.geometry();
        if (geo.is_outside()) return;
        const celeritas::VolumeId v = geo.volume_id();
        if (!v || v.unchecked_get() >= ref.nslot) return;
        const int s = ref.slot[v.unchecked_get()];
        if (s == 0) return;
        auto par = track.particle();
        const double q = par.charge().value();
        const int k = 3 * (s - 1) + (q == 0 ? 0 : (q < 0 ? 1 : 2));
        const double e = par.energy().value();
        if (!(e < ref.cut[k])) return;
        celeritas::atomic_add(ref.count + k, 1ull);
        celeritas::atomic_add(ref.energy + k, e);
        // Kill in this step: no along-step (no movement, no MSC/eloss), and the
        // tracking cut as the post-step action (deposits the energy locally and
        // sets the status to killed). Step length stays zero, so the pre-step
        // point the SD sees is the volume entry.
        sim.along_step_action({});
        sim.post_step_action(track.tracking_cut_action());
    }
};

// Step action (order user_pre). The host step is in CelerBeamline.cc, the
// device step in CelerBeamline.cu (CUDA build) or a throwing stub.
class BlackHoleAction final : public celeritas::CoreStepActionInterface, public celeritas::ConcreteAction
{
public:
    BlackHoleAction(celeritas::ActionId id, BlackHoleRef host, BlackHoleRef device)
        : celeritas::ConcreteAction(id, "g4fluka-black-hole", "kill tracks in FLUKA black holes and below region thresholds"),
          host_(host), device_(device)
    {}
    void step(const celeritas::CoreParams& params, celeritas::CoreState<celeritas::MemSpace::host>& state) const final;
    void step(const celeritas::CoreParams& params, celeritas::CoreState<celeritas::MemSpace::device>& state) const final;
    celeritas::StepActionOrder order() const final { return celeritas::StepActionOrder::user_pre; }

private:
    BlackHoleRef host_, device_;
};

// Device memory for the kill tables (CelerBeamline.cu), ntally = 3 * rows. Without
// a CUDA build: Upload returns an empty ref (and the device step throws), Download
// is a no-op.
BlackHoleRef UploadDevice(const int* slot, std::size_t nslot, const double* cut, std::size_t ntally);
void DownloadDevice(const BlackHoleRef& dev, std::size_t ntally, unsigned long long* count, double* energy);
}  // namespace g4fluka_celer
#endif
