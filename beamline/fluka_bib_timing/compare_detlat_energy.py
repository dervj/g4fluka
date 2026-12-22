#!/usr/bin/env python3
"""compare_detlat_energy.py -- kinetic energy entering DET_LAT per decay, FLUKA vs G4+interface
(timing runs, CELERITAS_BIB_LOG.md Q23/Q24). Neutrinos excluded. In time: -5..15 ns from the
bunch crossing (as phase0/bib/bib_composition.py). Errors: bootstrap over decays."""
import csv, random, collections, os
here = os.path.dirname(os.path.abspath(__file__))
FLK = {8: "n", 7: "gamma", 3: "e", 4: "e", 1: "p", 10: "mu", 11: "mu", 13: "pi", 14: "pi"}
PDG = {"2112": "n", "22": "gamma", "11": "e", "-11": "e", "2212": "p", "13": "mu", "-13": "mu", "211": "pi", "-211": "pi"}
NU = {"12", "-12", "14", "-14", "16", "-16"}
SP = ["n", "gamma", "e", "p", "mu", "pi", "other"]

def blank(): return [collections.defaultdict(float) for _ in range(100)]
fl = {k: blank() for k in ("E", "Ein", "N")}
for s in range(4):
    for l in open(f"{here}/runs/s{s+1}_n25/bib001_DET_LAT_hits.txt"):
        p = l.split(); d = 25 * s + int(p[0]) - 1; sp = FLK.get(int(p[1]), "other")
        e, t = float(p[2]), float(p[6]) * 1e9
        fl["E"][d][sp] += e; fl["N"][d][sp] += 1
        if -5 <= t <= 15: fl["Ein"][d][sp] += e
g4 = {k: blank() for k in ("E", "Ein", "N")}
for s in range(4):
    for r in csv.DictReader(open(f"{here}/../runs/budget/cut_s{s+1}/BIB_hits_BIB_mu+.csv")):
        if r["pdg"] in NU: continue
        d = 25 * s + int(r["event"]); sp = PDG.get(r["pdg"], "other")
        e, t = float(r["ekin_GeV"]), float(r["t_ns"])
        g4["E"][d][sp] += e; g4["N"][d][sp] += 1
        if -5 <= t <= 15: g4["Ein"][d][sp] += e

def tot(a, sp=None): return sum((v[sp] if sp else sum(v.values())) for v in a) / len(a)
random.seed(1)
def boot_ratio(a, b, sp=None, n=4000):
    xa = [(v[sp] if sp else sum(v.values())) for v in a]; xb = [(v[sp] if sp else sum(v.values())) for v in b]
    rs = []
    for _ in range(n):
        A = sum(random.choice(xa) for _ in xa); B = sum(random.choice(xb) for _ in xb)
        if B > 0: rs.append(A / B)
    rs.sort(); return rs[len(rs) // 2], rs[int(0.16 * len(rs))], rs[int(0.84 * len(rs))]
def top2(a, sp=None):
    x = sorted(((v[sp] if sp else sum(v.values())) for v in a), reverse=True); t = sum(x)
    return sum(x[:2]) / t if t else 0

for key, lab in (("N", "entries per decay"), ("E", "KE per decay, all times (GeV)"), ("Ein", "KE per decay, in time -5..15 ns (GeV)")):
    print(f"\n{lab}")
    print(f"  {'species':7s} {'FLUKA':>10s} {'G4+int':>10s} {'G4/FLUKA (68% boot)':>22s} {'top-2 decay share F / G4':>26s}")
    for sp in SP + [None]:
        F, G = tot(fl[key], sp), tot(g4[key], sp)
        if F == 0 and G == 0: continue
        m, lo, hi = boot_ratio(g4[key], fl[key], sp)
        print(f"  {sp or 'TOTAL':7s} {F:10.4g} {G:10.4g} {G/F if F else float('nan'):8.2f} [{lo:.2f}, {hi:.2f}]   {top2(fl[key], sp):10.2f} / {top2(g4[key], sp):.2f}")
