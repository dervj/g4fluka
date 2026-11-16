#!/usr/bin/env python3
"""
plot_emshower.py -- figures for the EM-shower study (EM_SHOWER.md): Geant4
11.4.2 + FLUKA interface (allhad_c0h0_v114u) against FLUKA 4-5.2, photon and
electron beams on 50 cm W and 10.5 cm BPE. Ratios are G4/FLUKA with the
standard error of the mean.

  em_observables      energy deposited, exiting photon and e± current, per beam
  edep_depth          energy deposited by depth band, per beam
  attenuation         primary-photon mu_G4/mu_FLUKA (narrow beam; W slab track length)
  pn_source           photonuclear interactions and vertex neutrons per beam
  pn_budget           vertex-neutron deficit split by projectile KE band into
                      interaction rate and neutrons per interaction
  pn_multiplicity_W   neutrons per photonuclear interaction in W: <25 MeV band of
                      the 15 MeV beam (FLUKA, 11.4.2, 11.2), and fixed-energy final
                      states at 12 / 50 MeV (11.4.2 vs 11.2, tracking logs)
  vertex_n_spectrum_W photonuclear vertex-neutron KE spectrum in W
  c12_finalstate_BPE  light particles per photonuclear event, 50 MeV photons on BPE
                      (11.4.2 vs 11.2, tracking logs)

Inputs: results/photonuc_v114u/analysis/{slab,pn_source}.csv (analyze_emshower.py
--ctx), attenuation/*.txt (photon_attenuation.py), finalstate/*.log.gz
(pn_finalstate.py), and the PN tallies of photonuc_v114u / photonuc.
Output: results/photonuc_v114u/figures/<name>.{png,pdf}.

    python3 plot_emshower.py [--campaign=photonuc_v114p]

--campaign picks the grid (default photonuc_v114u; photonuc_v114p has the
upstream capture fix, Geant4 PR #119). The local inputs (attenuation/,
finalstate/) stay in photonuc_v114u: they do not involve neutron capture.
"""
import csv
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_photonuc as ap  # noqa: E402
import pn_finalstate as pf  # noqa: E402

HERE = Path(__file__).resolve().parent
CAMPNAME = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--campaign=")), "photonuc_v114u")
CFG = {"photonuc_v114u": "allhad_c0h0_v114u", "photonuc_v114p": "allhad_c0h0_v114p",
       "photonuc_v114b": "native_v114p"}[CAMPNAME]
CAMP = HERE / "results" / CAMPNAME
LOCAL = HERE / "results" / "photonuc_v114u"   # attenuation/, finalstate/
ANA = CAMP / "analysis"
OUT = CAMP / "figures"

POINTS = (("gamma", 15.0), ("gamma", 50.0), ("gamma", 200.0), ("gamma", 1000.0), ("e-", 2000.0), ("e-", 5000.0))
PLABEL = {("gamma", 15.0): "γ 15 MeV", ("gamma", 50.0): "γ 50 MeV", ("gamma", 200.0): "γ 200 MeV",
          ("gamma", 1000.0): "γ 1 GeV", ("e-", 2000.0): "e⁻ 2 GeV", ("e-", 5000.0): "e⁻ 5 GeV"}
MATS = (("W", "Tungsten, 50 cm"), ("BPE", "Borated polyethylene, 10.5 cm"))
# categorical slots in fixed order (reference palette), markers as second encoding
SLOTS = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300")
MARKERS = ("o", "s", "^", "D", "v", "P")
FLUKA_C, G4_C, G4OLD_C = "#000000", "#2a78d6", "#8c8b86"
SUBTITLE = "Geant4 11.4.2 + FLUKA interface (unified configuration) vs FLUKA 4-5.2"


def tidy(ax):
    ax.grid(True, which="major", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def unity(ax, band=None):
    ax.axhline(1, color="#52514e", linewidth=0.8)
    if band:
        ax.axhspan(1 - band, 1 + band, color="#e9e8e4", zorder=0, linewidth=0)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / name}.png/.pdf")


def rows(name):
    with open(ANA / name) as f:
        return list(csv.DictReader(f))


SLAB = {(r["material"], r["particle"], float(r["E_MeV"]), r["observable"]): (float(r["ratio"]), float(r["ratio_err"]))
        for r in rows("slab.csv")}
