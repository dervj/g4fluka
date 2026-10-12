#!/usr/bin/env python3
"""
analyze_interface_hypothesis_W50.py
────────────────────────────────────
FLUKA.CERN-interface hypothesis test extended to the 50 cm Tungsten
geometry -- tungsten is the higher-hadronic-yield case, so this is where
the fused G4+PEANUT comparison should show its clearest and most
consequential effect. Same method as interfacediag/analyze_interface_hypothesis.py
(BPE 10.5cm), generalized to W50's file-naming convention and energy set.

For each of {BdxPhot, BdxNeut, BdxProt, BdxCHad} x {10, 50, 200, 500} MeV,
reads three curves (W 50cm):
  G4-native      procdiag/W50/<pname>_G4_W_50cm_<E>MeV.csv
                 (stock FTFP_BERT_HP -- Bertini/FTFP hadron inelastic)
  G4-interface   interfacediag/W50/<pname>_G4_W_50cm_<E>MeV.csv
                 (PhysicsListFluka -- FLUKA.CERN/PEANUT neutron/protonInelastic,
                 E >= 20 MeV; native G4 HP below 20 MeV, everything else
                 identical to stock FTFP_BERT_HP)
  FLUKA          imports/<pname>_FLUKA_W_50cm_<E>MeV_proThOff_tab.lis
                 (standalone FLUKA reference; pre-existing, no new FLUKA run
                 needed -- covers 0.1/1/10/50/200/500 MeV, of which 10/50/
                 200/500 are used here)

Also extended to the two USRBIN Z-profiles (Edep_Zproj, NeutFlux_Zproj),
and to the (a)/(b)/(c) photon-flux accounting done for BPE in
analyze_residual_accounting.py -- computed fresh from the W50 interface
run's own PhotOriginDetail/PhotNeutronKESplit output (no hardcoded
BPE-specific numbers reused).

Outputs (under interfacediag/W50/):
  <Label>Spectrum_flukaInterface_W50_<E>MeV.csv -- 3-curve per-bin spectra
  <Edep|NeutFlux>_Zproj_flukaInterface_W50_<E>MeV.csv -- USRBIN 3-curve profiles
  interface_hypothesis_summary_W50.csv -- one row per (particle, energy) plus
      one row per (USRBIN quantity, energy)
  photon_residual_accounting_W50.csv -- (a)/(b)/(c) accounting vs. residual,
      same method as BPE's photon_residual_accounting.csv
"""
import csv
import os
import re
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
sys.path.insert(0, G4FLUKA_DIR)
import plot_comparison as pc  # noqa: E402

PROCDIAG_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "W50")
INTERFACEDIAG_DIR = os.path.join(HERE, "W50")
IMPORTS_DIR = os.path.join(G4FLUKA_DIR, "imports")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)
INTERFACE_COLOR = "tab:purple"  # matches analyze_interface_hypothesis.py's BPE convention

# Optional CLI override for a PARTIAL run, e.g. `analyze_interface_hypothesis_W50.py
# 10,50` -- used while the native 200/500 MeV points are still mid-run (long
# tungsten cascade sims -- see procdiag_W50_resume200_500.mac). Output
# filenames get a "_partial" tag so they can never be mistaken for the full
# 4-energy result once that lands (which reruns this script with no args
# and overwrites the non-partial filenames).
ENERGIES_MEV = [10, 50, 200, 500]
PARTIAL = False
if len(sys.argv) > 1:
    ENERGIES_MEV = [int(e) for e in sys.argv[1].split(",")]
    PARTIAL = True
    print(f"*** PARTIAL RUN -- energies {ENERGIES_MEV} only (native 200/500 MeV "
          f"still in progress). Outputs tagged '_partial'; will be superseded "
          f"by a full rerun with no args once the native run finishes. ***\n")
PARTICLES = ["BdxPhot", "BdxNeut", "BdxProt", "BdxCHad"]
SHORT_LABEL = {"BdxPhot": "Phot", "BdxNeut": "Neut", "BdxProt": "Prot", "BdxCHad": "CHad"}
N_PRIMARIES = 500000

# Native 500 MeV was cut short at the last checkpoint (500000-event run
# repeatedly interrupted by session/terminal disconnects; accepted at the
# 350k-event checkpoint rather than continuing to chase the full sample --
# see interfacediag/W50_NOTES.md). The CSV *values* are already correctly
# normalized regardless (SteppingAction::Save() always divides by the
# run's actual event count, not a hardcoded target), so ratios/integrals
# are unaffected -- this override only fixes the Poisson error-bar
# reconstruction in g4_bdx_stat_error(), which otherwise assumes 500000
# and would understate this point's true statistical uncertainty. All
# other (native, interface) x energy combinations completed their full
# 500k-event sample.
NATIVE_N_OVERRIDE = {500: 350000}

