"""W gamma production by source, G4 (build_gsrc GammaProdFine src_*) vs FLUKA (captally3 'fine' rows),
per primary, 0.05 MeV bins summed into bands; then the boundary band ratio predicted from the
G4 boundary composition (v114p grid) and the per-source production ratios."""
import glob, re, sys
import numpy as np

S = str(__import__('pathlib').Path(__file__).resolve().parent / "results" / "wphotsrc")
BANDS = [(0.1, 0.5), (0.5, 1), (1, 2), (2, 4), (4, 8)]
SRC = ["cap", "inel<20", "had>=20"]
G4KEY = {"src_nCapture": "cap", "src_neutronInelastic_lt20": "inel<20",
         "src_neutronInelastic_ge20": "had>=20", "src_otherInelastic": "had>=20"}
FLCOL = {"cap": 0, "inel<20": 1, "had>=20": 2}
EMID = (np.arange(400) + 0.5) * 0.05


def g4_seed(d):
    h = {s: np.zeros(400) for s in SRC}
    for line in open(glob.glob(d + "/GammaProdFine_*.csv")[0]):
        if line.startswith("#"):
            continue
        k, lo, hi, v = line.strip().split(",")
        if k in G4KEY:
            h[G4KEY[k]][int(round(float(lo) / 0.05))] += float(v)
    m = re.search(r"capture_reaction_count,([0-9.e+-]+)", open(glob.glob(d + "/CaptureGammaEnergetics_*.csv")[0]).read())
    n = int(re.search(r"N_events,(\d+)", open(glob.glob(d + "/CaptureGammaEnergetics_*.csv")[0]).read()).group(1))
    return h, float(m.group(1)) / n


def fl_seed(d):
    txt = open(d + "/cap.dat").read()
    n = int(re.search(r"events\s+(\d+)", txt).group(1))
    h = {s: np.zeros(400) for s in SRC}
    for line in txt.splitlines():
        if line.startswith("fine"):
            p = line.split()
            i = int(round(float(p[1]) / 0.05))
            for s in SRC:
                h[s][i] += float(p[3 + FLCOL[s]]) / n
    caps = float(re.search(r"captures\s+([0-9.E+-]+)", txt).group(1)) / n
    return h, caps


def pool(seeds, fn):
    rows = [fn(d) for d in seeds]
    out = {}
    for s in SRC:
        a = np.array([r[0][s] for r in rows])
        out[s] = (a.mean(0), a.std(0, ddof=1) / np.sqrt(len(a)) if len(a) > 1 else a.mean(0) * 0)
    c = np.array([r[1] for r in rows])
    return out, (c.mean(), c.std(ddof=1) / np.sqrt(len(c)) if len(c) > 1 else 0.)


def band(h, a, b):
    sel = (EMID > a) & (EMID < b)
    return h[0][sel].sum(), np.sqrt((h[1][sel] ** 2).sum())


def rat(x, y):
    r = x[0] / y[0] if y[0] > 0 else np.nan
    return r, r * np.hypot(x[1] / x[0] if x[0] else 0, y[1] / y[0] if y[0] else 0)


BDRY = "/scratch/jdervan/flukastudy/g4fluka/phase0/results/v114p"


