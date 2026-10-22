#!/usr/bin/env python3
"""
analyze_g4v114.py -- G4-version pilot: stock Geant4 11.4.2 native (campaign
g4v114) against the Geant4 11.2.0 runs already in hand, at matched points.

  neutron beams       native_v114 vs wave2 native (11.2.0); both also / FLUKA
  W 10 MeV, photon    native_pe_v114 vs wave3 allhad_c0h0_pe -- the same
  evaporation         physics below 20 MeV (the interface acts only above)
  W gamma 15, 50 MeV  native_v114 vs photonuc native / native_nogp_pnxs
                      (11.2.0 stock / 11.2.0 with the 11.3+ fixes emulated)
                      and flukapn

Observables as analyze_wave2.py (energy-integrated exit fluences, deposited
energy, neutron track length, W 50 MeV depth profiles) and, for the gamma
points, analyze_photonuc.py's vertex tallies. Errors are seed-to-seed
standard errors (gamma points: one job each, so none).

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_g4v114.py
"""
import math
from pathlib import Path

import numpy as np

import analyze_photonuc as pn
import analyze_wave2 as w2

RES = Path(__file__).resolve().parent / "results"
NEUT_POINTS = (("W", 1), ("W", 10), ("W", 50), ("W", 200), ("BPE", 10), ("BPE", 200))
DEPTH_BANDS = (0, 5, 10, 20, 30, 40, 50)   # cm of depth, for the W 50 MeV profile ratios


def stat(samples, obs):
    return w2.mean_err([s[obs] for s, _ in samples])


def fmt(r):
    v, e = r
    if math.isnan(v):
        return f"{'-':>13s}"
    return f"{v:6.3f}" + (f" ±{e:5.3f}" if not math.isnan(e) else " " * 7)


def scalar_table(rows):
    print(f"  {'point':14s} {'observable':12s} {'11.4.2/11.2.0':>13s}  {'11.2.0/FLUKA':>13s}  "
          f"{'11.4.2/FLUKA':>13s}   n(11.4.2, 11.2.0)")
    for label, new, old, ref in rows:
        for obs in w2.OBSERVABLES:
            a, b = stat(new, obs), stat(old, obs)
            f = stat(ref, obs) if ref else (math.nan, math.nan)
            print(f"  {label:14s} {obs:12s} {fmt(w2.ratio(a, b))}  {fmt(w2.ratio(b, f))}  "
                  f"{fmt(w2.ratio(a, f))}   {len(new)}, {len(old)}")
        print()


def depth_bands(samples, key):
    zlo, zhi, mean, _ = w2.profile_stats(samples, key)
    zc = 0.5 * (zlo + zhi) - zlo[0]   # depth from the front face (slab is z = -50..0 cm)
    # per-seed band sums, so the band ratio gets a seed-to-seed error
    per = np.array([p[key][2] for _, p in samples])
    out = []
    for lo, hi in zip(DEPTH_BANDS[:-1], DEPTH_BANDS[1:]):
        m = (zc >= lo) & (zc < hi)
        out.append(w2.mean_err(per[:, m].sum(axis=1)))
    return out


def gamma_point(e):
    dirs = {"11.4.2 stock": [w2.extract(RES / "g4v114" / f"g4_native_v114_gamma_W_{e}MeV_s01")]}
    for cfg, lab in (("native", "11.2.0 stock"), ("native_nogp_pnxs", "11.2.0 nogp+pnxs"),
                     ("flukapn", "FLUKA")):
        code = "fluka" if cfg == "flukapn" else "g4"
        dirs[lab] = sorted((RES / "photonuc").glob(f"{code}_{cfg}_gamma_W_{e}MeV_s*/out"))
    S = {}
    for lab, d in dirs.items():
        d = [x for x in d if x is not None]
        if not d:
            print(f"  {lab}: no output yet")
            continue
        s = pn.summarize(d)
        leak, lnev = s["leak"]
        S[lab] = (s["nev"], sum(s[c][0] for c in range(3)) / s["nev"],
                  sum(s[c][1] for c in range(3)) / s["nev"], sum(v[0] for v in leak.values()) / lnev)
    ref = S.get("FLUKA")
    print(f"\n  W gamma {e} MeV, per primary (ratio to FLUKA)")
    print(f"  {'config':18s} {'events':>8s}  {'gamma-nuc int':>18s}  {'vertex n':>18s}  {'leaking n':>18s}")
    for lab, (nev, i, n, lk) in S.items():
        cells = [f"{x:.3e}" + (f" ({x / r:.2f})" if ref else "") for x, r in
                 zip((i, n, lk), ref[1:] if ref else (1, 1, 1))]
        print(f"  {lab:18s} {nev:8d}  " + "  ".join(f"{c:>18s}" for c in cells))


def main():
    print("collecting wave2 / wave3 / g4v114 ...")
    new, _ = w2.collect("g4v114")
    old, _ = w2.collect("wave2")
    pe_old, _ = w2.collect("wave3")

    print("\n#### neutron beams: stock native, Geant4 11.4.2 vs 11.2.0 (wave2), FLUKA = wave2")
    rows = []
    for mat, e in NEUT_POINTS:
        k = (mat, float(e))
        if new.get((*k, "native_v114")):
            rows.append((f"{mat} {e} MeV", new[(*k, "native_v114")], old[(*k, "native")],
                         old.get((*k, "fluka_none"))))
    scalar_table(rows)

    print("#### W 10 MeV, photon-evaporation capture gammas: 11.4.2 native_pe vs "
          "11.2.0 wave3 allhad_c0h0_pe")
    k = ("W", 10.0)
    if new.get((*k, "native_pe_v114")):
        scalar_table([("W 10 MeV pe", new[(*k, "native_pe_v114")], pe_old[(*k, "allhad_c0h0_pe")],
                       old.get((*k, "fluka_none")))])

    k = ("W", 50.0)
    if new.get((*k, "native_v114")):
        print("#### W 50 MeV depth profiles, ratio by depth band [cm]")
        for key in ("NeutFlux", "Edep"):
            a = depth_bands(new[(*k, "native_v114")], key)
            b = depth_bands(old[(*k, "native")], key)
            f = depth_bands(old[(*k, "fluka_none")], key)
            print(f"  {key}")
            for lo, hi, x, y, z in zip(DEPTH_BANDS[:-1], DEPTH_BANDS[1:], a, b, f):
                print(f"    {lo:2d}-{hi:2d}  11.4.2/11.2.0 {fmt(w2.ratio(x, y))}   "
                      f"11.2.0/FLUKA {fmt(w2.ratio(y, z))}   11.4.2/FLUKA {fmt(w2.ratio(x, z))}")

    print("\n#### photonuclear, W gamma beams")
    for e in (15, 50):
        gamma_point(e)


if __name__ == "__main__":
    main()
