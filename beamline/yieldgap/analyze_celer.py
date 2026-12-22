#!/usr/bin/env python3
"""analyze_celer.py <celer_arm_hot> [<celer_arm_cold>] [--plot out.png]
(an arm may be a comma-separated list, pooled; for a decay in several, the last listed wins) -- G4 + interface + Celeritas
vs G4 + interface (Celeritas off) vs FLUKA at DET_LAT, paired decays per stratum (CELERITAS_BIB_LOG.md
Q30+).

Runs: runs/full_<arm>_o<off>_n<n>/ as in analyze_paired.py. References, same decay lists:
  hot  : Celeritas off = g4_sr1sk15 (decays 0..79) + bibval1_g4_hot (80..1679);
         FLUKA = fl_sron (0..79) + bibval1_fluka_hot
  cold : bibval1_g4_cold, bibval1_fluka_cold
Only decays present in all three arms are used. Each code's random stream is independent, so
the pairing removes the decay-to-decay variation of the e+ but not the shower lottery (Q26).
68% intervals: bootstrap over decays, resampled jointly across arms.
Spectra: entries per decay in log10(E) bins, in time (-5..15 ns) and late, by species."""
import csv, glob, os, re, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
from analyze_paired import load, QTY, PDG, GNU, FLK, FNU, fluka_done

LABEL = {"all": "all times, total E", "all_n": "all times, n E", "all_g": "all times, γ E",
         "in": "in time, total E", "in_n": "in time, n E", "in_g": "in time, γ E",
         "in_n_fast": "in time, n > 1 MeV E", "late_n_fast": "late n > 1 MeV E",
         "late_n_slow": "late n < 1 MeV E", "N_n": "n count", "N_g": "γ count"}
COL = {"fluka": "#000000", "g4": "#2a78d6", "celer": "#2e8b57"}
NAME = {"fluka": "FLUKA 4-5.2", "g4": "Geant4 + interface", "celer": "Geant4 + interface + Celeritas"}


def merged(arms):
    out, cov = {}, set()
    for a in arms:
        d, c = load(a)
        for i in c:
            out[i] = d[i]
        cov |= c
    return out, cov


def hits(arm):
    """{decay: [(species, E GeV, t ns), ...]} for complete decays (same rules as analyze_paired.load)"""
    out = {}
    for d in sorted(glob.glob(f"{here}/runs/full_{arm}_o*_n*")):
        m = re.search(r"_o(\d+)_n(\d+)$", d); off, n = int(m.group(1)), int(m.group(2))
        if os.path.exists(f"{d}/bib001_DET_LAT_hits.txt"):
            if not fluka_done(d): continue
            for i in range(off, off + n): out.setdefault(i, [])
            for l in open(f"{d}/bib001_DET_LAT_hits.txt"):
                p = l.split(); jt = int(p[1])
                if jt in FNU: continue
                out[off + int(p[0]) - 1].append((FLK.get(jt, "other"), float(p[2]), float(p[6]) * 1e9))
        elif os.path.exists(f"{d}/BIB_hits_BIB_mu+.csv") and os.path.exists(f"{d}/RunTiming_BIB_mu+.csv"):
            for i in range(off, off + n): out.setdefault(i, [])
            for r in csv.DictReader(open(f"{d}/BIB_hits_BIB_mu+.csv")):
                pdg = int(r["pdg"])
                if pdg in GNU: continue
                out[off + int(r["event"])].append((PDG.get(pdg, "other"), float(r["ekin_GeV"]), float(r["t_ns"])))
    return out


def stratum(name, celer_arm, g4_arms, fl_arms, rng, B=4000):
    C, cc = merged(celer_arm.split(",")); G, cg = merged(g4_arms); F, cf = merged(fl_arms)
    dec = sorted(cc & cg & cf)
    print(f"\n== {name}: {len(dec)} decays in all three arms (Celeritas arm {celer_arm}) ==")
    if not dec: return None
    idx = rng.integers(0, len(dec), size=(B, len(dec)))
    print(f"{'per decay':24s}{'FLUKA':>9s}{'G4+int':>9s}{'+Celer':>9s}   {'Celer/G4 [68%]':>22s}   {'Celer/FLUKA [68%]':>22s}   {'G4/FLUKA [68%]':>22s}")
    res = {}
    for q in QTY:
        unit = 1.0 if q.startswith("N_") else 1e3
        x = {k: np.array([D[i][q] for i in dec]) * unit for k, D in (("fluka", F), ("g4", G), ("celer", C))}
        m = {k: v.mean() for k, v in x.items()}
        def ratio(a, b):
            bs_a = x[a][idx].mean(1); bs_b = x[b][idx].mean(1); ok = bs_b > 0
            if m[b] <= 0 or not ok.any(): return "-", None
            lo, hi = np.percentile(bs_a[ok] / bs_b[ok], [16, 84]); r = m[a] / m[b]
            return f"{r:5.2f} [{lo:4.2f},{hi:4.2f}]", (r, lo, hi)
        s1, r1 = ratio("celer", "g4"); s2, r2 = ratio("celer", "fluka"); s3, r3 = ratio("g4", "fluka")
        res[q] = (m, r1, r2, r3)
        print(f"{LABEL[q]:24s}{m['fluka']:9.2f}{m['g4']:9.2f}{m['celer']:9.2f}   {s1:>22s}   {s2:>22s}   {s3:>22s}")
    return dec, res


