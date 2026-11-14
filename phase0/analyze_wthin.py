#!/usr/bin/env python3
"""
analyze_wthin.py -- R4 thin-W elastic angular test (W_ELASTIC.md).

2 mm W, neutron beam; YldNFwd = neutrons crossing the downstream face with
KE in [0.9 E, E + 0.5 MeV), 0.5 deg bins 0-60 deg (G4 YldNFwd_*.csv, FLUKA
USRYIELD unit 42). With hadron elastic off in the same code the window holds
only unscattered and inelastic (quasi-elastic) neutrons, so

    D(theta) = YldNFwd(elastic on) - YldNFwd(elastic off)

is that code's elastic angular distribution (single scattering: ~3% of the
beam scatters elastically in 2 mm). Theta < 1 deg holds the unscattered beam
and is left out of D; its on/off drop is the total elastic probability.

Arms: G4 thin_v114p (stock hElasticCHIPS above 19.5 MeV), _eldiff
(G4DiffuseElastic), _ellhep (G4HadronElastic), each minus thin_v114p_eloff;
FLUKA fluka_thin minus fluka_thin_eloff.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_wthin.py [campaign]
Writes results/<campaign>/analysis.txt and elastic_angular.png.
"""
import math
import re
import sys
from collections import defaultdict

import numpy as np

import analyze_wave2 as aw
from analyze_wave2 import pp

CAMPAIGN = sys.argv[1] if len(sys.argv) > 1 else "wthin"
ENERGIES = (50., 100., 200.)
G4_ARMS = {"CHIPS (paper)": "thin_v114p", "Diffuse": "thin_v114p_eldiff", "LHEP": "thin_v114p_ellhep"}
G4_OFF, FL_ON, FL_OFF = "thin_v114p_eloff", "fluka_thin", "fluka_thin_eloff"
TAG = re.compile(r"^(g4|fluka)_(.+)_W_(\d+)MeV_s\d\d$")
EDGES = np.linspace(0., 60., 121)
MID = 0.5 * (EDGES[:-1] + EDGES[1:])
FWD = MID > 1.0                      # leave out the unscattered beam
BANDS = [(1, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 45), (45, 60)]


def g4_counts(ex):
    f = aw.one(ex, "YldNFwd_*.csv")
    a = np.loadtxt(f, delimiter=",", comments="#")
    assert np.allclose(a[:, 0], EDGES[:-1]) and np.allclose(a[:, 1], EDGES[1:])
    return [a[:, 2]]


def fluka_counts(ex, E):
    """Counts per primary per bin, one array per cycle."""
    rundir = next(p for p in ex.iterdir() if p.is_dir())
    tag = rundir.name
    dE = (E + 0.5 - 0.9 * E) / 1000.          # GeV, the USRYIELD 2nd-variable window
    out = []
    for fort in sorted(rundir.glob(f"{tag}[0-9][0-9][0-9]_fort.42")):
        c = fort.name[len(tag):len(tag) + 3]
        base = f"percycle_{c}_42"
        tab = rundir / f"{base}_tab.lis"
        if not tab.exists():
            pp.run_merge("usysuw", [fort.name], base, str(rundir))
        r = np.asarray(pp.parse_tab_lis_1d(str(tab)))
        lo, hi = r[:, 0], r[:, 1]
        scale = 180. / math.pi if hi.max() < 2. else 1.       # radians or degrees
        assert np.allclose(lo * scale, EDGES[:-1], atol=1e-3), (lo[:3], hi[:3])
        # USRYIELD angle yields are per steradian whatever the input unit
        # (manual, USRYIELD Note 6): d2N/dOmega/dE * dOmega * dE
        dOmega = 2 * math.pi * (np.cos(np.radians(lo * scale)) - np.cos(np.radians(hi * scale)))
        out.append(r[:, 2] * dOmega * dE)
    return out


def load():
    S = defaultdict(list)
    for jobdir in sorted((aw.RESULTS / CAMPAIGN).glob("*_s[0-9][0-9]")):
        m = TAG.match(jobdir.name)
        if not m:
            continue
        code, cfg, E = m.group(1), m.group(2), float(m.group(3))
        ex = aw.extract(jobdir)
        if ex is None:                                          # not back yet / site failure
            print("skip", jobdir.name)
            continue
        S[(cfg, E)] += g4_counts(ex) if code == "g4" else fluka_counts(ex, E)
    return S


def mean_err(samples):
    a = np.asarray(samples)
    return a.mean(0), a.std(0, ddof=1) / math.sqrt(len(a)) if len(a) > 1 else np.zeros(a.shape[1:])


def diff(S, on, off, E):
    (m1, e1), (m0, e0) = mean_err(S[(on, E)]), mean_err(S[(off, E)])
    return m1 - m0, np.hypot(e1, e0), (m0[0] - m1[0], math.hypot(e1[0], e0[0]))


