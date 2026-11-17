#!/usr/bin/env python3
"""
paper_figures.py -- publication figures for the slab comparison: standalone
FLUKA vs Geant4 11.4.2 + FLUKA.CERN interface in the unified configuration
(allhad_c0h0_v114f: capture isotope by the upstream fix, Geant4 PR #119;
prompt scorers; gamma photonNuclear swapped to FLUKA through the interface;
campaign v114f, 10 seeds). The FLUKA reference has the MAIA photonuclear cards
in all materials (flukapn_ref, fluka_pn). Both replaced, on 2026-11-17 (user
decision 2026-11-16: FLUKA photonuclear for every beam), v114p
allhad_c0h0_v114p (Geant4 photonuclear) and wave2+wave2_ext fluka_none (bare
PHOTONUC 1, HYDROGEN only), with no difference beyond statistics:
compare_pnfluka.py. v114p itself superseded v114u + v114u_ext (our
CaptureIsoSelectXS) with none beyond 2 sigma: compare_capfix.py.
Optionally the figures carry the Geant4 11.4.2 baseline as a third arm
(--native): stock FTFP_BERT_HP with everything outside the interface swap matched to the unified
arm (NRESP71, PR #119 capture fix, prompt scorers; campaign v114b, native_v114p,
unified binary, 10 seeds; D15, paper/BASELINE_ARM_HANDOFF.md). It replaced the
plain stock arm (v114n, native_v114u) on 2026-11-16; compare_baseline.py.

Replaces the study figures (analyze_v114.py ratios/matched/version,
plot_wave2.py per-point spectra, fold_bib.py) for the paper. Those carry the
study's history (v114m, the 11.2 arms, the default-settings interface); this
shows only the configurations the paper compares.

One fixed identity per code in every figure, never reassigned:
  FLUKA (reference)          black, open diamonds, dashed steps
  G4 + interface, unified    blue  #2a78d6, filled circles, solid steps
  G4 baseline (FTFP_BERT_HP) orange #eb6834, filled squares, dotted steps
No figure titles (the caption carries them). Native points beyond a panel's
range are drawn as labelled arrows at the edge, so they don't flatten the
interface comparison.

Outputs in results/paper/ (PDF + PNG; suffix _native with --native):
  ratios_vs_energy        ratio to FLUKA vs beam energy, W | BPE columns
  spectra_<particle>      exit spectra E dPhi/dE at three beam energies,
                          W and BPE rows, ratio panels below each
  bib_folded.csv          ratios folded with the BIB_v9 in-time neutron
                          spectrum, energy-weighted (a table for the text;
                          the folded figure was dropped as too dense)
  bib_folded_native       (--native only) that figure, count- and energy-
                          weighted, restored 2026-11-16 to keep on hand

All Geant4 arms are prompt-scored, like the FLUKA reference (no RADDECAY).
An arm may pool campaigns: "v114u+v114u_ext".

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 paper_figures.py [--native]
"""
import math
import os
import sys

import matplotlib
import matplotlib.ticker
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_wave2 as aw  # noqa: E402
import fold_bib as fb  # noqa: E402
import plot_wave2 as pw  # noqa: E402

OUT = aw.RESULTS / "paper"
# flukapn_ref: the wave2+wave2_ext deck with PHOTONUC on all materials (run_case.sh -P),
# cycles per point as the pooled wave2+wave2_ext (W 10, W 1000 MeV 20, BPE 20).
REF = ("flukapn_ref", "fluka_pn")              # was ("wave2+wave2_ext", "fluka_none") before 2026-11-17
UNIFIED = ("v114f", "allhad_c0h0_v114f")       # was ("v114p", "allhad_c0h0_v114p") before 2026-11-17
NATIVE = ("v114b", "native_v114p")   # was ("v114n", "native_v114u") before 2026-11-16 (D15)
STYLE = {  # (campaign, config) -> label, colour, marker, step line style
    REF: dict(label="FLUKA 4-5.2", color="#000000", marker="D", ls="--", mfc="white"),
    UNIFIED: dict(label="Geant4 11.4.2 + FLUKA.CERN interface", color="#2a78d6", marker="o", ls="-", mfc=None),
    NATIVE: dict(label="Geant4 11.4.2 FTFP_BERT_HP", color="#eb6834", marker="s", ls=":", mfc=None),
}
MAT = {"W": "W, 50 cm", "BPE": "BPE, 10.5 cm"}
OBS = [("BdxNeut", "Neutrons exiting"), ("NeutTL_total", "Neutron track length"),
       ("Edep_total", "Energy deposited"), ("BdxPhot", "Photons exiting"),
       ("BdxProt", "Protons exiting")]