PN = defaultdict(dict)   # (mat, part, E, sample) -> quantity -> row
for r in rows("pn_source.csv"):
    PN[(r["material"], r["particle"], float(r["E_MeV"]), r["sample"])][r["quantity"]] = r


def point_axis(ax, pts):
    ax.set_xticks(range(len(pts)))
    ax.set_xticklabels([PLABEL[p].replace(" ", "\n", 1) for p in pts], fontsize=9)
    ax.set_xlim(-0.5, len(pts) - 0.5)


# ---------------------------------------------------------------- EM observables
def em_observables():
    series = (("Edep_total", "Energy deposited"), ("curPhot", "Exiting photons (current)"),
              ("curElec", "Exiting e± (current)"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, (mat, title) in zip(axes, MATS):
        n = sum((mat, *p, obs) in SLAB for p in POINTS for obs, _ in series[1:])
        use = series if n else series[:1]
        for i, (obs, label) in enumerate(use):
            x, y, e = [], [], []
            for j, p in enumerate(POINTS):
                if (mat, *p, obs) in SLAB:
                    r, re_ = SLAB[(mat, *p, obs)]
                    x.append(j + (i - (len(use) - 1) / 2) * 0.16)
                    y.append(r)
                    e.append(re_)
            ax.errorbar(x, y, yerr=e, color=SLOTS[i], marker=MARKERS[i], linestyle="none", markersize=7,
                        capsize=2, label=label)
        unity(ax, 0.01)
        point_axis(ax, POINTS)
        ax.set_title(title, fontsize=11)
        tidy(ax)
    axes[0].set_ylabel("Geant4 / FLUKA")
    axes[0].text(0.02, 0.04, "no EM particles exit 50 cm of W", transform=axes[0].transAxes, fontsize=8.5,
                 color="#52514e")
    h, l = axes[1].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.07))
    fig.text(0.5, -0.04, SUBTITLE + ". Grey band: ±1%. Currents: 0.1 MeV-0.5 GeV, downstream face.",
             ha="center", fontsize=8.5, color="#52514e")
    save(fig, "em_observables")


def edep_depth():
    bands = {"W": ("0-0.7", "0.7-1.75", "1.75-3.5", "3.5-7", "7-14", "14-50"),
             "BPE": ("0-1", "1-2.5", "2.5-5", "5-7.5", "7.5-10.5")}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (mat, title) in zip(axes, MATS):
        for i, p in enumerate(POINTS):
            y = [SLAB[(mat, *p, f"Edep_{b}")] for b in bands[mat]]
            x = np.arange(len(y)) + (i - 2.5) * 0.05
            ax.errorbar(x, [v[0] for v in y], yerr=[v[1] for v in y], color=SLOTS[i], marker=MARKERS[i],
                        markersize=6, linewidth=1.6, capsize=2, label=PLABEL[p])
        unity(ax, 0.01)
        ax.set_xticks(range(len(bands[mat])))
        ax.set_xticklabels(bands[mat], fontsize=9)
        ax.set_xlabel("Depth band [cm]")
        ax.set_title(title, fontsize=11)
        tidy(ax)
    axes[0].set_ylabel("Energy deposited, Geant4 / FLUKA")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=6, frameon=False, bbox_to_anchor=(0.5, 1.06))
    fig.text(0.5, -0.04, SUBTITLE + ". Grey band: ±1%.", ha="center", fontsize=8.5, color="#52514e")
    save(fig, "edep_depth")


