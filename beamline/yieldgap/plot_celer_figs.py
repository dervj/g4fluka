#!/usr/bin/env python3
"""plot_celer_figs.py [near-decay arms] [out dir] -- preliminary Celeritas figures, one file each
(CELERITAS_BIB_LOG.md Q29-Q32): celer_slab_celeritas.png, celer_slab_g4_fluka.png, celer_beamline_g4_fluka.png, celer_beamline_celeritas.png, celer_timing.png,
celer_detlat_n.png, celer_detlat_gamma.png (DET_LAT in-time spectra with ratio to FLUKA). Paper colours (phase0/paper_figures.py;
Celeritas green as on the poster).

Sources: slab Celeritas/G4 from phase0/CELERITAS.md (2026-11-18 router validation, 20 seeds n 200 MeV;
2026-11-21 gamma 10 MeV, 20 seeds; 2026-11-23 threshold scan gamma 200 MeV W at 6 MeV, 10 seeds);
slab G4+int/FLUKA ranges from CELERITAS_BIB_LOG.md Q29 (paper grid, claims register N1-N5, P1);
beamline G4+int/FLUKA per decay from Q28 (bibval1, 1680 near + 400 far, unbiased; "near" = decay z >= -50 m, the
files and arms still say "hot"/"cold");
beamline Celeritas from the local runs (analyze_celer.py); timing from Q32 / Q23."""
import os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import analyze_celer as AC

FL, G4, CE = "#000000", "#2a78d6", "#2e8b57"
hot_arms = sys.argv[1] if len(sys.argv) > 1 else "celerS2_hot,celerS_hot"
outdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "celer_analysis")
os.makedirs(outdir, exist_ok=True)
TAG = "PRELIMINARY 2026-12-02"

rng = np.random.default_rng(11)
dec, res = AC.stratum("hot", hot_arms, ["g4_sr1sk15", "bibval1_g4_hot"], ["fl_sron", "bibval1_fluka_hot"], rng)
ndec = len(dec)

# ---- ratio panels. Labels follow phase0/paper_figures.py: "Geant4" = Geant4 11.4.2 + FLUKA.CERN
# interface (unified config); the axis names the ratio; bars are 68% intervals.
X_CG = "Geant4 + Celeritas / Geant4"
X_CF = "Geant4 + Celeritas / FLUKA"
X_GF = "Geant4 / FLUKA"
FOOT = "Geant4 = Geant4 11.4.2 + FLUKA.CERN interface (unified configuration). Error bars: 68% intervals."

slab_celer = [("n 200 MeV, W 50 cm: energy deposition", (1.000, 0.998, 1.002)),
              ("n 200 MeV, W 50 cm: neutron flux", (1.003, 1.000, 1.006)),
              ("n 200 MeV, W 50 cm: exiting neutrons", (1.05, 1.00, 1.10)),
              ("γ 10 MeV, W 50 cm: photoneutron flux", (0.998, 0.978, 1.018)),
              ("γ 200 MeV, W 50 cm: photoneutron flux", (0.989, 0.964, 1.014)),
              ("γ 200 MeV, W 50 cm: energy deposition", (1.000, 1.000, 1.000))]
slab_g4fl = [("n beams: exiting neutrons", (1.00, 0.98, 1.02)),
             ("n beams: neutron track length", (1.00, 0.99, 1.01)),
             ("n beams: energy deposition", (0.99, 0.97, 1.01)),
             ("γ beams, W: photoneutrons", (1.03, 1.00, 1.06))]
bl_g4fl = [("neutron count", (0.99, 0.94, 1.05)), ("photon count", (1.04, 0.93, 1.18)),
           ("total energy", (1.12, 1.00, 1.24)), ("in-time energy", (1.16, 1.01, 1.31))]
QL = (("N_n", "neutron count"), ("N_g", "photon count"), ("all", "total energy"), ("in", "in-time energy"))
bl_cg = [(lab, tuple(res[q][1])) for q, lab in QL]
bl_cf = [(lab, tuple(res[q][2])) for q, lab in QL]


