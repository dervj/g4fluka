#!/usr/bin/env python3
"""
analyze_neutron_origin_W50.py
──────────────────────────────
Handoff 4: process-labeled neutron flux Z-profile for tungsten (W50),
follow-up to the 50 MeV-specific interface/FLUKA drift seen in the existing
NeutFlux_Zproj ratio panels (interfacediag/W50/NeutFlux_Zproj_flukaInterface_
W50_<E>MeV.csv). Leading hypothesis: near W's (n,2n) threshold (~8 MeV) and
in evaporation-neutron territory, multi-generation neutron multiplication
compounds over depth if PEANUT's and Bertini's evaporation spectra disagree
even slightly -- diluted at higher energies by direct/cascade flux.

This script does NOT re-derive the existing native/interface/FLUKA ratio
panels (untouched, pulled straight from interfacediag/W50/NeutFlux_Zproj_
flukaInterface_W50_<E>MeV.csv, which already has the 500k-event native +
interface + FLUKA triplet). It only adds the NEW G4-only process-origin
composition, from the MeshSD::WriteByOriginCSV output
(NeutFluxByOrigin_Zproj_G4_W_50cm_<E>MeV.csv) produced by fresh mini
(5000-event) native and interface runs in zprofdiag/W50_native and
zprofdiag/W50_interface -- there is no FLUKA-side equivalent (FLUKA doesn't
expose creator-process info to this codebase), so composition is G4-only,
both builds.

Outputs (under zprofdiag/):
  NeutFluxByOrigin_tidy_W50.csv -- long-form z_cm,incident_neutron_energy_MeV,
      build,process_tag,fraction_of_flux (both builds, all 4 energies)
  plots/NeutOrigin_W50_<E>MeV.png -- 3-panel: flux Z-profile (native/
      interface/FLUKA), G4/FLUKA ratio, and EvaporationLike/InelasticSecondary
      fraction-of-flux vs z (native solid, interface dashed)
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
import plot_comparison as pc  # noqa: E402

INTERFACEDIAG_W50 = os.path.join(G4FLUKA_DIR, "interfacediag", "W50")
NATIVE_ORIGIN_DIR = os.path.join(HERE, "W50_native")
INTERFACE_ORIGIN_DIR = os.path.join(HERE, "W50_interface")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

ENERGIES_MEV = [10, 50, 200, 500]
G4_TAG = "G4_W_50cm"
INTERFACE_COLOR = "tab:purple"
CAT_ORDER = ["PrimaryTransport", "InelasticSecondary", "EvaporationLike", "Other"]
CAT_COLOR = {
    "PrimaryTransport": "tab:blue",
    "InelasticSecondary": "tab:orange",
    "EvaporationLike": "tab:red",
    "Other": "tab:gray",
}


def load_existing_ratio_triplet(E):
    """Existing (untouched) native/interface/FLUKA Z-profile, already
    combined by analyze_interface_hypothesis_W50.py."""
    path = os.path.join(INTERFACEDIAG_W50, f"NeutFlux_Zproj_flukaInterface_W50_{E}MeV.csv")
    zlo, zhi, val_n, val_i, val_f = [], [], [], [], []
    with open(path) as f:
        reader = csv.reader(f)
        header = next(reader)
        for row in reader:
            zlo.append(float(row[0])); zhi.append(float(row[1]))
            val_n.append(float(row[2])); val_i.append(float(row[3])); val_f.append(float(row[4]))
    return (np.array(zlo), np.array(zhi), np.array(val_n), np.array(val_i), np.array(val_f))


def load_by_origin(directory, E):
    """Returns dict[category] -> (z_cm array, fraction_of_flux array),
    plus the raw z_cm array (same for every category, fixed z binning)."""
    path = os.path.join(directory, f"NeutFluxByOrigin_Zproj_{G4_TAG}_{E}MeV.csv")
    zc_by_cat = {c: [] for c in CAT_ORDER}
    frac_by_cat = {c: [] for c in CAT_ORDER}
    with open(path) as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            parts = line.strip().split(",")
            if parts[0] == "z_lo_cm":
                continue
            z_cm = float(parts[2])
            cat = parts[4]
            frac = float(parts[6])
            if cat in zc_by_cat:
                zc_by_cat[cat].append(z_cm)
                frac_by_cat[cat].append(frac)
    return {c: (np.array(zc_by_cat[c]), np.array(frac_by_cat[c])) for c in CAT_ORDER}


def write_tidy_csv(all_rows):
    out_csv = os.path.join(HERE, "NeutFluxByOrigin_tidy_W50.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["z_cm", "incident_neutron_energy_MeV", "build", "process_tag", "fraction_of_flux"])
        w.writerows(all_rows)
    print(f"Saved {out_csv}")


def make_plot(E, ratio_triplet, native_origin, interface_origin):
    zlo, zhi, val_n, val_i, val_f = ratio_triplet
    zmid = 0.5 * (zlo + zhi)
    edges = np.append(zlo, zhi[-1])

    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_n = val_n / val_f
        ratio_i = val_i / val_f

    fig, (ax, axr, axc) = plt.subplots(
        3, 1, figsize=(7, 9), sharex=True,
        gridspec_kw={"height_ratios": [3, 1.4, 2], "hspace": 0.1})

    # Panel 1: existing (untouched) flux Z-profile
    label, native_color, ylabel = pc.USRBIN_LABELS["NeutFlux_Zproj"]
    ax.stairs(val_n, edges, label="G4-native (Bertini/FTFP)", color=native_color, linewidth=1.5)
    ax.stairs(val_i, edges, label="G4+FLUKA-interface (PEANUT)", color=INTERFACE_COLOR, linewidth=1.5)
    ax.stairs(val_f, edges, label="FLUKA (standalone, proThOff)", color="black", linestyle="--", linewidth=1.5)
    ax.set_yscale("log")
    ax.set_ylabel(ylabel)
    ax.set_title(f"Neutron flux Z-profile + process-origin composition\nW 50cm, {E} MeV beam")
    ax.legend(fontsize=8)

    # Panel 2: existing (untouched) ratio panel
    axr.scatter(zmid, ratio_n, color=native_color, marker=".", s=10, zorder=3, label="native/FLUKA")
    axr.scatter(zmid, ratio_i, color=INTERFACE_COLOR, marker=".", s=10, zorder=3, label="interface/FLUKA")
    axr.axhline(1.0, color="black", linewidth=0.8, linestyle=":")
    pc.autoscale_ratio_axis(axr, np.concatenate([ratio_n, ratio_i]))
    axr.set_ylabel("G4 / FLUKA")
    axr.legend(fontsize=7)

    # Panel 3 (NEW): EvaporationLike + InelasticSecondary fraction-of-flux
    # vs z, native (solid) vs interface (dashed) -- G4-only, mini (5000-evt)
    # statistics, so noisier than panels 1-2's full 500k-evt sample.
    for cat in ["EvaporationLike", "InelasticSecondary"]:
        zc_n, fr_n = native_origin[cat]
        zc_i, fr_i = interface_origin[cat]
        axc.plot(zc_n, fr_n, color=CAT_COLOR[cat], linestyle="-", linewidth=1.3,
                  label=f"{cat} (native)")
        axc.plot(zc_i, fr_i, color=CAT_COLOR[cat], linestyle="--", linewidth=1.3,
                  label=f"{cat} (interface)")
    axc.set_ylim(0, 1.0)
    axc.set_ylabel("fraction of flux\n(per z-bin)")
    axc.set_xlabel("z [cm]  (slab entrance = -50, exit = 0)")
    axc.legend(fontsize=6.5, ncol=2)
    axc.text(0.02, 0.95, "G4-only, 5000-evt stats (noisier than panels above)",
              transform=axc.transAxes, fontsize=6.5, va="top", style="italic", color="dimgray")

    fig.tight_layout()
    out_png = os.path.join(PLOTS_DIR, f"NeutOrigin_W50_{E}MeV.png")
    fig.savefig(out_png, dpi=130)
    plt.close(fig)
    print(f"Saved {out_png}")


def main():
    all_rows = []
    evap_exit_by_E = {}
    ratio_exit_by_E = {}

    for E in ENERGIES_MEV:
        ratio_triplet = load_existing_ratio_triplet(E)
        native_origin = load_by_origin(NATIVE_ORIGIN_DIR, E)
        interface_origin = load_by_origin(INTERFACE_ORIGIN_DIR, E)

        for build, origin in (("native", native_origin), ("interface", interface_origin)):
            for cat in CAT_ORDER:
                zc, fr = origin[cat]
                for z, f in zip(zc, fr):
                    all_rows.append([f"{z:.4f}", E, build, cat, f"{f:.6e}"])

        make_plot(E, ratio_triplet, native_origin, interface_origin)

        # Quick read: evaporation fraction at the last (exit-most) z-bin,
        # and native/interface divergence at exit, per energy.
        zc_n, fr_n = native_origin["EvaporationLike"]
        zc_i, fr_i = interface_origin["EvaporationLike"]
        evap_exit_by_E[E] = (fr_n[-1], fr_i[-1])
        zlo, zhi, val_n, val_i, val_f = ratio_triplet
        ratio_exit_by_E[E] = (val_n[-1] / val_f[-1] if val_f[-1] else float("nan"),
                                val_i[-1] / val_f[-1] if val_f[-1] else float("nan"))

    write_tidy_csv(all_rows)

    print("\n=== EvaporationLike fraction at slab exit (z~0), native vs interface ===")
    print(f"{'E [MeV]':>7}  {'native':>8}  {'interface':>10}  {'|native-interface|':>18}")
    for E in ENERGIES_MEV:
        fn, fi = evap_exit_by_E[E]
        print(f"{E:>7}  {fn:>8.1%}  {fi:>10.1%}  {abs(fn - fi):>17.1%}")

    print("\n=== native/FLUKA, interface/FLUKA at slab exit (existing ratio panel) ===")
    print(f"{'E [MeV]':>7}  {'native/FLUKA':>13}  {'interface/FLUKA':>16}")
    for E in ENERGIES_MEV:
        rn, ri = ratio_exit_by_E[E]
        print(f"{E:>7}  {rn:>13.3f}  {ri:>16.3f}")


if __name__ == "__main__":
    main()
