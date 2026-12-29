#pragma once
// BeamlineCuts -- per-region transport thresholds for gamma / e- / e+ in
// beamline mode, the Geant4 twin of FLUKA's per-region EMFCUT (BeamlineMode.hh).
// Run-time file G4FLUKA_BEAMLINE_CUTS=<file>; unset = no region thresholds (the
// global ones only: /process/em/lowestElectronEnergy for e+-, G4FLUKA_GAMMACUT_KEV
// for photons).
//
// File: one rule per line, '#' starts a comment; later rules override earlier ones.
//   <selector>  <gamma>  <e->  <e+>
//   selector  *                 every volume
//             region:<glob>     GDML aux FlukaRegion   (e.g. region:IP100, region:BEAM_*)
//             material:<glob>   GDML aux FlukaMaterial, else the Geant4 material name
//             volume:<glob>     logical-volume name
//   value     kinetic energy in keV; "-" = no threshold; "kill" = kill every
//             track of that particle in the volume
// A track below the threshold of the volume it starts in is stopped before its
// first step (FLUKA discards it at production), and one that falls below the
// threshold of the volume it is in after a step is stopped there (e-, gamma
// killed; e+ stopped alive, so it annihilates at rest). Inside Celeritas the same table is applied at the
// start of each step (CelerBlackHole.hh; e+ killed without annihilation photons).
// A threshold below the global one has no effect in Geant4 (warned): the driver
// (beamline/framework/run_bib.sh) sets the global thresholds to the table minimum.
// Production thresholds stay global (/cuts/setLowEdge).
#include <string>
#include <utility>
#include <vector>

class G4GDMLParser;
class G4LogicalVolume;
class G4Track;

namespace BeamlineCuts
{
struct Cut {
    double g = 0., em = 0., ep = 0.;  // Geant4 energy units; 0 = none, +inf = kill
};
// Reads G4FLUKA_BEAMLINE_CUTS (no-op when unset) and assigns the thresholds to
// the logical volumes read by gdml. Called once, after the GDML is read.
void Configure(const G4GDMLParser& gdml);
bool Active();
// At track start or after a step: stop the track if it is below the threshold of lv. True if stopped.
bool Apply(G4Track* t, const G4LogicalVolume* lv);
// Every volume with at least one threshold (for Celeritas), sorted by name.
std::vector<std::pair<const G4LogicalVolume*, Cut>> Table();
void Report();
}  // namespace BeamlineCuts
