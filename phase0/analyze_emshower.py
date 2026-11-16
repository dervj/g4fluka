#!/usr/bin/env python3
"""
analyze_emshower.py -- EM-shower study (EM_SHOWER_HANDOFF.md): Geant4 11.4.2
+ FLUKA interface, unified configuration (campaign photonuc_v114u), against
standalone FLUKA (photonuc's flukapn jobs; e± / photon current from the
local reruns of run_fluka_current.py), for photon and electron beams on the
W and BPE slabs.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_emshower.py [--ctx] [--campaign=<G4 campaign>]

Every quantity is a mean over samples (G4: one per seed; FLUKA: one per
cycle, or per rerun for the current) with the standard error of the mean;
ratios are G4/FLUKA. G4 slab observables are the prompt-only scorers (the
FLUKA reference has no RADDECAY). --ctx adds photonuc's 11.2.0 interface
(allhad_c0h0) as context.

Tables (stdout, and results/photonuc_v114u/analysis/*.csv):
  1 photonuclear source: interactions, vertex neutrons per primary,
    neutrons per interaction, electronuclear share, leakage per face
  2 neutrons per interaction by projectile class and KE band
  3 photonuclear interactions per photon track length by photon-energy band
    (W: effective cross section per atom, mb)
  4 leaking neutrons per primary by face and energy band
  5 slab EM observables: energy deposited (total, by depth band), exiting
    photons (fluence and current), exiting e± (current), exiting neutrons
  6 (photon beams) total attenuation of the primary photons, mu_G4/mu_FLUKA,
    two ways: unscattered survivors in the exit spectrum (E0 < 0.5 GeV), and
    the photon track length in the vertex tally's E0 bin, L = (1-exp(-mu x))/mu
  7 vertex-neutron budget: each (projectile class, KE band)'s contribution to
    G4/FLUKA - 1, split into interaction rate and neutrons per interaction
  8 vertex neutrons per primary by neutron KE
"""
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

import analyze_photonuc as ap
import analyze_wave2 as aw

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
CAMP = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--campaign=")), "photonuc_v114u")
OUT = RES / CAMP / "analysis"
CUR = RES / "photonuc_v114u" / "fluka_current"
# the unified configuration each campaign ran (photonuc_v114p: PR #119 capture fix;
# pnfluka_test: local runs, v114u config + G4FLUKA_PHOTONUC=fluka, run_pnfluka_local.sh;
# pnfluka_v114p: the same swap on the paper binary binaries/g4fluka114u with CAPXS=pr119)
G4CFG = {"photonuc_v114u": "allhad_c0h0_v114u", "photonuc_v114p": "allhad_c0h0_v114p",
         "pnfluka_test": "allhad_c0h0_v114u", "pnfluka_v114p": "allhad_c0h0_v114p",
         # D15 baseline: stock FTFP_BERT_HP + NRESP71 + PR #119 + prompt scorers (no interface)
         "photonuc_v114b": "native_v114p"}[CAMP]
AREA = 40000.                       # cm^2, USRBDX / G4 crossing area
ATOMS = {"W": 6.322e22}             # atoms / cm^3
THICK = {"W": 50.0, "BPE": 10.5}    # cm
# depth bands for the energy-deposit profile [cm from the upstream face]
# (W: X0 = 0.35 cm -> 0-2, 2-5, 5-10, 10-20, 20-40, >40 X0)
DEPTH = {"W": (0, 0.7, 1.75, 3.5, 7, 14, 50), "BPE": (0, 1, 2.5, 5, 7.5, 10.5)}
# photon-energy bands for the photonuclear rate [GeV]: GDR, quasi-deuteron, Delta, high
GBANDS = ((0, 0.010, "<10"), (0.010, 0.025, "10-25"), (0.025, 0.150, "25-150"),
          (0.150, 0.500, "150-500"), (0.500, 1e9, ">500"))
LEAK_BANDS = ap.LEAK_BANDS


def mean_err(xs):
    return aw.mean_err(xs)