def attenuation():
    def read(*names):
        pts = []
        for n in names:
            for line in (LOCAL / "attenuation" / n).read_text().splitlines():
                m = re.search(r"([\d.]+) MeV .*mu_G4/mu_FLUKA ([\d.]+) ± ([\d.]+)", line)
                if m:
                    pts.append(tuple(float(g) for g in m.groups()))
        return np.array(sorted(pts)).T

    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    w1 = read("W_1cm_1-15.txt", "W_1cm_50_200.txt")
    axes[0].errorbar(w1[0], w1[1], yerr=w1[2], color=SLOTS[0], marker=MARKERS[0], markersize=7, linewidth=1.6,
                     capsize=2, label="Narrow beam, 1 cm W (transmission)")
    tl = np.array([(e, *SLAB[("W", "gamma", e, "mu_tracklength")]) for e in (15.0, 50.0, 200.0)]).T
    axes[0].errorbar(tl[0], tl[1], yerr=tl[2], color=SLOTS[1], marker=MARKERS[1], markersize=7, linestyle="none",
                     capsize=2, label="50 cm W slab (primary track length)")
    b = read("BPE_50cm.txt")
    axes[1].errorbar(b[0], b[1], yerr=b[2], color=SLOTS[0], marker=MARKERS[0], markersize=7, linewidth=1.6,
                     capsize=2, label="Narrow beam, 50 cm BPE (transmission)")
    for ax, title in zip(axes, ("Tungsten", "Borated polyethylene")):
        unity(ax, 0.01)
        ax.set_xscale("log")
        ax.set_xticks([1, 2, 5, 10, 20, 50, 100, 200, 500])
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_xlabel("Photon energy [MeV]")
        ax.set_title(title, fontsize=11)
        ax.legend(frameon=False, fontsize=8.5, loc="upper right")
        tidy(ax)
    axes[0].set_ylabel("μ Geant4 / μ FLUKA")
    axes[0].set_ylim(0.965, 1.03)
    axes[0].set_xlim(0.8, 300)
    axes[1].set_xlim(10, 600)
    fig.text(0.5, -0.04, "Total attenuation coefficient of the primary photons. " + SUBTITLE + ". Grey band: ±1%.",
             ha="center", fontsize=8.5, color="#52514e")
    save(fig, "attenuation")


