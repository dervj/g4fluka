#!/usr/bin/env python3
"""
analyze_photon_energy_integral.py
──────────────────────────────────
Total integrated photon energy escaping the slab (SLAB->DSTRM boundary),
G4-native vs. standalone FLUKA, BPE105 vs. W50, as a function of incident
neutron energy. This is the energy-integral of the existing per-incident-
energy photon spectra -- a new reduced number per (material, code, energy),
not a new measurement. Read-only aggregation: no new G4 or FLUKA runs.

Source data (pre-existing, unmodified):
  interfacediag/<material>/PhotSpectrum_flukaInterface_<material>_<E>MeV.csv
Columns: Elow_GeV, Ehigh_GeV,
         G4native_dPhi_dE_per_primary_per_cm2_per_GeV,
         G4interface_dPhi_dE_per_primary_per_cm2_per_GeV,
         FLUKA_dPhi_dE_per_primary_per_cm2_per_GeV
(written by SteppingAction.cc::Save / the FLUKA tab.lis import -- see
plot_comparison.py::load_csv and README.md #5). Only *native* (G4native_*)
and *FLUKA* (FLUKA_*) columns are used here; *interface* (G4+PEANUT hybrid,
G4interface_*) is skipped -- the ask is G4 vs. standalone FLUKA, not the
hybrid.

Units / normalization (confirmed against SteppingAction.cc:352-367 and
plot_comparison.py:193 BDX_AREA_CM2, not assumed from the header alone):
  - Each row is a DIFFERENTIAL value, dPhi/dE, not a bin-integral -- must be
    multiplied by the bin width to get a per-bin fluence.
  - Bins are log-spaced (100 bins, fixed 0.1-500 MeV range for every
    incident-energy tag; geometric bin ratio ~1.0889, verified numerically).
  - The per-cm^2 term is NOT already divided out -- these are FLUKA USRBDX
    Phi1-convention fluences (per primary, per cm^2, per GeV), still
    carrying the scoring-boundary area term. Must multiply by
    AREA_CM2 = 40000 (200x200 cm^2, README.md #5 / SteppingAction.cc:361)
    to get an area-integrated (whole-boundary) quantity.

Integral computed per (material, code, energy):
    total_photon_energy_out_MeV = 1000 * AREA_CM2 *
        sum_i [ sqrt(Elow_i * Ehigh_i) * dPhi/dE_i * (Ehigh_i - Elow_i) ]
  (energy in GeV internally, converted to MeV at the end; bin-center taken
  as the geometric mean, matching plot_comparison.py's own convention,
  e.g. plot_comparison.py:108 `emid = np.sqrt(elow * ehigh)`).
Result: total photon energy escaping the SLAB->DSTRM boundary, in MeV,
per primary incident neutron (whole-boundary, not per cm^2).

Energy coverage actually on disk (checked here, not assumed -- see
inline note below on a stale prior belief that BPE105 had 6 points):
  BPE105: 50, 200, 500 MeV        (native G4 run was never done at
                                    0.1/1/10 MeV -- see
                                    analyze_interface_hypothesis.py's own
                                    ENERGIES_MEV = [50, 200, 500])
  W50:    10, 50, 200, 500 MeV

Outputs (this directory):
  photon_energy_integral_comparison.csv
  plots/photon_energy_integral_comparison.png
"""
import csv
import glob
import os
import re

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

AREA_CM2 = 40000.  # FLUKA USRBDX Phi1 boundary area, 200x200 cm^2
                   # (README.md #5, SteppingAction.cc:361, plot_comparison.py BDX_AREA_CM2)

MATERIALS = ["BPE105", "W50"]

CODE_COLUMNS = [
    ("native", "G4native_dPhi_dE_per_primary_per_cm2_per_GeV"),
    ("FLUKA",  "FLUKA_dPhi_dE_per_primary_per_cm2_per_GeV"),
]
# G4interface_dPhi_dE_per_primary_per_cm2_per_GeV deliberately skipped --
# hybrid G4+PEANUT curve, not part of this ask.

NORMALIZATION = "MeV per primary incident neutron (area-integrated over the 40000 cm^2 SLAB->DSTRM boundary)"


def find_spectrum_files(material):
    """Return {energy_MeV: path} for PhotSpectrum_flukaInterface files that
    actually exist on disk for this material -- discovered by globbing, not
    assumed from a hardcoded energy list."""
    pattern = os.path.join(HERE, material, f"PhotSpectrum_flukaInterface_{material}_*MeV.csv")
    out = {}
    for path in sorted(glob.glob(pattern)):
        m = re.search(r"_([0-9.]+)MeV\.csv$", os.path.basename(path))
        if not m:
            continue
        energy = float(m.group(1))
        energy = int(energy) if energy == int(energy) else energy
        out[energy] = path
    return out


def integrate_energy(elo, ehi, dphi_de):
    """sum_i [ sqrt(elo_i*ehi_i) * dphi_de_i * (ehi_i - elo_i) ], GeV/primary/cm^2."""
    emid = np.sqrt(elo * ehi)
    return float(np.sum(emid * dphi_de * (ehi - elo)))


