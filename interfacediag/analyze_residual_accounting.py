#!/usr/bin/env python3
"""
analyze_residual_accounting.py
────────────────────────────────
Joint accounting of the residual (post-interface) BdxPhot overshoot, combining
two classifiers already computed on existing runs -- no new FLUKA/G4 runs.
Follow-up to interfacediag/analyze_interface_hypothesis.py (established the
residual: G4-interface/FLUKA ratio 1.168/1.364/1.297 at 50/200/500 MeV, i.e.
16.8%/36.4%/29.7% overshoot) and kesplit/analyze_kesplit.py (refuted the
sub-20-MeV-alone hypothesis: its SHARE doesn't track the residual's shape).

This partitions total G4-interface photon flux into three buckets and checks
whether they arithmetically account for the residual:

  (a) untouched-by-swap  = EM (annihil, eBrem) + Decay + minor hadronic
                            (nCapture, Radioactivation, pi+/-Inelastic).
                            The interface only rebuilds neutron/protonInelastic,
                            so these categories run on identical code in the
                            native and interface builds.
  (b) sub-20 MeV fallback = neutronInelastic photons whose parent neutron's KE
                            at the collision was < 20 MeV -- still native G4
                            de-excitation even inside the interface run, since
                            the interface only covers >= 20 MeV.
  (c) >=20 MeV PEANUT-covered remainder = everything else (dominated by
                            neutronInelastic photons from >=20 MeV collisions,
                            plus protonInelastic and a percent-level scatter of
                            light-ion-induced channels -- see NOTE below).

Data sources (all pre-existing, same BPE 10.5cm / 500k-event runs used
throughout):
  interfacediag/BPE105/PhotOriginDetail_*.csv
      Interface run's OWN creator-process breakdown. Used directly for (a)
      and for the interface run's actual neutronInelastic/protonInelastic
      totals -- NOT copied from the native run. See the native-vs-interface
      comparison below: (a)'s share is NOT invariant across the swap (it
      roughly doubles in relative terms at every energy, since neutronInelastic
      itself produces fewer photons under the interface), so using native-run
      shares directly on the interface total would have been wrong. This
      script checks that rather than assuming it.
  procdiag/BPE105/PhotOriginDetail_*.csv
      Native run's breakdown -- used only for the native-vs-interface
      comparison above (diagnostic), not for the accounting itself.
  kesplit/BPE105/PhotNeutronKESplit_*.csv
      Below20MeV/Above20MeV split of neutronInelastic photons, native run
      only (no interface-run equivalent exists -- kesplit was never run
      against build_fluka/). APPROXIMATION: this script applies the native
      run's WITHIN-neutronInelastic below/above-20 ratio to the interface
      run's own (directly-measured) neutronInelastic total, rather than
      transferring an absolute or total-flux-relative share from the native
      run wholesale. This is a narrower and more defensible approximation
      than reusing the native run's numbers outright, but it is still an
      approximation -- the >=20 MeV portion of the cascade behaves
      differently under PEANUT (different multiplicities/secondary
      energies), which could shift how much of the follow-on cascade falls
      below the 20 MeV floor. Flagged explicitly in the output.
  interfacediag/BPE105/interface_hypothesis_summary.csv
      BdxIntegral_G4interface / BdxIntegral_FLUKA_proThOff / ratio (BdxPhot
      rows) -- the residual being decomposed.

Two things get reported per energy:
  1. The literal (a)/(b)/(c) share-of-total-flux breakdown, and whether the
     combined (a)+(b) "diluting" share tracks the residual's shape across
     energy (rank-order check, same style as kesplit's).
  2. An EXPLORATORY "dilution-corrected" estimate of the (c)-only ratio to
     FLUKA: assuming FLUKA's own (a)+(b)-equivalent absolute photon flux is
     comparable to G4's (untested but physically motivated, since those
     categories use the same underlying physics in both), what ratio would
     the >=20 MeV PEANUT-covered remainder alone show against FLUKA? This
     is NOT a rigorous decomposition (FLUKA doesn't tag photon origin by G4
     process name, so there is no ground truth for FLUKA's own a/b split) --
     it's reported as a labeled, assumption-dependent estimate, not a
     replacement for the directly-measured whole-spectrum ratio.

NOTE on scope of (c): the task's definition names (c) as "neutronInelastic
photons from >=20 MeV collisions" specifically, but protonInelastic (also
interface-covered, no KE split available) and a percent-level residue of
light-ion-induced channels (dInelastic/tInelastic/ionInelastic/alphaInelastic,
each individually < 0.3% of total flux at every energy) have nowhere else to
go under this 3-bucket scheme and are folded into (c) as "whatever's left" --
consistent with the task's own (c) = "whatever's left" framing. This makes
(c) very slightly broader than "PEANUT-covered neutronInelastic alone", noted
in the printed breakdown but not expected to change the conclusion (these
channels are small: <2% combined at every energy).

Output: interfacediag/BPE105/photon_residual_accounting.csv
"""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
INTERFACEDIAG_DIR = os.path.join(HERE, "BPE105")
PROCDIAG_DIR = os.path.join(G4FLUKA_DIR, "procdiag", "BPE105")
KESPLIT_DIR = os.path.join(G4FLUKA_DIR, "kesplit", "BPE105")
SUMMARY_CSV = os.path.join(INTERFACEDIAG_DIR, "interface_hypothesis_summary.csv")

