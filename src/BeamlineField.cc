#include "BeamlineField.hh"

#include "G4ChordFinder.hh"
#include "G4Exception.hh"
#include "G4FieldManager.hh"
#include "G4GDMLParser.hh"
#include "G4LogicalVolume.hh"
#include "G4LogicalVolumeStore.hh"
#include "G4PhysicalVolumeStore.hh"
#include "G4SystemOfUnits.hh"
#include "G4VPhysicalVolume.hh"
#include "G4VSolid.hh"
#include "G4Electron.hh"
#include "G4Positron.hh"
#include "G4Track.hh"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include "G4ios.hh"
#include <fstream>
#include <map>
#include <sstream>

bool BeamlineField::fSuppressMagnets = false;
long BeamlineField::fSuppressedCalls = 0;

namespace
{
// G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV (BeamlineField.hh): sets the per-step
// flag from the track before Geant4 propagates it.
class MagnetFreeFieldManager final : public G4FieldManager
{
public:
    MagnetFreeFieldManager(G4Field* f, double eminus, double eplus) : G4FieldManager(f), fEm(eminus), fEp(eplus) {}
    void ConfigureForTrack(const G4Track* t) override
    {
        const auto* d = t->GetDefinition();
        const double ke = t->GetKineticEnergy();
        BeamlineField::fSuppressMagnets
            = (d == G4Electron::Definition() && ke < fEm) || (d == G4Positron::Definition() && ke < fEp);
    }

private:
    double fEm, fEp;
};

void Tree(const G4LogicalVolume* lv, std::set<const G4LogicalVolume*>& out)
{
    for (std::size_t i = 0; i < lv->GetNoDaughters(); ++i) {
        const G4LogicalVolume* d = lv->GetDaughter(i)->GetLogicalVolume();
        if (out.insert(d).second) Tree(d, out);
    }
}

std::string Aux(const G4GDMLParser& gdml, const G4LogicalVolume* lv, const std::string& type)
{
    for (const auto& a : gdml.GetVolumeAuxiliaryInformation(const_cast<G4LogicalVolume*>(lv)))
        if (a.type == type) return a.value;
    return "";
}
}  // namespace

BeamlineField::BeamlineField(const std::string& table, const G4GDMLParser& gdml)
{
    std::ifstream in(table);
    if (!in) G4Exception("BeamlineField", "nofile", FatalException, ("cannot open " + table).c_str());
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::istringstream s(line);
        std::string kw;
        s >> kw;
        if (kw == "REGION") {
            std::string r;
            s >> r;
            fFieldRegions.insert(r);
        } else if (kw == "FIELD") {
            Def d;
            std::string type;
            double ux, uy, uz;
            s >> d.name >> type >> d.K >> d.core >> ux >> uy >> uz >> d.target;
            for (int i = 0; i < 3; ++i) {
                for (int j = 0; j < 3; ++j) s >> d.R[i][j];
                s >> d.t[i];
            }
            if (!s) G4Exception("BeamlineField", "badline", FatalException, line.c_str());
            d.type = type == "CONSTANT" ? kConstant : type == "DIPOLE" ? kDipole : kQuadrupole;
            if (type != "CONSTANT" && type != "DIPOLE" && type != "QUADRUPOLE")
                G4Exception("BeamlineField", "badtype", FatalException, line.c_str());
            d.u = G4ThreeVector(ux, uy, uz);
            fDefs.push_back(d);
        }
    }

    // Lattice cells: logical volumes with aux FlukaLatticeCell, placed in the world.
    std::map<std::string, int> cellIndex;
    for (const G4VPhysicalVolume* pv : *G4PhysicalVolumeStore::GetInstance()) {
        const std::string name = Aux(gdml, pv->GetLogicalVolume(), "FlukaLatticeCell");
        if (name.empty()) continue;
        if (pv->GetMotherLogical() != gdml.GetWorldVolume()->GetLogicalVolume())
            G4Exception("BeamlineField", "nested", FatalException, ("cell not in world: " + name).c_str());
        if (cellIndex.count(name))
            G4Exception("BeamlineField", "dup", FatalException, ("cell placed twice: " + name).c_str());
        Cell c;
        c.name = name;
        c.solid = pv->GetLogicalVolume()->GetSolid();
        c.lv = pv->GetLogicalVolume();
        const G4AffineTransform place(pv->GetObjectRotationValue(), pv->GetObjectTranslation());  // local -> global
        c.toLocal = place.Inverse();
        G4ThreeVector pmin, pmax;
        c.solid->BoundingLimits(pmin, pmax);
        c.lo = G4ThreeVector(DBL_MAX, DBL_MAX, DBL_MAX);
        c.hi = -c.lo;
        for (int k = 0; k < 8; ++k) {
            const G4ThreeVector corner((k & 1) ? pmax.x() : pmin.x(), (k & 2) ? pmax.y() : pmin.y(),
                                       (k & 4) ? pmax.z() : pmin.z());
            const G4ThreeVector g = place.TransformPoint(corner);
            c.lo = G4ThreeVector(std::min(c.lo.x(), g.x()), std::min(c.lo.y(), g.y()), std::min(c.lo.z(), g.z()));
            c.hi = G4ThreeVector(std::max(c.hi.x(), g.x()), std::max(c.hi.y(), g.y()), std::max(c.hi.z(), g.z()));
        }
        cellIndex[name] = (int)fCells.size();
        fCells.push_back(c);
    }
    for (auto& d : fDefs) {
        auto it = cellIndex.find(d.target);
        if (it == cellIndex.end())
            G4Exception("BeamlineField", "nocell", FatalException, ("no lattice cell " + d.target).c_str());
        d.cell = it->second;
    }
    G4cout << "[BeamlineField] " << fDefs.size() << " fields in " << fCells.size() << " lattice cells, "
           << fFieldRegions.size() << " field-carrying FLUKA regions (" << table << ")" << G4endl;
}

