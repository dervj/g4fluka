#!/usr/bin/env python3
"""
analyze_photonuc.py -- G4 vs FLUKA photonuclear source term from the
matched vertex/leakage tallies (SteppingAction PN*/LeakNeut CSVs on the G4
side, fluka_reference/user/photonuc/pntally.f pn_*.csv on the FLUKA side).

    python3 analyze_photonuc.py [--n=<atoms/cm3>] <label>=<dir> [<label>=<dir> ...]

Each <dir> is searched recursively; every file of one kind is summed
(raw counts and event counts both add, so G4 seeds and FLUKA cycles merge
the same way). The first label is the reference for ratios.
Prints, per label: photonuclear interactions and vertex neutrons per
primary, neutrons per interaction (by projectile class and KE band),
neutron multiplicity fractions, photon track length and effective
photonuclear cross section per projectile-energy bin (interactions /
(n * track length); --n gives the atom density, W: 6.322e22), and leaking
neutrons per primary by face and energy band.
"""
import math
import sys
from collections import defaultdict
from pathlib import Path

KINDS = {  # kind -> (G4 file stem, FLUKA file suffix)
    "vertex": ("PNVertex_", "pn_vertex.csv"),
    "mult":   ("PNMult_",   "pn_mult.csv"),
    "nspec":  ("PNNeutSpec_", "pn_nspec.csv"),
    "target": ("PNTarget_", "pn_target.csv"),
    "leak":   ("LeakNeut_", "pn_leak.csv"),
}
CLASSES = ("gamma", "e-", "e+")
BANDS = ("<25MeV", "25-150MeV", ">=150MeV")
FACES = ("upstream", "downstream", "lateral")
LEAK_BANDS = ((0, 1e-9, "<1 eV"), (1e-9, 1e-4, "1eV-100keV"), (1e-4, 2e-2, "0.1-20MeV"),
              (2e-2, 1e9, ">20MeV"))


def files(d, kind):
    stem, suffix = KINDS[kind]
    return sorted(p for p in Path(d).rglob("*.csv")
                  if p.name.startswith(stem) or p.name.endswith(suffix))


def read(d, kind):
    """Sum rows over files: key = leading integer columns, values = floats."""
    nkey = {"vertex": 3, "mult": 3, "nspec": 4, "target": 2, "leak": 3}[kind]
    nint = {"vertex": 1, "mult": 3, "nspec": 2, "target": 2, "leak": 1}[kind]
    tot, nev, nfiles = defaultdict(lambda: None), 0, 0
    for p in files(d, kind):
        nfiles += 1
        for line in p.read_text().splitlines():
            if line.startswith("# events"):
                nev += int(line.split()[2])
                continue
            if not line.strip() or line.startswith("#"):
                continue
            f = [x.strip() for x in line.split(",")]
            key = tuple(f[:nkey])
            # bin edges are rounded so G4/FLUKA float formatting can't split a bin
            key = tuple(int(x) if i < nint else float(f"{float(x):.4e}") for i, x in enumerate(key))
            vals = [float(x) for x in f[nkey:]]
            tot[key] = vals if tot[key] is None else [a + b for a, b in zip(tot[key], vals)]
    return dict(tot), nev, nfiles


