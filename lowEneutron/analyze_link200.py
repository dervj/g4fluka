#!/usr/bin/env python3
"""Attribution of the 200 MeV BPE photon shoulder (8-20 MeV) by parent-KE class and target Z,
native vs interface (2M events each). Fractions are of the FULL BdxPhot in each band."""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import plot_comparison as pc  # noqa: E402

TAG = "FlukaBPE_10.5cm_200MeV"
BANDS = [(0.005, 0.008), (0.008, 0.010), (0.010, 0.012), (0.012, 0.014), (0.014, 0.020), (0.010, 0.020)]


def load_keyed(path):
    d = {}
    for l in open(path):
        if l.startswith("#"):
            continue
        k, lo, hi, v = l.strip().split(",")
        d.setdefault(k, []).append((float(lo), float(hi), float(v)))
    return d


def main():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    for ax, mode in zip(axes, ["native", "interface"]):
        d = os.path.join(HERE, f"g4_200MeV_{mode}")
        elo, ehi, full = pc.load_csv(os.path.join(d, f"BdxPhot_{TAG}.csv"))
        keyed = load_keyed(os.path.join(d, f"PhotByKEandZ_{TAG}.csv"))

        def arr(key):
            a = np.zeros_like(full)
            for lo, hi, v in keyed.get(key, []):
                a[np.argmin(abs(elo - lo))] = v
            return a
        b20c, b20o = arr("Below20MeV_Z6"), sum((arr(k) for k in keyed if k.startswith("Below20MeV") and k != "Below20MeV_Z6"), np.zeros_like(full))
        a20c, a20o = arr("Above20MeV_Z6"), sum((arr(k) for k in keyed if k.startswith("Above20MeV") and k != "Above20MeV_Z6"), np.zeros_like(full))
        other = full - (b20c + b20o + a20c + a20o)
        print(f"=== {mode}: share of full BdxPhot flux in band")
        print(f"{'band MeV':>10} {'B20&C':>8} {'B20&notC':>9} {'A20&C':>8} {'A20&notC':>9} {'other(non-nInel)':>17}")
        for lo, hi in BANDS:
            m = (elo >= lo) & (ehi <= hi + 1e-12)
            t = np.sum(full[m] * (ehi[m] - elo[m]))
            f = lambda a: np.sum(a[m] * (ehi[m] - elo[m])) / t if t else float("nan")
            print(f"{lo*1e3:4.0f}-{hi*1e3:<4.0f} {f(b20c):8.1%} {f(b20o):9.1%} {f(a20c):8.1%} {f(a20o):9.1%} {f(other):17.1%}")
        for a, lab, c in [(b20c, "parent<20MeV, target C", "firebrick"), (a20c, "parent>=20MeV, target C", "black")]:
            pc.plot_spectrum(ax, elo, ehi, a, lab, c, "-" if c == "firebrick" else "--")
        pc.plot_spectrum(ax, elo, ehi, full, "full BdxPhot", "tab:green" if mode == "native" else "tab:purple", "-")
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.005, 0.03); ax.set_ylim(bottom=1e-9)
        ax.set_title(mode); ax.set_xlabel("Photon energy [GeV]"); ax.legend(fontsize=8)
    axes[0].set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
    fig.tight_layout(); out = os.path.join(HERE, "link200_carbon_attribution.png"); fig.savefig(out, dpi=150); print("Saved", out)


if __name__ == "__main__":
    main()
