#!/usr/bin/env python3
"""Final numbers with statistical errors (2M-event runs, err_<E>_<mode>) + fine-binned line check vs G4NDL level table."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
T = "FlukaBPE_10.5cm_{E}MeV"
NDL = "/cvmfs/muoncollider.cern.ch/release/2.9/linux-almalinux9-x86_64/gcc-11.4.1/geant4-data-11.2.0-evwtpprqrdf56r6b5xnynxrgyvl5wlyr/share/geant4-data-11.2.0/G4NDL4.7/Inelastic/Gammas/z6.a12"


def stat(E, m):
    a = np.genfromtxt(os.path.join(HERE, f"err_{E}_{m}", f"BdxPhotStat_{T.format(E=E)}.csv"), delimiter=",", comments="#")
    return a  # lo,hi,N,val,err


def keyed(E, m, fname):
    out = {}
    for l in open(os.path.join(HERE, f"err_{E}_{m}", fname.format(T=T.format(E=E)))):
        if l.startswith("#"): continue
        p = l.strip().split(",")
        out.setdefault(p[0], []).append((float(p[1]), float(p[2]), float(p[3]), float(p[4])))
    return out


def band_sum(entries, lo, hi, elo):
    v = e2 = 0.
    for a, b, val, err in entries:
        if a >= lo - 1e-12 and b <= hi + 1e-12:
            v += val * (b - a); e2 += (err * (b - a)) ** 2
    return v, np.sqrt(e2)


def main():
    print("=== 10-20 MeV boundary photon fluence [cm^-2/primary], with 1-sigma stat errors (2M events) ===")
    print(f"{'E':>4} {'build':>9} {'total':>22} {'HP-C(par<20)':>22} {'HP-C share':>14} {'eBrem+annih+Decay share':>26} {'raw counts':>10}")
    for E in (50, 200, 500):
        for m in ("native", "interface"):
            s = stat(E, m); mk = (s[:, 0] >= 0.01 - 1e-12) & (s[:, 1] <= 0.02 + 1e-12)
            w = s[mk, 1] - s[mk, 0]; tot = np.sum(s[mk, 3] * w); te = np.sqrt(np.sum((s[mk, 4] * w) ** 2)); n = int(np.sum(s[mk, 2]))
            z = keyed(E, m, "PhotByKEandZ_{T}.csv"); o = keyed(E, m, "PhotOriginByEnergy_{T}.csv")
            hp, hpe = band_sum(z.get("Below20MeV_Z6", []), 0.01, 0.02, None)
            em = sum(band_sum(o.get(k, []), 0.01, 0.02, None)[0] for k in ("eBrem", "annihil", "Decay"))
            eme = np.sqrt(sum(band_sum(o.get(k, []), 0.01, 0.02, None)[1] ** 2 for k in ("eBrem", "annihil", "Decay")))
            sh = hp / tot if tot else float("nan"); she = sh * np.sqrt((hpe / hp) ** 2 + (te / tot) ** 2) if hp and tot else float("nan")
            sm = em / tot if tot else float("nan"); sme = sm * np.sqrt((eme / em) ** 2 + (te / tot) ** 2) if em and tot else float("nan")
            print(f"{E:4d} {m:>9} {tot:10.2e} +- {te:8.1e} {hp:10.2e} +- {hpe:8.1e} {sh:8.1%}+-{she:5.1%} {sm:14.1%}+-{sme:5.1%} {n:10d}")

    print("\n=== fine-binned production gammas (native G4, neutronInelastic on Z=6), 0.05 MeV bins; peaks vs G4NDL z6.a12 table ===")
    lines = []
    for l in open(NDL):
        p = l.split()
        if len(p) >= 3: lines.append((float(p[0]) / 1e3, float(p[1]) / 1e3, float(p[2])))
    for E in (14, 18):
        rows = [l.strip().split(",") for l in open(os.path.join(HERE, f"fine_{E}", f"GammaProdFine_FlukaBPE_10.5cm_{E}MeV.csv")) if not l.startswith("#")]
        rows = [(float(r[1]), float(r[3])) for r in rows if r[0] == "neutronInelastic_Z6"]
        tot = sum(r[1] for r in rows)
        print(f"-- {E} MeV beam: {tot:.3e} gammas/primary (0-20 MeV, neutronInelastic on C); bins holding >=1.5% of them:")
        for lo, c in sorted(rows, key=lambda r: -r[1]):
            if c / tot < 0.015: break
            cand = [f"{lvl:.2f}->{g:.3f}MeV (BR {br:.2f})" for lvl, g, br in lines if lo - 0.03 <= g <= lo + 0.08]
            print(f"   {lo:5.2f}-{lo+0.05:5.2f} MeV  {c/tot:6.1%}   table match: {', '.join(cand) if cand else '-'}")


if __name__ == "__main__":
    main()
