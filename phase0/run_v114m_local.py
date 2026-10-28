#!/usr/bin/env python3
"""
run_v114m_local.py -- run a campaign's G4 jobs on the login node instead of
OSPool, through the unchanged run_g4_job.sh, so the outputs
(results/<campaign>/<tag>/out_<tag>.tar.gz) are what an OSPool job returns
and analyze_wave2.collect() reads them as usual. Tags, seeds and job sizes
come from make_jobs.py; the binary is build_g4v114_fluka's (the one
make_jobs.py stages for 11.4.2 jobs), or build_g4v114u's for v114u configs,
and the FLUKA runtime the OSDF copy.

Used for the cheap BPE half of campaign v114m (W went to OSPool), and for
the unified-configuration validation campaign v114u_val.

    python3 run_v114m_local.py <campaign> <W|BPE> [n_parallel]
Skips jobs that already have an output tarball.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import make_jobs as mj

RUNTIME = mj.OSDF_DIR / "fluka_runtime_4-5.2_core.tar.gz"


def run(campaign, tag, line_args):
    jobdir = mj.HERE / "results" / campaign / tag
    jobdir.mkdir(parents=True, exist_ok=True)
    if list(jobdir.glob("out_*.tar.gz")):
        return tag, "exists"
    binary = mj.V114U_SRC if "v114u" in line_args[-1].split(",") else mj.V114_SRC
    for name, src in (("g4fluka", binary), (RUNTIME.name, RUNTIME)):
        link = jobdir / name
        if not link.exists():
            link.symlink_to(src)
    with open(jobdir / "job.out", "w") as out, open(jobdir / "job.err", "w") as err:
        rc = subprocess.run(["bash", str(mj.HERE / "run_g4_job.sh"), *line_args],
                            cwd=jobdir, stdout=out, stderr=err,
                            env={**os.environ, "G4FLUKA_COMMIT": COMMIT}).returncode
    (jobdir / "g4fluka").unlink(missing_ok=True)
    return tag, f"rc={rc}"


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in mj.CAMPAIGNS:
        sys.exit(__doc__)
    campaign, material = sys.argv[1], sys.argv[2]
    npar = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    jobs = []
    for code, cfg, mat, e_mev, njobs, nev, _ncyc, *rest in mj.CAMPAIGNS[campaign]:
        if code != "g4" or mat != material or rest:
            continue
        mode, coal, heavy, pe, g4opts = mj.G4_CONFIGS[cfg]
        if "g4v114" not in g4opts:
            sys.exit(f"{cfg}: only 11.4.2 configs run locally")
        for i in range(1, njobs + 1):
            tag = f"{code}_{cfg}_{mat}_{e_mev:g}MeV_s{i:02d}"
            s1, s2 = mj.seeds_for(f"{campaign}/{tag}")
            jobs.append((tag, [tag, mode, str(coal), str(heavy), mat, f"{e_mev:g}", str(nev),
                               str(s1), str(s2), str(pe), "neutron", g4opts]))
    with ThreadPoolExecutor(npar) as pool:
        for tag, status in pool.map(lambda j: run(campaign, *j), jobs):
            print(tag, status, flush=True)


# provenance: run_g4_job.sh records it; mark local runs and uncommitted trees
COMMIT = mj.git(mj.G4REPO, "rev-parse", "--short=10", "HEAD") + (
    "-dirty" if mj.git(mj.G4REPO, "status", "--porcelain", "--untracked-files=no") else "") + "-local"

if __name__ == "__main__":
    main()
