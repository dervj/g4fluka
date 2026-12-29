#!/usr/bin/env python3
"""compare.py -- check run_bib.sh outputs against the validated per-decay reference.

  compare.py RUNDIR [RUNDIR ...] [--ref ref_perdecay.csv] [--arms g4,celer_cpu,celer_gpu,fluka]

RUNDIRs are run_bib.sh output directories from configs/bibval_near.cfg or bibval_far.cfg
(a decay list replayed from PRIM_OFFSET; stratum taken from the list name). Incomplete runs
(no done.txt) are skipped. Decays common to the new runs and each reference arm are paired;
ratios are new / arm with 68% bootstrap intervals over decays. With both strata present, an
unbiased per-muon-decay row combines them with W_near = 0.2291 (ospool/README.md).

What to expect (phase0/CELERITAS_BIB_LOG.md Q28, Q37, Q38): per-decay energy has CV 4-8
(rare GeV bursts), so energy ratios need >= 1000 near decays to mean anything; counts
(N_n, N_g) and in-time quantities converge first. Same stack + same seeds -> identical
per-decay values (ratio exactly 1.00 against the arm the stack reproduces).

Also prints the event-loop CPU time per decay from RunTiming (init excluded) and the
whole-job wall time per decay from provenance.txt (init included).
Needs only numpy.
"""
import argparse, collections, csv, glob, os, re, sys
import numpy as np

W_NEAR = 0.2291
QTY = ["all", "all_n", "all_g", "in", "in_n", "in_g", "in_n_fast", "late_n_fast", "late_n_slow", "N_n", "N_g"]
LABEL = {"all": "all times, total E", "all_n": "all times, n E", "all_g": "all times, γ E",
         "in": "in time, total E", "in_n": "in time, n E", "in_g": "in time, γ E",
         "in_n_fast": "in time, n>1 MeV E", "late_n_fast": "late n>1 MeV E",
         "late_n_slow": "late n<1 MeV E", "N_n": "n count", "N_g": "γ count"}
PDG = {2112: "n", 22: "gamma"}
NU = {12, -12, 14, -14, 16, -16}


def add(d, sp, e, t):  # e in MeV, t in ns; same definitions as yieldgap/analyze_paired.py
    d["all"] += e; inn = -5 <= t <= 15
    if sp == "n":
        d["all_n"] += e; d["N_n"] += 1
        if inn: d["in_n"] += e; d["in"] += e
        if inn and e > 1: d["in_n_fast"] += e
        if not inn and e > 1: d["late_n_fast"] += e
        if not inn and e <= 1: d["late_n_slow"] += e
    elif sp == "gamma":
        d["all_g"] += e; d["N_g"] += 1
        if inn: d["in_g"] += e; d["in"] += e
    elif inn: d["in"] += e


