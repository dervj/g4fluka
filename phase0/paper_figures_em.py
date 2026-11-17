#!/usr/bin/env python3
"""
paper_figures_em.py -- publication figures for the photon-beam (EM shower /
photonuclear) part of the paper: standalone FLUKA 4-5.2 vs Geant4 11.4.2 +
FLUKA.CERN interface in the unified configuration WITH FLUKA photonuclear
through the interface (G4FLUKA_PHOTONUC=fluka, capture fix PR #119, frozen
binary binaries/g4fluka114u; campaign pnfluka_v114p, run_pnfluka_local.sh).

Same conventions as paper_figures.py (imported for style): FLUKA black dashed
/ open diamonds, the paper's Geant4 + interface configuration blue solid /
filled circles; no titles; off-scale points as labelled arrows. Photon beams
only: in W an electron beam's neutrons are those of a 1 GeV photon beam
(electronuclear <1% of vertex neutrons), and the swap does not act on e±.

Outputs in results/paper/ (PDF + PNG):
  em_photonuclear_swap  ratio to FLUKA vs photon energy, W | BPE: photonuclear
                        interactions and neutrons produced, for Geant4's own
                        photonuclear (campaign photonuc_v114p, mechanism arm,
                        grey) and FLUKA photonuclear through the interface
  em_depth_profile      (1/E0) dE/dz vs depth, gamma 50/200/1000 MeV, W and
                        BPE rows, ratio panels
  em_neutron_leakage    neutrons leaving the slab (all faces), E dN/dE per
                        primary, gamma 50/200/1000 MeV, W and BPE rows
  em_summary.csv        the single numbers for the text table (energy
                        deposited, BPE photon / e± current, source terms)

--native (D15, paper/BASELINE_ARM_HANDOFF.md) adds the swap-ready Geant4
baseline (campaign photonuc_v114b, native_v114p: stock FTFP_BERT_HP and
Geant4 photonuclear, with NRESP71, the PR #119 capture fix and prompt
scoring), orange as paper_figures.py's NATIVE, and writes *_native outputs
(em_summary_native.csv: the baseline's numbers).

--mats=W (or --mats=BPE) draws the three figures for that material only and
adds "_W" ("_BPE") to their names, after the *_native suffix; the default
draws both materials as before. The summary table always covers both. The photonuclear ladder is
then baseline -> Geant4 photonuclear with the interface (hadron inelastic
swapped) -> FLUKA photonuclear through the interface.

Inputs: results/{photonuc_v114p,pnfluka_v114p}/analysis/{pn_source,slab}.csv
(analyze_emshower.py --campaign=...), the pnfluka_v114p G4 jobs and the
photonuc flukapn FLUKA jobs.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 paper_figures_em.py [--native]
"""
import csv
import math
import os
import sys

import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

import analyze_photonuc as ap
import analyze_wave2 as aw
import paper_figures as pf   # rcParams, tidy, save, clip_errorbar, OUT

RES = aw.RESULTS
SWAP_CAMP, SWAP_CFG = "pnfluka_v114p", "allhad_c0h0_v114p"
STOCK_CAMP = "photonuc_v114p"
BASE_CAMP, BASE_CFG = "photonuc_v114b", "native_v114p"
NATIVE = "--native" in sys.argv
_MARG = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--mats=")), "W,BPE")
MATS = tuple(m for m in ("W", "BPE") if m in _MARG.split(","))
if not MATS:
    sys.exit("--mats takes W, BPE or W,BPE")
SUFFIX = ("_native" if NATIVE else "") + ("" if len(MATS) == 2 else "_" + MATS[0])
FLUKA_CAMP, FLUKA_CFG = "photonuc", "flukapn"
ENERGIES = (15.0, 50.0, 200.0, 1000.0)
PROFILE_ENERGIES = (50.0, 200.0, 1000.0)
THICK = {"W": 50.0, "BPE": 10.5}
MAT = pf.MAT
FLUKA_ST = pf.STYLE[pf.REF]
SWAP_ST = dict(pf.STYLE[pf.UNIFIED], label="Geant4 11.4.2 + FLUKA.CERN interface (FLUKA photonuclear)")
STOCK_ST = dict(label="Geant4 11.4.2 + FLUKA.CERN interface (Geant4 photonuclear)",
                color="#8c8b86", marker="s", ls=":", mfc="white")
