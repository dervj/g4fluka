#!/usr/bin/env python3
"""analyze_firsthit.py -- single-particle SR test (CELERITAS_BIB_LOG.md Q25). Same e+ list in four
arms, showers off (tracks killed on first entry into material): FLUKA SR on/off (fh_fl_sron/sroff),
G4 + interface SR on/off (fh_g4_sr1/sr0). Per e+: where it first hits material and with what
energy; SR photon energy reaching material and where."""
import csv, collections, sys, os
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
prim = list(csv.DictReader(open(f"{here}/prim_hot.csv")))
def fl(tag):
    ep, sr = {}, collections.defaultdict(list)
    for l in open(f"{here}/runs/{tag}/bib001_FirstHit_hits.txt"):
        p = l.split(); ev = int(p[0]) - 1; jt = int(p[1]); e = float(p[3]); z = float(p[6]); reg = p[9] if len(p) > 9 else "?"
        if jt in (3, 4) and int(p[2]) == 1 and ev not in ep: ep[ev] = (e, z, reg)
        elif jt == 7 and abs(e - 0.000511) > 2e-6: sr[ev].append((e, z, reg))
    return ep, sr
def g4(tag):
    ep, sr = {}, collections.defaultdict(list)
    for r in csv.DictReader(open(f"{here}/runs/{tag}/BIB_firsthit_BIB_mu+.csv")):
        ev = int(r["event"]); e = float(r["ekin_GeV"]); z = float(r["z_cm"]); reg = r["to"].replace("_lv", "")
        if r["creator"] == "primary": ep[ev] = (e, z, reg)
        elif r["pdg"] == "22": sr[ev].append((e, z, reg))
    return ep, sr
arms = {"FLUKA SR on": fl("fh_fl_sron"), "FLUKA SR off": fl("fh_fl_sroff"),
        "G4 SR on": g4("fh_g4_sr1"), "G4 SR off": g4("fh_g4_sr0")}
N = min(max(a[0].keys()) + 1 for a in arms.values())
E0 = np.array([float(prim[i]["ekin_GeV"]) for i in range(N)])
z0 = np.array([float(prim[i]["z_cm"]) for i in range(N)])
print(f"{N} e+ from prim_hot.csv (decay z >= -50 m), mean E0 {E0.mean():.0f} GeV\n")
print(f"{'arm':13s} {'e+ hit':>7s} {'<E_hit>/E0':>10s} {'SR to matl':>11s} {'SR/E0':>7s} {'(E_hit+SR)/E0':>13s} {'z_hit median':>12s}")
res = {}
for k, (ep, sr) in arms.items():
    eh = np.array([ep[i][0] if i in ep else np.nan for i in range(N)])
    zh = np.array([ep[i][1] if i in ep else np.nan for i in range(N)])
    es = np.array([sum(x[0] for x in sr.get(i, [])) for i in range(N)])
    res[k] = (eh, zh, es)
    ok = ~np.isnan(eh)
    print(f"{k:13s} {ok.sum():7d} {np.nansum(eh)/E0.sum():10.3f} {es.sum()/N:9.1f} GeV {es.sum()/E0.sum():7.3f} {(np.nansum(eh)+es.sum())/E0.sum():13.3f} {np.nanmedian(zh)/100:10.2f} m")
print("\nPaired e+ impact point (same e+): |dz| between arms")
for a, b in (("G4 SR off", "FLUKA SR off"), ("G4 SR on", "FLUKA SR on"), ("FLUKA SR on", "FLUKA SR off"), ("G4 SR on", "G4 SR off")):
    dz = np.abs(res[a][1] - res[b][1]) / 100; ok = ~np.isnan(dz)
    print(f"  {a:12s} vs {b:12s}: median {np.median(dz[ok]):.3f} m, >1 m in {np.mean(dz[ok] > 1):.2f}, same region {np.mean([arms[a][0].get(i,(0,0,'x'))[2]==arms[b][0].get(i,(0,0,'y'))[2] for i in range(N)]):.2f}")
# SR energy reaching material by z bin and by region
print("\nSR photon energy reaching material per e+ [GeV], by impact z (m)")
bins = [-60, -50, -40, -30, -20, -15, -10, -6, -2, 2, 6, 100]
print("  z bin      " + "".join(f"{k:>14s}" for k in arms))
for lo, hi in zip(bins[:-1], bins[1:]):
    row = []
    for k, (ep, sr) in arms.items():
        row.append(sum(e for i in range(N) for (e, z, r) in sr.get(i, []) if lo <= z / 100 < hi) / N)
    print(f"  [{lo:4d},{hi:4d})" + "".join(f"{x:14.2f}" for x in row))
print("\ne+ energy at first hit per e+ [GeV], by impact z (m)")
for lo, hi in zip(bins[:-1], bins[1:]):
    row = []
    for k, (ep, sr) in arms.items():
        row.append(sum(ep[i][0] for i in range(N) if i in ep and lo <= ep[i][1] / 100 < hi) / N)
    print(f"  [{lo:4d},{hi:4d})" + "".join(f"{x:14.2f}" for x in row))
print("\nTop regions hit (e+ + SR energy per e+, GeV)")
for k, (ep, sr) in arms.items():
    c = collections.Counter()
    for i in range(N):
        if i in ep: c[ep[i][2]] += ep[i][0] / N
        for (e, z, r) in sr.get(i, []): c[r] += e / N
    print(f"  {k:13s} " + ", ".join(f"{r} {v:.0f}" for r, v in c.most_common(6)))
