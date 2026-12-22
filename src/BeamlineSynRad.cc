#include "BeamlineSynRad.hh"

#include "G4DipBustGenerator.hh"
#include "G4DynamicParticle.hh"
#include "G4Electron.hh"
#include "G4Field.hh"
#include "G4FieldManager.hh"
#include "G4Gamma.hh"
#include "G4Material.hh"
#include "G4PhysicalConstants.hh"
#include "G4Positron.hh"
#include "G4ProcessManager.hh"
#include "G4PropagatorInField.hh"
#include "G4Step.hh"
#include "G4SynchrotronRadiation.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4TransportationManager.hh"
#include "G4VPhysicsConstructor.hh"

#include <cfloat>
#include <cmath>
#include <cstdlib>

namespace
{
long gPhotons = 0;
double gEnergy = 0.;
constexpr double kVacuumDensity = 1e-10 * g / cm3;

class FlukaLikeSynRad final : public G4SynchrotronRadiation
{
public:
    explicit FlukaLikeSynRad(double thr) : G4SynchrotronRadiation("SynRad"), fThr(thr) {}

    G4double GetMeanFreePath(const G4Track& t, G4double prev, G4ForceCondition* c) override
    {
        *c = NotForced;
        const G4Material* m = t.GetMaterial();
        if (!m || m->GetDensity() > kVacuumDensity) return DBL_MAX;  // SYRASTEP note 1: vacuum only
        return G4SynchrotronRadiation::GetMeanFreePath(t, prev, c);
    }

    // G4SynchrotronRadiation::PostStepDoIt (11.4) with FLUKA's threshold rules.
    G4VParticleChange* PostStepDoIt(const G4Track& track, const G4Step& step) override
    {
        aParticleChange.Initialize(track);
        const G4DynamicParticle* dp = track.GetDynamicParticle();
        const double mass = dp->GetMass();
        const double gamma = dp->GetTotalEnergy() / mass;
        const double q = dp->GetDefinition()->GetPDGCharge();
        if (gamma <= 1.0e3 || q == 0.) return G4VDiscreteProcess::PostStepDoIt(track, step);
        G4FieldManager* fm = G4TransportationManager::GetTransportationManager()
                                 ->GetPropagatorInField()
                                 ->FindAndSetFieldManager(track.GetVolume());
        if (!fm || !fm->GetDetectorField()) return G4VDiscreteProcess::PostStepDoIt(track, step);
        const G4ThreeVector x = track.GetPosition();
        const double pos[4] = {x.x(), x.y(), x.z(), track.GetGlobalTime()};
        double B[6] = {0., 0., 0., 0., 0., 0.};
        fm->GetDetectorField()->GetFieldValue(pos, B);
        const G4ThreeVector Bv(B[0], B[1], B[2]);
        const double perpB = Bv.cross(dp->GetMomentumDirection()).mag();
        if (perpB <= 0.) return G4VDiscreteProcess::PostStepDoIt(track, step);
        // SYRASTEP note 3: radiate only if the critical energy > threshold / 10
        const double rho = dp->GetTotalMomentum() / (std::abs(q) * c_light * perpB);
        const double ec = 1.5 * hbarc * gamma * gamma * gamma / rho;
        if (ec < 0.1 * fThr) return G4VDiscreteProcess::PostStepDoIt(track, step);
        const double eSR = GetRandomEnergySR(gamma, perpB, mass);
        // SYRASTEP note 4: no sub-threshold emission, no energy loss for it
        if (eSR < fThr) return G4VDiscreteProcess::PostStepDoIt(track, step);
        const double ek = dp->GetKineticEnergy();
        if (eSR >= ek) return G4VDiscreteProcess::PostStepDoIt(track, step);
        const G4ThreeVector dir = fAngle.SampleDirection(dp, eSR, 1, nullptr);
        auto* g = new G4DynamicParticle(G4Gamma::Definition(), dir, eSR);
        g->SetPolarization(Bv.cross(dir).unit());
        aParticleChange.SetNumberOfSecondaries(1);
        aParticleChange.ProposeMomentumDirection(dp->GetMomentumDirection());
        aParticleChange.ProposeEnergy(ek - eSR);
        aParticleChange.ProposeLocalEnergyDeposit(0.);
        auto* st = new G4Track(g, track.GetGlobalTime(), track.GetPosition());
        st->SetTouchableHandle(step.GetPostStepPoint()->GetTouchableHandle());
        st->SetParentID(track.GetTrackID());
        aParticleChange.AddSecondary(st);
        ++gPhotons;
        gEnergy += eSR;
        return G4VDiscreteProcess::PostStepDoIt(track, step);
    }

private:
    double fThr;
    G4DipBustGenerator fAngle;
};

class SynRadPhysics final : public G4VPhysicsConstructor
{
public:
    explicit SynRadPhysics(double thr) : G4VPhysicsConstructor("BeamlineSynRad"), fThr(thr) {}
    void ConstructParticle() override {}
    void ConstructProcess() override
    {
        for (G4ParticleDefinition* p : {(G4ParticleDefinition*)G4Electron::Definition(),
                                        (G4ParticleDefinition*)G4Positron::Definition()})
            p->GetProcessManager()->AddDiscreteProcess(new FlukaLikeSynRad(fThr));
    }

private:
    double fThr;
};
}  // namespace

G4VPhysicsConstructor* BeamlineSynRad::MakeIfEnabled()
{
    const char* on = std::getenv("G4FLUKA_BEAMLINE_SYNRAD");
    if (!on || std::string(on) != "1") return nullptr;
    const char* k = std::getenv("G4FLUKA_BEAMLINE_SYNRAD_KEV");
    const double thr = (k && *k ? std::atof(k) : 100.) * keV;
    G4cout << "\n*** g4fluka: G4FLUKA_BEAMLINE_SYNRAD=1 -- synchrotron radiation for e+- in vacuum volumes with a "
              "field, photon threshold "
           << thr / keV << " keV (FLUKA SYRASTEP rules) ***\n"
           << G4endl;
    return new SynRadPhysics(thr);
}

void BeamlineSynRad::ResetEvent()
{
    gPhotons = 0;
    gEnergy = 0.;
}
long BeamlineSynRad::EventPhotons() { return gPhotons; }
double BeamlineSynRad::EventEnergy() { return gEnergy; }