# G4 tag for W50 runs is "G4_W_50cm_<E>MeV" (G4Material name "G4_W" + thickness);
# FLUKA import tag is "W_50cm_<E>MeV_proThOff" (independent labeling convention,
# same gap as BPE's "FlukaBPE" vs "BPE").
G4_TAG = "G4_W_50cm"
FLUKA_TAG = "W_50cm"

load_csv = pc.load_csv


def integral(elo, ehi, val):
    return float(np.sum(val * (ehi - elo)))


def safe_ratio(num, den):
    return num / den if den else float("nan")


def load_triplet(pname, E):
    native_path = os.path.join(PROCDIAG_DIR, f"{pname}_{G4_TAG}_{E}MeV.csv")
    interface_path = os.path.join(INTERFACEDIAG_DIR, f"{pname}_{G4_TAG}_{E}MeV.csv")
    fluka_path = os.path.join(IMPORTS_DIR, f"{pname}_FLUKA_{FLUKA_TAG}_{E}MeV_proThOff_tab.lis")

    elo_n, ehi_n, val_n = load_csv(native_path)
    elo_i, ehi_i, val_i = load_csv(interface_path)
    elo_f, ehi_f, val_f, fl_err_pct = pc.load_fluka_lis_with_err(fluka_path)

    assert np.allclose(elo_n, elo_i, rtol=1e-9) and np.allclose(elo_n, elo_f, rtol=2e-3), \
        f"{pname} {E} MeV: bin edges do not match across the three inputs"

    err_n = pc.g4_bdx_stat_error(elo_n, ehi_n, val_n, NATIVE_N_OVERRIDE.get(E, N_PRIMARIES))
    err_i = pc.g4_bdx_stat_error(elo_i, ehi_i, val_i, N_PRIMARIES)
    err_f = val_f * fl_err_pct / 100.
    return (elo_n, ehi_n, val_n, err_n), (val_i, err_i), (val_f, err_f, fl_err_pct)


def _tag(name):
    return name + "_partial" if PARTIAL else name


def write_spectrum_csv(pname, E, native, interface, fluka):
    elo, ehi, val_n, _ = native
    val_i, _ = interface
    val_f, _, _ = fluka
    out_csv = os.path.join(INTERFACEDIAG_DIR, _tag(f"{SHORT_LABEL[pname]}Spectrum_flukaInterface_W50_{E}MeV") + ".csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Elow_GeV", "Ehigh_GeV",
                    "G4native_dPhi_dE_per_primary_per_cm2_per_GeV",
                    "G4interface_dPhi_dE_per_primary_per_cm2_per_GeV",
                    "FLUKA_dPhi_dE_per_primary_per_cm2_per_GeV"])
        for row in zip(elo, ehi, val_n, val_i, val_f):
            w.writerow([f"{x:.6e}" for x in row])
    print(f"Saved {out_csv}")


def make_plot(pname, E, native, interface, fluka, out_png,
              extra_native=None, extra_interface=None, extra_label=""):
    """3-curve spectrum + ratio-panel plot, styled to match
    analyze_interface_hypothesis.py's BPE plots (same pc.* helpers)."""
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
    ax.set_title(f"{label} spectrum – SLAB→DSTRM boundary\nW 50cm, {E} MeV beam")
    ax.legend()
    if extra_label:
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


def make_usrbin_plot(qname, E, zbins, val_i, val_f, out_png):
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
    ax.set_title(f"{label} — Z profile\nW 50cm, {E} MeV beam")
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


USRBIN_QUANTITIES = ["Edep_Zproj", "NeutFlux_Zproj"]


def load_usrbin_triplet(qname, E):
    native_path = os.path.join(PROCDIAG_DIR, f"{qname}_{G4_TAG}_{E}MeV.csv")
    interface_path = os.path.join(INTERFACEDIAG_DIR, f"{qname}_{G4_TAG}_{E}MeV.csv")
    fluka_prefix = pc.FLUKA_USRBIN_PREFIX[qname]
    fluka_path = os.path.join(IMPORTS_DIR, f"{fluka_prefix}_FLUKA_{FLUKA_TAG}_{E}MeV_proThOff_Zprof.lis")

    zlo_n, zhi_n, val_n = load_csv(native_path)
    zlo_i, zhi_i, val_i = load_csv(interface_path)
    zlo_f, zhi_f, val_f = pc.load_fluka_lis(fluka_path)

    assert np.allclose(zlo_n, zlo_i, rtol=1e-9) and np.allclose(zlo_n, zlo_f, rtol=1e-6), \
        f"{qname} {E} MeV: z bin edges do not match across the three inputs"

    if qname == "NeutFlux_Zproj":
        val_n = val_n * pc.NEUT_VOXEL_AREA_CM2
        val_i = val_i * pc.NEUT_VOXEL_AREA_CM2
    elif qname == "Edep_Zproj":
        val_f = val_f * (zhi_f - zlo_f)

    return (zlo_n, zhi_n, val_n), val_i, val_f


