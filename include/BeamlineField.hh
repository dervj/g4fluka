#pragma once
// BeamlineField -- the MuColl lattice v0.8 magnetic fields (FLUKA BIB input,
// LineBuilder / D. Calzolari) for the Geant4 model built from the repaired
// GDML (g4_neutrinocomparison/lattice_fix). See make_field_table.py and
// g4fluka/phase0/CELERITAS_BIB_LOG.md (Q18).
//
// Fields (from field_table.txt): CONSTANT (B = K u), DIPOLE (B = (0, K, 0) T)
// and QUADRUPOLE (B = (K y, K x, 0) T with x, y in cm, K in T/cm), each in its
// own frame given by a 3x4 global->field matrix in mm, zero outside the core
// radius (if > 0), and applied only inside its target region: a lattice cell
// of the GDML (aux FlukaLatticeCell). As in FLUKA, only regions flagged in
// ASSIGNMA (REGION lines; GDML aux FlukaRegion) carry a field: Setup()
// attaches the field to those logical volumes and an empty field manager to
// every other volume that would otherwise inherit it.
//
// The prototype volumes are shared between cells, so the field cannot be
// attached per cell: GetFieldValue() finds the cell containing the point
// (bounding box, then G4VSolid::Inside in the cell frame) and evaluates that
// cell's field.
#include "G4AffineTransform.hh"
#include "G4MagneticField.hh"
#include "G4ThreeVector.hh"

#include <set>
#include <string>
#include <vector>

class G4GDMLParser;
class G4VSolid;
class G4LogicalVolume;

class BeamlineField final : public G4MagneticField
{
public:
    enum Type { kConstant, kDipole, kQuadrupole };
    struct Def {
        std::string name, target;
        Type type;
        double K;               // T (dipole, constant scale) or T/cm (quad)
        double core;            // mm, 0 = whole region
        G4ThreeVector u;        // constant-field direction
        double R[3][3], t[3];   // global -> field, mm
        int cell = -1;
    };
    struct Cell {
        std::string name;
        const G4VSolid* solid = nullptr;
        const G4LogicalVolume* lv = nullptr;  // cell volume (its daughters are the cell's regions)
        G4AffineTransform toLocal;  // global -> cell frame
        G4ThreeVector lo, hi;       // global AABB (prefilter)
    };

    // Reads field_table.txt; cells are found in the GDML by aux FlukaLatticeCell.
    BeamlineField(const std::string& table, const G4GDMLParser& gdml);

    void GetFieldValue(const G4double point[4], G4double* B) const override;

    // Attach to the flagged volumes; returns the number of volumes with field.
    int Setup(const G4GDMLParser& gdml, double deltaChord, double deltaIntersection, double minStep);

    const std::vector<Def>& Defs() const { return fDefs; }
    const std::vector<Cell>& Cells() const { return fCells; }
    // Field in the frame of definition i at a global point (no cell test).
    G4ThreeVector FieldOf(int i, const G4ThreeVector& x) const;

    // Celeritas (CelerBeamline.hh): the single CONSTANT field (the solenoid) as
    // a uniform field B (global frame) over the field-flagged volumes inside
    // its cell; fatal if one of those volumes is also used in another cell.
    // false if the table has no CONSTANT field. Call after Setup().
    bool UniformForCeleritas(G4ThreeVector& B, std::vector<const G4LogicalVolume*>& lvs) const;

    // G4FLUKA_BEAMLINE_MAGNET_FIELDFREE_MEV="e-,e+" (diagnostic, CELERITAS_BIB_LOG.md
    // Q30+): zero quad/dipole field for e- / e+ below these kinetic energies,
    // i.e. what Celeritas does with the tracks it receives (it cannot represent
    // those fields). The CONSTANT solenoid is kept. Set per step from the
    // track (G4FieldManager::ConfigureForTrack). Off when unset.
    static long SuppressedCalls() { return fSuppressedCalls; }

private:
    std::vector<Def> fDefs;
    std::vector<Cell> fCells;
    std::set<std::string> fFieldRegions;
    std::set<const G4LogicalVolume*> fFlagged;

public:
    static bool fSuppressMagnets;  // current step: magnet fields off (ConfigureForTrack)
    static long fSuppressedCalls;
};
