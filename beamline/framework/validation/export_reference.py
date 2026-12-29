#!/usr/bin/env python3
"""export_reference.py -- write ref_perdecay.csv, the per-decay DET_LAT reference that
compare.py checks new runs against (run once, where the validation campaigns live).

Arms (phase0/CELERITAS_BIB_LOG.md):
  fluka      FLUKA 4-5.2, bibval1 (Q28) + local near decays 0-79 (fl_sron, Q26)
  g4         matched G4 + interface, Celeritas off, bibval1 (Q28) + local near 0-79 (g4_sr1sk15)
  celer_cpu  + host Celeritas, bibval1c (Q37)
  celer_gpu  + Celeritas on V100, bibval1g (Q38)
Strata: near = prim_hot6k.csv (decay z >= -50 m), far = prim_cold.csv; decay = line index.
Quantities per decay (MeV, counts): analyze_paired.QTY, neutrinos excluded, in time = -5..15 ns.
"""
import csv, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "../../yieldgap"))
from analyze_paired import load, QTY

ARMS = {"fluka": ("bibval1_fluka", "fl_sron"), "g4": ("bibval1_g4", "g4_sr1sk15"),
        "celer_cpu": ("bibval1c_celer", None), "celer_gpu": ("bibval1g_celergpu", None)}
out = os.path.join(here, "ref_perdecay.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["stratum", "decay", "arm"] + QTY)
    for s, tag in (("near", "hot"), ("far", "cold")):
        for arm, (camp, local) in ARMS.items():
            d, cov = load(f"{camp}_{tag}")
            if local and tag == "hot":
                d2, c2 = load(local)
                for i in c2: d[i] = d2[i]
                cov |= c2
            for i in sorted(cov):
                w.writerow([s, i, arm] + [f"{d[i][q] * 1e3:.6g}" if q.startswith(("all", "in", "late")) else int(d[i][q]) for q in QTY])
            print(f"{s:4s} {arm:9s} {len(cov):5d} decays")
print("wrote", out)