def write_usrbin_csv(qname, E, zbins, val_i, val_f):
    zlo, zhi, val_n = zbins
    out_csv = os.path.join(INTERFACEDIAG_DIR, _tag(f"{qname}_flukaInterface_W50_{E}MeV") + ".csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["z_lo_cm", "z_hi_cm",
                    "G4native_value_per_primary", "G4interface_value_per_primary",
                    "FLUKA_value_per_primary"])
        for row in zip(zlo, zhi, val_n, val_i, val_f):
            w.writerow([f"{x:.6e}" for x in row])
    print(f"Saved {out_csv}")


# ── (a)/(b)/(c) photon accounting, computed fresh from W50's own files ──
UNTOUCHED_PROCS = {"annihil", "eBrem", "Decay", "nCapture", "Radioactivation",
                    "pi+Inelastic", "pi-Inelastic"}
_TOTAL_WEIGHTED_FLUX_RE = re.compile(r"#\s*total_weightedFlux,([\d.eE+-]+)")
_DETAIL_ROW_RE = re.compile(
    r"^(\w+),([A-Za-z+\-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)")
_KESPLIT_ROW_RE = re.compile(
    r"^(Below20MeV|Above20MeV|Unknown),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)")


def parse_phot_origin_detail(path):
    total_wf = None
    fracs = {}
    with open(path) as f:
        for line in f:
            m = _TOTAL_WEIGHTED_FLUX_RE.match(line)
            if m:
                total_wf = float(m.group(1))
                continue
            m = _DETAIL_ROW_RE.match(line)
            if m:
                fracs[m.group(2)] = float(m.group(6))
    return total_wf, fracs


def parse_kesplit_below20_frac_of_nInel(path):
    with open(path) as f:
        for line in f:
            m = _KESPLIT_ROW_RE.match(line)
            if m and m.group(1) == "Below20MeV":
                return float(m.group(5))
    raise RuntimeError(f"Below20MeV row not found in {path}")


