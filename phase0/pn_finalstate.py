#!/usr/bin/env python3
"""
pn_finalstate.py -- photonuclear final states from a /tracking/verbose 1 log:
every track whose parent is the primary photon, in events where the primary
ended in photonNuclear (the EM photon processes are inactivated in the macro,
so all its secondaries come from that vertex). EM-shower study, EM_SHOWER.md.

    python3 pn_finalstate.py <log> [<log> ...]     (.gz logs are read too)

The logs in results/photonuc_v114u/finalstate/ came from run_v114.mac
(build_g4v114u, interface environment as run_g4_job.sh sets it, plus
G4FLUKA_CAPXS=hp) and run_v112.mac (build_fluka, Geant4 11.2.0): 30k 50 MeV
photons on the 50 cm BPE slab.
"""
import gzip
import re
import sys
from collections import Counter, defaultdict

LIGHT = ("neutron", "proton", "alpha", "deuteron", "triton", "He3", "gamma", "e-", "e+")


def parse(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", errors="replace") as f:
        lines = f.read().splitlines()
    evs, cur, i = [], None, 0
    while i < len(lines):
        m = re.search(r"Particle = (\S+),\s+Track ID = (\d+),\s+Parent ID = (\d+)", lines[i])
        if not m:
            i += 1
            continue
        p, tid, par = m.group(1), int(m.group(2)), int(m.group(3))
        if tid == 1 and par == 0:
            cur = {"pn": False, "sec": []}
            evs.append(cur)
        j = i + 1   # step 0 line: initial kinetic energy
        while j < len(lines) and not lines[j].strip().startswith("0 "):
            j += 1
        ke = float(lines[j].split()[4]) if j < len(lines) else 0.
        k, procs = j + 1, []
        while k < len(lines) and lines[k].strip() and lines[k].strip()[0].isdigit():
            procs.append(lines[k].split()[-1])
            k += 1
        if tid == 1 and "photonNuclear" in procs:
            cur["pn"] = True
        if par == 1:
            cur["sec"].append((p, ke))
        i = k
    return [e for e in evs if e["pn"]]


def main():
    for path in sys.argv[1:]:
        evs = parse(path)
        n = len(evs)
        cnt, esum, resid, chan = Counter(), defaultdict(float), Counter(), Counter()
        for e in evs:
            for p, ke in e["sec"]:
                key = p if p in LIGHT else "pion" if p.startswith("pi") else "ion"
                cnt[key] += 1
                esum[key] += ke
                if key == "ion":
                    resid[re.sub(r"\[.*", "", p)] += 1
            chan[" ".join(sorted(re.sub(r"\[.*\]", "*", p) for p, _ in e["sec"]))] += 1
        print(f"== {path}: {n} photonuclear events")
        print("  per event: " + "  ".join(f"{k} {cnt[k] / n:.3f} (<KE> {esum[k] / cnt[k]:.2f} MeV)"
                                         for k in sorted(cnt)))
        print(f"  summed secondary KE per event: {sum(esum.values()) / n:.2f} MeV")
        print("  residual ions:", resid.most_common(8))
        print("  top channels:", chan.most_common(8))


if __name__ == "__main__":
    main()
