// source_test -- sample BIB decays with BibSource (no tracking) and write the
// decay points and charged daughters, for comparison with FLUKA's own source
// output (verbose fort.84 / generated list fort.83). CELERITAS_BIB_LOG.md Q19.
//   source_test <TRAJb.dat> <N> <out.csv> [mu+|mu-] [seed]
#include "BibSource.hh"

#include "G4Event.hh"
#include "G4LeptonConstructor.hh"
#include "G4BosonConstructor.hh"
#include "G4PrimaryParticle.hh"
#include "G4PrimaryVertex.hh"
#include "G4SystemOfUnits.hh"
#include "Randomize.hh"

#include <cstdio>
#include <string>

int main(int argc, char** argv)
{
    if (argc < 4) { std::fprintf(stderr, "usage: %s TRAJb.dat N out.csv [mu+|mu-] [seed]\n", argv[0]); return 2; }
    G4LeptonConstructor::ConstructParticle();
    G4BosonConstructor::ConstructParticle();
    BibSource::Config c;
    c.trajFile = argv[1];
    if (argc > 4) c.muon = argv[4];
    if (argc > 5) CLHEP::HepRandom::setTheSeed(std::stol(argv[5]));
    BibSource src(c);
    const long n = std::stol(argv[2]);
    FILE* f = std::fopen(argv[3], "w");
    std::fprintf(f, "event,idx,s_cm,x_cm,y_cm,z_cm,ux,uy,uz,p_GeV,age_s,t_ns,pdg,ekin_GeV,dx,dy,dz\n");
    for (long i = 0; i < n; ++i) {
        G4Event evt(i);
        src.Generate(&evt);
        const auto& d = src.Last();
        const G4PrimaryVertex* v = evt.GetPrimaryVertex(0);
        for (const G4PrimaryParticle* p = v->GetPrimary(); p; p = p->GetNext()) {
            const G4ThreeVector m = p->GetMomentum();
            const double mass = p->GetMass();
            const double ek = std::sqrt(m.mag2() + mass * mass) - mass;
            const G4ThreeVector u = m.unit();
            std::fprintf(f, "%ld,%d,%.6f,%.9g,%.9g,%.9g,%.12g,%.12g,%.12g,%.9g,%.9e,%.6f,%d,%.9g,%.12g,%.12g,%.12g\n", i,
                         d.idx, d.s_cm, d.x_cm, d.y_cm, d.z_cm, d.ux, d.uy, d.uz, d.p_GeV, d.age_s, v->GetT0() / ns,
                         p->GetPDGcode(), ek / GeV, u.x(), u.y(), u.z());
        }
    }
    std::fclose(f);
    return 0;
}