ENERGIES_MEV = [50, 200, 500]

# (a) "untouched-by-swap" process names, from PhotOriginDetail's processName column.
UNTOUCHED_PROCS = {"annihil", "eBrem", "Decay", "nCapture", "Radioactivation",
                    "pi+Inelastic", "pi-Inelastic"}

_TOTAL_WEIGHTED_FLUX_RE = re.compile(r"#\s*total_weightedFlux,([\d.eE+-]+)")
_DETAIL_ROW_RE = re.compile(
    r"^(\w+),([A-Za-z+\-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)")
_KESPLIT_ROW_RE = re.compile(
    r"^(Below20MeV|Above20MeV|Unknown),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)")


def parse_phot_origin_detail(path):
    """Returns (total_weightedFlux, {processName: fraction_of_weightedFlux})."""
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
                proc = m.group(2)
                frac_wf = float(m.group(6))
                fracs[proc] = frac_wf
    return total_wf, fracs


def parse_kesplit_below20_frac_of_nInel(path):
    with open(path) as f:
        for line in f:
            m = _KESPLIT_ROW_RE.match(line)
            if m and m.group(1) == "Below20MeV":
                return float(m.group(5))  # fraction_of_weightedFlux (of neutronInelastic subset)
    raise RuntimeError(f"Below20MeV row not found in {path}")


def load_bdxphot_summary():
    rows = {}
    with open(SUMMARY_CSV) as f:
        for row in csv.DictReader(f):
            if row["particle"] == "BdxPhot":
                rows[int(row["energy_MeV"])] = row
    return rows


