#!/usr/bin/env python3
"""
analyze_wave1.py -- does FLUKA coalescence / heavy-fragment evaporation
matter for the slab observables? (Phase 0 wave 1, W 200/500 MeV.)

For each job in results/wave1/, integrates the boundary-crossing spectra
(BdxNeut, BdxProt, BdxPhot, BdxElec) over energy, per G4 seed and per
FLUKA cycle, and reports mean +- standard error (spread over the 5 seeds /
5 cycles). FLUKA cycles are converted individually with FLUKA's own
usxsuw so each cycle gives an independent integral.

Prints and writes results/wave1/wave1_summary.csv with:
  * the flag effect on each side:   G4 c1h1/c0h0, FLUKA dpm_both/dpm_none
  * the executable effect:          FLUKA dpm_none/fluka_none
  * matched interface/FLUKA ratios: c0h0/fluka_none, c1h1/dpm_both

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_wave1.py
"""
import csv
import math
import os
import sys
import tarfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "fluka_reference" / "scripts"))
import postprocess as pp  # noqa: E402  (run_merge, parse_tab_lis_1d)

RESULTS = HERE / "results" / "wave1"
OBSERVABLES = {"BdxNeut": 31, "BdxProt": 32, "BdxPhot": 33, "BdxElec": 35}
ENERGIES = (200, 500)
G4_CONFIGS = ("allhad_c0h0", "allhad_c1h1")
FLUKA_CONFIGS = ("fluka_none", "flukadpm_none", "flukadpm_both")


def integral(rows):
    a = np.asarray(rows)
    return float(np.sum(a[:, 2] * (a[:, 1] - a[:, 0])))


def extract(jobdir):
    out = jobdir / "extract"
    if not out.exists():
        tars = list(jobdir.glob("out_*.tar.gz"))
        if not tars:
            return None
        out.mkdir()
        with tarfile.open(tars[0]) as t:
            t.extractall(out)
    return out


def g4_values(cfg, e):
    """One integral per seed, per observable."""
    vals = {o: [] for o in OBSERVABLES}
    for jobdir in sorted(RESULTS.glob(f"g4_{cfg}_W_{e}MeV_s*")):
        ex = extract(jobdir)
        if ex is None:
            print(f"  missing output: {jobdir.name}", file=sys.stderr)
            continue
        for o in OBSERVABLES:
            a = np.loadtxt(ex / f"{o}_G4_W_50cm_{e}MeV.csv", delimiter=",", comments="#")
            vals[o].append(float(np.sum(a[:, 2] * (a[:, 1] - a[:, 0]))))
    return vals


def fluka_values(cfg, e):
    """One integral per cycle, per observable."""
    vals = {o: [] for o in OBSERVABLES}
    tag = f"fluka_{cfg}_W_{e}MeV_s01"
    ex = extract(RESULTS / tag)
    if ex is None:
        print(f"  missing output: {tag}", file=sys.stderr)
        return vals
    rundir = ex / tag
    cycles = sorted({p.name[len(tag):len(tag) + 3] for p in rundir.glob(f"{tag}[0-9][0-9][0-9]_fort.31")})
    for o, unit in OBSERVABLES.items():
        for c in cycles:
            base = f"percycle_{c}_{unit}"
            tab = rundir / f"{base}_tab.lis"
            if not tab.exists():
                pp.run_merge("usxsuw", [f"{tag}{c}_fort.{unit}"], base, str(rundir))
            vals[o].append(integral(pp.parse_tab_lis_1d(str(tab))))
    return vals


def mean_err(xs):
    xs = np.asarray(xs, dtype=float)
    if len(xs) < 2:
        return (float(xs.mean()) if len(xs) else math.nan), math.nan, len(xs)
    return float(xs.mean()), float(xs.std(ddof=1) / math.sqrt(len(xs))), len(xs)


def ratio(a, b):
    (ma, ea, _), (mb, eb, _) = a, b
    if not mb:
        return math.nan, math.nan
    r = ma / mb
    return r, abs(r) * math.sqrt((ea / ma) ** 2 + (eb / mb) ** 2) if ma else math.nan


def main():
    if not os.environ.get("FLUKA_DIR"):
        sys.exit("set FLUKA_DIR (needed for usxsuw)")
    stats = {}
    for e in ENERGIES:
        for cfg in G4_CONFIGS:
            for o, v in g4_values(cfg, e).items():
                stats[(cfg, e, o)] = mean_err(v)
        for cfg in FLUKA_CONFIGS:
            for o, v in fluka_values(cfg, e).items():
                stats[(cfg, e, o)] = mean_err(v)

    comparisons = [
        ("G4 flags on/off", "allhad_c1h1", "allhad_c0h0"),
        ("FLUKA cards on/off (flukadpm)", "flukadpm_both", "flukadpm_none"),
        ("FLUKA executable dpm/plain", "flukadpm_none", "fluka_none"),
        ("interface/FLUKA, flags off", "allhad_c0h0", "fluka_none"),
        ("interface/FLUKA, flags on", "allhad_c1h1", "flukadpm_both"),
    ]
    rows = []
    for e in ENERGIES:
        print(f"\n=== W 50 cm, {e} MeV  (ratio +- 1 sigma; n = seeds or cycles)")
        print(f"{'comparison':32s}" + "".join(f"{o:>20s}" for o in OBSERVABLES))
        for label, num, den in comparisons:
            line = f"{label:32s}"
            for o in OBSERVABLES:
                r, err = ratio(stats[(num, e, o)], stats[(den, e, o)])
                line += f"{r:>12.4f} +-{err:6.4f}"
                rows.append([e, label, num, den, o, r, err,
                             stats[(num, e, o)][2], stats[(den, e, o)][2]])
            print(line)
    out = RESULTS / "wave1_summary.csv"
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["energy_MeV", "comparison", "numerator", "denominator", "observable",
                    "ratio", "ratio_err", "n_num", "n_den"])
        w.writerows(rows)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
