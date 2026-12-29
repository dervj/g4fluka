#include <map>
#include <algorithm>
#include "BeamlineMode.hh"

#include "BeamlineCuts.hh"
#include "BeamlineField.hh"
#ifdef G4FLUKA_CELERITAS
#include "CelerBeamline.hh"
#endif
#include "BeamlineSynRad.hh"
#include "BibSource.hh"
#include "KillBelow.hh"
#include "PrimaryGeneratorAction.hh"
#include "TimingBreakdown.hh"

#include "G4Electron.hh"
#include "G4Event.hh"
#include "G4EventManager.hh"
#include "G4SteppingManager.hh"
#include "G4TrackingManager.hh"
#include "G4Exception.hh"
#include "G4GDMLParser.hh"
#include "G4Gamma.hh"
#include "G4LogicalVolume.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4Material.hh"
#include "G4MultiUnion.hh"
#include "G4DisplacedSolid.hh"
#include "G4UnionSolid.hh"
#include "G4Neutron.hh"
#include "G4Positron.hh"
#include "G4PrimaryVertex.hh"
#include "G4Step.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VProcess.hh"
#include "G4VSensitiveDetector.hh"
#include "G4SDManager.hh"

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>

#include <fnmatch.h>

namespace
{
std::string Env(const char* name, const std::string& def = "")
{
    const char* v = std::getenv(name);
    return (v && *v) ? std::string(v) : def;
}

// ---- shared state (serial run manager) ------------------------------------
G4GDMLParser gGdml;
BeamlineField* gField = nullptr;
std::set<const G4LogicalVolume*> gBlackHoles;
const G4LogicalVolume* gScoreLV = nullptr;

struct DecayRec { double x, y, z, s, age, ekin; };
std::vector<DecayRec> gDecays;               // current event, index = primary track ID - 1
std::unordered_map<int, int> gRoot;          // track ID -> primary track ID
std::unordered_map<int, int> gPdg;           // track ID -> PDG code
int gRootEvent = -1;

FILE* gHits = nullptr;
FILE* gDecayFile = nullptr;

// G4FLUKA_BEAMLINE_FIRSTHIT=1: record and kill every track on its first step
// from vacuum into non-vacuum material (BIB_firsthit_*.csv); showers off, for
// the single-particle synchrotron-radiation test (CELERITAS_BIB_LOG.md Q25).
bool gFirstHit = false;
FILE* gFirstHitFile = nullptr;
constexpr double kVacuumDensity = 1e-10 * g / cm3;
// G4FLUKA_BEAMLINE_ORIGIN=1: for every scored-region entry also write the
// track's creation vertex, energy, volume and creator (BIB_origin_*.csv, one
// line per BIB_hits line, same order); CELERITAS_BIB_LOG.md Q26+.
FILE* gOriginFile = nullptr;
// G4FLUKA_BEAMLINE_STUCKKILL=N: kill a track after N consecutive steps shorter
// than 1e-6 mm, before G4Navigator's 10-zero-step stuck handling, whose
// CheckOverlapsIterative can spend minutes per incident on a Boolean whose
// GetPointOnSurface fails (Sub1_D1av8he_e_D1av8he_zone, IQD1A09 / D1av8he_in;
// CELERITAS_BIB_LOG.md Q26). Off (0) by default. Kills are counted and printed.
int gStuckN = 0;
long gStuckKills = 0;
double gStuckE = 0.;
int gStuckTrack = -1, gStuckEvent = -1, gStuckCount = 0;
std::map<std::string, std::pair<long, double>> gStuckWhat;  // particle|volume|process -> kills, KE
std::unordered_map<int, double> gVtxT;  // track ID -> global time at creation
// Root = first hadron-producing interaction of an e+-, gamma or mu+- (where the
// EM shower turns hadronic), inherited down the chain; twin of the FLUKA
// yieldgap/stuprf_origin.f tags. BIB_hardroot_*.csv: one line per hadron or
// nucleus created by an e+-, gamma or mu+- with KE > 1 GeV.
struct RootInfo {
    double x, y, z, e;
    int ppdg;
    const G4LogicalVolume* lv;
    const G4VProcess* proc;
};
std::unordered_map<int, RootInfo> gRootInfo;            // track ID -> root
std::unordered_map<const G4Track*, double> gParentE;    // new secondary -> parent KE at creation
FILE* gHardRootFile = nullptr;
bool IsEmParent(int pdg) { const int a = std::abs(pdg); return a == 11 || a == 22 || a == 13; }
bool IsHadronic(int pdg)
{
    const int a = std::abs(pdg);
    return !(a == 0 || a == 11 || a == 22 || a == 13 || a == 12 || a == 14 || a == 16 || a == 15);
}
// per-event SR photon summary (G4FLUKA_BEAMLINE_SYNRAD=1): BIB_synrad_*.csv
FILE* gSynFile = nullptr;
int gSynEvent = -1;
void WriteSyn()
{
    if (gSynFile && gSynEvent >= 0)
        std::fprintf(gSynFile, "%d,%ld,%.9g\n", gSynEvent, BeamlineSynRad::EventPhotons(),
                     BeamlineSynRad::EventEnergy() / GeV);
}

// per-step timing by (material, class)
bool gTiming = false;
using Clock = std::chrono::steady_clock;
Clock::time_point gLast;
int gLastEvent = -1;
// key: (logical volume, class index); value: (seconds, steps)
std::map<std::pair<const G4LogicalVolume*, int>, std::pair<double, long>> gTime;
Clock::time_point gRunStart, gLastDump;
double gDumpEvery = 60.;  // s of wall time between BIB_time snapshots
long gSteps = 0;
std::string gTag;
double gGammaCut = 0.;

int gPerEvent = 1;
// entries written by the Celeritas-side SD: [gamma, e-, e+, other] count / KE (MeV);
// [0] calls from Geant4-tracked steps (should stay 0), [1] photons below the cut
std::array<long long, 4> gCelerN{};
std::array<double, 4> gCelerE{};
std::array<long long, 2> gCelerOdd{};

const char* kClass[] = {"gamma<6MeV", "gamma>=6MeV", "e-<6MeV", "e->=6MeV", "e+<5MeV",
                        "e+>=5MeV", "neutron<20MeV", "neutron>=20MeV", "other"};

// G4MultiUnion -> left-nested G4UnionSolid chain over the same nodes and
// transforms. G4MultiUnion::DistanceToOutVoxels (11.4.2) only stops a
// node-to-node walk on an exact zero step, so a point inside two overlapping
// FLUKA zones that share a surface (e.g. LW zones 0 and 4, both cut by the
// LBPb cone) can ping-pong forever with ~1e-9 mm steps; G4UnionSolid stops at
// half the surface tolerance (CELERITAS_BIB_LOG.md Q21).
G4VSolid* UnionChain(G4MultiUnion* mu)
{
    const int n = mu->GetNumberOfSolids();
    G4VSolid* acc = nullptr;
    for (int i = 0; i < n; ++i) {
        const G4Transform3D& tr = mu->GetTransformation(i);
        const std::string name = mu->GetName() + "_u" + std::to_string(i);
        if (!acc)
            acc = new G4DisplacedSolid(name, mu->GetSolid(i), tr);
        else
            acc = new G4UnionSolid(name, acc, mu->GetSolid(i), tr);
    }
    return acc;
}

int CurrentEvent()
{
    const G4Event* e = G4EventManager::GetEventManager()->GetConstCurrentEvent();
    return e ? e->GetEventID() : -1;
}

int Class(const G4Track* t, double ke)
{
    const auto* d = t->GetDefinition();
    if (d == G4Gamma::Definition()) return ke < 6 * MeV ? 0 : 1;
    if (d == G4Electron::Definition()) return ke < 6 * MeV ? 2 : 3;
    if (d == G4Positron::Definition()) return ke < 5 * MeV ? 4 : 5;
    if (d == G4Neutron::Definition()) return ke < 20 * MeV ? 6 : 7;
    return 8;
}

void WriteTime()
{
    if (!gTiming) return;
    FILE* f = std::fopen(("BIB_time_" + gTag + ".csv").c_str(), "w");
    if (!f) return;
    const double wall = std::chrono::duration<double>(Clock::now() - gRunStart).count();
    std::fprintf(f, "# per-step wall time (G4FLUKA_BEAMLINE_TIMING=1) by pre-step logical volume and class; "
                    "run wall so far %.1f s, %ld steps\n"
                    "volume,material,class,seconds,steps\n", wall, gSteps);
    for (const auto& [k, v] : gTime)
        if (k.first)
            std::fprintf(f, "%s,%s,%s,%.9g,%ld\n", k.first->GetName().c_str(), k.first->GetMaterial()->GetName().c_str(),
                     kClass[k.second], v.first, v.second);
    std::fclose(f);
}

// ---- event recorder (G4FLUKA_BEAMLINE_RECORD=ev[,ev...]) ----------------------
// Pure observer for event displays: writes every track (rec_ev<N>_tracks.bin)
// and every step end point (rec_ev<N>_steps.bin) of the selected events, plus
// the interned process/model/material names (rec_ev<N>_names.txt). It draws no
// random numbers, so with the serial run manager a rerun with the same seed,
// macro and environment reproduces the original events exactly.
std::set<int> gRecEvents;
int gRecEvent = -1;
FILE* gRecTracks = nullptr;
FILE* gRecSteps = nullptr;
std::map<std::string, std::uint16_t> gRecNames;
std::unordered_map<const G4Material*, std::uint16_t> gRecMat;
#pragma pack(push, 1)
struct RecTrack {  // 37 bytes
    std::int32_t id, parent, pdg;
    float ekin_MeV, x_mm, y_mm, z_mm, t_ns;
    std::uint16_t proc, model;
    std::uint8_t delayed;
};
struct RecStep {  // 27 bytes: post-step point of each step
    std::int32_t id;
    float x_mm, y_mm, z_mm, ekin_MeV, t_ns;
    std::uint16_t mat;    // pre-step material
    std::uint8_t flags;   // 1: entered the scored region, 2: entered a black hole
};
#pragma pack(pop)

std::uint16_t Intern(const std::string& s)
{
    auto it = gRecNames.find(s);
    if (it != gRecNames.end()) return it->second;
    const auto id = static_cast<std::uint16_t>(gRecNames.size());
    gRecNames.emplace(s, id);
    return id;
}

void RecClose()
{
    if (!gRecTracks) return;
    std::fclose(gRecTracks);
    std::fclose(gRecSteps);
    FILE* f = std::fopen(("rec_ev" + std::to_string(gRecEvent) + "_names.txt").c_str(), "w");
    for (const auto& [name, id] : gRecNames) std::fprintf(f, "%u %s\n", id, name.c_str());
    std::fclose(f);
    G4cout << "[beamline] recorder: event " << gRecEvent << " written" << G4endl;
    gRecTracks = gRecSteps = nullptr;
    gRecNames.clear();
    gRecMat.clear();
    gRecEvent = -1;
}

void RecOpen(int ev)
{
    RecClose();
    const std::string b = "rec_ev" + std::to_string(ev);
    gRecTracks = std::fopen((b + "_tracks.bin").c_str(), "wb");
    gRecSteps = std::fopen((b + "_steps.bin").c_str(), "wb");
    gRecEvent = ev;
}
}  // namespace