G4ThreeVector BeamlineField::FieldOf(int i, const G4ThreeVector& x) const
{
    const Def& d = fDefs[i];
    double p[3];
    for (int r = 0; r < 3; ++r) p[r] = d.R[r][0] * x.x() + d.R[r][1] * x.y() + d.R[r][2] * x.z() + d.t[r];
    if (d.core > 0 && std::hypot(p[0], p[1]) > d.core) return G4ThreeVector();
    G4ThreeVector bf;  // tesla, field frame
    switch (d.type) {
        case kConstant:   bf = d.K * d.u; break;
        case kDipole:     bf = G4ThreeVector(0., d.K, 0.); break;
        case kQuadrupole: bf = G4ThreeVector(d.K * p[1] / cm, d.K * p[0] / cm, 0.); break;
    }
    // back to global: R^T b
    return G4ThreeVector(d.R[0][0] * bf.x() + d.R[1][0] * bf.y() + d.R[2][0] * bf.z(),
                         d.R[0][1] * bf.x() + d.R[1][1] * bf.y() + d.R[2][1] * bf.z(),
                         d.R[0][2] * bf.x() + d.R[1][2] * bf.y() + d.R[2][2] * bf.z()) * tesla;
}

void BeamlineField::GetFieldValue(const G4double point[4], G4double* B) const
{
    B[0] = B[1] = B[2] = 0.;
    const G4ThreeVector x(point[0], point[1], point[2]);
    for (int i = 0; i < (int)fDefs.size(); ++i) {
        const Cell& c = fCells[fDefs[i].cell];
        if (x.x() < c.lo.x() || x.x() > c.hi.x() || x.y() < c.lo.y() || x.y() > c.hi.y() || x.z() < c.lo.z()
            || x.z() > c.hi.z())
            continue;
        if (c.solid->Inside(c.toLocal.TransformPoint(x)) == kOutside) continue;
        if (fSuppressMagnets && fDefs[i].type != kConstant) {
            ++fSuppressedCalls;
            return;
        }
        const G4ThreeVector b = FieldOf(i, x);
        B[0] = b.x();
        B[1] = b.y();
        B[2] = b.z();
        return;
    }
}

int BeamlineField::Setup(const G4GDMLParser& gdml, double deltaChord, double deltaIntersection, double minStep)
{
    G4FieldManager* fm = nullptr;
    if (const char* env = std::getenv("G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV"); env && *env) {
        double em = 0., ep = 0.;
        if (std::sscanf(env, "%lf,%lf", &em, &ep) != 2)
            G4Exception("BeamlineField", "fieldfree", FatalException, "G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV=e-,e+ (MeV)");
        fm = new MagnetFreeFieldManager(this, em * MeV, ep * MeV);
        G4cout << "*** g4fluka: quad/dipole fields OFF for e- < " << em << " MeV and e+ < " << ep
               << " MeV (solenoid kept; Celeritas field-free mimic) ***" << G4endl;
    } else {
        fm = new G4FieldManager(this);
    }
    fm->CreateChordFinder(this);
    fm->GetChordFinder()->SetDeltaChord(deltaChord);
    fm->SetDeltaIntersection(deltaIntersection);
    fm->SetDeltaOneStep(deltaIntersection);
    fm->SetMinimumEpsilonStep(1e-9);
    fm->SetMaximumEpsilonStep(1e-6);
    (void)minStep;
    std::set<G4LogicalVolume*> flagged;
    for (G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance())
        if (fFieldRegions.count(Aux(gdml, lv, "FlukaRegion"))) flagged.insert(lv);
    for (G4LogicalVolume* lv : flagged) lv->SetFieldManager(fm, false);
    fFlagged.insert(flagged.begin(), flagged.end());
    // Daughters that inherited the field but are not flagged in FLUKA: no field.
    auto* none = new G4FieldManager();
    int cleared = 0;
    for (G4LogicalVolume* lv : *G4LogicalVolumeStore::GetInstance())
        if (!flagged.count(lv) && lv->GetFieldManager() != nullptr && lv->GetFieldManager() != none) {
            lv->SetFieldManager(none, false);
            ++cleared;
        }
    G4cout << "[BeamlineField] field attached to " << flagged.size() << " logical volumes; "
           << cleared << " unflagged daughters set to no field" << G4endl;
    return (int)flagged.size();
}

bool BeamlineField::UniformForCeleritas(G4ThreeVector& B, std::vector<const G4LogicalVolume*>& lvs) const
{
    int k = -1;
    for (int i = 0; i < (int)fDefs.size(); ++i)
        if (fDefs[i].type == kConstant) {
            if (k >= 0) G4Exception("BeamlineField", "celer1", FatalException, "more than one CONSTANT field");
            k = i;
        }
    if (k < 0) return false;
    const Def& d = fDefs[k];
    if (d.core > 0) G4Exception("BeamlineField", "celer2", FatalException, "CONSTANT field with a core radius");
    std::set<const G4LogicalVolume*> mine, others;
    Tree(fCells[d.cell].lv, mine);
    for (int c = 0; c < (int)fCells.size(); ++c)
        if (c != d.cell) Tree(fCells[c].lv, others);
    lvs.clear();
    for (const G4LogicalVolume* lv : mine)
        if (fFlagged.count(lv)) {
            if (others.count(lv))
                G4Exception("BeamlineField", "celer3", FatalException,
                            ("solenoid volume also used in another cell: " + lv->GetName()).c_str());
            lvs.push_back(lv);
        }
    B = FieldOf(k, G4ThreeVector()) / tesla;
    return true;
}
