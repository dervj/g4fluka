#!/usr/bin/env python3
"""
analyze_wave2.py -- Phase 0 wave 2: G4 native and G4+FLUKA.CERN interface
vs standalone FLUKA across the full grid (W 50 cm, BPE 10.5 cm; 0.1 MeV -
1 GeV neutrons), in the muon-collider convention (plain PRECISIO FLUKA,
interface coalescence/heavy-fragment flags off).

Observables, per G4 seed / FLUKA cycle, then mean +- standard error:
  BdxNeut/BdxProt/BdxPhot/BdxElec  energy-integrated exit fluence
  Edep_total                       deposited energy in the slab [GeV/primary]
  NeutTL_total                     neutron track length in the slab [cm/primary]
plus depth profiles of energy deposition and neutron fluence (ratio to FLUKA
per z bin), written as CSVs.

Also folds in wave2_bpeflags (BPE, flags on: interface c1h1 vs flukadpm+cards)
when present.

Outputs in results/wave2/analysis/:
  summary.csv          every (material, energy, config, observable): mean, err, n
  ratios.csv           native/FLUKA and interface/FLUKA (+ BPE flags-on pair)
  profile_<obs>_<mat>_<E>MeV.csv
  ratios_<mat>.png     small multiples: ratio to FLUKA vs beam energy

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_wave2.py
"""
import csv
import math
import os
import re
import shutil
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "fluka_reference" / "scripts"))
import postprocess as pp  # noqa: E402
import fluka_usrbin as fu  # noqa: E402

RESULTS = HERE / "results"
OUT = RESULTS / "wave2" / "analysis"
BDX = {"BdxNeut": 31, "BdxProt": 32, "BdxPhot": 33, "BdxElec": 35}
OBSERVABLES = list(BDX) + ["Edep_total", "NeutTL_total"]
PROFILES = {"Edep": ("Edep_Zproj", 21, "edep"), "NeutFlux": ("NeutFlux_Zproj", 22, "fluence")}
# Full exit spectra kept per sample (key "spec:<name>") for the figure script.
# FLUKA's HAD-CHAR (unit 34) includes protons; G4's BdxCHad does not.
SPECTRA = {**BDX, "BdxCHad": 34}
G4_NEUT_VOXEL_AREA = 4.0  # cm^2; G4 NeutFlux_Zproj sums raw voxel densities
# photon / electron beam tags (photonuc grids) carry a particle field; see collect()
TAG_RE = re.compile(r"^(g4|fluka)_(.+?)_(?:(gamma|em|ep)_)?(W|BPE)_([\d.]+)MeV_s\d+$")


