// ─────────────────────────────────────────────────────────────────
// g4fluka.cc  –  Main driver
//
// Geant4 analogue of the FLUKA g4fluka3.inp setup.
// Usage:
//   ./g4fluka run_W_500MeV.mac       (batch)
//   ./g4fluka                         (interactive)
// ─────────────────────────────────────────────────────────────────
#include "DetectorConstruction.hh"
#include "PrimaryGeneratorAction.hh"
#include "RunAction.hh"
#include "EventAction.hh"
#include "SteppingAction.hh"
#include "TrackingAction.hh"
#include "KillBelow.hh"
#include "BeamlineMode.hh"
#include "BeamlineSynRad.hh"

// Physics list – FTFP_BERT_HP is the standard for neutron work
// (HP = high-precision thermal neutrons; analogous to FLUKA PRECISIO + LOW-PWXS)
#include "FTFP_BERT_HP.hh"
#include "FTFP_BERT.hh"   // G4FLUKA_NOHP=1 only (paper illustration, no NeutronHP)
#include "G4HadronicParameters.hh"
#ifdef G4_USE_FLUKA
// FLUKA.CERN-interface variant (neutronInelastic, optionally protonInelastic
// replaced by PEANUT via the interface, E >= 20 MeV) -- see
// include/PhysicsListFluka.hh for what is/isn't touched relative to
// stock FTFP_BERT_HP.
#include "PhysicsListFluka.hh"
#include "FLUKAParticleTable.hh"
#ifdef G4FLUKA_SHIPPED
// build_shipped.sh only: the interface's own example list, generated from the
// shipped source with the class renamed and the two flags set off
#include "ShippedFlukaList.hh"
#endif
#endif

#include "G4RunManagerFactory.hh"
#include "G4UImanager.hh"
#ifndef G4FLUKA_BATCH
#include "G4UIExecutive.hh"
#include "G4VisExecutive.hh"
#endif
#include "G4SystemOfUnits.hh"

#include <cstdlib>

#include "G4VPhysicsConstructor.hh"
#include "G4PhysListUtil.hh"
#include "G4HadronicProcess.hh"
#include "G4CrossSectionDataStore.hh"
#include "CaptureIsoSelectXS.hh"
#include "NeutronHPCaptureDataPR119.hh"
#include "G4Neutron.hh"

// G4FLUKA_CAPXS=hp: capture isotope chosen by cross section, not abundance
// (CaptureIsoSelectXS.hh; phase0/W_DECAY_EDEP.md). Registered last, so it
// runs after the hadron physics has built nCapture; the element capture
// rate stays the stock G4NeutronHPCaptureData one.
// G4FLUKA_CAPXS=pr119: instead, the upstream fix (Geant4 PR #119, Bugzilla
// #2782) as a renamed copy of the patched G4NeutronHPCaptureData. The store
// uses only its last data set, so on top it replaces the stock one at every
// energy, as the patched class would.
class CaptureIsoXS : public G4VPhysicsConstructor
{
public:
    explicit CaptureIsoXS(G4bool pr119) : G4VPhysicsConstructor("CaptureIsoXS"), fPR119(pr119) {}
    void ConstructParticle() override {}
    void ConstructProcess() override
    {
        G4HadronicProcess* cap = G4PhysListUtil::FindCaptureProcess(G4Neutron::Neutron());
        if (cap && fPR119) {
            cap->AddDataSet(new NeutronHPCaptureDataPR119);
            return;
        }
        G4VCrossSectionDataSet* stock = nullptr;
        if (cap)
            for (auto* ds : cap->GetCrossSectionDataStore()->GetDataSetList())
                if (ds->GetName() == "NeutronHPCaptureXS") stock = ds;
        if (!stock)
            G4Exception("CaptureIsoXS", "capxs001", FatalException,
                        "nCapture has no NeutronHPCaptureXS (G4NeutronHPCaptureData) data set");
        cap->AddDataSet(new CaptureIsoSelectXS(stock));
    }

private:
    G4bool fPR119;
};

