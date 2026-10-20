#!/usr/bin/env python3
"""
plot_mechanisms.py -- mechanism figures for the G4+PEANUT vs FLUKA study,
from Phase 0 / Phase 1 data with matched FLUKA settings.

  photon_energy_out.png        energy carried out of the slab by photons vs
                               beam energy (W, BPE): native, interface, FLUKA
                               (replaces interfacediag photon_energy_integral)
  gammas_per_collision_C.png   gammas (>=0.1 MeV) per neutron-inelastic
                               collision on carbon, parent KE >= 20 MeV
                               (fluka_prodtally, PHASE0 matched comparison)
  capture_gamma_energy_W.png   total gamma energy released per W capture,
                               0.1 MeV neutrons: G4 default ParticleHP,
                               G4 photo-evaporation, FLUKA
  capture_model_W.png          W ratio to FLUKA vs beam energy (energy
                               deposited, photons, neutrons) for G4+interface
                               with default vs photon-evaporation capture
                               gammas (wave 2 vs wave 3); numbers in
                               capture_model_W.csv
  capture_model_W_photspec.png W 500 MeV exit photon spectrum, both capture
                               models vs FLUKA

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 plot_mechanisms.py
"""
import math
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_wave2 as aw  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "figures_mechanisms"
STYLE = {  # config: (label, colour, marker, line style)
    "fluka_none": ("FLUKA standalone (PRECISIO)", "#000000", "D", "--"),
    "native": ("G4 native (FTFP_BERT_HP)", "#eb6834", "s", "-"),
    "allhad_c0h0": ("G4 + FLUKA.CERN interface", "#2a78d6", "o", "-"),
}


def tidy(ax):
    ax.grid(True, which="major", color="#e5e5e5", linewidth=0.6)
    ax.spines[["top", "right"]].set_visible(False)


