#!/usr/bin/env python3
"""Per-process (origin-category) Z-profile in ABSOLUTE flux (companion to the
fraction-of-flux panel in analyze_neutron_origin_W50.py). Same data
(NeutFluxByOrigin_Zproj_*.csv, 5000-evt mini runs), plotted as value_per_primary
vs z, one curve per category, native (solid) vs interface (dashed), log-y."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(HERE, "plots")
CAT_ORDER = ["PrimaryTransport", "InelasticSecondary", "EvaporationLike", "Other"]
CAT_COLOR = {"PrimaryTransport": "tab:blue", "InelasticSecondary": "tab:orange",
             "EvaporationLike": "tab:red", "Other": "tab:gray"}
G4_TAG = "G4_W_50cm"


def load(build, E):
    path = os.path.join(HERE, f"W50_{build}", f"NeutFluxByOrigin_Zproj_{G4_TAG}_{E}MeV.csv")
    z = {c: [] for c in CAT_ORDER}
    v = {c: [] for c in CAT_ORDER}
    for l in open(path):
        if l.startswith("#") or l.startswith("z_lo"):
            continue
        p = l.strip().split(",")
        cat = p[4]
        if cat in z:
            z[cat].append(float(p[2])); v[cat].append(float(p[5]))
    return {c: (np.array(z[c]), np.array(v[c])) for c in CAT_ORDER}


for E in (10, 50, 200, 500):
    nat, ifc = load("native", E), load("interface", E)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for cat in CAT_ORDER:
        zc, vn = nat[cat]
        _, vi = ifc[cat]
        m = vn > 0
        ax.plot(zc[m], vn[m], color=CAT_COLOR[cat], ls="-", lw=1.3, label=f"{cat} (native)")
        m = vi > 0
        ax.plot(zc[m], vi[m], color=CAT_COLOR[cat], ls="--", lw=1.3, label=f"{cat} (interface)")
    ax.set_yscale("log")
    ax.set_xlabel("z [cm]  (entrance -50, exit 0)")
    ax.set_ylabel("neutron track-length flux [cm / primary / voxel]")
    ax.set_title(f"Per-process neutron flux Z-profile (absolute), W 50cm, {E} MeV\n"
                 f"G4-only, 5000-evt mini stats, no error bars (see notes)")
    ax.legend(fontsize=6.5, ncol=2)
    fig.tight_layout()
    out = os.path.join(PLOTS, f"NeutOriginAbs_W50_{E}MeV.png")
    fig.savefig(out, dpi=130)
    plt.close(fig)
    print("Saved", out)
