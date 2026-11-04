"""Fold the per-source production ratios (G4 build_gsrc vs FLUKA captally3, W) through the G4
boundary photons tallied by source x production energy (PhotVertexByEnergy), and compare the
predicted G4/FLUKA band ratio of exiting photons with the measured one (v114p grid vs wave2).

Prediction: FLUKA_pred(b) = sum_{s,v} G4_bdry[s,v,b] * F_s(v)/G_s(v), with F/G the FLUKA/G4
production ratio for source s in vertex group v (EM sources: 1; decay photons excluded = prompt).
This assumes identical photon transport in both codes (EM agrees, EM_SHOWER.md) and that the
codes differ only in the production spectrum of each source.
Variants switch the reweighting on per source, to attribute the band ratio."""
import glob, sys
import numpy as np

sys.path.insert(0, "/scratch/jdervan/flukastudy/g4fluka/phase0")
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import analyze_wphotsrc_prod as pc  # noqa: E402

S = pc.S
BANDS = [(0.5, 1), (1, 2), (2, 4), (4, 8)]
# vertex groups (MeV): 0.25 MeV to 4, 0.5 MeV to 8, then 8-20
GROUPS = [(a / 4, (a + 1) / 4) for a in range(16)] + [(4 + a / 2, 4.5 + a / 2) for a in range(8)] + [(8, 20)]
SRCS = ("cap", "inel<20", "had>=20")


def group_ratio(E):
    """FLUKA/G4 production ratio per vertex 0.05 MeV bin, constant within each group."""
    g4s = [d for d in sorted(glob.glob(f"{S}/g4/W_{E}_s*")) if glob.glob(d + "/GammaProdFine_*.csv")]
    fls = [d for d in sorted(glob.glob(f"{S}/fl/W_{E}_s*")) if glob.glob(d + "/cap.dat")]
    G, _ = pc.pool(g4s, pc.g4_seed)
    F, _ = pc.pool(fls, pc.fl_seed)
    w = {}
    for s in SRCS:
        r = np.ones(400)
        for a, b in GROUPS:
            sel = (pc.EMID > a) & (pc.EMID < b)
            g, f = G[s][0][sel].sum(), F[s][0][sel].sum()
            r[sel] = f / g if g > 0 else 1.0
        w[s] = r
    return w


def load_vtx(E):
    m, n = {}, 0
    for d in sorted(glob.glob(f"{S}/vtx/W_{E}_s*")):
        f = glob.glob(d + "/PhotVertexByEnergy_*.csv")
        if not f:
            continue
        n += 1
        for line in open(f[0]):
            if line.startswith("#"):
                continue
            s, ev, lo, hi, v = line.strip().split(",")
            iv = min(399, int(round(float(ev) / 0.05)))
            lo, hi = float(lo), float(hi)
            m.setdefault(s, {}).setdefault((lo, hi), np.zeros(400))[iv] += float(v) * (hi - lo)
    return m, n


def band_of(lo, hi):
    mid = np.sqrt(lo * hi) * 1e3
    for i, (a, b) in enumerate(BANDS):
        if a < mid < b:
            return i
    return None


_DATA = {}


def measured(E):
    import analyze_wave2 as aw, plot_wave2 as pw
    if not _DATA:
        _DATA.update({c: aw.collect(c)[0] for c in ("wave2", "v114p")})
    d = _DATA
    out = []
    for camp, cfg in (("v114p", "allhad_c0h0_v114p"), ("wave2", "fluka_none")):
        lo, hi, m, e = pw.stats(d[camp][("W", float(E), cfg)], "spec:BdxPhot", rebin=1)
        v, v2 = np.zeros(len(BANDS)), np.zeros(len(BANDS))
        for l, h, x, ee in zip(lo, hi, m, e):
            i = band_of(l, h)
            if i is not None:
                v[i] += x * (h - l)
                v2[i] += (ee * (h - l)) ** 2
        out.append((v, np.sqrt(v2)))
    (g, ge), (f, fe) = out
    return g / f, g / f * np.hypot(ge / g, fe / f)


def main(energies):
    for E in energies:
        m, n = load_vtx(E)
        if not n:
            continue
        w = group_ratio(E)
        meas, merr = measured(E)
        g4 = np.zeros(len(BANDS))
        comp = {s: np.zeros(len(BANDS)) for s in m}
        for s, rows in m.items():
            if s == "rdm":
                continue
            for (lo, hi), vv in rows.items():
                i = band_of(lo, hi)
                if i is not None:
                    g4[i] += vv.sum()
                    comp[s][i] += vv.sum()
        variants = {"all sources": SRCS, "capture only": ("cap",), "inel<20 only": ("inel<20",),
                    "had>=20 only": ("had>=20",), "cap + inel<20": ("cap", "inel<20")}
        print(f"\n=== W {E} MeV  ({n} G4 seeds for the boundary-by-vertex tally)  bands MeV {BANDS}")
        print("  G4 boundary composition (prompt):", "  ".join(
            f"{s} " + "/".join(f"{x:.2f}" for x in comp[s] / g4) for s in ("cap", "inel<20", "had>=20", "em") if s in comp))
        print(f"  {'measured G4/FLUKA':24s}", "  ".join(f"{x:.3f}±{e:.3f}" for x, e in zip(meas, merr)))
        for name, use in variants.items():
            fl = np.zeros(len(BANDS))
            for s, rows in m.items():
                if s == "rdm":
                    continue
                for (lo, hi), vv in rows.items():
                    i = band_of(lo, hi)
                    if i is not None:
                        fl[i] += (vv * (w[s] if s in use else 1.0)).sum()
            print(f"  {'pred, reweight ' + name:24s}", "  ".join(f"{x:.3f}      " for x in g4 / fl))


if __name__ == "__main__":
    main(sys.argv[1:] or ["50", "200", "1000"])