def extract(jobdir):
    out = jobdir / "extract"
    tars = list(jobdir.glob("out_*.tar.gz"))
    # re-extract if a retried job replaced the tarball after an earlier extract
    if out.exists() and tars and tars[0].stat().st_mtime > out.stat().st_mtime:
        shutil.rmtree(out)
    if not out.exists():
        if not tars:
            return None
        out.mkdir()
        with tarfile.open(tars[0]) as t:
            names = t.getnames()
            if any(n.endswith("site_fail.txt") for n in names) and len(names) < 3:
                return None
            t.extractall(out, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(out)
    return out


def one(ex, pattern):
    hits = sorted(ex.rglob(pattern))
    if len(hits) != 1:
        raise FileNotFoundError(f"{ex}: expected one {pattern}, found {len(hits)}")
    return hits[0]


def g4_sample(ex, prompt=False):
    """Scalars, depth profiles and exit spectra from one G4 seed. prompt=True
    reads the prompt-only copies (*Prompt_*.csv: no ground-state radioactive-
    decay descendants; TrackingAction.hh), the ones to compare with FLUKA."""
    P = "Prompt" if prompt else ""
    s, prof = {}, {}
    for o in SPECTRA:
        a = np.loadtxt(one(ex, f"{o}{P}_*.csv"), delimiter=",", comments="#")
        prof[f"spec:{o}"] = (a[:, 0], a[:, 1], a[:, 2])
        if o in BDX:
            s[o] = float(np.sum(a[:, 2] * (a[:, 1] - a[:, 0])))
    e = np.loadtxt(one(ex, f"Edep{P}_Zproj_*.csv"), delimiter=",", comments="#")
    n = np.loadtxt(one(ex, f"NeutFlux{P}_Zproj_*.csv"), delimiter=",", comments="#")
    nf = n[:, 2] * G4_NEUT_VOXEL_AREA
    s["Edep_total"] = float(e[:, 2].sum())
    s["NeutTL_total"] = float(np.sum(nf * (n[:, 1] - n[:, 0])))
    prof["Edep"] = (e[:, 0], e[:, 1], e[:, 2])
    prof["NeutFlux"] = (n[:, 0], n[:, 1], nf)
    return [(s, prof)]


def fluka_samples(ex):
    """One (scalars, profiles + exit spectra) per cycle of one FLUKA job."""
    rundir = next(p for p in ex.iterdir() if p.is_dir())
    tag = rundir.name
    cycles = sorted({p.name[len(tag):len(tag) + 3] for p in rundir.glob(f"{tag}[0-9][0-9][0-9]_fort.31")})
    out = []
    for c in cycles:
        s, prof = {}, {}
        for o, unit in SPECTRA.items():
            base = f"percycle_{c}_{unit}"
            tab = rundir / f"{base}_tab.lis"
            if not tab.exists():
                pp.run_merge("usxsuw", [f"{tag}{c}_fort.{unit}"], base, str(rundir))
            rows = np.asarray(pp.parse_tab_lis_1d(str(tab)))
            prof[f"spec:{o}"] = (rows[:, 0], rows[:, 1], rows[:, 2])
            if o in BDX:
                s[o] = float(np.sum(rows[:, 2] * (rows[:, 1] - rows[:, 0])))
        for key, (_, unit, kind) in PROFILES.items():
            prof[key] = fu.z_projection(rundir / f"{tag}{c}_fort.{unit}", kind)
        s["Edep_total"] = float(prof["Edep"][2].sum())
        zlo, zhi, nf = prof["NeutFlux"]
        s["NeutTL_total"] = float(np.sum(nf * (zhi - zlo)))
        out.append((s, prof))
    return out


def collect(campaign):
    """(material, energy, config) -> list of (scalars, profiles) samples.
    G4 jobs with prompt-only scorers (unified configuration, v114u): config
    holds the prompt sample, which is what the FLUKA reference (no RADDECAY)
    scores, and config + "_total" the decay-included one.
    Photon / electron beam tags parse too; the key has no particle field, so
    a campaign must not mix particles at one (material, energy) -- checked."""
    data = defaultdict(list)
    missing = []
    particle = {}
    for jobdir in sorted((RESULTS / campaign).glob("*_s[0-9][0-9]")):
        m = TAG_RE.match(jobdir.name)
        if not m:
            continue
        code, cfg, part, mat, e = m.groups()
        if particle.setdefault((mat, float(e)), part) != part:
            sys.exit(f"{campaign}: {mat} {e} MeV has more than one beam particle")
        ex = extract(jobdir)
        if ex is None:
            missing.append(jobdir.name)
            continue
        if code == "g4" and list(ex.rglob("EdepPrompt_Zproj_*.csv")):
            data[(mat, float(e), cfg)].extend(g4_sample(ex, prompt=True))
            data[(mat, float(e), cfg + "_total")].extend(g4_sample(ex))
            continue
        samples = g4_sample(ex) if code == "g4" else fluka_samples(ex)
        data[(mat, float(e), cfg)].extend(samples)
    return data, missing


def mean_err(xs):
    xs = np.asarray(xs, dtype=float)
    if len(xs) < 2:
        return (float(xs.mean()) if len(xs) else math.nan), math.nan
    return float(xs.mean()), float(xs.std(ddof=1) / math.sqrt(len(xs)))


def ratio(a, b):
    (ma, ea), (mb, eb) = a, b
    if not mb or not ma or math.isnan(ma) or math.isnan(mb):
        return math.nan, math.nan
    r = ma / mb
    return r, abs(r) * math.sqrt((ea / ma) ** 2 + (eb / mb) ** 2)


def profile_stats(samples, key):
    zlo, zhi, _ = samples[0][1][key]
    arr = np.array([p[key][2] for _, p in samples])
    n = len(arr)
    err = arr.std(axis=0, ddof=1) / math.sqrt(n) if n > 1 else np.full(arr.shape[1], np.nan)
    return zlo, zhi, arr.mean(axis=0), err


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    OUT.mkdir(parents=True, exist_ok=True)
    data, missing = collect("wave2")
    flags, missing_f = collect("wave2_bpeflags")
    data.update(flags)
    missing += missing_f
    if missing:
        print(f"{len(missing)} job(s) without usable output (skipped): {', '.join(missing[:8])}"
              + (" ..." if len(missing) > 8 else ""))

    stats = {}
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["material", "energy_MeV", "config", "observable", "mean", "stderr", "n_samples"])
        for (mat, e, cfg), samples in sorted(data.items()):
            for o in OBSERVABLES:
                m, err = mean_err([s[o] for s, _ in samples])
                stats[(mat, e, cfg, o)] = (m, err)
                w.writerow([mat, f"{e:g}", cfg, o, m, err, len(samples)])

    pairs = [("native/FLUKA", "native", "fluka_none"),
             ("interface/FLUKA", "allhad_c0h0", "fluka_none"),
             ("interface/FLUKA flags on", "allhad_c1h1", "flukadpm_both")]
    ratio_rows = []
    points = sorted({(k[0], k[1]) for k in stats})
    for mat, e in points:
        for label, num, den in pairs:
            if (mat, e, num, OBSERVABLES[0]) not in stats or (mat, e, den, OBSERVABLES[0]) not in stats:
                continue
            for o in OBSERVABLES:
                r, err = ratio(stats[(mat, e, num, o)], stats[(mat, e, den, o)])
                ratio_rows.append([mat, f"{e:g}", label, o, r, err])
            for key in PROFILES:  # depth profiles only; spectra go to plot_wave2.py
                if not data[(mat, e, num)] or not data[(mat, e, den)]:
                    continue
                zlo, zhi, mn, en = profile_stats(data[(mat, e, num)], key)
                _, _, md, ed = profile_stats(data[(mat, e, den)], key)
                with np.errstate(divide="ignore", invalid="ignore"):
                    r = mn / md
                    re_ = np.abs(r) * np.sqrt((en / mn) ** 2 + (ed / md) ** 2)
                fn = OUT / f"profile_{key}_{mat}_{e:g}MeV_{num}.csv"
                np.savetxt(fn, np.column_stack([zlo, zhi, mn, en, md, ed, r, re_]), delimiter=",",
                           header=f"z_lo_cm,z_hi_cm,{num},{num}_err,{den},{den}_err,ratio,ratio_err",
                           comments="# ")
    with open(OUT / "ratios.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["material", "energy_MeV", "comparison", "observable", "ratio", "ratio_err"])
        w.writerows(ratio_rows)

    for mat in ("W", "BPE"):
        print(f"\n=== {mat}: ratio to FLUKA (+- 1 sigma)")
        print(f"{'E [MeV]':>8s} {'comparison':26s}" + "".join(f"{o:>19s}" for o in OBSERVABLES))
        for e in sorted({p[1] for p in points if p[0] == mat}):
            for label, *_ in pairs:
                rows = [r for r in ratio_rows if r[0] == mat and r[1] == f"{e:g}" and r[2] == label]
                if rows:
                    print(f"{e:>8g} {label:26s}" + "".join(f"{r[4]:>10.3f}+-{r[5]:<7.3f}" for r in rows))
    plot(ratio_rows)
    print(f"\nwrote {OUT}")


def plot(ratio_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # Reference categorical palette slots 1-2 (blue, orange); distinct marker
    # shapes so the series never rely on colour alone.
    style = {"interface/FLUKA": dict(color="#2a78d6", marker="o", label="G4 + FLUKA.CERN interface"),
             "native/FLUKA": dict(color="#eb6834", marker="s", label="G4 native (FTFP_BERT_HP)")}
    titles = {"BdxNeut": "Neutrons exiting", "BdxProt": "Protons exiting", "BdxPhot": "Photons exiting",
              "BdxElec": "e± exiting", "Edep_total": "Energy deposited", "NeutTL_total": "Neutron track length"}
    for mat, mat_label in (("W", "Tungsten, 50 cm"), ("BPE", "Borated polyethylene, 10.5 cm")):
        fig, axes = plt.subplots(2, 3, figsize=(12, 6.5), sharex=True)
        for ax, o in zip(axes.flat, OBSERVABLES):
            for label, st in style.items():
                rows = sorted(((float(r[1]), r[4], r[5]) for r in ratio_rows
                               if r[0] == mat and r[2] == label and r[3] == o and not math.isnan(r[4])))
                if not rows:
                    continue
                x, y, err = map(np.array, zip(*rows))
                ax.errorbar(x, y, yerr=err, color=st["color"], marker=st["marker"], markersize=5,
                            linewidth=2, capsize=2, label=st["label"])
            ax.axhline(1.0, color="#777777", linewidth=1, linestyle="--", zorder=0)
            ax.set_xscale("log")
            ax.set_title(titles[o], fontsize=11)
            ax.grid(True, which="major", color="#e5e5e5", linewidth=0.6)
            ax.spines[["top", "right"]].set_visible(False)
        for ax in axes[1]:
            ax.set_xlabel("Incident neutron energy [MeV]")
        for ax in axes[:, 0]:
            ax.set_ylabel("Ratio to FLUKA")
        handles, labels = axes.flat[0].get_legend_handles_labels()
        fig.suptitle(f"{mat_label}: Geant4 vs standalone FLUKA (flags matched, plain PRECISIO)",
                     y=0.99, fontsize=12)
        fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.95), ncol=2, frameon=False)
        fig.tight_layout(rect=(0, 0, 1, 0.90))
        fig.savefig(OUT / f"ratios_{mat}.png", dpi=150, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    main()
