#!/usr/bin/env python3
"""
FLUKA's own neutron ELASTIC cross section on natural W, vs. G4's hadElastic
(identical in native and interface builds -- confirmed by xsprobe).

FLUKA exposes no queryable elastic cross section (checked: fluka_interface.hh
has only computeInelasticScatteringXS; no elastic wrapper, no dump utility in
the FLUKA distribution). Instead this uses FLUKA's own standard USRCOLL +
USRTRACK collision-estimator cards (fluka_prodtally/run_xscheck.sh,
runs_xscheck/<E>MeV/s1..s10, 10 independent-seed jobs x 20k events each,
stock 'fluka' executable, NEUTRON in SLABREG, 60 log bins from 20 MeV to
1.05x beam energy):

    Sigma_tot(E) = collision-density fluence(E) / track-length fluence(E)

This is the standard FLUKA transport identity (collision estimator = 1/mfp
weighted sampling); it sums EVERY neutron interaction type (elastic +
inelastic + capture + ...) with no reaction-type breakdown available from
these cards. Capture is neglected here (>=20 MeV, cross section ~mb vs.
~barn for elastic/inelastic -- not verified, just physically expected to be
negligible in this range):

    Sigma_elastic(FLUKA) ~= Sigma_tot(FLUKA) - Sigma_inelastic(FLUKA)

Sigma_inelastic(FLUKA) is NOT re-derived here -- it's the EXISTING
xs_interface.csv column (xsprobe query of FLUKAInelasticScatteringXS, which
calls fluka_interface::computeInelasticScatteringXS directly -- i.e. real
FLUKA physics, confirmed by reading FLUKAInelasticScatteringXS.cc and
fluka_interface.cc), converted from microscopic (barn/atom) to macroscopic
(1/cm) using natural-W atom density (rho=19.3 g/cm^3, A=183.84 g/mol,
Avogadro's number) so it's on the same footing as the USRCOLL/USRTRACK ratio.

Per-job (batch) means are kept separate for a standard-error-of-the-mean
error bar on Sigma_tot(FLUKA), which propagates into Sigma_elastic(FLUKA);
G4's hadElastic is a deterministic dataset query (xsprobe), so it has no
statistical error to report.

Output: elastic_xs_comparison.csv, ../plots/XS_elastic_comparison.png
"""
import csv
import glob
import os
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "fluka_prodtally"))
from parse_usrcoll_track import parse_detector  # noqa: E402

RUNS = os.path.join(HERE, "..", "..", "fluka_prodtally", "runs_xscheck")
N_W = 19.3 * 6.02214076e23 / 183.84   # atoms/cm^3, natural W (rho=19.3 g/cm^3, A=183.84)
BANDS_MEV = [(20, 50), (50, 100), (100, 200), (200, 500), (500, 1e9)]


def load_g4_xs(csv_path):
    d = {}
    for l in open(csv_path):
        if re.match(r"^\d+(\.\d+)?,", l):
            e, sin, sel, scap = l.strip().split(",")
            d[float(e)] = (float(sin), float(sel))   # (inelastic, elastic) barn
    return d


def fluka_sigma_tot_per_job(E):
    """Returns (E_bin_centers_MeV, array[n_jobs, n_bins] of Sigma_tot [1/cm])."""
    jobs = []
    edges = None
    for d in sorted(glob.glob(f"{RUNS}/{E}MeV/s*")):
        f51 = glob.glob(d + "/p*_fort.51") or glob.glob(d + "/fort.51")
        f52 = glob.glob(d + "/p*_fort.52") or glob.glob(d + "/fort.52")
        if not (f51 and f52):
            continue
        n1, lo1, hi1, coll = parse_detector(f51[0])
        n2, lo2, hi2, trk = parse_detector(f52[0])
        assert (n1, lo1, hi1) == (n2, lo2, hi2), f"{d}: USRCOLL/USRTRACK binning mismatch"
        coll, trk = np.array(coll), np.array(trk)
        with np.errstate(divide="ignore", invalid="ignore"):
            sigma = np.where(trk > 0, coll / trk, np.nan)
        jobs.append(sigma)
        if edges is None:
            edges = np.geomspace(lo1, hi1, n1 + 1) * 1000.0   # GeV -> MeV
    return 0.5 * (edges[:-1] + edges[1:]), np.array(jobs)


