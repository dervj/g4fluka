#!/usr/bin/env python3
"""
analyze_photonuc.py -- G4 vs FLUKA photonuclear source term from the
matched vertex/leakage tallies (SteppingAction PN*/LeakNeut CSVs on the G4
side, fluka_reference/user/photonuc/pntally.f pn_*.csv on the FLUKA side).

    python3 analyze_photonuc.py [--n=<atoms/cm3>] <label>=<dir> [<label>=<dir> ...]
    python3 analyze_photonuc.py --campaign=<name> [--csv=<summary.csv>]
    python3 analyze_photonuc.py --campaign=<name> --spectra
    python3 analyze_photonuc.py --campaign=<name> --ref=<campaign> [...]

Each <dir> is searched recursively; every file of one kind is summed
(raw counts and event counts both add, so G4 seeds and FLUKA cycles merge
the same way). The first label is the reference for ratios.
Prints, per label: photonuclear interactions and vertex neutrons per
primary, neutrons per interaction (by projectile class and KE band),
neutron multiplicity fractions, photon track length and effective
photonuclear cross section per projectile-energy bin (interactions /
(n * track length); --n gives the atom density, W: 6.322e22), and leaking
neutrons per primary by face and energy band.

--campaign unpacks results/<name>/<tag>/out_<tag>.tar.gz (into <tag>/out/,
again if the tarball is newer), groups jobs by (material, particle, energy) and config, and
prints one compact table per grid point with FLUKA as the reference;
--csv also writes the totals per point and config. --ref=<campaign> takes the
FLUKA jobs from that campaign instead (e.g. photonuc_v114u, whose G4 jobs
reuse photonuc's FLUKA runs).
"""
import math
import re
import shutil
import subprocess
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
    """d: one directory or a list of them (e.g. the seeds of one config)."""
    stem, suffix = KINDS[kind]
    return sorted(p for x in (d if isinstance(d, (list, tuple)) else [d]) for p in Path(x).rglob("*.csv")
                  if p.name.startswith(stem) or p.name.endswith(suffix))


def read(d, kind):
    """Sum rows over files: key = leading integer columns, values = floats."""
    return read_files(files(d, kind), kind)


def read_files(paths, kind):
    """read() over an explicit file list (e.g. one FLUKA cycle's file)."""
    nkey = {"vertex": 3, "mult": 3, "nspec": 4, "target": 2, "leak": 3}[kind]
    nint = {"vertex": 1, "mult": 3, "nspec": 2, "target": 2, "leak": 1}[kind]
    tot, nev, nfiles = defaultdict(lambda: None), 0, 0
    for p in paths:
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


TAG_RE = re.compile(r"^(g4|fluka)_(.+?)_(?:(gamma|em|ep)_)?(W|BPE)_([0-9.]+)MeV_s\d+$")
PART_NAME = {"gamma": "gamma", "em": "e-", "ep": "e+", None: "neutron"}
ATOMS = {"W": 6.322e22}


def groups_for(name, ref=None):
    """(mat, particle, E) -> label -> [unpacked job dirs], for one campaign;
    with ref, the FLUKA jobs come from campaign ref (and name's are ignored)."""
    res = Path(__file__).resolve().parent / "results"
    groups = defaultdict(lambda: defaultdict(list))   # (mat, part, E) -> label -> [dirs]
    missing = []
    tagdirs = sorted(p for p in (res / name).iterdir() if p.is_dir() and not (ref and p.name.startswith("fluka_")))
    if ref:
        tagdirs += sorted(p for p in (res / ref).iterdir() if p.is_dir() and p.name.startswith("fluka_"))
    for tagdir in tagdirs:
        m = TAG_RE.match(tagdir.name)
        if not m:
            continue
        tar = tagdir / f"out_{tagdir.name}.tar.gz"
        out = tagdir / "out"
        if not tar.exists():
            missing.append(tagdir.name)
            continue
        # re-unpack if a retried job replaced the tarball after an earlier unpack
        if out.exists() and tar.stat().st_mtime > out.stat().st_mtime:
            shutil.rmtree(out)
        if not out.exists():
            out.mkdir()
            subprocess.run(["tar", "xzf", str(tar), "-C", str(out)], check=True)
        if not files(out, "vertex"):
            missing.append(tagdir.name + " (no PN files)")
            continue
        code, cfg, part, mat, e = m.groups()
        label = "FLUKA" if code == "fluka" else cfg
        groups[(mat, PART_NAME[part], float(e))][label].append(out)
    if ref:   # only the grid points the campaign itself ran
        mine = {k for k, labs in groups.items() if any(l != "FLUKA" for l in labs)}
        groups = {k: v for k, v in groups.items() if k in mine}
    if missing:
        print(f"{len(missing)} jobs without usable output:", *missing, sep="\n  ")
    return groups