SPECTRUM_ENERGIES = (10.0, 100.0, 500.0)   # MeV; per-particle overrides below
SPECTRA = {  # key -> (file stem, axis particle name, beam energies, rebin, lowest GeV shown)
    "BdxNeut": ("neutron", "Neutron", SPECTRUM_ENERGIES, 2, 1e-9),
    "BdxPhot": ("photon", "Photon", (50.0, 200.0, 1000.0), 2, None),   # W photons <=10 MeV are noise
    "BdxProt": ("proton", "Proton", (50.0, 200.0, 500.0), 2, None),
}
RATIO_LIM = (0.5, 1.5)      # spectrum ratio panels
MAX_REL_ERR = 0.25          # ratio bins with a larger relative error are not drawn

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.linewidth": 0.8,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "mathtext.fontset": "dejavusans", "savefig.dpi": 300,
})


def tidy(ax):
    ax.grid(True, which="major", color="#e8e8e8", linewidth=0.5)
    ax.set_axisbelow(True)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {OUT / name}.pdf")


class Data:
    """Samples per campaign; get() keys by (campaigns, config) arm, pooling
    the samples of "+"-joined campaigns."""

    def __init__(self, arms):
        self.camps = {}
        for camp in {c for a in arms for c in a[0].split("+")}:
            d, missing = aw.collect(camp)
            if missing:
                print(f"{camp}: {len(missing)} job(s) without usable output skipped")
            self.camps[camp] = d

    def get(self, arm, mat, e):
        return sum((self.camps[c].get((mat, e, arm[1]), []) for c in arm[0].split("+")), [])

    def grid(self, mat):
        return sorted({k[1] for c in REF[0].split("+") for k in self.camps[c]
                       if k[0] == mat and k[2] == REF[1]})


def ratio_points(data, arm, mat, obs):
    pts = []
    for e in data.grid(mat):
        num, den = data.get(arm, mat, e), data.get(REF, mat, e)
        if not num or not den:
            continue
        r, err = aw.ratio(aw.mean_err([s[obs] for s, _ in num]), aw.mean_err([s[obs] for s, _ in den]))
        if math.isfinite(r):
            pts.append((e, r, err if math.isfinite(err) else 0.0))
    return pts


def clip_errorbar(ax, x, y, err, lim, st, pending=None, obstacles=None, **kw):
    """errorbar for in-range points; arrows with the value for those outside lim.
    With pending/obstacles (lists), the off-scale labels are queued in pending
    and the in-range points (with error bars) recorded in obstacles, for
    place_arrow_labels() once every arm is drawn."""
    x, y, err = map(np.asarray, (x, y, err))
    inside = (y >= lim[0]) & (y <= lim[1])
    ax.errorbar(x[inside], y[inside], yerr=err[inside], fmt=st["marker"], color=st["color"],
                mfc=st["mfc"] or st["color"], markersize=4.5, elinewidth=0.9, capsize=1.5,
                linestyle="none", label=st["label"], **kw)
    if obstacles is not None:
        obstacles += [(xx, yy - ee, yy + ee) for xx, yy, ee in zip(x[inside], y[inside], err[inside])]
    if pending is not None:
        pending += [(xx, yy, st) for xx, yy in zip(x[~inside], y[~inside])]
        return
    span = lim[1] - lim[0]
    for i, (xx, yy) in enumerate(zip(x[~inside], y[~inside])):
        top = yy > lim[1]
        edge = lim[1] if top else lim[0]
        d = (0.14 if i % 2 == 0 else 0.30) * span   # alternate so neighbours' labels don't collide
        ax.annotate(f"{yy:.2f}", xy=(xx, edge), xytext=(xx, edge - d if top else edge + d),
                    color=st["color"], fontsize=6.5, ha="center", va="center",
                    arrowprops=dict(arrowstyle="->", color=st["color"], linewidth=0.8))


