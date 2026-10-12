#!/usr/bin/env python3
"""
FLUKA (standalone, custom USERDUMP tally) vs G4 native vs G4+FLUKA-interface: neutron
production per neutron-inelastic collision on W50, parent neutron KE >= 20 MeV.

FLUKA: fluka_prodtally/build_W/{mgdraw,prodtally}.f (ICODE 101 secondaries from GENSTK, KPART=8),
       runs in fluka_prodtally/runs_W/<E>MeV/s*/pt.*.dat  (10 jobs x 20k events; tally files are
       overwritten every 1000 events, so the last dump of each job is used).
G4:    SteppingAction::WriteNeutronYieldCSV, processes 'neutronInelastic' only, 20k events,
       zprofdiag/yield_{native,interface}_<E>/.
Parent-KE bands are MERGED so that the beam energy is never on a band edge (the primary sits
exactly at the beam energy and can be binned either side of an edge by FLUKA and G4):
  50 MeV : 20-50 | 50+  (50+ contains the primary's first collision)
  200 MeV: 20-50 | 50-100 | 100-500
  500 MeV: 20-50 | 50-100 | 100-200 | 200+
Quantities: collisions per primary, neutrons per collision (multiplicity), mean neutron KE [MeV].
Output: fluka_neutron_yield_comparison.csv
"""
import csv, glob, os, re, collections
HERE = os.path.dirname(os.path.abspath(__file__))
FP = os.path.join(HERE, "..", "fluka_prodtally", "runs_W")

# FLUKA bands (IP): 1=20-50 2=50-100 3=100-200 4=200-500 5=>=500
FLK_MERGE = {50: {"20-50": [1], "50+": [2, 3, 4, 5]},
             200: {"20-50": [1], "50-100": [2], "100-500": [3, 4]},
             500: {"20-50": [1], "50-100": [2], "100-200": [3], "200+": [4, 5]}}
G4_BAND = {"a_lt20MeV": None, "b_20-50MeV": (20, 50), "c_50-100MeV": (50, 100),
           "d_100-200MeV": (100, 200), "e_200-500MeV": (200, 500), "f_ge500MeV": (500, 1e9)}
G4_MERGE = {50: {"20-50": [(20, 50)], "50+": [(50, 100), (100, 200), (200, 500), (500, 1e9)]},
            200: {"20-50": [(20, 50)], "50-100": [(50, 100)], "100-500": [(100, 200), (200, 500)]},
            500: {"20-50": [(20, 50)], "50-100": [(50, 100)], "100-200": [(100, 200)],
                  "200+": [(200, 500), (500, 1e9)]}}
N_G4 = 20000


def load_fluka(E):
    nev = 0
    coll = collections.defaultdict(float)
    nneu = collections.defaultdict(float)
    keneu = collections.defaultdict(float)
    for d in sorted(glob.glob(os.path.join(FP, f"{E}MeV", "s*"))):
        fs = glob.glob(os.path.join(d, "pt.*.dat"))
        if not fs:
            continue
        for l in open(fs[0]):
            t = l.split()
            if not t:
                continue
            if l.startswith("# events"):
                nev += int(t[2])
            elif t[0] == "COLL" and int(t[1]) == 4:          # IT=4: target group 'other' (= W)
                coll[int(t[2])] += float(t[4])
            elif t[0] == "SPEC" and int(t[1]) == 4 and int(t[3]) == 8:   # KPART 8 = neutron
                nneu[int(t[2])] += float(t[4])
                keneu[int(t[2])] += float(t[5])           # summed KE [MeV]
    return nev, coll, nneu, keneu


def load_g4(build, E):
    p = os.path.join(HERE, f"yield_{build}_{E}", f"NeutronYieldPerCollision_G4_W_50cm_{E}MeV.csv")
    rows = [x for x in csv.reader(l for l in open(p) if not l.startswith("#"))]
    return {(x[0], x[1]): list(map(float, x[2:5])) for x in rows}     # coll, neutrons, KEsum


def g4_merged(d, bands):
    c = n = k = 0.
    for (proc, band), v in d.items():
        if proc != "neutronInelastic" or G4_BAND.get(band) is None:
            continue
        if G4_BAND[band] in bands:
            c += v[0]; n += v[1]; k += v[2]
    return c, n, k


out = []
for E in (50, 200, 500):
    nev, coll, nneu, keneu = load_fluka(E)
    g4n, g4i = load_g4("native", E), load_g4("interface", E)
    print(f"\n=== {E} MeV: FLUKA {nev} events; G4 {N_G4} events each ===")
    print(f"{'parent KE [MeV]':>15} | {'coll/prim  FLK  nat  ifc':>26} | {'mult  FLK  nat  ifc':>22} | {'<E_n> FLK  nat  ifc':>22}")
    for name, ips in FLK_MERGE[E].items():
        fc = sum(coll[i] for i in ips); fn = sum(nneu[i] for i in ips); fk = sum(keneu[i] for i in ips)
        vals = {"FLUKA": (fc / nev, fn / fc, fk / fn)}
        for lab, d in (("native", g4n), ("interface", g4i)):
            c, n, k = g4_merged(d, G4_MERGE[E][name])
            vals[lab] = (c / N_G4, n / c, k / n)
        f, a, b = vals["FLUKA"], vals["native"], vals["interface"]
        print(f"{name:>15} | {f[0]:8.3f} {a[0]:8.3f} {b[0]:8.3f} | {f[1]:6.2f} {a[1]:6.2f} {b[1]:6.2f} | {f[2]:6.2f} {a[2]:6.2f} {b[2]:6.2f}")
        for lab in ("FLUKA", "native", "interface"):
            out.append([E, name, lab] + list(vals[lab]))
    # totals over all >=20 MeV parent bands
    fc = sum(coll.values()); fn = sum(nneu.values())
    tot = {"FLUKA": (fc / nev, fn / nev)}
    for lab, d in (("native", g4n), ("interface", g4i)):
        c = n = 0.
        for (proc, band), v in d.items():
            if proc == "neutronInelastic" and G4_BAND.get(band) is not None:
                c += v[0]; n += v[1]
        tot[lab] = (c / N_G4, n / N_G4)
    print(f"{'TOTAL >=20MeV':>15} | coll/prim {tot['FLUKA'][0]:.3f} {tot['native'][0]:.3f} {tot['interface'][0]:.3f}"
          f" | neutrons/prim {tot['FLUKA'][1]:.2f} {tot['native'][1]:.2f} {tot['interface'][1]:.2f}"
          f"  (ratios to FLUKA: native {tot['native'][1]/tot['FLUKA'][1]:.3f}, interface {tot['interface'][1]/tot['FLUKA'][1]:.3f})")
    for lab in ("FLUKA", "native", "interface"):
        out.append([E, "TOTAL_ge20MeV", lab, tot[lab][0], tot[lab][1] / tot[lab][0], float("nan")])

with open(os.path.join(HERE, "fluka_neutron_yield_comparison.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["E_MeV", "parent_KE_band_MeV", "code", "collisions_per_primary", "neutrons_per_collision", "mean_neutron_KE_MeV"])
    w.writerows(out)
