#!/usr/bin/env python3
"""Check 1: is the shoulder mechanism the same at 50 MeV, and why is it absent at 500 MeV?
   Check 2: per-collision inventory (species multiplicity/energy, gammas by residual nucleus), native vs interface (PEANUT)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import plot_comparison as pc  # noqa: E402
T = "FlukaBPE_10.5cm_{E}MeV"
FL = "../imports/BdxPhot_FLUKA_BPE_10p5cm_{E}MeV_proThOff_tab.lis"


def d(E, m): return os.path.join(HERE, f"all_{E}_{m}")


def keyed(path, ncols):
    out = {}
    for l in open(path):
        if l.startswith("#"): continue
        p = l.strip().split(",")
        out.setdefault(p[0], []).append(p[1:])
    return out


def check1():
    bands = [(5, 8), (8, 10), (10, 12), (12, 14), (14, 20), (10, 20), (20, 50)]
    for E in (50, 200, 500):
        print(f"\n================ CHECK 1: {E} MeV beam: share of full BdxPhot flux by source ================")
        for m in ("native", "interface"):
            tag = T.format(E=E)
            elo, ehi, full = pc.load_csv(os.path.join(d(E, m), f"BdxPhot_{tag}.csv"))
            z = keyed(os.path.join(d(E, m), f"PhotByKEandZ_{tag}.csv"), 3)
            o = keyed(os.path.join(d(E, m), f"PhotOriginByEnergy_{tag}.csv"), 3)

            def arr(dct, keys):
                a = np.zeros_like(full)
                for k in keys:
                    for lo, hi, v in dct.get(k, []): a[np.argmin(abs(elo - float(lo)))] += float(v)
                return a
            b20c = arr(z, ["Below20MeV_Z6"]); a20c = arr(z, ["Above20MeV_Z6"])
            nin = arr(o, ["neutronInelastic"]); tagged = sum(arr(z, [k]) for k in z)
            pin = arr(o, ["protonInelastic"]); ann = arr(o, ["annihil"]); brem = arr(o, ["eBrem"]); dec = arr(o, ["Decay"])
            capt = arr(o, ["nCapture"])
            rest = full - nin - pin - ann - brem - dec - capt
            print(f"-- {m}")
            print(f"{'band MeV':>9} {'HP-C(par<20)':>13} {'PEANUT/Bert-C(par>=20)':>23} {'nInel other':>12} {'pInel':>7} {'Decay':>7} {'eBrem':>7} {'annih':>7} {'nCapt':>7} {'rest':>7}")
            for lo, hi in bands:
                mk = (elo >= lo / 1e3) & (ehi <= hi / 1e3 + 1e-12); w = (ehi - elo)[mk]
                t = np.sum(full[mk] * w)
                if t <= 0: continue
                f = lambda a: np.sum(a[mk] * w) / t
                print(f"{lo:3d}-{hi:<5d} {f(b20c):13.1%} {f(a20c):23.1%} {f(nin - b20c - a20c):12.1%} {f(pin):7.1%} {f(dec):7.1%} {f(brem):7.1%} {f(ann):7.1%} {f(capt):7.1%} {f(rest):7.1%}")
        # FLUKA reference ratios
        fl = pc.load_fluka_lis_with_err(os.path.join(HERE, FL.format(E=E)))[2]
        line = f"   interface/FLUKA & native/FLUKA in 10-20 MeV: "
        vals = []
        for m in ("native", "interface"):
            elo, ehi, full = pc.load_csv(os.path.join(d(E, m), f"BdxPhot_{T.format(E=E)}.csv"))
            mk = (elo >= 0.01) & (ehi <= 0.02 + 1e-12); w = (ehi - elo)[mk]
            vals.append(np.sum(full[mk] * w) / np.sum(fl[mk] * w))
        print(line + f"native {vals[0]:.1f}x, interface {vals[1]:.1f}x")


def check2():
    for E in (50, 200, 500):
        print(f"\n================ CHECK 2: {E} MeV beam: per-collision inventory, target C, parent >= 20 MeV ================")
        tag = T.format(E=E)
        inv = {m: keyed(os.path.join(d(E, m), f"ProdInventory_{tag}.csv"), 4) for m in ("native", "interface")}
        res = {m: keyed(os.path.join(d(E, m), f"ProdResidual_{tag}.csv"), 4) for m in ("native", "interface")}
        # species multiplicity, weighted over parent bins by collisions
        def agg(m, Z="Z6"):
            tot_n, sp = 0., {}
            for k, rows in inv[m].items():
                if not k.startswith(Z + "_"): continue
                for nc, name, cnt, ke in rows:
                    nc, cnt, ke = float(nc), float(cnt), float(ke)
                    sp.setdefault(name, [0., 0.]); sp[name][0] += cnt * nc; sp[name][1] += cnt * nc * ke
                nc0 = float(rows[0][0]); tot_n += nc0
            return tot_n, {k: (v[0] / tot_n, v[1] / v[0] if v[0] else 0.) for k, v in sp.items()}
        nn, sn = agg("native"); ni, si = agg("interface")
        print(f"collisions: native {nn:.0f}, interface {ni:.0f}")
        print(f"{'species':>10} | {'nat mult':>9} {'nat <KE>':>9} | {'int mult':>9} {'int <KE>':>9} | mult ratio")
        for name in sorted(set(sn) | set(si), key=lambda k: -(sn.get(k, (0, 0))[0] + si.get(k, (0, 0))[0]))[:16]:
            a = sn.get(name, (0., 0.)); b = si.get(name, (0., 0.))
            print(f"{name:>10} | {a[0]:9.3f} {a[1]:9.2f} | {b[0]:9.3f} {b[1]:9.2f} | {a[0] / b[0] if b[0] else float('nan'):8.2f}")
        print(f"\n gammas per collision by RESIDUAL nucleus (target C); columns: fraction of collisions, g(0.1-0.5), g(0.5-4), g(>=4 MeV)")
        for m in ("native", "interface"):
            rows = {k: v[0] for k, v in res[m].items() if k.startswith("Z6_")}
            tot = sum(float(r[0]) for r in rows.values())
            print(f"  -- {m} ({tot:.0f} collisions)")
            for k, r in sorted(rows.items(), key=lambda kv: -float(kv[1][0]))[:8]:
                print(f"     {k:14s} frac={float(r[0])/tot:6.1%}  g<0.5={float(r[1]):.3f}  g0.5-4={float(r[2]):.3f}  g>=4={float(r[3]):.3f}")


if __name__ == "__main__":
    check1(); check2()
