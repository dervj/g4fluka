// Photonuclear cross-section probe (W by default, or the NIST elements given
// as arguments, e.g. "gnxsprobe C H B"): what the native physics list's
// photonNuclear process (G4EmExtraPhysics default, GammaNuclearXS) returns
// per W atom, to check the tally-derived effective cross sections of the
// photonuclear study (phase0/PHOTONUCLEAR_HANDOFF.md).
#include "DetectorConstruction.hh"
#include "PrimaryGeneratorAction.hh"
#include "FTFP_BERT_HP.hh"
#include "G4RunManagerFactory.hh"
#include "G4HadronicProcessStore.hh"
#include "G4Gamma.hh"
#include "G4Material.hh"
#include "G4Element.hh"
#include "G4Isotope.hh"
#include "G4NistManager.hh"
#include "G4HadronicProcess.hh"
#include "G4ProcessManager.hh"
#include "G4ProcessVector.hh"
#include "G4SystemOfUnits.hh"
#include <iostream>
#include <iomanip>
#include <string>
#include <vector>

int main(int argc, char** argv)
{
    auto* rm = G4RunManagerFactory::CreateRunManager(G4RunManagerType::SerialOnly);
    rm->SetUserInitialization(new DetectorConstruction());
    auto* pl = new FTFP_BERT_HP();
    pl->SetDefaultCutValue(0.1*mm);
    rm->SetUserInitialization(pl);
    rm->SetUserAction(new PrimaryGeneratorAction());
    rm->Initialize();
    rm->BeamOn(0);   // builds physics tables

    std::vector<std::string> syms;
    for (int i = 1; i < argc; ++i) syms.push_back(argv[i]);
    if (syms.empty()) syms.push_back("W");
    auto* store = G4HadronicProcessStore::Instance();
    const double Es[] = {7,8,9,10,11,12,13,14,15,16,17,18,19,20,22,25,30,40,50,70,100,
                         130,150,200,300,500,1000,2000,5000};
    for (const auto& sym : syms) {
        auto* mat = G4NistManager::Instance()->FindOrBuildMaterial("G4_" + sym);
        const G4Element* el = mat->GetElement(0);
        std::cout << "# element " << el->GetName() << " isotopes:";
        for (size_t i = 0; i < el->GetNumberOfIsotopes(); ++i)
            std::cout << " " << el->GetIsotope(i)->GetN() << ":" << el->GetRelativeAbundanceVector()[i];
        std::cout << "\n# sym,E_MeV,store_per_atom_mb,process_material_xs_per_atom_mb\n";
        // per atom via the store, and the process's own material cross
        // section (the path tracking samples from) divided by atom density
        G4HadronicProcess* pn = nullptr;
        auto* pv = G4Gamma::Gamma()->GetProcessManager()->GetProcessList();
        for (size_t i = 0; i < pv->size(); ++i) {
            std::cout << "# gamma process " << (*pv)[i]->GetProcessName() << "\n";
            if ((*pv)[i]->GetProcessName() == "photonNuclear") pn = dynamic_cast<G4HadronicProcess*>((*pv)[i]);
        }
        const double nat = mat->GetTotNbOfAtomsPerVolume();
        for (double E : Es)
            std::cout << sym << "," << E << "," << std::setprecision(5)
                      << store->GetInelasticCrossSectionPerAtom(G4Gamma::Gamma(), E*MeV, el, mat)/millibarn << ","
                      << (pn ? pn->ComputeCrossSection(G4Gamma::Gamma(), mat, E*MeV)/nat/millibarn : -1.) << "\n";
    }
    delete rm;
    return 0;
}
