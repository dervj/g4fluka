// orbit_test -- field validation for the Geant4 beamline model
// (g4fluka/phase0/CELERITAS_BIB_LOG.md Q18). Loads the repaired lattice GDML,
// attaches BeamlineField, and tracks single charged particles with
// transportation only (no interactions), writing every step point.
//
//   orbit_test <gdml> <field_table.txt> <out.csv> <particle> <p_GeV>
//              <x0 y0 z0 (cm)> <ux uy uz> [maxstep_cm=20] [-- probe]
//
// Each output row: track, x, y, z (cm), px/p, py/p, pz/p, |B| (T) at the point.
// With "probe", also writes <out>.probe.csv: B (T) on a grid along each field's
// axis, to check frames and strengths.
#include "BeamlineField.hh"

#include "G4GDMLParser.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4ParticleGun.hh"
#include "G4ParticleTable.hh"
#include "G4RunManagerFactory.hh"
#include "G4StepLimiterPhysics.hh"
#include "G4SystemOfUnits.hh"
#include "G4TransportationManager.hh"
#include "G4UserLimits.hh"
#include "G4UserSteppingAction.hh"
#include "G4VModularPhysicsList.hh"
#include "G4VUserActionInitialization.hh"
#include "G4VUserDetectorConstruction.hh"
#include "G4VUserPrimaryGeneratorAction.hh"
#include "G4Step.hh"
#include "G4Track.hh"
#include "G4Event.hh"
#include "G4LeptonConstructor.hh"
#include "G4BosonConstructor.hh"
#include "G4BaryonConstructor.hh"
#include "G4MesonConstructor.hh"
#include "G4IonConstructor.hh"

#include <cstdio>
#include <fstream>
#include <string>