// G4FLUKA_ELASTIC_OFF=1 (diagnostic, R4 in PAPER_SPLIT_ROADMAP.md): hadron
// elastic switched off as FLUKA's "THRESHOLd 0 0 2.0" does -- every hadron
// and ion at all energies, except neutrons below 20 MeV (NeutronHP elastic
// stays, as FLUKA's low-energy neutron transport does). A zero data set on
// top of each hadElastic store; below its threshold the store falls through
// to the stock data sets (G4CrossSectionDataStore::GetIsoCrossSection).
#include "G4VCrossSectionDataSet.hh"
#include "G4DynamicParticle.hh"
#include "G4ParticleTable.hh"
class ZeroElasticXS : public G4VCrossSectionDataSet
{
public:
    explicit ZeroElasticXS(G4double emin) : G4VCrossSectionDataSet("ZeroElasticXS"), fEmin(emin) {}
    G4bool IsElementApplicable(const G4DynamicParticle* dp, G4int, const G4Material*) override
    { return dp->GetKineticEnergy() >= fEmin; }
    G4double GetElementCrossSection(const G4DynamicParticle*, G4int, const G4Material*) override
    { return 0.; }
private:
    G4double fEmin;
};
class ElasticOff : public G4VPhysicsConstructor
{
public:
    ElasticOff() : G4VPhysicsConstructor("ElasticOff") {}
    void ConstructParticle() override {}
    void ConstructProcess() override
    {
        auto* it = G4ParticleTable::GetParticleTable()->GetIterator();
        it->reset();
        G4int n = 0;
        while ((*it)()) {
            const G4ParticleDefinition* p = it->value();
            G4HadronicProcess* el = G4PhysListUtil::FindElasticProcess(p);
            if (!el) continue;
            const G4double emin = (p == G4Neutron::Neutron()) ? 20.*MeV : 0.;
            el->AddDataSet(new ZeroElasticXS(emin));
            G4cout << "  ElasticOff: " << p->GetParticleName() << " " << el->GetProcessName()
                   << " zero above " << emin / MeV << " MeV" << G4endl;
            ++n;
        }
        if (!G4PhysListUtil::FindElasticProcess(G4Neutron::Neutron()))
            G4Exception("ElasticOff", "eloff001", FatalException, "neutron has no hadElastic process");
        G4cout << "  ElasticOff: " << n << " elastic processes zeroed" << G4endl;
    }
};

// G4FLUKA_NELMODEL=diffuse|lhep (diagnostic, R4 thin-W angular test,
// W_ELASTIC.md): the neutron hadElastic model above 19.5 MeV, stock
// hElasticCHIPS, is replaced by G4DiffuseElastic (the model of the shipped
// G4HadronDElasticPhysics) or G4HadronElastic (hElasticLHEP). Cross
// sections and NeutronHP elastic below 20 MeV stay as they are, so only the
// angular distribution changes. CHIPS is disabled by moving its energy
// window out of reach.
#include "G4DiffuseElastic.hh"
#include "G4HadronElastic.hh"
class NeutronElasticModel : public G4VPhysicsConstructor
{
public:
    explicit NeutronElasticModel(G4String which) : G4VPhysicsConstructor("NeutronElasticModel"), fWhich(which) {}
    void ConstructParticle() override {}
    void ConstructProcess() override
    {
        G4HadronicProcess* el = G4PhysListUtil::FindElasticProcess(G4Neutron::Neutron());
        if (!el) G4Exception("NeutronElasticModel", "nelm001", FatalException, "neutron has no hadElastic process");
        G4HadronicInteraction* chips = el->GetHadronicModel("hElasticCHIPS");
        if (!chips) G4Exception("NeutronElasticModel", "nelm002", FatalException, "neutron hadElastic has no hElasticCHIPS");
        chips->SetMinEnergy(1.e20 * CLHEP::TeV);
        chips->SetMaxEnergy(1.e20 * CLHEP::TeV);
        G4HadronicInteraction* m = nullptr;
        if (fWhich == "diffuse")   m = new G4DiffuseElastic();
        else if (fWhich == "lhep") m = new G4HadronElastic();
        else G4Exception("NeutronElasticModel", "nelm003", FatalException, "G4FLUKA_NELMODEL must be diffuse or lhep");
        m->SetMinEnergy(19.5 * CLHEP::MeV);
        m->SetMaxEnergy(100. * CLHEP::TeV);
        el->RegisterMe(m);
        G4cout << "  NeutronElasticModel: hElasticCHIPS disabled; " << m->GetModelName()
               << " 19.5 MeV - 100 TeV" << G4endl;
    }
private:
    G4String fWhich;
};