def ratio(a, b):
    return aw.ratio(a, b)


def fmt(m, e, f="{:.3e}"):
    return f"{f.format(m)} ± {e / abs(m) * 100 if m else float('nan'):.1f}%"


def fr(r, e):
    return "    -    " if math.isnan(r) else f"{r:.3f} ± {e:.3f}"


# ---------------------------------------------------------------- PN tallies
def pn_samples(dirs):
    """sample id -> {kind: (rows, nev)}; one sample per G4 seed directory or
    per FLUKA cycle (cycle files share the <tag><cycle>_ prefix)."""
    by = defaultdict(lambda: defaultdict(list))
    for kind, (stem, suffix) in ap.KINDS.items():
        for p in ap.files(dirs, kind):
            sid = (p.parent, p.name[:-len(suffix)]) if p.name.endswith(suffix) else (p.parent, "")
            by[sid][kind].append(p)
    return {sid: {k: ap.read_files(v, k)[:2] for k, v in kinds.items()} for sid, kinds in by.items()}


def pn_quantities(s, mat):
    """Per-primary quantities of one sample (dict name -> value)."""
    vtx, nev = s["vertex"]
    q = {}
    tot_i = sum(v[0] for v in vtx.values())
    tot_n = sum(v[1] for v in vtx.values())
    q["int"], q["vn"] = tot_i / nev, tot_n / nev
    for c, cn in enumerate(ap.CLASSES):
        q[f"int_{cn}"] = sum(v[0] for k, v in vtx.items() if k[0] == c) / nev
        q[f"vn_{cn}"] = sum(v[1] for k, v in vtx.items() if k[0] == c) / nev
    mult, _ = s["mult"]
    for c, cn in enumerate(ap.CLASSES):
        for b, bn in enumerate(ap.BANDS):
            h = [mult.get((c, b, k), [0.])[0] for k in range(31)]
            q[f"mi_{cn}_{bn}"] = sum(h) / nev
            q[f"mn_{cn}_{bn}"] = sum(k * x for k, x in enumerate(h)) / nev
    # photon track length and interactions by photon-energy band
    for lo, hi, bn in GBANDS:
        rows = [v for k, v in vtx.items() if k[0] == 0 and lo <= k[1] < hi]
        q[f"gi_{bn}"] = sum(r[0] for r in rows) / nev
        q[f"gL_{bn}"] = sum(r[5] for r in rows) / nev
    # photon track length in the vertex-tally bin(s) holding the beam energy
    # (both neighbours when E0 sits within 1% of an edge): primaries, for mu
    e0 = E0_GEV
    q["L0"] = sum(v[5] for k, v in vtx.items() if k[0] == 0 and (
        k[1] <= e0 < k[2] or abs(e0 / k[1] - 1) < 0.01 or abs(e0 / k[2] - 1) < 0.01)) / nev
    nsp, _ = s["nspec"]
    for lo, hi, bn in ap.NSPEC_BANDS:
        q[f"nke_{bn}"] = sum(v[0] for k, v in nsp.items() if lo <= k[2] < hi) / nev
    leak, lnev = s["leak"]
    for f, fn in enumerate(ap.FACES):
        q[f"leak_{fn}"] = sum(v[0] for k, v in leak.items() if k[0] == f) / lnev
        for lo, hi, bn in LEAK_BANDS:
            q[f"leak_{fn}_{bn}"] = sum(v[0] for k, v in leak.items() if k[0] == f and lo <= k[1] < hi) / lnev
    return q


E0_GEV = 0.   # beam energy of the point being summarised (set in main)


def mu_from_L(L, x):
    """Solve L = (1 - exp(-mu x)) / mu for mu (narrow beam, primaries only)."""
    lo, hi = 1e-9, 1e3
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if (1 - math.exp(-mid * x)) / mid > L else (lo, mid)
    return math.sqrt(lo * hi)


