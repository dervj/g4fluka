#!/usr/bin/env python3
"""
analyze_photspectrum_neutronKE_decomposition.py
──────────────────────────────────────────────────
Mechanism behind the drop-off-location shift found in
analyze_photspectrum_dropoff_shift.py: the interface curve's 10-20 MeV
"localized excess" over its own bulk FLUKA offset isn't a magnitude excess
at all -- it's a SHAPE effect from two competing neutronInelastic
sub-populations with different high-energy gamma cutoffs, decomposed here
using the new SteppingAction.cc instrumentation
(PhotNeutronKESplitByEnergy_*.csv, added for this investigation -- bins the
existing Below20MeV/Above20MeV parent-neutron-KE split, previously only an
energy-integrated total, by the photon's OWN energy too).

Requires a rerun (procdiag_BPE_200only.mac / interfacediag_BPE_200only.mac,
500k events, same statistics as the original BPE105 200 MeV points) --
done, not a hypothetical.

Finding: in the INTERFACE run, the Above20MeV (PEANUT-handled) component of
neutronInelastic photons falls to exactly zero by ~0.0104 GeV (10.4 MeV) --
a hard cutoff. The Below20MeV (native G4 NeutronHP-handled, IDENTICAL code
in both builds) component persists further, so its SHARE of the total
interface BdxPhot balloons from single digits % in the bulk region to
80-100% by ~0.0104-0.0159 GeV. In the NATIVE run, the equivalent Above20MeV
(Bertini/FTFP-handled) component doesn't crash nearly as hard -- it persists
out to ~0.019 GeV -- so Below20MeV never dominates there the same way.

Net effect: once PEANUT's Above20MeV contribution vanishes (~10 MeV), the
interface curve's decline flattens into a shoulder held up by the
untouched-by-the-swap Below20MeV/NativeHP component alone -- shallower than
FLUKA-standalone's own smooth decline, which is exactly the "unexplained by
a constant offset" shift found earlier. This is also energy-resolved
confirmation of the same effect analyze_residual_accounting.py's docstring
already flagged in integrated form ("(a)'s share roughly doubles in
relative terms [under the interface swap]") -- this pins down WHERE (10-20
MeV) and WHY (PEANUT's own gamma tail for the >=20 MeV-neutron-KE cascade
cuts off harder than G4-native's does for the same population).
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

PROCDIAG_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "BPE105")
INTERFACEDIAG_DIR = os.path.join(HERE, "BPE105")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)


def load_split(path):
    data = np.genfromtxt(path, delimiter=",", comments="#")
    elo, ehi, b20, a20, unk = data.T
    return elo, ehi, b20, a20, unk


def main():
    elo, ehi, nat_b20, nat_a20, _ = load_split(
        os.path.join(PROCDIAG_DIR, "PhotNeutronKESplitByEnergy_FlukaBPE_10.5cm_200MeV.csv"))
    _, _, itf_b20, itf_a20, _ = load_split(
        os.path.join(INTERFACEDIAG_DIR, "PhotNeutronKESplitByEnergy_FlukaBPE_10.5cm_200MeV.csv"))
    emid = np.sqrt(elo * ehi)

    _, _, nat_full = pc.load_csv(os.path.join(PROCDIAG_DIR, "BdxPhot_FlukaBPE_10.5cm_200MeV.csv"))
    _, _, itf_full = pc.load_csv(os.path.join(INTERFACEDIAG_DIR, "BdxPhot_FlukaBPE_10.5cm_200MeV.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.3), sharey=True)

    for ax, full, b20, a20, title, color in [
        (axes[0], nat_full, nat_b20, nat_a20, "G4-native (Bertini/FTFP handles Above20MeV)", "tab:green"),
        (axes[1], itf_full, itf_b20, itf_a20, "G4+FLUKA-interface (PEANUT handles Above20MeV)", "tab:purple"),
    ]:
        pc.plot_spectrum(ax, elo, ehi, full, "Full BdxPhot", color, "-")
        pc.plot_spectrum(ax, elo, ehi, a20, "neutronInelastic, parent KE ≥ 20 MeV", "black", "--")
        pc.plot_spectrum(ax, elo, ehi, b20, "neutronInelastic, parent KE < 20 MeV (native HP, both builds)", "firebrick", ":")
        ax.axvline(0.020, color="gray", linewidth=0.8, alpha=0.6)
        ax.set_xlim(0.005, 0.03)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(bottom=1e-9)
        ax.set_xlabel("Photon energy [GeV]")
        ax.legend(fontsize=7.5, loc="lower left")
        ax.set_title(title, fontsize=10)

    axes[0].set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
    fig.suptitle("BPE 10.5cm, 200 MeV: neutronInelastic photon decomposition by parent-neutron-KE\n"
                "(Below20MeV = identical G4 NeutronHP code in both builds)", fontsize=11)
    fig.tight_layout()
    out_png = os.path.join(PLOTS_DIR, "PhotSpectrum_flukaInterface_BPE105_200MeV_neutronKEdecomp.png")
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