// ---- Celeritas entries into the scored region ------------------------------------
// Celeritas calls this for every step it takes inside the scored volume. Its
// black-hole action (CelerBeamline.cc) kills each track in the first step it
// starts there, with zero length, so every call is an entry and the pre-step
// point carries the entry values that BeamlineSteppingAction writes for a
// Geant4 track. Geant4 tracks never take a step inside the volume (killed at
// the crossing), so a call from Geant4's own stepping is counted as an anomaly.
class CelerEntrySD final : public G4VSensitiveDetector
{
public:
    CelerEntrySD() : G4VSensitiveDetector("BeamlineCelerEntrySD") {}
    G4bool ProcessHits(G4Step* step, G4TouchableHistory*) override
    {
        const G4Track* t = step->GetTrack();
        if (!t || !gHits) return false;
        // Geant4's own call uses its stepping manager's G4Step; Celeritas
        // reconstructs hits in a G4Step of its own
        if (step == G4EventManager::GetEventManager()->GetTrackingManager()->GetSteppingManager()->GetStep()) {
            ++gCelerOdd[0];
            return false;
        }
        const G4StepPoint* pre = step->GetPreStepPoint();
        const G4ParticleDefinition* d = t->GetDefinition();
        const double ke = pre->GetKineticEnergy();
        if (gGammaCut > 0. && d == G4Gamma::Definition() && ke < gGammaCut) {
            ++gCelerOdd[1];
            return false;
        }
        const int ip = d == G4Gamma::Definition() ? 0 : d == G4Electron::Definition() ? 1 : d == G4Positron::Definition() ? 2 : 3;
        ++gCelerN[ip];
        gCelerE[ip] += ke / MeV;
        const G4ThreeVector x = pre->GetPosition(), u = pre->GetMomentumDirection();
        const int ev = CurrentEvent();
        // Celeritas restores the ID of the Geant4 track it was handed (the
        // ancestor of this entry), so the decay is known; the entry's own
        // parent is not (parent pdg 0)
        auto rt = gRoot.find(t->GetTrackID());
        const int decay = rt != gRoot.end() ? rt->second - 1 : (gPerEvent == 1 ? 0 : -1);
        std::fprintf(gHits, "%d,%d,%d,%d,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.6f,%d\n", ev, decay,
                     d->GetPDGEncoding(), 0, ke / GeV, x.x() / cm, x.y() / cm, x.z() / cm, u.x(), u.y(), u.z(),
                     pre->GetGlobalTime() / ns, 1);
        if (gOriginFile)
            std::fprintf(gOriginFile, "%d,%d,%d,%.9g,%.6f,0,0,0,-1,0,-,celeritas,0,0,0,0,0,none,0,none\n", ev,
                         decay, d->GetPDGEncoding(), ke / GeV, pre->GetGlobalTime() / ns);
        return true;
    }
};

