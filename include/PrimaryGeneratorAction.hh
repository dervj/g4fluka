#pragma once
#include "G4VUserPrimaryGeneratorAction.hh"
#include "G4ParticleGun.hh"
#include "globals.hh"

class G4Event;
class PrimaryMessenger;

// ─────────────────────────────────────────────────────────────────
// Pencil neutron beam along +Z, starting at z = -53 cm (FLUKA BEAMPOS)
// Energy set via /gun/energy or /beam/energy, particle via /beam/particle
// ─────────────────────────────────────────────────────────────────
class PrimaryGeneratorAction : public G4VUserPrimaryGeneratorAction
{
public:
    PrimaryGeneratorAction();
    ~PrimaryGeneratorAction() override;

    void GeneratePrimaries(G4Event* event) override;

    G4double GetBeamEnergy() const;
    void     SetBeamEnergy(G4double E);   // MeV
    G4String GetBeamParticleName() const;
    void     SetBeamParticle(const G4String& name);

    // Primaries per event (/beam/perEvent, default 1): identical copies of the
    // beam particle in one vertex. Every tally is normalised per PRIMARY
    // (events x PerEvent(), see NumPrimaries in RunTagUtil), so results don't
    // depend on the setting. For GPU runs: one primary per event leaves each
    // Celeritas flush ~1e3 tracks; many primaries per event fill the buffer.
    static int  PerEvent() { return sPerEvent; }
    static void SetPerEvent(int n);

private:
    G4ParticleGun* fGun;
    PrimaryMessenger* fMessenger = nullptr;
    static int sPerEvent;
};
