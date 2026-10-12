#!/usr/bin/env python3
"""Neutron ELASTIC collisions on W50 with parent KE >= 20 MeV: FLUKA (fluka_prodtally build_W, ICODE 100)
vs G4 native vs G4 interface (SteppingAction::WriteNeutronElasticCSV). Bands: 20-50,50-100,100-200,200-500,>=500 MeV.
Prints elastic collisions per primary, mean parent KE and mean fractional energy loss per collision."""
import csv, glob, os
HERE = os.path.dirname(os.path.abspath(__file__)); FP = os.path.join(HERE, "..", "fluka_prodtally", "runs_W")
BANDS = ["20-50MeV", "50-100MeV", "100-200MeV", "200-500MeV", "ge500MeV"]
def fl(E):
    nev = 0; c = [0.]*5; ein = [0.]*5; eout = [0.]*5
    for d in sorted(glob.glob(f"{FP}/{E}MeV/s*")):
        for f in glob.glob(d + "/pt.*.dat")[:1]:
            for l in open(f):
                t = l.split()
                if l.startswith("# events"): nev += int(t[2])
                elif t and t[0] == "ELAS":
                    i = int(t[1]) - 1; c[i] += float(t[2]); ein[i] += float(t[3]); eout[i] += float(t[4])
    return nev, c, ein, eout
def g4(b, E):
    d = {}
    for x in csv.reader(l for l in open(f"{HERE}/yield_{b}_{E}/NeutronElastic_G4_W_50cm_{E}MeV.csv") if not l.startswith("#")):
        d[x[0]] = list(map(float, x[1:4]))
    return d
rows = []
for E in (50, 200, 500):
    nev, c, ein, eout = fl(E); a = g4("native", E); b = g4("interface", E)
    print(f"\n=== {E} MeV: FLUKA {nev} evt, G4 20000 evt ===\n{'band':>11} | elastic coll/prim: FLK   nat   ifc | mean frac E loss: FLK    nat    ifc | mean E_in [MeV] FLK nat ifc")
    tf = tn = ti = 0
    for k, band in enumerate(BANDS):
        if c[k] == 0 and band not in a: continue
        F = (c[k]/nev, 1-eout[k]/ein[k] if ein[k] else 0, ein[k]/c[k] if c[k] else 0)
        def G(d):
            v = d.get(band, [0, 0, 0]); return (v[0]/20000, (v[1]-v[2])/v[1] if v[1] else 0, v[1]/v[0] if v[0] else 0)
        N, I = G(a), G(b); tf += F[0]; tn += N[0]; ti += I[0]
        print(f"{band:>11} | {F[0]:16.3f} {N[0]:6.3f} {I[0]:6.3f} | {F[1]:15.4f} {N[1]:6.4f} {I[1]:6.4f} | {F[2]:9.1f} {N[2]:5.1f} {I[2]:5.1f}")
        rows += [[E, band, "FLUKA", *F], [E, band, "native", *N], [E, band, "interface", *I]]
    print(f"{'TOTAL':>11} | {tf:16.3f} {tn:6.3f} {ti:6.3f}   ratio to FLUKA: native {tn/tf:.3f} interface {ti/tf:.3f}")
with open(os.path.join(HERE, "neutron_elastic_comparison.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["E_MeV", "band", "code", "elastic_coll_per_primary", "mean_frac_energy_loss", "mean_KEin_MeV"]); w.writerows(rows)
