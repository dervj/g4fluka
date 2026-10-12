#!/usr/bin/env python3
"""
analyze_library_confound_W50.py
────────────────────────────────
ENDF-vs-JEFF library-confound check for the tungsten (W50) capture-gamma
photon-spectrum investigation.

Task 1 (confirm the production library, cheap, no simulation) found:

  - FLUKA's production install (`fluka4-5.2/data/neutron/`) has only
    JEFF-3.3 installed. The canonical `.inp` template shared by both the
    BPE and W50 standalone-FLUKA reference runs uses `DEFAULTS PRECISIO`,
    which -- per the FLUKA manual's LOW-PWXS card (Note 1) -- enables the
    pointwise low-energy neutron treatment *for all materials by default*,
    not only ones with an explicit LOW-PWXS card. The SDUM (database)
    default is JEFF-3.3. So tungsten's neutron capture in every existing
    W50 FLUKA reference run is JEFF-3.3 pointwise, same as BPE's explicit
    HYDROGEN card, even though no LOW-PWXS TUNGSTEN card exists.

  - The Geant4 install g4fluka actually links against (muoncollider CVMFS
    Geant4 11.2.0, G4NDL 4.7) is *also* JEFF-3.3-derived for neutron
    capture/elastic/inelastic cross sections and final states -- confirmed
    directly from G4NDL's own README chain (G4NDL4.7 inherits these
    unchanged from G4NDL4.6, whose own README states "neutron cross
    sections and final states have been obtained from JEFF-3.3"; tungsten's
    capture final states live in Capture/FSMF6/74_*_Tungsten.z, not among
    the small set of channels G4NDL4.6 kept from the older, ENDF/B-VII.1-
    based G4NDL4.5). This directly contradicts the premise carried over
    from the earlier, separate BPE library-scan investigation (which used
    a different FLUKA/G4 setup) that assumed G4NDL was ENDF-based.

  => G4 and FLUKA are *already* running the same nuclear-data evaluation
     (JEFF-3.3) for tungsten neutron capture in this investigation. There
     is no ENDF-vs-JEFF library confound to remove here, so the FLUKA-ENDF
     rerun (Task 2) was not performed -- see W50/library_confound_check.csv
     and the writeup for the full reasoning and the recommended next step.

This script computes, from the *existing* G4-native / G4-interface /
FLUKA-JEFF W50 photon data (no new simulation), the full-spectrum and
3-6 MeV hard-tail-band integrated ratios, and writes:

  interfacediag/W50/library_confound_check.csv
  interfacediag/plots/PhotSpectrum_library_confound_W50.png
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
sys.path.insert(0, G4FLUKA_DIR)
sys.path.insert(0, HERE)
import plot_comparison as pc               # noqa: E402
import analyze_interface_hypothesis_W50 as aihw  # noqa: E402  (reuses load_triplet, N overrides)

INTERFACEDIAG_DIR = os.path.join(HERE, "W50")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

ENERGIES_MEV = [10, 50, 200, 500]
BAND_LO_GEV = 0.003   # 3 MeV
BAND_HI_GEV = 0.006   # 6 MeV

# Known, previously-published full-spectrum BdxPhot ratios (W50_HANDOFF_SUMMARY.md)
# -- used as a cross-check that this script's integral() reproduces the
# already-reported numbers before trusting the new 3-6 MeV band figures.
KNOWN_NATIVE_OVER_FLUKA = {10: 0.828, 50: 1.122, 200: 0.946, 500: 0.963}


def band_integral(elo, ehi, val, lo=BAND_LO_GEV, hi=BAND_HI_GEV):
    """Integrate a differential (dPhi/dE) spectrum over [lo, hi] GeV,
    handling bins that straddle the band edges by weighting with the
    overlap fraction (bin widths are ~log-spaced and don't line up exactly
    with 3/6 MeV)."""
    overlap_lo = np.maximum(elo, lo)
    overlap_hi = np.minimum(ehi, hi)
    overlap = np.clip(overlap_hi - overlap_lo, 0, None)
    return float(np.sum(val * overlap))


def full_integral(elo, ehi, val):
    return float(np.sum(val * (ehi - elo)))


def main():
    rows = []
    plot_data = {}

    for E in ENERGIES_MEV:
        native, interface, fluka = aihw.load_triplet("BdxPhot", E)
        elo, ehi, val_n, err_n = native
        val_i, err_i = interface
        val_f, err_f, fl_err_pct = fluka

        full_n = full_integral(elo, ehi, val_n)
        full_i = full_integral(elo, ehi, val_i)
        full_f = full_integral(elo, ehi, val_f)

        band_n = band_integral(elo, ehi, val_n)
        band_i = band_integral(elo, ehi, val_i)
        band_f = band_integral(elo, ehi, val_f)

        ratio_full = full_n / full_f if full_f else float("nan")
        ratio_band = band_n / band_f if band_f else float("nan")
        ratio_band_interface = band_i / band_f if band_f else float("nan")

        known = KNOWN_NATIVE_OVER_FLUKA.get(E)
        cross_check_pct = 100.0 * (ratio_full - known) / known if known else float("nan")

        rows.append({
            "energy_MeV": E,
            "fluka_library": "JEFF-3.3",
            "g4ndl_library": "JEFF-3.3 (G4NDL 4.7, inherited from 4.6)",
            "library_confound": "none (both JEFF-3.3)",
            "g4native_over_flukaJEFF_full_spectrum": ratio_full,
            "g4native_over_flukaJEFF_full_spectrum_crosscheck_vs_handoff_pct": cross_check_pct,
            "g4native_3to6MeV_band_integral_per_primary_per_cm2": band_n,
            "g4interface_3to6MeV_band_integral_per_primary_per_cm2": band_i,
            "flukaJEFF_3to6MeV_band_integral_per_primary_per_cm2": band_f,
            "flukaENDF_3to6MeV_band_integral_per_primary_per_cm2": "not_run",
            "g4native_over_flukaJEFF_3to6MeV_band": ratio_band,
            "g4interface_over_flukaJEFF_3to6MeV_band": ratio_band_interface,
            "g4native_over_flukaENDF_full_spectrum": "not_run",
            "g4native_over_flukaENDF_3to6MeV_band": "not_run",
            "notes": ("FLUKA-ENDF rerun skipped: G4NDL and FLUKA already both JEFF-3.3 "
                      "in this investigation's actual installs, so no G4/FLUKA library "
                      "confound exists to remove (see script docstring / writeup). "
                      f"Full-spectrum ratio cross-check vs. W50_HANDOFF_SUMMARY.md: "
                      f"{ratio_full:.3f} vs. published {known:.3f} "
                      f"({cross_check_pct:+.2f}%)."),
        })

        plot_data[E] = dict(elo=elo, ehi=ehi, val_n=val_n, err_n=err_n,
                             val_i=val_i, err_i=err_i, val_f=val_f, err_f=err_f,
                             fl_err_pct=fl_err_pct)

    out_csv = os.path.join(INTERFACEDIAG_DIR, "library_confound_check.csv")
    fieldnames = list(rows[0].keys())
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6e}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"Saved {out_csv}")

    print(f"\n{'E [MeV]':>7}  {'full ratio':>10}  {'vs. known':>9}  "
          f"{'band N':>12}  {'band F(JEFF)':>13}  {'band ratio':>10}")
    for r in rows:
        print(f"{r['energy_MeV']:>7}  {r['g4native_over_flukaJEFF_full_spectrum']:>10.3f}  "
              f"{r['g4native_over_flukaJEFF_full_spectrum_crosscheck_vs_handoff_pct']:>+8.2f}%  "
              f"{r['g4native_3to6MeV_band_integral_per_primary_per_cm2']:>12.4e}  "
              f"{r['flukaJEFF_3to6MeV_band_integral_per_primary_per_cm2']:>13.4e}  "
              f"{r['g4native_over_flukaJEFF_3to6MeV_band']:>10.3f}")

    make_overlay_plot(plot_data)


def make_overlay_plot(plot_data):
    """2x2 grid, one panel per energy: G4-native / G4-interface / FLUKA-JEFF
    photon spectra overlaid with the 3-6 MeV hard-tail band shaded, so the
    locus of the mismatch is visible directly. No FLUKA-ENDF curve --
    annotated explanation instead of a 4th curve, since Task 2 was skipped
    (see script docstring)."""
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.5), sharex=False)
    label, native_color = pc.PARTICLE_LABELS["BdxPhot"]
    interface_color = "tab:purple"

    for ax, E in zip(axes.flat, ENERGIES_MEV):
        d = plot_data[E]
        elo, ehi = d["elo"], d["ehi"]
        emid = np.sqrt(elo * ehi)

        pc.plot_spectrum(ax, elo, ehi, d["val_n"], "G4-native (Bertini/FTFP)", native_color, "-")
        pc.plot_spectrum(ax, elo, ehi, d["val_i"], "G4+FLUKA-interface (PEANUT)", interface_color, "-")
        pc.plot_spectrum(ax, elo, ehi, d["val_f"], "FLUKA (standalone, JEFF-3.3)", "black", "--")
        ax.errorbar(emid, d["val_n"], yerr=d["err_n"], fmt="none",
                    ecolor=native_color, elinewidth=1, capsize=1.5, alpha=0.5)
        ax.errorbar(emid, d["val_i"], yerr=d["err_i"], fmt="none",
                    ecolor=interface_color, elinewidth=1, capsize=1.5, alpha=0.5)
        ax.errorbar(emid, d["val_f"], yerr=d["err_f"], fmt="none",
                    ecolor="black", elinewidth=1, capsize=1.5, alpha=0.5)

        ax.axvspan(BAND_LO_GEV, BAND_HI_GEV, color="tab:orange", alpha=0.12,
                   label="3-6 MeV hard-tail band" if E == ENERGIES_MEV[0] else None)

        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(bottom=1e-12)
        ax.set_title(f"{E} MeV beam")
        ax.set_xlabel("Photon energy [GeV]")
        ax.set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
        ax.legend(fontsize=6.5, loc="lower left")

    fig.suptitle("W50 photon spectrum: library-confound check\n"
                  "FLUKA and G4NDL are both JEFF-3.3 here — no ENDF/JEFF mismatch to test "
                  "(see library_confound_check.csv); FLUKA-ENDF curve not run",
                  fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out_png = os.path.join(PLOTS_DIR, "PhotSpectrum_library_confound_W50.png")
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
