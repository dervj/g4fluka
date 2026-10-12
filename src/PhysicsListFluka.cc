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
#include "G4HadronicProcess.hh"
#include "G4ParticleHPInelasticData.hh"
#include "G4ParticleHPInelastic.hh"
#include "G4SystemOfUnits.hh"
#include "G4Exception.hh"
#include "G4VCrossSectionDataSet.hh"
#include "G4DynamicParticle.hh"
#include "G4ParticleTable.hh"
#include "G4HadParticles.hh"
#include "G4HadronicParameters.hh"
#include <cstdlib>
#include <cstdio>
#include <vector>

// FLUKA.CERN interface (source/fluka_G4_physics_list, source/fluka5/...)
#include "FLUKAInelasticScatteringXS.hh"
#include "FLUKANuclearInelasticModel.hh"
#include "fluka_interface.hh"

namespace {
    // Diagnostic (Handoff 4, xs-only mode): FLUKA inelastic XS restricted to a
    // kinetic-energy window [lo,hi); outside it the previously registered
    // dataset (native BGG, or HP <=20 MeV) is used, since G4CrossSectionDataStore
    // takes the last-added applicable dataset. Used to localise WHICH energy
    // range of the native-vs-FLUKA cross-section difference drives the
    // 50 MeV depth drift. Step discontinuities at the window edges are expected.
    class WindowedFlukaXS final : public G4VCrossSectionDataSet {
    public:
        WindowedFlukaXS(G4double lo, G4double hi)
            : G4VCrossSectionDataSet("WindowedFlukaXS"), fLo(lo), fHi(hi),
              fInner(new FLUKAInelasticScatteringXS()) {}
        void CrossSectionDescription(std::ostream& os) const override {
            os << "WindowedFlukaXS: FLUKA inelastic XS only for " << fLo/CLHEP::MeV
               << " <= E < " << fHi/CLHEP::MeV << " MeV\n";
        }
        G4bool IsElementApplicable(const G4DynamicParticle*, G4int, const G4Material*) override {
            return false;
        }
        G4bool IsIsoApplicable(const G4DynamicParticle* p, G4int Z, G4int A,
                               const G4Element* e, const G4Material* m) override {
            const G4double ke = p->GetKineticEnergy();
            return ke >= fLo && ke < fHi && fInner->IsIsoApplicable(p, Z, A, e, m);
        }
        G4double GetIsoCrossSection(const G4DynamicParticle* p, G4int Z, G4int A,
                                    const G4Isotope* i, const G4Element* e,
                                    const G4Material* m) override {
            return fInner->GetIsoCrossSection(p, Z, A, i, e, m);
        }
    private:
        G4double fLo, fHi;
        FLUKAInelasticScatteringXS* fInner;
    };

    // Read a 0/1 switch from the environment; unset -> default, anything
    // other than "0"/"1" is fatal so a typo can't silently pick a setting.
    G4bool EnvFlag(const char* name, G4bool defaultValue) {
        const char* v = std::getenv(name);
        if (!v) return defaultValue;
        const G4String s(v);
        if (s == "1") return true;
        if (s == "0") return false;
        G4Exception("PhysicsListFluka", "BadEnvFlag", FatalException,
                    (G4String(name) + " must be 0 or 1, got '" + s + "'").c_str());
        return defaultValue;
    }

    // Interface floor -- matches FLUKAHadronInelasticPhysicsConstructor's
    // fNeutronHPMaxE / fNeutronFLUKAMinE (both 20 MeV there too).
    constexpr G4double kFlukaMinE = 20. * CLHEP::MeV;
    constexpr G4double kHPMaxE    = 20. * CLHEP::MeV;
}

