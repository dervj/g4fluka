#!/usr/bin/env python3
"""Same neutron-yield-per-collision comparison as compare_neutron_yield_fluka.py, but
keeps FLUKA's 10 independent-seed jobs (s1..s10, runs_W/<E>MeV/s*) SEPARATE instead of
summing them, so a batch-to-batch standard error on the mean is available for the FLUKA
side (the standard FLUKA way to get statistical errors on a track/production-length
estimator, since there's no analytic Poisson formula for it). G4 has no equivalent here
(single-seed 20k-event run per case) -- its numbers are point estimates only.
Prints neutrons/primary (>=20 MeV neutron collisions) with FLUKA's std-error-of-mean."""
import glob, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FP = os.path.join(HERE, "..", "fluka_prodtally", "runs_W")


def per_job_totals(E):
    """returns array of (neutrons_per_primary) for >=20 MeV neutron collisions, one per job"""
    out = []
    for d in sorted(glob.glob(f"{FP}/{E}MeV/s*")):
        fs = glob.glob(d + "/pt.*.dat")
        if not fs:
            continue
        nev = 0
        nneu = 0.0
        for l in open(fs[0]):
            t = l.split()
            if not t:
                continue
            if l.startswith("# events"):
                nev = int(t[2])
            elif t[0] == "SPEC" and int(t[1]) == 4 and int(t[3]) == 8:
                nneu += float(t[4])
        if nev:
            out.append(nneu / nev)
    return np.array(out)


for E in (50, 200, 500):
    v = per_job_totals(E)
    mean, sem = v.mean(), v.std(ddof=1) / np.sqrt(len(v))
    print(f"E={E:3d} MeV: {len(v)} independent FLUKA jobs, "
          f"neutrons/primary (>=20 MeV n coll) = {mean:.3f} +/- {sem:.3f} "
          f"({100*sem/mean:.1f}%)   [per-job: {np.array2string(v, precision=3)}]")