def forest(panels, title, fname, foot=FOOT):
    """panels: list of (rows, xlabel, color, marker, filled, xlim, as_range); rows share the y axis"""
    rows0 = panels[0][0]
    fig, axs = plt.subplots(1, len(panels), figsize=(3.6 + 3.4 * len(panels), 0.42 * len(rows0) + 1.5),
                            sharey=True, squeeze=False)
    yy = -np.arange(len(rows0))
    for ax, (rows, xl, col, mk, filled, xlim, as_range) in zip(axs[0], panels):
        for y, (lab, (v, lo, hi)) in zip(yy, rows):
            if as_range:
                ax.plot([lo, hi], [y, y], color=col, lw=6, alpha=0.6, solid_capstyle="butt")
            else:
                ax.errorbar(v, y, xerr=[[v - lo], [hi - v]], fmt=mk, color=col, mfc=col if filled else "white",
                            ms=5.5, capsize=2.5, lw=1.1)
        ax.axvline(1, color="#555555", lw=0.8, ls="--", zorder=0)
        ax.set_xlim(*xlim); ax.set_xlabel(xl)
        ax.grid(True, axis="x", color="#e8e8e8", lw=0.5)
    axs[0][0].set_yticks(yy); axs[0][0].set_yticklabels([r[0] for r in rows0], fontsize=8.5)
    axs[0][0].set_ylim(yy[-1] - 0.6, 0.6)
    fig.suptitle(title, fontsize=10, x=0.02, ha="left")
    axs[0][-1].text(0.99, 0.01, TAG, transform=axs[0][-1].transAxes, ha="right", va="bottom", fontsize=7, color="#999999")
    fig.text(0.02, -0.02, foot, fontsize=7, color="#444444", va="top")
    fig.tight_layout()
    p = os.path.join(outdir, fname); fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig); print("wrote", p)


forest([(slab_celer, X_CG, CE, "o", True, (0.9, 1.1), False)],
       "Slabs (pencil beam, normal incidence): Celeritas on vs off", "celer_slab_celeritas.png",
       FOOT + " Router threshold: 1.8 MeV (n 200 MeV, γ 10 MeV), 6 MeV (γ 200 MeV).")
forest([(slab_g4fl, X_GF, G4, "s", True, (0.9, 1.1), True)],
       "Slabs (pencil beam, normal incidence): Geant4 vs FLUKA, Celeritas off", "celer_slab_g4_fluka.png",
       "Geant4 = Geant4 11.4.2 + FLUKA.CERN interface (unified configuration). Bars: range over the paper grid "
       "(W and BPE; n 0.1 MeV–1 GeV, γ 15 MeV–1 GeV).")
forest([(bl_g4fl, X_GF, G4, "s", True, (0.6, 1.4), False)],
       "Beamline + nozzles BIB, entries into DET_LAT per muon decay\n2080 paired decays, near and far, unbiased (Celeritas off)",
       "celer_beamline_g4_fluka.png")
forest([(bl_cg, X_CG, CE, "o", True, (0.6, 1.4), False), (bl_cf, X_CF, CE, "D", False, (0.6, 1.4), False)],
       f"Beamline + nozzles BIB, entries into DET_LAT per muon decay\n{ndec} paired near decays (z ≥ −50 m)",
       "celer_beamline_celeritas.png")

# ---- timing
fig, axt = plt.subplots(figsize=(7.5, 3.2))
labs = ["FLUKA 4-5.2", "Geant4 + FLUKA.CERN interface", "+ Celeritas (1 CPU core)", "+ Celeritas on GPU (ceiling)"]
vals = [99.5, 52.7, 47.8, 19.3]
bars = axt.barh(range(4)[::-1], vals, color=[FL, G4, CE, CE], height=0.6)
bars[3].set_hatch("///"); bars[3].set_facecolor("white"); bars[3].set_edgecolor(CE)
axt.errorbar(99.5, 3, xerr=7.2, color="#888888", capsize=3, lw=1)
for i, v in enumerate(vals):
    axt.text(v + (10 if i == 0 else 2), 3 - i, f"{v:.1f} s   (FLUKA ÷ {99.5 / v:.1f})" if i else f"{v:.1f} ± 7.2 s",
             va="center", fontsize=8)