BASE_ST = dict(pf.STYLE[pf.NATIVE])
RATIO_LIM = (0.85, 1.15)     # depth-profile ratio panels
MAX_REL_ERR = 0.10           # depth-profile ratio bins with a larger relative error are not drawn
LEAK_MAX_REL_ERR = 0.25      # leakage-spectrum ratio bins: as paper_figures.py's spectra
# depth-profile merging, in whole scoring bins (300 per slab: W 0.167 cm,
# BPE 0.035 cm): (first bin, last bin, bins merged) -- W keeps full resolution
# over the shower (0-5 cm) and merges the statistics-limited tail
DEPTH_MERGE = {"W": ((0, 30, 1), (30, 90, 3), (90, 300, 15)), "BPE": ((0, 300, 3),)}
LEAK_REBIN = {"W": 2, "BPE": 4}
LEAK_XLIM = {"W": (1e-7, 1.0), "BPE": (1e-9, 1.0)}
LEAK_TICKS = {"W": (1e-6, 1e-4, 1e-2), "BPE": (1e-8, 1e-6, 1e-4, 1e-2)}


def grid_top():
    """Top of the panel grid: matplotlib's default for two material rows;
    lower for one row, so the legend (three lines with the baseline arm)
    clears the panels. Set (2026-11-17) to leave ~0.1 inch between the legend
    and the panels of the 3.3 inch single-row figure; was 0.74 / 0.84, which
    left an empty band."""
    if len(MATS) == 2:
        return None
    return 0.81 if NATIVE else 0.89


def arrow_errorbar(ax, x, y, err, lim, st, slot=0):
    """pf.clip_errorbar with short arrows hugging the panel edge, labels
    beside the arrow, so they cannot land on in-range points; slot stacks
    the labels of arms that are off-scale at the same energy."""
    x, y, err = map(np.asarray, (x, y, err))
    inside = (y >= lim[0]) & (y <= lim[1])
    ax.errorbar(x[inside], y[inside], yerr=err[inside], fmt=st["marker"], color=st["color"],
                mfc=st["mfc"] or st["color"], markersize=4.5, elinewidth=0.9, capsize=1.5,
                linestyle="none", label=st["label"])
    span = lim[1] - lim[0]
    for xx, yy in zip(x[~inside], y[~inside]):
        top = yy > lim[1]
        edge = lim[1] if top else lim[0]
        tail = edge - 0.10 * span if top else edge + 0.10 * span
        ax.annotate("", xy=(xx, edge), xytext=(xx, tail),
                    arrowprops=dict(arrowstyle="->", color=st["color"], linewidth=0.8))
        step = (0.065 if top else -0.065) * span
        ax.text(xx * 1.10, (edge + tail) / 2 - slot * step, f"{yy:.2f}",
                color=st["color"], fontsize=6.5, ha="left", va="center")


def pn_rows(camp):
    out = {}
    with open(RES / camp / "analysis" / "pn_source.csv") as f:
        for r in csv.DictReader(f):
            if r["sample"] == "G4 11.4.2" and r["particle"] == "gamma":
                out[(r["material"], float(r["E_MeV"]), r["quantity"])] = (float(r["ratio_to_FLUKA"]),
                                                                          float(r["ratio_err"]))
    return out


def slab_rows(camp):
    with open(RES / camp / "analysis" / "slab.csv") as f:
        return {(r["material"], r["particle"], float(r["E_MeV"]), r["observable"]): r for r in csv.DictReader(f)}