# ---------------------------------------------------------- photonuclear source
def pn_source():
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
    for ax, (mat, title) in zip(axes, MATS):
        for i, (q, label) in enumerate((("int", "Photo/electronuclear interactions"), ("vn", "Vertex neutrons"))):
            r = [PN[(mat, *p, "G4 11.4.2")][q] for p in POINTS]
            x = np.arange(len(POINTS)) + (i - 0.5) * 0.16
            ax.errorbar(x, [float(v["ratio_to_FLUKA"]) for v in r], yerr=[float(v["ratio_err"]) for v in r],
                        color=SLOTS[i], marker=MARKERS[i], linestyle="none", markersize=7, capsize=2, label=label)
        unity(ax)
        point_axis(ax, POINTS)
        ax.set_title(title, fontsize=11)
        tidy(ax)
    axes[0].set_ylim(0.7, 1.15)
    axes[1].set_yscale("log")
    axes[1].set_ylim(0.03, 3)
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    axes[0].set_ylabel("Geant4 / FLUKA")
    axes[1].set_ylabel("Geant4 / FLUKA (log)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.07))
    fig.text(0.5, -0.04, "Per primary, whole slab, all projectiles (γ, e±). " + SUBTITLE + ".",
             ha="center", fontsize=8.5, color="#52514e")
    save(fig, "pn_source")


def pn_budget():
    bands = (("<25MeV", "< 25 MeV"), ("25-150MeV", "25-150 MeV"), (">=150MeV", "≥ 150 MeV"))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, (mat, title) in zip(axes, MATS):
        pos, neg = np.zeros(len(POINTS)), np.zeros(len(POINTS))
        x = np.arange(len(POINTS))
        for bi, (bk, bl) in enumerate(bands):
            for part, hatch, alpha in (("rate", "////", 0.45), ("nint", None, 1.0)):
                v = np.zeros(len(POINTS))
                for j, p in enumerate(POINTS):
                    for c in ap.CLASSES:
                        r = PN[(mat, *p, "G4 11.4.2")].get(f"budget_{c}_{bk}")
                        if r:
                            v[j] += float(r["err" if part == "rate" else "ratio_to_FLUKA"])
                bottom = np.where(v >= 0, pos, neg)
                ax.bar(x, v, 0.6, bottom=bottom, color=SLOTS[bi], alpha=alpha, hatch=hatch,
                       edgecolor="white", linewidth=1.0)
                pos += np.where(v >= 0, v, 0)
                neg += np.where(v < 0, v, 0)
        tot = [float(PN[(mat, *p, "G4 11.4.2")]["vn"]["ratio_to_FLUKA"]) - 1 for p in POINTS]
        ax.plot(x, tot, "D", color=FLUKA_C, markersize=7, markeredgecolor="white", label="Total: G4/FLUKA − 1")
        ax.axhline(0, color="#52514e", linewidth=0.8)
        ax.use_sticky_edges = False
        ax.margins(y=0.06)
        point_axis(ax, POINTS)
        ax.set_title(title, fontsize=11)
        tidy(ax)
    axes[0].set_ylabel("Contribution to vertex neutrons G4/FLUKA − 1")
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    h = [Patch(color=SLOTS[i], label=f"Projectile KE {bl}") for i, (_, bl) in enumerate(bands)]
    h += [Patch(facecolor="#8c8b86", edgecolor="white", label="Neutrons per interaction"),
          Patch(facecolor="#8c8b86", alpha=0.45, hatch="////", edgecolor="white", label="Interaction rate"),
          Line2D([], [], marker="D", color=FLUKA_C, linestyle="none", label="Total")]
    fig.legend(handles=h, loc="upper center", ncol=6, frameon=False, bbox_to_anchor=(0.5, 1.07), fontsize=9)
    fig.text(0.5, -0.04, "Each band's contribution = rate part + neutrons-per-interaction part, summed over γ, e⁻, e⁺. "
             + SUBTITLE + ".", ha="center", fontsize=8.5, color="#52514e")
    save(fig, "pn_budget")


def mult_hist(dirs, c=0, b=0, kmax=4):
    m, _, _ = ap.read(dirs, "mult")
    h = np.array([m.get((c, b, k), [0.])[0] for k in range(31)])
    h = np.append(h[:kmax + 1], h[kmax + 1:].sum())
    return h / h.sum()


def log_mult(path, kmax=8):
    cnt = Counter(min(sum(p == "neutron" for p, _ in e["sec"]), kmax + 1) for e in pf.parse(str(path)))
    n = sum(cnt.values())
    return np.array([cnt[k] / n for k in range(kmax + 2)]), n


def pn_multiplicity_W():
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.9), gridspec_kw={"width_ratios": [1, 1, 1.5]})
    g = ap.groups_for(CAMPNAME, ref="photonuc")[("W", "gamma", 15.0)]
    old = ap.groups_for("photonuc")[("W", "gamma", 15.0)]
    samples = (("FLUKA 4-5.2", FLUKA_C, None, g["FLUKA"]),
               ("Geant4 11.4.2", G4_C, None, g[CFG]),
               ("Geant4 11.2.0", G4OLD_C, "////", old["allhad_c0h0"]))
    ax = axes[0]
    for i, (lab, col, hatch, dirs) in enumerate(samples):
        h = mult_hist(dirs)
        ax.bar(np.arange(len(h)) + (i - 1) * 0.27, h, 0.27, color=col if not hatch else "white", hatch=hatch,
               edgecolor=col if hatch else "white", linewidth=0.8, label=lab)
    ax.set_xticks(range(6))
    ax.set_xticklabels(["0", "1", "2", "3", "4", "≥5"])
    ax.set_title("15 MeV beam, photons < 25 MeV\n(production grid)", fontsize=10)
    ax.legend(frameon=False, fontsize=8.5)
    for ax, (e, kmax) in zip(axes[1:], ((12, 3), (50, 8))):
        nev = []
        for i, (ver, col, hatch) in enumerate((("114", G4_C, None), ("112", G4OLD_C, "////"))):
            h, n = log_mult(LOCAL / "finalstate" / f"t{ver}_W{e}.log.gz", kmax)
            lab = f"Geant4 {'11.4.2' if ver == '114' else '11.2.0'}"
            nev.append(n)
            ax.bar(np.arange(len(h)) + (i - 0.5) * 0.36, h, 0.36, color=col if not hatch else "white", hatch=hatch,
                   edgecolor=col if hatch else "white", linewidth=0.8, label=lab)
        ax.set_xticks(range(kmax + 2))
        ax.set_xticklabels([str(k) for k in range(kmax + 1)] + [f"≥{kmax + 1}"])
        ax.set_title(f"{e} MeV photons, single interaction\n(tracking logs, {min(nev)}-{max(nev)} events; no FLUKA)",
                     fontsize=10)
        ax.legend(frameon=False, fontsize=8.5, loc="upper right" if e == 12 else "upper left")
    for ax in axes:
        ax.set_xlabel("Neutrons per photonuclear interaction")
        tidy(ax)
    axes[0].set_ylabel("Fraction of interactions")
    fig.suptitle("Photonuclear neutron multiplicity in tungsten", fontsize=11, y=1.03)
    save(fig, "pn_multiplicity_W")


