#include "PrimaryGeneratorAction.hh"
#include "PrimaryMessenger.hh"

#include "G4ParticleGun.hh"
#include "G4ParticleTable.hh"
#include "G4ParticleDefinition.hh"
#include "G4SystemOfUnits.hh"
#include "G4PhysicalConstants.hh"

// ─────────────────────────────────────────────────────────────────
// FLUKA BEAM card: 0.5 GeV neutron, pencil beam along +Z
// (particle settable via /beam/particle; neutron by default)
// FLUKA BEAMPOS:   position (0,0,-53) cm
// ─────────────────────────────────────────────────────────────────

PrimaryGeneratorAction::PrimaryGeneratorAction()
{
    fGun = new G4ParticleGun(1);   // 1 particle per event

    G4ParticleDefinition* neutron =
        G4ParticleTable::GetParticleTable()->FindParticle("neutron");
    fGun->SetParticleDefinition(neutron);
    fGun->SetParticleMomentumDirection(G4ThreeVector(0.,0.,1.));
    fGun->SetParticlePosition(G4ThreeVector(0., 0., -53.*cm));
    fGun->SetParticleEnergy(500.*MeV);   // FLUKA: E=0.5 GeV kinetic

    fMessenger = new PrimaryMessenger(this);
}

PrimaryGeneratorAction::~PrimaryGeneratorAction()
{
    delete fGun;
    delete fMessenger;
}

int PrimaryGeneratorAction::sPerEvent = 1;

void PrimaryGeneratorAction::SetPerEvent(int n)
{
    if (n < 1) {
        G4Exception("PrimaryGeneratorAction::SetPerEvent", "BadPerEvent", FatalException,
                    "primaries per event must be >= 1");
        return;
    }
    sPerEvent = n;
}

void PrimaryGeneratorAction::GeneratePrimaries(G4Event* event)
{
    fGun->SetNumberOfParticles(sPerEvent);
    fGun->GeneratePrimaryVertex(event);
}

G4double PrimaryGeneratorAction::GetBeamEnergy() const
{
    return fGun->GetParticleEnergy();
}

void PrimaryGeneratorAction::SetBeamEnergy(G4double E)
{
    fGun->SetParticleEnergy(E);
}

G4String PrimaryGeneratorAction::GetBeamParticleName() const
{
    return fGun->GetParticleDefinition()->GetParticleName();
}

// Photonuclear study: gamma / e- / e+ beams (FLUKA BEAM SDUM PHOTON /
// ELECTRON / POSITRON). Unknown names are rejected rather than ignored, so
// a typo can't silently fall back to the neutron default.
void PrimaryGeneratorAction::SetBeamParticle(const G4String& name)
{
    G4ParticleDefinition* pd = G4ParticleTable::GetParticleTable()->FindParticle(name);
    if (!pd) {
        G4Exception("PrimaryGeneratorAction::SetBeamParticle", "BadParticle",
                    FatalException, ("unknown beam particle " + name).c_str());
        return;
    }
    fGun->SetParticleDefinition(pd);
}