# ------------------------------------------------------------ figure 1
def photonuclear_swap():
    arms = ([(pn_rows(BASE_CAMP), BASE_ST)] if NATIVE else []) + [(pn_rows(STOCK_CAMP), STOCK_ST),
                                                                   (pn_rows(SWAP_CAMP), SWAP_ST)]
    rows = (("int", "Photonuclear\ninteractions"), ("vn", "Neutrons\nproduced"))
    lims = {"W": (0.72, 1.14), "BPE": (0.84, 1.30)}
    fig, axes = plt.subplots(2, len(MATS), figsize=(7.0 if len(MATS) == 2 else 4.6, 4.0), sharex=True,
                             squeeze=False)
    for col, mat in enumerate(MATS):
        for row, (q, name) in enumerate(rows):
            ax = axes[row, col]
            for k, (d, st) in enumerate(arms):
                pts = [(e, *d[(mat, e, q)]) for e in ENERGIES if (mat, e, q) in d]
                x, y, err = map(np.array, zip(*pts))
                arrow_errorbar(ax, x * 1.06 ** (k - (len(arms) - 1) / 2), y, err, lims[mat], st, slot=k)
            ax.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--", zorder=0)
            ax.set_ylim(*lims[mat])
            ax.set_xscale("log")
            ax.set_xlim(9, 1700)
            pf.tidy(ax)
            if col == 0:
                ax.set_ylabel(f"{name}\nGeant4 / FLUKA")
            if row == 0:
                ax.set_title(MAT[mat])
    for ax in axes[-1]:
        ax.set_xlabel("Photon beam energy [MeV]")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=1, frameon=False, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(rect=(0, 0, 1, 0.93), h_pad=0.4)
    pf.save(fig, "em_photonuclear_swap" + SUFFIX)


# ------------------------------------------------------------ figure 2
def depth_profiles(g4, fl, base=None):
    fig = plt.figure(figsize=(7.0, 2.8 * len(MATS) + (0.0 if len(MATS) == 2 else 0.5)))
    outer = fig.add_gridspec(len(MATS), len(PROFILE_ENERGIES), hspace=0.24, wspace=0.12, top=grid_top())
    for r, mat in enumerate(MATS):
        for c, e in enumerate(PROFILE_ENERGIES):
            inner = outer[r, c].subgridspec(2, 1, height_ratios=[2.2, 1], hspace=0.05)
            ax = fig.add_subplot(inner[0])
            axr = fig.add_subplot(inner[1], sharex=ax)
            curves = {}
            for key, data, cfg in (("g4", g4, SWAP_CFG), ("fl", fl, FLUKA_CFG),
                                   *((("base", base, BASE_CFG),) if base else ())):
                samples = data[(mat, e, cfg)]
                zlo = np.asarray(samples[0][1]["Edep"][0]) + THICK[mat]
                arr = np.array([p["Edep"][2] for _, p in samples])
                sedges = np.append(zlo, zlo[-1] + (zlo[1] - zlo[0]))
                cuts = [i for a, b, k in DEPTH_MERGE[mat] for i in range(a, b, k)] + [len(zlo)]
                edges = sedges[cuts]
                summed = np.add.reduceat(arr, cuts[:-1], axis=1)
                norm = np.diff(edges) * (e / 1000.0)
                m = summed.mean(axis=0) / norm
                err = summed.std(axis=0, ddof=1) / math.sqrt(len(summed)) / norm
                curves[key] = (edges, m, err)
            edges, fm, fe = curves["fl"]
            ax.stairs(fm, edges, color=FLUKA_ST["color"], linestyle=FLUKA_ST["ls"], linewidth=1.1)
            for key, st in ((("base", BASE_ST),) if base else ()) + (("g4", SWAP_ST),):
                _, gm, ge = curves[key]
                ax.stairs(gm, edges, color=st["color"], linestyle=st["ls"], linewidth=1.1)
                with np.errstate(divide="ignore", invalid="ignore"):
                    rr = gm / fm
                    re_ = rr * np.sqrt((ge / gm) ** 2 + (fe / fm) ** 2)
                    ok = (re_ / rr <= MAX_REL_ERR) & np.isfinite(rr)
                rr = np.where(ok, rr, np.nan)
                axr.stairs(np.clip(rr, *RATIO_LIM), edges, color=st["color"], linestyle=st["ls"], linewidth=1.0)
                axr.fill_between(edges, np.append(rr - re_, np.nan), np.append(rr + re_, np.nan), step="post",
                                 color=st["color"], alpha=0.2, linewidth=0)
            top = np.nanmax(fm)
            if mat == "W":
                ax.set_yscale("log")
                ax.set_ylim(top * 1e-7, top * 8)
            else:
                ax.set_ylim(0, top * 1.25)
                # no "0" label: it would sit on the ratio panel's "G4 / FLUKA" (2026-11-17)
                ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=5, prune="lower"))
            ax.set_xlim(0, THICK[mat])
            axr.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--")
            axr.set_ylim(*RATIO_LIM)
            for a in (ax, axr):
                pf.tidy(a)
            ax.tick_params(labelbottom=False)
            ax.text(0.96, 0.95, f"{MAT[mat]}, γ {e:g} MeV", transform=ax.transAxes, va="top", ha="right",
                    fontsize=8)
            if c == 0:
                ax.set_ylabel(r"$(1/E_0)\,dE/dz$ [cm$^{-1}$]")
                axr.set_ylabel("G4 / FLUKA")
            else:
                ax.tick_params(labelleft=False)
                axr.tick_params(labelleft=False)
            if r == len(MATS) - 1:
                axr.set_xlabel("Depth [cm]")
    sts = (FLUKA_ST, *((BASE_ST,) if base else ()), SWAP_ST)
    handles = [plt.Line2D([], [], color=s["color"], linestyle=s["ls"], linewidth=1.3) for s in sts]
    fig.legend(handles, [s["label"] for s in sts], loc="upper center", ncol=2 if len(sts) < 3 else 1,
               frameon=False, bbox_to_anchor=(0.5, 1.0 if base else 0.99))
    pf.save(fig, "em_depth_profile" + SUFFIX)


