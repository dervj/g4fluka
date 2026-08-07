#!/usr/bin/env python3
"""
analyze_interface_hypothesis.py
────────────────────────────────
FLUKA.CERN-interface hypothesis test: does swapping PEANUT in for
Bertini/FTFP on neutronInelastic (+ protonInelastic) shrink the G4/FLUKA
USRBDX ratio at the SLAB->DSTRM boundary? Originally scoped to BdxPhot
(photons), where the answer is yes -- see the "Hadronic"-creator-process
share of the scored photon flux from procdiag's PhotOrigin_*.csv breakdown.
Extended here to BdxNeut/BdxProt/BdxCHad (neutrons/protons/charged
hadrons) for the same three energies, same plot/summary style.

For each of {BdxPhot, BdxNeut, BdxProt, BdxCHad} x {50, 200, 500} MeV, reads
three curves (BPE 10.5 cm):
  G4-native      procdiag/BPE105/<pname>_FlukaBPE_10.5cm_<E>MeV.csv
                 (stock FTFP_BERT_HP -- Bertini/FTFP hadron inelastic)
  G4-interface   interfacediag/BPE105/<pname>_FlukaBPE_10.5cm_<E>MeV.csv
                 (PhysicsListFluka -- FLUKA.CERN/PEANUT neutron/protonInelastic,
                 E >= 20 MeV; native G4 HP below 20 MeV, everything else
                 identical to stock FTFP_BERT_HP)
  FLUKA          imports/<pname>_FLUKA_BPE_10p5cm_<E>MeV_proThOff_tab.lis
                 (standalone FLUKA reference; "_proThOff" is the canonical
                 variant used throughout this project)

All three share the exact same 100 log-spaced energy bins (1e-4 - 0.5 GeV
for Phot/Prot/CHad, 1e-9 - 0.5 GeV for Neut), so no rebinning is needed --
rows are compared index-for-index.

*** BdxCHad definition mismatch (found while adding this particle) ***
FLUKA's BdxCHad detector scores the generalized particle HAD-CHAR (see
fluka_reference/reference/*.inp: "USRBDX 99 HAD-CHAR ... BdxCHad"), which
by FLUKA convention INCLUDES protons. G4's SteppingAction.cc BdxCHad is
explicitly pi+/-, K+/-, etc. only -- protons are scored separately into
BdxProt (see SteppingAction.hh/.cc comments). So a raw G4-BdxCHad /
FLUKA-BdxCHad ratio is not apples-to-apples below the charged-pion
production threshold (~290 MeV lab KE): at 50/200 MeV G4's BdxCHad is
(near-)zero while FLUKA's is not, purely from this definition gap, not
physics. Confirmed directly: FLUKA's 50 MeV BdxCHad and BdxProt integrals
are numerically identical (3.4124908352e-07, to all quoted digits) --
i.e. FLUKA's "HAD-CHAR" at 50 MeV is *entirely* protons, no pions.
This script reports the raw ratio AND a "+proton" corrected ratio
(G4 BdxCHad + G4 BdxProt, vs. FLUKA BdxCHad) side by side for BdxCHad so
neither number is presented without the context needed to read it.

Also extended to the two USRBIN Z-profiles, Edep_Zproj (energy deposition)
and NeutFlux_Zproj (neutron track-length flux), same three curves and
energies. These use plot_usrbin's own conventions (FLUKA EdepSlab density
-> per-bin total via *(zhi-zlo); G4 NeutFlux density -> FLUKA's
area-integrated convention via *NEUT_VOXEL_AREA_CM2) and, matching
plot_usrbin's existing style, have NO error bars/shaded bands (USRBIN
tab.lis exports don't carry a per-bin error column the way USRBDX ones do,
and there's no simple analytic reconstruction the way there is for
Poisson USRBDX counts) -- just stairs + dot-only ratio panels.

Outputs (under interfacediag/BPE105/ and interfacediag/plots/):
  <Label>Spectrum_flukaInterface_BPE105_<E>MeV.csv  -- 3-curve per-bin spectra
  <Label>Spectrum_flukaInterface_BPE105_<E>MeV.png  -- spectrum + ratio plot,
      styled to match plots_full/*/<pname>_*_comparison.png (Poisson/FLUKA
      error bars on the spectra, shaded combined-stat-error band + dot
      markers -- not a connecting line -- on the ratio panel).
  <Edep_Zproj|NeutFlux_Zproj>_flukaInterface_BPE105_<E>MeV.csv/.png
      -- same 3-curve treatment for the USRBIN Z-profiles (no error bars,
      matching plot_usrbin's existing style -- see above).
  interface_hypothesis_summary.csv -- one row per (particle, energy) plus
      one row per (USRBIN quantity, energy)

Plot styling reuses plot_comparison.py's own helpers (g4_bdx_stat_error,
load_fluka_lis_with_err, make_ratio_figure, autoscale_ratio_axis) rather
than reimplementing them, so this stays visually and numerically consistent
with the rest of the project's USRBDX plots as those helpers evolve.
"""
import csv
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
sys.path.insert(0, G4FLUKA_DIR)
import plot_comparison as pc  # noqa: E402  (needs sys.path set first)