def pn_stats(dirs, mat):
    samples = pn_samples(dirs).values()
    qs = [pn_quantities(s, mat) for s in samples]
    return {k: mean_err([q[k] for q in qs]) for k in qs[0]}, len(qs), sum(s["vertex"][1] for s in samples)


# ------------------------------------------------------------ slab observables
def g4_extra(ex):
    """e± / photon current (raw crossings, 0.1 MeV-0.5 GeV, per primary per
    cm^2) and the decay share of the e± fluence, from one G4 seed."""
    nev = int(next(l for l in aw.one(ex, "PNVertex_*.csv").read_text().splitlines()
                   if l.startswith("# events")).split()[2])
    out = {}
    for part in ("Elec", "Phot"):
        line = next(l for l in aw.one(ex, f"CosTheta{part}_*.csv").read_text().splitlines()
                    if l.startswith("# total_crossings"))
        out[f"cur{part}"] = float(line.split(",")[1]) / (nev * AREA)
    return out


def flk_current(point):
    """FLUKA current (and fluence, as a check against photonuc) per rerun."""
    out = []
    for d in sorted((CUR / point).glob("r[0-9][0-9]")):
        if not (d / "p001_fort.36").exists():
            continue
        s = {}
        for unit, key in ((36, "curElec"), (37, "curPhot"), (35, "BdxElec"), (33, "BdxPhot")):
            tab = d / f"u{unit}_tab.lis"
            if not tab.exists():
                aw.pp.run_merge("usxsuw", [f"p001_fort.{unit}"], f"u{unit}", str(d))
            r = np.asarray(aw.pp.parse_tab_lis_1d(str(tab)))
            s[key] = float(np.sum(r[:, 2] * (r[:, 1] - r[:, 0])))
        out.append(s)
    return out


def slab_samples(campaign, mat, e, cfg):
    """aw.collect() samples for one point, with depth-band Edep and (G4) the
    current added to the scalars."""
    data, _ = COLLECT[campaign]
    samples = data.get((mat, e, cfg), [])
    out = []
    for s, prof in samples:
        s = dict(s)
        zlo, zhi, ed = prof["Edep"]
        depth = (np.asarray(zlo) + np.asarray(zhi)) / 2 + THICK[mat]
        b = DEPTH[mat]
        for i in range(len(b) - 1):
            s[f"Edep_{b[i]:g}-{b[i + 1]:g}"] = float(ed[(depth >= b[i]) & (depth < b[i + 1])].sum())
        # photons per primary in the exit-spectrum bin holding E0 (survivors)
        lo, hi, v = prof["spec:BdxPhot"]
        i = int(np.searchsorted(hi, E0_GEV, side="left"))
        s["surv"] = float(v[i] * (hi[i] - lo[i]) * AREA) if i < len(hi) and lo[i] <= E0_GEV else math.nan
        out.append(s)
    return out


COLLECT = {}