axt.set_yticks(range(4)[::-1]); axt.set_yticklabels(labs, fontsize=8.5)
axt.set_xlim(0, 135); axt.set_xlabel("CPU s per muon decay")
axt.set_title("Beamline + nozzles BIB: CPU time per muon decay (matched settings)", fontsize=10, loc="left")
axt.text(0.99, 0.03, TAG, transform=axt.transAxes, ha="right", va="bottom", fontsize=7, color="#999999")
axt.grid(True, axis="x", color="#e8e8e8", lw=0.5)
fig.text(0.01, -0.13, "Geant4 arms: the same 100 unbiased decays. FLUKA: 100 sampled decays, same node type. "
         "GPU bar: Geant4-side time with the real router\n(Celeritas kills what it is handed); no GPU run yet.",
         fontsize=7, color="#444444")
p = os.path.join(outdir, "celer_timing.png"); fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig); print("wrote", p)

# ---- DET_LAT in-time spectra, one file per species
arms = {"fluka": {}, "g4": {}, "celer": {}}
for a in ["fl_sron", "bibval1_fluka_hot"]: arms["fluka"].update(AC.hits(a))
for a in ["g4_sr1sk15", "bibval1_g4_hot"]: arms["g4"].update(AC.hits(a))
for a in hot_arms.split(","): arms["celer"].update(AC.hits(a))
bins = np.arange(-5, 0.01, 0.5); B = 1000
idx = rng.integers(0, ndec, size=(B, ndec))
for sp, name in (("n", "neutrons"), ("gamma", "photons")):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6, 5), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1], hspace=0.05))
    M = {}
    for k, col, ls, nm in (("fluka", FL, "--", "FLUKA 4-5.2"), ("g4", G4, "-", "Geant4 11.4.2 + FLUKA.CERN interface"),
                           ("celer", CE, "-.", "Geant4 11.4.2 + FLUKA.CERN interface + Celeritas 0.7.0")):
        m = np.zeros((ndec, len(bins) - 1))
        for j, i in enumerate(dec):
            e = [h[1] for h in arms[k].get(i, []) if h[0] == sp and -5 <= h[2] <= 15]
            if e: m[j] = np.histogram(np.log10(e), bins)[0]
        M[k] = m
        a1.stairs(m.mean(0), bins, color=col, ls=ls, lw=1.3, label=nm)
    bf = M["fluka"][idx].mean(1)
    for k, col, ls in (("g4", G4, "-"), ("celer", CE, "-.")):
        with np.errstate(divide="ignore", invalid="ignore"):
            rr = M[k].mean(0) / M["fluka"].mean(0); bs = M[k][idx].mean(1) / bf
            rr = np.where(M["fluka"].sum(0) >= 20, rr, np.nan)
            lo, hi = np.nanpercentile(np.where(np.isfinite(bs), bs, np.nan), [16, 84], axis=0)
        a2.stairs(np.clip(rr, 0, 3), bins, color=col, ls=ls, lw=1.2)
        a2.fill_between(np.repeat(bins, 2)[1:-1], np.repeat(np.clip(lo, 0, 3), 2), np.repeat(np.clip(hi, 0, 3), 2),
                        color=col, alpha=0.15, lw=0)
    a1.set_yscale("log"); a1.legend(fontsize=7.5, loc="upper right" if sp == "n" else "lower left")
    a1.set_ylabel("entries per decay per bin")
    a2.axhline(1, color="#555555", lw=0.8, ls="--"); a2.set_ylim(0, 2.5)
    a2.set_xlabel("log10(kinetic energy / GeV)"); a2.set_ylabel("Geant4 / FLUKA")
    a1.set_title(f"DET_LAT entries in time (−5…15 ns): {name}\n{ndec} paired near decays (z ≥ −50 m)", fontsize=9.5, loc="left")
    a1.text(1.0, 1.02, TAG, transform=a1.transAxes, ha="right", va="bottom", fontsize=7, color="#999999")
    p = os.path.join(outdir, f"celer_detlat_{sp}.png"); fig.savefig(p, dpi=150, bbox_inches="tight"); plt.close(fig); print("wrote", p)