#ifdef G4_USE_FLUKA
#include "FLUKAInelasticScatteringXS.hh"
#include "FLUKANuclearInelasticModel.hh"
#include "G4Gamma.hh"
#include "G4HadronInelasticProcess.hh"
#include "G4PhysicsListHelper.hh"
#include "G4ProcessManager.hh"

// G4FLUKA_PHOTONUC=fluka (diagnostic, interface modes only): gamma's
// photonNuclear rebuilt with the FLUKA interface's cross section and final
// state, which the backend supports for photons (kproj 7: PPHCHO cross
// section, EVENTV final state) but the shipped constructor never registers.
// Needs /process/em/UseGeneralProcess false, since with the general process
// photonNuclear lives inside it rather than in gamma's process list.
class FlukaPhotoNuclear : public G4VPhysicsConstructor
{
public:
    FlukaPhotoNuclear() : G4VPhysicsConstructor("FlukaPhotoNuclear") {}
    void ConstructParticle() override {}
    void ConstructProcess() override
    {
        G4ProcessManager* pm = G4Gamma::Gamma()->GetProcessManager();
        G4VProcess* stock = pm->GetProcess("photonNuclear");
        if (!stock)
            G4Exception("FlukaPhotoNuclear", "pn001", FatalException,
                        "gamma has no photonNuclear process (UseGeneralProcess must be false)");
        pm->RemoveProcess(stock);
        auto* proc = new G4HadronInelasticProcess("photonNuclear", G4Gamma::Gamma());
        proc->AddDataSet(new FLUKAInelasticScatteringXS());
        proc->RegisterMe(new FLUKANuclearInelasticModel());
        G4PhysicsListHelper::GetPhysicsListHelper()->RegisterProcess(proc, G4Gamma::Gamma());
    }
};
#endif

#ifdef G4FLUKA_CELERITAS
// Celeritas (GPU EM offload): e-/e+/gamma handed to Celeritas through the
// Geant4 tracking manager. CELER_DISABLE=1 at run time gives plain Geant4
// from the same binary; CELER_KILL_OFFLOAD=1 kills those tracks instead.
#include <accel/AlongStepFactory.hh>
#include <accel/SetupOptions.hh>
#include <accel/TrackingManagerConstructor.hh>
#include <accel/TrackingManagerIntegration.hh>
#include <celeritas/inp/Field.hh>
#include "CelerBeamline.hh"
#include "CelerRouter.hh"
#include "G4LogicalVolume.hh"

