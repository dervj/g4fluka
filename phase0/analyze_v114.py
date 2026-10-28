#!/usr/bin/env python3
"""
analyze_v114.py -- the paper's main comparison: Geant4 11.4.2 native and
G4 + FLUKA.CERN interface (the 11.4.2 interface, FlukaCern-V11-03-04) vs
standalone FLUKA across the full grid (campaign v114; FLUKA = wave2
fluka_none, which no Geant4 change touches).

Also tracks the interface from 11.2.0 to 11.4.2 (version_<mat>.png):
  11.2.0             wave2 allhad_c0h0 (interface with the direction bug)
  11.2.0 + dir. fix  dirfix allhad_c0h0_dirfix (W 200/500/1000, BPE 200/1000)
  11.4.2             v114 allhad_c0h0_v114
The direction fix moves the W exit neutrons; the 11.4 default HP capture
model (nRadCaptureHP) moves the W deposited energy and photons.

And the interface with the FLUKA-matched settings outside the hadronic swap:
  v114m  allhad_c0h0_v114m: NRESP71 carbon break-up, radioactive decay off
         for prompt-only scoring (BPE_SHARED_EXCESS.md)
  v114u  allhad_c0h0_v114u, the unified configuration that supersedes it:
         NRESP71, capture isotope by cross section (CaptureIsoSelectXS),
         radioactive decay on, prompt-only scorers by decay type
         (W_DECAY_EDEP.md). Compared with FLUKA as prompt; the decay-
         included totals are in summary.csv as allhad_c0h0_v114u_total.
matched_<mat>.png shows default / v114m / v114u; the per-point figures draw
v114u as the matched curve.

Observables and errors as analyze_wave2.py. Outputs in results/v114/analysis/:
  summary.csv, ratios.csv   as analyze_wave2.py, plus the version arms
  profile_<obs>_<mat>_<E>MeV_<config>.csv
  ratios_<mat>.png          ratio to FLUKA vs beam energy (11.4.2)
  version_<mat>.png         interface/FLUKA vs beam energy, by version
  matched_<mat>.png         interface/FLUKA, default vs FLUKA-matched settings
and per-point spectra / depth-profile figures (plot_wave2.py's layout) in
results/v114/figures/<mat>/.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_v114.py [--no-figures]
"""
import csv
import math
import os
import sys

import numpy as np

import analyze_wave2 as aw
import plot_wave2 as pw

OUT = aw.RESULTS / "v114" / "analysis"
FIGDIR = aw.RESULTS / "v114" / "figures"
REF = "fluka_none"
NATIVE, IFACE = "native_v114", "allhad_c0h0_v114"
OLD, DIRFIX = "allhad_c0h0", "allhad_c0h0_dirfix"
MATCHED = "allhad_c0h0_v114m"
UNIFIED = "allhad_c0h0_v114u"
PAIRS = [("native/FLUKA", NATIVE), ("interface/FLUKA", IFACE),
         ("interface 11.2.0/FLUKA", OLD), ("interface 11.2.0 dirfix/FLUKA", DIRFIX),
         ("interface matched/FLUKA", MATCHED), ("interface unified/FLUKA", UNIFIED)]
TITLES = {"BdxNeut": "Neutrons exiting", "BdxProt": "Protons exiting", "BdxPhot": "Photons exiting",
          "BdxElec": "e± exiting", "Edep_total": "Energy deposited", "NeutTL_total": "Neutron track length"}
MAT_LABEL = {"W": "Tungsten, 50 cm", "BPE": "Borated polyethylene, 10.5 cm"}
CONFIGS = [  # per-point figures: (config key, legend label, colour, line style)
    ("fluka_none", "FLUKA standalone (PRECISIO)", "#000000", "--"),
    (NATIVE, "G4 11.4.2 native (FTFP_BERT_HP)", "#eb6834", "-"),
    (IFACE, "G4 11.4.2 + FLUKA.CERN interface", "#2a78d6", "-"),
    (UNIFIED, "G4 11.4.2 + interface, unified matched (prompt)", "#1baf7a", "-"),   # categorical slot 3
]
OPTIONAL = {UNIFIED}   # drawn where its points exist


