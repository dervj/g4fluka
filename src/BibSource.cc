// BibSource -- Geant4 port of Daniele Calzolari's FLUKA BIB source; see BibSource.hh.
#include "BibSource.hh"

#include "G4DecayProducts.hh"
#include "G4DynamicParticle.hh"
#include "G4Event.hh"
#include "G4Exception.hh"
#include "G4MuonDecayChannel.hh"
#include "G4ParticleTable.hh"
#include "G4PrimaryParticle.hh"
#include "G4PrimaryVertex.hh"
#include "G4SystemOfUnits.hh"
#include "Randomize.hh"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <sstream>

BibSource::BibSource(const Config& c) : fC(c)
{
    std::ifstream in(fC.trajFile);
    if (!in) G4Exception("BibSource", "nofile", FatalException, ("cannot open " + fC.trajFile).c_str());
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::istringstream s(line);
        double v[19];
        int n = 0;
        while (n < 19 && (s >> v[n])) ++n;
        // FLUKA reads 19 columns with dispersion on, 12 with betatron only
        if (n < (fC.dispersion ? 19 : 12))
            G4Exception("BibSource", "short", FatalException, ("short line in " + fC.trajFile).c_str());
        fS.push_back(v[0]); fX.push_back(v[1]); fY.push_back(v[2]); fZ.push_back(v[3]);
        fU.push_back(v[4]); fV.push_back(v[5]); fW.push_back(v[6]); fAge.push_back(v[7]);
        fBx.push_back(v[8]); fBy.push_back(v[9]); fAx.push_back(v[10]); fAy.push_back(v[11]);
        if (fC.dispersion) {
            fDx.push_back(v[12]); fDy.push_back(v[13]); fDpx.push_back(v[14]); fDpy.push_back(v[15]);
            fCxx.push_back(v[16]); fCxy.push_back(v[17]); fCxz.push_back(v[18]);
        }
    }
    const int nin = (int)fS.size();
    if (nin < 2) G4Exception("BibSource", "few", FatalException, "trajectory needs >= 2 points");
    // CDF over the nin-1 steps (the last line only closes the last step)
    fCdf.resize(nin - 1);
    double sum = 0.;
    for (int j = 0; j < nin - 1; ++j) {
        sum += fS[j + 1] - fS[j];
        fCdf[j] = sum;
    }
    for (double& c : fCdf) c /= sum;

    fMuon = G4ParticleTable::GetParticleTable()->FindParticle(fC.muon);
    if (!fMuon) G4Exception("BibSource", "nomuon", FatalException, fC.muon.c_str());
    fMass = fMuon->GetPDGMass() / GeV;
    auto rms = [&](double e) { return e > 0 ? e / (fC.p0_GeV / fMass) : std::fabs(e); };
    fRmsEx = rms(fC.emitX);
    fRmsEy = rms(fC.emitY);
    G4cout << "[BibSource] " << nin << " trajectory points, path " << sum / 100. << " m; " << fC.muon << " p0 = "
           << fC.p0_GeV << " GeV/c; RMS emittance x/y = " << fRmsEx << " / " << fRmsEy << " m rad; sigma_p/p = "
           << (fC.dispersion ? fC.sigmaP : 0.) << G4endl;
}

std::vector<G4ThreeVector> BibSource::Points() const
{
    std::vector<G4ThreeVector> p;
    for (size_t j = 0; j + 1 < fS.size(); ++j) p.emplace_back(fX[j] * cm, fY[j] * cm, fZ[j] * cm);
    return p;
}

