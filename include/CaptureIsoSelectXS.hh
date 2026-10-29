#ifndef CaptureIsoSelectXS_h
#define CaptureIsoSelectXS_h 1

#include "G4VCrossSectionDataSet.hh"

class G4NeutronHPCaptureXS;

// Neutron capture cross section for the unified matched configuration
// (G4FLUKA_CAPXS=hp; phase0/W_DECAY_EDEP.md). Stock FTFP_BERT_HP pairs
// nRadCaptureHP, which captures on the isotope G4CrossSectionDataStore::
// SampleZandA picked, with G4NeutronHPCaptureData, whose GetIsoCrossSection
// returns the element value for every isotope -- so the capturing isotope
// follows abundance alone (natural W: 183W 14% of captures vs ~24%).
// Geant4 Bugzilla #2782, fixed after 11.4.x (PR Geant4/geant4#119, which
// Doppler-broadens the isotope cross sections); drop this class once it ships.
//
// This data set, put on top of the nCapture store, keeps the stock element
// cross section (and so the capture rate, including its thermal treatment)
// and only fixes the isotope choice: abundance x per-isotope cross section
// from G4NeutronHPCaptureXS (same G4NDL files). G4NeutronHPCaptureXS is not
// used for the rate itself: its Doppler treatment underestimates thermal
// capture on light nuclei (H in polyethylene: 0.134 b vs 0.332 b at
// 0.0253 eV). The isotope weights use its 0 K values (Doppler off), since
// that bias also distorts 1H vs 2H.
class CaptureIsoSelectXS : public G4VCrossSectionDataSet
{
public:
    // stock: the G4NeutronHPCaptureData already on the nCapture store
    explicit CaptureIsoSelectXS(G4VCrossSectionDataSet* stock);

    G4bool IsElementApplicable(const G4DynamicParticle*, G4int Z, const G4Material*) override;
    G4double GetElementCrossSection(const G4DynamicParticle*, G4int Z, const G4Material*) override;
    const G4Isotope* SelectIsotope(const G4Element*, G4double kinEnergy, G4double logE) override;
    void BuildPhysicsTable(const G4ParticleDefinition&) override;

private:
    G4VCrossSectionDataSet* fStock;
    G4NeutronHPCaptureXS* fIsoXS;
    // material of the last rate evaluation: SampleZandA follows it in the
    // same step, and SelectIsotope gets no material of its own
    const G4Material* fLastMat{nullptr};
};

#endif