def nspec(dirs):
    s, nev, _ = ap.read(dirs, "nspec")
    by = defaultdict(float)
    for k, v in s.items():
        by[(k[2], k[3])] += v[0]
    edges = sorted(by)
    lo = np.array([a for a, _ in edges]) * 1e3
    hi = np.array([b for _, b in edges]) * 1e3
    n = np.array([by[k] for k in edges])
    return lo, hi, n, nev


def vertex_n_spectrum_W():
    pts = (("gamma", 15.0), ("e-", 5000.0))
    g = ap.groups_for(CAMPNAME, ref="photonuc")
    fig, axes = plt.subplots(2, 2, figsize=(11, 5.6), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.08})
    for col, p in enumerate(pts):
        ax, axr = axes[0, col], axes[1, col]
        spec = {}
        for lab, c, ls, key in (("FLUKA 4-5.2", FLUKA_C, "--", "FLUKA"), ("Geant4 11.4.2", G4_C, "-", CFG)):
            lo, hi, n, nev = nspec(g[("W", *p)][key])
            y = n / nev / np.log(hi / lo)
            spec[key] = (n, nev)
            ax.step(np.append(lo, hi[-1]), np.append(y, y[-1]), where="post", color=c, linestyle=ls, linewidth=1.8,
                    label=lab)
        (n1, e1), (n0, e0) = spec[CFG], spec["FLUKA"]
        ok = (n0 > 25) & (n1 > 25)
        r = np.where(ok, (n1 / e1) / np.where(n0 > 0, n0 / e0, 1), np.nan)
        rerr = r * np.sqrt(1 / np.maximum(n1, 1) + 1 / np.maximum(n0, 1))
        mid = np.sqrt(lo * hi)
        axr.errorbar(mid, r, yerr=rerr, color=G4_C, marker="o", markersize=4, linestyle="none", capsize=1.5)
        unity(axr)
        axr.axvline(1, color="#8c8b86", linewidth=0.8, linestyle=":")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(0.01, 1000 if p[0] == "e-" else 30)
        axr.set_ylim(0.4, 1.6)
        ax.set_title(f"Tungsten, {PLABEL[p]}", fontsize=11)
        axr.set_xlabel("Neutron kinetic energy at the photonuclear vertex [MeV]")
        ax.legend(frameon=False, fontsize=9)
        tidy(ax)
        tidy(axr)
    axes[0, 0].set_ylabel("Neutrons per primary per unit lethargy")
    axes[1, 0].set_ylabel("Geant4 / FLUKA")
    fig.text(0.5, -0.02, "All photo/electronuclear vertices in the 50 cm W slab. Ratio shown where both codes have > 25 "
             "neutrons per bin. " + SUBTITLE + ".", ha="center", fontsize=8.5, color="#52514e")
    save(fig, "vertex_n_spectrum_W")


def c12_finalstate_BPE():
    kinds = ("neutron", "proton", "deuteron", "triton", "He3", "alpha")
    fig, ax = plt.subplots(figsize=(7, 3.8))
    for i, (ver, col, hatch, lab) in enumerate((("114", G4_C, None, "Geant4 11.4.2"),
                                                ("112", G4OLD_C, "////", "Geant4 11.2.0"))):
        evs = pf.parse(str(LOCAL / "finalstate" / f"t{ver}.log.gz"))
        cnt = Counter(p for e in evs for p, _ in e["sec"])
        three = sum(sorted(p for p, _ in e["sec"]) == ["alpha"] * 3 for e in evs)
        y = [cnt[k] / len(evs) for k in kinds]
        ax.bar(np.arange(len(kinds)) + (i - 0.5) * 0.36, y, 0.36, color=col if not hatch else "white", hatch=hatch,
               edgecolor=col if hatch else "white", linewidth=0.8,
               label=f"{lab}: {len(evs)} events, 3α in {100 * three / len(evs):.0f}%")
    ax.set_xticks(range(len(kinds)))
    ax.set_xticklabels(["n", "p", "d", "t", "³He", "α"])
    ax.set_ylabel("Particles per photonuclear event")
    ax.set_title("50 cm BPE, 50 MeV photons, single photonuclear interaction\n(tracking logs; no FLUKA)", fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    tidy(ax)
    save(fig, "c12_finalstate_BPE")


def main():
    em_observables()
    edep_depth()
    attenuation()
    pn_source()
    pn_budget()
    pn_multiplicity_W()
    vertex_n_spectrum_W()
    c12_finalstate_BPE()


if __name__ == "__main__":
    main()
