#include "RunTagUtil.hh"
#include "SteppingAction.hh"
#include "MeshSD.hh"
#include "DetectorConstruction.hh"
#include "PrimaryGeneratorAction.hh"
#include "BeamlineMode.hh"

#include "G4Run.hh"
#include "G4RunManager.hh"
#include "G4SDManager.hh"
#include "G4UserSteppingAction.hh"
#include "G4Material.hh"

#include <sstream>

SteppingAction* GetSteppingAction()
{
    return dynamic_cast<SteppingAction*>(
        const_cast<G4UserSteppingAction*>(
            G4RunManager::GetRunManager()->GetUserSteppingAction()));
}

MeshSD* GetSlabMeshSD()
{
    return dynamic_cast<MeshSD*>(
        G4SDManager::GetSDMpointer()->FindSensitiveDetector("SlabMesh_SD", false));
}

// Build a tag from the run's actual configuration (material, thickness,
// beam energy) rather than relying on an external env var -- Geant4 has
// no built-in "/control/setenv" macro command to set one from a .mac file.
std::string BuildRunTag()
{
    if (BeamlineMode::Enabled()) return BeamlineMode::Tag();
    auto* rm = G4RunManager::GetRunManager();
    auto* det = dynamic_cast<const DetectorConstruction*>(rm->GetUserDetectorConstruction());
    auto* gen = dynamic_cast<const PrimaryGeneratorAction*>(rm->GetUserPrimaryGeneratorAction());

    std::string matName = (det && det->GetSlabMaterial()) ? det->GetSlabMaterial()->GetName() : "Mat";
    G4double thickCm = det ? det->GetSlabThickness()/CLHEP::cm : 0.;
    G4double energyMeV = gen ? gen->GetBeamEnergy()/CLHEP::MeV : 0.;

    std::ostringstream tag;
    tag << matName << "_" << thickCm << "cm_" << energyMeV << "MeV";
    // Neutron-beam tags stay as they were; other beams carry the particle.
    if (gen && gen->GetBeamParticleName() != "neutron") tag << "_" << gen->GetBeamParticleName();
    return tag.str();
}

double NumPrimaries(long nevents)
{
    return double(nevents) * PrimaryGeneratorAction::PerEvent();
}

double NumPrimaries(const G4Run* run)
{
    return run ? NumPrimaries(long(run->GetNumberOfEvent())) : 1.;
}
