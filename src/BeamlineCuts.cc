// Per-region gamma / e- / e+ transport thresholds; see include/BeamlineCuts.hh.
#include "BeamlineCuts.hh"

#include "G4EmParameters.hh"
#include "G4Electron.hh"
#include "G4Exception.hh"
#include "G4GDMLParser.hh"
#include "G4Gamma.hh"
#include "G4LogicalVolume.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4Material.hh"
#include "G4Positron.hh"
#include "G4SystemOfUnits.hh"
#include "G4Track.hh"
#include "G4ios.hh"

#include <fnmatch.h>

#include <algorithm>
#include <array>
#include <cstdlib>
#include <fstream>
#include <limits>
#include <sstream>

namespace
{
struct Rule {
    std::string kind, pattern;  // kind: all, region, material, volume
    std::array<double, 3> v;    // -1 = no threshold given ("-"): keep the earlier rule's
};
std::vector<int> gRow;                        // LV instance ID -> row + 1 (0: none)
std::vector<const G4LogicalVolume*> gLV;      // row -> volume
std::vector<BeamlineCuts::Cut> gCut;          // row -> thresholds
std::array<long, 3> gN{};                     // stopped tracks by particle
std::array<double, 3> gE{};                   // and their kinetic energy
std::string gFile;

double Value(const std::string& s, const std::string& line)
{
    if (s == "-") return -1.;
    if (s == "kill") return std::numeric_limits<double>::infinity();
    char* end = nullptr;
    const double v = std::strtod(s.c_str(), &end);
    if (!end || *end || v < 0.)
        G4Exception("BeamlineCuts", "value", FatalException, ("bad threshold '" + s + "' in: " + line).c_str());
    return v * keV;
}

std::string Aux(const G4GDMLParser& gdml, const G4LogicalVolume* lv, const char* type)
{
    for (const auto& a : gdml.GetVolumeAuxiliaryInformation(const_cast<G4LogicalVolume*>(lv)))
        if (a.type == type) return a.value;
    return "";
}

bool Match(const Rule& r, const G4GDMLParser& gdml, const G4LogicalVolume* lv)
{
    if (r.kind == "all") return true;
    std::string name;
    if (r.kind == "region") {
        name = Aux(gdml, lv, "FlukaRegion");
    } else if (r.kind == "material") {
        name = Aux(gdml, lv, "FlukaMaterial");
        if (name.empty() && lv->GetMaterial()) name = lv->GetMaterial()->GetName();
    } else {
        name = lv->GetName();
    }
    return !name.empty() && fnmatch(r.pattern.c_str(), name.c_str(), 0) == 0;
}

std::string Kev(double v)
{
    if (v <= 0.) return "-";
    if (v == std::numeric_limits<double>::infinity()) return "kill";
    std::ostringstream o;
    o << v / keV;
    return o.str();
}
}  // namespace

