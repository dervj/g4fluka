#!/usr/bin/env python3
"""Neutron yield (>=20 MeV neutronInelastic collisions) and elastic collision counts
per primary, native vs interface, WITH statistical error bars from the 5-seed
campaign (seeds/yield_{native,interface}_{200,500}/seed1..5, 20000 evt/seed).
Compares against the existing single-seed point estimates and the FLUKA batch
values already in fluka_neutron_yield_comparison.csv / neutron_elastic_comparison.csv."""
import csv, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
N_PER_SEED = 20000


def yield_total(path, E):
    tot_c = tot_n = 0.
    for x in csv.reader(l for l in open(os.path.join(path, f"NeutronYieldPerCollision_G4_W_50cm_{E}MeV.csv")) if not l.startswith("#")):
        proc, band, c, n, k = x[0], x[1], *map(float, x[2:5])
        if proc == "neutronInelastic" and band != "a_lt20MeV":
            tot_c += c; tot_n += n
    return tot_c / N_PER_SEED, tot_n / N_PER_SEED


def elastic_total(path, E):
    tot_c = 0.
    for x in csv.reader(l for l in open(os.path.join(path, f"NeutronElastic_G4_W_50cm_{E}MeV.csv")) if not l.startswith("#")):
        tot_c += float(x[1])
    return tot_c / N_PER_SEED


def seeded(build, E, fn):
    vals = [fn(os.path.join(HERE, "seeds", f"yield_{build}_{E}", f"seed{i}"), E) for i in range(1, 6)]
    arr = np.array(vals)
    if arr.ndim == 1:
        return arr.mean(), arr.std(ddof=1) / np.sqrt(len(arr))
    m = arr.mean(axis=0); e = arr.std(axis=0, ddof=1) / np.sqrt(len(arr))
    return m, e


print(f"{'quantity':>28} {'E':>4} {'native':>18} {'interface':>18} {'ratio i/n':>10} {'diff/sigma':>10}")
rows = []
for E in (200, 500):
    m_n, e_n = seeded("native", E, yield_total); cn, nn = m_n; cn_e, nn_e = e_n
    m_i, e_i = seeded("interface", E, yield_total); ci, ni = m_i; ci_e, ni_e = e_i
    ratio = ni / nn
    ratio_err = ratio * np.sqrt((nn_e / nn) ** 2 + (ni_e / ni) ** 2)
    diffsig = (ni - nn) / np.sqrt(nn_e**2 + ni_e**2)
    print(f"{'neutrons/primary (>=20MeV)':>28} {E:4d} {nn:8.3f}+/-{nn_e:.3f}   {ni:8.3f}+/-{ni_e:.3f}   {ratio:6.3f}+/-{ratio_err:.3f}  {diffsig:10.1f}")
    rows.append([E, "neutrons_ge20MeV_per_primary", nn, nn_e, ni, ni_e, ratio, ratio_err])

    en, en_e = seeded("native", E, elastic_total)
    ei, ei_e = seeded("interface", E, elastic_total)
    ratio_e = ei / en
    ratio_e_err = ratio_e * np.sqrt((en_e / en) ** 2 + (ei_e / ei) ** 2)
    diffsig_e = (ei - en) / np.sqrt(en_e**2 + ei_e**2)
    print(f"{'elastic collisions/primary (>=20MeV)':>28} {E:4d} {en:8.3f}+/-{en_e:.3f}   {ei:8.3f}+/-{ei_e:.3f}   {ratio_e:6.3f}+/-{ratio_e_err:.3f}  {diffsig_e:10.1f}")
    rows.append([E, "elastic_ge20MeV_per_primary", en, en_e, ei, ei_e, ratio_e, ratio_e_err])

with open("yield_elastic_witherr_summary.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["E_MeV", "quantity", "native_mean", "native_sem", "interface_mean", "interface_sem", "ratio_interface_over_native", "ratio_sem"])
    w.writerows(rows)
print("\nSaved yield_elastic_witherr_summary.csv")
