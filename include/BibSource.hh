#pragma once
// BibSource -- Geant4 port of Daniele Calzolari's FLUKA BIB source
// (source_linopt_muondec_v0.f in his mucoll-mdi-simulation-lattice-0.8
// package, CERN GitLab, src/exe_decay_and_scoring/; validation in
// g4fluka/phase0/CELERITAS_BIB_LOG.md Q19-Q20).
// Credit: the sampling algorithm below is his; the Config defaults are the
// beam settings of his production input; the trajectory file (TRAJb.dat) is
// his and is not in this repo.
//
// Per primary (one muon decay):
//  1. decay point: trajectory point sampled uniformly in path length s from
//     TRAJb.dat (CDF over the s steps; no interpolation, as in FLUKA);
//  2. betatron offsets from the Twiss parameters at that point and the
//     geometric RMS emittances (normalised emittance / (p/m) if > 0);
//     dispersion offsets with xi ~ N(0,1) times sigma_p/p times D, D', which
//     also scales the muon momentum, p = (1 + xi sigma_p/p) p0;
//  3. offsets and direction rotated from the Twiss frame to the lab with the
//     beam axes (x axis from TRAJb columns 17-19 with dispersion on, else the
//     flat-trajectory construction; z axis = trajectory direction);
//  4. the muon is decayed at that point (G4MuonDecayChannel: V-A, unpolarised)
//     and its charged daughter is launched; neutrinos are not (FLUKA does not
//     transport them);
//  5. time: muon age at the trajectory point minus the bunch-crossing time
//     (AGECROS, USRGCALL AGECROSS), so Geant4 global time is relative to the
//     crossing, as FLUKA's MGDRAW output (ATRACK + AGESAMP - AGECROS).
// The FLUKA source checks each trajectory point is in vacuum; GdmlCheck() does
// the same against the Geant4 geometry.
#include "G4ThreeVector.hh"

#include <string>
#include <vector>

class G4Event;
class G4ParticleDefinition;

class BibSource
{
public:
    struct Config {
        std::string trajFile;
        std::string muon = "mu+";      // BEAM card particle
        double p0_GeV = 5000.;         // BEAM WHAT(1) > 0: momentum
        double emitX = 25e-6, emitY = 25e-6;  // SOURCE WHAT(5,6): > 0 normalised [m rad]
        bool dispersion = true;        // SOURCE WHAT(7)
        double sigmaP = 1e-3;          // SOURCE WHAT(8)
        double tCross_s = 8.005559812587e-7;  // USRGCALL AGECROSS
    };
    struct Decay {  // last sampled decay, for diagnostics
        double s_cm, x_cm, y_cm, z_cm, ux, uy, uz, p_GeV, age_s;
        int idx;
    };

    explicit BibSource(const Config& c);
    // Adds one vertex (the decay) with the charged daughter to the event.
    void Generate(G4Event* evt);
    const Decay& Last() const { return fLast; }
    // Trajectory points (x, y, z in mm) for a vacuum check against the geometry.
    std::vector<G4ThreeVector> Points() const;

private:
    Config fC;
    std::vector<double> fS, fX, fY, fZ, fU, fV, fW, fAge, fBx, fBy, fAx, fAy, fDx, fDy, fDpx, fDpy, fCxx, fCxy,
        fCxz, fCdf;
    double fRmsEx = 0., fRmsEy = 0., fMass = 0.;
    const G4ParticleDefinition* fMuon = nullptr;
    Decay fLast{};
};
