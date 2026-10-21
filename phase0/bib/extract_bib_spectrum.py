#!/usr/bin/env python3
"""
extract_bib_spectrum.py -- BIB energy spectra (dN/dlog10 E) of the particles
entering the detector, from a MAIA 10 TeV edm4hep BIB sample directory. Current reference sample
(per the user, 2026-10-21): /ospool/uc-shared/public/futurecolliders/
gregorypenn/BIB_v9/{sim_mp,sim_mm}. An older sample is in
/ospool/uc-shared/project/futurecolliders/larsonma/10TeV_MAIA_edm4hepBIB.

The BIB particles are the generator-level MCParticles (generatorStatus == 1)
of the ddsim output files. The files were written with podio 1.4 / edm4hep
0.99: read them with a Key4hep stack (source /cvmfs/sw.hsf.org/key4hep/setup.sh);
the muon-collider releases (<= 2.9, edm4hep 0.10) misread the momenta.

Spectra are made from a random subset of files and scaled by (all files /
files read). The particles carry no weights in these files, so the scaled
spectra assume the full set of files is one bunch crossing; the shape does
not depend on that.

    source /cvmfs/sw.hsf.org/key4hep/setup.sh
    python3 extract_bib_spectrum.py <sample_dir> <label> [n_files]

Writes bib_spectrum_<label>.csv: E_lo_GeV, E_hi_GeV, then dN/dlog10E for
neutrons and photons, in time (-5 to 15 ns) and all times. Also writes
bib_neutron_spectrum_<beam>_intime.csv in the two-column format fold_bib.py
reads (bin centre, dN/dlogE).
"""
import random
import sys
from pathlib import Path

import numpy as np
import ROOT

OUT = Path(__file__).resolve().parent
EDGES = np.arange(-15.0, 1.01, 0.1)   # log10(E/GeV), 0.1-decade bins
T_LO, T_HI = -5.0, 15.0               # ns, the in-time window of the MAIA plot


def main():
    sample, beam = Path(sys.argv[1]), sys.argv[2]
    nread = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    files = sorted(str(p) for p in sample.glob("*.edm4hep.root"))
    random.Random(12345).shuffle(files)
    use = files[:nread]
    f0 = ROOT.TFile.Open(files[0])   # keep the file open while reading its metadata
    meta = f0.Get("podio_metadata")
    meta.GetEntry(0)
    print("written with podio", [getattr(meta.PodioBuildVersion, a) for a in ("major", "minor", "patch")],
          "edm4hep", [getattr(meta.edm4hep___Version, a) for a in ("major", "minor", "patch")])
    ROOT.EnableImplicitMT(4)
    df = ROOT.RDataFrame("events", use)
    # one row per event; the per-particle columns are RVecs
    df = (df.Define("prim", "MCParticles.generatorStatus == 1")
            .Define("p2", "MCParticles.momentum.x*MCParticles.momentum.x + "
                          "MCParticles.momentum.y*MCParticles.momentum.y + "
                          "MCParticles.momentum.z*MCParticles.momentum.z")
            .Define("ke", "sqrt(p2 + MCParticles.mass*MCParticles.mass) - MCParticles.mass")
            .Define("intime", f"MCParticles.time >= {T_LO} && MCParticles.time <= {T_HI}"))
    cols = {}
    for name, pdg in (("neutron", 2112), ("photon", 22)):
        for tw in ("intime", "all"):
            sel = f"prim && MCParticles.PDG == {pdg}" + (" && intime" if tw == "intime" else "")
            cols[(name, tw)] = df.Define(f"le_{name}_{tw}", f"log10(ke[{sel} && ke > 0])") \
                                 .Histo1D(("h", "", len(EDGES) - 1, EDGES[0], EDGES[-1]), f"le_{name}_{tw}")
    scale = len(files) / len(use)
    out = {k: np.array([h.GetBinContent(i + 1) for i in range(len(EDGES) - 1)]) * scale / 0.1
           for k, h in cols.items()}   # per 1.0 in log10 E, per bunch crossing (if all files = 1 BX)
    lo, hi = 10 ** EDGES[:-1], 10 ** EDGES[1:]
    with open(OUT / f"bib_spectrum_{beam}.csv", "w") as f:
        f.write(f"# {sample}\n# MAIA 10 TeV edm4hep BIB, {beam}, generator-level particles; {len(use)} of {len(files)} files,\n"
                f"# scaled by {scale:.3f}. dN/dlog10E per bunch crossing IF all files = 1 BX (unweighted).\n"
                "E_lo_GeV,E_hi_GeV,n_intime,n_all,gamma_intime,gamma_all\n")
        for i in range(len(lo)):
            f.write(f"{lo[i]:.4e},{hi[i]:.4e},{out[('neutron','intime')][i]:.4e},{out[('neutron','all')][i]:.4e},"
                    f"{out[('photon','intime')][i]:.4e},{out[('photon','all')][i]:.4e}\n")
    centre = np.sqrt(lo * hi)
    keep = out[("neutron", "intime")] > 0
    with open(OUT / f"bib_neutron_spectrum_{beam}_intime.csv", "w") as f:
        f.write(f"# {sample}\n# MAIA 10 TeV edm4hep BIB, {beam}, in-time ({T_LO} to {T_HI} ns) neutrons, from\n"
                f"# extract_bib_spectrum.py ({len(use)} of {len(files)} files). E_GeV,dN_dlogE\n")
        for c, v in zip(centre[keep], out[("neutron", "intime")][keep]):
            f.write(f"{c:.4e},{v:.4e}\n")
    for k, v in out.items():
        print(f"{k[0]:8s} {k[1]:6s}: total {v.sum() * 0.1:.3e} per BX, peak at {centre[np.argmax(v)]:.2e} GeV")


if __name__ == "__main__":
    main()