def place_arrow_labels(ax, pending, obstacles, lim):
    """Arrows at the panel edge for off-scale points, each value label at the
    first distance from the edge whose text clears every in-range point (and
    error bar) and every label already placed at nearby energies."""
    span = lim[1] - lim[0]
    half = 0.055 * span                          # half the label height
    placed = []
    for xx, yy, st in sorted(pending, key=lambda t: t[0]):
        top = yy > lim[1]
        edge = lim[1] if top else lim[0]
        for d in (0.14, 0.30, 0.46, 0.22, 0.38, 0.54):
            ly = edge - d * span if top else edge + d * span
            hit = any(abs(math.log10(xx / ox)) < 0.13 and lo - half < ly < hi + half for ox, lo, hi in obstacles)
            hit |= any(abs(math.log10(xx / px)) < 0.45 and abs(ly - py) < 2 * half for px, py in placed)   # label ~0.31 dec wide
            if not hit:
                break
        else:
            ly = edge - 0.14 * span if top else edge + 0.14 * span
        placed.append((xx, ly))
        ax.annotate(f"{yy:.2f}", xy=(xx, edge), xytext=(xx, ly), color=st["color"], fontsize=6.5,
                    ha="center", va="center", arrowprops=dict(arrowstyle="->", color=st["color"], linewidth=0.8))


def ratios_vs_energy(data, arms, suffix):
    g4 = [a for a in arms if a != REF]
    fig, axes = plt.subplots(len(OBS), 2, figsize=(7.0, 1.55 * len(OBS) + 0.6), sharex=True)
    for col, mat in enumerate(("W", "BPE")):
        for row, (obs, name) in enumerate(OBS):
            ax = axes[row, col]
            # the y range follows the interface; other arms are clipped with arrows
            base = ratio_points(data, UNIFIED, mat, obs)
            lo = min([p[1] - min(p[2], 0.05) for p in base] + [0.97])
            hi = max([p[1] + min(p[2], 0.05) for p in base] + [1.03])
            pad = 0.15 * (hi - lo)
            lim = (lo - pad, hi + pad)
            pending, obstacles = [], []
            for k, arm in enumerate(g4):
                pts = ratio_points(data, arm, mat, obs)
                if not pts:
                    continue
                x, y, err = map(np.array, zip(*pts))
                x = x * 1.07 ** (k - (len(g4) - 1) / 2)   # nudge so error bars don't overlap
                clip_errorbar(ax, x, y, err, lim, STYLE[arm], pending=pending, obstacles=obstacles)
            place_arrow_labels(ax, pending, obstacles, lim)
            ax.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--", zorder=0)
            ax.set_ylim(*lim)
            ax.set_xscale("log")
            ax.set_xlim(0.06, 1700)
            tidy(ax)
            if col == 0:
                ax.set_ylabel(f"{name}\nGeant4 / FLUKA")
            if row == 0:
                ax.set_title(MAT[mat])
    for ax in axes[-1]:
        ax.set_xlabel("Incident neutron energy [MeV]")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(g4), frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.97), h_pad=0.4)
    save(fig, f"ratios_vs_energy{suffix}")