def load_spectrum(path):
    elo, ehi = [], []
    cols = {name: [] for name, _ in CODE_COLUMNS}
    with open(path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            elo.append(float(row["Elow_GeV"]))
            ehi.append(float(row["Ehigh_GeV"]))
            for name, colkey in CODE_COLUMNS:
                cols[name].append(float(row[colkey]))
    elo = np.array(elo)
    ehi = np.array(ehi)
    return elo, ehi, {name: np.array(v) for name, v in cols.items()}


def main():
    rows = []
    missing = []
    per_material_code = {}  # (material, code) -> [(E, total_MeV)]

    for material in MATERIALS:
        files = find_spectrum_files(material)
        if not files:
            missing.append(f"{material}: no PhotSpectrum_flukaInterface_{material}_*MeV.csv found at all")
            continue
        for energy in sorted(files):
            path = files[energy]
            elo, ehi, cols = load_spectrum(path)
            for code, _ in CODE_COLUMNS:
                dphi_de = cols[code]
                integral_gev_per_cm2 = integrate_energy(elo, ehi, dphi_de)
                total_mev = 1000. * AREA_CM2 * integral_gev_per_cm2
                rows.append({
                    "material": material,
                    "code": code,
                    "incident_neutron_energy_MeV": energy,
                    "total_photon_energy_out_MeV": total_mev,
                    "normalization": NORMALIZATION,
                    "source_file": os.path.relpath(path, HERE),
                })
                per_material_code.setdefault((material, code), []).append((energy, total_mev))

    # Report which (material, energy) combos exist for one code but not
    # the other -- shouldn't happen given both columns live in the same
    # file, but check anyway since it's cheap and this is the explicit
    # gap-reporting task.
    out_csv = os.path.join(HERE, "photon_energy_integral_comparison.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["material", "code", "incident_neutron_energy_MeV",
                                           "total_photon_energy_out_MeV", "normalization", "source_file"])
        w.writeheader()
        for row in sorted(rows, key=lambda r: (r["material"], r["code"], r["incident_neutron_energy_MeV"])):
            w.writerow(row)
    print(f"Wrote {out_csv} ({len(rows)} rows)")

    # Gap reporting: energy points known to be expected but absent (per the
    # task's own background) -- BPE105 native/FLUKA at 0.1/1/10 MeV.
    bpe_energies = sorted({E for (m, c), pts in per_material_code.items() if m == "BPE105" for E, _ in pts})
    w50_energies = sorted({E for (m, c), pts in per_material_code.items() if m == "W50" for E, _ in pts})
    print(f"BPE105 energies present: {bpe_energies}")
    print(f"W50 energies present:    {w50_energies}")
    expected_bpe = [0.1, 1, 10, 50, 200, 500]
    gap = [e for e in expected_bpe if e not in bpe_energies]
    if gap:
        missing.append(
            f"BPE105: PhotSpectrum_flukaInterface_BPE105_*MeV.csv missing at {gap} MeV -- "
            f"native G4 (procdiag/BPE105) was only ever run at {bpe_energies} MeV "
            f"(see interfacediag/analyze_interface_hypothesis.py ENERGIES_MEV); standalone "
            f"FLUKA tab.lis imports do exist at {gap} MeV (imports/BdxPhot_FLUKA_BPE_*) but "
            f"were never merged into a *Spectrum_flukaInterface_* file without a matching "
            f"native run, so they're not used here."
        )
    expected_w50 = [0.1, 1, 10, 50, 200, 500]
    gap_w = [e for e in expected_w50 if e not in w50_energies]
    if gap_w:
        missing.append(
            f"W50: PhotSpectrum_flukaInterface_W50_*MeV.csv missing at {gap_w} MeV -- "
            f"consistent with W50 native-G4 run being paused before 0.1/1 MeV points "
            f"(see memory / W50_PROTON_UNDERSHOOT_500MEV.md); standalone FLUKA tab.lis "
            f"imports do exist at {gap_w} MeV (imports/BdxPhot_FLUKA_W_50cm_*) but have no "
            f"native-G4 counterpart to pair with."
        )

    if missing:
        print("\nGaps (reported, not filled):")
        for m in missing:
            print(f"  - {m}")

    # Plot: two panels, one per material, G4-native vs FLUKA overlaid.
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=False)
    colors = {"native": "tab:blue", "FLUKA": "black"}
    markers = {"native": "o", "FLUKA": "s"}
    for ax, material in zip(axes, MATERIALS):
        for code in ["native", "FLUKA"]:
            pts = sorted(per_material_code.get((material, code), []))
            if not pts:
                continue
            E = [p[0] for p in pts]
            V = [p[1] for p in pts]
            label = "G4 (native, Bertini)" if code == "native" else "FLUKA (standalone, PEANUT)"
            ax.plot(E, V, marker=markers[code], color=colors[code], label=label, linewidth=1.5)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Incident neutron energy [MeV]")
        ax.set_ylabel("Total photon energy out [MeV/primary]")
        title = "BPE105 (10.5 cm borated poly)" if material == "BPE105" else "W50 (50 cm tungsten)"
        ax.set_title(title)
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=9)
    fig.suptitle("Total integrated photon energy escaping the slab (SLAB→DSTRM), G4-native vs. standalone FLUKA")
    fig.tight_layout()
    out_png = os.path.join(PLOTS_DIR, "photon_energy_integral_comparison.png")
    fig.savefig(out_png, dpi=150)
    print(f"Wrote {out_png}")


if __name__ == "__main__":
    main()