void BeamlineMode::ReportCelerEntries()
{
    const char* kN[4] = {"gamma", "e-", "e+", "other"};
    for (int i = 0; i < 4; ++i)
        G4cout << "[celer-beamline] entries written by Celeritas SD: " << kN[i] << " " << gCelerN[i] << ", "
               << gCelerE[i] << " MeV" << G4endl;
    G4cout << "[celer-beamline] SD calls from Geant4 tracks (ignored) " << gCelerOdd[0]
           << ", photons below the cut (not written) " << gCelerOdd[1] << G4endl;
}

std::vector<const G4LogicalVolume*> BeamlineMode::BlackHoleVolumes()
{
    std::vector<const G4LogicalVolume*> v(gBlackHoles.begin(), gBlackHoles.end());
    std::sort(v.begin(), v.end(), [](auto* a, auto* b) { return a->GetName() < b->GetName(); });
    return v;
}

bool BeamlineMode::SolenoidForCeleritas(G4ThreeVector& B, std::vector<const G4LogicalVolume*>& lvs)
{
    return gField && gField->UniformForCeleritas(B, lvs);
}

// ---- configuration ----------------------------------------------------------
bool BeamlineMode::Enabled() { return !Env("G4FLUKA_BEAMLINE_GDML").empty(); }

std::string BeamlineMode::Tag() { return "BIB_" + Env("G4FLUKA_BEAMLINE_MUON", "mu+"); }

void BeamlineMode::BeginRun()
{
    const std::string tag = Tag();
    gHits = std::fopen(("BIB_hits_" + tag + ".csv").c_str(), "w");
    std::fprintf(gHits, "event,decay,pdg,parent_pdg,ekin_GeV,x_cm,y_cm,z_cm,cx,cy,cz,t_ns,prompt\n");
    gDecayFile = std::fopen(("BIB_decays_" + tag + ".csv").c_str(), "w");
    std::fprintf(gDecayFile, "event,decay,x_cm,y_cm,z_cm,s_cm,age_s,ekin_GeV\n");
    gFirstHit = Env("G4FLUKA_BEAMLINE_FIRSTHIT") == "1";
    if (gFirstHit) {
        gFirstHitFile = std::fopen(("BIB_firsthit_" + tag + ".csv").c_str(), "w");
        std::fprintf(gFirstHitFile, "event,track,parent,pdg,creator,ekin_GeV,x_cm,y_cm,z_cm,t_ns,from,to\n");
        G4cout << "*** g4fluka: beamline FIRSTHIT mode -- tracks killed on entering non-vacuum material ***" << G4endl;
    }
    if (Env("G4FLUKA_BEAMLINE_ORIGIN") == "1") {
        gOriginFile = std::fopen(("BIB_origin_" + tag + ".csv").c_str(), "w");
        std::fprintf(gOriginFile,
                     "event,decay,pdg,ekin_GeV,t_ns,vx_cm,vy_cm,vz_cm,vt_ns,vekin_GeV,vvol,creator,parent_pdg,"
                     "rx_cm,ry_cm,rz_cm,re_GeV,rvol,rparent_pdg,rproc\n");
        gHardRootFile = std::fopen(("BIB_hardroot_" + tag + ".csv").c_str(), "w");
        std::fprintf(gHardRootFile, "event,parent_pdg,parent_ekin_GeV,x_cm,y_cm,z_cm,vol,proc,pdg,ekin_GeV\n");
    }
    if (Env("G4FLUKA_BEAMLINE_SYNRAD") == "1") {
        gSynFile = std::fopen(("BIB_synrad_" + tag + ".csv").c_str(), "w");
        std::fprintf(gSynFile, "event,sr_photons,sr_energy_GeV\n");
    }
    gSynEvent = -1;
    gStuckN = std::atoi(Env("G4FLUKA_BEAMLINE_STUCKKILL", "0").c_str());
    gStuckKills = 0;
    gStuckE = 0.;
    if (gStuckN > 0)
        G4cout << "*** g4fluka: STUCKKILL -- tracks killed after " << gStuckN << " consecutive steps < 1e-6 mm ***"
               << G4endl;
    gTime.clear();
    gLastEvent = -1;
    gSteps = 0;
    gTag = tag;
    gRunStart = gLastDump = Clock::now();
    gDumpEvery = std::atof(Env("G4FLUKA_BEAMLINE_DUMP_S", "60").c_str());
    gRecEvents.clear();
    std::stringstream rs(Env("G4FLUKA_BEAMLINE_RECORD"));
    for (std::string tok; std::getline(rs, tok, ',');)
        if (!tok.empty()) gRecEvents.insert(std::atoi(tok.c_str()));
    if (!gRecEvents.empty()) G4cout << "*** g4fluka: beamline recorder on for " << gRecEvents.size() << " event(s) ***" << G4endl;
}

