#!/usr/bin/env python3
"""analyze_origin.py -- where the DET_LAT energy is born (CELERITAS_BIB_LOG.md Q26+).

Runs (paired primaries, prim_hot.csv): runs/org_<arm>_o<off>_n<n>/
  FLUKA (fluka_list_org.x = source_list + mgdraw_origin + stuprf_origin):
    bib001_DET_LAT_origin.txt  one line per DET_LAT entry
    bib001_hardroot.txt        one line per hadron made by an e+-/gamma/mu+- above 1 GeV
  Geant4 (G4FLUKA_BEAMLINE_ORIGIN=1): BIB_origin_BIB_mu+.csv, BIB_hardroot_BIB_mu+.csv

"Root" = the first interaction in a particle's ancestry where an e+-, gamma or mu+-
produced a hadron or nucleus (the EM shower turning hadronic); FLUKA and Geant4 tag it
the same way. Tables: KE entering DET_LAT (MeV per decay, neutrinos excluded) split by
root parent type, root parent energy and root location; then the hard-root tally (rate of
>1 GeV photo/electro/muo-nuclear interactions anywhere, per decay). 68% intervals:
bootstrap over decays. Usage: analyze_origin.py [arm,arm,...] (first arm = reference)."""
import csv, collections, glob, os, re, sys
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
FNU = {5, 6, 27, 28, 43, 44}
GNU = {12, -12, 14, -14, 16, -16}
FPAR = {7: "gamma", 3: "e", 4: "e", 10: "mu", 11: "mu"}
GPAR = {22: "gamma", 11: "e", -11: "e", 13: "mu", -13: "mu"}
EBINS = [0, 0.1, 1, 10, 100, 1e9]
ELAB = ["<0.1", "0.1-1", "1-10", "10-100", ">100"]
ZBINS = [-1e9, -2000, -1000, -500, -200, 0, 200, 1e9]
ZLAB = ["<-20m", "-20..-10", "-10..-5", "-5..-2", "-2..0", "0..2", ">2m"]
INTIME = (-5.0, 15.0)



def fluka_done(d):
    """FLUKA run finished: bib001.out (local runs) or summary.txt (OSPool jobs, ospool/collect_bibval.py)"""
    for f in ("bib001.out", "summary.txt"):
        if os.path.exists(f"{d}/{f}") and "Total CPU time used to follow" in open(f"{d}/{f}", errors="replace").read():
            return True
    return False

def ebin(e):
    for i in range(len(EBINS) - 1):
        if e < EBINS[i + 1]:
            return ELAB[i]
    return ELAB[-1]


def zbin(z):
    for i in range(len(ZBINS) - 1):
        if z < ZBINS[i + 1]:
            return ZLAB[i]
    return ZLAB[-1]


def rundirs(arm):
    out = []
    for d in sorted(glob.glob(f"{here}/runs/org_{arm}_o*_n*")):
        m = re.search(r"_o(\d+)_n(\d+)$", d)
        off, n = int(m.group(1)), int(m.group(2))
        if os.path.exists(f"{d}/bib001_DET_LAT_origin.txt"):
            if not fluka_done(d):
                print(f"  [skip unfinished {os.path.basename(d)}]", file=sys.stderr)
                continue
            out.append(("fl", d, off, n))
        elif os.path.exists(f"{d}/BIB_origin_BIB_mu+.csv"):
            if not os.path.exists(f"{d}/RunTiming_BIB_mu+.csv"):
                print(f"  [skip unfinished {os.path.basename(d)}]", file=sys.stderr)
                continue
            out.append(("g4", d, off, n))
    return out


