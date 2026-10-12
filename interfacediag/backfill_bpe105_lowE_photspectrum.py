#!/usr/bin/env python3
"""
backfill_bpe105_lowE_photspectrum.py
──────────────────────────────────────
One-off backfill: produces PhotSpectrum_flukaInterface_BPE105_{0.1,1,10}MeV.csv
in the same 5-column schema as the existing 50/200/500 MeV files (written by
interfacediag/analyze_interface_hypothesis.py), so that
interfacediag/analyze_photon_energy_integral.py picks them up with no code
changes. Native-G4 + FLUKA only -- NO interface (G4+PEANUT) curve, since:
  (a) it isn't needed for the photon-energy-integral comparison, and
  (b) no interface (build_fluka/) run was done at these energies -- native
      only (procdiag/run_procdiag_BPE_lowE.sh, build/g4fluka, current
      post-cosTheta-fix code, 500k events/energy, 2026-08-12).
The G4interface column is written as NaN throughout, clearly marking it as
unavailable rather than silently duplicating native or leaving a wrong
number.

Sources:
  native  procdiag/BPE105/BdxPhot_FlukaBPE_10.5cm_<E>MeV.csv   (just produced)
  FLUKA   imports/BdxPhot_FLUKA_BPE_10p5cm_<E>MeV_proThOff_tab.lis, or
          imports/BdxPhot_FLUKA_BPE_10p5cm_<E>MeV_protThresTest_tab.lis at
          0.1 MeV specifically (no _proThOff export exists there; confirmed
          equivalent variant, see generate_all_plots.py::g4_tag_to_fluka_tag)
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
sys.path.insert(0, G4FLUKA_DIR)
import plot_comparison as pc  # noqa: E402

PROCDIAG_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "BPE105")
IMPORTS_DIR = os.path.join(G4FLUKA_DIR, "imports")
OUT_DIR = os.path.join(HERE, "BPE105")

ENERGIES_MEV = [0.1, 1, 10]


def fluka_path_for(energy):
    energy_p = str(energy).replace(".", "p")
    for variant in ["proThOff", "protThresTest"]:
        p = os.path.join(IMPORTS_DIR, f"BdxPhot_FLUKA_BPE_10p5cm_{energy_p}MeV_{variant}_tab.lis")
        if os.path.exists(p):
            return p, variant
    raise FileNotFoundError(f"No FLUKA BdxPhot import found for BPE105 {energy} MeV")


def main():
    for E in ENERGIES_MEV:
        native_path = os.path.join(PROCDIAG_DIR, f"BdxPhot_FlukaBPE_10.5cm_{E}MeV.csv")
        fluka_path, variant = fluka_path_for(E)

        elo_n, ehi_n, val_n = pc.load_csv(native_path)
        elo_f, ehi_f, val_f, _fl_err_pct = pc.load_fluka_lis_with_err(fluka_path)

        assert np.allclose(elo_n, elo_f, rtol=2e-3), \
            f"BPE105 {E} MeV: native/FLUKA bin edges do not match ({native_path} vs {fluka_path})"

        out_path = os.path.join(OUT_DIR, f"PhotSpectrum_flukaInterface_BPE105_{E}MeV.csv")
        with open(out_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Elow_GeV", "Ehigh_GeV",
                        "G4native_dPhi_dE_per_primary_per_cm2_per_GeV",
                        "G4interface_dPhi_dE_per_primary_per_cm2_per_GeV",
                        "FLUKA_dPhi_dE_per_primary_per_cm2_per_GeV"])
            for lo, hi, vn, vf in zip(elo_n, ehi_n, val_n, val_f):
                w.writerow([f"{lo:.6e}", f"{hi:.6e}", f"{vn:.6e}", "nan", f"{vf:.6e}"])
        print(f"Wrote {out_path}  (FLUKA variant: {variant}, interface: NaN -- not run)")


if __name__ == "__main__":
    main()