void BeamlineMode::EndRun(const std::string& tag)
{
    RecClose();
    if (BeamlineField::SuppressedCalls() > 0)
        G4cout << "*** g4fluka: quad/dipole field suppressed in " << BeamlineField::SuppressedCalls()
               << " field evaluations (G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV) ***" << G4endl;
    WriteSyn();
    if (gStuckN > 0)
        G4cout << "*** g4fluka: STUCKKILL killed " << gStuckKills << " tracks, kinetic energy " << gStuckE / MeV
               << " MeV in total ***" << G4endl;
    if (gStuckN > 0) {
        std::vector<std::pair<std::string, std::pair<long, double>>> v(gStuckWhat.begin(), gStuckWhat.end());
        std::sort(v.begin(), v.end(), [](auto& a, auto& b) { return a.second.second > b.second.second; });
        for (std::size_t i = 0; i < v.size() && i < 25; ++i)
            G4cout << "*** STUCKKILL by particle|volume|process|material: " << v[i].first << "  " << v[i].second.first
                   << " tracks, " << v[i].second.second / MeV << " MeV" << G4endl;
        gStuckWhat.clear();
    }
    if (gSynFile) std::fclose(gSynFile);
    if (gFirstHitFile) std::fclose(gFirstHitFile);
    if (gOriginFile) std::fclose(gOriginFile);
    if (gHardRootFile) std::fclose(gHardRootFile);
    gHardRootFile = nullptr;
    gSynFile = gFirstHitFile = gOriginFile = nullptr;
    if (gHits) std::fclose(gHits);
    if (gDecayFile) std::fclose(gDecayFile);
    gHits = gDecayFile = nullptr;
    BeamlineCuts::Report();
    gTag = tag;
    WriteTime();
}

// ---- detector ---------------------------------------------------------------
G4VPhysicalVolume* BeamlineDetector::Construct()
{
    const std::string file = Env("G4FLUKA_BEAMLINE_GDML");
    gGdml.SetOverlapCheck(false);
    gGdml.Read(file, false);
    const std::string score = Env("G4FLUKA_BEAMLINE_SCORE", "DET_LAT");
    // G4FLUKA_BEAMLINE_BLACKHOLES=<glob>,... (FlukaRegion names): these regions
    // are the black holes instead of the GDML FlukaBlackHole=1 volumes; with a
    // leading '+', in addition to them
    std::string bhSpec = Env("G4FLUKA_BEAMLINE_BLACKHOLES");
    const bool bhAdd = !bhSpec.empty() && bhSpec[0] == '+';
    if (bhAdd) bhSpec.erase(0, 1);
    std::vector<std::string> bhGlobs;
    {
        std::stringstream bs(bhSpec);
        for (std::string g; std::getline(bs, g, ',');)
            if (!g.empty()) bhGlobs.push_back(g);
    }
    for (const G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance()) {
        std::string region, bh;
        for (const auto& a : gGdml.GetVolumeAuxiliaryInformation(const_cast<G4LogicalVolume*>(lv))) {
            if (a.type == "FlukaRegion") region = a.value;
            if (a.type == "FlukaBlackHole") bh = a.value;
        }
        bool isBh = bh == "1" && (bhGlobs.empty() || bhAdd);
        for (const auto& g : bhGlobs)
            if (!region.empty() && fnmatch(g.c_str(), region.c_str(), 0) == 0) isBh = true;
        if (isBh) gBlackHoles.insert(lv);
        if (region == score) {
            if (gScoreLV) G4Exception("BeamlineDetector", "score2", FatalException, ("two volumes for " + score).c_str());
            gScoreLV = lv;
        }
    }
    if (!gScoreLV) G4Exception("BeamlineDetector", "noscore", FatalException, ("no volume for region " + score).c_str());
    int nChain = 0;
    if (Env("G4FLUKA_BEAMLINE_MULTIUNION", "union") != "keep") {
        for (G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance())
            if (auto* mu = dynamic_cast<G4MultiUnion*>(lv->GetSolid())) {
                lv->SetSolid(UnionChain(mu));
                ++nChain;
            }
    }
    G4cout << "*** g4fluka: beamline mode -- " << nChain
           << " G4MultiUnion region solids rebuilt as G4UnionSolid chains"
           << (nChain ? "" : " (G4FLUKA_BEAMLINE_MULTIUNION=keep)") << " ***" << G4endl;
    G4cout << "*** g4fluka: beamline mode -- " << file << "; " << gBlackHoles.size()
           << " black-hole volumes; entries recorded into " << score
           << (gBlackHoles.count(gScoreLV) ? " (black hole)" : "") << " ***" << G4endl;
    if (!bhGlobs.empty())
        G4cout << "*** g4fluka: black holes from G4FLUKA_BEAMLINE_BLACKHOLES=" << Env("G4FLUKA_BEAMLINE_BLACKHOLES")
               << (bhAdd ? " (added to the GDML ones)" : " (GDML FlukaBlackHole tags ignored)") << " ***" << G4endl;
    BeamlineCuts::Configure(gGdml);
    return gGdml.GetWorldVolume();
}