PhysicsListFluka::PhysicsListFluka(G4int verbose, G4bool swapProton, G4bool xsOnly,
                                   G4bool swapAllHadrons)
    : FTFP_BERT_HP(verbose), fSwapProton(swapProton), fXSOnly(xsOnly),
      fSwapAllHadrons(swapAllHadrons)
{
    if (verbose > 0) {
        G4cout << "<<< Geant4 Physics List simulation engine: PhysicsListFluka"
               << " (FTFP_BERT_HP + FLUKA.CERN neutronInelastic"
               << (fSwapProton ? " + protonInelastic" : "")
               << (fSwapAllHadrons ? " + all other hadron inelastic" : "")
               << ")" << G4endl << G4endl;
    }

    // Bring up the FLUKA.CERN interface -- must happen before any FLUKA
    // model/XS is exercised. Defaults (both on) match the interface's own
    // reference physics list (G4_HP_CernFLUKAHadronInelastic_PhysicsList).
    // Standalone FLUKA decks without PHYSICS COALESCE / EVAPORAT cards (the
    // MAIA BIB deck, the original Mac reference runs) do NOT activate these,
    // so G4FLUKA_COALESCE=0 / G4FLUKA_HEAVYFRAG=0 let the interface be
    // matched to whichever standalone configuration it is compared with.
    const G4bool activateCoalescence = EnvFlag("G4FLUKA_COALESCE", true);
    const G4bool activateHeavyFragmentsEvaporation = EnvFlag("G4FLUKA_HEAVYFRAG", true);
    G4cout << "PhysicsListFluka: FLUKA coalescence "
           << (activateCoalescence ? "ON" : "OFF")
           << ", heavy-fragment evaporation "
           << (activateHeavyFragmentsEvaporation ? "ON" : "OFF") << G4endl;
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

    if (fXSOnly) {
        // Cross-section-isolation diagnostic: keep native neutronInelastic
        // models, swap only the cross section above the HP range. Dataset
        // priority is last-added-first, so add FLUKA XS then HP XS again so
        // HP still owns <=20 MeV (mirrors ReplaceInelasticWithFLUKA's order).
        auto* nproc = dynamic_cast<G4HadronicProcess*>(
            G4Neutron::Neutron()->GetProcessManager()->GetProcess("neutronInelastic"));
        if (!nproc) {
            G4Exception("PhysicsListFluka::ConstructProcess", "NoNeutronInel",
                        FatalException, "neutronInelastic not found.");
            return;
        }
        // Optional energy window (MeV) for the FLUKA XS: G4FLUKA_XSWIN="lo,hi".
        // Unset -> FLUKA XS at all energies (previous behaviour).
        if (const char* w = std::getenv("G4FLUKA_XSWIN")) {
            double lo = 0., hi = 0.;
            if (std::sscanf(w, "%lf,%lf", &lo, &hi) == 2) {
                G4cout << "PhysicsListFluka: FLUKA XS window [" << lo << "," << hi << ") MeV" << G4endl;
                nproc->AddDataSet(new WindowedFlukaXS(lo*CLHEP::MeV, hi*CLHEP::MeV));
            } else {
                G4Exception("PhysicsListFluka", "BadXSWIN", FatalException, "G4FLUKA_XSWIN must be 'lo,hi' in MeV");
            }
        } else {
            nproc->AddDataSet(new FLUKAInelasticScatteringXS());
        }
        nproc->AddDataSet(new G4ParticleHPInelasticData(G4Neutron::Neutron()));
        return;
    }

    // Now surgically replace neutronInelastic (always -- this is the
    // process driving ~75-95% of the scored photon flux, see g4fluka
    // procdiag investigation) and, optionally, protonInelastic.
    ReplaceInelasticWithFLUKA(G4Neutron::Neutron(), "neutronInelastic", true);
    if (fSwapProton) {
        ReplaceInelasticWithFLUKA(G4Proton::Proton(), "protonInelastic", false);
    }
    if (fSwapAllHadrons) {
        ReplaceOtherHadronsWithFLUKA();
    }
}

void PhysicsListFluka::ReplaceOtherHadronsWithFLUKA()
{
    // Same particle set, and same heavy-hadron gating, as
    // FLUKAHadronInelasticPhysicsConstructor::ConstructProcess().
    std::vector<G4int> pdgIds = {211, -211};
    const auto& kaons = G4HadParticles::GetKaons();
    pdgIds.insert(pdgIds.end(), kaons.begin(), kaons.end());

    const auto param = G4HadronicParameters::Instance();
    if (param->GetMaxEnergy() > param->EnergyThresholdForHeavyHadrons()) {
        for (const auto* list : {&G4HadParticles::GetHyperons(),
                                 &G4HadParticles::GetAntiHyperons(),
                                 &G4HadParticles::GetLightAntiIons()}) {
            pdgIds.insert(pdgIds.end(), list->begin(), list->end());
        }
        if (param->EnableBCParticles()) {
            const auto& bc = G4HadParticles::GetBCHadrons();
            pdgIds.insert(pdgIds.end(), bc.begin(), bc.end());
        }
    }

    G4ParticleTable* table = G4ParticleTable::GetParticleTable();
    G4int nSwapped = 0;
    for (G4int pdg : pdgIds) {
        G4ParticleDefinition* particle = table->FindParticle(pdg);
        if (!particle || !particle->GetProcessManager()) continue;

        // Find the stock inelastic process by subtype, not by name, so
        // naming differences across particle families don't matter.
        G4String procName = particle->GetParticleName() + "Inelastic";
        G4ProcessVector* procList = particle->GetProcessManager()->GetProcessList();
        for (std::size_t i = 0; i < procList->size(); ++i) {
            G4VProcess* proc = (*procList)[i];
            if (proc->GetProcessType() == fHadronic &&
                proc->GetProcessSubType() == fHadronInelastic) {
                procName = proc->GetProcessName();
                break;
            }
        }
        ReplaceInelasticWithFLUKA(particle, procName, false);
        ++nSwapped;
    }
    G4cout << "PhysicsListFluka: FLUKA inelastic swapped in for " << nSwapped
           << " hadron species beyond n/p" << G4endl;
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
