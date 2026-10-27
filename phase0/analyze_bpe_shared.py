#!/usr/bin/env python3
"""
analyze_bpe_shared.py -- the 1.2-1.4 BPE exit-photon excess both G4 builds share.

Two settings mismatches, each tested by a local A/B run
(run_bpe_shared.sh, outputs in results/bpe_shared/):

  1. G4 NeutronHP de-excites the unbound 12C levels (MT 52-91, ENDF LR=23:
     breakup into 3 alpha) and 12C(n,alpha)9Be* with gammas from the legacy
     Inelastic/Gammas level tables, unless the NRESP71 carbon model is on
     (/process/had/particle_hp/use_NRESP71_model true; off by default).
     Arm "nr1".
  2. G4 RadioactiveDecay is active (1 y lifetime cut) and BdxPhot has no
     time cut, so beta+ residuals (11C, 10C) add a 0.511 MeV line and its
     Compton continuum. The FLUKA reference has no RADDECAY. Arms
     "nr1nordm" (G4 with /process/inactivate RadioactiveDecay) and FLUKA
     "evrd" (PHYSICS EVAPORAT, which FLUKA demands but plain PRECISIO
     already implies, + RADDECAY 2 + DCYSCORE -1 on all USRBDX).

Ratios are to the wave2 fluka_none reference, by photon-energy band. The
FLUKA "ref" arm is the unchanged reference input rerun locally (500k
primaries, one cycle): it fixes the decay comparison to the same seed and
shows the 200 MeV reference's own scatter.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_bpe_shared.py
Writes results/bpe_shared/analysis.txt.
"""
import sys

import numpy as np

import analyze_wave2 as aw
import postprocess as pp

OUT = aw.RESULTS / "bpe_shared"
ENERGIES = [10.0, 50.0, 100.0, 200.0, 500.0]
EDGES = [1e-4, 3e-4, 1e-3, 2e-3, 3e-3, 5e-3, 8e-3, 2e-2, 1.0]  # GeV
LABELS = [".1-.3", ".3-1", "1-2", "2-3", "3-5", "5-8", "8-20", ">20", "TOTAL", "0.511"]
G4_ARMS = [("G4 +NRESP71", "nr1"), ("G4 +NRESP71 -RadDecay", "nr1nordm")]
FLUKA_ARMS = [("FLUKA local ref", "ref"), ("FLUKA +RADDECAY", "evrd")]
SCALARS = ["BdxPhot", "BdxElec", "BdxNeut", "Edep_total"]


def bands(lo, hi, y):
    """Photons per primary in each EDGES band, the total, and the 0.511 MeV bin density."""
    n = y * (hi - lo)
    mid = np.sqrt(lo * hi)
    b = [n[(mid >= EDGES[i]) & (mid < EDGES[i + 1])].sum() for i in range(len(EDGES) - 1)]
    return np.array(b + [n.sum(), y[np.argmin(abs(mid - 5.11e-4))]])


def g4_bands(samples):
    return np.mean([bands(*p["spec:BdxPhot"]) for _, p in samples], axis=0)


def fluka_bands(d):
    tab = d / "phot_tab.lis"
    if not tab.exists():
        pp.run_merge("usxsuw", ["p001_fort.33"], "phot", str(d))
    r = np.asarray(pp.parse_tab_lis_1d(str(tab)))
    return bands(r[:, 0], r[:, 1], r[:, 2])


def g4_arm(e, tag):
    dirs = sorted((OUT / "g4").glob(f"BPE_{e:g}MeV_{tag}_s0[0-9]"))
    return [aw.g4_sample(d)[0] for d in dirs if list(d.glob("BdxPhot_*.csv"))]


def main():
    np.seterr(divide="ignore", invalid="ignore")  # the >20 MeV band is empty below 200 MeV
    v114, _ = aw.collect("v114")
    wave2, _ = aw.collect("wave2")
    lines = []
    for e in ENERGIES:
        ref = wave2[("BPE", e, "fluka_none")]
        f = g4_bands(ref)
        rows = [("G4 interface default", g4_bands(v114[("BPE", e, "allhad_c0h0_v114")]))]
        rows += [(lab, g4_bands(s)) for lab, tag in G4_ARMS if (s := g4_arm(e, tag))]
        rows += [(lab, fluka_bands(OUT / "fluka" / f"E{e:g}_{tag}"))
                 for lab, tag in FLUKA_ARMS if (OUT / "fluka" / f"E{e:g}_{tag}" / "p001_fort.33").exists()]
        lines.append(f"BPE {e:g} MeV exit photons / wave2 FLUKA, by band [MeV]")
        lines.append(f"{'':24}" + "".join(f"{h:>8}" for h in LABELS))
        lines += [f"{lab:24}" + "".join(f"{x / y:8.3f}" for x, y in zip(b, f)) for lab, b in rows]
        g4rows = [("G4 interface default", v114[("BPE", e, "allhad_c0h0_v114")])]
        g4rows += [(lab, s) for lab, tag in G4_ARMS if (s := g4_arm(e, tag))]
        lines.append(f"{'':24}" + "".join(f"{o:>12}" for o in SCALARS))
        for lab, s in g4rows:
            lines.append(f"{lab:24}" + "".join(
                f"{aw.mean_err([x[o] for x, _ in s])[0] / aw.mean_err([x[o] for x, _ in ref])[0]:12.3f}"
                for o in SCALARS))
        lines.append("")
    text = "\n".join(lines)
    print(text)
    (OUT / "analysis.txt").write_text(text + "\n")


if __name__ == "__main__":
    sys.exit(main())
