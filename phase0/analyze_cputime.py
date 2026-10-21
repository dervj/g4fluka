#!/usr/bin/env python3
"""
analyze_cputime.py -- CPU-timing benchmark (CPU_TIMING_HANDOFF.md): per-event
CPU cost of lean G4 native, lean G4 + interface and standalone FLUKA, and
where G4 spends its time (the Celeritas EM-offload fraction).

    python3 analyze_cputime.py [campaign]        # default: cputime

Reads results/<campaign>/*/out_*.tar.gz (run_bench_job.sh output), unpacking
each into extract/. Writes results/<campaign>/analysis/:
  runs.csv       every run (one row per bench.csv row, plus platform/job)
  summary.csv    per platform / point / config: median ms per event
                 (event-loop CPU / events; init excluded), spread, init time
  consistency.csv  per-job (= per-machine) medians with CPU model, the
                 job-to-job max/min and the within-job repetition CV
  ratios.csv     G4 / FLUKA per-event CPU, formed per job (same machine),
                 median over jobs
  breakdown.csv  time fractions by particle category (the *_tb runs), with
                 EM = gamma + e- + e+ and the Amdahl bound 1 / (1 - f_EM)
  overhead.csv   *_tb vs plain per-event CPU (instrumentation cost)
  bib_fold.csv   BIB-neutron-weighted CPU per neutron and EM fraction
  cpu_per_event.png, time_breakdown.png

Per-event cost uses the whole event loop for every code. The G4 "warm"
figure (events after the first 10%) is kept in summary.csv as a check on
first-use data loading.
"""
import csv
import statistics as st
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from fold_bib import DEFAULT_SPECTRUM, load_spectrum, weights  # noqa: E402

HERE = Path(__file__).resolve().parent
CONFIGS = ("native", "interface", "fluka")
LABEL = {"native": "G4 native", "interface": "G4 + interface", "fluka": "FLUKA"}
COLOUR = {"native": "#eb6834", "interface": "#2a78d6", "fluka": "#1baf7a"}
# TimeBreakdown categories -> plotted groups (fixed order, reference palette slots 1-5)
GROUPS = [
    ("e±/γ (offloadable)", ("gamma", "e-", "e+"), "#2a78d6"),
    ("neutrons < 20 MeV (HP)", ("neutron_lt1eV", "neutron_1eV-20MeV"), "#eb6834"),
    ("neutrons ≥ 20 MeV", ("neutron_ge20MeV",), "#1baf7a"),
    ("p, π, ions", ("proton", "pion", "ion"), "#eda100"),
    ("other + event overhead", ("other", "event_overhead"), "#e87ba4"),
]
EM = ("gamma", "e-", "e+")


def unpack(campaign):
    base = HERE / "results" / campaign
    jobs = []
    for tgz in sorted(base.glob("*/out_*.tar.gz")):
        job = tgz.parent
        ext = job / "extract"
        if not (ext / "bench" / "bench.csv").exists():
            with tarfile.open(tgz) as t:
                names = t.getnames()
                if "site_fail.txt" in names or not any(n.endswith("bench.csv") for n in names):
                    print(f"skip {job.name}: no bench.csv")
                    continue
                t.extractall(ext, filter="data")
        jobs.append(job)
    return jobs


def parse_job(job):
    """Job-level info from the tag (bench_<plat>_<mat>_<E>MeV_sNN) and host.txt."""
    _, plat, mat, e, _ = job.name.split("_")
    host = {}
    for line in (job / "extract/bench/host.txt").read_text().splitlines():
        key, _, val = line.partition("=")
        host[key] = val   # first key of the line; the cpu_model value has spaces
    return dict(platform=plat, material=mat, energy=float(e[:-3]), job=job.name,
                host=host.get("host", "?").split(" ")[0], cpu=host.get("cpu_model", "?"))


def collect(campaign):
    runs, breakdown = [], []
    for job in unpack(campaign):
        info = parse_job(job)
        with open(job / "extract/bench/bench.csv") as f:
            for r in csv.DictReader(f):
                n = int(r["nevents"])
                row = dict(info, rep=int(r["rep"]), config=r["config"], nevents=n,
                           init_s=float(r["init_s"]), loop_cpu_s=float(r["loop_cpu_s"]),
                           ms_per_event=1e3 * float(r["loop_cpu_s"]) / n,
                           load1_before=float(r["load1_before"]), load1_after=float(r["load1_after"]))
                wn = r["warm_nevents"]
                row["warm_ms_per_event"] = (1e3 * float(r["warm_cpu_s"]) / int(wn)) if wn and int(wn) else ""
                runs.append(row)
        for tb in sorted((job / "extract/bench").glob("*_tb_r*/TimeBreakdown_*.csv")):
            cfg, rep = tb.parent.name.rsplit("_r", 1)
            with open(tb) as f:
                rows = list(csv.DictReader(line for line in f if not line.startswith("#")))
            sec = {r["category"]: float(r["seconds"]) for r in rows}
            steps = {r["category"]: int(r["steps"]) for r in rows}
            breakdown.append(dict(info, config=cfg.removesuffix("_tb"), rep=int(rep), seconds=sec, steps=steps))
    return runs, breakdown