void BibSource::Generate(G4Event* evt)
{
    // 1. position along the trajectory: FLUKA SEARCH_BINARY returns the first
    // CDF entry > r (1-based); same index here (0-based) via upper_bound.
    const double r = G4UniformRand();
    const int n = std::min<int>((int)fCdf.size() - 1, (int)(std::upper_bound(fCdf.begin(), fCdf.end(), r) - fCdf.begin()));

    // 2. betatron (FLNRR2: two independent N(0,1) per plane)
    const double cx = G4RandGauss::shoot(), cxp = G4RandGauss::shoot();
    const double cy = G4RandGauss::shoot(), cyp = G4RandGauss::shoot();
    double xx = cx * std::sqrt(fRmsEx * fBx[n]) * 100.;              // cm
    double xp = (cxp - cx * fAx[n]) * std::sqrt(fRmsEx / fBx[n]);   // rad
    double yy = cy * std::sqrt(fRmsEy * fBy[n]) * 100.;
    double yp = (cyp - cy * fAy[n]) * std::sqrt(fRmsEy / fBy[n]);
    double p = fC.p0_GeV;
    if (fC.dispersion && fC.sigmaP > 0) {
        const double cd = G4RandGauss::shoot();
        xx += cd * fC.sigmaP * fDx[n] * 100.;
        xp += cd * fC.sigmaP * fDpx[n];
        yy += cd * fC.sigmaP * fDy[n] * 100.;
        yp += cd * fC.sigmaP * fDpy[n];
        p = (1. + cd * fC.sigmaP) * fC.p0_GeV;
    }
    const double bb = std::sqrt(1. + xp * xp + yp * yp);
    const double dx = xp / bb, dy = yp / bb, dz = std::sqrt(1. - dx * dx - dy * dy);

    // 3. beam axes (GEN_BEAMAX): columns x, y = z ^ x, z
    double X[3], Z[3] = {fU[n], fV[n], fW[n]};
    if (fC.dispersion) {
        X[0] = fCxx[n]; X[1] = fCxy[n]; X[2] = fCxz[n];
    } else {  // GET_COSINES_FLAT
        const int nneg = 2 - (Z[2] >= 1e-15) - (Z[0] >= 1e-15);
        const double sgn = nneg == 1 ? 1. : -1.;
        X[0] = sgn * std::fabs(Z[2]); X[1] = 0.; X[2] = sgn * std::fabs(Z[0]);
    }
    double zn = std::sqrt(Z[0] * Z[0] + Z[1] * Z[1] + Z[2] * Z[2]);
    if (zn < 1e-15) { Z[0] = 0; Z[1] = 0; Z[2] = 1; zn = 1; }
    for (double& z : Z) z /= zn;
    double t = X[0] * Z[0] + X[1] * Z[1] + X[2] * Z[2];
    for (int i = 0; i < 3; ++i) X[i] -= t * Z[i];
    double xn = std::sqrt(X[0] * X[0] + X[1] * X[1] + X[2] * X[2]);
    if (xn < 1e-15) {
        X[0] = 1; X[1] = 0; X[2] = 0;
        t = Z[0];
        for (int i = 0; i < 3; ++i) X[i] -= t * Z[i];
        xn = std::sqrt(X[0] * X[0] + X[1] * X[1] + X[2] * X[2]);
    }
    for (double& x : X) x /= xn;
    const double Y[3] = {Z[1] * X[2] - Z[2] * X[1], Z[2] * X[0] - Z[0] * X[2], Z[0] * X[1] - Z[1] * X[0]};
    auto rot = [&](double a, double b, double c) {
        return G4ThreeVector(a * X[0] + b * Y[0] + c * Z[0], a * X[1] + b * Y[1] + c * Z[1], a * X[2] + b * Y[2] + c * Z[2]);
    };
    const G4ThreeVector pos = G4ThreeVector(fX[n], fY[n], fZ[n]) + rot(xx, yy, 0.);  // cm
    const G4ThreeVector dir = rot(dx, dy, dz).unit();

    // 4. decay (rest frame -> lab)
    G4MuonDecayChannel channel(fC.muon, 1.0);
    G4DecayProducts* prod = channel.DecayIt(fMuon->GetPDGMass());
    const double E = std::sqrt(p * p + fMass * fMass) * GeV;
    prod->Boost(E, dir);

    // 5. vertex time relative to the bunch crossing
    const double age = fAge[n];
    auto* vtx = new G4PrimaryVertex(pos * cm, (age - fC.tCross_s) * s);
    for (int i = 0; i < prod->entries(); ++i) {
        const G4DynamicParticle* d = (*prod)[i];
        if (d->GetDefinition()->GetPDGCharge() == 0.) continue;  // neutrinos
        auto* pp = new G4PrimaryParticle(d->GetDefinition(), d->GetMomentum().x(), d->GetMomentum().y(),
                                         d->GetMomentum().z());
        vtx->SetPrimary(pp);
    }
    delete prod;
    evt->AddPrimaryVertex(vtx);
    fLast = {fS[n], pos.x(), pos.y(), pos.z(), dir.x(), dir.y(), dir.z(), p, age, n};
}