namespace
{
celeritas::SetupOptions MakeCelerOptions()
{
    celeritas::SetupOptions opts;
    // Track-buffer sizes for CPU execution, from Celeritas's
    // trackingmanager-offload example; GPU runs override them with the
    // /celer/ macro commands.
    opts.max_num_tracks = 2024;
    opts.initializer_capacity = 2024 * 128;
    // Celeritas has no EmStandard single Coulomb scattering, which
    // FTFP_BERT's EM option 0 pairs with WentzelVI MSC above 100 MeV
    opts.ignore_processes = {"CoulombScat"};
    // no magnetic field
    opts.make_along_step = celeritas::UniformAlongStepFactory();
    // BoundarySD scores the slab exit in vacuum, where nothing is deposited
    opts.sd.ignore_zero_deposition = false;
    opts.output_file = "celeritas.out.json";
    if (BeamlineMode::Enabled()) {
        // Beamline mode (CelerBeamline.hh). Solenoid: uniform field over its
        // volumes, read lazily (Celeritas setup runs after the geometry and
        // field are built); quads/dipoles: none (field-free in Celeritas).
        // Two-argument form: both the to_inp path and the factory's own
        // operator() read the volumes from it.
        opts.make_along_step = celeritas::UniformAlongStepFactory(
            [] {
                celeritas::inp::UniformField f;  // tesla
                G4ThreeVector b;
                std::vector<const G4LogicalVolume*> lvs;
                // G4FLUKA_CELER_NOFIELD=1: no field in Celeritas (timing diagnostic)
                const char* nf = std::getenv("G4FLUKA_CELER_NOFIELD");
                if (!(nf && G4String(nf) == "1") && BeamlineMode::SolenoidForCeleritas(b, lvs))
                    f.strength = {b.x(), b.y(), b.z()};
                return f;
            },
            [] {
                G4ThreeVector b;
                std::vector<const G4LogicalVolume*> lvs;
                if (!BeamlineMode::SolenoidForCeleritas(b, lvs)) {
                    G4cout << "[celer-beamline] no field in Celeritas" << G4endl;
                    return lvs;
                }
                G4cout << "[celer-beamline] uniform field (" << b.x() << ", " << b.y() << ", " << b.z() << ") T in";
                for (auto* lv : lvs) G4cout << " " << lv->GetName();
                G4cout << "; quad/dipole volumes field-free in Celeritas" << G4endl;
                return lvs;
            });
        // SR (BeamlineSynRad.hh) acts on e+- above 0.5 GeV, which stay in Geant4
        opts.ignore_processes.push_back("SynRad");
        // Entry SD (BeamlineMode.cc) reads the pre-step point and the particle;
        // the track is killed in that step (zero length, so no deposition)
        opts.sd.ignore_zero_deposition = false;
        opts.sd.locate_touchable = false;
        opts.sd.locate_touchable_post = false;
        opts.sd.post = {false, false, false, false};
        opts.sd.step_length = false;
        // black holes: kill Celeritas tracks inside them
        opts.add_user_actions = CelerBeamline::AddUserActions;
    }
    return opts;
}
}  // namespace
#endif

