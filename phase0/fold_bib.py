#!/usr/bin/env python3
"""
fold_bib.py -- fold the Phase 0 ratio-to-FLUKA results with the muon-collider
BIB neutron spectrum, giving one "what does this mean for BIB" number per
observable, material and G4 configuration.

Each grid energy E_i stands for the log-energy interval between the geometric
midpoints to its neighbours (the lowest extends down to the spectrum's first
point, the highest up to 2x its energy). Weights are the BIB spectrum
integrated over that interval:
  count weight   w_i = integral of dN/dlogE dlogE       (how many neutrons)
  energy weight  w_i = integral of E dN/dlogE dlogE     (how much energy)
and the folded ratio is sum(w_i r_i) / sum(w_i), with r_i's standard errors
propagated.

This is a figure of merit, not a BIB simulation: each slab point is a
monoenergetic beam on a fixed geometry, and the 0.1 MeV point also stands
in for the spectrum below it.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 fold_bib.py [--g4v114] [spectrum.csv]

--g4v114 folds the Geant4 11.4.2 grid (campaigns v114, v114m, v114u) instead of
11.2.0 (wave2, wave3); outputs get the suffix _g4v114. A configuration
missing any grid point for a material is skipped for that material.
"""
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_wave2 as aw  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "figures_mechanisms"
# Real in-time neutron spectrum from the MAIA BIB_v9 sample (mu+), made by
# bib/extract_bib_spectrum.py. bib_neutron_spectrum_digitized.csv (read by eye
# from a plot) is superseded: its 0.2-0.5 GeV tail was ~4-6x too high.
DEFAULT_SPECTRUM = HERE / "bib" / "bib_neutron_spectrum_v9_mp_intime.csv"
OBS = [("BdxNeut", "Neutrons exiting"), ("NeutTL_total", "Neutron track length"),
       ("Edep_total", "Energy deposited"), ("BdxPhot", "Photons exiting")]
CONFIGS = [  # (campaign, config, label, colour, marker)
    ("wave2", "native", "G4 native", "#eb6834", "s"),
    ("wave2", "allhad_c0h0", "G4 + interface", "#2a78d6", "o"),
    ("wave3", "allhad_c0h0_pe", "G4 + interface, photon-evap. capture", "#1baf7a", "^"),
]
CONFIGS_V114 = [
    ("v114", "native_v114", "G4 11.4.2 native", "#eb6834", "s"),
    ("v114", "allhad_c0h0_v114", "G4 11.4.2 + interface", "#2a78d6", "o"),
    # FLUKA-matched settings (NRESP71, prompt-only scoring; BPE_SHARED_EXCESS.md)
    ("v114m", "allhad_c0h0_v114m", "G4 11.4.2 + interface, v114m (decay off)", "#86b6ef", "v"),
    # unified matched configuration, prompt-only scorers (W_DECAY_EDEP.md)
    ("v114u", "allhad_c0h0_v114u", "G4 11.4.2 + interface, unified matched", "#1baf7a", "^"),
]


def load_spectrum(path):
    a = np.loadtxt(path, delimiter=",", comments="#")
    return np.log10(a[:, 0]), a[:, 1]


def weights(grid_mev, spec, energy_weighted):
    """BIB weight for each grid energy (log-log interpolated spectrum)."""
    logE, dn = spec
    g = np.log10(np.asarray(grid_mev) * 1e-3)
    edges = np.concatenate([[logE[0]], 0.5 * (g[1:] + g[:-1]), [g[-1] + math.log10(2)]])
    fine = np.linspace(logE[0], edges[-1], 4000)
    f = 10 ** np.interp(fine, logE, np.log10(dn), right=-np.inf)
    if energy_weighted:
        f = f * 10 ** fine
    w = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (fine >= lo) & (fine < hi)
        w.append(np.trapezoid(f[m], fine[m]) if m.sum() > 1 else 0.0)
    return np.array(w)


