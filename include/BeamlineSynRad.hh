#pragma once
// BeamlineSynRad -- synchrotron radiation for the beamline mode, matched to
// FLUKA's SYRASTEP as used by the BIB production input
// (lattice_v_0p8_EU_BIB_.inp: SYRASTEP 1E-4, all vacuum regions;
// CELERITAS_BIB_LOG.md Q25). Opt-in, run-time settings (environment):
//   G4FLUKA_BEAMLINE_SYNRAD=1        add SR to e- and e+ (off by default)
//   G4FLUKA_BEAMLINE_SYNRAD_KEV=100  photon emission threshold [keV]
//                                    (SYRASTEP WHAT(1); default 100 keV)
// FLUKA-matching rules (SYRASTEP manual, notes 1, 3, 4):
//  - emission only in vacuum (material density < 1e-10 g/cm3, i.e. G4_Galactic)
//    and only where the volume has a magnetic field;
//  - a particle radiates only if its critical energy exceeds 1/10 of the
//    threshold;
//  - photons below the threshold are not emitted and cost the particle no
//    energy (FLUKA does not account for sub-threshold emission).
// Photon energy spectrum and angle: G4SynchrotronRadiation (GetRandomEnergySR,
// G4DipBustGenerator), mean free path from G4SynchrotronRadiation.
class G4VPhysicsConstructor;

namespace BeamlineSynRad
{
// nullptr unless G4FLUKA_BEAMLINE_SYNRAD=1
G4VPhysicsConstructor* MakeIfEnabled();
// SR photon bookkeeping for the current event (photons actually emitted)
void ResetEvent();
long EventPhotons();
double EventEnergy();  // MeV
}  // namespace BeamlineSynRad
