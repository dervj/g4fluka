#include "MeshSD.hh"
#include "TrackingAction.hh"
#include "G4Step.hh"
#include "G4Track.hh"
#include "G4Neutron.hh"
#include "G4SystemOfUnits.hh"
#include "G4VProcess.hh"
#include "G4RunManager.hh"
#include "PrimaryGeneratorAction.hh"

#include <fstream>
#include <iomanip>
#include <numeric>
#include <cmath>
#include <vector>
#include <string>

MeshSD::Grid MeshSD::MakeGrid(const GridSpec& spec)
{
    Grid g;
    g.spec = spec;
    g.dx = (spec.xmax - spec.xmin)/spec.nx;
    g.dy = (spec.ymax - spec.ymin)/spec.ny;
    g.dz = (spec.zmax - spec.zmin)/spec.nz;
    g.data.assign(spec.nx*spec.ny*spec.nz, 0.);
    return g;
}

void MeshSD::Grid::AddAlongZ(G4double x, G4double y, G4double z1, G4double z2, G4double totalValue)
{
    int ix = (int)std::floor((x - spec.xmin)/dx);
    int iy = (int)std::floor((y - spec.ymin)/dy);
    if (ix<0||ix>=spec.nx||iy<0||iy>=spec.ny) return;

    G4double zLo = std::min(z1, z2);
    G4double zHi = std::max(z1, z2);
    G4double dzTotal = zHi - zLo;

    // Zero (or negligible) z displacement: can't apportion by overlap,
    // so credit it all to the single bin containing the step.
    if (dzTotal <= 0.) {
        int iz = (int)std::floor((zLo - spec.zmin)/dz);
        if (iz>=0 && iz<spec.nz)
            data[iz*spec.ny*spec.nx + iy*spec.nx + ix] += totalValue;
        return;
    }

    int izLo = std::max(0, (int)std::floor((zLo - spec.zmin)/dz));
    int izHi = std::min(spec.nz-1, (int)std::floor((zHi - spec.zmin)/dz));

    for (int iz = izLo; iz <= izHi; ++iz) {
        G4double binLo = spec.zmin + iz*dz;
        G4double binHi = binLo + dz;
        G4double overlap = std::min(zHi, binHi) - std::max(zLo, binLo);
        if (overlap <= 0.) continue;
        data[iz*spec.ny*spec.nx + iy*spec.nx + ix] += totalValue * (overlap/dzTotal);
    }
}

void MeshSD::Grid::SaveZProjection(const std::string& fname, const std::string& /*particleTag*/,
                                    double norm) const
{
    std::vector<double> zProf(spec.nz, 0.);
    for (int iz=0; iz<spec.nz; ++iz) {
        for (int iy=0; iy<spec.ny; ++iy)
            for (int ix=0; ix<spec.nx; ++ix)
                zProf[iz] += data[iz*spec.ny*spec.nx + iy*spec.nx + ix];
    }

    std::ofstream f(fname);
    f << "# z_lo_cm, z_hi_cm, value_per_primary\n";
    for (int iz=0; iz<spec.nz; ++iz) {
        double zlo = spec.zmin + iz*dz;
        double val = zProf[iz] / norm;
        f << std::scientific << std::setprecision(6)
          << zlo/cm << "," << (zlo+dz)/cm << "," << val << "\n";
    }
    f.close();
    G4cout << "[MeshSD] Wrote " << fname << G4endl;
}

// Diagnostic (Handoff 4): fixed row order for the by-origin CSV, so it's
// trivial to diff/compare across the four W50 energy points -- same idiom
// as SteppingAction.cc's kCatOrder for the photon-origin breakdown.
namespace {
const std::vector<std::string> kNeutOriginCatOrder =
    { "PrimaryTransport", "InelasticSecondary", "EvaporationLike", "Other" };
// Evaporation-heuristic threshold: see MeshSD.hh header note. Evaporation/
// HP-continuum neutron spectra off W peak at ~1-2 MeV (Maxwellian-like,
// T~1-2 MeV) and are strongly suppressed by ~2x this; 4 MeV is a
// conservative dividing line, not a literal model boundary.
constexpr G4double kEvapThreshold = 4.*CLHEP::MeV;
}

