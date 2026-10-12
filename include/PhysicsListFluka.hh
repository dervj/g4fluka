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
    // xsOnly: cross-section-isolation diagnostic (Handoff 4, W50 50 MeV drift).
    // Keeps stock FTFP_BERT_HP's native Bertini/FTFP FINAL-STATE models for
    // neutronInelastic and only attaches FLUKAInelasticScatteringXS above the
    // 20 MeV HP range (same dataset order as the full interface: FLUKA XS,
    // then HP XS so HP keeps <=20 MeV). protonInelastic untouched. Selected
    // via G4FLUKA_PHYSLIST=nativemodel_flukaxs (see g4fluka.cc).
    // swapAllHadrons: production configuration for the G4+PEANUT vs FLUKA
    // paper (option B). On top of the n/p swap, also replaces the inelastic
    // process of every other hadron the interface's own reference list
    // (FLUKAHadronInelasticPhysicsConstructor) covers -- pi+-, kaons,
    // hyperons, anti-hyperons, light anti-ions, B/C hadrons -- with FLUKA
    // XS + model, while EM, decay, elastic, ion and stopping physics stay
    // stock FTFP_BERT_HP. Native-vs-interface is then a single variable
    // ("FLUKA hadronics on/off"). Selected via G4FLUKA_PHYSLIST=interface_allhad.
    explicit PhysicsListFluka(G4int verbose = 1, G4bool swapProton = true, G4bool xsOnly = false,
                              G4bool swapAllHadrons = false);

    void ConstructProcess() override;

private:
    G4bool fSwapProton;
    G4bool fXSOnly;
    G4bool fSwapAllHadrons;

    // Replace the inelastic process of every hadron outside n/p that the
    // interface's reference list covers. Keeps each process's native name
    // (e.g. "pi+Inelastic") so creator-process tallies stay comparable.
    void ReplaceOtherHadronsWithFLUKA();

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