def main():
    global CONFIGS
    args = [a for a in sys.argv[1:] if a != "--g4v114"]
    suffix = "_g4v114" if "--g4v114" in sys.argv else ""
    if suffix:
        CONFIGS = CONFIGS_V114
    spec_path = Path(args[0]) if args else DEFAULT_SPECTRUM
    spec = load_spectrum(spec_path)
    data = {"wave2": aw.collect("wave2")[0]}
    for camp in {c[0] for c in CONFIGS} - {"wave2"}:
        data[camp] = aw.collect(camp)[0]
    grid = sorted({k[1] for k in data["wave2"] if k[0] == "W"})
    rows = []
    for mat in ("W", "BPE"):
        for camp, cfg, label, *_ in CONFIGS:
            have = [E for E in grid if data[camp].get((mat, E, cfg))]
            if len(have) < len(grid):
                if have:
                    print(f"skip {mat} {cfg}: {len(have)}/{len(grid)} grid points")
                continue
            for obs, _ in OBS:
                r, e = [], []
                for E in grid:
                    rr, ee = aw.ratio(aw.mean_err([s[obs] for s, _ in data[camp][(mat, E, cfg)]]),
                                      aw.mean_err([s[obs] for s, _ in data["wave2"][(mat, E, "fluka_none")]]))
                    r.append(rr)
                    e.append(ee)
                r, e = np.array(r), np.array(e)
                for wname, ew in (("count", False), ("energy", True)):
                    w = weights(grid, spec, ew)
                    ok = np.isfinite(r) & np.isfinite(e)
                    wn = w[ok] / w[ok].sum()
                    rows.append((mat, cfg, label, obs, wname, float(np.sum(wn * r[ok])),
                                 float(math.sqrt(np.sum((wn * e[ok]) ** 2)))))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"bib_folded_ratios{suffix}.csv", "w") as f:
        f.write(f"# BIB spectrum: {spec_path.name}\n")
        f.write("material,config,observable,weighting,folded_ratio_to_FLUKA,err\n")
        for mat, cfg, _, obs, wname, v, err in rows:
            f.write(f"{mat},{cfg},{obs},{wname},{v:.4f},{err:.4f}\n")
    for wname in ("count", "energy"):
        print(f"\n=== BIB {wname}-weighted ratio to FLUKA ({spec_path.name})")
        for mat in ("W", "BPE"):
            for _, cfg, label, *_ in CONFIGS:
                sel = [x for x in rows if x[0] == mat and x[1] == cfg and x[4] == wname]
                if sel:
                    print(f"  {mat:3s} {label:40s} " + "  ".join(f"{o}: {v:.3f}±{err:.3f}" for _, _, _, o, _, v, err in sel))
    plot(rows, spec_path, suffix)


XMAX = 1.45   # ratios above this are drawn as labelled arrows at the edge


def plot(rows, spec_path, suffix):
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.2), sharex=True)
    for i, mat in enumerate(("W", "BPE")):
        for j, wname in enumerate(("count", "energy")):
            ax = axes[i, j]
            y = np.arange(len(OBS))[::-1]
            for k, (_, cfg, label, col, mk) in enumerate(CONFIGS):
                sel = {x[3]: (x[5], x[6]) for x in rows if x[0] == mat and x[1] == cfg and x[4] == wname}
                if not sel:
                    continue
                off = (k - (len(CONFIGS) - 1) / 2) * 0.22
                v = np.array([sel[o][0] for o, _ in OBS])
                e = np.array([sel[o][1] for o, _ in OBS])
                inside = v <= XMAX
                ax.errorbar(v[inside], (y + off)[inside], xerr=e[inside], fmt=mk, color=col, markersize=7,
                            capsize=2, label=label)
                for vv, yy in zip(v[~inside], (y + off)[~inside]):   # off-scale: arrow + value
                    ax.annotate(f"{vv:.2f}", xy=(XMAX, yy), xytext=(XMAX - 0.12, yy), color=col, fontsize=8,
                                va="center", annotation_clip=False,
                                arrowprops=dict(arrowstyle="->", color=col))
            ax.axvline(1, color="#777777", linestyle="--", linewidth=1)
            ax.set_xlim(0.6, XMAX)
            ax.set_yticks(y, [t for _, t in OBS])
            ax.set_title(f"{'Tungsten, 50 cm' if mat == 'W' else 'BPE, 10.5 cm'} -- BIB {wname}-weighted",
                         fontsize=10)
            ax.grid(True, axis="x", color="#e5e5e5", linewidth=0.6)
            ax.spines[["top", "right"]].set_visible(False)
    for ax in axes[1]:
        ax.set_xlabel("Folded ratio to FLUKA")
    # one entry per configuration, from whichever panel has it (v114m may lack W)
    seen = {}
    for ax in axes.flat:
        for h, lab in zip(*ax.get_legend_handles_labels()):
            seen.setdefault(lab, h)
    fig.legend(list(seen.values()), list(seen), loc="upper center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, 1.02))
    note = "PROVISIONAL spectrum (read by eye from plot)" if "digitized" in spec_path.name else spec_path.name
    fig.text(0.99, -0.01, f"BIB neutron spectrum: {note}", ha="right", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(OUT / f"bib_folded_ratios{suffix}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
