// Neutron cross-section probe in W: queries the physics list's own
// hadronic data sets (native BGG vs FLUKA interface XS) via G4HadronicProcessStore.
// Physics list selected by G4FLUKA_PHYSLIST=interface (interface build only), as in g4fluka.cc.
#include "DetectorConstruction.hh"
#include "PrimaryGeneratorAction.hh"
#include "FTFP_BERT_HP.hh"
#ifdef G4_USE_FLUKA
#include "PhysicsListFluka.hh"
#include "FLUKAParticleTable.hh"
#endif
#include "G4RunManagerFactory.hh"
#include "G4HadronicProcessStore.hh"
#include "G4Neutron.hh"
#include "G4Material.hh"
#include "G4Element.hh"
#include "G4NistManager.hh"
#include "G4SystemOfUnits.hh"
#include <cstdlib>
#include <iostream>
#include <iomanip>

int main()
{
    auto* rm = G4RunManagerFactory::CreateRunManager(G4RunManagerType::SerialOnly);
    auto* det = new DetectorConstruction();
    rm->SetUserInitialization(det);
    G4VModularPhysicsList* pl = nullptr;
    bool iface = false, xsonly = false;
#ifdef G4_USE_FLUKA
    if (const char* e = std::getenv("G4FLUKA_PHYSLIST")) { G4String v(e); iface = (v == "interface" || v == "nativemodel_flukaxs"); xsonly = (v == "nativemodel_flukaxs"); }
#endif
    if (iface) {
#ifdef G4_USE_FLUKA
        pl = new PhysicsListFluka(1, true, xsonly);
#endif
    } else pl = new FTFP_BERT_HP();
    pl->SetDefaultCutValue(0.1*mm);
    rm->SetUserInitialization(pl);
#ifdef G4_USE_FLUKA
    if (iface) fluka_particle_table::initialize();
#endif
    rm->SetUserAction(new PrimaryGeneratorAction());
    rm->Initialize();
    rm->BeamOn(0);   // builds physics tables

    auto* mat = G4NistManager::Instance()->FindOrBuildMaterial("G4_W");
    auto* store = G4HadronicProcessStore::Instance();
    auto* n = G4Neutron::Neutron();
    std::cout << "# physlist=" << (xsonly ? "nativemodel_flukaxs" : iface ? "interface" : "native")
              << "\n# E_MeV,inelastic_barn,elastic_barn,capture_barn (per W atom, natural-abundance element)\n";
    double Es[] = {5,8,10,15,19,21,25,30,40,50,60,80,100,150,200,300,500};
    const G4Element* el = mat->GetElement(0);
    for (double E : Es) {
        double s_in = store->GetInelasticCrossSectionPerAtom(n, E*MeV, el, mat)/barn;
        double s_el = store->GetElasticCrossSectionPerAtom(n, E*MeV, el, mat)/barn;
        double s_ca = store->GetCaptureCrossSectionPerAtom(n, E*MeV, el, mat)/barn;
        std::cout << E << "," << std::setprecision(6) << s_in << "," << s_el << "," << s_ca << "\n";
    }
    delete rm;
    return 0;
}