def band_average(ebins, jobs, lo, hi):
    """Weighted-by-nothing simple mean of Sigma_tot over bins in [lo,hi) MeV,
    per job, then mean+-sem across jobs."""
    m = (ebins >= lo) & (ebins < hi)
    if not m.any():
        return np.nan, np.nan
    per_job = np.nanmean(jobs[:, m], axis=1)
    per_job = per_job[~np.isnan(per_job)]
    return per_job.mean(), per_job.std(ddof=1) / np.sqrt(len(per_job)) if len(per_job) > 1 else np.nan


rows = []
fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=False)
for ax, E in zip(axes, (50, 200, 500)):
    g4 = load_g4_xs(os.path.join(HERE, "xs_interface.csv"))
    ebins, jobs = fluka_sigma_tot_per_job(E)

    band_lo, band_hi, sig_tot, sig_tot_err, sig_el_fluka, sig_el_g4, sig_in_g4 = [], [], [], [], [], [], []
    for lo, hi in BANDS_MEV:
        if lo >= E * 1.05:
            continue
        mean_tot, err_tot = band_average(ebins, jobs, lo, hi)
        if np.isnan(mean_tot):
            continue
        # G4 inelastic XS nearest this band's geometric-mean energy, converted to 1/cm
        emid = (lo * hi) ** 0.5
        e_g4 = min(g4, key=lambda x: abs(x - emid))
        sigma_in_g4_cm = g4[e_g4][0] * 1e-24 * N_W       # barn -> cm^2 -> 1/cm
        sigma_el_g4_cm = g4[e_g4][1] * 1e-24 * N_W
        sigma_el_fluka = mean_tot - sigma_in_g4_cm       # subtract FLUKA inelastic (== interface's, same physics)
        band_lo.append(lo); band_hi.append(hi)
        sig_tot.append(mean_tot); sig_tot_err.append(err_tot)
        sig_el_fluka.append(sigma_el_fluka); sig_el_g4.append(sigma_el_g4_cm); sig_in_g4.append(sigma_in_g4_cm)
        rows.append([E, lo, hi, mean_tot, err_tot, sigma_in_g4_cm, sigma_el_fluka,
                     sigma_el_fluka * err_tot / mean_tot if mean_tot else np.nan, sigma_el_g4_cm])

    emid = [np.sqrt(a * b) for a, b in zip(band_lo, band_hi)]
    ax.errorbar(emid, [x / N_W * 1e24 for x in sig_el_fluka],
                yerr=[x / N_W * 1e24 for x in np.array(sig_tot_err)], fmt="o-", color="black",
                label="FLUKA elastic (= tot - inel)")
    ax.plot(emid, [x / N_W * 1e24 for x in sig_el_g4], "s--", color="tab:blue", label="G4 hadElastic")
    ax.plot(emid, [x / N_W * 1e24 for x in sig_in_g4], ":", color="tab:purple", alpha=0.6, label="G4/FLUKA inelastic (ref.)")
    ax.set_xscale("log")
    ax.set_xlabel("neutron energy [MeV]")
    ax.set_title(f"{E} MeV beam")
    if E == 50:
        ax.set_ylabel(r"$\sigma$ (n + $^{nat}$W)  [barn]")
    ax.legend(fontsize=7)

fig.suptitle("Neutron elastic cross section on natural W: FLUKA (derived) vs. G4 hadElastic")
fig.tight_layout()
out_png = os.path.join(HERE, "..", "plots", "XS_elastic_comparison.png")
fig.savefig(out_png, dpi=130)
print("Saved", out_png)

with open(os.path.join(HERE, "elastic_xs_comparison.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["beam_E_MeV", "band_lo_MeV", "band_hi_MeV", "FLUKA_sigma_tot_percm", "FLUKA_sigma_tot_sem_percm",
                "G4_sigma_inelastic_percm", "FLUKA_sigma_elastic_derived_percm", "FLUKA_sigma_elastic_sem_percm",
                "G4_sigma_elastic_percm"])
    w.writerows(rows)
print(f"\n{'beam':>5} {'band MeV':>12} {'FLUKA tot':>10} {'+-':>7} {'G4 inel':>9} {'FLUKA el (der.)':>15} {'G4 hadElastic':>14} {'ratio FLUKA/G4':>14}")
for r in rows:
    E, lo, hi, tot, toterr, gin, elf, elferr, elg4 = r
    print(f"{E:5.0f} {lo:5.0f}-{hi:<5.0f} {tot/N_W*1e24:10.4f} {toterr/N_W*1e24:7.4f} {gin/N_W*1e24:9.4f} "
          f"{elf/N_W*1e24:15.4f} {elg4/N_W*1e24:14.4f} {elf/elg4:14.3f}")
