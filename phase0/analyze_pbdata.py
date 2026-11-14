#!/usr/bin/env python3
"""
analyze_pbdata.py -- R4 follow-up (W_ELASTIC.md section 5): Geant4 and FLUKA
elastic angular distributions on 208Pb at 96 MeV against measured data,
EXFOR 22987004 (Ohrn et al., PRC 77, 024605 (2008); data/exfor_22987004_pb208_96MeV.txt).

Simulation: campaign pbthin, 2 mm pure 208Pb, YldNFwd tally (exiting neutrons
with KE in [0.9E, E+0.5 MeV), 0.5 deg bins); elastic = on - off in the same
code (analyze_wthin.py). Converted to dsigma/dOmega(c.m.) in mb/sr with

    dsigma/dOmega_lab = D / (n t * A(theta) * dOmega),  n t = 6.596e-3 /b,
    A(theta) = exp(-n t sigma_tot (1 + 1/cos theta) / 2), sigma_tot = 4.654 b
    (measured total, Klug 2003): mean attenuation of beam in + scattered out,

then lab -> c.m. (non-relativistic two-body, m_n/M = 0.00485; a ~1% effect).
The data are not unfolded for the ~1 deg angular resolution, so the
simulation is folded with a Gaussian of 1 deg FWHM before comparison.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_pbdata.py [campaign]
Writes results/<campaign>/data_comparison.txt and pb208_96MeV_vs_data.png.
"""
import math
import sys

import numpy as np

import analyze_wave2 as aw
import analyze_wthin as wt

CAMPAIGN = sys.argv[1] if len(sys.argv) > 1 else "pbthin"
E = 96.
NT_PER_B = 11.39 * 6.02214076e23 / 207.9766521 * 0.2 * 1e-24      # atoms / barn
SIGTOT_B = 4.654
GAMMA = 1.00866491595 / 207.9766521
ARMS = {"FLUKA": ("fluka_thin", "fluka_thin_eloff"),
        "G4 CHIPS (paper)": ("thin_v114p", "thin_v114p_eloff"),
        "G4 Diffuse": ("thin_v114p_eldiff", "thin_v114p_eloff"),
        "G4 LHEP": ("thin_v114p_ellhep", "thin_v114p_eloff")}
DATA = aw.HERE / "data" / "exfor_22987004_pb208_96MeV.txt"


def load(campaign):
    wt.CAMPAIGN = campaign
    wt.TAG = __import__("re").compile(r"^(g4|fluka)_(.+)_Pb208_(\d+)MeV_s\d\d$")
    return wt.load()


def lab_to_cm(theta_lab_deg, xs_lab):
    t = np.radians(theta_lab_deg)
    # invert tan(t_lab) = sin(t_cm) / (cos(t_cm) + g)
    tcm = t + np.arcsin(GAMMA * np.sin(t))
    jac = (1 + GAMMA ** 2 + 2 * GAMMA * np.cos(tcm)) ** 1.5 / np.abs(1 + GAMMA * np.cos(tcm))
    return np.degrees(tcm), xs_lab * jac          # dsigma/dOmega_cm = dsigma/dOmega_lab * dOmega_lab/dOmega_cm


def fold(theta, y, fwhm=1.0):
    s = fwhm / 2.3548
    out = np.empty_like(y)
    for i, t0 in enumerate(theta):
        w = np.exp(-0.5 * ((theta - t0) / s) ** 2) * np.sin(np.radians(theta))
        out[i] = (w * y).sum() / w.sum()
    return out


def xs_curve(S, on, off):
    d, e, _ = wt.diff(S, on, off, E)
    lo, hi = np.radians(wt.EDGES[:-1]), np.radians(wt.EDGES[1:])
    dom = 2 * math.pi * (np.cos(lo) - np.cos(hi))
    att = np.exp(-NT_PER_B * SIGTOT_B * (1 + 1 / np.cos(np.radians(wt.MID))) / 2)
    xs = d / (NT_PER_B * att * dom) * 1e3          # mb/sr (lab)
    xe = e / (NT_PER_B * att * dom) * 1e3
    tcm, xs_cm = lab_to_cm(wt.MID, xs)
    _, xe_cm = lab_to_cm(wt.MID, xe)
    return tcm, xs_cm, xe_cm


def data():
    a = np.loadtxt(DATA, comments="#")
    th, y, et, e1 = a[:, 0], a[:, 1], a[:, 2], a[:, 4]
    return th, y, et, e1


def trapz_weight(th, y, weight):
    t = np.radians(th)
    f = y * 2 * math.pi * np.sin(t) * weight(t)
    return float(np.sum(0.5 * (f[1:] + f[:-1]) * np.diff(t)))


