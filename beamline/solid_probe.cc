// solid_probe -- geometry-navigation checks on the repaired lattice GDML
// (g4fluka/phase0/CELERITAS_BIB_LOG.md Q21: beamline smoke test hung inside
// G4MultiUnion::DistanceToOut).
//
//   solid_probe <gdml> point <solid> x y z vx vy vz
//       Inside / DistanceToOut(p,v) / DistanceToOut(p) / DistanceToIn at one
//       point of <solid> (solid-local mm); per-node Inside for a G4MultiUnion.
//   solid_probe <gdml> scan [nPoints=2000] [timeout_s=2] [solid-substring|-] [union]
//       For every G4MultiUnion solid (or those matching the substring):
//       random points inside its bounding box that are Inside, random
//       directions, DistanceToOut(p,v) and DistanceToOut(p); counts calls
//       that exceed the timeout (hangs) and the mean call time. "union"
//       tests the same nodes rebuilt as a G4UnionSolid chain instead;
//       "overlap" (or "union,overlap") keeps only points inside >= 2 nodes.
//       (Point mode always tests both.)
#include "G4GDMLParser.hh"
#include "G4MultiUnion.hh"
#include "G4UnionSolid.hh"
#include "G4SolidStore.hh"
#include "G4SystemOfUnits.hh"
#include "G4VSolid.hh"
#include "G4DisplacedSolid.hh"
#include "Randomize.hh"

#include <chrono>
#include <csetjmp>
#include <csignal>
#include <cstdio>
#include <string>
#include <sys/time.h>

