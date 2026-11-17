#!/usr/bin/env python3
"""
x8_edep_scale.py -- read-only size check for register X8 (user, 2026-11-17).

Prints the W prompt energy deposited per primary (Edep_total, GeV, mean over
seeds / cycles) for the unified arm v114f / allhad_c0h0_v114f and the FLUKA
reference flukapn_ref / fluka_pn at W 50, 200, 1000 MeV, and the absolute
gap G4 - FLUKA in MeV per primary. The gap is the scale against which the
candidate X8 mechanisms are compared (e.g. the W NeutronHP level-energy loss,
~0.06 MeV per primary at 200 MeV, phase0/W_PHOTON_SPECTRUM.md line 108).

Output: x8_edep_scale.txt next to this script. Nothing is written under phase0/.

    python3 x8_edep_scale.py
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PHASE0 = HERE.parent.parent / "phase0"
sys.path.insert(0, str(PHASE0))
import analyze_wave2 as aw  # noqa: E402  (collect() reads only)

ARMS = (("v114f", "allhad_c0h0_v114f"), ("flukapn_ref", "fluka_pn"))
ENERGIES = (50.0, 200.0, 1000.0)


def mean_err(xs):
    xs = np.asarray(xs, float)
    return xs.mean(), xs.std(ddof=1) / math.sqrt(len(xs))


def main():
    vals = {}
    for camp, cfg in ARMS:
        d = aw.collect(camp)[0]
        for E in ENERGIES:
            vals[(camp, E)] = mean_err([s[0]["Edep_total"] for s in d[("W", E, cfg)]]) + (len(d[("W", E, cfg)]),)
    out = ["# x8_edep_scale.py (paper/derived; read-only). W Edep_total per primary [GeV], prompt",
           f"{'E [MeV]':>8} {'unified v114f':>22} {'FLUKA flukapn_ref':>22} {'gap G4-FLUKA [MeV/primary]':>28}"]
    for E in ENERGIES:
        (g, ge, ng), (f, fe, nf) = vals[("v114f", E)], vals[("flukapn_ref", E)]
        gap, gape = (g - f) * 1e3, math.hypot(ge, fe) * 1e3
        out.append(f"{E:8g} {g:.6g}±{ge:.2g} (n={ng})".ljust(32) + f" {f:.6g}±{fe:.2g} (n={nf})".ljust(24)
                   + f" {gap:+.3f}±{gape:.3f}")
    (HERE / "x8_edep_scale.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
