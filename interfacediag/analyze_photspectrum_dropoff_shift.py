#!/usr/bin/env python3
"""
analyze_photspectrum_dropoff_shift.py
────────────────────────────────────────
Follow-up to BPE105_PHOTSPECTRUM_10MEV_KINK.md: that writeup established the
~1e-2 GeV kink is real physics shared by all three curves, but didn't explain
why FLUKA-standalone's drop-off sits at a visibly LOWER energy than either G4
curve (native or interface). This isolates that.

Method: FLUKA-standalone already has a known, well-converged baseline offset
vs. each G4 curve in the bulk 0.5-4 MeV band (median ratio there). If the
drop-off-location difference were ENTIRELY that same constant multiplicative
offset acting on an otherwise-identical power-law decline, then rescaling
FLUKA up by that offset should make the drop-off line up with each G4 curve.
Tests this quantitatively (predicted vs. observed energy-crossing shift, from
the local log-log slope) and visually (FLUKA x offset overlaid on each G4
curve).

Result: native's shift is fully explained by its baseline 9.4x offset (predicted
1.89x energy-shift vs. observed 1.86x). Interface's shift (1.68x observed) is
NOT explained by its much smaller baseline 1.3x offset (predicted only 1.08x)
-- a genuine localized excess specific to the interface curve in the
0.01-0.02 GeV photon-energy band, on top of its usual close agreement with
FLUKA. This lines up with the still-open "unexplained-real-gap" residual from
photon_residual_accounting.csv (16-36% interface/FLUKA overshoot, previously
not attributable to the sub-20-MeV-neutron-KE fallback share alone).

Read-only. No new runs.
"""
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

CSV_PATH = os.path.join(HERE, "BPE105", "PhotSpectrum_flukaInterface_BPE105_200MeV.csv")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)


def crossing_energy(emid, vals, target):
    m = vals > 0
    e, v = emid[m], vals[m]
    order = np.argsort(e)
    e, v = e[order], v[order]
    logv = np.log10(v)
    for i in range(len(e) - 1):
        if logv[i] >= np.log10(target) > logv[i + 1]:
            frac = (logv[i] - np.log10(target)) / (logv[i] - logv[i + 1])
            return e[i] * (e[i + 1] / e[i]) ** frac
    return float("nan")


def main():
    data = np.genfromtxt(CSV_PATH, delimiter=",", skip_header=1)
    elo, ehi, native, interface, fluka = data.T
    emid = np.sqrt(elo * ehi)

    ref = (emid > 0.0005) & (emid < 0.004)
    C_native = float(np.median(native[ref] / fluka[ref]))
    C_interface = float(np.median(interface[ref] / fluka[ref]))

    sl = (emid > 0.006) & (emid < 0.0096)
    n_slope = -np.polyfit(np.log10(emid[sl]), np.log10(fluka[sl]), 1)[0]

    target = 1e-7
    Ef = crossing_energy(emid, fluka, target)
    En = crossing_energy(emid, native, target)
    Ei = crossing_energy(emid, interface, target)

    pred_native = C_native ** (1.0 / n_slope)
    pred_interface = C_interface ** (1.0 / n_slope)
    obs_native = En / Ef
    obs_interface = Ei / Ef

    print("=== Baseline offset (bulk, 0.5-4 MeV, well-converged) ===")
    print(f"  native/FLUKA    = {C_native:.2f}x")
    print(f"  interface/FLUKA = {C_interface:.2f}x")
    print(f"\n=== Local FLUKA decline slope (6-9.6 MeV): flux ~ E^-{n_slope:.2f} ===")
    print(f"\n=== Energy where curve crosses {target:.0e} cm^-2 GeV^-1 primary^-1 ===")
    print(f"  FLUKA     : {Ef:.5f} GeV")
    print(f"  native    : {En:.5f} GeV  (observed shift {obs_native:.2f}x, "
          f"predicted from baseline offset alone: {pred_native:.2f}x)")
    print(f"  interface : {Ei:.5f} GeV  (observed shift {obs_interface:.2f}x, "
          f"predicted from baseline offset alone: {pred_interface:.2f}x)")
    print(f"\n  native   : {'FULLY EXPLAINED by baseline normalization offset' if 0.75 < obs_native/pred_native < 1.33 else 'NOT explained by baseline offset alone'}")
    print(f"  interface: {'FULLY EXPLAINED by baseline normalization offset' if 0.75 < obs_interface/pred_interface < 1.33 else 'NOT explained by baseline offset alone -- localized excess'}")

    # ── Visual: rescale FLUKA by each curve's own baseline offset ──────
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)

    for ax, g4vals, g4label, g4color, C, pred, obs in [
        (axes[0], native, "G4-native (Bertini/FTFP)", "tab:green", C_native, pred_native, obs_native),
        (axes[1], interface, "G4+FLUKA-interface (PEANUT)", "tab:purple", C_interface, pred_interface, obs_interface),
    ]:
        pc.plot_spectrum(ax, elo, ehi, g4vals, g4label, g4color, "-")
        pc.plot_spectrum(ax, elo, ehi, fluka, "FLUKA (standalone)", "black", "--")
        pc.plot_spectrum(ax, elo, ehi, fluka * C, f"FLUKA × {C:.2f} (bulk offset)", "gray", ":")
        ax.axvline(Ef, color="black", linewidth=0.8, alpha=0.5)
        ax.set_xlim(0.004, 0.05)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(bottom=1e-9)
        ax.set_xlabel("Photon energy [GeV]")
        ax.legend(fontsize=8)
        tag = "matches" if 0.75 < obs/pred < 1.33 else "does NOT match"
        ax.set_title(f"{g4label}\nrescaled-FLUKA drop-off {tag} {g4label.split()[0]}'s\n"
                     f"(predicted {pred:.2f}x, observed {obs:.2f}x shift)", fontsize=9.5)

    axes[0].set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
    fig.suptitle("BPE 10.5cm, 200 MeV: is the drop-off-location shift just the known normalization offset?",
                fontsize=11)
    fig.tight_layout()
    out_png = os.path.join(PLOTS_DIR, "PhotSpectrum_flukaInterface_BPE105_200MeV_dropoffshift.png")
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"\nSaved {out_png}")


if __name__ == "__main__":
    main()
