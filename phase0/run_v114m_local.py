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
the unified-configuration validation campaign v114u_val. Photon / electron
beam campaigns (photonuc_v114u) run too; --nev=<n> overrides the events per
job (smoke tests, into results/<campaign>_smoke/).

    python3 run_v114m_local.py <campaign> <W|BPE> [n_parallel] [--part=<gamma|e->] [--e=<MeV>] [--nev=<n>]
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
    opts = line_args[-1].split(",")
    binary = mj.NOHP_SRC if "nohp" in opts else mj.V114U_SRC if "v114u" in opts else mj.V114_SRC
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
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) < 2 or args[0] not in mj.CAMPAIGNS:
        sys.exit(__doc__)
    campaign, material = args[0], args[1]
    npar = int(args[2]) if len(args) > 2 else 20
    outcamp = campaign + ("_smoke" if "nev" in opts else "")
    jobs = []
    for code, cfg, mat, e_mev, njobs, nev, _ncyc, *rest in mj.CAMPAIGNS[campaign]:
        part = rest[0] if rest else "neutron"
        if (code != "g4" or mat != material or part != opts.get("part", part)
                or ("e" in opts and float(opts["e"]) != e_mev)):
            continue
        mode, coal, heavy, pe, g4opts = mj.G4_CONFIGS[cfg]
        if "g4v114" not in g4opts:
            sys.exit(f"{cfg}: only 11.4.2 configs run locally")
        for i in range(1, njobs + 1):
            # same tag (and seed) convention as make_jobs.py
            ptag = "" if part == "neutron" else f"{part.replace('-', 'm').replace('+', 'p')}_"
            tag = f"{code}_{cfg}_{ptag}{mat}_{e_mev:g}MeV_s{i:02d}"
            s1, s2 = mj.seeds_for(f"{campaign}/{tag}")
            jobs.append((tag, [tag, mode, str(coal), str(heavy), mat, f"{e_mev:g}", opts.get("nev", str(nev)),
                               str(s1), str(s2), str(pe), part, g4opts]))
    with ThreadPoolExecutor(npar) as pool:
        for tag, status in pool.map(lambda j: run(outcamp, *j), jobs):
            print(tag, status, flush=True)


# provenance: run_g4_job.sh records it; mark local runs and uncommitted trees
COMMIT = mj.git(mj.G4REPO, "rev-parse", "--short=10", "HEAD") + (
    "-dirty" if mj.git(mj.G4REPO, "status", "--porcelain", "--untracked-files=no") else "") + "-local"

if __name__ == "__main__":
    main()