def spectra(data, arms, suffix):
    for key, (stem, pname, energies, rebin, xmin) in SPECTRA.items():
        fig = plt.figure(figsize=(7.0, 6.2))
        outer = fig.add_gridspec(2, len(energies), hspace=0.22, wspace=0.12)
        drawn = False
        for r, mat in enumerate(("W", "BPE")):
            for c, e in enumerate(energies):
                inner = outer[r, c].subgridspec(2, 1, height_ratios=[2.2, 1], hspace=0.05)
                ax = fig.add_subplot(inner[0])
                axr = fig.add_subplot(inner[1], sharex=ax)
                if not data.get(REF, mat, e):
                    ax.set_axis_off()
                    axr.set_axis_off()
                    continue
                curves = {}
                for arm in arms:
                    s = data.get(arm, mat, e)
                    if s:
                        curves[arm] = pw.stats(s, f"spec:{key}", rebin=rebin)
                flo, fhi, fm, fe = curves[REF]
                mid = np.sqrt(flo * fhi)
                top = 0.0
                for arm, (lo, hi, m, err) in curves.items():
                    st = STYLE[arm]
                    ax.stairs(m * mid, np.append(lo, hi[-1]), color=st["color"], linestyle=st["ls"],
                              linewidth=1.1, label=st["label"])
                    top = max(top, (m * mid).max())
                    if arm == REF:
                        continue
                    rr, re_ = pw.ratio_band((m, err), (fm, fe))
                    with np.errstate(divide="ignore", invalid="ignore"):
                        ok = (re_ / rr <= MAX_REL_ERR) & np.isfinite(rr)
                    rr = np.where(ok, rr, np.nan)
                    axr.stairs(np.clip(rr, *RATIO_LIM), np.append(lo, hi[-1]), color=st["color"],
                               linestyle=st["ls"], linewidth=1.0)
                    axr.fill_between(np.append(lo, hi[-1]), np.append(rr - re_, np.nan),
                                     np.append(rr + re_, np.nan), step="post",
                                     color=st["color"], alpha=0.2, linewidth=0)
                drawn = drawn or top > 0
                ax.set_xscale("log")
                ax.set_yscale("log")
                if top > 0:
                    ax.set_ylim(top * 3e-4, top * 12)   # headroom for the panel label
                nz = np.nonzero(fm)[0]
                if nz.size:
                    ax.set_xlim(xmin or flo[nz[0]], fhi[nz[-1]] * 1.5)
                axr.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--")
                axr.set_ylim(*RATIO_LIM)
                for a in (ax, axr):
                    tidy(a)
                axr.xaxis.set_major_locator(matplotlib.ticker.LogLocator(numticks=4))
                axr.xaxis.set_minor_locator(matplotlib.ticker.LogLocator(subs="auto", numticks=12))
                axr.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
                ax.tick_params(labelbottom=False)
                ax.text(0.04, 0.95, f"{MAT[mat]}, {e:g} MeV", transform=ax.transAxes, va="top", fontsize=8)
                if c == 0:
                    ax.set_ylabel(r"$E\,d\Phi/dE$ [cm$^{-2}$]")
                    axr.set_ylabel("G4 / FLUKA")
                else:
                    ax.tick_params(labelleft=False)
                    axr.tick_params(labelleft=False)
                if r == 1:
                    axr.set_xlabel(f"{pname} energy [GeV]")
        if not drawn:
            plt.close(fig)
            continue
        handles = [plt.Line2D([], [], color=STYLE[a]["color"], linestyle=STYLE[a]["ls"], linewidth=1.3)
                   for a in arms]
        fig.legend(handles, [STYLE[a]["label"] for a in arms], loc="upper center", ncol=len(arms),
                   frameon=False, bbox_to_anchor=(0.5, 0.99))
        save(fig, f"spectra_{stem}{suffix}")


