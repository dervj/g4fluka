#!/usr/bin/env python3
"""Neutron yield per hadronic-inelastic collision, native vs interface, W50 200/500 MeV
(20k evt each, runs in yield_{native,interface}_<E>/; SteppingAction::WriteNeutronYieldCSV).
Prints per-primary totals/ratios by class and writes neutron_yield_summary.csv."""
import csv
N = 20000
def load(d, E):
    rows = [l for l in open(f"{d}/NeutronYieldPerCollision_G4_W_50cm_{E}MeV.csv") if not l.startswith("#")]
    return {(x[0], x[1]): list(map(float, x[2:])) for x in csv.reader(rows)}
CLASSES = [("all_inelastic", lambda p, b: True),
           ("n_p_inelastic_parent_ge20MeV", lambda p, b: p in ("neutronInelastic", "protonInelastic") and b != "a_lt20MeV"),
           ("n_inelastic_parent_lt20MeV_HP", lambda p, b: p == "neutronInelastic" and b == "a_lt20MeV"),
           ("other_processes", lambda p, b: p not in ("neutronInelastic", "protonInelastic"))]
def agg(d, f):
    v = [sum(x[k] for (p, b), x in d.items() if f(p, b)) for k in (0, 1, 2)]
    return [t / N for t in v]
out = []
for E in (200, 500):
    n, i = load(f"yield_native_{E}", E), load(f"yield_interface_{E}", E)
    for name, f in CLASSES:
        a, b = agg(n, f), agg(i, f)
        out.append([E, name] + a + b + [b[k] / a[k] if a[k] else float("nan") for k in range(3)])
with open("neutron_yield_summary.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["E_MeV", "class", "nat_coll_per_prim", "nat_neutrons_per_prim", "nat_neutronKE_MeV_per_prim",
                "ifc_coll_per_prim", "ifc_neutrons_per_prim", "ifc_neutronKE_MeV_per_prim",
                "ratio_coll", "ratio_neutrons", "ratio_neutronKE"])
    w.writerows(out)
for r in out: print(r[0], f"{r[1]:32s}", " ".join(f"{x:.3f}" for x in r[8:]))