MeshSD::MeshSD(const G4String& name,
               const GridSpec& edepGrid,
               const GridSpec& neutGrid)
    : G4VSensitiveDetector(name),
      fEdep(MakeGrid(edepGrid)),
      fNeut(MakeGrid(neutGrid)),
      // prompt-only z profiles: same x/y bounds and z binning, nx=ny=1
      fEdepPrompt(MakeGrid({ edepGrid.xmin, edepGrid.xmax, 1, edepGrid.ymin, edepGrid.ymax, 1,
                             edepGrid.zmin, edepGrid.zmax, edepGrid.nz })),
      fNeutPrompt(MakeGrid({ neutGrid.xmin, neutGrid.xmax, 1, neutGrid.ymin, neutGrid.ymax, 1,
                             neutGrid.zmin, neutGrid.zmax, neutGrid.nz }))
{
    // Diagnostic (Handoff 4) origin-category grids: nx=ny=1 (XY-integrated
    // from the start -- this diagnostic only needs the Z profile), same
    // x/y bounds and z binning as the full NeutSlab grid.
    GridSpec catSpec{ neutGrid.xmin, neutGrid.xmax, 1,
                       neutGrid.ymin, neutGrid.ymax, 1,
                       neutGrid.zmin, neutGrid.zmax, neutGrid.nz };
    for (const auto& cat : kNeutOriginCatOrder) {
        fNeutByOrigin[cat] = MakeGrid(catSpec);
    }
}

MeshSD::~MeshSD() {}

void MeshSD::Reset()
{
    std::fill(fEdep.data.begin(), fEdep.data.end(), 0.);
    std::fill(fNeut.data.begin(), fNeut.data.end(), 0.);
    std::fill(fEdepPrompt.data.begin(), fEdepPrompt.data.end(), 0.);
    std::fill(fNeutPrompt.data.begin(), fNeutPrompt.data.end(), 0.);
    fEdepTime.fill(0.);
    fDecays.clear();
    for (auto& kv : fNeutByOrigin) {
        std::fill(kv.second.data.begin(), kv.second.data.end(), 0.);
    }
    fNeutOriginDetail.clear();
}

// Diagnostic (Handoff 4): classify a neutron TRACK's origin -- see MeshSD.hh
// header note for the category definitions and rationale. Evaluated fresh
// on every step (ProcessHits is called per-step), but both inputs
// (GetCreatorProcess(), GetVertexKineticEnergy()) are fixed at track
// creation, so the result is constant for the track's whole life.
std::string MeshSD::ClassifyNeutronOrigin(const G4Track* track)
{
    const G4VProcess* creator = track->GetCreatorProcess();
    if (!creator) return "PrimaryTransport";

    G4String procName = creator->GetProcessName();
    if (procName.find("Inelastic") == std::string::npos) return "Other";

    G4double vertexKE = track->GetVertexKineticEnergy();
    return (vertexKE < kEvapThreshold) ? "EvaporationLike" : "InelasticSecondary";
}

G4bool MeshSD::ProcessHits(G4Step* step, G4TouchableHistory*)
{
    G4Track* track = step->GetTrack();
    G4ThreeVector prePos  = step->GetPreStepPoint()->GetPosition();
    G4ThreeVector postPos = step->GetPostStepPoint()->GetPosition();

    // Energy deposition in GeV (FLUKA USRBIN ENERGY), spread along the step's
    // z-extent rather than dumped entirely in the pre-step voxel.
    G4double edep = step->GetTotalEnergyDeposit() / GeV;
    const G4double tGlob = step->GetPostStepPoint()->GetGlobalTime();
    if (edep > 0.) {
        fEdep.AddAlongZ(prePos.x(), prePos.y(), prePos.z(), postPos.z(), edep);
        if (!TrackingAction::CurrentTrackDelayed())
            fEdepPrompt.AddAlongZ(prePos.x(), prePos.y(), prePos.z(), postPos.z(), edep);
        const int it = tGlob < 1.*microsecond ? 0 : tGlob < 1.*s ? 1 : tGlob < 3600.*s ? 2 : 3;
        fEdepTime[it] += edep;
    }
    if (const G4VProcess* pd = step->GetPostStepPoint()->GetProcessDefinedStep();
        pd && pd->GetProcessName() == "RadioactiveDecay") {
        auto& d = fDecays[track->GetParticleDefinition()->GetParticleName()];
        d[0] += 1.; d[1] += tGlob / s;
    }

    // Neutron track-length flux: tl/V  (FLUKA USRBIN NEUTRON), likewise
    // apportioned across every z bin the step actually crosses.
    if (track->GetParticleDefinition() == G4Neutron::Definition()) {
        G4double stepLen = step->GetStepLength() / cm;  // cm
        if (stepLen > 0.) {
            G4double vol = (fNeut.dx * fNeut.dy * fNeut.dz) / (cm*cm*cm);  // cm^3
            fNeut.AddAlongZ(prePos.x(), prePos.y(), prePos.z(), postPos.z(), stepLen / vol);
            // same full-grid voxel volume, so the z projection matches NeutFlux_Zproj
            if (!TrackingAction::CurrentTrackDelayed())
                fNeutPrompt.AddAlongZ(prePos.x(), prePos.y(), prePos.z(), postPos.z(), stepLen / vol);
#ifndef G4FLUKA_LEAN

            // Diagnostic (Handoff 4): same track-length contribution, also
            // binned by origin category -- see MeshSD.hh header note.
            Grid& catGrid = fNeutByOrigin[ClassifyNeutronOrigin(track)];
            G4double catVol = (catGrid.dx * catGrid.dy * catGrid.dz) / (cm*cm*cm);
            catGrid.AddAlongZ(prePos.x(), prePos.y(), prePos.z(), postPos.z(), stepLen / catVol);

            // Diagnostic: raw creator-process detail (global, not per-z) --
            // same track-length contribution, keyed by the actual process name
            // rather than the coarse category, so "Other" is not a black box.
            const G4VProcess* rawCreator = track->GetCreatorProcess();
            const std::string rawName = rawCreator ? std::string(rawCreator->GetProcessName().c_str())
                                                    : std::string("<primary>");
            fNeutOriginDetail[rawName] += stepLen / catVol;
#endif
        }
    }

    return true;
}