PROCDIAG_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "BPE105")
INTERFACEDIAG_DIR = os.path.join(HERE, "BPE105")
IMPORTS_DIR = os.path.join(G4FLUKA_DIR, "imports")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

ENERGIES_MEV = [50, 200, 500]
PARTICLES = ["BdxPhot", "BdxNeut", "BdxProt", "BdxCHad"]

# Short label used in this project's other per-particle filenames
# (BdxNeut_*.csv, YldNeut_*.csv, ...) -- reused for our own output names.
SHORT_LABEL = {"BdxPhot": "Phot", "BdxNeut": "Neut", "BdxProt": "Prot", "BdxCHad": "CHad"}

# Both procdiag_BPE.mac and interfacediag_BPE.mac run 500k events per energy
# -- needed to reconstruct Poisson counts from the normalized CSV values
# (see plot_comparison.py::g4_bdx_stat_error).
N_PRIMARIES = 500000

# Interface curve gets one fixed color across every particle plot; native
# reuses each particle's own standing color from PARTICLE_LABELS (matching
# plots_full/*/<pname>_*_comparison.png) and FLUKA stays black-dashed.
# tab:purple is unused by Phot/Neut/Prot/CHad in PARTICLE_LABELS (only
# BdxElec has it), so it can't collide with any native curve drawn here.
INTERFACE_COLOR = "tab:purple"

# "Already-known" G4-native/FLUKA BdxPhot ratio, from plots_full/summary_metrics.csv
# (canonical condor-scan G4 run vs. imports/BdxPhot_FLUKA_BPE_10p5cm_<E>MeV_proThOff_tab.lis).
# Only cross-checked for BdxPhot; not extended to the other particles here
# (BdxCHad's "official" number in that file is the same uncorrected
# HAD-CHAR-vs-pi/K-only mismatch described above, so it isn't a useful
# cross-check without the same correction applied).
OFFICIAL_NATIVE_RATIO = {50: 2.773638543449159, 200: 3.925397660722057, 500: 3.1202883990505668}

# Hadronic-creator-process share of weighted photon flux at the SLAB->DSTRM
# boundary, from procdiag/BPE105/PhotOrigin_FlukaBPE_10.5cm_<E>MeV.csv
# (fraction_of_weightedFlux, "Hadronic" row). BdxPhot only -- the
# creator-process breakdown was never built for the other particles.
HADRONIC_SHARE_PCT = {50: 94.70695, 200: 88.54769, 500: 74.26035}

load_csv = pc.load_csv


def integral(elo, ehi, val):
    return float(np.sum(val * (ehi - elo)))


def safe_ratio(num, den):
    return num / den if den else float("nan")