def load(arm):
    """hits: list of dict(dec, sp, e GeV, t ns, cat, re GeV, rz cm, rvol, vz cm, vproc);
    roots: list of dict(dec, par, epar, z, vol, n_e, n_n, e_h); covered decays"""
    hits, roots, covered = [], [], set()
    for code, d, off, n in rundirs(arm):
        covered |= set(range(off, off + n))
        if code == "fl":
            for l in open(f"{d}/bib001_DET_LAT_origin.txt"):
                p = l.split()
                jt = int(p[1])
                if jt in FNU:
                    continue
                rpar = int(p[16]) if len(p) > 16 else 0
                hits.append(dict(dec=off + int(p[0]) - 1, sp="n" if jt == 8 else "gamma" if jt == 7 else "other",
                                 e=float(p[2]), t=float(p[3]) * 1e9, cat=FPAR.get(rpar, "none"),
                                 re=float(p[14]), rz=float(p[13]), rvol=p[15] if rpar else "none",
                                 vz=float(p[6]), vpar=int(p[10])))
            hr = f"{d}/bib001_hardroot.txt"
            if os.path.exists(hr):
                ints = collections.OrderedDict()
                for l in open(hr):
                    p = l.split()
                    key = (int(p[0]), p[1], p[2], p[3], p[4], p[5])
                    r = ints.setdefault(key, dict(dec=off + int(p[0]) - 1, par=FPAR.get(int(p[1]), "?"),
                                                  epar=float(p[2]), z=float(p[5]), vol=p[6], n_n=0, e_n=0., e_h=0.))
                    # KSEC is written I4: heavy-ion codes overflow to '****' (0.25% of lines,
                    # bibval1); they are not neutrons, so count them as other hadrons
                    k = int(p[7]) if p[7].lstrip("-").isdigit() else -999
                    e = float(p[8])
                    r["e_h"] += e
                    if k == 8:
                        r["n_n"] += 1
                        r["e_n"] += e
                roots += list(ints.values())
        else:
            for r in csv.DictReader(open(f"{d}/BIB_origin_BIB_mu+.csv")):
                pdg = int(r["pdg"])
                if pdg in GNU:
                    continue
                rp = int(r["rparent_pdg"])
                hits.append(dict(dec=off + int(r["event"]), sp="n" if pdg == 2112 else "gamma" if pdg == 22 else "other",
                                 e=float(r["ekin_GeV"]), t=float(r["t_ns"]), cat=GPAR.get(rp, "none"),
                                 re=float(r["re_GeV"]), rz=float(r["rz_cm"]), rvol=r["rvol"].removesuffix("_lv"),
                                 vz=float(r["vz_cm"]), vpar=int(r["parent_pdg"])))
            hr = f"{d}/BIB_hardroot_BIB_mu+.csv"
            if os.path.exists(hr):
                ints = collections.OrderedDict()
                for r in csv.DictReader(open(hr)):
                    if "Nuclear" not in r["proc"]:  # drop e+- single-Coulomb-scattering nuclear recoils
                        continue
                    key = (r["event"], r["parent_pdg"], r["parent_ekin_GeV"], r["x_cm"], r["y_cm"], r["z_cm"])
                    it = ints.setdefault(key, dict(dec=off + int(r["event"]), par=GPAR.get(int(r["parent_pdg"]), "?"),
                                                   epar=float(r["parent_ekin_GeV"]), z=float(r["z_cm"]),
                                                   vol=r["vol"].removesuffix("_lv"), proc=r["proc"],
                                                   n_n=0, e_n=0., e_h=0.))
                    e = float(r["ekin_GeV"])
                    it["e_h"] += e
                    if int(r["pdg"]) == 2112:
                        it["n_n"] += 1
                        it["e_n"] += e
                roots += list(ints.values())
    return hits, roots, covered


def per_decay(rows, dec, key, val, sel=lambda r: True):
    """{group: array over decays}"""
    idx = {d: i for i, d in enumerate(dec)}
    out = collections.defaultdict(lambda: np.zeros(len(dec)))
    for r in rows:
        if r["dec"] in idx and sel(r):
            out[key(r)][idx[r["dec"]]] += val(r)
    return out


def table(title, data, arms, ref, groups, B=3000, unit=1e3, fmt="{:9.2f}"):
    """data[arm] = {group: per-decay array}; prints mean per decay and ratio to ref with bootstrap"""
    n = len(next(iter(next(iter(data.values())).values()), np.zeros(1))) if data[ref] else 0
    ndec = len(DEC)
    rng = np.random.default_rng(7)
    idx = rng.integers(0, ndec, size=(B, ndec))
    print(f"\n{title}")
    print(f"  {'':16s}" + "".join(f"{a:>12s}" for a in arms) + "".join(f"{a + '/' + ref:>24s}" for a in arms if a != ref))
    for g in groups:
        x = {a: data[a].get(g, np.zeros(ndec)) * unit for a in arms}
        row = f"  {str(g):16s}" + "".join(fmt.format(x[a].mean()).rjust(12) for a in arms)
        for a in arms:
            if a == ref:
                continue
            den = x[ref].sum()
            if den <= 0:
                row += f"{'-':>24s}"
                continue
            num_b, den_b = x[a][idx].sum(1), x[ref][idx].sum(1)
            ok = den_b > 0
            lo, hi = np.percentile(num_b[ok] / den_b[ok], [16, 84])
            row += f"{x[a].sum() / den:10.2f} [{lo:5.2f},{hi:5.2f}]"
        print(row)


