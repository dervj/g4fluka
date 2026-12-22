#!/usr/bin/env python3
"""analyze_paired.py -- paired-decay DET_LAT comparison (CELERITAS_BIB_LOG.md Q26+). Every arm
replays the same primaries list (prim_hot.csv: decays with z >= -50 m), so decay i is the same e+
in every arm. Runs: runs/full_<arm>_o<offset>_n<n>/ (FLUKA: bib001_DET_LAT_hits.txt; G4:
BIB_hits_BIB_mu+.csv). Kinetic energy entering DET_LAT, neutrinos excluded; in time = -5..15 ns.
Only decays present in every requested arm are used. 68% intervals: bootstrap over decays,
resampled jointly across arms (paired)."""
import csv, collections, glob, os, re, sys, random
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
FLK = {8: "n", 7: "gamma", 3: "e", 4: "e", 1: "p", 2: "p", 10: "mu", 11: "mu", 13: "pi", 14: "pi"}
FNU = {5, 6, 27, 28, 43, 44}
PDG = {2112: "n", 22: "gamma", 11: "e", -11: "e", 2212: "p", 13: "mu", -13: "mu", 211: "pi", -211: "pi"}
GNU = {12, -12, 14, -14, 16, -16}
QTY = ["all", "all_n", "all_g", "in", "in_n", "in_g", "in_n_fast", "late_n_fast", "late_n_slow", "N_n", "N_g"]


def fluka_done(d):
    """FLUKA run finished: bib001.out (local runs) or summary.txt (OSPool jobs, ospool/collect_bibval.py)"""
    for f in ("bib001.out", "summary.txt"):
        if os.path.exists(f"{d}/{f}") and "Total CPU time used to follow" in open(f"{d}/{f}", errors="replace").read():
            return True
    return False

def blank(): return collections.defaultdict(lambda: collections.defaultdict(float))
def add(d, sp, e, t):
    d["all"] += e; inn = -5 <= t <= 15
    if sp == "n":
        d["all_n"] += e; d["N_n"] += 1
        if inn: d["in_n"] += e; d["in"] += e
        if inn and e > 1e-3: d["in_n_fast"] += e
        if not inn and e > 1e-3: d["late_n_fast"] += e
        if not inn and e <= 1e-3: d["late_n_slow"] += e
    elif sp == "gamma":
        d["all_g"] += e; d["N_g"] += 1
        if inn: d["in_g"] += e; d["in"] += e
    elif inn: d["in"] += e

def load(arm):
    """returns {decay: {qty: GeV}}, set of decays covered"""
    out = blank(); covered = set()
    for d in sorted(glob.glob(f"{here}/runs/full_{arm}_o*_n*")):
        m = re.search(r"_o(\d+)_n(\d+)$", d); off, n = int(m.group(1)), int(m.group(2))
        if os.path.exists(f"{d}/bib001_DET_LAT_hits.txt"):
            if not fluka_done(d):
                print(f"  [skip unfinished {os.path.basename(d)}]", file=sys.stderr); continue
            for l in open(f"{d}/bib001_DET_LAT_hits.txt"):
                p = l.split(); jt = int(p[1])
                if jt in FNU: continue
                add(out[off + int(p[0]) - 1], FLK.get(jt, "other"), float(p[2]), float(p[6]) * 1e9)
            covered |= set(range(off, off + n))
        elif os.path.exists(f"{d}/BIB_hits_BIB_mu+.csv"):
            done = set(range(n))
            if not os.path.exists(f"{d}/RunTiming_BIB_mu+.csv"):
                # stopped run: events up to the last started one are complete (Q26: full_g4_sr1 stopped in
                # event 58 by the navigator overlap check)
                started = [int(r["event"]) for r in csv.DictReader(open(f"{d}/BIB_decays_BIB_mu+.csv"))]
                done = set(range(max(started))) if started else set()
                print(f"  [{os.path.basename(d)} stopped: using events 0..{max(started) - 1}]", file=sys.stderr)
            for r in csv.DictReader(open(f"{d}/BIB_hits_BIB_mu+.csv")):
                pdg = int(r["pdg"])
                if pdg in GNU or int(r["event"]) not in done: continue
                add(out[off + int(r["event"])], PDG.get(pdg, "other"), float(r["ekin_GeV"]), float(r["t_ns"]))
            covered |= {off + e for e in done}
        else:
            print(f"  [skip unfinished {os.path.basename(d)}]", file=sys.stderr)
    return out, covered

def main(arms, ref):
    data = {a: load(a) for a in arms}
    dec = sorted(set.intersection(*(c for _, c in data.values())))
    print(f"{len(dec)} paired decays (hot stratum, decay z >= -50 m) in arms: {', '.join(arms)}\n")
    X = {a: {q: np.array([data[a][0][i][q] for i in dec]) * 1e3 for q in QTY} for a in arms}  # MeV
    rng = np.random.default_rng(1); B = 4000
    idx = rng.integers(0, len(dec), size=(B, len(dec)))
    print(f"{'MeV per decay':14s}" + "".join(f"{a:>16s}" for a in arms) + "".join(f"{a+'/'+ref:>26s}" for a in arms if a != ref))
    for q in QTY:
        row = f"{q:14s}" + "".join(f"{X[a][q].mean():16.3f}" for a in arms)
        for a in arms:
            if a == ref: continue
            num = X[a][q][idx].sum(1); den = X[ref][q][idx].sum(1)
            r = num[den > 0] / den[den > 0]; lo, hi = np.percentile(r, [16, 84])
            tot = X[ref][q].sum()
            row += f"{(X[a][q].sum()/tot if tot else float('nan')):12.2f} [{lo:5.2f},{hi:5.2f}]"
        print(row)
    print("\nTop-5 decays by total KE (decay index: MeV per arm)")
    tot = sum(X[a]["all"] for a in arms)
    for j in np.argsort(-tot)[:8]:
        print(f"  decay {dec[j]:4d}: " + "  ".join(f"{a} {X[a]['all'][j]:8.1f}" for a in arms))
    for a in arms:
        x = np.sort(X[a]["all"])[::-1]; print(f"  top-2 share {a}: {x[:2].sum()/x.sum():.2f}")

if __name__ == "__main__":
    arms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["fl_sron", "g4_sr0", "g4_sr1"]
    main(arms, arms[0])