def load_triplet(pname, E):
    """Load (elo, ehi, val, err) for native/interface/FLUKA, all on the
    same bin grid. err is the Poisson (G4) or FLUKA-reported (%) absolute
    error per bin."""
    native_path = os.path.join(PROCDIAG_DIR, f"{pname}_FlukaBPE_10.5cm_{E}MeV.csv")
    interface_path = os.path.join(INTERFACEDIAG_DIR, f"{pname}_FlukaBPE_10.5cm_{E}MeV.csv")
    fluka_path = os.path.join(IMPORTS_DIR, f"{pname}_FLUKA_BPE_10p5cm_{E}MeV_proThOff_tab.lis")

    elo_n, ehi_n, val_n = load_csv(native_path)
    elo_i, ehi_i, val_i = load_csv(interface_path)
    elo_f, ehi_f, val_f, fl_err_pct = pc.load_fluka_lis_with_err(fluka_path)

    # FLUKA's tab.lis rounds bin edges to 4 sig figs (e.g. "1.089E-04" vs
    # G4's 1.088904e-04) -- same log bins, just coarser text formatting, so
    # a loose relative tolerance is enough here.
    assert np.allclose(elo_n, elo_i, rtol=1e-9) and np.allclose(elo_n, elo_f, rtol=2e-3), \
        f"{pname} {E} MeV: bin edges do not match across the three inputs"

    err_n = pc.g4_bdx_stat_error(elo_n, ehi_n, val_n, N_PRIMARIES)
    err_i = pc.g4_bdx_stat_error(elo_i, ehi_i, val_i, N_PRIMARIES)
    err_f = val_f * fl_err_pct / 100.
    return (elo_n, ehi_n, val_n, err_n), (val_i, err_i), (val_f, err_f, fl_err_pct)


def make_plot(pname, E, native, interface, fluka, out_png,
              extra_native=None, extra_interface=None, extra_label=""):
    """3-curve spectrum + ratio-panel plot, styled to match
    plots_full/*/<pname>_*_comparison.png. If extra_native/extra_interface
    are given (BdxCHad's proton correction), an extra pair of "+proton"
    ratio traces is overlaid in the ratio panel using open markers."""
    label, native_color = pc.PARTICLE_LABELS[pname]
    elo, ehi, val_n, err_n = native
    val_i, err_i = interface
    val_f, err_f, fl_err_pct = fluka
    emid = np.sqrt(elo * ehi)

    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_n = val_n / val_f
        ratio_i = val_i / val_f
        fl_rel_err = fl_err_pct / 100.
        combined_rel_err_n = np.sqrt((err_n / val_n) ** 2 + fl_rel_err ** 2)
        combined_rel_err_i = np.sqrt((err_i / val_i) ** 2 + fl_rel_err ** 2)
    ratio_err_n = ratio_n * combined_rel_err_n
    ratio_err_i = ratio_i * combined_rel_err_i

    fig, ax, axr = pc.make_ratio_figure()
    pc.plot_spectrum(ax, elo, ehi, val_n, "G4-native (Bertini/FTFP)", native_color, "-")
    pc.plot_spectrum(ax, elo, ehi, val_i, "G4+FLUKA-interface (PEANUT)", INTERFACE_COLOR, "-")
    pc.plot_spectrum(ax, elo, ehi, val_f, "FLUKA (standalone, proThOff)", "black", "--")
    ax.errorbar(emid, val_n, yerr=err_n, fmt="none",
                ecolor=native_color, elinewidth=1, capsize=1.5, alpha=0.6)
    ax.errorbar(emid, val_i, yerr=err_i, fmt="none",
                ecolor=INTERFACE_COLOR, elinewidth=1, capsize=1.5, alpha=0.6)
    ax.errorbar(emid, val_f, yerr=err_f, fmt="none",
                ecolor="black", elinewidth=1, capsize=1.5, alpha=0.6)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(bottom=1e-12)
    ax.set_ylabel(r"$d\Phi/dE$ [cm$^{-2}$ GeV$^{-1}$ primary$^{-1}$]")
    ax.set_title(f"{label} spectrum – SLAB→DSTRM boundary\nBPE 10.5cm, {E} MeV beam")
    ax.legend()
    if extra_label:
        # Explanatory footnote for the +proton-corrected markers (see ratio
        # panel legend) -- kept out of the title, which overflows a 7"-wide
        # figure once this text is appended.
        fig.text(0.5, 0.995, extra_label, ha="center", va="top", fontsize=8, style="italic")

    with np.errstate(invalid="ignore"):
        axr.fill_between(emid, ratio_n - ratio_err_n, ratio_n + ratio_err_n,
                          color=native_color, alpha=0.25, linewidth=0,
                          label="native combined stat. error")
    axr.scatter(emid, ratio_n, color=native_color, marker=".", s=10, zorder=3,
                label="native/FLUKA")
    with np.errstate(invalid="ignore"):
        axr.fill_between(emid, ratio_i - ratio_err_i, ratio_i + ratio_err_i,
                          color=INTERFACE_COLOR, alpha=0.25, linewidth=0,
                          label="interface combined stat. error")
    axr.scatter(emid, ratio_i, color=INTERFACE_COLOR, marker=".", s=10, zorder=3,
                label="interface/FLUKA")

    ratios_for_scale = [ratio_n, ratio_i]
    if extra_native is not None:
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio_n2 = extra_native / val_f
            ratio_i2 = extra_interface / val_f
        axr.scatter(emid, ratio_n2, facecolors="none", edgecolors=native_color,
                    marker="o", s=14, zorder=2, linewidths=0.7,
                    label="(native+proton)/FLUKA")
        axr.scatter(emid, ratio_i2, facecolors="none", edgecolors=INTERFACE_COLOR,
                    marker="o", s=14, zorder=2, linewidths=0.7,
                    label="(interface+proton)/FLUKA")
        ratios_for_scale += [ratio_n2, ratio_i2]

    axr.axhline(1.0, color="black", linewidth=0.8, linestyle=":")
    pc.autoscale_ratio_axis(axr, np.concatenate(ratios_for_scale))
    axr.set_ylabel("G4 / FLUKA")
    axr.set_xlabel(f"{label} energy [GeV]")
    axr.legend(fontsize=6.5, ncol=2)

    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)
    print(f"Saved {out_png}")