def moments(d, e):
    """Elastic yield (theta > 1 deg) and its mean (1 - cos theta), with errors
    from linear propagation (bins independent)."""
    w = 1. - np.cos(np.radians(MID))
    n, ne = d[FWD].sum(), math.sqrt((e[FWD] ** 2).sum())
    t = (w * d)[FWD].sum()
    mu = t / n
    # d mu / d d_i = (w_i - mu) / n
    mue = math.sqrt((((w - mu) / n * e) ** 2)[FWD].sum())
    return n, ne, mu, mue


def main():
    S = load()
    lines = []
    P = lambda s="": (print(s), lines.append(s))
    P(f"R4 thin-W elastic angular test ({CAMPAIGN}): 2 mm W, neutrons exiting with KE in [0.9E, E+0.5 MeV)")
    P("D(theta) = elastic on - off in the same code; per primary; theta > 1 deg unless stated")
    P("<1-cos> = mean (1 - cos theta) of D: the transport-cross-section weight that sets how")
    P("strongly elastic scattering steers neutrons out of the beam (thick-slab depth ramp).")
    P()
    curves = {}
    for E in ENERGIES:
        if not S[(FL_ON, E)] or not S[(FL_OFF, E)] or not S[(G4_OFF, E)]:
            P(f"== W {E:.0f} MeV: incomplete (FLUKA on {len(S[(FL_ON, E)])}, off {len(S[(FL_OFF, E)])}, G4 off {len(S[(G4_OFF, E)])})")
            continue
        P(f"== W {E:.0f} MeV  (samples: FLUKA {len(S[(FL_ON, E)])}+{len(S[(FL_OFF, E)])} cycles, G4 off {len(S[(G4_OFF, E)])} seeds)")
        fd, fe, (fb, fbe) = diff(S, FL_ON, FL_OFF, E)
        fn, fne, fmu, fmue = moments(fd, fe)
        curves[("FLUKA", E)] = (fd, fe)
        P(f"  FLUKA          : elastic yield {fn:.4e} ± {fne:.1e}  <1-cos> {fmu:.5f} ± {fmue:.5f}  "
          f"beam loss to elastic (0-0.5 deg) {fb:.4e} ± {fbe:.1e}")
        for name, cfg in G4_ARMS.items():
            if not S[(cfg, E)]:
                P(f"  G4 {name:12s}: no samples")
                continue
            gd, ge, (gb, gbe) = diff(S, cfg, G4_OFF, E)
            gn, gne, gmu, gmue = moments(gd, ge)
            curves[(name, E)] = (gd, ge)
            P(f"  G4 {name:12s}: elastic yield {gn:.4e} ± {gne:.1e}  <1-cos> {gmu:.5f} ± {gmue:.5f}  "
              f"beam loss {gb:.4e} ± {gbe:.1e}")
            P(f"      / FLUKA    : yield {gn / fn:.3f} ± {gn / fn * math.hypot(gne / gn, fne / fn):.3f}  "
              f"<1-cos> {gmu / fmu:.3f} ± {gmu / fmu * math.hypot(gmue / gmu, fmue / fmu):.3f}  "
              f"transport weight (yield x <1-cos>) {gn * gmu / (fn * fmu):.3f}  beam loss {gb / fb:.3f}")
            row = []
            for a, b in BANDS:
                k = (MID > a) & (MID < b)
                g, f = gd[k].sum(), fd[k].sum()
                er = abs(g / f) * math.hypot(math.sqrt((ge[k] ** 2).sum()) / abs(g) if g else 0,
                                             math.sqrt((fe[k] ** 2).sum()) / abs(f) if f else 0)
                row.append(f"{a}-{b}° {g / f:.3f}±{er:.3f} (FLUKA share {f / fn:.3f})")
            P("      bands G4/FLUKA: " + "; ".join(row))
        P()
    out = aw.RESULTS / CAMPAIGN
    (out / "analysis.txt").write_text("\n".join(lines) + "\n")
    print("wrote", out / "analysis.txt")
    plot(curves, out / "elastic_angular.png")


def plot(curves, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    Es = sorted({E for _, E in curves})
    if not Es:
        return
    style = {"FLUKA": ("black", "-"), "CHIPS (paper)": ("tab:blue", "-"),
             "Diffuse": ("tab:orange", "--"), "LHEP": ("tab:green", ":")}
    fig, axes = plt.subplots(1, len(Es), figsize=(5 * len(Es), 4), squeeze=False)
    for ax, E in zip(axes[0], Es):
        for name, (c, ls) in style.items():
            if (name, E) not in curves:
                continue
            d, e = curves[(name, E)]
            sa = 2 * math.pi * (np.cos(np.radians(EDGES[:-1])) - np.cos(np.radians(EDGES[1:])))
            y = np.where(FWD & (d > 0), d / sa, np.nan)
            ax.step(MID, y, where="mid", color=c, ls=ls, label=name if name == "FLUKA" else f"G4 {name}")
        ax.set_yscale("log")
        ax.set_ylim(1e-6, None)
        ax.set_xlabel("polar angle (deg)")
        ax.set_ylabel("elastic neutrons / primary / sr")
        ax.set_title(f"2 mm W, {E:.0f} MeV n: elastic (on − off)")
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    print("wrote", path)


if __name__ == "__main__":
    sys.exit(main())
