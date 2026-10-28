#include "CaptureIsoSelectXS.hh"
#include "G4NeutronHPCaptureXS.hh"
#include "G4ParticleHPManager.hh"
#include "G4DynamicParticle.hh"
#include "G4Element.hh"
#include "G4Material.hh"
#include "G4Neutron.hh"
#include "G4Isotope.hh"
#include "G4SystemOfUnits.hh"
#include "Randomize.hh"
#include <vector>

namespace {
const G4Element* FindElement(const G4Material* mat, G4int Z)
{
    for (const G4Element* e : *mat->GetElementVector())
        if (e->GetZasInt() == Z) return e;
    return nullptr;
}
}  // namespace

CaptureIsoSelectXS::CaptureIsoSelectXS(G4VCrossSectionDataSet* stock)
    : G4VCrossSectionDataSet("CaptureIsoSelectXS"), fStock(stock),
      fIsoXS(new G4NeutronHPCaptureXS)
{}

G4bool CaptureIsoSelectXS::IsElementApplicable(const G4DynamicParticle* dp, G4int, const G4Material*)
{
    return dp->GetKineticEnergy() <= 20.*MeV;
}

G4double CaptureIsoSelectXS::GetElementCrossSection(const G4DynamicParticle* dp, G4int Z,
                                                    const G4Material* mat)
{
    fLastMat = mat;
    const G4Element* elm = FindElement(mat, Z);
    const G4Isotope* iso = elm->GetIsotope(0);
    // G4NeutronHPCaptureData returns the element value whatever the isotope
    return fStock->GetIsoCrossSection(dp, Z, iso->GetN(), iso, elm, mat);
}

const G4Isotope* CaptureIsoSelectXS::SelectIsotope(const G4Element* elm, G4double kinEnergy,
                                                   G4double logE)
{
    const std::size_t n = elm->GetNumberOfIsotopes();
    if (n == 1) return elm->GetIsotope(0);
    const G4Material* mat = fLastMat;
    if (!mat || !FindElement(mat, elm->GetZasInt())) {
        // no rate evaluated yet for a material with this element: any
        // material holding it (only its temperature enters, via Doppler)
        mat = nullptr;
        for (const G4Material* m : *G4Material::GetMaterialTable())
            if (FindElement(m, elm->GetZasInt())) { mat = m; break; }
    }
    const G4double* abund = elm->GetRelativeAbundanceVector();
    std::vector<G4double> cum(n, 0.);
    G4double sum = 0.;
    // Weights from the 0 K pointwise data: G4CrossSectionHP's thermal
    // Doppler sampling is biased by target mass, which does not cancel
    // between 1H and 2H. Serial run manager, so a local toggle is safe.
    G4ParticleHPManager* hpm = G4ParticleHPManager::GetInstance();
    const G4bool neglect = hpm->GetNeglectDoppler();
    hpm->SetNeglectDoppler(true);
    for (std::size_t j = 0; mat && j < n; ++j) {
        const G4Isotope* iso = elm->GetIsotope((G4int)j);
        sum += abund[j] * fIsoXS->ComputeIsoCrossSection(kinEnergy, logE, G4Neutron::Neutron(),
                                                         elm->GetZasInt(), iso->GetN(), iso, elm, mat);
        cum[j] = sum;
    }
    hpm->SetNeglectDoppler(neglect);
    if (sum <= 0.) {
        // no per-isotope data: abundance, as stock
        G4double q = G4UniformRand(), a = 0.;
        for (std::size_t j = 0; j < n; ++j)
            if (q <= (a += abund[j])) return elm->GetIsotope((G4int)j);
        return elm->GetIsotope((G4int)n - 1);
    }
    const G4double q = sum * G4UniformRand();
    for (std::size_t j = 0; j < n; ++j)
        if (q <= cum[j]) return elm->GetIsotope((G4int)j);
    return elm->GetIsotope((G4int)n - 1);
}

void CaptureIsoSelectXS::BuildPhysicsTable(const G4ParticleDefinition& p)
{
    fIsoXS->BuildPhysicsTable(p);
}