def spectra(axs, r, dec, arms, title, rng, B=1000):
    """entries per decay vs log10(E/GeV), n and γ, in time / late; ratio to FLUKA with a paired
    bootstrap 68% band over decays (rows 2r: spectra, 2r+1: ratio)"""
    bins = np.arange(-9, 0.51, 0.5)
    panels = [("n", True), ("n", False), ("gamma", True), ("gamma", False)]
    idx = rng.integers(0, len(dec), size=(B, len(dec)))
    for c, (sp, intime) in enumerate(panels):
        ax, axr = axs[2 * r][c], axs[2 * r + 1][c]
        M = {}
        for k, H in arms.items():
            m = np.zeros((len(dec), len(bins) - 1))
            for j, i in enumerate(dec):
                e = [h[1] for h in H.get(i, []) if h[0] == sp and ((-5 <= h[2] <= 15) == intime)]
                if e: m[j] = np.histogram(np.log10(np.clip(e, 1e-12, None)), bins)[0]
            M[k] = m
            ax.stairs(m.mean(0), bins, color=COL[k], label=NAME[k], linewidth=1.1,
                      linestyle={"fluka": "--", "g4": "-", "celer": "-."}[k])
        bf = M["fluka"][idx].mean(1)
        for k in ("g4", "celer"):
            with np.errstate(divide="ignore", invalid="ignore"):
                rr = M[k].mean(0) / M["fluka"].mean(0); bs = M[k][idx].mean(1) / bf
                lo, hi = np.nanpercentile(np.where(np.isfinite(bs), bs, np.nan), [16, 84], axis=0)
            axr.stairs(np.clip(rr, 0, 3), bins, color=COL[k], linewidth=1.1,
                       linestyle={"g4": "-", "celer": "-."}[k])
            axr.fill_between(np.repeat(bins, 2)[1:-1], np.repeat(np.clip(lo, 0, 3), 2),
                             np.repeat(np.clip(hi, 0, 3), 2), color=COL[k], alpha=0.15, linewidth=0)
        axr.axhline(1, color="#555555", linewidth=0.8, linestyle="--"); axr.set_ylim(0, 2.5)
        axr.set_xlabel("log10(E / GeV)"); ax.set_yscale("log")
        ax.set_title(f"{title}: {'n' if sp == 'n' else 'γ'}, {'in time' if intime else 'late'}", fontsize=8)
    axs[2 * r][0].set_ylabel("entries per decay per bin"); axs[2 * r + 1][0].set_ylabel("/ FLUKA")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    plot = sys.argv[sys.argv.index("--plot") + 1] if "--plot" in sys.argv else None
    if plot in args: args.remove(plot)
    rng = np.random.default_rng(11)
    out = {}
    out["hot"] = stratum("near (decay z >= -50 m)", args[0], ["g4_sr1sk15", "bibval1_g4_hot"],
                         ["fl_sron", "bibval1_fluka_hot"], rng)
    if len(args) > 1:
        out["cold"] = stratum("far (decay z < -50 m)", args[1], ["bibval1_g4_cold"], ["bibval1_fluka_cold"], rng)
    if plot:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        rows = [s for s in out if out[s]]
        fig, axs = plt.subplots(2 * len(rows), 4, figsize=(13, 4.6 * len(rows)), squeeze=False,
                                gridspec_kw=dict(height_ratios=[2.2, 1] * len(rows)))
        for r, s in enumerate(rows):
            dec = out[s][0]
            arms = {"fluka": {}, "g4": {}, "celer": {}}
            for a in (args[0] if s == "hot" else args[1]).split(","): arms["celer"].update(hits(a))
            for a in (["fl_sron", "bibval1_fluka_hot"] if s == "hot" else ["bibval1_fluka_cold"]): arms["fluka"].update(hits(a))
            for a in (["g4_sr1sk15", "bibval1_g4_hot"] if s == "hot" else ["bibval1_g4_cold"]): arms["g4"].update(hits(a))
            spectra(axs, r, dec, arms, f"{ {'hot': 'near', 'cold': 'far'}[s]} ({len(dec)} decays)", rng)
        axs[0][0].legend(fontsize=7)
        fig.tight_layout(); fig.savefig(plot, dpi=130); print(f"\nwrote {plot}")


if __name__ == "__main__":
    main()