def main():
    ctx = "--ctx" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    COLLECT[CAMP] = aw.collect(CAMP)
    COLLECT["photonuc"] = aw.collect("photonuc")
    for c, (_, missing) in COLLECT.items():
        if missing:
            print(f"{c}: {len(missing)} job(s) without usable output: {', '.join(missing[:6])}")
    groups = ap.groups_for(CAMP, ref="photonuc")
    ctxg = ap.groups_for("photonuc") if ctx else {}

    pn_rows, slab_rows = [], []
    for (mat, part, e), labs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1] != "gamma", kv[0][2])):
        if "FLUKA" not in labs or G4CFG not in labs:
            print(f"\n#### {mat} {part} {e:g} MeV: missing {'FLUKA' if 'FLUKA' not in labs else G4CFG}")
            continue
        global E0_GEV
        E0_GEV = e / 1000
        S = {"FLUKA": pn_stats(labs["FLUKA"], mat), "G4 11.4.2": pn_stats(labs[G4CFG], mat)}
        if ctx and "allhad_c0h0" in ctxg.get((mat, part, e), {}):
            S["G4 11.2 ctx"] = pn_stats(ctxg[(mat, part, e)]["allhad_c0h0"], mat)
        F = S["FLUKA"][0]
        print(f"\n#### {mat} {part} {e:g} MeV   (samples: " + ", ".join(
            f"{l} {n} / {nev:.3g} primaries" for l, (_, n, nev) in S.items()) + ")")

        # -- table 1
        print("  [1] photonuclear source, per primary      " + "".join(f"{l:>30s}" for l in S if l != "FLUKA")
              + f"{'FLUKA':>18s}")
        for key, name in (("int", "interactions"), ("vn", "vertex neutrons"), ("int_e-", "e- nuclear int."),
                          ("int_e+", "e+ nuclear int."), ("leak_upstream", "leak upstream"),
                          ("leak_downstream", "leak downstream"), ("leak_lateral", "leak lateral")):
            cells = []
            for l, (st, _, _) in S.items():
                if l == "FLUKA":
                    continue
                r, re_ = ratio(st[key], F[key])
                cells.append(f"{st[key][0]:10.3e} ({fr(r, re_)})")
            if F[key][0] or any(st[key][0] for st, _, _ in S.values()):
                print(f"      {name:36s}" + "".join(f"{c:>30s}" for c in cells) + f"{F[key][0]:>18.3e}")
            for l, (st, _, _) in S.items():
                r, re_ = ratio(st[key], F[key])
                pn_rows.append([mat, part, e, l, key, st[key][0], st[key][1], r if l != "FLUKA" else 1, re_ if l != "FLUKA" else 0])
        for l, (st, _, _) in S.items():
            ni = st["int"][0]
            en = sum(st[f"int_{c}"][0] for c in ("e-", "e+"))
            nn = sum(st[f"vn_{c}"][0] for c in ("e-", "e+"))
            print(f"      {l:12s} n/int {st['vn'][0] / ni:.3f}   electronuclear share: "
                  f"{100 * en / ni:.2f}% of interactions, {100 * nn / st['vn'][0]:.2f}% of vertex neutrons")

        # -- table 2
        print("  [2] neutrons per interaction (interactions per primary) by projectile class, KE band")
        for c in ap.CLASSES:
            for b in ap.BANDS:
                if not F[f"mi_{c}_{b}"][0] and not S["G4 11.4.2"][0][f"mi_{c}_{b}"][0]:
                    continue
                cells = []
                for l, (st, _, _) in S.items():
                    i, n = st[f"mi_{c}_{b}"][0], st[f"mn_{c}_{b}"][0]
                    cells.append(f"{l} {n / i if i else float('nan'):.3f} ({i:.2e})")
                print(f"      {c:5s} {b:10s} " + "   ".join(cells))

        # -- table 3
        print("  [3] photonuclear interactions per photon track length, by photon energy [MeV]"
              + ("  (sigma_eff, mb per W atom)" if mat in ATOMS else "  (Sigma, 1/cm)"))
        for lo, hi, bn in GBANDS:
            cells = []
            vals = {}
            for l, (st, _, _) in S.items():
                i, L = st[f"gi_{bn}"][0], st[f"gL_{bn}"][0]
                sig = i / L if L else float("nan")
                if mat in ATOMS:
                    sig = sig / ATOMS[mat] * 1e27
                vals[l] = (sig, st[f"gi_{bn}"], st[f"gL_{bn}"])
            fl = vals["FLUKA"]
            if not fl[2][0]:   # no photons in this band (below the beam energy only)
                continue
            for l, (sig, gi, gl) in vals.items():
                # error from the interaction count (track length is ~exact)
                rel = gi[1] / gi[0] if gi[0] else float("nan")
                cells.append(f"{l} {sig:9.3g} ±{100 * rel:4.1f}%" + (
                    f" ratio {sig / fl[0]:.3f} L-ratio {gl[0] / fl[2][0]:.3f}" if l != "FLUKA" and fl[0] else ""))
                pn_rows.append([mat, part, e, l, f"sigma_{bn}", sig, sig * rel, sig / fl[0] if fl[0] else math.nan,
                                math.nan])
            print(f"      {bn:>8s}  " + "   ".join(cells))

        # -- table 4
        print("  [4] leaking neutrons per primary, by face and neutron energy (G4/FLUKA)")
        for f in ap.FACES:
            cells = []
            for lo, hi, bn in LEAK_BANDS:
                key = f"leak_{f}_{bn}"
                r, re_ = ratio(S["G4 11.4.2"][0][key], F[key])
                cells.append(f"{bn} {F[key][0]:.2e} {fr(r, re_)}")
            print(f"      {f:10s} " + " | ".join(cells))

        # -- table 5: slab observables
        g = slab_samples(CAMP, mat, e, G4CFG)
        gt = slab_samples(CAMP, mat, e, G4CFG + "_total")
        f = slab_samples("photonuc", mat, e, "flukapn")
        ptag = {"gamma": "gamma", "e-": "em"}[part]
        gx = [g4_extra(aw.extract(d)) for d in sorted((RES / CAMP).glob(
            f"g4_{G4CFG}_{ptag}_{mat}_{e:g}MeV_s[0-9][0-9]")) if aw.extract(d) is not None]
        fc = flk_current(f"{ptag}_{mat}_{e:g}MeV") if mat == "BPE" else []
        print(f"  [5] slab observables per primary (G4 prompt, {len(g)} seeds; FLUKA {len(f)} cycles; "
              f"FLUKA current {len(fc)} reruns)")
        keys = (["Edep_total"] + [k for k in (g[0] if g else {}) if k.startswith("Edep_") and k != "Edep_total"]
                + ["BdxPhot", "BdxElec", "BdxNeut", "NeutTL_total"])
        for k in keys:
            if not g or not f:
                break
            gm, fm = mean_err([s[k] for s in g]), mean_err([s[k] for s in f])
            tm = mean_err([s[k] for s in gt])
            r, re_ = ratio(gm, fm)
            extra = f"   (Edep/E0: G4 {gm[0] / (e / 1000):.4f}, FLUKA {fm[0] / (e / 1000):.4f})" if k == "Edep_total" else ""
            dec = f"   G4 total/prompt {tm[0] / gm[0]:.4f}" if gm[0] else ""
            print(f"      {k:16s} G4 {fmt(*gm):>18s}  FLUKA {fmt(*fm):>18s}  ratio {fr(r, re_)}{dec}{extra}")
            slab_rows.append([mat, part, e, k, gm[0], gm[1], fm[0], fm[1], r, re_])
        if gx:
            for k, name in (("curElec", "e± current"), ("curPhot", "photon current")):
                gm = mean_err([s[k] for s in gx])
                if fc:
                    fm = mean_err([s[k] for s in fc])
                    r, re_ = ratio(gm, fm)
                    print(f"      {name:16s} G4 {fmt(*gm):>18s}  FLUKA {fmt(*fm):>18s}  ratio {fr(r, re_)}"
                          "   (G4 incl. decay products)")
                    slab_rows.append([mat, part, e, k, gm[0], gm[1], fm[0], fm[1], r, re_])
                else:
                    print(f"      {name:16s} G4 {fmt(*gm):>18s}  (no FLUKA current)")
            if g and gt:
                pf = mean_err([s["BdxElec"] for s in g])[0] / mean_err([s["BdxElec"] for s in gt])[0] \
                    if mean_err([s["BdxElec"] for s in gt])[0] else float("nan")
                print(f"      G4 e± fluence prompt/total {pf:.4f} (decay share of the e± crossings, ~)")
        if fc and f:
            for k in ("BdxElec", "BdxPhot"):
                a, b = mean_err([s[k] for s in fc]), mean_err([s[k] for s in f])
                r, re_ = ratio(a, b)
                print(f"      check: FLUKA rerun / photonuc {k} fluence {fr(r, re_)}")

        # -- table 6: primary-photon attenuation
        if part == "gamma":
            x = THICK[mat]
            print(f"  [6] primary-photon attenuation mu_G4/mu_FLUKA ({x:g} cm)")
            G = S["G4 11.4.2"][0]
            gL, fL = G["L0"], F["L0"]
            gmu, fmu = mu_from_L(gL[0], x), mu_from_L(fL[0], x)
            dLdmu = lambda mu: (x * mu * math.exp(-mu * x) - (1 - math.exp(-mu * x))) / mu ** 2
            gmu_e, fmu_e = gL[1] / abs(dLdmu(gmu)), fL[1] / abs(dLdmu(fmu))
            r = gmu / fmu
            print(f"      track length in E0 bin: L G4 {gL[0]:.5g} FLUKA {fL[0]:.5g} cm -> mu FLUKA {fmu:.5g}/cm, "
                  f"ratio {fr(r, r * math.hypot(gmu_e / gmu, fmu_e / fmu))}")
            slab_rows.append([mat, part, e, "mu_tracklength", gmu, gmu_e, fmu, fmu_e, r,
                              r * math.hypot(gmu_e / gmu, fmu_e / fmu)])
            if g and f and not math.isnan(g[0]["surv"]):
                (gm, ge), (fm, fe) = mean_err([s["surv"] for s in g]), mean_err([s["surv"] for s in f])
                if gm > 0 and fm > 0:
                    mux = -math.log(fm)
                    rt, rte = gm / fm, gm / fm * math.hypot(ge / gm, fe / fm)
                    r = 1 - math.log(rt) / mux
                    print(f"      survivors in E0 bin: G4 {gm:.5f} FLUKA {fm:.5f} -> ratio {fr(r, rte / rt / mux)}")
                    slab_rows.append([mat, part, e, "mu_survivors", gm, ge, fm, fe, r, rte / rt / mux])

        # -- table 7: vertex-neutron budget
        G = S["G4 11.4.2"][0]
        tot = F["vn"][0]
        print(f"  [7] vertex-neutron budget: G4/FLUKA - 1 = {G['vn'][0] / tot - 1:+.3f}, by class and KE band "
              "(contribution = rate part + n/int part)")
        for c in ap.CLASSES:
            for b in ap.BANDS:
                fi, fn = F[f"mi_{c}_{b}"][0], F[f"mn_{c}_{b}"][0]
                gi, gn = G[f"mi_{c}_{b}"][0], G[f"mn_{c}_{b}"][0]
                if not fn and not gn:
                    continue
                rate = (gi - fi) * (fn / fi if fi else 0) / tot
                yld = gn / tot - fn / tot - rate
                print(f"      {c:5s} {b:10s} FLUKA share {fn / tot:6.3f}   contribution {(gn - fn) / tot:+.3f}"
                      f" = rate {rate:+.3f} + n/int {yld:+.3f}")
                pn_rows.append([mat, part, e, "G4 11.4.2", f"budget_{c}_{b}", (gn - fn) / tot, rate, yld, math.nan])

        # -- table 8: vertex neutrons by KE
        print("  [8] vertex neutrons per primary by neutron KE [MeV] (G4/FLUKA)")
        print("      " + "  ".join(f"{bn}: {F[f'nke_{bn}'][0]:.2e} {fr(*ratio(G[f'nke_{bn}'], F[f'nke_{bn}']))}"
                                   for *_, bn in ap.NSPEC_BANDS if F[f"nke_{bn}"][0]))

    with open(OUT / "pn_source.csv", "w") as fh:
        fh.write("material,particle,E_MeV,sample,quantity,mean,err,ratio_to_FLUKA,ratio_err\n")
        fh.writelines(",".join(str(x) for x in r) + "\n" for r in pn_rows)
    with open(OUT / "slab.csv", "w") as fh:
        fh.write("material,particle,E_MeV,observable,g4_mean,g4_err,fluka_mean,fluka_err,ratio,ratio_err\n")
        fh.writelines(",".join(str(x) for x in r) + "\n" for r in slab_rows)
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
