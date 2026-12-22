#!/usr/bin/env python3
"""analyze_timing.py [arms...] -- CPU s per decay on the unbiased paired decays of src_all.csv
(CELERITAS_BIB_LOG.md Q32). Every arm replays the same decays (offsets 0, 25, 50, 75; 25 each),
so the ratios are paired per job. Event-loop CPU from RunTiming (init excluded), timers off.
Arms: tcut = matched G4 + interface (Celeritas off); tk6 = + router mimic (e+-/gamma killed below
6/6/5 MeV); tcelerS2 = Celeritas on, host CPU; tkillcelerS2 = router on, Celeritas kills what it is
handed (CELER_KILL_OFFLOAD: the Geant4-side time with the real router and handover)."""
import glob, os, re, sys
import numpy as np
here = os.path.dirname(os.path.abspath(__file__))
FLUKA = (99.5, 7.2)  # Q23, s per unbiased decay (sampled decays, same node type)

def jobs(arm):
    out = {}
    for d in glob.glob(f"{here}/runs/full_{arm}_o*_n*"):
        f = f"{d}/RunTiming_BIB_mu+.csv"
        if not os.path.exists(f): continue
        m = re.search(r"_o(\d+)_n(\d+)$", d)
        t = [l for l in open(f) if l[:1].isdigit()][0].split(",")
        out[int(m.group(1))] = (int(t[0]), float(t[1]))
    return out

def main():
    arms = sys.argv[1:] or ["tcut", "tk6", "tcelerS2", "tkillcelerS2"]
    J = {a: jobs(a) for a in arms}
    ref = arms[0]
    offs = sorted(set.intersection(*[set(J[a]) for a in arms])) if all(J.values()) else []
    print(f"jobs complete in every arm: offsets {offs}")
    print(f"{'offset':>8s}" + "".join(f"{a:>14s}" for a in arms) + "".join(f"{a + '/' + ref:>20s}" for a in arms[1:]))
    for o in offs:
        row = [J[a][o][1] / J[a][o][0] for a in arms]
        print(f"{o:8d}" + "".join(f"{v:14.1f}" for v in row) + "".join(f"{v / row[0]:20.3f}" for v in row[1:]))
    if not offs: return
    tot = {a: sum(J[a][o][1] for o in offs) / sum(J[a][o][0] for o in offs) for a in arms}
    per = {a: np.array([J[a][o][1] / J[a][o][0] for o in offs]) for a in arms}
    print(f"{'pooled':>8s}" + "".join(f"{tot[a]:14.1f}" for a in arms) + "".join(f"{tot[a] / tot[ref]:20.3f}" for a in arms[1:]))
    for a in arms[1:]:
        r = per[a] / per[ref]
        print(f"  {a}/{ref}: job mean {r.mean():.3f} ± {r.std(ddof=1) / np.sqrt(len(r)) if len(r) > 1 else float('nan'):.3f}")
    print(f"\nFLUKA (Q23): {FLUKA[0]} ± {FLUKA[1]} s per unbiased decay")
    for a in arms:
        print(f"  FLUKA / {a}: {FLUKA[0] / tot[a]:.2f}")

if __name__ == "__main__":
    main()