namespace
{
sigjmp_buf gJmp;
void OnAlarm(int) { siglongjmp(gJmp, 1); }

const char* InsideName(EInside e) { return e == kInside ? "kInside" : e == kSurface ? "kSurface" : "kOutside"; }

// Run f with a wall-clock timeout; returns false if it timed out.
// (The interrupted call may leave solid-internal state inconsistent; the scan
// therefore only counts and moves on.)
template <class F>
bool Timed(double timeout, F&& f, double& secs)
{
    struct sigaction sa{};
    sa.sa_handler = OnAlarm;
    sigaction(SIGALRM, &sa, nullptr);
    const auto t0 = std::chrono::steady_clock::now();
    if (sigsetjmp(gJmp, 1) != 0) {
        secs = timeout;
        return false;
    }
    itimerval it{};
    it.it_value.tv_sec = (long)timeout;
    it.it_value.tv_usec = (long)((timeout - (long)timeout) * 1e6);
    setitimer(ITIMER_REAL, &it, nullptr);
    f();
    it = itimerval{};
    setitimer(ITIMER_REAL, &it, nullptr);
    secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    return true;
}

// G4MultiUnion -> left-nested G4UnionSolid chain over the same nodes
G4VSolid* ToUnion(G4MultiUnion* mu)
{
    G4VSolid* acc = new G4DisplacedSolid(mu->GetName() + "_u0", mu->GetSolid(0), mu->GetTransformation(0));
    for (int i = 1; i < mu->GetNumberOfSolids(); ++i)
        acc = new G4UnionSolid(mu->GetName() + "_u" + std::to_string(i), acc, mu->GetSolid(i), mu->GetTransformation(i));
    return acc;
}

G4VSolid* Find(const std::string& name)
{
    for (G4VSolid* s : *G4SolidStore::GetInstance())
        if (s->GetName() == name) return s;
    return nullptr;
}

int Point(int argc, char** argv)
{
    if (argc < 10) return 2;
    G4VSolid* s = Find(argv[3]);
    if (!s) { std::fprintf(stderr, "no solid %s\n", argv[3]); return 1; }
    const G4ThreeVector p(std::stod(argv[4]), std::stod(argv[5]), std::stod(argv[6]));
    const G4ThreeVector v = G4ThreeVector(std::stod(argv[7]), std::stod(argv[8]), std::stod(argv[9])).unit();
    std::printf("%s (%s): Inside = %s\n", s->GetName().c_str(), s->GetEntityType().c_str(), InsideName(s->Inside(p)));
    if (auto* mu = dynamic_cast<G4MultiUnion*>(s)) {
        for (int i = 0; i < mu->GetNumberOfSolids(); ++i) {
            const G4Transform3D& tr = mu->GetTransformation(i);
            const G4ThreeVector lp = tr.inverse() * G4Point3D(p);
            std::printf("  node %d %-34s Inside = %s\n", i, mu->GetSolid(i)->GetName().c_str(),
                        InsideName(mu->GetSolid(i)->Inside(lp)));
        }
    }
    double t, d = -1;
    bool ok = Timed(5., [&] { d = s->DistanceToOut(p, v); }, t);
    std::printf("DistanceToOut(p,v) = %s %.6g mm (%.3g s)\n", ok ? "" : "TIMEOUT", d, t);
    ok = Timed(5., [&] { d = s->DistanceToOut(p); }, t);
    std::printf("DistanceToOut(p)   = %s %.6g mm (%.3g s)\n", ok ? "" : "TIMEOUT", d, t);
    ok = Timed(5., [&] { d = s->DistanceToIn(p, v); }, t);
    std::printf("DistanceToIn(p,v)  = %s %.6g mm (%.3g s)\n", ok ? "" : "TIMEOUT", d, t);
    if (auto* mu = dynamic_cast<G4MultiUnion*>(s)) {
        G4VSolid* u = ToUnion(mu);
        std::printf("as G4UnionSolid chain: Inside = %s\n", InsideName(u->Inside(p)));
        ok = Timed(5., [&] { d = u->DistanceToOut(p, v); }, t);
        std::printf("  DistanceToOut(p,v) = %s %.6g mm (%.3g s)\n", ok ? "" : "TIMEOUT", d, t);
        ok = Timed(5., [&] { d = u->DistanceToOut(p); }, t);
        std::printf("  DistanceToOut(p)   = %s %.6g mm (%.3g s)\n", ok ? "" : "TIMEOUT", d, t);
    }
    return 0;
}

int Scan(int argc, char** argv)
{
    const int n = argc > 3 ? std::stoi(argv[3]) : 2000;
    const double timeout = argc > 4 ? std::stod(argv[4]) : 2.;
    const std::string match = argc > 5 && std::string(argv[5]) != "-" ? argv[5] : "";
    const bool asUnion = argc > 6 && std::string(argv[6]).find("union") != std::string::npos;
    const bool overlap = argc > 6 && std::string(argv[6]).find("overlap") != std::string::npos;
    std::printf("solid,nodes,inside_found,hang_pv,hang_p,mean_us_pv,mean_us_p,max_us_pv\n");
    std::vector<G4VSolid*> list;
    for (G4VSolid* s : *G4SolidStore::GetInstance())
        if (dynamic_cast<G4MultiUnion*>(s) && (match.empty() || s->GetName().find(match) != std::string::npos))
            list.push_back(s);
    for (G4VSolid* s0 : list) {
        auto* mu = static_cast<G4MultiUnion*>(s0);
        G4VSolid* s = asUnion ? ToUnion(mu) : s0;
        G4ThreeVector lo, hi;
        s0->BoundingLimits(lo, hi);
        // FLUKA zones are cut from 1 km bodies: clamp absurd extents to +-50 m
        for (int k = 0; k < 3; ++k) {
            lo[k] = std::max(lo[k], -50 * m);
            hi[k] = std::min(hi[k], 50 * m);
        }
        // Node bounding boxes (in the multi-union frame): with "overlap",
        // sample each node's box in turn and keep points inside >= 2 nodes --
        // the configuration that hangs G4MultiUnion::DistanceToOutVoxels.
        std::vector<std::pair<G4ThreeVector, G4ThreeVector>> boxes;
        for (int i = 0; i < mu->GetNumberOfSolids(); ++i) {
            G4ThreeVector a, b;
            G4DisplacedSolid ds("tmp", mu->GetSolid(i), mu->GetTransformation(i));
            ds.BoundingLimits(a, b);
            for (int k = 0; k < 3; ++k) { a[k] = std::max(a[k], lo[k]); b[k] = std::min(b[k], hi[k]); }
            boxes.emplace_back(a, b);
        }
        auto inNodes = [&](const G4ThreeVector& p) {
            int c = 0;
            for (int i = 0; i < mu->GetNumberOfSolids(); ++i)
                if (mu->GetSolid(i)->Inside(mu->GetTransformation(i).inverse() * G4Point3D(p)) == kInside) ++c;
            return c;
        };
        if (overlap && mu->GetNumberOfSolids() < 2) continue;
        int found = 0, hangPV = 0, hangP = 0;
        double sumPV = 0, sumP = 0, maxPV = 0;
        for (long tries = 0; found < n && tries < 2000L * n; ++tries) {
            G4ThreeVector a = lo, b = hi;
            if (overlap) { const auto& bx = boxes[tries % boxes.size()]; a = bx.first; b = bx.second; }
            if (a.x() >= b.x() || a.y() >= b.y() || a.z() >= b.z()) continue;
            const G4ThreeVector p(a.x() + G4UniformRand() * (b.x() - a.x()), a.y() + G4UniformRand() * (b.y() - a.y()),
                                  a.z() + G4UniformRand() * (b.z() - a.z()));
            if (s->Inside(p) != kInside) continue;
            if (overlap && inNodes(p) < 2) continue;
            ++found;
            const double ct = 2 * G4UniformRand() - 1, ph = CLHEP::twopi * G4UniformRand(), st = std::sqrt(1 - ct * ct);
            const G4ThreeVector v(st * std::cos(ph), st * std::sin(ph), ct);
            double t, d;
            if (Timed(timeout, [&] { d = s->DistanceToOut(p, v); }, t)) { sumPV += t; maxPV = std::max(maxPV, t); }
            else {
                ++hangPV;
                std::fprintf(stderr, "HANG DistanceToOut(p,v) %s p=(%.9g,%.9g,%.9g) v=(%.12g,%.12g,%.12g)\n",
                             s->GetName().c_str(), p.x(), p.y(), p.z(), v.x(), v.y(), v.z());
            }
            if (Timed(timeout, [&] { d = s->DistanceToOut(p); }, t)) sumP += t;
            else ++hangP;
            (void)d;
        }
        const int okPV = found - hangPV, okP = found - hangP;
        std::printf("%s,%d,%d,%d,%d,%.3g,%.3g,%.3g\n", s0->GetName().c_str(), mu->GetNumberOfSolids(), found, hangPV,
                    hangP, okPV ? 1e6 * sumPV / okPV : 0., okP ? 1e6 * sumP / okP : 0., 1e6 * maxPV);
        std::fflush(stdout);
    }
    return 0;
}
}  // namespace

int main(int argc, char** argv)
{
    if (argc < 3) {
        std::fprintf(stderr, "usage: %s gdml point solid x y z vx vy vz | %s gdml scan [n] [timeout_s] [match]\n",
                     argv[0], argv[0]);
        return 2;
    }
    std::setvbuf(stdout, nullptr, _IOLBF, 0);
    G4GDMLParser p;
    p.SetOverlapCheck(false);
    p.Read(argv[1], false);
    const std::string mode = argv[2];
    if (mode == "point") return Point(argc, argv);
    if (mode == "scan") return Scan(argc, argv);
    return 2;
}
