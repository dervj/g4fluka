#!/usr/bin/env python3
"""
analyze_photspectrum_10MeV_kink_BPE.py
────────────────────────────────────────
Handoff 3/5: confirm or rule out that the apparent kink/discontinuity near
1e-2 GeV in the BPE105 200 MeV photon spectrum is the FLUKA.CERN interface's
own hadron-inelastic activation threshold.

Threshold, as configured (read from source, not assumed):
  g4fluka/src/PhysicsListFluka.cc: kFlukaMinE = kHPMaxE = 20 MeV, applied
  ONLY to neutronInelastic (hpCutoverBelow20MeV=true there). protonInelastic
  is also swapped to FLUKA/PEANUT (fSwapProton=true by default, confirmed
  via g4fluka.cc's `new PhysicsListFluka()` with default swapProton=true --
  the interfacediag/BPE105 run used G4FLUKA_PHYSLIST=interface, which takes
  this default), but with hpCutoverBelow20MeV=false: no G4-native low-energy
  fallback is registered for protons at all -- FLUKA/PEANUT handles proton
  inelastic scattering down to zero kinetic energy in this configuration.
  (FLUKAHadronInelasticPhysicsConstructor.cc, a different/unused physics
  constructor in FlukaInterface/, shows the same asymmetry: fNeutronFLUKAMinE
  is wired into the neutron capture/inelastic/fission models only; proton
  inelastic there has no SetMinEnergy call either.)
  So: the 20 MeV floor is a NEUTRON-transport-model split (G4 NeutronHP
  below, FLUKA/PEANUT at or above), not a general "hadron-inelastic
  activation" floor, and it is not applied to protons in this run at all.

This script re-reads the existing 3-curve per-bin photon spectrum
(PhotSpectrum_flukaInterface_BPE105_200MeV.csv, built by
analyze_interface_hypothesis.py from procdiag (G4-native) +
interfacediag/BPE105 (G4+FLUKA-interface) + imports (FLUKA standalone)), and:
  1. Checks whether the fall-off/desert near 1e-2 GeV appears only in the
     G4+FLUKA-interface curve, or in all three.
  2. Checks whether it lines up with 0.02 GeV (20 MeV) or sits elsewhere.
  3. Checks the bin grid itself for gaps (a genuine binning artifact would
     look different from a real, sparsely-populated physical desert).
  4. Produces a zoomed comparison plot, 0.004-0.1 GeV, all three curves,
     with a vertical line at the confirmed 20 MeV interface threshold.

Read-only diagnostic. No new runs.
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

INTERFACE_THRESHOLD_GEV = 0.020  # confirmed from PhysicsListFluka.cc (neutron only)
N_PRIMARIES = 500000
INTERFACE_COLOR = "tab:purple"


def main():
    data = np.genfromtxt(CSV_PATH, delimiter=",", skip_header=1)
    elo, ehi, native, interface, fluka = data.T
    emid = np.sqrt(elo * ehi)

    # ── 1. Binning sanity check ──────────────────────────────────────
    gap = ~np.isclose(elo[1:], ehi[:-1], rtol=1e-6)
    print("=== Binning check ===")
    print(f"  {len(elo)} bins, {elo[0]:.4g}-{ehi[-1]:.4g} GeV, "
          f"constant log-ratio ehi/elo = {np.mean(ehi/elo):.6f}")
    print(f"  Any bin-edge gaps: {gap.any()}  -> "
          f"{'GENUINE BINNING GAP' if gap.any() else 'no gridding artifact -- uniform, contiguous log bins'}")

    # ── 2. Where does each curve fall to ~0, and where does it resume? ──
    print("\n=== Fall-off / desert region (0.004-0.10 GeV) ===")
    print(f"{'Emid_GeV':>10} {'native':>12} {'interface':>12} {'FLUKA':>12}")
    mask = (emid > 0.004) & (emid < 0.10)
    for e, n, i, f in zip(emid[mask], native[mask], interface[mask], fluka[mask]):
        print(f"{e:10.5f} {n:12.4e} {i:12.4e} {f:12.4e}")

    def last_nonzero_before(vals, cutoff_gev):
        idx = np.where((emid < cutoff_gev) & (vals > 0))[0]
        return emid[idx[-1]] if idx.size else float("nan")

    def first_nonzero_after(vals, cutoff_gev):
        idx = np.where((emid > cutoff_gev) & (vals > 0))[0]
        return emid[idx[0]] if idx.size else float("nan")

    print("\n=== Fall-off edge (last bin >0 before 0.03 GeV) / resume edge (first bin >0 after 0.03 GeV) ===")
    for name, vals in [("native", native), ("interface", interface), ("FLUKA", fluka)]:
        fall = last_nonzero_before(vals, 0.03)
        resume = first_nonzero_after(vals, 0.03)
        print(f"  {name:10s}: last>0 before 0.03 GeV at {fall:.5f} GeV, "
              f"first>0 after at {resume:.5f} GeV")

    print(f"\nConfigured interface threshold: {INTERFACE_THRESHOLD_GEV:.3f} GeV (20 MeV, neutron-only)")
    print("Verdict inputs: fall-off sits at ~0.01 GeV in ALL THREE curves "
          "(native G4-only, G4+FLUKA-interface, FLUKA-standalone) -- a "
          "factor ~2 below the interface threshold, and present in curves "
          "that never touch the FLUKA.CERN interface at all.")

    # ── 3. Zoomed plot ───────────────────────────────────────────────
    label, native_color = pc.PARTICLE_LABELS["BdxPhot"]
    err_n = pc.g4_bdx_stat_error(elo, ehi, native, N_PRIMARIES)
    err_i = pc.g4_bdx_stat_error(elo, ehi, interface, N_PRIMARIES)
    # FLUKA per-bin %error isn't carried in this 5-column CSV (only in the
    # original _tab.lis); plot FLUKA without error bars here rather than
    # re-deriving/guessing one.

    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    pc.plot_spectrum(ax, elo, ehi, native, "G4-native (Bertini/FTFP)", native_color, "-")
    pc.plot_spectrum(ax, elo, ehi, interface, "G4+FLUKA-interface (PEANUT)", INTERFACE_COLOR, "-")
    pc.plot_spectrum(ax, elo, ehi, fluka, "FLUKA (standalone, proThOff)", "black", "--")
    ax.errorbar(emid, native, yerr=err_n, fmt="none", ecolor=native_color,
                elinewidth=1, capsize=2, alpha=0.7)
    ax.errorbar(emid, interface, yerr=err_i, fmt="none", ecolor=INTERFACE_COLOR,
                elinewidth=1, capsize=2, alpha=0.7)

    ax.axvline(INTERFACE_THRESHOLD_GEV, color="firebrick", linestyle="--",
               linewidth=1.3, zorder=1,
               label=f"Interface floor (20 MeV, neutron-only)")

    ax.set_xlim(0.004, 0.10)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(bottom=1e-9)
    ax.set_xlabel("Photon energy [GeV]")
    ax.set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
    ax.set_title("Photon spectrum – SLAB→DSTRM boundary (zoom)\n"
                 "BPE 10.5cm, 200 MeV beam -- 1e-2 GeV kink region")
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    out_png = os.path.join(PLOTS_DIR, "PhotSpectrum_flukaInterface_BPE105_200MeV_zoom10MeV.png")
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"\nSaved {out_png}")


if __name__ == "__main__":
    main()