USRBIN_QUANTITIES = ["Edep_Zproj", "NeutFlux_Zproj"]


def load_usrbin_triplet(qname, E):
    """Load (zlo, zhi, val) for native/interface/FLUKA on the same z grid,
    with FLUKA's density -> G4's per-bin-total/area-integrated convention
    already applied (see plot_usrbin in plot_comparison.py, whose
    conventions this mirrors)."""
    native_path = os.path.join(PROCDIAG_DIR, f"{qname}_FlukaBPE_10.5cm_{E}MeV.csv")
    interface_path = os.path.join(INTERFACEDIAG_DIR, f"{qname}_FlukaBPE_10.5cm_{E}MeV.csv")
    fluka_prefix = pc.FLUKA_USRBIN_PREFIX[qname]
    fluka_path = os.path.join(IMPORTS_DIR, f"{fluka_prefix}_FLUKA_BPE_10p5cm_{E}MeV_proThOff_Zprof.lis")

    zlo_n, zhi_n, val_n = load_csv(native_path)
    zlo_i, zhi_i, val_i = load_csv(interface_path)
    zlo_f, zhi_f, val_f = pc.load_fluka_lis(fluka_path)

    assert np.allclose(zlo_n, zlo_i, rtol=1e-9) and np.allclose(zlo_n, zlo_f, rtol=1e-6), \
        f"{qname} {E} MeV: z bin edges do not match across the three inputs"

    if qname == "NeutFlux_Zproj":
        val_n = val_n * pc.NEUT_VOXEL_AREA_CM2
        val_i = val_i * pc.NEUT_VOXEL_AREA_CM2
        # FLUKA's NeutSlab Zprof is already area-integrated -- val_f as-is.
    elif qname == "Edep_Zproj":
        val_f = val_f * (zhi_f - zlo_f)  # density -> per-bin total

    return (zlo_n, zhi_n, val_n), val_i, val_f


def make_usrbin_plot(qname, E, zbins, val_i, val_f, out_png):
    """Stairs + dot-only ratio panel (no error bars/shading -- see module
    docstring), styled to match plot_usrbin's existing plots_full/*
    output, extended with the interface curve/ratio."""
    label, native_color, ylabel = pc.USRBIN_LABELS[qname]
    zlo, zhi, val_n = zbins
    zmid = 0.5 * (zlo + zhi)

    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_n = val_n / val_f
        ratio_i = val_i / val_f

    fig, ax, axr = pc.make_ratio_figure()
    edges = np.append(zlo, zhi[-1])
    ax.stairs(val_n, edges, label="G4-native (Bertini/FTFP)", color=native_color, linewidth=1.5)
    ax.stairs(val_i, edges, label="G4+FLUKA-interface (PEANUT)", color=INTERFACE_COLOR, linewidth=1.5)
    ax.stairs(val_f, edges, label="FLUKA (standalone, proThOff)", color="black",
              linestyle="--", linewidth=1.5)
    ax.set_yscale("log")
    ax.set_ylabel(ylabel)
    ax.set_title(f"{label} — Z profile\nBPE 10.5cm, {E} MeV beam")
    ax.legend()

    axr.scatter(zmid, ratio_n, color=native_color, marker=".", s=10, zorder=3,
                label="native/FLUKA")
    axr.scatter(zmid, ratio_i, color=INTERFACE_COLOR, marker=".", s=10, zorder=3,
                label="interface/FLUKA")
    axr.axhline(1.0, color="black", linewidth=0.8, linestyle=":")
    pc.autoscale_ratio_axis(axr, np.concatenate([ratio_n, ratio_i]))
    axr.set_ylabel("G4 / FLUKA")
    axr.set_xlabel("z [cm]  (slab entrance = 0)")
    axr.legend(fontsize=7)

    fig.tight_layout()
    fig.savefig(out_png)
    plt.close(fig)
    print(f"Saved {out_png}")