int main(int argc, char** argv)
{
    // ── Run manager ───────────────────────────────────────────────
    auto* runMgr = G4RunManagerFactory::CreateRunManager(
        G4RunManagerType::SerialOnly);

    // ── Detector ─────────────────────────────────────────────────
    // Beamline mode (G4FLUKA_BEAMLINE_GDML, BeamlineMode.hh): lattice GDML +
    // fields + BIB source instead of the slab.
    const bool beamline = BeamlineMode::Enabled();
    DetectorConstruction* det = nullptr;
    if (beamline) {
        runMgr->SetUserInitialization(new BeamlineDetector());
    } else {
        det = new DetectorConstruction();
        runMgr->SetUserInitialization(det);
    }

    // ── Physics list ──────────────────────────────────────────────
    // FTFP_BERT_HP:
    //  • BERT  = Bertini cascade (< ~10 GeV)  ≈ FLUKA intra-nuclear cascade
    //  • FTFP  = Fritiof string model (> ~4 GeV)
    //  • HP    = G4NDL high-precision neutron data (thermal–20 MeV)
    //            analogous to FLUKA LOW-PWXS + h_polyethy S(α,β)
    // Thresholds: production cut set globally below to match FLUKA
    //   PART-THRES NEUTRON 1e-14 GeV → transport down to 0 kinetic energy
    //   EMFCUT e+/e- 1 MeV, gamma 0.1 MeV  (FLUKA EMFCUT cards)
    //
    // FLUKA.CERN-interface hypothesis test: set G4FLUKA_PHYSLIST=interface
    // (built with G4_USE_FLUKA=1) to swap neutronInelastic/protonInelastic
    // for the FLUKA (PEANUT) interface instead of Bertini/FTFP, holding
    // everything else in FTFP_BERT_HP fixed. Default (unset, or any other
    // value) is the stock, unmodified FTFP_BERT_HP used by every other run.
    G4VModularPhysicsList* physicsList = nullptr;
    G4bool usingFlukaInterface = false;
    G4bool flukaXSOnly = false;   // native models + FLUKA XS only (diagnostic)
    G4bool flukaAllHadrons = false;   // interface_allhad: production config (all hadrons swapped)
    G4bool flukaShipped = false;   // interface_shipped: the interface's example list (build_shipped.sh)
#ifdef G4_USE_FLUKA
    if (const char* env = std::getenv("G4FLUKA_PHYSLIST")) {
        const G4String val(env);
        usingFlukaInterface = (val == "interface" || val == "fluka" || val == "nativemodel_flukaxs"
                               || val == "interface_allhad" || val == "interface_shipped");
        flukaXSOnly = (val == "nativemodel_flukaxs");
        flukaAllHadrons = (val == "interface_allhad");
        flukaShipped = (val == "interface_shipped");
    }
#endif
    // G4FLUKA_NOHP=1 (native only): stock FTFP_BERT instead of FTFP_BERT_HP,
    // i.e. no NeutronHP below 20 MeV (paper-1 illustration of the baseline
    // choices). NRESP71 and the capture-isotope fix are NeutronHP-only, so
    // they have nothing to act on in this list.
    const char* nohpEnv = std::getenv("G4FLUKA_NOHP");
    const G4bool noHP = nohpEnv && G4String(nohpEnv) == "1";
    if (noHP && usingFlukaInterface)
        G4Exception("g4fluka", "nohp001", FatalException, "G4FLUKA_NOHP=1 is native only");
    if (noHP) {
        G4cout << "\n*** g4fluka: G4FLUKA_NOHP=1 -- running STOCK FTFP_BERT (no NeutronHP, no FLUKA physics) ***\n" << G4endl;
    } else if (!usingFlukaInterface) {
        // Stock FTFP_BERT_HP -- legitimate for native runs, but with the
        // interface build previously easy to hit by accident (forgotten
        // G4FLUKA_PHYSLIST), so say so loudly. Non-interface builds print it
        // too: the job wrapper's native check looks for this line.
        G4cout << "\n*** g4fluka: G4FLUKA_PHYSLIST not set to an interface mode -- "
               << "running STOCK FTFP_BERT_HP (no FLUKA physics) ***\n" << G4endl;
    }
    if (usingFlukaInterface) {
#ifdef G4_USE_FLUKA
#  ifdef G4FLUKA_SHIPPED
        if (flukaShipped) physicsList = new ShippedFlukaList(1);
#  endif
        if (flukaShipped && !physicsList)
            G4Exception("g4fluka", "shipped001", FatalException, "interface_shipped needs build_shipped.sh");
        if (!physicsList) physicsList = new PhysicsListFluka(1, true, flukaXSOnly, flukaAllHadrons);
#endif
    } else if (noHP) {
        physicsList = new FTFP_BERT();
    } else {
        physicsList = new FTFP_BERT_HP();
    }
    if (!flukaShipped) physicsList->SetDefaultCutValue(0.1*mm);   // the shipped list keeps its own cuts
    // G4FLUKA_CAPXS=hp|pr119: per-isotope capture XS (see CaptureIsoXS above).
    if (const char* env = std::getenv("G4FLUKA_CAPXS"); env && G4String(env) == "hp") {
        G4cout << "\n*** g4fluka: G4FLUKA_CAPXS=hp -- capture isotope by cross section (CaptureIsoSelectXS) ***\n" << G4endl;
        physicsList->RegisterPhysics(new CaptureIsoXS(false));
    } else if (env && G4String(env) == "pr119") {
        G4cout << "\n*** g4fluka: G4FLUKA_CAPXS=pr119 -- capture isotope by cross section (Geant4 PR #119) ***\n" << G4endl;
        physicsList->RegisterPhysics(new CaptureIsoXS(true));
    } else if (env) {
        G4Exception("g4fluka", "capxs002", FatalException, "G4FLUKA_CAPXS must be hp or pr119");
    }
    if (const char* env = std::getenv("G4FLUKA_ELASTIC_OFF"); env && G4String(env) == "1") {
        G4cout << "\n*** g4fluka: G4FLUKA_ELASTIC_OFF=1 -- hadron elastic off (neutrons above 20 MeV only) ***\n" << G4endl;
        physicsList->RegisterPhysics(new ElasticOff);
    }
    if (const char* env = std::getenv("G4FLUKA_NELMODEL"); env && *env) {
        G4cout << "\n*** g4fluka: G4FLUKA_NELMODEL=" << env << " -- neutron elastic model above 19.5 MeV replaced ***\n" << G4endl;
        physicsList->RegisterPhysics(new NeutronElasticModel(env));
    }
#ifdef G4_USE_FLUKA
    if (const char* env = std::getenv("G4FLUKA_PHOTONUC"); env && G4String(env) == "fluka") {
        if (!usingFlukaInterface)
            G4Exception("g4fluka", "pn002", FatalException, "G4FLUKA_PHOTONUC=fluka needs an interface mode");
        G4cout << "\n*** g4fluka: G4FLUKA_PHOTONUC=fluka -- photonNuclear from the FLUKA interface ***\n" << G4endl;
        physicsList->RegisterPhysics(new FlukaPhotoNuclear);
    }
#endif
    // G4FLUKA_BEAMLINE_SYNRAD=1 (beamline mode): FLUKA SYRASTEP-like synchrotron
    // radiation for e+- in vacuum with a field (BeamlineSynRad.hh)
    if (beamline)
        if (G4VPhysicsConstructor* sr = BeamlineSynRad::MakeIfEnabled()) physicsList->RegisterPhysics(sr);
#ifdef G4FLUKA_CELERITAS
    auto& celerTmi = celeritas::TrackingManagerIntegration::Instance();
    physicsList->RegisterPhysics(new celeritas::TrackingManagerConstructor(&celerTmi));
    celerTmi.SetOptions(MakeCelerOptions());
#endif
    runMgr->SetUserInitialization(physicsList);
#ifdef G4_USE_FLUKA
    if (usingFlukaInterface) {
        // FLUKA <-> G4 particle-conversion tables; must be initialized
        // once, after SetUserInitialization(physicsList), before the run
        // starts (mirrors ProcessLevel/CrossSection/HadronNucleusXS.cc,
        // the interface's own reference main()).
        fluka_particle_table::initialize();
    }
#endif

    // ── User actions ─────────────────────────────────────────────
    if (beamline) runMgr->SetUserAction(new BeamlinePrimaryGenerator());
    else runMgr->SetUserAction(new PrimaryGeneratorAction());

    auto* runAction = new RunAction();
    runMgr->SetUserAction(runAction);

    auto* eventAction = new EventAction();
    runMgr->SetUserAction(eventAction);

    if (beamline) {
        runMgr->SetUserAction(new BeamlineSteppingAction());
        runMgr->SetUserAction(new BeamlineTrackingAction());  // + prompt/delayed tagging
    } else {
        // SteppingAction needs the detector for geometry queries
        auto* steppingAction = new SteppingAction(det);
        runMgr->SetUserAction(steppingAction);

        // Prompt/delayed tagging for the scorers' *Prompt_*.csv copies
        runMgr->SetUserAction(new TrackingAction());
    }

    // Timing diagnostic: G4FLUKA_KILLBELOW_MEV="g,e-,e+" (KillBelow.hh)
    if (KillBelow::Get().on) {
        runMgr->SetUserAction(new KillBelow::StackingAction());
        G4cout << "*** g4fluka: G4FLUKA_KILLBELOW_MEV -- e-/e+/gamma killed below threshold (timing only) ***" << G4endl;
    }

    // ── UI/Vis or batch ──────────────────────────────────────────
    G4UImanager* UI = G4UImanager::GetUIpointer();

    if (argc > 1) {
        // Batch mode: execute macro
        G4String macFile = argv[1];
        UI->ApplyCommand("/control/execute " + macFile);
    } else {
#ifdef G4FLUKA_BATCH
        // batch-only build (build_g4v114.sh): no UI/vis libraries linked
        G4cerr << "usage: g4fluka <macro> (batch-only build)" << G4endl;
        return 1;
#else
        // Interactive mode
        G4UIExecutive* uiExec = new G4UIExecutive(argc, argv);
        G4VisManager* visMgr = new G4VisExecutive();
        visMgr->Initialize();
        UI->ApplyCommand("/control/execute macros/init_vis.mac");
        uiExec->SessionStart();
        delete uiExec;
        delete visMgr;
#endif
    }

#ifdef G4FLUKA_CELERITAS
    if (CelerRouter::Enabled()) CelerRouter::Report();
    if (CelerBeamline::Active()) CelerBeamline::Report();
#endif
    delete runMgr;
    return 0;
}