namespace
{
G4GDMLParser gGdml;
BeamlineField* gField = nullptr;
std::string gTable;
double gMaxStep = 20 * cm;

class Det final : public G4VUserDetectorConstruction
{
public:
    explicit Det(const std::string& f) : fFile(f) {}
    G4VPhysicalVolume* Construct() override
    {
        gGdml.SetOverlapCheck(false);
        gGdml.Read(fFile, false);
        for (G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance())
            lv->SetUserLimits(new G4UserLimits(gMaxStep));
        return gGdml.GetWorldVolume();
    }
    void ConstructSDandField() override
    {
        gField = new BeamlineField(gTable, gGdml);
        gField->Setup(gGdml, 0.25 * mm, 1e-3 * mm, 0.01 * mm);
    }

private:
    std::string fFile;
};

class Phys final : public G4VModularPhysicsList
{
public:
    Phys() { RegisterPhysics(new G4StepLimiterPhysics()); }
    void ConstructParticle() override
    {
        G4LeptonConstructor::ConstructParticle();
        G4BosonConstructor::ConstructParticle();
        G4BaryonConstructor::ConstructParticle();
        G4MesonConstructor::ConstructParticle();
        G4IonConstructor::ConstructParticle();
        G4VModularPhysicsList::ConstructParticle();
    }
};

class Gun final : public G4VUserPrimaryGeneratorAction
{
public:
    Gun(const std::string& part, double p, G4ThreeVector x, G4ThreeVector u) : fPart(part), fP(p), fX(x), fU(u) {}
    void GeneratePrimaries(G4Event* e) override
    {
        fGun.SetParticleDefinition(G4ParticleTable::GetParticleTable()->FindParticle(fPart));
        fGun.SetParticleMomentum(fP);
        fGun.SetParticlePosition(fX);
        fGun.SetParticleMomentumDirection(fU.unit());
        fGun.GeneratePrimaryVertex(e);
    }

private:
    G4ParticleGun fGun{1};
    std::string fPart;
    double fP;
    G4ThreeVector fX, fU;
};

class Steps final : public G4UserSteppingAction
{
public:
    explicit Steps(const std::string& out) : fOut(out) { fOut << "track,x_cm,y_cm,z_cm,ux,uy,uz,B_T\n"; }
    void UserSteppingAction(const G4Step* s) override
    {
        const auto* t = s->GetTrack();
        if (t->GetParentID() != 0) return;
        auto row = [&](const G4StepPoint* p) {
            const G4ThreeVector x = p->GetPosition();
            const G4ThreeVector u = p->GetMomentumDirection();
            double pt[4] = {x.x(), x.y(), x.z(), 0.}, B[3];
            gField->GetFieldValue(pt, B);
            char buf[256];
            std::snprintf(buf, sizeof buf, "%d,%.9g,%.9g,%.9g,%.12g,%.12g,%.12g,%.6g\n", t->GetTrackID(),
                          x.x() / cm, x.y() / cm, x.z() / cm, u.x(), u.y(), u.z(),
                          std::sqrt(B[0] * B[0] + B[1] * B[1] + B[2] * B[2]) / tesla);
            fOut << buf;
        };
        if (t->GetCurrentStepNumber() == 1) row(s->GetPreStepPoint());
        row(s->GetPostStepPoint());
    }

private:
    std::ofstream fOut;
};

class Actions final : public G4VUserActionInitialization
{
public:
    Actions(std::string out, std::string part, double p, G4ThreeVector x, G4ThreeVector u)
        : fOut(std::move(out)), fPart(std::move(part)), fP(p), fX(x), fU(u) {}
    void Build() const override
    {
        SetUserAction(new Gun(fPart, fP, fX, fU));
        SetUserAction(new Steps(fOut));
    }

private:
    std::string fOut, fPart;
    double fP;
    G4ThreeVector fX, fU;
};

void Probe(const std::string& out)
{
    std::ofstream f(out);
    f << "field,target,s_cm,x_cm,y_cm,z_cm,Bx_T,By_T,Bz_T,inside_cell\n";
    const auto& defs = gField->Defs();
    for (int i = 0; i < (int)defs.size(); ++i) {
        const auto& d = defs[i];
        // field-frame axis point (0, 0, s) and offsets (1 cm, 0, s), (0, 1 cm, s) -> global
        for (int k = -40; k <= 40; ++k) {
            const double s = k * 10 * cm;
            for (int off = 0; off < 3; ++off) {
                const double pf[3] = {off == 1 ? 1 * cm : 0., off == 2 ? 1 * cm : 0., s};
                double g[3];  // global = R^T (pf - t)
                for (int r = 0; r < 3; ++r)
                    g[r] = d.R[0][r] * (pf[0] - d.t[0]) + d.R[1][r] * (pf[1] - d.t[1]) + d.R[2][r] * (pf[2] - d.t[2]);
                double pt[4] = {g[0], g[1], g[2], 0.}, B[3];
                gField->GetFieldValue(pt, B);
                const auto& c = gField->Cells()[d.cell];
                const bool in = c.solid->Inside(c.toLocal.TransformPoint(G4ThreeVector(g[0], g[1], g[2]))) != kOutside;
                char buf[320];
                std::snprintf(buf, sizeof buf, "%s,%s,%g,%.9g,%.9g,%.9g,%.6g,%.6g,%.6g,%d\n", d.name.c_str(),
                              d.target.c_str(), s / cm, g[0] / cm, g[1] / cm, g[2] / cm, B[0] / tesla, B[1] / tesla,
                              B[2] / tesla, (int)in);
                f << buf;
            }
        }
    }
}
}  // namespace

int main(int argc, char** argv)
{
    if (argc < 13) {
        std::fprintf(stderr, "usage: %s gdml table out.csv particle p_GeV x0 y0 z0(cm) ux uy uz [maxstep_cm] [probe]\n", argv[0]);
        return 2;
    }
    gTable = argv[2];
    const std::string out = argv[3], part = argv[4];
    const double p = std::stod(argv[5]) * GeV;
    const G4ThreeVector x(std::stod(argv[6]) * cm, std::stod(argv[7]) * cm, std::stod(argv[8]) * cm);
    const G4ThreeVector u(std::stod(argv[9]), std::stod(argv[10]), std::stod(argv[11]));
    if (argc > 12) gMaxStep = std::stod(argv[12]) * cm;
    const bool probe = argc > 13 && std::string(argv[13]) == "probe";

    auto* rm = G4RunManagerFactory::CreateRunManager(G4RunManagerType::SerialOnly);
    rm->SetUserInitialization(new Det(argv[1]));
    rm->SetUserInitialization(new Phys());
    rm->SetUserInitialization(new Actions(out, part, p, x, u));
    rm->Initialize();
    if (probe) Probe(out + ".probe.csv");
    rm->BeamOn(1);
    delete rm;
    return 0;
}
