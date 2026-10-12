#!/usr/bin/env python3
"""
Monoenergetic sub-20 MeV neutron beam on 10.5 cm BPE: G4 (FTFP_BERT_HP; the
interface build is identical below 20 MeV) vs FLUKA (pointwise, DEFAULTS
PRECISIO). Isolates sub-20 MeV neutron gamma production -- no PEANUT, no
cascade -- to test why FLUKA standalone lacks the ~10-16 MeV shoulder that the
interface curve inherits from G4 NeutronHP.
Compares boundary BdxPhot (5-20 MeV) and the G4 production-side target-Z tag.
"""
import glob, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import plot_comparison as pc  # noqa: E402

FLUKA_RUNS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "fluka_reference", "runs")
N_G4 = 5_000_000
ENERGIES = [14, 18]


def fluka_lis(E):
    p = os.path.join(HERE, "fluka_lis", f"BdxPhot_bpe10p5_{E}MeV_lowEtest_tab.lis")
    return pc.load_fluka_lis_with_err(p)


def band_integral(elo, ehi, val, lo, hi):
    m = (elo >= lo) & (ehi <= hi)
    return float(np.sum(val[m] * (ehi[m] - elo[m])))


def main():
    fig, axes = plt.subplots(1, len(ENERGIES), figsize=(12, 4.8), sharey=True)
    for ax, E in zip(axes, ENERGIES):
        g4 = os.path.join(HERE, f"g4_{E}MeV", f"BdxPhot_FlukaBPE_10.5cm_{E}MeV.csv")
        elo, ehi, v = pc.load_csv(g4)
        err = pc.g4_bdx_stat_error(elo, ehi, v, N_G4)
        fl_lo, fl_hi, fv, fe = fluka_lis(E)
        pc.plot_spectrum(ax, elo, ehi, v, "G4 (FTFP_BERT_HP / NeutronHP)", "tab:green", "-")
        pc.plot_spectrum(ax, fl_lo, fl_hi, fv, "FLUKA (pointwise)", "black", "--")
        emid = np.sqrt(elo * ehi)
        ax.errorbar(emid, v, yerr=err, fmt="none", ecolor="tab:green", alpha=.6, capsize=1.5)
        ax.errorbar(np.sqrt(fl_lo * fl_hi), fv, yerr=fv * fe / 100., fmt="none", ecolor="black", alpha=.6, capsize=1.5)
        ax.set_xscale("log"); ax.set_yscale("log")
        ax.set_xlim(2e-3, 0.03); ax.set_ylim(bottom=1e-10)
        ax.axvline(0.010, color="gray", lw=.8); ax.axvline(E / 1000., color="firebrick", lw=.8, ls=":")
        ax.set_title(f"{E} MeV neutron beam, BPE 10.5 cm"); ax.set_xlabel("Photon energy [GeV]"); ax.legend(fontsize=8)
        print(f"--- {E} MeV: integrated photon fluence [cm^-2 primary^-1]")
        for lo, hi in [(0.002, 0.005), (0.005, 0.008), (0.008, 0.010), (0.010, 0.012), (0.012, 0.014), (0.014, 0.020)]:
            g = band_integral(elo, ehi, v, lo, hi); f = band_integral(fl_lo, fl_hi, fv, lo, hi)
            print(f"   {lo*1e3:4.0f}-{hi*1e3:3.0f} MeV  G4={g:.3e}  FLUKA={f:.3e}  G4/FLUKA={g/f if f else float('nan'):.3g}")
    axes[0].set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
    fig.tight_layout(); out = os.path.join(HERE, "lowE_neutron_photons_G4_vs_FLUKA.png"); fig.savefig(out, dpi=150)
    print("Saved", out)

    print("\n=== G4 production-side gammas >=5 MeV by process/target Z (per primary) ===")
    for E in ENERGIES:
        p = os.path.join(HERE, f"g4_{E}MeV", f"GammaProdByTarget_FlukaBPE_10.5cm_{E}MeV.csv")
        tot = {}
        for line in open(p):
            if line.startswith("#"): continue
            k, lo, hi, c = line.strip().split(",")
            lo, c = float(lo), float(c)
            band = "5-10" if lo < 0.010 else ("10-14" if lo < 0.014 else "14+")
            tot.setdefault(k, {}).setdefault(band, 0.); tot[k][band] += c
        print(f"-- {E} MeV")
        for k, d in sorted(tot.items()):
            print(f"   {k:24s} " + "  ".join(f"{b}MeV:{d.get(b,0):.3e}" for b in ("5-10", "10-14", "14+")))


if __name__ == "__main__":
    main()