def campaign(name, csv_path, ref=None):
    groups = groups_for(name, ref)
    rows = []
    for (mat, part, e), labs in sorted(groups.items()):
        order = sorted(labs, key=lambda l: (l != "FLUKA", l))
        S = {l: summarize(labs[l]) for l in order}
        ref = S.get("FLUKA")
        print(f"\n#### {mat} {part} {e:g} MeV -- per primary (ratio to FLUKA)")
        print(f"  {'config':18s} {'events':>9s}  {'gamma-nuc int':>22s}  {'vertex n':>22s}  n/int"
              f"  {'leak up':>20s}  {'leak down':>20s}  {'leak lat':>20s}")
        for l in order:
            s = S[l]
            nint = sum(s[c][0] for c in range(3))
            nn = sum(s[c][1] for c in range(3))
            leak, lnev = s["leak"]
            lk = [sum(v[0] for k, v in leak.items() if k[0] == f) for f in range(3)]

            def cell(x, n, rx=None, rn=None):
                t = f"{x / n:.3e}" if n else "-"
                if rx and x:
                    t += f" ({(x / n) / (rx / rn):.2f})"
                return f"{t:>22s}"
            rint = sum(ref[c][0] for c in range(3)) if ref else None
            rnn = sum(ref[c][1] for c in range(3)) if ref else None
            rlk = ([sum(v[0] for k, v in ref["leak"][0].items() if k[0] == f) for f in range(3)]
                   if ref else [None] * 3)
            print(f"  {l:18s} {s['nev']:9d}  {cell(nint, s['nev'], rint, ref and ref['nev'])}"
                  f"  {cell(nn, s['nev'], rnn, ref and ref['nev'])}  {nn / nint if nint else float('nan'):.3f}"
                  + "".join(f"  {cell(lk[f], lnev, rlk[f], ref and ref['leak'][1])[2:]}" for f in range(3)))
            rows.append((mat, part, e, l, s["nev"], nint, nn, *lk))
    if csv_path:
        with open(csv_path, "w") as f:
            f.write("material,particle,E_MeV,config,events,pn_interactions,vertex_neutrons,"
                    "leak_up,leak_down,leak_lat\n")
            for r in rows:
                f.write(",".join(str(x) for x in r) + "\n")
        print(f"\nwrote {csv_path}")


NSPEC_BANDS = ((0, 1e-3, "<1"), (1e-3, 3e-3, "1-3"), (3e-3, 1e-2, "3-10"), (1e-2, 2e-2, "10-20"),
               (2e-2, 1e-1, "20-100"), (1e-1, 1e9, ">100"))   # vertex neutron KE, GeV (labels MeV)


def spectra(name, ref=None):
    """Per grid point: vertex neutrons per photonuclear interaction (all
    projectile classes) by neutron-KE band, multiplicity fractions, and
    leaking neutrons per primary by energy band (all faces) -- ratios to FLUKA."""
    for (mat, part, e), labs in sorted(groups_for(name, ref).items()):
        order = sorted(labs, key=lambda l: (l != "FLUKA", l))
        S = {}
        for l in order:
            vtx, nev, _ = read(labs[l], "vertex")
            nint = sum(v[0] for v in vtx.values())
            nsp, _, _ = read(labs[l], "nspec")
            vb = [sum(v[0] for k, v in nsp.items() if lo <= k[2] < hi) / nint for lo, hi, _ in NSPEC_BANDS]
            mult, _, _ = read(labs[l], "mult")
            h = [sum(v[0] for k, v in mult.items() if k[2] == m) for m in range(31)]
            mf = [h[0] / nint, h[1] / nint, h[2] / nint, sum(h[3:]) / nint]
            leak, lnev, _ = read(labs[l], "leak")
            lb = [sum(v[0] for k, v in leak.items() if lo <= k[1] < hi) / lnev for lo, hi, _ in LEAK_BANDS]
            S[l] = (nint, vb, mf, lb)
        ref = S.get("FLUKA")

        def cells(vals, rvals, f):
            return "  ".join(f"{f(v)}" + (f"({v / r:4.2f})" if ref and r else "      ") for v, r in
                             zip(vals, rvals if ref else vals))
        print(f"\n#### {mat} {part} {e:g} MeV")
        print("  vertex n / interaction, by n KE [MeV]: " + "  ".join(f"{b:>15s}" for *_, b in NSPEC_BANDS))
        for l in order:
            print(f"    {l:18s} {S[l][0]:7.0f} int " + cells(S[l][1], ref and ref[1], lambda v: f"{v:9.3f}"))
        print("  multiplicity P(0n, 1n, 2n, >=3n):")
        for l in order:
            print(f"    {l:18s} " + cells(S[l][2], ref and ref[2], lambda v: f"{v:9.3f}"))
        print("  leaking n / primary, all faces, by n energy: " + "  ".join(f"{b:>15s}" for *_, b in LEAK_BANDS))
        for l in order:
            print(f"    {l:18s} " + cells(S[l][3], ref and ref[3], lambda v: f"{v:9.2e}"))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    camp = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--campaign=")), None)
    ref = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--ref=")), None)
    if camp and "--spectra" in sys.argv:
        return spectra(camp, ref)
    if camp:
        return campaign(camp, next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--csv=")), None), ref)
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