void BeamlineDetector::ConstructSDandField()
{
#ifdef G4FLUKA_CELERITAS
    if (CelerBeamline::Active()) {
        auto* sd = new CelerEntrySD();
        G4SDManager::GetSDMpointer()->AddNewDetector(sd);
        const_cast<G4LogicalVolume*>(gScoreLV)->SetSensitiveDetector(sd);
        G4cout << "*** g4fluka: Celeritas entries into " << gScoreLV->GetName() << " via sensitive detector ***" << G4endl;
    }
#endif
    const std::string table = Env("G4FLUKA_BEAMLINE_FIELD", "none");
    if (table == "none") {
        G4cout << "*** g4fluka: beamline mode WITHOUT magnetic field (G4FLUKA_BEAMLINE_FIELD unset) ***" << G4endl;
        return;
    }
    gField = new BeamlineField(table, gGdml);
    gField->Setup(gGdml, 0.25 * mm, 1e-3 * mm, 0.01 * mm);
}

// ---- source -----------------------------------------------------------------
BeamlinePrimaryGenerator::BeamlinePrimaryGenerator()
{
    BibSource::Config c;
    c.trajFile = Env("G4FLUKA_BEAMLINE_TRAJ");
    if (c.trajFile.empty()) G4Exception("BeamlinePrimaryGenerator", "notraj", FatalException, "G4FLUKA_BEAMLINE_TRAJ unset");
    c.muon = Env("G4FLUKA_BEAMLINE_MUON", "mu+");
    fSource = std::make_unique<BibSource>(c);
    // G4FLUKA_BEAMLINE_PRIMARIES=<csv>: replay a fixed list of decay products
    // instead of sampling (beamline/source_test output: one charged daughter
    // per line, columns by header name), one line per decay, starting at line
    // G4FLUKA_BEAMLINE_PRIM_OFFSET (default 0). The same list drives FLUKA's
    // source_list.f, so both codes see identical primaries (paired decays).
    const std::string plist = Env("G4FLUKA_BEAMLINE_PRIMARIES");
    if (!plist.empty()) {
        std::ifstream in(plist);
        if (!in) G4Exception("BeamlinePrimaryGenerator", "noprim", FatalException, ("cannot open " + plist).c_str());
        std::string line;
        auto chomp = [](std::string& l) { while (!l.empty() && (l.back() == '\r' || l.back() == ' ')) l.pop_back(); };
        std::getline(in, line);
        chomp(line);
        std::map<std::string, int> col;
        {
            std::stringstream hs(line);
            int i = 0;
            for (std::string tok; std::getline(hs, tok, ',');) col[tok] = i++;
        }
        for (const char* k : {"s_cm", "x_cm", "y_cm", "z_cm", "age_s", "t_ns", "pdg", "ekin_GeV", "dx", "dy", "dz"})
            if (!col.count(k)) G4Exception("BeamlinePrimaryGenerator", "primcol", FatalException, k);
        while (std::getline(in, line)) {
            chomp(line);
            if (line.empty() || line[0] == '#') continue;
            std::vector<double> v;
            std::stringstream ls(line);
            for (std::string tok; std::getline(ls, tok, ',');) v.push_back(std::atof(tok.c_str()));
            fList.push_back({v[col["s_cm"]], v[col["x_cm"]], v[col["y_cm"]], v[col["z_cm"]], v[col["age_s"]],
                             v[col["t_ns"]], (int)v[col["pdg"]], v[col["ekin_GeV"]], v[col["dx"]], v[col["dy"]],
                             v[col["dz"]]});
        }
        fOffset = std::atol(Env("G4FLUKA_BEAMLINE_PRIM_OFFSET", "0").c_str());
        G4cout << "*** g4fluka: BIB primaries from list " << plist << " (" << fList.size() << " decays), offset "
               << fOffset << " ***" << G4endl;
    }
    fPerEvent = std::atoi(Env("G4FLUKA_BEAMLINE_PEREVENT", "1").c_str());
    if (fPerEvent < 1) fPerEvent = 1;
    PrimaryGeneratorAction::SetPerEvent(fPerEvent);
    gPerEvent = fPerEvent;
    gTiming = Env("G4FLUKA_BEAMLINE_TIMING") == "1";
    if (const char* e = std::getenv("G4FLUKA_GAMMACUT_KEV")) gGammaCut = std::atof(e) * keV;
    G4cout << "*** g4fluka: BIB source " << c.muon << ", " << fPerEvent << " decay(s) per event"
           << (gTiming ? ", per-material step timing on" : "")
           << (gGammaCut > 0 ? ", photon cut " + std::to_string(gGammaCut / keV) + " keV" : "") << " ***" << G4endl;
}

BeamlinePrimaryGenerator::~BeamlinePrimaryGenerator() = default;