def read_run(d):
    prov = open(f"{d}/provenance.txt").read()
    m = re.search(r"celeritas (\S+) n (\d+) seed (\d+) offset (\d+)", prov)
    if not m: raise ValueError(f"{d}: no run line in provenance.txt")
    cel, n, off = m.group(1), int(m.group(2)), int(m.group(4))
    if "prim_hot6k.csv" in prov: s = "near"
    elif "prim_cold.csv" in prov: s = "far"
    else: raise ValueError(f"{d}: not a replay of prim_hot6k.csv or prim_cold.csv")
    out = collections.defaultdict(lambda: collections.defaultdict(float))
    for r in csv.DictReader(open(f"{d}/BIB_hits_BIB_mu+.csv")):
        pdg = int(r["pdg"])
        if pdg in NU: continue
        add(out[off + int(r["event"])], PDG.get(pdg, "other"), float(r["ekin_GeV"]) * 1e3, float(r["t_ns"]))
    cpu = None
    rt = f"{d}/RunTiming_BIB_mu+.csv"
    if os.path.exists(rt):
        row = list(csv.DictReader(l for l in open(rt) if not l.startswith("#")))[0]
        cpu = float(row["cpu_s"])
    w = re.search(r"Elapsed \(wall\) ([\d.]+)", prov)
    return s, cel, set(range(off, off + n)), out, cpu, float(w.group(1)) if w else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--ref", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "ref_perdecay.csv"))
    ap.add_argument("--arms", default="g4,celer_cpu,celer_gpu,fluka")
    a = ap.parse_args()
    arms = a.arms.split(",")

    new = {"near": {}, "far": {}}; cov = {"near": set(), "far": set()}
    timing = collections.defaultdict(lambda: [0, 0.0, 0.0, 0])  # (stratum, mode): decays, cpu, wall, jobs
    for pat in a.runs:
        for d in sorted(glob.glob(pat)):
            if not os.path.exists(f"{d}/done.txt"):
                print(f"[skip {d}: no done.txt]", file=sys.stderr); continue
            s, cel, c, out, cpu, wall = read_run(d)
            if cov[s] & c: print(f"[warning: {d} repeats decays already read]", file=sys.stderr)
            cov[s] |= c
            for i in c: new[s][i] = out[i]
            t = timing[(s, cel)]; t[0] += len(c); t[3] += 1
            t[1] += cpu or 0.0; t[2] += wall or 0.0

    ref = {"near": collections.defaultdict(dict), "far": collections.defaultdict(dict)}
    for r in csv.DictReader(open(a.ref)):
        ref[r["stratum"]][r["arm"]][int(r["decay"])] = np.array([float(r[q]) for q in QTY])

    rng = np.random.default_rng(3); B = 4000
    paired = {}
    for s in ("near", "far"):
        if not cov[s]: continue
        print(f"\n== {s}: {len(cov[s])} new decays")
        for arm in arms:
            dec = sorted(cov[s] & set(ref[s][arm]))
            if not dec: print(f"  vs {arm}: no common decays"); continue
            X = np.array([[new[s][i][q] for q in QTY] for i in dec]); R = np.array([ref[s][arm][i] for i in dec])
            paired[(s, arm)] = (X, R)
            idx = rng.integers(0, len(dec), size=(B, len(dec)))
            same = np.allclose(X, R, rtol=1e-5, atol=1e-9)
            print(f"  vs {arm} on {len(dec)} paired decays" + ("  -> IDENTICAL per decay" if same else ""))
            print(f"    {'per decay':20s}{'new':>10s}{arm:>12s}{'new/' + arm:>16s}   68%")
            for k, q in enumerate(QTY):
                num, den = X[:, k][idx].sum(1), R[:, k][idx].sum(1)
                r = num[den > 0] / den[den > 0]
                tot = R[:, k].sum()
                lo, hi = np.percentile(r, [16, 84]) if len(r) else (np.nan, np.nan)
                print(f"    {LABEL[q]:20s}{X[:, k].mean():10.3f}{R[:, k].mean():12.3f}"
                      f"{(X[:, k].sum() / tot if tot else np.nan):16.2f}   [{lo:.2f}, {hi:.2f}]")

    for arm in arms:
        if ("near", arm) in paired and ("far", arm) in paired:
            print(f"\n== unbiased per muon decay (W_near = {W_NEAR}) vs {arm}")
            idx = {s: rng.integers(0, len(paired[(s, arm)][0]), size=(B, len(paired[(s, arm)][0]))) for s in ("near", "far")}
            for k, q in enumerate(QTY):
                comb = lambda j, ix: sum(w * paired[(s, arm)][j][:, k][ix[s]].mean(-1) for s, w in (("near", W_NEAR), ("far", 1 - W_NEAR)))
                full = {s: np.arange(len(paired[(s, arm)][0])) for s in ("near", "far")}
                n0, d0 = comb(0, full), comb(1, full)
                r = comb(0, idx) / comb(1, idx)
                lo, hi = np.nanpercentile(r, [16, 84])
                print(f"    {LABEL[q]:20s}{n0:10.3f}{d0:12.3f}{(n0 / d0 if d0 else np.nan):16.2f}   [{lo:.2f}, {hi:.2f}]")

    print("\n== timing (event loop CPU from RunTiming, init excluded; wall from provenance, init included)")
    for (s, cel), (n, cpu, wall, jobs) in sorted(timing.items()):
        print(f"  {s:4s} celeritas={cel:4s} jobs {jobs:3d} decays {n:5d}  event-loop CPU {cpu / n:7.1f} s/decay"
              f"  job wall {wall / n:7.1f} s/decay")


if __name__ == "__main__":
    main()
