#!/usr/bin/env python3
"""make_bibval_jobs.py <campaign> [--hot FIRST:COUNT] [--cold FIRST:COUNT] [--per-job N]
                       [--codes g4,fluka|celer|celergpu]

Writes jobs/<campaign>_g4.txt and jobs/<campaign>_fluka.txt (one line per job:
CAMPAIGN TAG CODE STRATUM OFFSET N) with identical decay ranges in both codes, so every
decay is paired. Defaults: hot decays 80..1679 (0..79 were run locally, Q26), cold
decays 0..399, 40 decays per job. Refuses to write if staged.sub is missing, if a
staged file is absent from stage/ or OSDF, or if its md5 prefix no longer matches.
--codes celer: the Celeritas arm (staged_celer.txt, stage_celer/; stage_bibval_celer.sh);
its INPUTS file is the one of stage/."""
import argparse, hashlib, os, sys
here = os.path.dirname(os.path.abspath(__file__))
OSDF = "/ospool/uc-shared/project/futurecolliders/jdervan/flukastudy"
SIZES = {"hot": 6000, "cold": 4000}  # data lines in prim_hot6k.csv / prim_cold.csv

def md5_12(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:12]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("campaign")
    ap.add_argument("--hot", default="80:1600")
    ap.add_argument("--cold", default="0:400")
    ap.add_argument("--per-job", type=int, default=40)
    ap.add_argument("--no-osdf-check", action="store_true", help="only check stage/ (before --osdf)")
    ap.add_argument("--codes", default="g4,fluka")
    a = ap.parse_args()
    codes = a.codes.split(",")
    arm = codes[0] if codes[0] in ("celer", "celergpu") else None
    if (arm or any(c in ("celer", "celergpu") for c in codes)) and len(codes) > 1:
        sys.exit("--codes celer / celergpu must be alone (different staged files)")
    sfx = f"_{arm}" if arm else ""
    staged = dict(l.split() for l in open(f"{here}/staged{sfx}.txt"))
    if not os.path.exists(f"{here}/staged{sfx}.sub"):
        sys.exit(f"staged{sfx}.sub missing: run {'KIND=cuda ' if arm == 'celergpu' else ''}stage_bibval{'_celer' if arm else ''}.sh")
    for k, name in staged.items():
        sdir = f"{here}/stage" if k == "INPUTS" or not arm else f"{here}/stage_{arm}"
        for d in [sdir] + ([] if a.no_osdf_check else [OSDF]):
            p = f"{d}/{name}"
            if not os.path.exists(p):
                sys.exit(f"{k}: {p} missing (run stage_bibval.sh{'' if d.endswith('stage') else ' --osdf'})")
        prefix = name.split("_")[-1].split(".")[0]
        if md5_12(f"{sdir}/{name}") != prefix:
            sys.exit(f"{k}: md5 of {sdir}/{name} does not match its name")
    lines = {c: [] for c in codes}
    for stratum, spec in [("hot", a.hot), ("cold", a.cold)]:
        first, count = map(int, spec.split(":"))
        if count == 0:
            continue
        if first + count > SIZES[stratum]:
            sys.exit(f"{stratum}: {first}+{count} exceeds {SIZES[stratum]} decays")
        for off in range(first, first + count, a.per_job):
            n = min(a.per_job, first + count - off)
            for code in lines:
                tag = f"{code}_{stratum}_o{off:05d}_n{n}"
                lines[code].append(f"{a.campaign} {tag} {code} {stratum} {off} {n}")
    os.makedirs(f"{here}/jobs", exist_ok=True)
    for code, ls in lines.items():
        p = f"{here}/jobs/{a.campaign}_{code}.txt"
        open(p, "w").write("\n".join(ls) + "\n")
        print(f"{p}: {len(ls)} jobs")
    for code in lines:
        for l in lines[code]:
            os.makedirs(f"{here}/results/{a.campaign}/{l.split()[1]}", exist_ok=True)
    flag = {"g4": "", "fluka": " FLUKA=1", "celer": " CELER=1", "celergpu": " CELERGPU=1"}
    print("submit:\n" + "\n".join(f"  condor_submit bibval.sub JOBLIST=jobs/{a.campaign}_{c}.txt{flag[c]}"
                                    for c in codes))

if __name__ == "__main__":
    main()
