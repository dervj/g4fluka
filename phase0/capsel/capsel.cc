// capsel.cc -- standalone reproducer for the neutron-capture isotope
// selection in stock FTFP_BERT_HP (CAPTURE_ISOTOPE_BUG.md). No g4fluka code.
//
// Builds FTFP_BERT_HP on a G4_W (or other NIST) world, then for each neutron
// energy:
//   1. prints, per isotope, the capture cross section the nCapture data
//      store's data sets return (GetIsoCrossSection), next to the per-isotope
//      value of G4NeutronHPCaptureXS (same G4NDL files);
//      and of G4ParticleHPCaptureData (the data set FTFP_BERT_HP used before
//      11.4, and the FLUKA interface's example list still uses);
//   2. samples the store's isotope choice (SampleZandA) N times and prints
//      the shares, next to abundance and abundance x per-isotope sigma.
//
//   capsel [material=G4_W] [samples=200000] [pr119]
//
// With "pr119", the upstream fix (Geant4 PR #119; ../../src/
// NeutronHPCaptureDataPR119.cc, a renamed copy of the patched class) is put on
// top of the nCapture store first, so the store's choice can be checked
// against it: "sampled" should then follow "abund x store".
#include "FTFP_BERT_HP.hh"
#include "G4Box.hh"
#include "G4CrossSectionDataStore.hh"
#include "G4DynamicParticle.hh"
#include "G4Element.hh"
#include "G4HadronicProcess.hh"
#include "G4Isotope.hh"
#include "G4LogicalVolume.hh"
#include "G4Material.hh"
#include "G4NistManager.hh"
#include "G4NeutronHPCaptureXS.hh"
#include "G4ParticleHPCaptureData.hh"
#include "G4Neutron.hh"
#include "G4Nucleus.hh"
#include "G4PVPlacement.hh"
#include "G4PhysListUtil.hh"
#include "G4RunManager.hh"
#include "G4SystemOfUnits.hh"
#include "G4VUserDetectorConstruction.hh"
#ifdef CAPSEL_PR119
#include "NeutronHPCaptureDataPR119.hh"
#endif

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>

namespace {
std::string gMat = "G4_W";

class World : public G4VUserDetectorConstruction
{
public:
    G4VPhysicalVolume* Construct() override
    {
        auto* mat = G4NistManager::Instance()->FindOrBuildMaterial(gMat);
        auto* box = new G4Box("World", 1*m, 1*m, 1*m);
        auto* lv = new G4LogicalVolume(box, mat, "World");
        return new G4PVPlacement(nullptr, {}, lv, "World", nullptr, false, 0);
    }
};
}  // namespace

int main(int argc, char** argv)
{
    if (argc > 1) gMat = argv[1];
    const long nSample = argc > 2 ? std::atol(argv[2]) : 200000;
    const bool pr119 = argc > 3 && std::string(argv[3]) == "pr119";

    auto* rm = new G4RunManager;
    rm->SetUserInitialization(new World);
    rm->SetUserInitialization(new FTFP_BERT_HP(0));
    rm->Initialize();
    G4HadronicProcess* cap = G4PhysListUtil::FindCaptureProcess(G4Neutron::Neutron());
    if (pr119) {
#ifdef CAPSEL_PR119
        cap->AddDataSet(new NeutronHPCaptureDataPR119);
#else
        std::fprintf(stderr, "built without CAPSEL_PR119 (build.sh pr119)\n");
        return 1;
#endif
    }
    rm->BeamOn(0);   // builds the physics tables

    const G4Material* mat = G4Material::GetMaterial(gMat);
    G4CrossSectionDataStore* store = cap->GetCrossSectionDataStore();
    std::printf("material %s, T = %.1f K; nCapture data sets (last = used):", gMat.c_str(),
                mat->GetTemperature() / kelvin);
    for (auto* ds : store->GetDataSetList()) std::printf(" %s", ds->GetName().c_str());
    std::printf("\n");

    auto* isoXS = new G4NeutronHPCaptureXS;   // per-isotope reference, same G4NDL files
    isoXS->BuildPhysicsTable(*G4Neutron::Neutron());
    auto* oldData = new G4ParticleHPCaptureData;   // pre-11.4 data set
    oldData->BuildPhysicsTable(*G4Neutron::Neutron());
    G4VCrossSectionDataSet* used = store->GetDataSetList().back();

    for (G4double e : {0.0253*eV, 10*eV, 1*keV, 30*keV, 100*keV}) {
        G4DynamicParticle dp(G4Neutron::Neutron(), G4ThreeVector(0, 0, 1), e);
        for (const G4Element* elm : *mat->GetElementVector()) {
            const std::size_t n = elm->GetNumberOfIsotopes();
            if (n < 2) continue;
            std::printf("\nE = %g eV, element %s\n", e / eV, elm->GetName().c_str());
            std::printf("  %-6s %9s %16s %18s %9s %13s %13s %22s\n", "iso", "abund", "store iso XS [b]",
                        "HPCaptureXS iso [b]", "sampled", "abund x sigma", "abund x store",
                        "ParticleHPCaptureData [b]");
            const G4double* ab = elm->GetRelativeAbundanceVector();
            G4double norm = 0., snorm = 0.;
            std::map<int, G4double> ref, sxs;
            for (std::size_t j = 0; j < n; ++j) {
                const G4Isotope* iso = elm->GetIsotope((G4int)j);
                ref[iso->GetN()] = isoXS->ComputeIsoCrossSection(e, std::log(e), G4Neutron::Neutron(),
                                                                elm->GetZasInt(), iso->GetN(), iso, elm, mat);
                norm += ab[j] * ref[iso->GetN()];
                sxs[iso->GetN()] = used->GetIsoCrossSection(&dp, elm->GetZasInt(), iso->GetN(), iso, elm, mat);
                snorm += ab[j] * sxs[iso->GetN()];
            }
            // sample the store's isotope choice (ComputeCrossSection first: SampleZandA reuses it)
            std::map<int, long> count;
            for (long k = 0; k < nSample; ++k) {
                store->ComputeCrossSection(&dp, mat);
                G4Nucleus nuc;
                if (store->SampleZandA(&dp, mat, nuc) == elm) ++count[nuc.GetA_asInt()];
            }
            long tot = 0;
            for (auto& [a, c] : count) tot += c;
            for (std::size_t j = 0; j < n; ++j) {
                const G4Isotope* iso = elm->GetIsotope((G4int)j);
                const G4double sx = sxs[iso->GetN()];
                const G4double ox = oldData->GetIsoCrossSection(&dp, elm->GetZasInt(), iso->GetN(), iso, elm, mat);
                std::printf("  %-6s %9.4f %16.4g %18.4g %9.4f %13.4f %13.4f %22.4g\n", iso->GetName().c_str(), ab[j],
                            sx / barn, ref[iso->GetN()] / barn,
                            tot ? double(count[iso->GetN()]) / tot : 0., ab[j] * ref[iso->GetN()] / norm,
                            ab[j] * sx / snorm, ox / barn);
            }
        }
    }
    delete rm;
    return 0;
}
