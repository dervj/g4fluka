#!/usr/bin/env python3
"""
photon_attenuation.py -- narrow-beam photon transmission through a thin slab
in Geant4 (unified configuration, build_g4v114u, interface environment) and
FLUKA (photonuc's deck with THICK changed, plain fluka, USERDUMP dropped), to
compare the total photon attenuation coefficient mu of the two codes
(EM-shower study, EM_SHOWER.md: W shower depth profile, BPE photon-beam
energy deposited). Survivors = photons crossing the downstream face in the
exit-spectrum bin that holds E0 (unscattered + coherent / very-forward
scattered); mu_G4 / mu_FLUKA = 1 - ln(T_G4 / T_FLUKA) / (mu x)_FLUKA.

    python3 photon_attenuation.py <W|BPE> <thickness_cm> <E_MeV> [E_MeV ...]
Runs NRUN G4 and NRUN FLUKA jobs of NPRIM photons per energy, in parallel,
into results/photonuc_v114u/attenuation/<mat>_<thick>cm_<E>MeV/.
"""
import hashlib
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import analyze_wave2 as aw

HERE = Path(__file__).resolve().parent
FLUKA_DIR = HERE.parent.parent / "fluka4-5.2"
G4BIN = HERE.parent / "build_g4v114u" / "g4fluka"
LCG = "/cvmfs/sft.cern.ch/lcg/views/LCG_110a/x86_64-el9-gcc13-opt/setup.sh"
OUT = HERE / "results" / "photonuc_v114u" / "attenuation"
NRUN, NPRIM = 5, 400000
G4MAT = {"W": "Tungsten", "BPE": "BPE"}
SRCDECK = {"W": "fluka_flukapn_gamma_W_15MeV_s01", "BPE": "fluka_flukapn_gamma_BPE_15MeV_s01"}


def seed(*key):
    return int.from_bytes(hashlib.sha256("/".join(map(str, key)).encode()).digest()[:4], "big") % 900_000_000 + 1


def run_g4(d, mat, thick, e, i):
    w = d / f"g4_r{i:02d}"
    if list(w.glob("BdxPhotPrompt_*.csv")):
        return
    w.mkdir(parents=True, exist_ok=True)
    (w / "run.mac").write_text(
        f"/det/setMaterial {G4MAT[mat]}\n/det/setThickness {thick} cm\n"
        f"/random/setSeeds {seed('g4', mat, thick, e, i)} {seed('g4b', mat, thick, e, i)}\n/run/initialize\n"
        "/process/had/particle_hp/use_NRESP71_model true\n"
        f"/beam/particle gamma\n/beam/energy {e} MeV\n/run/beamOn {NPRIM}\n")
    env = (f"source {LCG} >/dev/null 2>&1; export FLUKA_PATH={FLUKA_DIR} FLUKADATA={FLUKA_DIR}/data "
           f"PATH={FLUKA_DIR}/bin:$PATH G4FLUKA_PHYSLIST=interface_allhad G4FLUKA_COALESCE=0 "
           f"G4FLUKA_HEAVYFRAG=0 G4FLUKA_CAPXS=hp; {G4BIN} run.mac > g4.log 2>&1")
    subprocess.run(["bash", "-c", env], cwd=w, check=True)


def run_fluka(d, mat, thick, e, i):
    w = d / f"fl_r{i:02d}"
    if (w / "p001_fort.33").exists():
        return
    w.mkdir(parents=True, exist_ok=True)
    tag = SRCDECK[mat]
    src = next((HERE / "results" / "photonuc" / tag).rglob(f"{tag}.inp"))
    out = []
    for line in src.read_text().splitlines(keepends=True):
        if line.startswith(("USERDUMP", "RANDOMIZ", "START")):
            continue
        if line.startswith("#define THICK"):
            line = f"#define THICK {thick:g}\n"
        if line.startswith("BEAM "):
            line = f"BEAM      {-e / 1000:>10.6g}" + line[20:]
        if line.startswith("STOP"):
            out.append(f"RANDOMIZ         1.0{seed('fl', mat, thick, e, i):>10d}\n")
            out.append(f"START     {NPRIM:>10d}\n")
        out.append(line)
    (w / "p.inp").write_text("".join(out))
    env = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin", "FLUKA_DIR": str(FLUKA_DIR)}
    with open(w / "rf.out", "w") as f:
        subprocess.run([str(FLUKA_DIR / "bin" / "rfluka"), "-e", str(FLUKA_DIR / "bin" / "fluka"), "-N0", "-M1",
                        "p.inp"], cwd=w, env=env, stdout=f, stderr=subprocess.STDOUT, check=True)


def survivors(lo, hi, v, e):
    i = int(np.searchsorted(hi, e / 1000, side="left"))
    return v[i] * (hi[i] - lo[i]) * 40000.   # photons per primary in the E0 bin (cos ~ 1)


def main():
    mat, thick, energies = sys.argv[1], float(sys.argv[2]), [float(x) for x in sys.argv[3:]]
    tasks = []
    for e in energies:
        d = OUT / f"{mat}_{thick:g}cm_{e:g}MeV"
        tasks += [(f, d, mat, thick, e, i) for i in range(1, NRUN + 1) for f in (run_g4, run_fluka)]
    with ThreadPoolExecutor(20) as pool:
        list(pool.map(lambda t: t[0](*t[1:]), tasks))
    print(f"{mat} {thick:g} cm, {NRUN}x{NPRIM} photons per code and energy")
    for e in energies:
        d = OUT / f"{mat}_{thick:g}cm_{e:g}MeV"
        g = [survivors(*np.loadtxt(aw.one(w, "BdxPhotPrompt_*.csv"), delimiter=",", comments="#").T, e)
             for w in sorted(d.glob("g4_r*"))]
        f = []
        for w in sorted(d.glob("fl_r*")):
            tab = w / "u33_tab.lis"
            if not tab.exists():
                aw.pp.run_merge("usxsuw", ["p001_fort.33"], "u33", str(w))
            r = np.asarray(aw.pp.parse_tab_lis_1d(str(tab)))
            f.append(survivors(r[:, 0], r[:, 1], r[:, 2], e))
        (gm, ge), (fm, fe) = aw.mean_err(g), aw.mean_err(f)
        r, re_ = gm / fm, gm / fm * math.hypot(ge / gm, fe / fm)
        mux = -math.log(fm)
        print(f"  {e:6g} MeV  T_G4 {gm:.5f}  T_FLUKA {fm:.5f}  ratio {r:.5f} ± {re_:.5f}  "
              f"mu_G4/mu_FLUKA {1 - math.log(r) / mux:.4f} ± {re_ / r / mux:.4f}  (mu x FLUKA {mux:.3f})")


if __name__ == "__main__":
    main()
