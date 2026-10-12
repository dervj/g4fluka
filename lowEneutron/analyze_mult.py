#!/usr/bin/env python3
"""Multiplicity vs spectral-shape check: per neutronInelastic collision (parent KE >= 20 MeV, target C),
production-side gammas, native (Bertini/FTFP) vs interface (PEANUT). ratio(band) = mult_ratio(total) x shape_ratio(band)."""
import os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
T = "FlukaBPE_10.5cm_200MeV"
BANDS = [(1e-4, 5e-4), (5e-4, 4e-3), (4e-3, 5e-3), (5e-3, 8e-3), (8e-3, 1e-2), (1e-2, 2e-2), (2e-2, 0.5)]
PB = ["20-50", "50-100", "100-150", "150+"]


def load(mode):
    ncoll, spec = {}, {}
    for l in open(os.path.join(HERE, f"mult_{mode}", f"ProdGammaPerCollision_{T}.csv")):
        if l.startswith("#"):
            continue
        k, nc, lo, hi, v = l.strip().split(",")
        ncoll[k] = float(nc); spec.setdefault(k, []).append((float(lo), float(hi), float(v)))
    return ncoll, spec


def band(spec, key, lo, hi):
    return sum(v for a, b, v in spec.get(key, []) if a >= lo * (1 - 1e-9) and b <= hi * (1 + 1e-9))


def main():
    nn, sn = load("native"); ni, si = load("interface")
    for Z in ["Z6", "Z1"]:
        print(f"\n######## target {Z}: production gammas per collision (E>=0.1 MeV) ########")
        for pb in PB:
            k = f"{Z}_pKE{pb}"
            if k not in nn or k not in ni:
                continue
            tot_n = band(sn, k, 1e-4, 0.5); tot_i = band(si, k, 1e-4, 0.5)
            print(f"\n parent KE {pb} MeV: collisions native={nn[k]:.0f} interface={ni[k]:.0f}; "
                  f"total gammas/collision native={tot_n:.3f} interface={tot_i:.3f}  (MULTIPLICITY ratio {tot_n/tot_i if tot_i else float('nan'):.2f})")
            print(f"   {'band MeV':>10} {'nat g/coll':>11} {'int g/coll':>11} {'ratio':>7} {'nat share':>10} {'int share':>10} {'shape ratio':>12}")
            for lo, hi in BANDS:
                a, b = band(sn, k, lo, hi), band(si, k, lo, hi)
                sa, sb = a / tot_n if tot_n else float('nan'), b / tot_i if tot_i else float('nan')
                print(f"   {lo*1e3:4.1f}-{hi*1e3:<5.0f} {a:11.4f} {b:11.4f} {a/b if b else float('nan'):7.2f} {sa:10.2%} {sb:10.2%} {sa/sb if sb else float('nan'):12.2f}")


if __name__ == "__main__":
    main()