void MeshSD::Save(const std::string& tag, double nprimaries) const
{
    double N = (nprimaries > 0) ? nprimaries : 1.;
    fEdep.SaveZProjection("Edep_Zproj_" + tag + ".csv", "Edep", N);
    fNeut.SaveZProjection("NeutFlux_Zproj_" + tag + ".csv", "NeutFlux", N);
    fEdepPrompt.SaveZProjection("EdepPrompt_Zproj_" + tag + ".csv", "Edep", N);
    fNeutPrompt.SaveZProjection("NeutFluxPrompt_Zproj_" + tag + ".csv", "NeutFlux", N);
    WriteEdepTimeCSV("EdepTime_" + tag + ".csv", N);

    // Diagnostic (Handoff 4): process-labeled Z-profile, XY-integrated,
    // paired with the (unmodified) NeutFlux_Zproj_*.csv above -- see
    // MeshSD.hh header note. Incident beam energy pulled straight from the
    // run's PrimaryGeneratorAction, same source RunTagUtil::BuildRunTag()
    // uses for the tag itself.
#ifndef G4FLUKA_LEAN
    auto* rm = G4RunManager::GetRunManager();
    auto* gen = rm ? dynamic_cast<const PrimaryGeneratorAction*>(rm->GetUserPrimaryGeneratorAction()) : nullptr;
    double energyMeV = gen ? gen->GetBeamEnergy()/CLHEP::MeV : 0.;
    WriteByOriginCSV("NeutFluxByOrigin_Zproj_" + tag + ".csv", energyMeV, N);
    WriteOriginDetailCSV("NeutFluxByOriginDetail_" + tag + ".csv", N);
#endif
}

// Diagnostic (Handoff 4): per-z-bin process-origin composition of the
// NeutSlab track-length flux -- see MeshSD.hh header note for category
// definitions. fraction_of_flux is normalised PER Z-BIN (across the four
// categories), i.e. it answers "what fraction of the flux AT THIS DEPTH
// came from each origin", which is the number to track against z to see
// whether evaporation-neutron buildup grows toward the slab exit (z->0).
// Diagnostic: raw creator-process breakdown behind the coarse origin
// categories (esp. "Other") -- see MeshSD.hh header note. Global total
// (summed over the whole slab, not per z-bin) since the coarse categories
// are the ones that matter spatially; this is purely "what's actually in
// Other" transparency, same idiom as SteppingAction's PhotOriginDetail_*.csv.
void MeshSD::WriteOriginDetailCSV(const std::string& fname, double norm) const
{
    double total = 0.;
    for (const auto& kv : fNeutOriginDetail) total += kv.second;

    std::vector<std::pair<std::string, double>> rows(fNeutOriginDetail.begin(), fNeutOriginDetail.end());
    std::sort(rows.begin(), rows.end(),
              [](const auto& a, const auto& b) { return a.second > b.second; });

    std::ofstream f(fname);
    f << "# Raw creator-process breakdown of the neutron flux origin tagging\n"
         "# (diagnostic; MeshSD.hh/.cc ClassifyNeutronOrigin buckets everything NOT\n"
         "# matching \"*Inelastic\" into \"Other\" -- this lists what's actually in\n"
         "# there, e.g. photonNuclear-produced neutrons, RadioactiveDecay, etc.)\n"
         "# category legend: <primary>=PrimaryTransport; any *Inelastic name=Inelastic-\n"
         "# Secondary/EvaporationLike (split by vertex KE, not distinguishable here);\n"
         "# anything else=Other.\n";
    f << "# processName,category,value_per_primary,fraction_of_total\n";
    for (const auto& kv : rows) {
        std::string cat = (kv.first == "<primary>") ? "PrimaryTransport"
                         : (kv.first.find("Inelastic") != std::string::npos) ? "InelasticSecondary/EvaporationLike"
                         : "Other";
        f << kv.first << "," << cat << ","
          << std::scientific << std::setprecision(6)
          << kv.second / norm << "," << (total > 0 ? kv.second / total : 0.) << "\n";
    }
    f.close();
    G4cout << "[MeshSD] Wrote " << fname << G4endl;
}

