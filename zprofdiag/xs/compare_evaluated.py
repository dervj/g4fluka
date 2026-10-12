#!/usr/bin/env python3
"""
Compare Geant4 native / FLUKA-interface neutron nonelastic cross sections on natural W
(xs_native.csv, xs_interface.csv from xsprobe) against two evaluated libraries:
  JENDL/HE-2007  (IAEA-NDS ENDF download, W-182/183/184/186, to 3 GeV)
  TENDL-2023     (IAEA-NDS ENDF download, W-182/183/184/186, to 200 MeV)
Natural abundances (atom %): 182:26.50 183:14.31 184:30.64 186:28.43 (renormalised).
Nonelastic: TENDL = MT3; JENDL/HE = MT1 - MT2 (no MT3 provided).
Also prints TENDL's channel breakdown to show which reaction channels make up the
nonelastic cross section across the 20-100 MeV window.
Writes xs_vs_evaluated.csv and channel_breakdown_TENDL2023.csv.
"""
import re, glob, csv, numpy as np
from endf_mf3 import read_mf3, interp

AB = {182: 26.50, 183: 14.31, 184: 30.64, 186: 28.43}
tot = sum(AB.values()); AB = {k: v/tot for k, v in AB.items()}

def rd(p):
    d = {}
    for l in open(p):
        m = re.match(r"^([\d.]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)$", l.strip())
        if m: d[float(m.group(1))] = float(m.group(2))
    return d
nat, ifc = rd("xs_native.csv"), rd("xs_interface.csv")

lib = {"JENDL/HE-2007": {A: read_mf3(glob.glob(f"evaluated/n_74*_74-W-{A}.dat")[0]) for A in AB},
       "TENDL-2023":    {A: read_mf3(glob.glob(f"evaluated/n_074-W-{A}_*.dat")[0]) for A in AB}}

def nonel(secs, x_MeV):
    if 3 in secs:
        E, S, r = secs[3]; return interp(E, S, r, [x_MeV*1e6])[0]
    (E1, S1, r1), (E2, S2, r2) = secs[1], secs[2]
    return interp(E1, S1, r1, [x_MeV*1e6])[0] - interp(E2, S2, r2, [x_MeV*1e6])[0]

def natavg(name, x):
    return sum(AB[A]*nonel(lib[name][A], x) for A in AB)

rows = []
print(f"{'E':>5} {'native':>7} {'iface':>7} {'JENDL/HE':>9} {'TENDL23':>8} | {'nat/JHE':>7} {'ifc/JHE':>7} {'nat/TND':>7} {'ifc/TND':>7}")
for E in sorted(nat):
    if E < 15 or E > 200: continue      # TENDL-2023 stops at 200 MeV
    j, t = natavg("JENDL/HE-2007", E), natavg("TENDL-2023", E)
    rows.append([E, nat[E], ifc[E], j, t])
    print(f"{E:5.0f} {nat[E]:7.4f} {ifc[E]:7.4f} {j:9.4f} {t:8.4f} | {nat[E]/j:7.3f} {ifc[E]/j:7.3f} {nat[E]/t:7.3f} {ifc[E]/t:7.3f}")
with open("xs_vs_evaluated.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["E_MeV","G4native_b","G4interface_b","JENDL_HE_2007_b","TENDL_2023_b"]); w.writerows(rows)

# channel breakdown (TENDL-2023, natural-W weighted), fraction of nonelastic
names = {4:"(n,n') total inel",16:"(n,2n)",17:"(n,3n)",37:"(n,4n)",22:"(n,na)",28:"(n,np)",
         103:"(n,p)",104:"(n,d)",107:"(n,a)",102:"(n,g)",111:"(n,2p)",41:"(n,2np)",24:"(n,2na)",
         32:"(n,nd)",33:"(n,nt)",34:"(n,nHe3)",44:"(n,n2p)",45:"(n,npa)",25:"(n,3na)",29:"(n,n2a)"}
print("\nTENDL-2023 channel share of nonelastic (natural W, MT4 is inelastic-with-neutron; MT16/17/37.. overlap MT4 in ENDF convention: shown as raw sigma/nonel)")
cb = []
for E in (20, 25, 30, 40, 50, 60, 80, 100, 150, 200):
    tot_ne = natavg("TENDL-2023", E); rowc = {}
    for mt, nm in names.items():
        s = 0
        for A in AB:
            sec = lib["TENDL-2023"][A]
            if mt in sec:
                v = interp(*sec[mt], [E*1e6])[0]
                s += AB[A]*(0.0 if np.isnan(v) else v)   # nan = below threshold / outside tabulated range
        rowc[nm] = s
    cb.append((E, tot_ne, rowc))
sel = ["(n,n') total inel","(n,2n)","(n,3n)","(n,4n)","(n,np)","(n,p)","(n,a)","(n,g)"]
print(f"{'E':>4} {'nonel':>6} " + " ".join(f"{s:>16}" for s in sel))
for E, tne, rc in cb:
    print(f"{E:4d} {tne:6.3f} " + " ".join(f"{rc[s]/tne:16.3f}" for s in sel))
with open("channel_breakdown_TENDL2023.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["E_MeV","nonelastic_b"]+[n for n in names.values()])
    for E,tne,rc in cb: w.writerow([E,tne]+[rc[n] for n in names.values()])