void BeamlineCuts::Configure(const G4GDMLParser& gdml)
{
    const char* env = std::getenv("G4FLUKA_BEAMLINE_CUTS");
    if (!env || !*env) return;
    gFile = env;
    std::ifstream in(gFile);
    if (!in) G4Exception("BeamlineCuts", "nofile", FatalException, ("cannot open " + gFile).c_str());
    std::vector<Rule> rules;
    for (std::string line; std::getline(in, line);) {
        const std::string text = line.substr(0, line.find('#'));
        std::istringstream ls(text);
        std::string sel, a, b, c, extra;
        if (!(ls >> sel)) continue;
        if (!(ls >> a >> b >> c) || (ls >> extra))
            G4Exception("BeamlineCuts", "line", FatalException, ("want <selector> <gamma> <e-> <e+>: " + line).c_str());
        Rule r;
        if (sel == "*") {
            r.kind = "all";
        } else {
            const auto colon = sel.find(':');
            r.kind = colon == std::string::npos ? "" : sel.substr(0, colon);
            r.pattern = colon == std::string::npos ? "" : sel.substr(colon + 1);
            if ((r.kind != "region" && r.kind != "material" && r.kind != "volume") || r.pattern.empty())
                G4Exception("BeamlineCuts", "selector", FatalException,
                            ("selector must be *, region:<glob>, material:<glob> or volume:<glob>: " + line).c_str());
        }
        r.v = {Value(a, line), Value(b, line), Value(c, line)};
        rules.push_back(r);
    }
    std::vector<std::size_t> used(rules.size(), 0);
    for (const G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance()) {
        std::array<double, 3> v{-1., -1., -1.};
        for (std::size_t i = 0; i < rules.size(); ++i)
            if (Match(rules[i], gdml, lv)) {
                ++used[i];
                for (int p = 0; p < 3; ++p)
                    if (rules[i].v[p] >= 0.) v[p] = rules[i].v[p];
            }
        if (v[0] <= 0. && v[1] <= 0. && v[2] <= 0.) continue;
        const int id = lv->GetInstanceID();
        if ((int)gRow.size() <= id) gRow.resize(id + 1, 0);
        gLV.push_back(lv);
        gCut.push_back(Cut{std::max(v[0], 0.), std::max(v[1], 0.), std::max(v[2], 0.)});
        gRow[id] = (int)gLV.size();
    }
    for (std::size_t i = 0; i < rules.size(); ++i)
        if (!used[i])
            G4Exception("BeamlineCuts", "unused", JustWarning,
                        ("rule matches no volume: " + rules[i].kind + ":" + rules[i].pattern).c_str());
    // Thresholds below the global ones cannot act in Geant4
    const double eFloor = G4EmParameters::Instance()->LowestElectronEnergy();
    const char* gc = std::getenv("G4FLUKA_GAMMACUT_KEV");
    const double gFloor = gc ? std::atof(gc) * keV : 0.;
    double minG = std::numeric_limits<double>::infinity(), minE = minG;
    for (const Cut& c : gCut) {
        if (c.g > 0.) minG = std::min(minG, c.g);
        if (c.em > 0.) minE = std::min(minE, c.em);
        if (c.ep > 0.) minE = std::min(minE, c.ep);
    }
    if (minE < eFloor || (gFloor > 0. && minG < gFloor))
        G4Exception("BeamlineCuts", "floor", JustWarning,
                    "some region thresholds are below the global ones (lowestElectronEnergy, "
                    "G4FLUKA_GAMMACUT_KEV) and have no effect in Geant4");
    G4cout << "*** g4fluka: beamline region cuts from " << gFile << " -- " << rules.size() << " rules, "
           << gLV.size() << " volumes with thresholds; global floors e+- " << eFloor / keV << " keV, gamma "
           << (gFloor > 0. ? std::to_string(gFloor / keV) + " keV" : std::string("none")) << " ***" << G4endl;
    // one line per distinct threshold set, with a count and an example volume
    std::vector<std::pair<std::string, std::pair<int, std::string>>> sets;
    for (std::size_t i = 0; i < gLV.size(); ++i) {
        const std::string key = Kev(gCut[i].g) + " / " + Kev(gCut[i].em) + " / " + Kev(gCut[i].ep);
        auto it = std::find_if(sets.begin(), sets.end(), [&](auto& s) { return s.first == key; });
        if (it == sets.end())
            sets.push_back({key, {1, gLV[i]->GetName()}});
        else
            ++it->second.first;
    }
    for (const auto& s : sets)
        G4cout << "*** g4fluka: region cuts gamma / e- / e+ [keV] " << s.first << " in " << s.second.first
               << " volumes (e.g. " << s.second.second << ") ***" << G4endl;
}

bool BeamlineCuts::Active() { return !gLV.empty(); }

bool BeamlineCuts::Apply(G4Track* t, const G4LogicalVolume* lv)
{
    if (!lv) return false;
    const int id = lv->GetInstanceID();
    if (id >= (int)gRow.size() || !gRow[id]) return false;
    const Cut& c = gCut[gRow[id] - 1];
    const G4ParticleDefinition* d = t->GetDefinition();
    int p;
    double thr;
    if (d == G4Gamma::Definition()) p = 0, thr = c.g;
    else if (d == G4Electron::Definition()) p = 1, thr = c.em;
    else if (d == G4Positron::Definition()) p = 2, thr = c.ep;
    else return false;
    const double ke = t->GetKineticEnergy();
    if (!(ke < thr)) return false;
    ++gN[p];
    gE[p] += ke;
    t->SetTrackStatus(p == 2 ? fStopButAlive : fStopAndKill);
    return true;
}

std::vector<std::pair<const G4LogicalVolume*, BeamlineCuts::Cut>> BeamlineCuts::Table()
{
    std::vector<std::pair<const G4LogicalVolume*, Cut>> t;
    for (std::size_t i = 0; i < gLV.size(); ++i) t.emplace_back(gLV[i], gCut[i]);
    std::sort(t.begin(), t.end(), [](auto& a, auto& b) { return a.first->GetName() < b.first->GetName(); });
    return t;
}

void BeamlineCuts::Report()
{
    if (!Active()) return;
    const char* kN[3] = {"gamma", "e-", "e+"};
    for (int p = 0; p < 3; ++p)
        G4cout << "*** g4fluka: region cuts stopped " << gN[p] << " " << kN[p] << " in Geant4, " << gE[p] / MeV
               << " MeV ***" << G4endl;
    gN = {};
    gE = {};
}