void MeshSD::WriteByOriginCSV(const std::string& fname, double energyMeV, double norm) const
{
    int nz = fNeut.spec.nz;
    std::vector<double> zTotal(nz, 0.);
    std::map<std::string, std::vector<double>> zByCat;
    for (const auto& cat : kNeutOriginCatOrder) {
        auto it = fNeutByOrigin.find(cat);
        std::vector<double> prof(nz, 0.);
        if (it != fNeutByOrigin.end()) {
            const Grid& g = it->second;
            for (int iz=0; iz<nz; ++iz) prof[iz] = g.data[iz];  // nx=ny=1
        }
        zByCat[cat] = prof;
        for (int iz=0; iz<nz; ++iz) zTotal[iz] += prof[iz];
    }

    std::ofstream f(fname);
    f << "# Neutron flux Z-profile (XY-integrated), broken down by track "
         "origin category -- diagnostic, W50 neutron flux Z-profile anomaly\n"
         "# follow-up (Handoff 4). Companion to NeutFlux_Zproj_"
      << fname.substr(fname.find("_Zproj_")+7) << " (whose z bins/values this reproduces\n"
         "# when the categories below are summed); G4-only (no FLUKA-comparable\n"
         "# breakdown exists) -- see MeshSD.hh header note for category definitions and\n"
         "# the EvaporationLike energy-threshold heuristic.\n"
         "# fraction_of_flux is normalised PER Z-BIN across the 4 categories.\n";
    f << "# z_lo_cm,z_hi_cm,z_cm,incident_neutron_energy_MeV,process_tag,value_per_primary,fraction_of_flux\n";
    for (int iz=0; iz<nz; ++iz) {
        double zlo = fNeut.spec.zmin + iz*fNeut.dz;
        double zhi = zlo + fNeut.dz;
        double zc  = 0.5*(zlo+zhi);
        for (const auto& cat : kNeutOriginCatOrder) {
            double val = zByCat[cat][iz] / norm;
            double frac = (zTotal[iz] > 0.) ? zByCat[cat][iz]/zTotal[iz] : 0.;
            f << std::scientific << std::setprecision(6)
              << zlo/cm << "," << zhi/cm << "," << zc/cm << ","
              << energyMeV << "," << cat << "," << val << "," << frac << "\n";
        }
    }
    f.close();
    G4cout << "[MeshSD] Wrote " << fname << G4endl;
}

// W decay/Edep check: slab Edep per primary by post-step global time, and
// RadioactiveDecay steps per primary by decaying nuclide (mean decay time).
void MeshSD::WriteEdepTimeCSV(const std::string& fname, double norm) const
{
    static const char* kBins[4] = {"lt1us", "1us-1s", "1s-1h", "gt1h"};
    std::ofstream f(fname);
    f << "# Slab energy deposit per primary [GeV] by post-step global time; sums to\n"
         "# the Edep_Zproj total. decay rows: RadioactiveDecay steps per primary by\n"
         "# decaying nuclide, with mean global time of the decay [s].\n"
         "kind,key,value,extra\n";
    f << std::setprecision(8);
    for (int i = 0; i < 4; ++i) f << "edep," << kBins[i] << "," << fEdepTime[i] / norm << ",\n";
    for (const auto& [name, d] : fDecays)
        f << "decay," << name << "," << d[0] / norm << "," << (d[0] > 0. ? d[1] / d[0] : 0.) << "\n";
}