def photon_energy_out():
    data, _ = aw.collect("wave2")
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.08})
    for col, (mat, title) in enumerate((("W", "Tungsten, 50 cm"), ("BPE", "Borated polyethylene, 10.5 cm"))):
        ax, axr = axes[0, col], axes[1, col]
        vals = {}
        for cfg, (label, c, m, ls) in STYLE.items():
            pts = []
            for e in sorted({k[1] for k in data if k[0] == mat}):
                samples = data.get((mat, e, cfg))
                if not samples:
                    continue
                per = []
                for _, p in samples:
                    lo, hi, v = p["spec:BdxPhot"]
                    per.append(np.sum(v * (hi - lo) * np.sqrt(lo * hi)) * 1e3)  # MeV per cm^2 per primary
                per = np.array(per)
                pts.append((e, per.mean(), per.std(ddof=1) / math.sqrt(len(per)) if len(per) > 1 else 0.))
            x, y, err = map(np.array, zip(*pts))
            vals[cfg] = (x, y, err)
            ax.errorbar(x, y, yerr=err, color=c, marker=m, linestyle=ls, markersize=5, linewidth=1.8,
                        capsize=2, label=label)
        fx, fy, fe = vals["fluka_none"]
        for cfg in ("native", "allhad_c0h0"):
            x, y, e = vals[cfg]
            r = y / fy
            re_ = r * np.sqrt((e / y) ** 2 + (fe / fy) ** 2)
            _, c, m, ls = STYLE[cfg]
            axr.errorbar(x, r, yerr=re_, color=c, marker=m, linestyle=ls, markersize=5, linewidth=1.8, capsize=2)
        axr.axhline(1, color="#777777", linestyle=":", linewidth=1)
        ax.set_xscale("log")
        ax.set_yscale("log")
        axr.set_yscale("log")
        ax.set_title(title, fontsize=11)
        axr.set_xlabel("Incident neutron energy [MeV]")
        tidy(ax)
        tidy(axr)
    axes[0, 0].set_ylabel("Photon energy out\n[MeV cm$^{-2}$ primary$^{-1}$]")
    axes[1, 0].set_ylabel("G4 / FLUKA")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.savefig(OUT / "photon_energy_out.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def gammas_per_collision():
    os.environ["PHASE0"] = "1"
    sys.path.insert(0, str(HERE.parent / "fluka_prodtally"))
    import analyze_prodtally as ap
    energies = [50, 200, 500]
    vals = {k: [] for k in STYLE}
    for E in energies:
        _, _, ncF, gsF, _, _ = ap.load_fluka(E)
        n = sum(ncF.get((3, i + 1), 0) for i in range(4))
        g = sum(gsF.get((3, i + 1), np.zeros(100)) for i in range(4))
        vals["fluka_none"].append(ap.band(g / n, 1e-4, 0.5))
        for mode, cfg in (("native", "native"), ("interface", "allhad_c0h0")):
            nc, gs, _, _ = ap.load_g4(E, mode)
            N = sum(nc.get("Z6_pKE" + p, 0) for p in ap.PB)
            G = sum(gs["Z6_pKE" + p] * nc.get("Z6_pKE" + p, 0) for p in ap.PB if "Z6_pKE" + p in gs)
            vals[cfg].append(ap.band(G / N, 1e-4, 0.5))
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    width = 0.26
    x = np.arange(len(energies))
    for i, cfg in enumerate(("fluka_none", "allhad_c0h0", "native")):
        label, c, _, _ = STYLE[cfg]
        bars = ax.bar(x + (i - 1) * width, vals[cfg], width * 0.92, color=c, label=label)
        ax.bar_label(bars, fmt="%.2f", fontsize=8, padding=2)
    ax.set_xticks(x, [f"{e} MeV" for e in energies])
    ax.set_ylabel("Gammas (>0.1 MeV) per collision")
    ax.set_title("De-excitation gammas per neutron-inelastic collision on carbon\n"
                 "(parent neutron KE $\\geq$ 20 MeV, BPE slab)", fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    ax.set_ylim(0, max(vals["native"]) * 1.2)
    tidy(ax)
    fig.savefig(OUT / "gammas_per_collision_C.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def capture_gamma_energy():
    base = HERE / "results" / "phase1_capture"
    curves = []
    for d, label, c, ls in (("fluka01", "FLUKA standalone", "#000000", "--"),
                            ("g4_default", "G4 ParticleHP (default)", "#eb6834", "-"),
                            ("g4_photevap", "G4 ParticleHP, photon evaporation", "#2a78d6", "-")):
        lo, frac, mean = [], [], None
        if d == "fluka01":
            txt = (base / d / "cap.dat").read_text().split("\n")
            kv = {l.split()[0]: float(l.split()[1]) for l in txt if l and l.split()[0] != "hist"}
            ncap = kv["captures"]
            mean = kv["capture_gamma_energy_MeV"] / ncap
            for l in txt:
                if l.startswith("hist"):
                    w = l.split()
                    lo.append(float(w[1]))
                    frac.append(float(w[3]) / ncap)
        else:
            f = next((base / d).glob("CaptureGammaEnergetics_*.csv"))
            for l in f.read_text().split("\n"):
                w = l.split(",")
                if w[0] == "hist":
                    lo.append(float(w[1]))
                    frac.append(float(w[3]))
                elif w[0] == "prod_gamma_energy_per_capture_MeV":
                    mean = float(w[1])
        h = np.zeros(120)
        for a, fr in zip(lo, frac):
            h[int(round(a / 0.1))] += fr
        curves.append((label, c, ls, h, mean))
    edges = np.arange(121) * 0.1
    fig, ax = plt.subplots(figsize=(7, 4.4))
    for label, c, ls, h, mean in curves:
        ax.stairs(h, edges, color=c, linestyle=ls, linewidth=1.8, label=f"{label} (mean {mean:.2f} MeV)")
    ax.set_xlim(0, 9)
    ax.set_ylim(0, 0.42)  # headroom so the legend clears the tallest line
    ax.set_xlabel("Total gamma energy released per capture [MeV]")
    ax.set_ylabel("Fraction of captures per 0.1 MeV")
    ax.set_title("Neutron capture in tungsten (50 cm W, 0.1 MeV neutrons)", fontsize=11)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    tidy(ax)
    fig.savefig(OUT / "capture_gamma_energy_W.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


CAPTURE_STYLE = {  # (wave, config) -> label, colour, marker
    ("wave2", "allhad_c0h0"): ("G4 + interface, default capture gammas", "#2a78d6", "o"),
    ("wave3", "allhad_c0h0_pe"): ("G4 + interface, photon-evaporation capture", "#1baf7a", "^"),
}


def capture_model_comparison():
    d2, _ = aw.collect("wave2")
    d3, _ = aw.collect("wave3")
    src = {"wave2": d2, "wave3": d3}
    obs = [("Edep_total", "Energy deposited"), ("BdxPhot", "Photons exiting"), ("BdxNeut", "Neutrons exiting")]
    rows = []
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharex=True)
    for ax, (o, title) in zip(axes, obs):
        for (wave, cfg), (label, c, m) in CAPTURE_STYLE.items():
            pts = []
            for e in sorted({k[1] for k in src[wave] if k[0] == "W" and k[2] == cfg}):
                r, err = aw.ratio(aw.mean_err([s[o] for s, _ in src[wave][("W", e, cfg)]]),
                                  aw.mean_err([s[o] for s, _ in d2[("W", e, "fluka_none")]]))
                pts.append((e, r, err))
                rows.append([wave, cfg, e, o, r, err])
            x, y, er = map(np.array, zip(*pts))
            ax.errorbar(x, y, yerr=er, color=c, marker=m, markersize=5, linewidth=1.8, capsize=2, label=label)
        ax.axhline(1, color="#777777", linestyle="--", linewidth=1)
        ax.set_xscale("log")
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("Incident neutron energy [MeV]")
        tidy(ax)
    axes[0].set_ylabel("Ratio to FLUKA (W 50 cm)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.06))
    fig.savefig(OUT / "capture_model_W.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    with open(OUT / "capture_model_W.csv", "w") as f:
        f.write("wave,config,energy_MeV,observable,ratio_to_FLUKA,ratio_err\n")
        for r in rows:
            f.write(",".join(str(x) for x in r) + "\n")

    # W 500 MeV exit photon spectrum, both capture models vs FLUKA.
    import plot_wave2 as pw
    curves = [("FLUKA standalone (PRECISIO)", "#000000", "--", *pw.stats(d2[("W", 500.0, "fluka_none")], "spec:BdxPhot"))]
    for (wave, cfg), (label, c, _) in CAPTURE_STYLE.items():
        curves.append((label, c, "-", *pw.stats(src[wave][("W", 500.0, cfg)], "spec:BdxPhot")))
    pw.draw(curves, "Photon energy [GeV]", r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]",
            "Photon spectrum at slab exit -- W 50 cm, 500 MeV neutrons", OUT / "capture_model_W_photspec.png",
            logx=True, ratio_log=True)


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR")
    OUT.mkdir(parents=True, exist_ok=True)
    capture_gamma_energy()
    gammas_per_collision()
    photon_energy_out()
    capture_model_comparison()
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