def write_usrbin_csv(qname, E, zbins, val_i, val_f):
    zlo, zhi, val_n = zbins
    out_csv = os.path.join(
        INTERFACEDIAG_DIR, f"{qname}_flukaInterface_BPE105_{E}MeV.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["z_lo_cm", "z_hi_cm",
                    "G4native_value_per_primary", "G4interface_value_per_primary",
                    "FLUKA_value_per_primary"])
        for row in zip(zlo, zhi, val_n, val_i, val_f):
            w.writerow([f"{x:.6e}" for x in row])
    print(f"Saved {out_csv}")


def write_spectrum_csv(pname, E, native, interface, fluka):
    elo, ehi, val_n, _ = native
    val_i, _ = interface
    val_f, _, _ = fluka
    out_csv = os.path.join(
        INTERFACEDIAG_DIR, f"{SHORT_LABEL[pname]}Spectrum_flukaInterface_BPE105_{E}MeV.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Elow_GeV", "Ehigh_GeV",
                    "G4native_dPhi_dE_per_primary_per_cm2_per_GeV",
                    "G4interface_dPhi_dE_per_primary_per_cm2_per_GeV",
                    "FLUKA_dPhi_dE_per_primary_per_cm2_per_GeV"])
        for row in zip(elo, ehi, val_n, val_i, val_f):
            w.writerow([f"{x:.6e}" for x in row])
    print(f"Saved {out_csv}")
    return out_csv