def bib_folded(data, arms, suffix):
    """Energy-weighted BIB folding as a table (CSV + stdout), one row per
    material and observable, one column pair per Geant4 arm."""
    spec = fb.load_spectrum(fb.DEFAULT_SPECTRUM)
    g4 = [a for a in arms if a != REF]
    lines = ["material,observable," + ",".join(f"{a[1]},{a[1]}_err" for a in g4)]
    for mat in ("W", "BPE"):
        g = data.grid(mat)
        w = fb.weights(g, spec, True)
        w = w / w.sum()
        for o, name in OBS:
            cells = []
            for arm in g4:
                pts = {p[0]: p[1:] for p in ratio_points(data, arm, mat, o)}
                if len(pts) < len(g):
                    cells += ["", ""]
                    continue
                r = np.array([pts[e][0] for e in g])
                err = np.array([pts[e][1] for e in g])
                cells += [f"{np.sum(w * r):.3f}", f"{math.sqrt(np.sum((w * err) ** 2)):.3f}"]
            lines.append(f"{mat},{o}," + ",".join(cells))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"bib_folded{suffix}.csv").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def bib_folded_plot(data, arms, suffix):
    """The BIB-weighted ratios as a figure, count- and energy-weighted panels
    (restored 2026-11-16 from b5ce7d3; the paper uses the table, bib_folded())."""
    spec = fb.load_spectrum(fb.DEFAULT_SPECTRUM)
    g4 = [a for a in arms if a != REF]
    obs = [o for o in OBS if o[0] != "BdxProt"]
    xlim = (0.85, 1.15)
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.4), sharey=True)
    rows = [(mat, o, name) for mat in ("W", "BPE") for o, name in obs]
    y = np.arange(len(rows))[::-1].astype(float)
    y[len(obs):] -= 0.6   # gap between the materials
    for ax, wname in zip(axes, ("count", "energy")):
        for k, arm in enumerate(g4):
            vals = []
            for mat, o, _ in rows:
                g = data.grid(mat)
                pts = dict((p[0], p[1:]) for p in ratio_points(data, arm, mat, o))
                if len(pts) < len(g):
                    vals.append((np.nan, 0.0))
                    continue
                r = np.array([pts[e][0] for e in g])
                err = np.array([pts[e][1] for e in g])
                w = fb.weights(g, spec, wname == "energy")
                w = w / w.sum()
                vals.append((float(np.sum(w * r)), float(math.sqrt(np.sum((w * err) ** 2)))))
            v, e = map(np.array, zip(*vals))
            off = (k - (len(g4) - 1) / 2) * 0.22
            st = STYLE[arm]
            ok = np.isfinite(v)
            inside = ok & (v >= xlim[0]) & (v <= xlim[1])
            ax.errorbar(v[inside], (y - off)[inside], xerr=e[inside], fmt=st["marker"], color=st["color"],
                        mfc=st["mfc"] or st["color"], markersize=4.5, elinewidth=0.9, capsize=1.5,
                        linestyle="none", label=st["label"])
            for vv, yy in zip(v[ok & ~inside], (y - off)[ok & ~inside]):
                edge = xlim[1] if vv > xlim[1] else xlim[0]
                ty = yy - math.copysign(0.07, off) if off else yy   # arms' labels apart
                ax.annotate(f"{vv:.2f}", xy=(edge, yy), xytext=(edge - math.copysign(0.05, vv - 1), ty),
                            color=st["color"], fontsize=6.5, va="center", ha="center",
                            arrowprops=dict(arrowstyle="->", color=st["color"], linewidth=0.8))
        ax.axvline(1.0, color="#555555", linewidth=0.8, linestyle="--", zorder=0)
        ax.axhline(y[len(obs) - 1] - 0.8, color="#bbbbbb", linewidth=0.6)
        ax.set_xlim(*xlim)
        ax.set_xlabel(f"BIB {wname}-weighted ratio to FLUKA")
        ax.grid(True, axis="x", color="#e8e8e8", linewidth=0.5)
        ax.tick_params(axis="y", length=0, right=False)
    axes[0].set_yticks(y, [f"{mat}: {name.lower()}" for mat, _, name in rows])
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=len(g4), frameon=False, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, f"bib_folded{suffix}")


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    native = "--native" in sys.argv
    arms = [REF, UNIFIED] + ([NATIVE] if native else [])
    data = Data(arms)
    suffix = "_native" if native else ""
    ratios_vs_energy(data, arms, suffix)
    spectra(data, arms, suffix)
    bib_folded(data, arms, suffix)
    if native:   # the figure is kept on hand for the baseline arm only (2026-11-16)
        bib_folded_plot(data, arms, suffix)


if __name__ == "__main__":
    main()
