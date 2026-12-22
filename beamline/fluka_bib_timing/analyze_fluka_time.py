#!/usr/bin/env python3
"""analyze_fluka_time.py -- FLUKA BIB CPU time per decay vs Geant4 + interface (+ Celeritas cap).

FLUKA: runs/s<seed>_n<N>/bib001.out ("Total CPU time used to follow all primary
particles", init excluded) and bib001_DET_LAT_hits.txt (NCASE JTRACK EKIN x y z t zdecay).
Geant4: ../runs/budget/{cut,k6}_s<seed>/RunTiming_BIB_mu+.csv and BIB_hits (CELERITAS_BIB_LOG.md Q21).

    python3 analyze_fluka_time.py
"""
import collections
import csv
import glob
import math
import os
import re

here = os.path.dirname(os.path.abspath(__file__))
budget = os.path.join(here, "..", "runs", "budget")

FLK = {8: "n", 7: "gamma", 3: "e-", 4: "e+", 1: "p", 10: "mu+", 11: "mu-"}
PDG = {"2112": "n", "22": "gamma", "11": "e-", "-11": "e+", "2212": "p", "-13": "mu+", "13": "mu-"}
NU = {"12", "-12", "14", "-14", "16", "-16"}


def mean_sd(v):
    m = sum(v) / len(v)
    sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else math.nan
    return m, sd


def fluka_runs():
    out = {}
    for d in sorted(glob.glob(os.path.join(here, "runs", "s*_n*"))):
        seed, n = map(int, re.match(r"s(\d+)_n(\d+)", os.path.basename(d)).groups())
        if seed == 0:  # smoke test
            continue
        f = os.path.join(d, "bib001.out")
        if not os.path.exists(f):
            continue
        txt = open(f, errors="replace").read()
        m = re.search(r"Total CPU time used to follow all primary particles:\s+([\d.E+-]+)", txt)
        k = re.search(r"Total number of primaries run:\s+(\d+)", txt)
        i = re.search(r"Total time used for initialization:\s+([\d.]+)", txt)
        if not (m and k):
            continue
        hits = collections.Counter()
        hf = os.path.join(d, "bib001_DET_LAT_hits.txt")
        if os.path.exists(hf):
            for line in open(hf):
                p = line.split()
                if len(p) >= 2:
                    hits[FLK.get(int(p[1]), "other")] += 1
        out[seed] = dict(cpu=float(m.group(1)), n=int(k.group(1)), init=float(i.group(1)) if i else math.nan, hits=hits)
    return out


def g4_runs(arm):
    out = {}
    for d in sorted(glob.glob(os.path.join(budget, f"{arm}_s*"))):
        seed = int(d.rsplit("_s", 1)[1])
        f = os.path.join(d, "RunTiming_BIB_mu+.csv")
        if not os.path.exists(f):
            continue
        r = next(csv.DictReader(l for l in open(f) if not l.startswith("#")))
        hits = collections.Counter()
        hf = os.path.join(d, "BIB_hits_BIB_mu+.csv")
        if os.path.exists(hf):
            for row in csv.DictReader(open(hf)):
                if row["pdg"] not in NU:
                    hits[PDG.get(row["pdg"], "other")] += 1
        out[seed] = dict(cpu=float(r["cpu_s"]), n=int(r["nevents"]), hits=hits)
    return out


fl, cut, k6 = fluka_runs(), g4_runs("cut"), g4_runs("k6")
print("CPU per decay, event loop only (s); same node, 4 runs at a time")
print(f"{'seed':>4} {'FLUKA':>8} {'G4+int':>8} {'G4 CPU-res':>11} {'G4/FLUKA':>9} {'(G4+Cel cap)/FLUKA':>19}")
for s in sorted(fl):
    f = fl[s]["cpu"] / fl[s]["n"]
    c = cut[s]["cpu"] / cut[s]["n"] if s in cut else math.nan
    k = k6[s]["cpu"] / k6[s]["n"] if s in k6 else math.nan
    print(f"{s:>4} {f:8.1f} {c:8.1f} {k:11.1f} {c / f:9.2f} {k / f:19.2f}")


def pooled(r):
    return sum(x["cpu"] for x in r.values()) / sum(x["n"] for x in r.values())


if fl:
    F, C, K = pooled(fl), pooled(cut), pooled(k6)
    per = [fl[s]["cpu"] / fl[s]["n"] for s in fl]
    m, sd = mean_sd(per)
    print(f"\nFLUKA pooled {F:.1f} s/decay over {sum(x['n'] for x in fl.values())} decays "
          f"(seed mean {m:.1f} +- {sd / math.sqrt(len(per)):.1f}); init {mean_sd([x['init'] for x in fl.values()])[0]:.0f} s")
    print(f"G4+interface pooled {C:.1f} s/decay -> G4+int / FLUKA = {C / F:.2f}")
    print(f"G4+interface CPU-resident (Celeritas limit, x{C / K:.1f}) {K:.1f} s/decay -> / FLUKA = {K / F:.2f}")
    for cap in (2.8, 2.5):
        print(f"  with Celeritas at x{cap}: {C / cap:.1f} s/decay -> / FLUKA = {C / cap / F:.2f}")

    print("\nDET_LAT entries per decay (neutrinos excluded)")
    for name, r in (("FLUKA", fl), ("G4 cut", cut)):
        n = sum(x["n"] for x in r.values())
        tot = collections.Counter()
        for x in r.values():
            tot.update(x["hits"])
        print(f"  {name:7s} " + "  ".join(f"{k} {v / n:.1f}" for k, v in tot.most_common()) + f"  (total {sum(tot.values()) / n:.1f})")
