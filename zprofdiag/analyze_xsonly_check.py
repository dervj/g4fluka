#!/usr/bin/env python3
"""
analyze_xsonly_check.py -- cross-section isolation check (Handoff 4 follow-up).

Question: is the 50 MeV native-specific drift of the W50 neutron flux Z-profile
(native/FLUKA rising ~0.95 -> ~1.33 toward the slab exit) caused by the
inelastic CROSS SECTION (native BGG vs FLUKAInelasticScatteringXS, which
differ by +10-14% at 21-50 MeV -- zprofdiag/xs/) or by the FINAL-STATE MODEL
(Bertini/FTFP vs PEANUT)?

Design: a third physics list, G4FLUKA_PHYSLIST=nativemodel_flukaxs, =
stock FTFP_BERT_HP (native models) + FLUKA XS attached to neutronInelastic
above the 20 MeV HP range. Its XS is bit-identical to the full interface's
(verified by xsprobe, zprofdiag/xs/xs_nativemodel_flukaxs.csv). protonInelastic
and everything else stay native, so only neutron XS differs from 'native'.

Read: if xsonly/FLUKA is flat like interface/FLUKA -> XS is the cause.
If it still drifts like native/FLUKA -> the model (final state) is.
Reference curves (native, interface, FLUKA) are the existing full-statistics
(500k evt) NeutFlux_Zproj_flukaInterface_W50_<E>MeV.csv; the xs-only curve is a
smaller-statistics new run (50k @50 MeV, 20k @200 MeV control), so it is
noisier per bin -- compare via a log-slope fit, not single bins.

Usage: analyze_xsonly_check.py   -> prints table, writes
  xsonly_check_summary.csv, plots/XSonly_W50_<E>MeV.png
"""
import csv
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "interfacediag", "W50")
PLOTS = os.path.join(HERE, "plots")
os.makedirs(PLOTS, exist_ok=True)
FIT = (-45.0, -3.0)   # z window [cm] for the log-slope fit (avoids entrance/exit edge bins)


def load_ref(E):
    d = np.loadtxt(os.path.join(REF, f"NeutFlux_Zproj_flukaInterface_W50_{E}MeV.csv"),
                   delimiter=",", skiprows=1)
    return 0.5 * (d[:, 0] + d[:, 1]), d[:, 2], d[:, 3], d[:, 4]   # z, native, interface, FLUKA


def load_xsonly(E, z_ref):
    """G4 NeutFlux_Zproj is per-voxel-volume; reference CSVs are already multiplied by
    NEUT_VOXEL_AREA_CM2 (=4, plot_comparison.py), so apply the same factor here."""
    d = np.loadtxt(os.path.join(HERE, f"xsonly_{E}", f"NeutFlux_Zproj_G4_W_50cm_{E}MeV.csv"),
                   delimiter=",", comments="#")
    z = 0.5 * (d[:, 0] + d[:, 1])
    assert np.allclose(z, z_ref, atol=1e-6), "z bins differ"
    return d[:, 2] * 4.0


def slope(z, r):
    m = (z > FIT[0]) & (z < FIT[1])
    p, cov = np.polyfit(z[m], np.log(r[m]), 1, cov=True)
    return p[0], np.sqrt(cov[0, 0])


rows = []
for E, nevt in ((50, 50000), (200, 20000)):
    z, nat, ifc, fl = load_ref(E)
    xs = load_xsonly(E, z)
    curves = {"native": nat, "interface": ifc, "xsonly (native models + FLUKA XS)": xs}
    out = {"E_MeV": E}
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for lab, c, col in zip(curves, curves.values(), ("tab:blue", "tab:purple", "tab:green")):
        r = c / fl
        s, e = slope(z, r)
        ax.plot(z, r, ".", ms=4, color=col, label=f"{lab}/FLUKA  (dln/dz={s:+.4f}±{e:.4f}/cm)")
        key = lab.split()[0]
        out[f"{key}_slope_per_cm"], out[f"{key}_slope_err"] = s, e
        out[f"{key}_over_FLUKA_exit"] = float(np.mean(r[-3:]))
    ax.axhline(1, color="k", ls=":", lw=0.8)
    ax.set_xlabel("z [cm]  (entrance -50, exit 0)")
    ax.set_ylabel("G4 / FLUKA  (neutron track-length flux)")
    ax.set_title(f"W 50cm, {E} MeV: cross-section isolation (xs-only run: {nevt} evts)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(PLOTS, f"XSonly_W50_{E}MeV.png"), dpi=130)
    plt.close(fig)
    rows.append(out)

with open(os.path.join(HERE, "xsonly_check_summary.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print(f"log-slope of (G4/FLUKA) vs z, fit window z in {FIT} cm; exit = mean of last 3 bins")
for o in rows:
    print(f"\nE={o['E_MeV']} MeV")
    for k in ("native", "interface", "xsonly"):
        print(f"  {k:9s} slope={o[k+'_slope_per_cm']:+.4f} ± {o[k+'_slope_err']:.4f} /cm   ratio@exit={o[k+'_over_FLUKA_exit']:.3f}")