void BeamlinePrimaryGenerator::GeneratePrimaries(G4Event* evt)
{
    G4cout << "[beamline] event " << evt->GetEventID() << " start, run wall "
           << std::chrono::duration<double>(Clock::now() - gRunStart).count() << " s, " << gSteps << " steps so far"
           << G4endl;
    if (gHits) std::fflush(gHits);
    if (gDecayFile) std::fflush(gDecayFile);
    gDecays.clear();
    WriteSyn();
    gSynEvent = evt->GetEventID();
    BeamlineSynRad::ResetEvent();
    if (!fList.empty()) {
        for (int i = 0; i < fPerEvent; ++i) {
            const long k = fOffset + (long)evt->GetEventID() * fPerEvent + i;
            if (k >= (long)fList.size())
                G4Exception("BeamlinePrimaryGenerator", "primend", FatalException, "primaries list exhausted");
            const ListPrimary& q = fList[k];
            auto* vtx = new G4PrimaryVertex(G4ThreeVector(q.x, q.y, q.z) * cm, q.t_ns * ns);
            auto* pp = new G4PrimaryParticle(q.pdg);
            pp->SetMomentumDirection(G4ThreeVector(q.dx, q.dy, q.dz).unit());
            pp->SetKineticEnergy(q.ekin * GeV);
            vtx->SetPrimary(pp);
            evt->AddPrimaryVertex(vtx);
            gDecays.push_back({q.x, q.y, q.z, q.s, q.age, q.ekin});
            if (gDecayFile)
                std::fprintf(gDecayFile, "%d,%d,%.9g,%.9g,%.9g,%.6f,%.9e,%.9g\n", evt->GetEventID(), i, q.x, q.y, q.z,
                             q.s, q.age, q.ekin);
        }
        return;
    }
    // Optional conditioning for event displays: G4FLUKA_BEAMLINE_ZWINDOW=zlo,zhi
    // (cm) and G4FLUKA_BEAMLINE_EMIN_GEV reject source decays until the decay z
    // and the charged daughter's energy are inside the window (draws more random
    // numbers, so it changes the event sequence; off by default).
    static const std::string zw = Env("G4FLUKA_BEAMLINE_ZWINDOW");
    static const double emin = std::atof(Env("G4FLUKA_BEAMLINE_EMIN_GEV", "0").c_str()) * GeV;
    double zlo = -1e30, zhi = 1e30;
    if (!zw.empty()) std::sscanf(zw.c_str(), "%lf,%lf", &zlo, &zhi);
    const bool cond = !zw.empty() || emin > 0;
    for (int i = 0; i < fPerEvent; ++i) {
        if (cond) {
            for (long tries = 1;; ++tries) {
                G4Event scratch;
                fSource->Generate(&scratch);
                const G4PrimaryVertex* sv = scratch.GetPrimaryVertex(0);
                const double ek = sv && sv->GetPrimary() ? sv->GetPrimary()->GetKineticEnergy() : 0.;
                const double z = fSource->Last().z_cm;
                if (z >= zlo && z <= zhi && ek >= emin) {
                    evt->AddPrimaryVertex(new G4PrimaryVertex(*sv));
                    G4cout << "[beamline] conditioned decay after " << tries << " tries: z " << z << " cm, "
                           << ek / GeV << " GeV" << G4endl;
                    break;
                }
                if (tries > 100000000L)
                    G4Exception("BeamlinePrimaryGenerator", "zwindow", FatalException, "decay window never hit");
            }
        } else {
            fSource->Generate(evt);  // one vertex with one charged primary
        }
        const auto& d = fSource->Last();
        const G4PrimaryVertex* v = evt->GetPrimaryVertex(evt->GetNumberOfPrimaryVertex() - 1);
        const G4PrimaryParticle* p = v->GetPrimary();
        const double ek = p ? p->GetKineticEnergy() : 0.;
        gDecays.push_back({d.x_cm, d.y_cm, d.z_cm, d.s_cm, d.age_s, ek / GeV});
        if (gDecayFile)
            std::fprintf(gDecayFile, "%d,%d,%.9g,%.9g,%.9g,%.6f,%.9e,%.9g\n", evt->GetEventID(), i, d.x_cm, d.y_cm,
                         d.z_cm, d.s_cm, d.age_s, ek / GeV);
    }
}

// ---- ancestry -----------------------------------------------------------------
void BeamlineTrackingAction::PreUserTrackingAction(const G4Track* track)
{
    TrackingAction::PreUserTrackingAction(track);
    // region thresholds at creation (FLUKA discards a particle produced below the
    // cutoff of its region): stopped before its first step
    if (BeamlineCuts::Active() && track->GetVolume())
        BeamlineCuts::Apply(const_cast<G4Track*>(track), track->GetVolume()->GetLogicalVolume());
    const int ev = CurrentEvent();
    if (ev != gRootEvent) {
        gRoot.clear();
        gPdg.clear();
        gVtxT.clear();
        gRootInfo.clear();
        gParentE.clear();
        gRootEvent = ev;
    }
    if (gOriginFile) {
        const int tid = track->GetTrackID();
        gVtxT[tid] = track->GetGlobalTime();
        auto pe = gParentE.find(track);
        if (pe != gParentE.end()) {
            const G4ThreeVector v = track->GetVertexPosition();
            auto pp = gPdg.find(track->GetParentID());
            gRootInfo[tid] = RootInfo{v.x(), v.y(), v.z(), pe->second, pp != gPdg.end() ? pp->second : 0,
                                      track->GetLogicalVolumeAtVertex(), track->GetCreatorProcess()};
            gParentE.erase(pe);
        } else {
            auto pr = gRootInfo.find(track->GetParentID());
            if (pr != gRootInfo.end()) gRootInfo[tid] = pr->second;
        }
    }
    const int id = track->GetTrackID(), parent = track->GetParentID();
    if (parent == 0) {
        gRoot[id] = id;
    } else {
        auto it = gRoot.find(parent);
        gRoot[id] = it != gRoot.end() ? it->second : 0;
    }
    gPdg[id] = track->GetDefinition()->GetPDGEncoding();

    if (gRecEvents.count(ev)) {
        if (gRecEvent != ev) RecOpen(ev);
        const G4VProcess* cp = track->GetCreatorProcess();
        const G4ThreeVector x = track->GetPosition();
        RecTrack r{id, parent, track->GetDefinition()->GetPDGEncoding(),
                   static_cast<float>(track->GetKineticEnergy() / MeV), static_cast<float>(x.x()),
                   static_cast<float>(x.y()), static_cast<float>(x.z()), static_cast<float>(track->GetGlobalTime() / ns),
                   Intern(cp ? cp->GetProcessName() : "primary"),
                   Intern(parent ? std::string(track->GetCreatorModelName()) : "primary"),
                   static_cast<std::uint8_t>(TrackingAction::CurrentTrackDelayed() ? 1 : 0)};
        std::fwrite(&r, sizeof r, 1, gRecTracks);
    } else if (gRecEvent >= 0) {
        RecClose();
    }
}