def boundary_fractions(E):
    """G4 prompt-relevant boundary composition per band: cap / inel<20 / had>=20 / EM (annihil+eBrem+other)."""
    tot = {k: np.zeros(len(BANDS)) for k in ("cap", "inel<20", "had>=20", "EM")}
    mids = lambda lo, hi: np.sqrt(lo * hi)
    for d in sorted(glob.glob(f"{BDRY}/g4_allhad_c0h0_v114p_W_{E:g}MeV_s*/extract")):
        for line in open(glob.glob(d + "/PhotOriginByEnergy_*.csv")[0]):
            if line.startswith("#"):
                continue
            p, lo, hi, v, _ = line.strip().split(",")
            lo, hi, v = float(lo), float(hi), float(v)
            if p in ("neutronInelastic", "RadioactiveDecay"):
                continue          # neutronInelastic from the KE split; decay is not prompt
            k = "cap" if p == "nCapture" else "had>=20" if p.endswith("Inelastic") or "Capture" in p else "EM"
            for i, (a, b) in enumerate(BANDS):
                if a < mids(lo, hi) * 1e3 < b:
                    tot[k][i] += v * (hi - lo)
        for line in open(glob.glob(d + "/PhotNeutronKESplitByEnergy_*.csv")[0]):
            if line.startswith("#"):
                continue
            lo, hi, b20, a20, _ = map(float, line.strip().split(","))
            for i, (a, b) in enumerate(BANDS):
                if a < mids(lo, hi) * 1e3 < b:
                    tot["inel<20"][i] += b20 * (hi - lo)
                    tot["had>=20"][i] += a20 * (hi - lo)
    allp = sum(tot.values())
    return {k: v / allp for k, v in tot.items()}


def main(energies):
    print("bands MeV:", BANDS)
    for E in energies:
        g4s = sorted(glob.glob(f"{S}/g4/W_{E}_s*"))
        fls = sorted(d for d in glob.glob(f"{S}/fl/W_{E}_s*") if glob.glob(d + "/cap.dat"))
        g4s = [d for d in g4s if glob.glob(d + "/GammaProdFine_*.csv")]
        if not g4s or not fls:
            continue
        G, gc = pool(g4s, g4_seed)
        F, fc = pool(fls, fl_seed)
        print(f"\n=== W {E} MeV  (G4 {len(g4s)} seeds, FLUKA {len(fls)} seeds)")
        print(f"  captures/primary  G4 {gc[0]:.4g}  FLUKA {fc[0]:.4g}  ratio {gc[0]/fc[0]:.3f}")
        for s in SRC:
            ng, nf = G[s][0].sum(), F[s][0].sum()
            eg, ef = (G[s][0] * EMID).sum(), (F[s][0] * EMID).sum()
            extra = f"  per capture: G4 {ng/gc[0]:.2f} γ {eg/gc[0]:.2f} MeV, FLUKA {nf/fc[0]:.2f} γ {ef/fc[0]:.2f} MeV" if s == "cap" else ""
            print(f"  {s:8s} γ/primary G4 {ng:.4g} FLUKA {nf:.4g} ({ng/nf:.3f});  MeV/primary G4 {eg:.4g} FLUKA {ef:.4g} ({eg/ef:.3f}){extra}")
        print("  production ratio G4/FLUKA per band:")
        r = {}
        for s in SRC:
            r[s] = [rat(band(G[s], a, b), band(F[s], a, b)) for a, b in BANDS]
            print(f"    {s:8s}", "  ".join(f"{x:.3f}±{e:.3f}" for x, e in r[s]))
        tg = {k: (sum(G[s][0] for s in SRC), np.sqrt(sum(G[s][1] ** 2 for s in SRC))) for k in [0]}[0]
        tf = (sum(F[s][0] for s in SRC), np.sqrt(sum(F[s][1] ** 2 for s in SRC)))
        print("    all     ", "  ".join(f"{x:.3f}±{e:.3f}" for x, e in [rat(band(tg, a, b), band(tf, a, b)) for a, b in BANDS]))
        if float(E) >= 1:
            f = boundary_fractions(float(E))
            print("  G4 boundary composition:", "  ".join(f"{k} " + "/".join(f"{x:.2f}" for x in v) for k, v in f.items()))
            pred = []
            for i in range(len(BANDS)):
                inv = f["EM"][i] + sum(f[s][i] / r[s][i][0] for s in SRC if np.isfinite(r[s][i][0]) and r[s][i][0] > 0)
                pred.append(1 / inv)
            print("  predicted boundary G4/FLUKA:", "  ".join(f"{x:.3f}" for x in pred))


if __name__ == "__main__":
    main(sys.argv[1:] or ["0.1", "50", "200", "1000"])