def main():
    S = load(CAMPAIGN)
    th, y, et, e1 = data()
    keep = th <= 60.                      # simulation is scored to 60 deg lab
    th, y, et, e1 = th[keep], y[keep], et[keep], e1[keep]
    etot = np.hypot(et, e1)
    lines = []
    P = lambda s="": (print(s), lines.append(s))
    P(f"208Pb(n,el) at 96 MeV: simulation ({CAMPAIGN}, 2 mm 208Pb, on - off) vs EXFOR 22987004")
    P(f"n t = {NT_PER_B:.4e} /b; attenuation with sigma_tot {SIGTOT_B} b; MC folded with 1 deg FWHM; c.m. angles")
    P("data error = ERR-T (+) ERR-1 (angle uncertainty); data not corrected for the 3% normalisation")
    P()
    ref = {}
    for wname, w in (("sigma", lambda t: 1.0), ("(1-cos)", lambda t: 1 - np.cos(t))):
        ref[wname] = trapz_weight(th, y, w)
    P("comparison range: data points 9.8-59.3 deg c.m. (simulation scored to 60 deg lab); 63-71 deg points dropped")
    P(f"data, 9.8-59.3 deg (trapezoid over the points): sigma {ref['sigma']:.1f} mb, "
      f"int (1-cos) dsigma {ref['(1-cos)']:.2f} mb;  29.5-59.3 deg: "
      f"{trapz_weight(th[th >= 29], y[th >= 29], lambda t: 1 - np.cos(t)):.2f} mb")
    P()
    curves = {}
    for name, (on, off) in ARMS.items():
        if not S[(on, E)] or not S[(off, E)]:
            P(f"{name}: no samples ({len(S[(on, E)])} on, {len(S[(off, E)])} off)")
            continue
        tcm, xs, xe = xs_curve(S, on, off)
        _, _, (bl, ble) = wt.diff(S, on, off, E)
        att0 = math.exp(-NT_PER_B * SIGTOT_B)
        sig_el = bl / (NT_PER_B * att0) * 1e3     # mb: beam loss to elastic (0-0.5 deg) / n t
        xf = fold(tcm, xs)
        curves[name] = (tcm, xs, xf)
        m = np.interp(th, tcm, xf)
        r = m / y
        ok = th > 20.
        chi = ((m - y) / etot) ** 2
        # same-range integrals from the simulation, evaluated on the data angles (like-for-like)
        sig = trapz_weight(th, m, lambda t: 1.0)
        tr = trapz_weight(th, m, lambda t: 1 - np.cos(t))
        tr30 = trapz_weight(th[th >= 29], m[th >= 29], lambda t: 1 - np.cos(t))
        P(f"{name}  ({len(S[(on, E)])} on / {len(S[(off, E)])} off samples)")
        P(f"  total elastic from beam loss {sig_el:.0f} ± {ble / (NT_PER_B * att0) * 1e3:.0f} mb")
        P(f"  9.8-59 deg sigma {sig:.1f} mb ({sig / ref['sigma']:.3f} of data); int (1-cos) dsigma "
          f"{tr:.2f} mb ({tr / ref['(1-cos)']:.3f} of data); 29.5-59 deg (1-cos) {tr30:.2f} mb")
        P(f"  chi2/n vs data: all {chi.sum() / len(th):.2f} (n={len(th)}), theta>20 {chi[ok].sum() / ok.sum():.2f}, "
          f"theta>30 {chi[th > 30].sum() / (th > 30).sum():.2f}")
        bands = [(9, 20), (20, 30), (30, 45), (45, 60)]
        row = []
        for a, b in bands:
            k = (th >= a) & (th < b)
            row.append(f"{a}-{b} deg MC/data {np.exp(np.mean(np.log(np.clip(r[k], 1e-6, None)))):.2f}")
        P("  geometric-mean MC/data at the data points: " + "; ".join(row))
        P()
    out = aw.RESULTS / CAMPAIGN
    (out / "data_comparison.txt").write_text("\n".join(lines) + "\n")
    print("wrote", out / "data_comparison.txt")
    plot(curves, (th, y, etot), out / "pb208_96MeV_vs_data.png")


def plot(curves, d, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    style = {"FLUKA": ("black", "-"), "G4 CHIPS (paper)": ("tab:blue", "-"),
             "G4 Diffuse": ("tab:orange", "--"), "G4 LHEP": ("tab:green", ":")}
    fig, ax = plt.subplots(figsize=(7, 5))
    for name, (t, xs, xf) in curves.items():
        c, ls = style[name]
        k = (t > 1) & (xf > 0)
        ax.plot(t[k], xf[k], color=c, ls=ls, label=f"{name} (folded 1° FWHM)")
    a = np.loadtxt(DATA, comments="#")
    th, y, e = a[:, 0], a[:, 1], np.hypot(a[:, 2], a[:, 4])
    ax.errorbar(th, y, yerr=e, fmt="o", color="tab:red", ms=4, label="data: Öhrn et al. 2008 (EXFOR 22987004)")
    ax.set_yscale("log")
    ax.set_ylim(0.1, 2e5)
    ax.set_xlim(0, 75)
    ax.set_xlabel("θ c.m. (deg)")
    ax.set_ylabel("dσ/dΩ (mb/sr)")
    ax.set_title("n + ²⁰⁸Pb elastic, 96 MeV")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    print("wrote", path)


if __name__ == "__main__":
    sys.exit(main())