// ---- stepping ------------------------------------------------------------------
BeamlineSteppingAction::BeamlineSteppingAction() = default;

void BeamlineSteppingAction::UserSteppingAction(const G4Step* step)
{
    if (TimingBreakdown::Enabled()) TimingBreakdown::Instance().Step(step);
    G4Track* t = step->GetTrack();
    const G4StepPoint* pre = step->GetPreStepPoint();
    const G4StepPoint* post = step->GetPostStepPoint();

    ++gSteps;
    if (gStuckN > 0) {
        const int ev = CurrentEvent(), id = t->GetTrackID();
        if (id != gStuckTrack || ev != gStuckEvent) {
            gStuckTrack = id;
            gStuckEvent = ev;
            gStuckCount = 0;
        }
        gStuckCount = step->GetStepLength() < 1e-6 * mm ? gStuckCount + 1 : 0;
        if (gStuckCount >= gStuckN && t->GetTrackStatus() == fAlive) {
            ++gStuckKills;
            gStuckE += t->GetKineticEnergy();
            {
                const G4VProcess* sp = post->GetProcessDefinedStep();
                auto& w = gStuckWhat[t->GetDefinition()->GetParticleName() + "|"
                                     + (pre->GetPhysicalVolume() ? pre->GetPhysicalVolume()->GetLogicalVolume()->GetName() : "-")
                                     + "|" + (sp ? sp->GetProcessName() : "-") + "|"
                                     + (pre->GetMaterial() ? pre->GetMaterial()->GetName() : "-")];
                ++w.first;
                w.second += t->GetKineticEnergy();
            }
            if (gStuckKills <= 20)
                G4cout << "*** g4fluka: STUCKKILL event " << ev << " track " << id << " "
                       << t->GetDefinition()->GetParticleName() << " " << t->GetKineticEnergy() / MeV << " MeV in "
                       << (pre->GetPhysicalVolume() ? pre->GetPhysicalVolume()->GetName() : "-") << " at "
                       << post->GetPosition() / cm << " cm" << G4endl;
            t->SetTrackStatus(fStopAndKill);
            gStuckCount = 0;
            return;
        }
    }
    if (gOriginFile && IsEmParent(t->GetDefinition()->GetPDGEncoding())) {
        const auto* secs = step->GetSecondaryInCurrentStep();
        if (secs && !secs->empty()) {
            const double pe = pre->GetKineticEnergy();
            for (const G4Track* sec : *secs) {
                const int spdg = sec->GetDefinition()->GetPDGEncoding();
                if (!IsHadronic(spdg)) continue;
                gParentE[sec] = pe;
                if (pe > 1. * GeV) {
                    const G4ThreeVector x = sec->GetPosition();
                    const G4VProcess* cp = post->GetProcessDefinedStep();
                    std::fprintf(gHardRootFile, "%d,%d,%.9g,%.9g,%.9g,%.9g,%s,%s,%d,%.9g\n", CurrentEvent(),
                                 t->GetDefinition()->GetPDGEncoding(), pe / GeV, x.x() / cm, x.y() / cm, x.z() / cm,
                                 pre->GetPhysicalVolume() ? pre->GetPhysicalVolume()->GetLogicalVolume()->GetName().c_str() : "-",
                                 cp ? cp->GetProcessName().c_str() : "-", spdg, sec->GetKineticEnergy() / GeV);
                }
            }
        }
    }
    static const long traceN = std::atol(Env("G4FLUKA_BEAMLINE_TRACE", "0").c_str());
    static FILE* trace = traceN > 0 ? std::fopen("BIB_trace.csv", "w") : nullptr;
    if (trace && gSteps <= traceN) {
        const G4ThreeVector a = pre->GetPosition(), b = post->GetPosition();
        const G4VPhysicalVolume* pp = pre->GetPhysicalVolume();
        const G4VPhysicalVolume* qp = post->GetPhysicalVolume();
        std::fprintf(trace, "%ld,%d,%d,%s,%.6g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%s,%s,%s,%d\n", gSteps,
                     CurrentEvent(), t->GetTrackID(), t->GetDefinition()->GetParticleName().c_str(),
                     pre->GetKineticEnergy() / MeV, a.x(), a.y(), a.z(), b.x(), b.y(), b.z(),
                     t->GetMomentumDirection().x(), t->GetMomentumDirection().y(), t->GetMomentumDirection().z(),
                     pp ? pp->GetName().c_str() : "-", qp ? qp->GetName().c_str() : "-",
                     post->GetProcessDefinedStep() ? post->GetProcessDefinedStep()->GetProcessName().c_str() : "-",
                     (int)post->GetStepStatus());
        std::fflush(trace);
    }
    if (gTiming) {
        const auto now = Clock::now();
        const int ev = CurrentEvent();
        if (ev == gLastEvent) {
            const G4VPhysicalVolume* ppv = pre->GetPhysicalVolume();
            auto& v = gTime[{ppv ? ppv->GetLogicalVolume() : nullptr, Class(t, pre->GetKineticEnergy())}];
            v.first += std::chrono::duration<double>(now - gLast).count();
            ++v.second;
        }
        gLastEvent = ev;
        gLast = now;
        if (gDumpEvery > 0 && (gSteps & 0xffff) == 0
            && std::chrono::duration<double>(now - gLastDump).count() > gDumpEvery) {
            WriteTime();
            if (gHits) std::fflush(gHits);
            if (gDecayFile) std::fflush(gDecayFile);
            gLastDump = now;
        }
    }

    // Entry into a black hole (and the scored region)
    const G4VPhysicalVolume* pv = post->GetPhysicalVolume();
    if (gRecSteps && CurrentEvent() == gRecEvent) {
        std::uint8_t flags = 0;
        if (pv && post->GetStepStatus() == fGeomBoundary) {
            const G4LogicalVolume* plv = pv->GetLogicalVolume();
            if (plv == gScoreLV) flags |= 1;
            if (gBlackHoles.count(plv)) flags |= 2;
        }
        const G4Material* mat = pre->GetMaterial();
        auto it = gRecMat.find(mat);
        if (it == gRecMat.end()) it = gRecMat.emplace(mat, Intern(mat ? mat->GetName() : "none")).first;
        const G4ThreeVector x = post->GetPosition();
        RecStep r{t->GetTrackID(), static_cast<float>(x.x()), static_cast<float>(x.y()), static_cast<float>(x.z()),
                  static_cast<float>(post->GetKineticEnergy() / MeV), static_cast<float>(post->GetGlobalTime() / ns),
                  it->second, flags};
        std::fwrite(&r, sizeof r, 1, gRecSteps);
    }
    if (gFirstHit && pv && post->GetStepStatus() == fGeomBoundary) {
        const G4Material* pm = pre->GetMaterial();
        const G4Material* qm = post->GetMaterial();
        if (pm && qm && pm->GetDensity() <= kVacuumDensity && qm->GetDensity() > kVacuumDensity) {
            const G4VProcess* cp = t->GetCreatorProcess();
            const G4ThreeVector x = post->GetPosition();
            const G4VPhysicalVolume* ppv = pre->GetPhysicalVolume();
            std::fprintf(gFirstHitFile, "%d,%d,%d,%d,%s,%.9g,%.9g,%.9g,%.9g,%.6f,%s,%s\n", CurrentEvent(), t->GetTrackID(),
                         t->GetParentID(), t->GetDefinition()->GetPDGEncoding(),
                         cp ? cp->GetProcessName().c_str() : "primary", post->GetKineticEnergy() / GeV, x.x() / cm,
                         x.y() / cm, x.z() / cm, post->GetGlobalTime() / ns,
                         ppv ? ppv->GetLogicalVolume()->GetName().c_str() : "-", pv->GetLogicalVolume()->GetName().c_str());
            t->SetTrackStatus(fStopAndKill);
            return;
        }
    }
    if (pv && post->GetStepStatus() == fGeomBoundary) {
        const G4LogicalVolume* lv = pv->GetLogicalVolume();
        if (lv == gScoreLV && gHits) {
            const int id = t->GetTrackID();
            const int root = gRoot.count(id) ? gRoot[id] : 0;
            const int parentPdg = gPdg.count(t->GetParentID()) ? gPdg[t->GetParentID()] : 0;
            const G4ThreeVector x = post->GetPosition(), u = post->GetMomentumDirection();
            std::fprintf(gHits, "%d,%d,%d,%d,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.9g,%.6f,%d\n", CurrentEvent(), root - 1,
                         t->GetDefinition()->GetPDGEncoding(), parentPdg, post->GetKineticEnergy() / GeV, x.x() / cm,
                         x.y() / cm, x.z() / cm, u.x(), u.y(), u.z(), post->GetGlobalTime() / ns,
                         TrackingAction::CurrentTrackDelayed() ? 0 : 1);
            if (gOriginFile) {
                auto ri = gRootInfo.find(id);
                const RootInfo r = ri != gRootInfo.end() ? ri->second : RootInfo{0., 0., 0., 0., 0, nullptr, nullptr};
                const G4ThreeVector v = t->GetVertexPosition();
                const G4LogicalVolume* vlv = t->GetLogicalVolumeAtVertex();
                const G4VProcess* cp = t->GetCreatorProcess();
                const double vt = gVtxT.count(id) ? gVtxT[id] : -1.;
                std::fprintf(gOriginFile, "%d,%d,%d,%.9g,%.6f,%.9g,%.9g,%.9g,%.6f,%.9g,%s,%s,%d,%.9g,%.9g,%.9g,%.9g,%s,%d,%s\n",
                             CurrentEvent(), root - 1, t->GetDefinition()->GetPDGEncoding(),
                             post->GetKineticEnergy() / GeV, post->GetGlobalTime() / ns, v.x() / cm, v.y() / cm,
                             v.z() / cm, vt / ns, t->GetVertexKineticEnergy() / GeV,
                             vlv ? vlv->GetName().c_str() : "-", cp ? cp->GetProcessName().c_str() : "primary",
                             parentPdg, r.x / cm, r.y / cm, r.z / cm, r.e / GeV,
                             r.lv ? r.lv->GetName().c_str() : "none", r.ppdg,
                             r.proc ? r.proc->GetProcessName().c_str() : "none");
            }
        }
        if (gBlackHoles.count(lv)) {
            t->SetTrackStatus(fStopAndKill);
            return;
        }
    }
    if (pv && t->GetTrackStatus() == fAlive && BeamlineCuts::Active() && BeamlineCuts::Apply(t, pv->GetLogicalVolume()))
        return;

    if (gGammaCut > 0. && t->GetDefinition() == G4Gamma::Definition() && t->GetTrackStatus() == fAlive
        && t->GetKineticEnergy() < gGammaCut)
        t->SetTrackStatus(fStopAndKill);
    if (KillBelow::Get().on && t->GetTrackStatus() == fAlive && KillBelow::Below(t)) t->SetTrackStatus(fStopAndKill);
}