def med(xs):
    return st.median(xs) if xs else float("nan")


def write_csv(path, rows, fields):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    campaign = sys.argv[1] if len(sys.argv) > 1 else "cputime"
    out = HERE / "results" / campaign / "analysis"
    out.mkdir(parents=True, exist_ok=True)
    runs, breakdown = collect(campaign)
    if not runs:
        sys.exit("no runs found")
    write_csv(out / "runs.csv", runs, ["platform", "material", "energy", "job", "host", "cpu", "rep", "config",
                                       "nevents", "init_s", "loop_cpu_s", "ms_per_event", "warm_ms_per_event",
                                       "load1_before", "load1_after"])

    by = defaultdict(list)
    for r in runs:
        by[(r["platform"], r["material"], r["energy"], r["config"])].append(r)
    points = sorted({k[:3] for k in by})

    summary = []
    for k in sorted(by):
        rs = by[k]
        ms = [r["ms_per_event"] for r in rs]
        warm = [r["warm_ms_per_event"] for r in rs if r["warm_ms_per_event"] != ""]
        summary.append(dict(platform=k[0], material=k[1], energy_MeV=k[2], config=k[3], nruns=len(rs),
                            njobs=len({r["job"] for r in rs}),
                            ms_per_event=med(ms), ms_min=min(ms), ms_max=max(ms),
                            warm_ms_per_event=med(warm) if warm else "",
                            init_s=med([r["init_s"] for r in rs]),
                            hosts=" ".join(sorted({r["host"].split(".")[0] for r in rs})),
                            cpus="; ".join(sorted({r["cpu"] for r in rs}))))
    write_csv(out / "summary.csv", summary, list(summary[0]))

    # machine-to-machine consistency: per job (= one machine) median, then
    # the spread of those across jobs, with each job's CPU model
    spread = []
    for k in sorted(by):
        per_job = defaultdict(list)
        cpu = {}
        for r in by[k]:
            per_job[r["job"]].append(r["ms_per_event"])
            cpu[r["job"]] = r["cpu"]
        jm = {j: med(v) for j, v in per_job.items()}
        rep_cv = [st.pstdev(v) / st.mean(v) for v in per_job.values() if len(v) > 1]
        spread.append(dict(platform=k[0], material=k[1], energy_MeV=k[2], config=k[3],
                           job_max_over_min=max(jm.values()) / min(jm.values()),
                           rep_cv_median=med(rep_cv) if rep_cv else "",
                           per_job=" | ".join(f"{cpu[j]}: {v:.4g}" for j, v in sorted(jm.items()))))
    write_csv(out / "consistency.csv", spread, list(spread[0]))
    S = {(s["platform"], s["material"], s["energy_MeV"], s["config"]): s for s in summary}

    # G4/FLUKA ratios within each job (same machine), then median over jobs
    ratios = []
    for p in points:
        per_job = defaultdict(dict)
        for cfg in ("native", "interface", "fluka"):
            for r in by.get((*p, cfg), []):
                per_job[r["job"]].setdefault(cfg, []).append(r["ms_per_event"])
        row = dict(platform=p[0], material=p[1], energy_MeV=p[2])
        for g4 in ("native", "interface"):
            rr = [med(v[g4]) / med(v["fluka"]) for v in per_job.values() if g4 in v and "fluka" in v]
            row[f"{g4}_over_fluka"] = med(rr)
            row[f"{g4}_over_fluka_jobs"] = " ".join(f"{x:.3f}" for x in rr)
        rr = [med(v["interface"]) / med(v["native"]) for v in per_job.values() if "interface" in v and "native" in v]
        row["interface_over_native"] = med(rr)
        ratios.append(row)
    write_csv(out / "ratios.csv", ratios, list(ratios[0]))

    # time breakdown: sum seconds over the tb runs of a point, then fractions
    bd = defaultdict(lambda: defaultdict(float))
    bsteps = defaultdict(lambda: defaultdict(int))
    em_runs = defaultdict(list)
    for b in breakdown:
        key = (b["platform"], b["material"], b["energy"], b["config"])
        tot = sum(b["seconds"].values())
        for c, s in b["seconds"].items():
            bd[key][c] += s
            bsteps[key][c] += b["steps"][c]
        em_runs[key].append(sum(b["seconds"][c] for c in EM) / tot if tot else float("nan"))
    brows = []
    for key in sorted(bd):
        tot = sum(bd[key].values())
        f_em = sum(bd[key][c] for c in EM) / tot
        row = dict(platform=key[0], material=key[1], energy_MeV=key[2], config=key[3], nruns=len(em_runs[key]),
                   f_em=f_em, f_em_min=min(em_runs[key]), f_em_max=max(em_runs[key]),
                   amdahl_max_speedup=1 / (1 - f_em) if f_em < 1 else float("inf"))
        for c in bd[key]:
            row[f"f_{c}"] = bd[key][c] / tot
            row[f"ns_per_step_{c}"] = 1e9 * bd[key][c] / bsteps[key][c] if bsteps[key][c] else ""
        brows.append(row)
    if brows:
        fields = list(brows[0])
        write_csv(out / "breakdown.csv", brows, fields)

    # instrumentation overhead: tb vs plain, per job, median
    ov = []
    for p in points:
        for g4 in ("native", "interface"):
            per_job = defaultdict(lambda: defaultdict(list))
            for cfg in (g4, g4 + "_tb"):
                for r in by.get((*p, cfg), []):
                    per_job[r["job"]][cfg].append(r["ms_per_event"])
            rr = [med(v[g4 + "_tb"]) / med(v[g4]) for v in per_job.values() if v[g4] and v[g4 + "_tb"]]
            if rr:
                ov.append(dict(platform=p[0], material=p[1], energy_MeV=p[2], config=g4, tb_over_plain=med(rr)))
    if ov:
        write_csv(out / "overhead.csv", ov, list(ov[0]))

    # BIB fold (count-weighted: per BIB neutron)
    spec = load_spectrum(DEFAULT_SPECTRUM)
    fold = []
    for plat in sorted({p[0] for p in points}):
        for mat in ("W", "BPE"):
            grid = sorted({p[2] for p in points if p[0] == plat and p[1] == mat})
            if len(grid) < 2:
                continue
            w = weights(grid, spec, energy_weighted=False)
            row = dict(platform=plat, material=mat, spectrum=DEFAULT_SPECTRUM.name)
            for cfg in CONFIGS:
                t = np.array([S[(plat, mat, e, cfg)]["ms_per_event"] if (plat, mat, e, cfg) in S else np.nan
                              for e in grid])
                row[f"{cfg}_ms_per_neutron"] = float(np.sum(w * t) / np.sum(w))
                if cfg != "fluka":
                    key = lambda e: (plat, mat, e, cfg)  # noqa: E731
                    fem = np.array([next((b["f_em"] for b in brows if (b["platform"], b["material"],
                                         b["energy_MeV"], b["config"]) == key(e)), np.nan) for e in grid])
                    row[f"{cfg}_f_em"] = float(np.sum(w * t * fem) / np.sum(w * t))
                    row[f"{cfg}_amdahl"] = 1 / (1 - row[f"{cfg}_f_em"])
            for g4 in ("native", "interface"):
                row[f"{g4}_over_fluka"] = row[f"{g4}_ms_per_neutron"] / row["fluka_ms_per_neutron"]
            fold.append(row)
    if fold:
        write_csv(out / "bib_fold.csv", fold, list(fold[0]))

    plot_cpu(S, points, out)
    if brows:
        plot_breakdown(brows, out)
    print_report(summary, ratios, brows, ov, fold)


