#!/usr/bin/env python3
"""Native-vs-interface neutron origin composition WITH statistical error bars, from the
5-seed multi-run campaign (seeds/origin_{native,interface}_{50,200,500}/seed1..5, 5000
evt each -- seeds/run_seeded.sh). Error = standard error of the mean across the 5
independent seeds (batch method), same idea as the FLUKA batch errors already used
elsewhere in this study; this is the first time G4 gets one.
Produces plots/NeutOriginErr_W50_<E>MeV.png (absolute flux, EvaporationLike +
InelasticSecondary only, native vs interface, with shaded 1-sigma bands) and
neutron_origin_witherr_summary.csv (band-averaged, see below)."""
import glob
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
PLOTS = os.path.join(HERE, "plots")
CATS = ["PrimaryTransport", "InelasticSecondary", "EvaporationLike"]
COLOR = {"PrimaryTransport": "tab:blue", "InelasticSecondary": "tab:orange", "EvaporationLike": "tab:red"}
G4_TAG = "G4_W_50cm"


def load_seed(path, E):
    p = os.path.join(path, f"NeutFluxByOrigin_Zproj_{G4_TAG}_{E}MeV.csv")
    z = {c: [] for c in CATS}
    v = {c: [] for c in CATS}
    fr = {c: [] for c in CATS}
    for l in open(p):
        if l.startswith("#") or l.startswith("z_lo"):
            continue
        parts = l.strip().split(",")
        cat = parts[4]
        if cat in z:
            z[cat].append(float(parts[2])); v[cat].append(float(parts[5])); fr[cat].append(float(parts[6]))
    return {c: (np.array(z[c]), np.array(v[c]), np.array(fr[c])) for c in CATS}


def load_build(build, E, n_seeds=5):
    seeds = [load_seed(os.path.join(HERE, "seeds", f"origin_{build}_{E}", f"seed{i}"), E) for i in range(1, n_seeds + 1)]
    out = {}
    for c in CATS:
        z = seeds[0][c][0]
        vals = np.array([s[c][1] for s in seeds])      # (n_seeds, n_z)
        fracs = np.array([s[c][2] for s in seeds])
        out[c] = (z, vals.mean(axis=0), vals.std(axis=0, ddof=1) / np.sqrt(n_seeds),
                  fracs.mean(axis=0), fracs.std(axis=0, ddof=1) / np.sqrt(n_seeds))
    return out


rows = []
for E in (50, 200, 500):
    nat, ifc = load_build("native", E), load_build("interface", E)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for c in ("InelasticSecondary", "EvaporationLike"):
        z, vn, en, _, _ = nat[c]
        _, vi, ei, _, _ = ifc[c]
        ax.plot(z, vn, "-", color=COLOR[c], lw=1.2, label=f"{c} (native)")
        ax.fill_between(z, vn - en, vn + en, color=COLOR[c], alpha=0.25, linewidth=0)
        ax.plot(z, vi, "--", color=COLOR[c], lw=1.2, label=f"{c} (interface)")
        ax.fill_between(z, vi - ei, vi + ei, color=COLOR[c], alpha=0.15, linewidth=0)
    ax.set_yscale("log")
    ax.set_xlabel("z [cm]  (entrance -50, exit 0)")
    ax.set_ylabel("neutron track-length flux [cm / primary / voxel]")
    ax.set_title(f"Per-process neutron flux Z-profile, W 50cm, {E} MeV\n"
                 f"5-seed batch mean +/- SEM (5000 evt/seed)")
    ax.legend(fontsize=6.5, ncol=2)
    fig.tight_layout()
    out = os.path.join(PLOTS, f"NeutOriginErr_W50_{E}MeV.png")
    fig.savefig(out, dpi=130)
    plt.close(fig)
    print("Saved", out)

    # band summary: exit-most 10 z-bins, fraction of flux
    for c in CATS:
        z, v, ev, fr, efr = nat[c]
        m = np.argsort(z)[-10:]
        rows.append([E, c, "native", fr[m].mean(), np.sqrt((efr[m]**2).sum()) / len(m)])
        z, v, ev, fr, efr = ifc[c]
        rows.append([E, c, "interface", fr[m].mean(), np.sqrt((efr[m]**2).sum()) / len(m)])

import csv
with open("neutron_origin_witherr_summary.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["E_MeV", "category", "build", "exit10bin_mean_fraction", "approx_sem"]); w.writerows(rows)

print(f"\n{'E':>4} {'category':>20} {'native frac':>13} {'interface frac':>16} {'diff/sigma':>11}")
by_key = {(r[0], r[1], r[2]): r for r in rows}
for E in (50, 200, 500):
    for c in CATS:
        n = by_key[(E, c, "native")]; i = by_key[(E, c, "interface")]
        d = i[3] - n[3]; sig = np.sqrt(n[4]**2 + i[4]**2)
        print(f"{E:4d} {c:>20} {n[3]:13.4f} {i[3]:16.4f} {d/sig if sig else float('nan'):11.2f}")
