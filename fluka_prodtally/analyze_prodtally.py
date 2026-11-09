#!/usr/bin/env python3
"""FLUKA-standalone vs G4 native (Bertini/FTFP) vs G4+PEANUT interface: production-side gammas per
neutron-inelastic collision on carbon, parent KE >= 20 MeV, BPE slab, no transport.
FLUKA side: USDRAW tally (build/prodtally.f). G4 side: lowEneutron/all_<E>_<mode>/Prod*.csv.

PHASE0=1 switches to the matched comparison: FLUKA from runs_matched/ (plain
PRECISIO deck, no PHYSICS cards) and G4 from the Phase 0 wave 2 BPE jobs
(native, and the all-hadron interface with coalescence/heavy-fragment flags
off), summed over seeds."""
import glob, os, sys, collections
import numpy as np
PHASE0 = os.environ.get("PHASE0") == "1"
HERE = os.path.dirname(os.path.abspath(__file__))
G4 = os.path.join(os.path.dirname(HERE), "lowEneutron")
BANDS = [(1e-4, 5e-4), (5e-4, 4e-3), (4e-3, 5e-3), (5e-3, 8e-3), (8e-3, 1e-2), (1e-2, 2e-2), (2e-2, 0.5)]
EDGES = 1e-4 * 5000 ** (np.arange(101) / 100.)
PB = ["20-50", "50-100", "100-150", "150+"]
# FLUKA particle codes (manual, particles_codes): 13 = PION+, 14 = PION-
SPEC_NAMES = {1: "proton", 8: "neutron", 7: "gamma", 13: "pi+", 14: "pi-", 23: "pi0",
              103: "deuteron", 104: "triton", 105: "He3", 106: "alpha"}
EL = {1: "H", 2: "He", 3: "Li", 4: "Be", 5: "B", 6: "C", 7: "N", 8: "O"}


def load_fluka(E):
    ncoll = collections.defaultdict(int); gs = collections.defaultdict(lambda: np.zeros(100))
    spc = collections.defaultdict(lambda: [0., 0.]); res = collections.defaultdict(lambda: np.zeros(4))
    files = glob.glob(os.path.join(HERE, "runs_matched" if PHASE0 else "runs", f"{E}MeV", "s*", "pt.*.dat"))
    nev = 0
    for f in files:
        for l in open(f):
            w = l.split()
            if l.startswith("#"): nev += int(w[2]); continue
            if w[0] == "COLL": ncoll[(int(w[1]), int(w[2]))] += int(w[4])
            elif w[0] == "GSPEC": gs[(int(w[1]), int(w[2]))][int(w[3]) - 1] += float(w[4])
            elif w[0] == "SPEC":
                s = spc[(int(w[1]), int(w[2]), int(w[3]))]; s[0] += float(w[4]); s[1] += float(w[5])
            elif w[0] == "RES":
                res[(int(w[1]), int(w[2]), int(w[3]))] += [float(w[5]), float(w[6]), float(w[7]), float(w[8])]
    return len(files), nev, ncoll, gs, spc, res


def load_g4(E, mode):
    if not PHASE0:
        return load_g4_dir(os.path.join(G4, f"all_{E}_{mode}"), E)
    cfg = {"native": "native", "interface": "allhad_c0h0"}[mode]
    dirs = sorted(glob.glob(os.path.join(os.path.dirname(HERE), "phase0", "results", "wave2",
                                         f"g4_{cfg}_BPE_{E}MeV_s*", "extract")))
    parts = [load_g4_dir(d, E) for d in dirs]
    if not parts:
        sys.exit(f"no wave 2 G4 output for BPE {E} MeV {cfg}")
    # Sum collisions; per-collision quantities are collision-weighted means.
    nc, gs = collections.defaultdict(float), collections.defaultdict(lambda: np.zeros(100))
    inv = collections.defaultdict(dict)
    res = {}
    for pnc, pgs, pinv, pres in parts:
        for k, n in pnc.items():
            nc[k] += n
            gs[k] = gs[k] + pgs[k] * n
            for sp, (c, ke) in pinv.get(k, {}).items():
                C, K = inv[k].get(sp, (0., 0.))
                inv[k][sp] = (C + c * n, K + c * n * ke)
        for k, v in pres.items():
            R = res.get(k, (0., 0., 0., 0.))
            res[k] = (R[0] + v[0], R[1] + v[1] * v[0], R[2] + v[2] * v[0], R[3] + v[3] * v[0])
    for k, n in nc.items():
        if n:
            gs[k] = gs[k] / n
            inv[k] = {sp: (c / n, (K / c if c else 0.)) for sp, (c, K) in inv[k].items()}
    res = {k: (v[0], v[1] / v[0], v[2] / v[0], v[3] / v[0]) if v[0] else v for k, v in res.items()}
    return dict(nc), gs, inv, res