# ------------------------------------------------------------ figure 3
def leak_samples(dirs, code):
    """Per-sample neutrons leaving the slab (all faces) per primary per bin:
    one sample per G4 seed, one per FLUKA cycle."""
    paths = [p for d in dirs for p in ap.files(d, "leak")]
    out, bins = [], None
    for p in paths:
        tot, nev, _ = ap.read_files([p], "leak")
        if not nev:
            continue
        b = sorted({(k[1], k[2]) for k in tot})
        bins = bins or b
        out.append(np.array([sum(tot.get((f, lo, hi), [0.0])[0] for f in range(3)) for lo, hi in bins]) / nev)
    lo, hi = map(np.array, zip(*bins))
    return lo, hi, np.array(out)


def rebin(lo, hi, arr, k):
    n = len(lo) // k * k
    return lo[:n:k], hi[k - 1:n:k], arr[:, :n].reshape(arr.shape[0], -1, k).sum(axis=2)


def neutron_leakage():
    groups = ap.groups_for(SWAP_CAMP, ref=FLUKA_CAMP)
    bgroups = ap.groups_for(BASE_CAMP, ref=FLUKA_CAMP) if NATIVE else {}
    fig = plt.figure(figsize=(7.0, 2.8 * len(MATS) + (0.0 if len(MATS) == 2 else 0.5)))
    outer = fig.add_gridspec(len(MATS), len(PROFILE_ENERGIES), hspace=0.24, wspace=0.12, top=grid_top())
    for r, mat in enumerate(MATS):
        for c, e in enumerate(PROFILE_ENERGIES):
            g = groups[(mat, "gamma", e)]
            inner = outer[r, c].subgridspec(2, 1, height_ratios=[2.2, 1], hspace=0.05)
            ax = fig.add_subplot(inner[0])
            axr = fig.add_subplot(inner[1], sharex=ax)
            curves = {}
            src = [("g4", g[SWAP_CFG]), ("fl", g["FLUKA"])]
            if NATIVE:
                src.append(("base", bgroups[(mat, "gamma", e)][BASE_CFG]))
            for key, dirs in src:
                lo, hi, arr = rebin(*leak_samples(dirs, key), LEAK_REBIN[mat])
                n = arr.shape[0]
                m, err = arr.mean(axis=0), arr.std(axis=0, ddof=1) / math.sqrt(n)
                leth = np.log(hi / lo)
                curves[key] = (lo, hi, m / leth, err / leth)
            lo, hi, fm, fe = curves["fl"]
            edges = np.append(lo, hi[-1])
            ax.stairs(fm, edges, color=FLUKA_ST["color"], linestyle=FLUKA_ST["ls"], linewidth=1.1)
            for key, st in ((("base", BASE_ST),) if NATIVE else ()) + (("g4", SWAP_ST),):
                _, _, gm, ge = curves[key]
                ax.stairs(gm, edges, color=st["color"], linestyle=st["ls"], linewidth=1.1)
                with np.errstate(divide="ignore", invalid="ignore"):
                    rr = gm / fm
                    re_ = rr * np.sqrt((ge / gm) ** 2 + (fe / fm) ** 2)
                    ok = (re_ / rr <= LEAK_MAX_REL_ERR) & np.isfinite(rr)
                rr = np.where(ok, rr, np.nan)
                axr.stairs(np.clip(rr, 0.5, 1.5), edges, color=st["color"], linestyle=st["ls"], linewidth=1.0)
                axr.fill_between(edges, np.append(rr - re_, np.nan), np.append(rr + re_, np.nan), step="post",
                                 color=st["color"], alpha=0.2, linewidth=0)
            ax.set_xscale("log")
            ax.set_yscale("log")
            top = np.nanmax(fm)
            ax.set_ylim(top * 3e-4, top * 12)
            ax.set_xlim(*LEAK_XLIM[mat])
            axr.set_xticks(LEAK_TICKS[mat])
            axr.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
            axr.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--")
            axr.set_ylim(0.5, 1.5)
            for a in (ax, axr):
                pf.tidy(a)
            ax.tick_params(labelbottom=False)
            ax.text(0.04, 0.95, f"{MAT[mat]}, γ {e:g} MeV", transform=ax.transAxes, va="top", fontsize=8)
            if c == 0:
                ax.set_ylabel(r"$E\,dN/dE$ per photon")
                axr.set_ylabel("G4 / FLUKA")
            else:
                ax.tick_params(labelleft=False)
                axr.tick_params(labelleft=False)
            if r == len(MATS) - 1:
                axr.set_xlabel("Neutron energy [GeV]")
    sts = (FLUKA_ST, *((BASE_ST,) if NATIVE else ()), SWAP_ST)
    handles = [plt.Line2D([], [], color=s["color"], linestyle=s["ls"], linewidth=1.3) for s in sts]
    fig.legend(handles, [s["label"] for s in sts], loc="upper center", ncol=2 if len(sts) < 3 else 1,
               frameon=False, bbox_to_anchor=(0.5, 1.0 if NATIVE else 0.99))
    pf.save(fig, "em_neutron_leakage" + SUFFIX)


