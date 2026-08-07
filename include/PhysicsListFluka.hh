#pragma once
// ─────────────────────────────────────────────────────────────────
// PhysicsListFluka.hh
//
// Physics list variant for the FLUKA.CERN-interface hypothesis test
// (see g4fluka investigation: SLAB->DSTRM photon-spectrum discrepancy,
// traced to neutronInelastic-origin de-excitation gammas at every energy).
//
// This class is FTFP_BERT_HP in every respect (EM = G4EmStandardPhysics_
// option4, hadron elastic, decay, ion/stopping physics, HP neutron
// transport below 20 MeV, SetCuts / production cuts) EXCEPT that the
// neutronInelastic process (and, optionally, protonInelastic) is torn
// down after the base class builds it and rebuilt using the FLUKA.CERN
// interface (PEANUT) for E >= 20 MeV, exactly the way the interface's
// own reference physics list (G4_HP_CernFLUKAHadronInelastic_
// PhysicsList, in FlukaCern/FlukaInterface/source/fluka_G4_physics_
// list/) builds its neutron block -- G4's native G4ParticleHPInelastic
// still handles neutron inelastic below 20 MeV since the interface does
// not cover that range (untouched, as in stock FTFP_BERT_HP).
//
// Every other hadron species (pion, kaon, hyperons, ions, ...) is left
// exactly as stock FTFP_BERT_HP builds it -- native Bertini/FTFP, not
// FLUKA. This is a narrower swap than the interface's own example list,
// which replaces hadron-inelastic physics for ALL species.
//
// Requires compilation with G4_USE_FLUKA (see CMakeLists.txt) and a
// built FlukaInterface (see /scratch/jdervan/flukastudy/FlukaInterface).
// ─────────────────────────────────────────────────────────────────
#ifdef G4_USE_FLUKA

#include "FTFP_BERT_HP.hh"
#include "globals.hh"

class G4ParticleDefinition;

class PhysicsListFluka : public FTFP_BERT_HP
{
public:
    // swapProton: also replace protonInelastic with the FLUKA interface
    // (secondary proton-induced reactions contribute a smaller share of
    // the same de-excitation-gamma population; low-effort add-on to the
    // primary neutronInelastic swap).
    explicit PhysicsListFluka(G4int verbose = 1, G4bool swapProton = true);

    void ConstructProcess() override;

private:
    G4bool fSwapProton;

    // Replace <particle>Inelastic with a FLUKA-backed G4HadronInelasticProcess.
    // hpCutoverBelow20MeV: if true, keep G4's native G4ParticleHPInelastic
    // below 20 MeV (as done for neutron -- the interface doesn't cover
    // that range); if false, FLUKA covers the full reachable energy range
    // (as done for proton, matching the interface's own reference list).
    void ReplaceInelasticWithFLUKA(G4ParticleDefinition* particle,
                                    const G4String& processName,
                                    G4bool hpCutoverBelow20MeV);
};

#endif // G4_USE_FLUKA
