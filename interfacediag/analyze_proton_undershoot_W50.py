#!/usr/bin/env python3
"""
analyze_proton_undershoot_W50.py
─────────────────────────────────
500 MeV BdxProt undershoot follow-up: production(vertex)-vs-boundary proton
spectrum + pion-yield-per-collision analysis, per the "500 MeV proton
undershoot" task (see W50_PROTON_DIAG_PAUSED.md for the full task brief).

Reads the new VertexProt/BdxProtRaw/VertexProtSummary/PionYieldPerCollision
diagnostics from procdiag/W50_protdiag500/ (native) and
interfacediag/W50_protdiag500/ (interface) -- 500 MeV only, 50000 events
each -- plus the existing full-500k-event BdxProt CSVs (procdiag/W50/,
interfacediag/W50/) for reference context. Writes:

  interfacediag/W50/proton_vertex_boundary_diag_W50_500MeV.csv
  interfacediag/plots/ProtonUndershoot_vertex_diag_W50_500MeV.png
"""
import os
import sys
import csv

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
sys.path.insert(0, G4FLUKA_DIR)
import plot_comparison as pc  # noqa: E402

NATIVE_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "W50_protdiag500")
INTERFACE_DIR = os.path.join(HERE, "W50_protdiag500")
NATIVE_FULL_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "W50")
INTERFACE_FULL_DIR = os.path.join(HERE, "W50")
OUT_DIR = os.path.join(HERE, "W50")
PLOTS_DIR = os.path.join(HERE, "plots")
os.makedirs(PLOTS_DIR, exist_ok=True)

N_EVENTS = 50000
THRESH_GEV = 0.29   # approx. free-nucleon N+N->N+N+pi threshold


def load_csv(path):
    elo, ehi, val = np.loadtxt(path, delimiter=",", skiprows=1, unpack=True)
    return elo, ehi, val


def integral(elo, ehi, val, lo=None, hi=None):
    dE = ehi - elo
    contrib = val * dE
    if lo is not None or hi is not None:
        lo = lo if lo is not None else -np.inf
        hi = hi if hi is not None else np.inf
        mask = (elo >= lo) & (elo < hi if hi != np.inf else True)
        return float(contrib[mask].sum())
    return float(contrib.sum())


def parse_summary_kv(path):
    """VertexProtSummary_*.csv: a small mixed comment/data CSV. Returns
    (total_vertex_raw, {process: raw}, {model: raw})."""
    total = None
    by_process, by_model = {}, {}
    section = None
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("# total_vertex_protons_per_primary"):
                # NB: despite the header name, this is a RAW total-run count,
                # not divided by N -- see SteppingAction.cc WriteVertexProtSummaryCSV.
                total = float(line.split(",")[1])
            elif line.startswith("# --- by creating process"):
                section = "process"
            elif line.startswith("# --- by model"):
                section = "model"
            elif line.startswith("#") or not line:
                continue
            else:
                parts = line.split(",")
                key, raw = parts[0], float(parts[1])
                (by_process if section == "process" else by_model)[key] = raw
    return total, by_process, by_model


def parse_pion_yield(path):
    """PionYieldPerCollision_*.csv -> {key: (collisions, chargedPi, neutralPi)}"""
    out = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("#") or not line:
                continue
            parts = line.split(",")
            key = parts[0]
            out[key] = (float(parts[1]), float(parts[2]), float(parts[3]))
    return out