def plot_cpu(S, points, out):
    plats = sorted({p[0] for p in points})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), constrained_layout=True)
    for ax, mat in zip(axes, ("W", "BPE")):
        for plat, ls in zip(plats, ("-", "--")):
            for cfg in CONFIGS:
                es = sorted(p[2] for p in points if p[:2] == (plat, mat) and (*p, cfg) in S)
                if not es:
                    continue
                y = [S[(plat, mat, e, cfg)]["ms_per_event"] for e in es]
                lo = [S[(plat, mat, e, cfg)]["ms_min"] for e in es]
                hi = [S[(plat, mat, e, cfg)]["ms_max"] for e in es]
                ax.plot(es, y, ls, color=COLOUR[cfg], lw=2, marker="o", ms=5,
                        label=f"{LABEL[cfg]} ({plat})")
                ax.fill_between(es, lo, hi, color=COLOUR[cfg], alpha=0.15, lw=0)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("Neutron kinetic energy [MeV]")
        ax.set_title({"W": "W 50 cm", "BPE": "BPE 10.5 cm"}[mat], loc="left")
        ax.grid(True, which="major", color="#e4e3df", lw=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("CPU per primary, event loop [ms]")
    axes[1].legend(frameon=False, fontsize=8)
    fig.savefig(out / "cpu_per_event.png", dpi=150)
    plt.close(fig)


def plot_breakdown(brows, out):
    plats = sorted({b["platform"] for b in brows})
    for plat in plats:
        fig, axes = plt.subplots(2, 2, figsize=(10, 6), sharey=True, constrained_layout=True)
        for i, mat in enumerate(("W", "BPE")):
            for j, cfg in enumerate(("native", "interface")):
                ax = axes[i, j]
                rows = sorted((b for b in brows if (b["platform"], b["material"], b["config"]) == (plat, mat, cfg)),
                              key=lambda b: b["energy_MeV"])
                x = np.arange(len(rows))
                bottom = np.zeros(len(rows))
                for name, cats, col in GROUPS:
                    v = np.array([sum(b.get(f"f_{c}", 0.) for c in cats) for b in rows])
                    ax.bar(x, v, 0.75, bottom=bottom, color=col, edgecolor="white", lw=1, label=name)
                    bottom += v
                ax.set_xticks(x, [f"{b['energy_MeV']:g}" for b in rows])
                ax.set_ylim(0, 1)
                ax.set_title(f"{ {'W': 'W 50 cm', 'BPE': 'BPE 10.5 cm'}[mat] }, {LABEL[cfg]}", loc="left", fontsize=10)
                for s in ("top", "right"):
                    ax.spines[s].set_visible(False)
                if i == 1:
                    ax.set_xlabel("Neutron kinetic energy [MeV]")
                if j == 0:
                    ax.set_ylabel("Fraction of event-loop time")
        axes[0, 1].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.0, 1.0))
        fig.savefig(out / f"time_breakdown_{plat}.png", dpi=150)
        plt.close(fig)