def main(arms):
    global DEC
    ref = arms[0]
    L = {a: load(a) for a in arms}
    DEC = sorted(set.intersection(*(c for _, _, c in L.values())))
    print(f"{len(DEC)} paired decays ({'prim_cold.csv' if 'cold' in arms[0] else 'prim_hot.csv'}) in arms: {', '.join(arms)}")
    if not DEC:
        return
    H = {a: L[a][0] for a in arms}
    R = {a: L[a][1] for a in arms}
    inn = lambda r: INTIME[0] <= r["t"] <= INTIME[1]
    E = lambda r: r["e"]

    for lab, sel in [("all times", lambda r: True), ("in time", inn)]:
        table(f"DET_LAT KE [MeV/decay], {lab}, by species",
              {a: per_decay(H[a], DEC, lambda r: r["sp"], E, sel) for a in arms}, arms, ref, ["n", "gamma", "other"])
    table("DET_LAT neutron KE [MeV/decay], all times, by root parent (EM -> hadron interaction)",
          {a: per_decay(H[a], DEC, lambda r: r["cat"], E, lambda r: r["sp"] == "n") for a in arms},
          arms, ref, ["gamma", "e", "mu", "none"])
    table("DET_LAT neutron KE [MeV/decay], all times, by root parent energy [GeV]",
          {a: per_decay(H[a], DEC, lambda r: ebin(r["re"]), E, lambda r: r["sp"] == "n") for a in arms},
          arms, ref, ELAB)
    table("DET_LAT neutron KE [MeV/decay], all times, by root z",
          {a: per_decay(H[a], DEC, lambda r: zbin(r["rz"]), E, lambda r: r["sp"] == "n") for a in arms},
          arms, ref, ZLAB)
    tot = collections.Counter()
    for a in arms:
        for r in H[a]:
            if r["sp"] == "n":
                tot[r["rvol"]] += r["e"]
    top = [v for v, _ in tot.most_common(12)]
    table("DET_LAT neutron KE [MeV/decay], all times, by root region (top 12, both codes)",
          {a: per_decay(H[a], DEC, lambda r: r["rvol"], E, lambda r: r["sp"] == "n") for a in arms},
          arms, ref, top)
    table("DET_LAT gamma KE [MeV/decay], all times, by root parent (none = no hadronic ancestor)",
          {a: per_decay(H[a], DEC, lambda r: r["cat"], E, lambda r: r["sp"] == "gamma") for a in arms},
          arms, ref, ["gamma", "e", "mu", "none"])

    # hard-root tally: every >1 GeV EM -> hadron interaction anywhere
    if all(R[a] for a in arms):
        one = lambda r: 1.0
        table("Hard roots anywhere (EM parent KE > 1 GeV): interactions per decay, by parent",
              {a: per_decay(R[a], DEC, lambda r: r["par"], one) for a in arms}, arms, ref,
              ["gamma", "e", "mu"], unit=1.0)
        table("Hard roots anywhere: interactions per decay, by parent KE [GeV]",
              {a: per_decay(R[a], DEC, lambda r: ebin(r["epar"]), one) for a in arms}, arms, ref,
              ELAB[2:], unit=1.0)
        table("Hard roots anywhere: interactions per decay, by z",
              {a: per_decay(R[a], DEC, lambda r: zbin(r["z"]), one) for a in arms}, arms, ref, ZLAB, unit=1.0)
        table("Hard roots anywhere: secondary-neutron KE [GeV/decay] and hadron KE [GeV/decay], by parent",
              {a: {**{f"n:{k}": v for k, v in per_decay(R[a], DEC, lambda r: r["par"], lambda r: r["e_n"]).items()},
                   **{f"had:{k}": v for k, v in per_decay(R[a], DEC, lambda r: r["par"], lambda r: r["e_h"]).items()}}
               for a in arms}, arms, ref, ["n:gamma", "n:e", "had:gamma", "had:e"], unit=1.0)
        procs = collections.Counter(r.get("proc", "fluka") for a in arms for r in R[a])
        print("\n  Geant4 hard-root processes:", dict(procs))


if __name__ == "__main__":
    main(sys.argv[1].split(",") if len(sys.argv) > 1 else ["fl_sron", "g4_sr0", "g4_sr1sk"])
