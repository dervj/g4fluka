#!/usr/bin/env python3
"""analyze_gpuscan.py -- per-pass timing and physics of a GPU scan job
(run_gpu_job.sh with KIND:PEREVENT:NEVENTS[:SLOTS] passes; CELERITAS.md).

  python3 analyze_gpuscan.py results/gpuscan/<tag> [...]

Each <tag> directory holds out_<tag>.tar.gz (unpacked into <tag>/x/).
Timing: warm wall and CPU time per PRIMARY (RunTiming warm_* /
(warm_nevents x primaries_per_event)); speed-up = g4 pass / this pass, all
passes on the same node. Physics: per-primary tallies over the g4 pass.
"""
import csv
import glob
import sys
import tarfile
from pathlib import Path

import numpy as np


def unpack(tagdir):
    x = tagdir / "x"
    if not x.exists():
        tars = list(tagdir.glob("out_*.tar.gz"))
        if not tars:
            return None
        x.mkdir()
        with tarfile.open(tars[0]) as t:
            t.extractall(x, filter="data")
    return x


def timing(d):
    f = glob.glob(str(d / "RunTiming_*.csv"))
    if not f:
        return None
    row = next(csv.DictReader(l for l in open(f[0]) if not l.startswith("#")))
    nprim = float(row["warm_nevents"]) * float(row.get("primaries_per_event", 1))
    return {"wall_ms": 1e3 * float(row["warm_wall_s"]) / nprim,
            "cpu_ms": 1e3 * float(row["warm_cpu_s"]) / nprim,
            "nprim": nprim}


def zsum(d, stem):
    f = glob.glob(str(d / f"{stem}_Zproj_*.csv"))
    return np.loadtxt(f[0], delimiter=",")[:, 2].sum() if f else np.nan


def bdx(d, stem):
    f = glob.glob(str(d / f"{stem}_G4*.csv"))
    if not f:
        return np.nan
    a = np.loadtxt(f[0], delimiter=",", comments="#", usecols=(0, 1, 2))
    return ((a[:, 1] - a[:, 0]) * a[:, 2]).sum()


OBS = [("Edep", lambda d: zsum(d, "Edep")), ("EdepPr", lambda d: zsum(d, "EdepPrompt")),
       ("nFlux", lambda d: zsum(d, "NeutFlux")), ("nExit", lambda d: bdx(d, "BdxNeut")),
       ("gExit", lambda d: bdx(d, "BdxPhot"))]


def order(name):
    kind, rest = name.split("_pe")
    pe = int(rest.split("_")[0])
    s = int(rest.split("_s")[1].split("_")[0]) if "_s" in rest else 0
    return ({"g4": 0, "host": 1, "gpu": 2}[kind], pe, s)


for arg in sys.argv[1:]:
    tagdir = Path(arg)
    x = unpack(tagdir)
    if x is None:
        print(f"== {tagdir.name}: no output yet")
        continue
    prov = (x / "provenance.txt").read_text().splitlines()
    print(f"== {tagdir.name}: " + " | ".join(l for l in prov if l.startswith(("host", "args"))))
    print("   " + " | ".join(l for l in prov if "model name" in l or "," in l))
    passes = sorted((p for p in (x / "work").iterdir() if p.is_dir()), key=lambda p: order(p.name))
    ref = next((p for p in passes if p.name.startswith("g4_")), None)
    tref = timing(ref) if ref else None
    vref = {n: f(ref) for n, f in OBS} if ref else {}
    hdr = f"   {'pass':18s}{'prim':>8s}{'wall ms/p':>11s}{'cpu ms/p':>10s}{'x g4':>7s}"
    print(hdr + "".join(f"{n:>8s}" for n, _ in OBS) + "   (physics / g4 pass)")
    for p in passes:
        t = timing(p)
        if t is None:
            print(f"   {p.name:18s}  (no timing: pass failed?)")
            continue
        sp = tref["wall_ms"] / t["wall_ms"] if tref else np.nan
        vals = "".join(f"{f(p) / vref[n]:8.3f}" if vref else f"{f(p):8.3g}" for n, f in OBS)
        print(f"   {p.name:18s}{t['nprim']:8.0f}{t['wall_ms']:11.4f}{t['cpu_ms']:10.4f}{sp:7.2f}{vals}")