def main():
    summary_rows = []
    accounting_rows = []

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
                prot_native, prot_interface, _ = loaded["BdxProt"]
                _, _, prot_val_n, _ = prot_native
                prot_val_i, _ = prot_interface
                extra_native = val_n + prot_val_n
                extra_interface = val_i + prot_val_i
                int_native_corr = integral(elo, ehi, extra_native)
                int_interface_corr = integral(elo, ehi, extra_interface)
                row["note"] = ("FLUKA HAD-CHAR includes protons, G4 BdxCHad doesn't; "
                                "see corrected_* columns")
                row["BdxIntegral_G4native_plus_proton"] = int_native_corr
                row["BdxIntegral_G4interface_plus_proton"] = int_interface_corr
                row["corrected_G4native_over_FLUKA_ratio"] = safe_ratio(int_native_corr, int_fluka)
                row["corrected_G4interface_over_FLUKA_ratio"] = safe_ratio(int_interface_corr, int_fluka)
                extra_label = "Filled = raw BdxCHad (FLUKA HAD-CHAR includes protons, G4's doesn't). Open = +proton corrected."

            summary_rows.append(row)

            out_png = os.path.join(PLOTS_DIR, _tag(f"{SHORT_LABEL[pname]}Spectrum_flukaInterface_W50_{E}MeV") + ".png")
            make_plot(pname, E, native, interface, fluka, out_png,
                      extra_native=extra_native, extra_interface=extra_interface,
                      extra_label=extra_label)

        for qname in USRBIN_QUANTITIES:
            zbins, val_i, val_f = load_usrbin_triplet(qname, E)
            zlo, zhi, val_n = zbins
            write_usrbin_csv(qname, E, zbins, val_i, val_f)
            out_png = os.path.join(PLOTS_DIR, _tag(f"{qname}_flukaInterface_W50_{E}MeV") + ".png")
            make_usrbin_plot(qname, E, zbins, val_i, val_f, out_png)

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

        # (a)/(b)/(c) photon accounting for this energy, W50 interface run.
        int_total, int_fracs = parse_phot_origin_detail(
            os.path.join(INTERFACEDIAG_DIR, f"PhotOriginDetail_{G4_TAG}_{E}MeV.csv"))
        a_frac = sum(f for p, f in int_fracs.items() if p in UNTOUCHED_PROCS)
        nInel_frac = int_fracs.get("neutronInelastic", 0.0)
        below20_of_nInel = parse_kesplit_below20_frac_of_nInel(
            os.path.join(PROCDIAG_DIR, f"PhotNeutronKESplit_{G4_TAG}_{E}MeV.csv"))
        b_frac = nInel_frac * below20_of_nInel
        c_frac = 1.0 - a_frac - b_frac

        phot_row = next(r for r in summary_rows if r["particle"] == "BdxPhot" and r["energy_MeV"] == E)
        F_G4 = phot_row["BdxIntegral_G4interface"]
        F_FLUKA = phot_row["BdxIntegral_FLUKA_proThOff"]
        ratio = phot_row["G4interface_over_FLUKA_ratio"]
        overshoot = ratio - 1.0

        a_flux = a_frac * F_G4
        b_flux = b_frac * F_G4
        c_flux_G4 = c_frac * F_G4
        c_flux_FLUKA_implied = F_FLUKA - a_flux - b_flux
        if c_flux_FLUKA_implied > 0:
            c_only_overshoot = c_flux_G4 / c_flux_FLUKA_implied - 1.0
        else:
            c_only_overshoot = float("nan")

        # nCapture (radiative neutron capture gammas) is folded into (a) --
        # it's "untouched by the swap" like EM/Decay/Radioactivation/
        # pi+/-Inelastic -- but broken out separately here because in a
        # thick tungsten slab it turns out to be the dominant term in (a) by
        # a wide margin (>50% of TOTAL photon flux at every energy tested),
        # a completely different physics process (thermal-ish radiative
        # capture, not hadronic-inelastic cascade) from what drove BPE's
        # photon budget. See interfacediag/W50_NOTES.md.
        nCapture_frac = int_fracs.get("nCapture", 0.0)

        accounting_rows.append({
            "energy_MeV": E,
            "BdxIntegral_G4interface": F_G4,
            "BdxIntegral_FLUKA_proThOff": F_FLUKA,
            "G4interface_over_FLUKA_ratio": ratio,
            "residual_overshoot": overshoot,
            "a_untouched_frac_of_total": a_frac,
            "nCapture_frac_of_total": nCapture_frac,
            "b_sub20MeV_frac_of_total": b_frac,
            "b_below20MeV_frac_of_neutronInelastic_native": below20_of_nInel,
            "c_remainder_frac_of_total": c_frac,
            "ab_combined_frac_of_total": a_frac + b_frac,
            "c_only_implied_overshoot": c_only_overshoot,
        })

    fieldnames = []
    for r in summary_rows:
        for k in r:
            if k not in fieldnames:
                fieldnames.append(k)
    summary_path = os.path.join(INTERFACEDIAG_DIR, _tag("interface_hypothesis_summary_W50") + ".csv")
    with open(summary_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, restval="")
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"Saved {summary_path}")

    accounting_path = os.path.join(INTERFACEDIAG_DIR, _tag("photon_residual_accounting_W50") + ".csv")
    with open(accounting_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(accounting_rows[0].keys()))
        writer.writeheader()
        writer.writerows(accounting_rows)
    print(f"Saved {accounting_path}")

    print("\n=== BdxPhot summary (W50) ===")
    print(f"{'E [MeV]':>7}  {'native':>10}  {'interface':>10}  {'delta%':>8}")
    for r in summary_rows:
        if r["particle"] == "BdxPhot":
            print(f"{r['energy_MeV']:>7}  {r['G4native_over_FLUKA_ratio']:>10.4f}  "
                  f"{r['G4interface_over_FLUKA_ratio']:>10.4f}  {r['delta_pct']:>7.2f}%")

    print("\n=== (a)/(b)/(c) accounting vs. residual (W50) ===")
    print(f"{'E [MeV]':>7}  {'a_untouched':>12}  {'  of which nCap':>15}  {'b_sub20MeV':>11}  "
          f"{'c_remainder':>12}  {'residual':>9}  {'c-only impl.':>13}")
    for r in accounting_rows:
        print(f"{r['energy_MeV']:>7}  {r['a_untouched_frac_of_total']:>12.1%}  "
              f"{r['nCapture_frac_of_total']:>15.1%}  "
              f"{r['b_sub20MeV_frac_of_total']:>11.1%}  {r['c_remainder_frac_of_total']:>12.1%}  "
              f"{r['residual_overshoot']:>8.1%}  {r['c_only_implied_overshoot']:>12.1%}")


if __name__ == "__main__":
    main()
