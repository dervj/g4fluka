#!/usr/bin/env python3
"""celer_counters.py <arm> [<arm> ...] -- sums the Celeritas-side counters of complete runs
runs/full_<arm>_o*_n* (CELERITAS_BIB_LOG.md Q30+): router (tracks and kinetic energy handed to
Celeritas), black-hole kills inside Celeritas by volume, DET_LAT entries written by the Celeritas
SD, tracks lost at handover (ORANGE could not place them; g4.err "Killing track ... errored"),
STUCKKILL, and CPU time. Per decay."""
import glob, os, re, sys, collections

def arm_counters(arm):
    tot = collections.defaultdict(float); n = 0; runs = 0
    for d in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"runs/full_{arm}_o*_n*"))):
        if not os.path.exists(f"{d}/RunTiming_BIB_mu+.csv"): continue
        runs += 1
        t = [l for l in open(f"{d}/RunTiming_BIB_mu+.csv") if l[:1].isdigit()][0].split(",")
        n += int(t[0]); tot["cpu_s"] += float(t[1])
        for l in open(f"{d}/g4.log", errors="replace"):
            m = re.match(r"\[celer-router\] (\S+): to_celeritas (\d+) geant4_tracked (\d+) demoted (\d+) energy_to_celeritas_MeV (\S+)", l)
            if m:
                p = m.group(1); tot[f"to_celer_{p}"] += int(m.group(2)); tot[f"g4_{p}"] += int(m.group(3))
                tot[f"demoted_{p}"] += int(m.group(4)); tot[f"E_to_celer_{p}_MeV"] += float(m.group(5))
            m = re.match(r"\[celer-beamline\] killed in (\S+): (\S+) (\d+) tracks, (\S+) MeV", l)
            if m:
                tot[f"bh_{m.group(1)}_{m.group(2)}_n"] += int(m.group(3)); tot[f"bh_{m.group(1)}_{m.group(2)}_MeV"] += float(m.group(4))
            m = re.match(r"\[celer-beamline\] entries written by Celeritas SD: (\S+) (\d+), (\S+) MeV", l)
            if m:
                tot[f"sd_{m.group(1)}_n"] += int(m.group(2)); tot[f"sd_{m.group(1)}_MeV"] += float(m.group(3))
            m = re.match(r"\[celer-beamline\] SD calls from Geant4 tracks \(ignored\) (\d+), photons below the cut \(not written\) (\d+)", l)
            if m:
                tot["sd_g4_calls"] += int(m.group(1)); tot["sd_below_cut"] += int(m.group(2))
            m = re.match(r"\*\*\* g4fluka: STUCKKILL killed (\d+) tracks, kinetic energy (\S+) MeV", l)
            if m:
                tot["stuck_n"] += int(m.group(1)); tot["stuck_MeV"] += float(m.group(2))
        for l in open(f"{d}/g4.err", errors="replace"):
            if "TrackingCutExecutor" in l and '"status":"errored"' in l:
                m = re.search(r": (lost|depositing) (\S+) MeV", l)
                tot["handover_lost_n"] += 1
                if m: tot["handover_lost_MeV"] += float(m.group(2))
            elif "error@" in l and "could not find associated volume" not in l and "SynRad" not in l \
                    and "TrackingCutExecutor" not in l:
                tot["other_errors"] += 1
    return runs, n, tot

def main():
    for arm in sys.argv[1:]:
        runs, n, tot = arm_counters(arm)
        print(f"== {arm}: {runs} complete runs, {n} decays")
        if not n: continue
        for k in sorted(tot):
            print(f"  {k:34s} {tot[k] / n:14.4g} per decay   (total {tot[k]:.6g})")

if __name__ == "__main__":
    main()