def load():
    data, missing = aw.collect("v114")
    w2, m2 = aw.collect("wave2")
    fix, m3 = aw.collect("dirfix")
    matched, m4 = aw.collect("v114m")
    unified, m5 = aw.collect("v114u")
    for k, v in w2.items():
        if k[2] in (REF, OLD):
            data[k] = v
    data.update(fix)
    data.update(matched)
    data.update(unified)
    missing += m4 + m5 + [m for m in m2 + m3 if "fluka_none" in m or "allhad_c0h0_" in m]
    if missing:
        print(f"{len(missing)} job(s) without usable output (skipped): {', '.join(missing[:8])}")
    return data


def tables(data):
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["material", "energy_MeV", "config", "observable", "mean", "stderr", "n_samples"])
        for (mat, e, cfg), samples in sorted(data.items()):
            for o in aw.OBSERVABLES:
                stats[(mat, e, cfg, o)] = aw.mean_err([s[o] for s, _ in samples])
                w.writerow([mat, f"{e:g}", cfg, o, *stats[(mat, e, cfg, o)], len(samples)])

    rows = []
    points = sorted({(k[0], k[1]) for k in data})
    for mat, e in points:
        if not data.get((mat, e, REF)):
            continue
        for label, num in PAIRS:
            if not data.get((mat, e, num)):
                continue
            for o in aw.OBSERVABLES:
                rows.append([mat, f"{e:g}", label, o, *aw.ratio(stats[(mat, e, num, o)], stats[(mat, e, REF, o)])])
            if num not in (NATIVE, IFACE, MATCHED, UNIFIED):
                continue
            for key in aw.PROFILES:
                zlo, zhi, mn, en = aw.profile_stats(data[(mat, e, num)], key)
                _, _, md, ed = aw.profile_stats(data[(mat, e, REF)], key)
                r, re_ = pw.ratio_band((mn, en), (md, ed))
                np.savetxt(OUT / f"profile_{key}_{mat}_{e:g}MeV_{num}.csv",
                           np.column_stack([zlo, zhi, mn, en, md, ed, r, re_]), delimiter=",",
                           header=f"z_lo_cm,z_hi_cm,{num},{num}_err,{REF},{REF}_err,ratio,ratio_err",
                           comments="# ")
    with open(OUT / "ratios.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["material", "energy_MeV", "comparison", "observable", "ratio", "ratio_err"])
        w.writerows(rows)

    for mat in ("W", "BPE"):
        print(f"\n=== {mat}: ratio to FLUKA (+- 1 sigma)")
        print(f"{'E [MeV]':>8s} {'comparison':30s}" + "".join(f"{o:>19s}" for o in aw.OBSERVABLES))
        for e in sorted({p[1] for p in points if p[0] == mat}):
            for label, _ in PAIRS:
                sel = [r for r in rows if r[0] == mat and r[1] == f"{e:g}" and r[2] == label]
                if sel:
                    print(f"{e:>8g} {label:30s}" + "".join(f"{r[4]:>10.3f}+-{r[5]:<7.3f}" for r in sel))
    return rows


def small_multiples(rows, style, title, fname):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for mat in ("W", "BPE"):
        fig, axes = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True)
        for ax, o in zip(axes.flat, aw.OBSERVABLES):
            for label, st in style.items():
                pts = sorted((float(r[1]), r[4], r[5]) for r in rows
                             if r[0] == mat and r[2] == label and r[3] == o and not math.isnan(r[4]))
                if not pts:
                    continue
                x, y, err = map(np.array, zip(*pts))
                ax.errorbar(x, y, yerr=np.nan_to_num(err), linewidth=2, capsize=2, markersize=6, **st)
            ax.axhline(1.0, color="#777777", linewidth=1, linestyle="--", zorder=0)
            ax.set_xscale("log")
            ax.set_title(TITLES[o], fontsize=11)
            ax.grid(True, which="major", color="#e5e5e5", linewidth=0.6)
            ax.spines[["top", "right"]].set_visible(False)
        for ax in axes[1]:
            ax.set_xlabel("Incident neutron energy [MeV]")
        for ax in axes[:, 0]:
            ax.set_ylabel("Ratio to FLUKA")
        handles, labels = axes.flat[0].get_legend_handles_labels()
        fig.suptitle(f"{MAT_LABEL[mat]}: {title}", y=0.99, fontsize=12)
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.95), ncol=len(style),
                   frameon=False)
        fig.tight_layout(rect=(0, 0, 1, 0.90))
        fig.savefig(OUT / f"{fname}_{mat}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)


def point_figures(data):
    """plot_wave2.py's per-(material, energy) spectra and depth profiles, 11.4.2 arms."""
    n = 0
    for mat in ("W", "BPE"):
        outdir = FIGDIR / mat
        outdir.mkdir(parents=True, exist_ok=True)
        for e in sorted({k[1] for k in data if k[0] == mat}):
            if any(not data.get((mat, e, c)) for c, *_ in CONFIGS if c not in OPTIONAL):
                continue
            configs = [c for c in CONFIGS if data.get((mat, e, c[0]))]
            for key, (name, plabel, _) in pw.SPECTRA.items():
                curves = []
                for cfg, label, col, ls in configs:
                    add = "spec:BdxProt" if key == "BdxCHad" and cfg != REF else None
                    curves.append((label, col, ls, *pw.stats(data[(mat, e, cfg)], f"spec:{key}", add)))
                if not any((c[5] > 0).any() for c in curves):
                    continue
                pw.draw(curves, f"{plabel.split(' (')[0]} energy [GeV]",
                        r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]",
                        f"{plabel} spectrum at slab exit -- {pw.MAT_LABEL[mat]}, {e:g} MeV neutrons",
                        outdir / f"{name}_{mat}_{e:g}MeV.png", logx=True, ratio_log=True)
                n += 1
            for key, (name, plabel, ylabel) in pw.PROFILES.items():
                curves = [(label, col, ls, *pw.stats(data[(mat, e, cfg)], key)) for cfg, label, col, ls in configs]
                pw.draw(curves, "z [cm]  (slab exit at 0)", ylabel,
                        f"{plabel} depth profile -- {pw.MAT_LABEL[mat]}, {e:g} MeV neutrons",
                        outdir / f"{name}_{mat}_{e:g}MeV.png", logx=False, ratio_log=False)
                n += 1
    print(f"wrote {n} figures under {FIGDIR}")


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    data = load()
    rows = tables(data)
    # Reference categorical slots 1-2 for the two codes; an ordinal blue ramp
    # (steps 250/450/650) for the interface versions. Marker shapes differ
    # throughout so no series relies on colour alone.
    small_multiples(rows, {
        "interface/FLUKA": dict(color="#2a78d6", marker="o", label="G4 11.4.2 + FLUKA.CERN interface"),
        "native/FLUKA": dict(color="#eb6834", marker="s", label="G4 11.4.2 native (FTFP_BERT_HP)")},
        "Geant4 11.4.2 vs standalone FLUKA (flags matched, plain PRECISIO)", "ratios")
    small_multiples(rows, {
        "interface 11.2.0/FLUKA": dict(color="#86b6ef", marker="v", label="11.2.0 interface"),
        "interface 11.2.0 dirfix/FLUKA": dict(color="#2a78d6", marker="D", label="11.2.0 + direction fix"),
        "interface/FLUKA": dict(color="#104281", marker="o", label="11.4.2 interface")},
        "G4 + FLUKA.CERN interface vs FLUKA, by Geant4 version", "version")
    # The interface's entity blue for its defaults, categorical slot 3 for the
    # matched settings; distinct markers again.
    small_multiples(rows, {
        "interface/FLUKA": dict(color="#2a78d6", marker="o", label="default settings"),
        "interface matched/FLUKA": dict(color="#86b6ef", marker="v",
                                        label="v114m: NRESP71, decay off"),
        "interface unified/FLUKA": dict(color="#1baf7a", marker="^",
                                        label="unified: NRESP71, capture fix, decay on, prompt scored")},
        "G4 11.4.2 + FLUKA.CERN interface vs FLUKA, default vs matched settings", "matched")
    if "--no-figures" not in sys.argv:
        point_figures(data)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