def summarize(d):
    out = {}
    vtx, nev, nf = read(d, "vertex")
    if not nev:
        sys.exit(f"{d}: no PN vertex files with events")
    out["nev"], out["nfiles"] = nev, nf
    for c in range(3):
        rows = [v for k, v in vtx.items() if k[0] == c]
        out[c] = [sum(r[i] for r in rows) for i in range(6)]
        out[("vtx", c)] = {k[1]: v for k, v in vtx.items() if k[0] == c}
    mult, _, _ = read(d, "mult")
    out["mult"] = mult
    leak, lnev, _ = read(d, "leak")
    out["leak"] = (leak, lnev)
    tgt, _, _ = read(d, "target")
    out["target"] = tgt
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    natoms = next((float(a[4:]) for a in sys.argv[1:] if a.startswith("--n=")), None)
    runs = [a.split("=", 1) for a in sys.argv[1:] if not a.startswith("--")]
    S = {lab: summarize(d) for lab, d in runs}
    ref = runs[0][0]

    def fmt(x, n, refx=None, refn=None):
        s = f"{x / n:.4e} +- {math.sqrt(max(x, 0)) / n:.1e}"
        if refx is not None and refx > 0 and x > 0:
            r = (x / n) / (refx / refn)
            s += f"  ({r:.3f} +- {r * math.sqrt(1 / x + 1 / refx):.3f})"
        return s

    print("events:", ", ".join(f"{lab} {S[lab]['nev']} ({S[lab]['nfiles']} files)" for lab, _ in runs))
    for c, cname in enumerate(CLASSES):
        if not any(S[lab][c][0] for lab, _ in runs):
            continue
        print(f"\n== {cname}-nuclear vertices (per primary; ratio to {ref}) ==")
        for lab, _ in runs:
            s, r = S[lab], S[ref]
            i, n = s[c][0], s[c][1]
            print(f"  {lab:10s} interactions {fmt(i, s['nev'], r[c][0], r['nev'])}")
            print(f"  {'':10s} vertex n     {fmt(n, s['nev'], r[c][1], r['nev'])}")
            print(f"  {'':10s} n/interaction {n / i if i else float('nan'):.3f}  "
                  f"<KE_n> {s[c][2] / n if n else float('nan'):.2f} MeV  "
                  f"p/int {s[c][3] / i if i else float('nan'):.3f}  "
                  f"pi+-/int {s[c][4] / i if i else float('nan'):.4f}")
        print(f"  by projectile KE band: interactions per primary | n per interaction | P(0n,1n,2n,3n,>=4n)")
        for b, bname in enumerate(BANDS):
            for lab, _ in runs:
                m = S[lab]["mult"]
                h = [m.get((c, b, k), [0.])[0] for k in range(31)]
                ni = sum(h)
                if not ni:
                    continue
                nn = sum(k * x for k, x in enumerate(h))
                frac = [h[0], h[1], h[2], h[3], sum(h[4:])]
                print(f"    {bname:10s} {lab:10s} {ni / S[lab]['nev']:.3e} | {nn / ni:.3f} | "
                      + " ".join(f"{x / ni:.3f}" for x in frac))
        tz = sorted({k[1] for lab, _ in runs for k in S[lab]["target"] if k[0] == c})
        if len(tz) > 1:
            print("  by target Z: interactions per primary, n per interaction")
            for z in tz:
                print(f"    Z={z:3d} " + "  ".join(
                    f"{lab} {S[lab]['target'].get((c, z), [0, 0])[0] / S[lab]['nev']:.3e} "
                    f"{(lambda v: v[1] / v[0] if v[0] else float('nan'))(S[lab]['target'].get((c, z), [0, 0])):.3f}"
                    for lab, _ in runs))

    print(f"\n== photons in the slab, per projectile-KE bin (per primary; ratio to {ref}) ==")
    print("  E_lo [MeV]  " + " | ".join(f"{lab}: L[cm]  int  sigma_eff[mb]" for lab, _ in runs)
          + "  | L ratio, sigma ratio")
    rv = S[ref][("vtx", 0)]
    for k in sorted({k for lab, _ in runs for k in S[lab][("vtx", 0)]}):
        cols = []
        rL, rI = rv.get(k, [0] * 6)[5], rv.get(k, [0] * 6)[0]
        if not any(S[lab][("vtx", 0)].get(k, [0] * 6)[0] for lab, _ in runs):
            continue
        for lab, _ in runs:
            v = S[lab][("vtx", 0)].get(k, [0] * 6)
            n = S[lab]["nev"]
            sig = v[0] / (natoms * v[5]) * 1e27 if natoms and v[5] else float("nan")
            cols.append(f"{v[5] / n:.3e} {v[0] / n:.2e} {sig:7.2f}")
        last = S[runs[-1][0]][("vtx", 0)].get(k, [0] * 6)
        ln = S[runs[-1][0]]["nev"]
        lr = (last[5] / ln) / (rL / S[ref]["nev"]) if rL else float("nan")
        sr = ((last[0] / last[5]) / (rI / rL)) if rI and last[5] and rL else float("nan")
        print(f"  {k * 1e3:9.2f}  " + " | ".join(cols) + f"  | {lr:.3f} {sr:.3f}")

    print(f"\n== leaking neutrons per primary (raw one-way counts; ratio to {ref}) ==")
    for f, fname in enumerate(FACES):
        for lo, hi, bname in ((0, 1e9, "all"),) + LEAK_BANDS:
            line = []
            for lab, _ in runs:
                leak, lnev = S[lab]["leak"]
                x = sum(v[0] for k, v in leak.items() if k[0] == f and lo <= k[1] < hi)
                rl, rn = S[ref]["leak"]
                rx = sum(v[0] for k, v in rl.items() if k[0] == f and lo <= k[1] < hi)
                line.append(f"{lab} {fmt(x, lnev, rx if lab != ref else None, rn)}")
            print(f"  {fname:10s} {bname:11s} " + " | ".join(line))


if __name__ == "__main__":
    main()