def load_g4_dir(d, E):
    T = f"FlukaBPE_10.5cm_{E}MeV"
    nc, gs = {}, collections.defaultdict(lambda: np.zeros(100))
    for l in open(os.path.join(d, f"ProdGammaPerCollision_{T}.csv")):
        if l.startswith("#"): continue
        k, n, lo, hi, v = l.strip().split(","); nc[k] = float(n)
        i = int(np.argmin(abs(EDGES[:-1] - float(lo)))); gs[k][i] = float(v)   # gammas per collision
    inv = collections.defaultdict(dict)
    for l in open(os.path.join(d, f"ProdInventory_{T}.csv")):
        if l.startswith("#"): continue
        k, n, sp, c, ke = l.strip().split(","); inv[k][sp] = (float(c), float(ke))
    res = {}
    for l in open(os.path.join(d, f"ProdResidual_{T}.csv")):
        if l.startswith("#"): continue
        k, n, a, b, c = l.strip().split(","); res[k] = (float(n), float(a), float(b), float(c))
    return nc, gs, inv, res


def band(arr, lo, hi):
    m = (EDGES[:-1] >= lo * (1 - 1e-9)) & (EDGES[1:] <= hi * (1 + 1e-9))
    return float(arr[m].sum())


def main(E):
    nf, nev, ncF, gsF, spcF, resF = load_fluka(E)
    nn = load_g4(E, "native"); ni = load_g4(E, "interface")
    print(f"##### {E} MeV beam: FLUKA {nf} jobs, {nev} events; FLUKA target-C collisions (parent>=20 MeV) per bin: "
          f"{[ncF.get((3, i + 1), 0) for i in range(4)]}")
    print(f"      G4 native collisions: {[int(nn[0].get('Z6_pKE'+p, 0)) for p in PB]}   interface: {[int(ni[0].get('Z6_pKE'+p, 0)) for p in PB]}")
    # ---- multiplicity + band table, per parent bin and pooled
    def pooled_F():
        n = sum(ncF.get((3, i + 1), 0) for i in range(4)); g = sum(gsF.get((3, i + 1), np.zeros(100)) for i in range(4)); return n, g
    def pooled_G(x):
        nc, gs = x[0], x[1]; n = sum(nc.get('Z6_pKE'+p, 0) for p in PB)
        g = sum(gs['Z6_pKE'+p] * nc.get('Z6_pKE'+p, 0) for p in PB if 'Z6_pKE'+p in gs); return n, (g / n if n else g)
    rows = [(p, ncF.get((3, i + 1), 0), gsF.get((3, i + 1), np.zeros(100)), nn[0].get('Z6_pKE'+p, 0), nn[1].get('Z6_pKE'+p, np.zeros(100)),
             ni[0].get('Z6_pKE'+p, 0), ni[1].get('Z6_pKE'+p, np.zeros(100))) for i, p in enumerate(PB)]
    nF, gF = pooled_F(); nN, gN = pooled_G(nn); nI, gI = pooled_G(ni)
    rows.append(("pooled", nF, gF, nN, gN, nI, gI))
    for p, nF_, gF_, nN_, gN_, nI_, gI_ in rows:
        if nF_ == 0: continue
        F = gF_ / nF_
        tf, tn, ti = band(F, 1e-4, .5), band(gN_, 1e-4, .5), band(gI_, 1e-4, .5)
        print(f"\n parent KE {p} MeV (coll: FLUKA {nF_}, native {nN_:.0f}, interface {nI_:.0f})  total gammas/coll >=0.1MeV: "
              f"FLUKA {tf:.3f}  native {tn:.3f}  interface {ti:.3f}")
        print(f"   {'band MeV':>10} {'FLUKA':>9} {'native':>9} {'interf':>9} {'nat/FL':>8} {'int/FL':>8}")
        for lo, hi in BANDS:
            a, b, c = band(F, lo, hi), band(gN_, lo, hi), band(gI_, lo, hi)
            print(f"   {lo*1e3:4.1f}-{hi*1e3:<5.0f} {a:9.4f} {b:9.4f} {c:9.4f} {b/a if a else float('nan'):8.2f} {c/a if a else float('nan'):8.2f}")
    # ---- residual-conditioned gamma yields (target C, pooled)
    print("\n residual ion for C target (pooled bins): fraction of collisions; gammas/coll [0.1-0.5, 0.5-4, >=4 MeV]")
    print(f"   {'ion':>6} {'FL frac':>8} {'FL 0.1-.5':>9} {'0.5-4':>7} {'>=4':>7} | {'nat frac':>8} {'0.1-.5':>7} {'0.5-4':>7} {'>=4':>7} | {'int frac':>8} {'0.1-.5':>7} {'0.5-4':>7} {'>=4':>7}")
    tot = {"F": sum(v[0] for k, v in resF.items() if k[0] == 3), "n": sum(v[0] for k, v in nn[3].items() if k.startswith("Z6_")),
           "i": sum(v[0] for k, v in ni[3].items() if k.startswith("Z6_"))}
    names = collections.OrderedDict()
    for k, v in resF.items():
        if k[0] == 3: names["none" if k[2] == 0 else f"{EL.get(k[1], 'Z'+str(k[1]))}{k[2]}"] = v
    allnames = sorted(set(names) | {k[3:] for k in nn[3] if k.startswith("Z6_")} | {k[3:] for k in ni[3] if k.startswith("Z6_")},
                      key=lambda n: -(names.get(n, [0])[0] if n in names else 0))
    for n in allnames:
        f = names.get(n); a = nn[3].get("Z6_" + n); b = ni[3].get("Z6_" + n)
        if (f is None or f[0] < 0.005 * tot["F"]) and (a is None or a[0] < 0.005 * tot["n"]) and (b is None or b[0] < 0.005 * tot["i"]): continue
        def fmt(x, t, fl):
            if x is None: return f"{'-':>8} {'':>7} {'':>7} {'':>7}"
            c = x[0]; g = (x[1:] / c) if fl else x[1:]
            return f"{c/t:8.3f} {g[0]:7.3f} {g[1]:7.3f} {g[2]:7.3f}"
        print(f"   {n:>6} " + fmt(f, tot['F'], True).replace(f"{'':>0}", "") + " | " + fmt(a, tot['n'], False) + " | " + fmt(b, tot['i'], False))
    # ---- inventory: per-collision species multiplicity (pooled bins, target C)
    print("\n species per C collision (pooled parent bins): FLUKA | native | interface   (count/coll, mean KE MeV)")
    for code, nm in SPEC_NAMES.items():
        cf = sum(spcF.get((3, i + 1, code), [0, 0])[0] for i in range(4)); kf = sum(spcF.get((3, i + 1, code), [0, 0])[1] for i in range(4))
        def g4(x, nmm, N):
            c = sum(x[2].get(f"Z6_pKE{p}", {}).get(nmm, (0, 0))[0] * x[0].get(f"Z6_pKE{p}", 0) for p in PB)
            k = sum(x[2].get(f"Z6_pKE{p}", {}).get(nmm, (0, 0))[0] * x[0].get(f"Z6_pKE{p}", 0) * x[2].get(f"Z6_pKE{p}", {}).get(nmm, (0, 0))[1] for p in PB)
            return c / N if N else 0, (k / c if c else 0)
        nmG = {"deuteron": "deuteron", "triton": "triton", "He3": "He3", "alpha": "alpha"}.get(nm, nm)
        print(f"   {nm:>9}: {cf/nF:7.3f} ({kf/cf if cf else 0:6.2f}) | {g4(nn, nmG, nN)[0]:7.3f} ({g4(nn, nmG, nN)[1]:6.2f}) | {g4(ni, nmG, nI)[0]:7.3f} ({g4(ni, nmG, nI)[1]:6.2f})")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200)
