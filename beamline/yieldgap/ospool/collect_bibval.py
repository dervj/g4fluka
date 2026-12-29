#!/usr/bin/env python3
"""collect_bibval.py <campaign> -- unpack finished jobs of an OSPool BIB validation campaign
and link them where the analysis scripts look: ../runs/full_<campaign>_<code>_<stratum>_o<off>_n<n>
and ../runs/org_... (both -> results/<campaign>/<tag>/<tag>). Reports missing / failed jobs."""
import glob, os, sys, tarfile
here = os.path.dirname(os.path.abspath(__file__))
camp = sys.argv[1]
runs = os.path.join(os.path.dirname(here), "runs")
ok, missing, failed = 0, [], []
joblists = [p for p in (f"{here}/jobs/{camp}_{c}.txt" for c in ("g4", "fluka", "celer", "celergpu")) if os.path.exists(p)]
if not joblists:
    sys.exit(f"no job lists jobs/{camp}_{{g4,fluka,celer,celergpu}}.txt")
for line in [l for p in joblists for l in open(p).read().split("\n")]:
    if not line.strip():
        continue
    _, tag, code, stratum, off, n = line.split()
    d = f"{here}/results/{camp}/{tag}"
    tgz = f"{d}/out_{tag}.tar.gz"
    if not os.path.exists(tgz):
        missing.append(tag); continue
    if not os.path.isdir(f"{d}/{tag}"):
        with tarfile.open(tgz) as t:
            t.extractall(d, filter="data")
    if any(os.path.exists(f"{d}/{tag}/{f}") for f in ("fail.txt", "site_fail.txt")):
        failed.append(tag); continue
    for kind in ("full", "org"):
        link = f"{runs}/{kind}_{camp}_{code}_{stratum}_o{int(off)}_n{n}"
        if not os.path.islink(link):
            os.symlink(f"{d}/{tag}", link)
    ok += 1
print(f"{camp}: {ok} collected, {len(missing)} missing, {len(failed)} failed")
for t in failed:
    print("  failed:", t)
if missing:
    print("  missing:", " ".join(missing[:20]), "..." if len(missing) > 20 else "")
