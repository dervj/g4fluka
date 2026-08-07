#ifdef G4_USE_FLUKA

#include "PhysicsListFluka.hh"

// G4
#include "G4ParticleDefinition.hh"
#include "G4Neutron.hh"
#include "G4Proton.hh"
#include "G4ProcessManager.hh"
#include "G4ProcessVector.hh"
#include "G4VProcess.hh"
#include "G4PhysicsListHelper.hh"
#include "G4HadronInelasticProcess.hh"
#include "G4ParticleHPInelasticData.hh"
#include "G4ParticleHPInelastic.hh"
#include "G4SystemOfUnits.hh"
#include "G4Exception.hh"

// FLUKA.CERN interface (source/fluka_G4_physics_list, source/fluka5/...)
#include "FLUKAInelasticScatteringXS.hh"
#include "FLUKANuclearInelasticModel.hh"
#include "fluka_interface.hh"

namespace {
    // Interface floor -- matches FLUKAHadronInelasticPhysicsConstructor's
    // fNeutronHPMaxE / fNeutronFLUKAMinE (both 20 MeV there too).
    constexpr G4double kFlukaMinE = 20. * CLHEP::MeV;
    constexpr G4double kHPMaxE    = 20. * CLHEP::MeV;
}

PhysicsListFluka::PhysicsListFluka(G4int verbose, G4bool swapProton)
    : FTFP_BERT_HP(verbose), fSwapProton(swapProton)
{
    if (verbose > 0) {
        G4cout << "<<< Geant4 Physics List simulation engine: PhysicsListFluka"
               << " (FTFP_BERT_HP + FLUKA.CERN neutronInelastic"
               << (fSwapProton ? " + protonInelastic" : "")
               << ")" << G4endl << G4endl;
    }

    // Bring up the FLUKA.CERN interface -- must happen before any FLUKA
    // model/XS is exercised. Same call, same flags, as the interface's own
    // reference physics list (G4_HP_CernFLUKAHadronInelastic_PhysicsList).
    const G4bool activateCoalescence = true;
    const G4bool activateHeavyFragmentsEvaporation = true;
    fluka_interface::initialize(activateCoalescence, activateHeavyFragmentsEvaporation);
}

void PhysicsListFluka::ConstructProcess()
{
    // Build EVERYTHING exactly as stock FTFP_BERT_HP does first: EM
    // (G4EmStandardPhysics_option4), hadron elastic, native hadron
    // inelastic (incl. neutronInelastic/protonInelastic), decay, ion,
    // stopping physics, HP neutron transport, and SetCuts (called
    // separately by the run manager). Nothing here is reimplemented --
    // it's the base class's own ConstructProcess().
    FTFP_BERT_HP::ConstructProcess();

    // Now surgically replace neutronInelastic (always -- this is the
    // process driving ~75-95% of the scored photon flux, see g4fluka
    // procdiag investigation) and, optionally, protonInelastic.
    ReplaceInelasticWithFLUKA(G4Neutron::Neutron(), "neutronInelastic", true);
    if (fSwapProton) {
        ReplaceInelasticWithFLUKA(G4Proton::Proton(), "protonInelastic", false);
    }
}

void PhysicsListFluka::ReplaceInelasticWithFLUKA(G4ParticleDefinition* particle,
                                                  const G4String& processName,
                                                  G4bool hpCutoverBelow20MeV)
{
    G4ProcessManager* pmanager = particle->GetProcessManager();
    if (!pmanager) {
        G4Exception("PhysicsListFluka::ReplaceInelasticWithFLUKA", "NoProcMgr",
                    FatalException, "Particle has no process manager.");
        return;
    }

    // Remove whatever stock FTFP_BERT_HP just registered as <processName>
    // (native BGG cross sections + Bertini/FTFP cascade models). Not
    // explicitly deleted -- G4 hadronic processes are never deleted by any
    // G4 physics list (see FLUKAHadronInelasticPhysicsConstructor.cc's own
    // comment on this); reclaimed at process exit.
    G4ProcessVector* procList = pmanager->GetProcessList();
    for (std::size_t i = 0; i < procList->size(); ++i) {
        G4VProcess* proc = (*procList)[i];
        if (proc->GetProcessName() == processName) {
            pmanager->RemoveProcess(proc);
            break;
        }
    }

    const auto helper = G4PhysicsListHelper::GetPhysicsListHelper();

    // Fresh <processName>, backed by the FLUKA.CERN interface (PEANUT
    // intranuclear cascade + evaporation/deexcitation) for E >= 20 MeV --
    // the interface's floor.
    auto* process = new G4HadronInelasticProcess(processName, particle);
    helper->RegisterProcess(process, particle);

    auto* flukaXS = new FLUKAInelasticScatteringXS();
    process->AddDataSet(flukaXS);

    auto* flukaModel = new FLUKANuclearInelasticModel();
    if (hpCutoverBelow20MeV) {
        flukaModel->SetMinEnergy(kFlukaMinE);
    }
    process->RegisterMe(flukaModel);

    if (hpCutoverBelow20MeV) {
        // Below the interface's floor, fall back to G4's native HP
        // inelastic model -- exactly as stock FTFP_BERT_HP does for
        // neutronInelastic, and as the interface's own reference physics
        // list does. Cascade/secondary neutrons that drop below 20 MeV
        // mid-shower land here even inside this "interface" physics list;
        // that's expected (the interface doesn't cover that range), not a
        // bug -- see g4fluka investigation task notes on interpreting the
        // 50 MeV point in particular.
        auto* hpXS = new G4ParticleHPInelasticData(particle);
        process->AddDataSet(hpXS);
        auto* hpModel = new G4ParticleHPInelastic(particle, "NeutronHPInelastic");
        hpModel->SetMaxEnergy(kHPMaxE);
        process->RegisterMe(hpModel);
    }
}

#endif // G4_USE_FLUKA