def main():
    bdxphot = load_bdxphot_summary()

    print("=== (a) untouched-by-swap share: native run vs. interface run ===")
    print("(diagnostic -- confirms native-run shares are NOT directly reusable")
    print("on the interface total; this script uses the interface run's own")
    print("PhotOriginDetail throughout, not the native run's.)\n")
    print(f"{'E [MeV]':>8}  {'a_frac_native':>14}  {'a_frac_interface':>18}  {'ratio_int/nat':>14}")

    a_frac_native = {}
    a_frac_interface = {}
    nInel_frac_interface = {}
    total_wf_interface = {}
    for E in ENERGIES_MEV:
        nat_total, nat_fracs = parse_phot_origin_detail(
            os.path.join(PROCDIAG_DIR, f"PhotOriginDetail_FlukaBPE_10.5cm_{E}MeV.csv"))
        int_total, int_fracs = parse_phot_origin_detail(
            os.path.join(INTERFACEDIAG_DIR, f"PhotOriginDetail_FlukaBPE_10.5cm_{E}MeV.csv"))

        a_nat = sum(f for p, f in nat_fracs.items() if p in UNTOUCHED_PROCS)
        a_int = sum(f for p, f in int_fracs.items() if p in UNTOUCHED_PROCS)
        a_frac_native[E] = a_nat
        a_frac_interface[E] = a_int
        nInel_frac_interface[E] = int_fracs.get("neutronInelastic", 0.0)
        total_wf_interface[E] = int_total

        print(f"{E:>8}  {a_nat:>14.1%}  {a_int:>18.1%}  {a_int / a_nat:>14.2f}x")

    print("\n=== (a)/(b)/(c) accounting vs. residual ===")
    print(f"{'E [MeV]':>8}  {'a_untouched':>12}  {'b_sub20MeV':>11}  {'c_remainder':>12}  "
          f"{'residual':>9}")

    summary_rows = []
    a_list, b_list, ab_list, overshoot_list = [], [], [], []
    for E in ENERGIES_MEV:
        below20_of_nInel_native = parse_kesplit_below20_frac_of_nInel(
            os.path.join(KESPLIT_DIR, f"PhotNeutronKESplit_FlukaBPE_10.5cm_{E}MeV.csv"))

        a_frac = a_frac_interface[E]
        b_frac = nInel_frac_interface[E] * below20_of_nInel_native
        c_frac = 1.0 - a_frac - b_frac

        row = bdxphot[E]
        F_G4 = float(row["BdxIntegral_G4interface"])
        F_FLUKA = float(row["BdxIntegral_FLUKA_proThOff"])
        ratio = float(row["G4interface_over_FLUKA_ratio"])
        overshoot = ratio - 1.0

        a_flux = a_frac * F_G4
        b_flux = b_frac * F_G4
        c_flux_G4 = c_frac * F_G4

        # Exploratory dilution-corrected estimate (see module docstring for
        # the assumption this rests on).
        c_flux_FLUKA_implied = F_FLUKA - a_flux - b_flux
        if c_flux_FLUKA_implied > 0:
            c_only_ratio = c_flux_G4 / c_flux_FLUKA_implied
            c_only_overshoot = c_only_ratio - 1.0
        else:
            c_only_ratio = float("nan")
            c_only_overshoot = float("nan")

        print(f"{E:>8}  {a_frac:>12.1%}  {b_frac:>11.1%}  {c_frac:>12.1%}  {overshoot:>8.1%}")

        a_list.append(a_frac)
        b_list.append(b_frac)
        ab_list.append(a_frac + b_frac)
        overshoot_list.append(overshoot)

        summary_rows.append({
            "energy_MeV": E,
            "BdxIntegral_G4interface": F_G4,
            "BdxIntegral_FLUKA_proThOff": F_FLUKA,
            "G4interface_over_FLUKA_ratio": ratio,
            "residual_overshoot": overshoot,
            "a_untouched_frac_of_total": a_frac,
            "a_untouched_frac_native_run": a_frac_native[E],
            "b_sub20MeV_frac_of_total": b_frac,
            "b_below20MeV_frac_of_neutronInelastic_native": below20_of_nInel_native,
            "c_remainder_frac_of_total": c_frac,
            "ab_combined_frac_of_total": a_frac + b_frac,
            "c_only_implied_ratio_to_FLUKA": c_only_ratio,
            "c_only_implied_overshoot": c_only_overshoot,
            "verdict": "",  # filled in below
        })

    # Rank-order shape check, extended from kesplit's below20-only test to
    # the combined (a)+(b) "diluting" share.
    order_ab = sorted(range(3), key=lambda i: ab_list[i])
    order_overshoot = sorted(range(3), key=lambda i: overshoot_list[i])
    tracks = order_ab == order_overshoot
    print(f"\nEnergy order by (a)+(b) combined share (low->high):  "
          f"{[ENERGIES_MEV[i] for i in order_ab]}")
    print(f"Energy order by residual overshoot (low->high):      "
          f"{[ENERGIES_MEV[i] for i in order_overshoot]}")
    print(f"(a)+(b) share tracks residual shape: {tracks}")

    c_only_overshoots = [r["c_only_implied_overshoot"] for r in summary_rows]
    print(f"\nWhole-spectrum residual overshoot:            "
          + "  ".join(f"{o:.1%}" for o in overshoot_list))
    print(f"Exploratory (c)-only implied overshoot:       "
          + "  ".join(f"{o:.1%}" for o in c_only_overshoots))
    print("(c)-only > whole-spectrum at every energy: "
          f"{all(c > o for c, o in zip(c_only_overshoots, overshoot_list))}")

    # Verdict per energy, per the task's interpretation guide.
    for r in summary_rows:
        ab = r["ab_combined_frac_of_total"]
        if ab > 0.90:
            r["verdict"] = "explained (a+b dominate total flux)"
        elif tracks:
            r["verdict"] = "partially explained (a+b share tracks residual shape)"
        else:
            r["verdict"] = "unexplained-real-gap (a+b share does not track residual shape; c-only implied gap exceeds whole-spectrum residual)"

    out_csv = os.path.join(INTERFACEDIAG_DIR, "photon_residual_accounting.csv")
    with open(out_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"\nSaved {out_csv}")


if __name__ == "__main__":
    main()