# ------------------------------------------------------------ table
def summary_table(camp=SWAP_CAMP, fname="em_summary.csv"):
    swap, slab = pn_rows(camp), slab_rows(camp)
    lines = ["material,E_MeV,observable,ratio,ratio_err"]
    for mat in ("W", "BPE"):
        for e in ENERGIES:
            for q, name in (("int", "photonuclear_interactions"), ("vn", "neutrons_produced"),
                            ("leak_upstream", "neutrons_leaving_upstream")):
                if (mat, e, q) in swap:
                    r, err = swap[(mat, e, q)]
                    lines.append(f"{mat},{e:g},{name},{r:.4f},{err:.4f}")
            for o in ("Edep_total", "curPhot", "curElec"):
                row = slab.get((mat, "gamma", e, o))
                if row and math.isfinite(float(row["ratio"])):
                    lines.append(f"{mat},{e:g},{o},{float(row['ratio']):.4f},{float(row['ratio_err']):.4f}")
    pf.OUT.mkdir(parents=True, exist_ok=True)
    (pf.OUT / fname).write_text("\n".join(lines) + "\n")
    print(f"wrote {pf.OUT / fname}")


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    photonuclear_swap()
    g4, miss = aw.collect(SWAP_CAMP)
    fl, _ = aw.collect(FLUKA_CAMP)
    if miss:
        print(f"{SWAP_CAMP}: {len(miss)} job(s) without usable output skipped")
    base = None
    if NATIVE:
        base, bmiss = aw.collect(BASE_CAMP)
        if bmiss:
            print(f"{BASE_CAMP}: {len(bmiss)} job(s) without usable output skipped")
    depth_profiles(g4, fl, base)
    neutron_leakage()
    summary_table()
    if NATIVE:
        summary_table(BASE_CAMP, "em_summary_native.csv")


if __name__ == "__main__":
    main()