def main():
    rows = []

    # ── Vertex + boundary(raw) spectra, both builds ──────────────────
    spectra = {}
    for label, D in [("native", NATIVE_DIR), ("interface", INTERFACE_DIR)]:
        elo, ehi, vp = load_csv(os.path.join(D, "VertexProt_G4_W_50cm_500MeV.csv"))
        _, _, braw = load_csv(os.path.join(D, "BdxProtRaw_G4_W_50cm_500MeV.csv"))
        spectra[label] = dict(elo=elo, ehi=ehi, vp=vp, braw=braw)

    for label in ("native", "interface"):
        d = spectra[label]
        vp_all = integral(d["elo"], d["ehi"], d["vp"])
        vp_hi  = integral(d["elo"], d["ehi"], d["vp"], lo=THRESH_GEV)
        vp_lo  = vp_all - vp_hi
        b_all  = integral(d["elo"], d["ehi"], d["braw"])
        b_hi   = integral(d["elo"], d["ehi"], d["braw"], lo=THRESH_GEV)
        d.update(vp_all=vp_all, vp_hi=vp_hi, vp_lo=vp_lo, b_all=b_all, b_hi=b_hi,
                  b_all_raw=round(b_all * N_EVENTS), b_hi_raw=round(b_hi * N_EVENTS))

    dn, di = spectra["native"], spectra["interface"]
    rows.append(("vertex_protons_per_primary_allE", dn["vp_all"], di["vp_all"], di["vp_all"]/dn["vp_all"]))
    rows.append(("vertex_protons_per_primary_above290MeV", dn["vp_hi"], di["vp_hi"], di["vp_hi"]/dn["vp_hi"]))
    rows.append(("vertex_protons_per_primary_below290MeV", dn["vp_lo"], di["vp_lo"], di["vp_lo"]/dn["vp_lo"]))
    rows.append(("boundary_raw_protons_per_primary_allE (this 50k run)", dn["b_all"], di["b_all"], di["b_all"]/dn["b_all"]))
    rows.append(("boundary_raw_protons_per_primary_above290MeV (this 50k run)", dn["b_hi"], di["b_hi"], di["b_hi"]/dn["b_hi"] if dn["b_hi"] else float("nan")))
    rows.append(("survival_fraction_allE (boundary_raw/vertex)", dn["b_all"]/dn["vp_all"], di["b_all"]/di["vp_all"],
                 (di["b_all"]/di["vp_all"])/(dn["b_all"]/dn["vp_all"])))
    rows.append(("survival_fraction_above290MeV (boundary_raw/vertex)", dn["b_hi"]/dn["vp_hi"], di["b_hi"]/di["vp_hi"],
                 (di["b_hi"]/di["vp_hi"])/(dn["b_hi"]/dn["vp_hi"])))

    # ── Reference: existing FULL 500k-event published boundary ratio ──
    elo_f, ehi_f, vn_full = load_csv(os.path.join(NATIVE_FULL_DIR, "BdxProt_G4_W_50cm_500MeV.csv"))
    _, _, vi_full = load_csv(os.path.join(INTERFACE_FULL_DIR, "BdxProt_G4_W_50cm_500MeV.csv"))
    full_n = integral(elo_f, ehi_f, vn_full)
    full_i = integral(elo_f, ehi_f, vi_full)
    rows.append(("REFERENCE_full500k_BdxProt_weighted_integral", full_n, full_i, full_i/full_n))
    rows.append(("REFERENCE_this50k_boundary_raw_count_allE (integer)", dn["b_all_raw"], di["b_all_raw"],
                 di["b_all_raw"]/dn["b_all_raw"] if dn["b_all_raw"] else float("nan")))

    # ── Vertex-production summary (process/model breakdown) ──────────
    prod = {}
    for label, D in [("native", NATIVE_DIR), ("interface", INTERFACE_DIR)]:
        total, by_proc, by_model = parse_summary_kv(os.path.join(D, "VertexProtSummary_G4_W_50cm_500MeV.csv"))
        prod[label] = dict(total=total, by_proc=by_proc, by_model=by_model)
    rows.append(("vertex_proton_raw_count_TOTAL (this 50k run)", prod["native"]["total"], prod["interface"]["total"],
                 prod["interface"]["total"]/prod["native"]["total"]))
    for proc in ("neutronInelastic", "protonInelastic"):
        n_ = prod["native"]["by_proc"].get(proc, 0.)
        i_ = prod["interface"]["by_proc"].get(proc, 0.)
        rows.append((f"vertex_proton_raw_count_by_process_{proc}", n_, i_, i_/n_ if n_ else float("nan")))
    for model in ("FLUKA", "NativeHP"):
        n_ = prod["native"]["by_model"].get(model, 0.)
        i_ = prod["interface"]["by_model"].get(model, 0.)
        rows.append((f"vertex_proton_raw_count_by_model_{model}", n_, i_, i_/n_ if n_ else float("nan")))
    # engagement fraction -- physically meaningful for the interface build only
    i_fluka_frac = prod["interface"]["by_model"].get("FLUKA", 0.) / prod["interface"]["total"]
    rows.append(("interface_engagement_fraction_of_vertex_protons (FLUKA-handled; native build's value is NOT physically meaningful, see header)",
                 prod["native"]["by_model"].get("FLUKA", 0.)/prod["native"]["total"], i_fluka_frac, float("nan")))

    # ── Pion yield per collision ──────────────────────────────────────
    pions = {}
    for label, D in [("native", NATIVE_DIR), ("interface", INTERFACE_DIR)]:
        pions[label] = parse_pion_yield(os.path.join(D, "PionYieldPerCollision_G4_W_50cm_500MeV.csv"))
    for key in ("neutronInelastic_Above290MeV", "neutronInelastic_Below290MeV",
                "protonInelastic_Above290MeV", "protonInelastic_Below290MeV"):
        ncoll_n, chg_n, neu_n = pions["native"][key]
        ncoll_i, chg_i, neu_i = pions["interface"][key]
        ppc_n = (chg_n + neu_n) / ncoll_n if ncoll_n else float("nan")
        ppc_i = (chg_i + neu_i) / ncoll_i if ncoll_i else float("nan")
        rows.append((f"pions_per_collision_{key}", ppc_n, ppc_i, ppc_i/ppc_n if ppc_n else float("nan")))
        rows.append((f"collision_count_{key}", ncoll_n, ncoll_i, ncoll_i/ncoll_n if ncoll_n else float("nan")))

    # ── Rough balance check: pion excess vs. hard-proton deficit (raw counts, this 50k run) ──
    proton_deficit_hi = dn["vp_hi"]*N_EVENTS - di["vp_hi"]*N_EVENTS   # native - interface, raw count, >=290 MeV vertex protons
    pion_excess_hi = 0.
    for key in ("neutronInelastic_Above290MeV", "protonInelastic_Above290MeV"):
        ncoll_n, chg_n, neu_n = pions["native"][key]
        ncoll_i, chg_i, neu_i = pions["interface"][key]
        pion_excess_hi += (chg_i + neu_i) - (chg_n + neu_n)           # interface - native, raw count
    rows.append(("hard_vertex_proton_deficit_raw_count_above290MeV (native-interface, this 50k run)",
                 proton_deficit_hi, "", ""))
    rows.append(("pion_excess_raw_count_above290MeV (interface-native, this 50k run)",
                 pion_excess_hi, "", ""))
    rows.append(("balance_ratio_pion_excess_over_proton_deficit (rough, not exact conservation)",
                 pion_excess_hi/proton_deficit_hi if proton_deficit_hi else float("nan"), "", ""))

    out_csv = os.path.join(OUT_DIR, "proton_vertex_boundary_diag_W50_500MeV.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "native", "interface", "interface_over_native"])
        for r in rows:
            w.writerow([r[0]] + [f"{x:.6e}" if isinstance(x, float) else x for x in r[1:]])
    print(f"Saved {out_csv}")

    print("\n=== headline numbers ===")
    print(f"vertex protons/primary (all E):      native={dn['vp_all']:.4f}  interface={di['vp_all']:.4f}  "
          f"ratio={di['vp_all']/dn['vp_all']:.4f}")
    print(f"vertex protons/primary (>=290 MeV):  native={dn['vp_hi']:.5f}  interface={di['vp_hi']:.5f}  "
          f"ratio={di['vp_hi']/dn['vp_hi']:.4f}")
    print(f"boundary raw count, this 50k run:    native={dn['b_all_raw']:.0f}  interface={di['b_all_raw']:.0f}  "
          f"ratio={di['b_all_raw']/dn['b_all_raw']:.4f}  (noisy -- see REFERENCE full-500k ratio={full_i/full_n:.4f})")
    print(f"pions/collision (neutronInelastic, >=290 MeV): native={pions['native']['neutronInelastic_Above290MeV']}  "
          f"interface={pions['interface']['neutronInelastic_Above290MeV']}")
    print(f"hard-proton deficit (raw, this 50k run): {proton_deficit_hi:.0f}   pion excess: {pion_excess_hi:.0f}   "
          f"balance ratio: {pion_excess_hi/proton_deficit_hi:.3f}")

    make_plot(spectra, pions)


def make_plot(spectra, pions):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    # ── Panel 1: vertex proton spectrum overlay, native vs interface ──
    ax = axes[0]
    for label, color in [("native", "tab:green"), ("interface", "tab:purple")]:
        d = spectra[label]
        emid = np.sqrt(d["elo"] * d["ehi"])
        pc.plot_spectrum(ax, d["elo"], d["ehi"], d["vp"], f"{label} (vertex, at creation)", color, "-")
    ax.axvline(THRESH_GEV, color="black", linewidth=0.8, linestyle=":", label="~290 MeV pion threshold")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(bottom=1e-6)
    ax.set_xlabel("Proton KE at creation [GeV]")
    ax.set_ylabel(r"$dN/dE$ [primary$^{-1}$ GeV$^{-1}$] (production, not boundary flux)")
    ax.set_title("W50, 500 MeV beam: vertex (production) proton spectrum")
    ax.legend(fontsize=8)

    # ── Panel 2: pions-per-collision, native vs interface, above/below threshold ──
    ax2 = axes[1]
    keys = ["neutronInelastic_Below290MeV", "neutronInelastic_Above290MeV",
            "protonInelastic_Below290MeV", "protonInelastic_Above290MeV"]
    xlabels = ["nInel\n<290MeV", "nInel\n≥290MeV", "pInel\n<290MeV", "pInel\n≥290MeV"]
    native_vals, interface_vals = [], []
    for k in keys:
        ncoll_n, chg_n, neu_n = pions["native"][k]
        ncoll_i, chg_i, neu_i = pions["interface"][k]
        native_vals.append((chg_n+neu_n)/ncoll_n if ncoll_n else 0.)
        interface_vals.append((chg_i+neu_i)/ncoll_i if ncoll_i else 0.)
    x = np.arange(len(keys))
    w = 0.35
    ax2.bar(x - w/2, native_vals, width=w, label="native (Bertini/FTFP)", color="tab:green")
    ax2.bar(x + w/2, interface_vals, width=w, label="interface (PEANUT)", color="tab:purple")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=8)
    ax2.set_ylabel("pions per collision (charged+neutral)")
    ax2.set_title("Pion yield per protonInelastic/neutronInelastic collision")
    ax2.legend(fontsize=8)
    for i, (nv, iv) in enumerate(zip(native_vals, interface_vals)):
        if nv > 0 or iv > 0:
            ax2.annotate(f"{nv:.3f}", (i-w/2, nv), ha="center", va="bottom", fontsize=6.5)
            ax2.annotate(f"{iv:.3f}", (i+w/2, iv), ha="center", va="bottom", fontsize=6.5)

    fig.suptitle("500 MeV BdxProt undershoot follow-up: production-side diagnostic (W50, 50000 events/build)",
                  fontsize=10)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out_png = os.path.join(PLOTS_DIR, "ProtonUndershoot_vertex_diag_W50_500MeV.png")
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