def print_report(summary, ratios, brows, ov, fold):
    print("\nms per primary (event-loop CPU, median) -- native / interface / FLUKA; init s")
    S = {(s["platform"], s["material"], s["energy_MeV"], s["config"]): s for s in summary}
    for plat, mat, e in sorted({k[:3] for k in S}):
        g = lambda c, f="ms_per_event": S.get((plat, mat, e, c), {}).get(f, float("nan"))  # noqa: E731
        print(f"  {plat:8s} {mat:4s} {e:7g}  {g('native'):9.4f} / {g('interface'):9.4f} / {g('fluka'):9.4f}"
              f"   init {g('native', 'init_s'):5.1f} / {g('interface', 'init_s'):5.1f} / {g('fluka', 'init_s'):5.1f}")
    print("\nG4 / FLUKA per-event CPU (per-job, median): native  interface  interface/native")
    for r in ratios:
        print(f"  {r['platform']:8s} {r['material']:4s} {r['energy_MeV']:7g}  {r['native_over_fluka']:6.2f}"
              f"  {r['interface_over_fluka']:6.2f}  {r['interface_over_native']:6.2f}")
    if brows:
        print("\nEM (e+-/gamma) time fraction, Amdahl bound; HP-neutron fraction")
        for b in brows:
            hp = b.get("f_neutron_lt1eV", 0) + b.get("f_neutron_1eV-20MeV", 0)
            print(f"  {b['platform']:8s} {b['material']:4s} {b['energy_MeV']:7g} {b['config']:9s}"
                  f"  f_EM {b['f_em']:.3f}  x{b['amdahl_max_speedup']:.2f}   f_HP {hp:.3f}")
    if ov:
        print("\nbreakdown instrumentation overhead (tb / plain):",
              " ".join(f"{o['tb_over_plain']:.3f}" for o in ov))
    for f in fold:
        print(f"\nBIB fold {f['platform']} {f['material']}: ms/neutron native {f['native_ms_per_neutron']:.3f}"
              f" interface {f['interface_ms_per_neutron']:.3f} FLUKA {f['fluka_ms_per_neutron']:.3f};"
              f" f_EM native {f.get('native_f_em', float('nan')):.3f} interface {f.get('interface_f_em', float('nan')):.3f}")


if __name__ == "__main__":
    main()
