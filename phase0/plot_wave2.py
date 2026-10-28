#!/usr/bin/env python3
"""
plot_wave2.py -- per-(material, energy) comparison figures from the Phase 0
wave 2 data: G4 native, G4+FLUKA.CERN interface (flags off) and standalone
FLUKA (plain PRECISIO). Replaces the interfacediag/plots family, which used
the old Mac reference, mismatched FLUKA settings and the n/p-only interface.

For each material and beam energy:
  {Neut,Prot,Phot,Elec,CHad}Spectrum  exit spectra at the SLAB->DSTRM boundary
  {Edep,NeutFlux}_Zprof               depth profiles in the slab
each as three curves plus a G4/FLUKA ratio panel. Error bars and bands are
the standard error over G4 seeds / FLUKA cycles (bin by bin).

CHadSpectrum: FLUKA's HAD-CHAR includes protons and G4's BdxCHad doesn't,
so the G4 curves are BdxCHad + BdxProt (summed per seed), as in the old
interfacediag correction.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 plot_wave2.py [W|BPE] [energy_MeV ...]
"""
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_wave2 as aw  # noqa: E402

FIGDIR = aw.RESULTS / "wave2" / "figures"
CONFIGS = [  # (config key, legend label, colour, line style)
    ("fluka_none", "FLUKA standalone (PRECISIO)", "#000000", "--"),
    ("native", "G4 native (FTFP_BERT_HP)", "#eb6834", "-"),
    ("allhad_c0h0", "G4 + FLUKA.CERN interface", "#2a78d6", "-"),
]
SPECTRA = {
    "BdxNeut": ("NeutSpectrum", "Neutron", 1e-9),
    "BdxProt": ("ProtSpectrum", "Proton", None),
    "BdxPhot": ("PhotSpectrum", "Photon", None),
    "BdxElec": ("ElecSpectrum", "e$^\\pm$", None),
    "BdxCHad": ("CHadSpectrum", "Charged hadron (G4: + protons)", None),
}
PROFILES = {
    "Edep": ("Edep_Zprof", "Energy deposition", r"Energy deposited per bin [GeV primary$^{-1}$]"),
    "NeutFlux": ("NeutFlux_Zprof", "Neutron fluence",
                 r"Track length [cm primary$^{-1}$ cm$^{-1}_{\rm depth}$]"),
}
MAT_LABEL = {"W": "W 50 cm", "BPE": "BPE 10.5 cm"}


def stats(samples, key, add_key=None, rebin=1):
    """Bin edges, mean and standard error over samples for one quantity.

    rebin > 1 merges that many adjacent bins (width-weighted) in each sample
    before averaging, so the errors still come from the sample spread.
    """
    lo, hi, _ = samples[0][1][key]
    lo, hi = np.asarray(lo), np.asarray(hi)
    arr = np.array([p[key][2] + (p[add_key][2] if add_key else 0.0) for _, p in samples])
    if rebin > 1:
        nb = len(lo) // rebin * rebin
        w = (hi - lo)[:nb]
        arr = (arr[:, :nb] * w).reshape(len(arr), -1, rebin).sum(axis=2) / w.reshape(-1, rebin).sum(axis=1)
        lo, hi = lo[:nb:rebin], hi[rebin - 1:nb:rebin]
    n = len(arr)
    err = arr.std(axis=0, ddof=1) / math.sqrt(n) if n > 1 else np.zeros(arr.shape[1])
    return lo, hi, arr.mean(axis=0), err


def ratio_band(num, den):
    (m1, e1), (m2, e2) = num, den
    with np.errstate(divide="ignore", invalid="ignore"):
        r = m1 / m2
        re_ = np.abs(r) * np.sqrt((e1 / m1) ** 2 + (e2 / m2) ** 2)
    ok = (m1 > 0) & (m2 > 0)
    return np.where(ok, r, np.nan), np.where(ok, re_, np.nan)


