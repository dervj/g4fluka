#!/usr/bin/env python3
"""
paper_fig_nohp.py -- paper-1 auxiliary figure: why the Geant4 baseline is
FTFP_BERT_HP + NRESP71 + prompt scoring rather than stock FTFP_BERT.

One point, chosen before the data existed (2026-11-19): BPE 10.5 cm, 10 MeV
neutron beam, exiting photon spectrum. Below the interface threshold, so the
baseline equals the unified configuration there (BASELINE_ARM_HANDOFF.md
validation 1) and any gap to FLUKA comes from the baseline choices alone.

Arms: FLUKA reference (flukapn_ref, fluka_pn) vs stock FTFP_BERT, campaign
nohp_illus, config native_v114_nohp (build_nohp.sh, G4FLUKA_NOHP=1), all-time
scorers. Stock FTFP_BERT has no NeutronHP (so NRESP71 and the capture fix have
nothing to act on) and registers no RadioactiveDecay (so all-time = prompt).

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 paper_fig_nohp.py
Outputs results/paper/nohp_bpe10_photon.{pdf,png}; prints integrated ratios.
"""
import math

import matplotlib.pyplot as plt
import numpy as np

import analyze_wave2 as aw
import paper_figures as pf
import plot_wave2 as pw

NOHP = ("nohp_illus", "native_v114_nohp_total")   # all-time scorers
BASE = ("v114b", "native_v114p")                  # baseline, numbers only
MAT, E = "BPE", 10.0
STYLE_NOHP = dict(label="Geant4 11.4.2 FTFP_BERT", color="#8b3fa8", ls="-.")


def main():
    data = pf.Data([pf.REF, NOHP, BASE])
    ref, nohp = data.get(pf.REF, MAT, E), data.get(NOHP, MAT, E)
    for arm in (NOHP, BASE):
        s = data.get(arm, MAT, E)
        for obs in ("BdxPhot", "BdxNeut", "Edep_total", "NeutTL_total"):
            r, err = aw.ratio(aw.mean_err([x[obs] for x, _ in s]), aw.mean_err([x[obs] for x, _ in ref]))
            print(f"{arm[1]:28s} {obs:13s} G4/FLUKA = {r:.4f} +- {err:.4f}  (n={len(s)})")

    fig = plt.figure(figsize=(3.6, 3.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[2.2, 1], hspace=0.05)
    ax, axr = fig.add_subplot(gs[0]), None
    axr = fig.add_subplot(gs[1], sharex=ax)
    flo, fhi, fm, fe = pw.stats(ref, "spec:BdxPhot", rebin=2)
    lo, hi, m, err = pw.stats(nohp, "spec:BdxPhot", rebin=2)
    mid = np.sqrt(flo * fhi)
    edges = np.append(flo, fhi[-1])
    st = pf.STYLE[pf.REF]
    ax.stairs(fm * mid, edges, color=st["color"], linestyle=st["ls"], linewidth=1.1, label=st["label"])
    ax.stairs(m * mid, edges, color=STYLE_NOHP["color"], linestyle=STYLE_NOHP["ls"], linewidth=1.1,
              label=STYLE_NOHP["label"])
    rr, re_ = pw.ratio_band((m, err), (fm, fe))
    with np.errstate(divide="ignore", invalid="ignore"):
        ok = (re_ / rr <= pf.MAX_REL_ERR) & np.isfinite(rr)
    rr = np.where(ok, rr, np.nan)
    lim = (0.03, 30.0)   # log: the no-HP spectrum is off by 10x either way
    axr.stairs(np.clip(rr, *lim), edges, color=STYLE_NOHP["color"], linestyle=STYLE_NOHP["ls"], linewidth=1.0)
    axr.fill_between(edges, np.append(rr - re_, np.nan), np.append(rr + re_, np.nan), step="post",
                     color=STYLE_NOHP["color"], alpha=0.2, linewidth=0)
    top = max((fm * mid).max(), (m * mid).max())
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(top * 3e-4, top * 12)
    nz = np.nonzero(fm)[0]
    ax.set_xlim(flo[nz[0]], fhi[nz[-1]] * 1.5)
    axr.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--")
    axr.set_yscale("log")
    axr.set_ylim(*lim)
    for a in (ax, axr):
        pf.tidy(a)
    ax.tick_params(labelbottom=False)
    ax.text(0.04, 0.95, f"{pf.MAT[MAT]}, {E:g} MeV neutrons", transform=ax.transAxes, va="top", fontsize=8)
    ax.set_ylabel(r"$E\,d\Phi/dE$ [cm$^{-2}$]")
    axr.set_ylabel("G4 / FLUKA")
    axr.set_xlabel("Photon energy [GeV]")
    ax.legend(loc="lower left", frameon=False)
    pf.save(fig, "nohp_bpe10_photon")


if __name__ == "__main__":
    main()