def main():
    summary_rows = []

    for E in ENERGIES_MEV:
        loaded = {p: load_triplet(p, E) for p in PARTICLES}

        for pname in PARTICLES:
            native, interface, fluka = loaded[pname]
            elo, ehi, val_n, err_n = native
            val_i, err_i = interface
            val_f, err_f, fl_err_pct = fluka

            write_spectrum_csv(pname, E, native, interface, fluka)

            int_native = integral(elo, ehi, val_n)
            int_interface = integral(elo, ehi, val_i)
            int_fluka = integral(elo, ehi, val_f)
            ratio_native = safe_ratio(int_native, int_fluka)
            ratio_interface = safe_ratio(int_interface, int_fluka)
            delta = ratio_interface - ratio_native if np.isfinite(ratio_native) else float("nan")
            delta_pct = 100.0 * delta / ratio_native if ratio_native else float("nan")

            row = {
                "particle": pname,
                "energy_MeV": E,
                "hadronic_origin_share_pct": HADRONIC_SHARE_PCT.get(E) if pname == "BdxPhot" else "",
                "official_native_over_FLUKA_ratio": OFFICIAL_NATIVE_RATIO.get(E) if pname == "BdxPhot" else "",
                "BdxIntegral_G4native": int_native,
                "BdxIntegral_G4interface": int_interface,
                "BdxIntegral_FLUKA_proThOff": int_fluka,
                "G4native_over_FLUKA_ratio": ratio_native,
                "G4interface_over_FLUKA_ratio": ratio_interface,
                "delta": delta,
                "delta_pct": delta_pct,
                "note": "",
            }

            extra_native = extra_interface = None
            extra_label = ""
            if pname == "BdxCHad":
                # HAD-CHAR (FLUKA) includes protons; G4's BdxCHad doesn't
                # (see module docstring) -- add the proton-corrected ratio
                # as extra columns alongside the raw (uncorrected) one.
                prot_native, prot_interface, _ = loaded["BdxProt"]
                _, _, prot_val_n, _ = prot_native
                prot_val_i, _ = prot_interface
                extra_native = val_n + prot_val_n
                extra_interface = val_i + prot_val_i
                int_native_corr = integral(elo, ehi, extra_native)
                int_interface_corr = integral(elo, ehi, extra_interface)
                ratio_native_corr = safe_ratio(int_native_corr, int_fluka)
                ratio_interface_corr = safe_ratio(int_interface_corr, int_fluka)
                row["note"] = ("FLUKA HAD-CHAR includes protons, G4 BdxCHad doesn't; "
                                "see corrected_* columns")
                row["BdxIntegral_G4native_plus_proton"] = int_native_corr
                row["BdxIntegral_G4interface_plus_proton"] = int_interface_corr
                row["corrected_G4native_over_FLUKA_ratio"] = ratio_native_corr
                row["corrected_G4interface_over_FLUKA_ratio"] = ratio_interface_corr
                extra_label = "Filled = raw BdxCHad (FLUKA HAD-CHAR includes protons, G4's doesn't). Open = +proton corrected."

            summary_rows.append(row)

            out_png = os.path.join(
                PLOTS_DIR, f"{SHORT_LABEL[pname]}Spectrum_flukaInterface_BPE105_{E}MeV.png")
            make_plot(pname, E, native, interface, fluka, out_png,
                      extra_native=extra_native, extra_interface=extra_interface,
                      extra_label=extra_label)

        for qname in USRBIN_QUANTITIES:
            zbins, val_i, val_f = load_usrbin_triplet(qname, E)
            zlo, zhi, val_n = zbins

            write_usrbin_csv(qname, E, zbins, val_i, val_f)
            out_png = os.path.join(PLOTS_DIR, f"{qname}_flukaInterface_BPE105_{E}MeV.png")
            make_usrbin_plot(qname, E, zbins, val_i, val_f, out_png)

            # Edep: total (sum of per-bin totals); NeutFlux: mean of the
            # (area-integrated) per-bin density -- matching
            # plot_comparison.py::compute_summary_metrics' own convention.
            if qname == "Edep_Zproj":
                metric, val_native_m, val_interface_m, val_fluka_m = (
                    "total_GeV_per_primary", float(np.sum(val_n)), float(np.sum(val_i)), float(np.sum(val_f)))
            else:
                metric, val_native_m, val_interface_m, val_fluka_m = (
                    "mean_per_primary", float(np.mean(val_n)), float(np.mean(val_i)), float(np.mean(val_f)))

            ratio_native = safe_ratio(val_native_m, val_fluka_m)
            ratio_interface = safe_ratio(val_interface_m, val_fluka_m)
            delta = ratio_interface - ratio_native if np.isfinite(ratio_native) else float("nan")
            delta_pct = 100.0 * delta / ratio_native if ratio_native else float("nan")

            summary_rows.append({
                "particle": qname,
                "energy_MeV": E,
                "hadronic_origin_share_pct": "",
                "official_native_over_FLUKA_ratio": "",
                "USRBIN_metric_type": metric,
                "USRBIN_G4native_value": val_native_m,
                "USRBIN_G4interface_value": val_interface_m,
                "USRBIN_FLUKA_value": val_fluka_m,
                "G4native_over_FLUKA_ratio": ratio_native,
                "G4interface_over_FLUKA_ratio": ratio_interface,
                "delta": delta,
                "delta_pct": delta_pct,
                "note": "",
            })

    # Union of fieldnames across all rows (BdxCHad/USRBIN rows have extra columns).
    fieldnames = []
    for r in summary_rows:
        for k in r:
            if k not in fieldnames:
                fieldnames.append(k)
    summary_path = os.path.join(INTERFACEDIAG_DIR, "interface_hypothesis_summary.csv")
    with open(summary_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, restval="")
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"Saved {summary_path}")

    print("\n=== Summary (raw ratios; BdxCHad see corrected_* columns in the CSV) ===")
    print(f"{'particle':>9}  {'E [MeV]':>7}  {'native':>10}  {'interface':>10}  "
          f"{'delta':>9}  {'delta%':>8}")
    for r in summary_rows:
        print(f"{r['particle']:>9}  {r['energy_MeV']:>7}  "
              f"{r['G4native_over_FLUKA_ratio']:>10.4f}  "
              f"{r['G4interface_over_FLUKA_ratio']:>10.4f}  "
              f"{r['delta']:>9.4f}  {r['delta_pct']:>7.2f}%")


if __name__ == "__main__":
    main()