def draw(curves, xlabel, ylabel, title, out, logx, ratio_log, ratio_points=False):
    """curves: list of (label, colour, style, lo, hi, mean, err); first is FLUKA.

    ratio_points draws the ratio panel as points with error bars, nudged
    sideways per curve so they don't overlap, instead of steps and bands.
    """
    fig, (ax, axr) = plt.subplots(2, 1, figsize=(7, 6.4), sharex=True,
                                  gridspec_kw={"height_ratios": [3, 1.3], "hspace": 0.06})
    for label, col, ls, lo, hi, m, e in curves:
        mid = np.sqrt(lo * hi) if logx else 0.5 * (lo + hi)
        ax.stairs(m, np.append(lo, hi[-1]), color=col, linestyle=ls, linewidth=1.8, label=label)
        ax.errorbar(mid, m, yerr=e, fmt="none", ecolor=col, elinewidth=0.8, alpha=0.7)
    flo, fhi, fm, fe = curves[0][3:]
    nr = len(curves) - 1
    for i, (label, col, ls, lo, hi, m, e) in enumerate(curves[1:]):
        if len(m) != len(fm) or not np.allclose(lo, flo, rtol=2e-3, atol=1e-12):
            raise ValueError(f"{out.name}: {label} bins differ from FLUKA's")
        mid = np.sqrt(lo * hi) if logx else 0.5 * (lo + hi)
        r, re_ = ratio_band((m, e), (fm, fe))
        if ratio_points:
            # spread the curves over the middle half of each bin
            f = (i - (nr - 1) / 2) / max(nr, 1) * 0.5
            x = lo * (hi / lo) ** (0.5 + f) if logx else lo + (hi - lo) * (0.5 + f)
            axr.errorbar(x, r, yerr=re_, fmt="o", color=col, markersize=3.5,
                         elinewidth=0.9, capsize=0)
        else:
            axr.fill_between(mid, r - re_, r + re_, step="mid", color=col, alpha=0.25, linewidth=0)
            axr.plot(mid, r, drawstyle="steps-mid", color=col, linewidth=1.4)
    axr.axhline(1.0, color="#777777", linewidth=0.9, linestyle=":")
    if logx:
        ax.set_xscale("log")
    ax.set_yscale("log")
    pos = np.concatenate([c[5][c[5] > 0] for c in curves])
    if pos.size:
        ax.set_ylim(pos.min() * 0.3, pos.max() * 3)
    if ratio_log:
        axr.set_yscale("log")
        axr.set_ylim(0.1, 10)
    else:
        axr.set_ylim(0.6, 1.4)
    for a in (ax, axr):
        a.grid(True, which="major", color="#e5e5e5", linewidth=0.6)
        a.spines[["top", "right"]].set_visible(False)
    ax.set_ylabel(ylabel)
    axr.set_ylabel("G4 / FLUKA")
    axr.set_xlabel(xlabel)
    ax.set_title(title, fontsize=11)
    ax.legend(frameon=False, fontsize=9)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    mats = [a for a in sys.argv[1:] if a in ("W", "BPE")] or ["W", "BPE"]
    energies = [float(a) for a in sys.argv[1:] if a not in ("W", "BPE")]
    data, missing = aw.collect("wave2")
    if missing:
        print(f"{len(missing)} job(s) without output skipped")
    n = 0
    for mat in mats:
        outdir = FIGDIR / mat
        outdir.mkdir(parents=True, exist_ok=True)
        for e in sorted({k[1] for k in data if k[0] == mat}):
            if energies and e not in energies:
                continue
            if any(not data.get((mat, e, c)) for c, *_ in CONFIGS):
                print(f"  {mat} {e:g} MeV: a configuration is missing, skipped")
                continue
            for key, (name, plabel, xmin) in SPECTRA.items():
                curves = []
                for cfg, label, col, ls in CONFIGS:
                    add = "spec:BdxProt" if key == "BdxCHad" and cfg != "fluka_none" else None
                    curves.append((label, col, ls, *stats(data[(mat, e, cfg)], f"spec:{key}", add)))
                if not any((c[5] > 0).any() for c in curves):
                    continue  # nothing exits at this energy (e.g. protons at 0.1 MeV)
                draw(curves, f"{plabel.split(' (')[0]} energy [GeV]",
                     r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]",
                     f"{plabel} spectrum at slab exit -- {MAT_LABEL[mat]}, {e:g} MeV neutrons",
                     outdir / f"{name}_{mat}_{e:g}MeV.png", logx=True, ratio_log=True)
                n += 1
            for key, (name, plabel, ylabel) in PROFILES.items():
                curves = [(label, col, ls, *stats(data[(mat, e, cfg)], key)) for cfg, label, col, ls in CONFIGS]
                draw(curves, "z [cm]  (slab exit at 0)", ylabel,
                     f"{plabel} depth profile -- {MAT_LABEL[mat]}, {e:g} MeV neutrons",
                     outdir / f"{name}_{mat}_{e:g}MeV.png", logx=False, ratio_log=False)
                n += 1
    print(f"wrote {n} figures under {FIGDIR}")


if __name__ == "__main__":
    main()
