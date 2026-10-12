#!/usr/bin/env python3
"""
analyze_kesplit.py
────────────────────
Sub-20 MeV cascade fraction vs. residual (post-interface) photon ratio.

Hypothesis under test (follow-up to the FLUKA.CERN-interface hypothesis
test in interfacediag/): the interface swap dropped the G4/FLUKA photon
ratio from ~2.7-3.9 to ~1.2-1.4 but left a 17-36% residual overshoot at
every energy. The interface only covers neutronInelastic for incident-
neutron KE >= 20 MeV, so photons from a neutronInelastic collision where
the neutron's KE was below that floor are still produced by G4's native
de-excitation model even in the interface run. If that sub-20-MeV
population's weighted-flux SHARE tracks the shape of the residual ratio
across energy, that closes out the photon investigation; if not, the
residual needs a different explanation.

Reads:
  kesplit/BPE105/PhotNeutronKESplit_FlukaBPE_10.5cm_<E>MeV.csv
      -- Below20MeV/Above20MeV weighted-flux split, restricted to
      neutronInelastic-tagged photons (same native run as procdiag/BPE105,
      confirmed byte-identical -- see kesplit_BPE.mac header).
  kesplit/BPE105/PhotOrigin_FlukaBPE_10.5cm_<E>MeV.csv
      -- total_weightedFlux (all creator-process categories combined), to
      also express the sub-20-MeV neutronInelastic population as a share
      of the TOTAL scored photon flux, not just of the neutronInelastic
      subset -- the more directly comparable quantity to "residual
      overshoot", which is itself a fraction of total flux.
  interfacediag/BPE105/interface_hypothesis_summary.csv
      -- G4interface_over_FLUKA_ratio for BdxPhot (the residual ratio).
"""
import csv
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)
KESPLIT_DIR = os.path.join(HERE, "BPE105")
INTERFACEDIAG_SUMMARY = os.path.join(
    G4FLUKA_DIR, "interfacediag", "BPE105", "interface_hypothesis_summary.csv")

ENERGIES_MEV = [50, 200, 500]

_TOTAL_WEIGHTED_FLUX_RE = re.compile(r"#\s*total_weightedFlux,([\d.eE+-]+)")
_CAT_ROW_RE = re.compile(r"^(Below20MeV|Above20MeV|Unknown),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+),([\d.eE+-]+)")


def parse_kesplit(path):
    """Returns {category: (rawCount, fraction_of_crossings, weightedFlux,
    fraction_of_weightedFlux)} plus total_weightedFlux (of the
    neutronInelastic subset only)."""
    rows = {}
    total_wf = None
    with open(path) as f:
        for line in f:
            m = _TOTAL_WEIGHTED_FLUX_RE.match(line)
            if m:
                total_wf = float(m.group(1))
                continue
            m = _CAT_ROW_RE.match(line)
            if m:
                cat = m.group(1)
                rows[cat] = tuple(float(m.group(i)) for i in (2, 3, 4, 5))
    return rows, total_wf


def parse_phot_origin_total(path):
    with open(path) as f:
        for line in f:
            m = _TOTAL_WEIGHTED_FLUX_RE.match(line)
            if m:
                return float(m.group(1))
    return None


def load_residual_ratios():
    ratios = {}
    with open(INTERFACEDIAG_SUMMARY) as f:
        for row in csv.DictReader(f):
            if row["particle"] == "BdxPhot":
                ratios[int(row["energy_MeV"])] = float(row["G4interface_over_FLUKA_ratio"])
    return ratios


def main():
    residual_ratio = load_residual_ratios()

    print(f"{'E [MeV]':>8}  {'below20_of_nInel':>17}  {'below20_of_total':>17}  "
          f"{'residual_ratio':>14}  {'residual_overshoot':>19}")

    summary_rows = []
    for E in ENERGIES_MEV:
        kesplit_path = os.path.join(KESPLIT_DIR, f"PhotNeutronKESplit_FlukaBPE_10.5cm_{E}MeV.csv")
        origin_path = os.path.join(KESPLIT_DIR, f"PhotOrigin_FlukaBPE_10.5cm_{E}MeV.csv")

        rows, total_wf_nInel = parse_kesplit(kesplit_path)
        below_wf = rows["Below20MeV"][2]
        below_frac_of_nInel = rows["Below20MeV"][3]  # fraction_of_weightedFlux column

        total_wf_all = parse_phot_origin_total(origin_path)
        below_frac_of_total = below_wf / total_wf_all if total_wf_all else float("nan")

        ratio = residual_ratio[E]
        overshoot = ratio - 1.0

        print(f"{E:>8}  {below_frac_of_nInel:>16.1%}  {below_frac_of_total:>16.1%}  "
              f"{ratio:>14.4f}  {overshoot:>18.1%}")

        summary_rows.append({
            "energy_MeV": E,
            "below20MeV_weightedFlux": below_wf,
            "neutronInelastic_total_weightedFlux": total_wf_nInel,
            "below20MeV_fraction_of_neutronInelastic": below_frac_of_nInel,
            "total_photon_weightedFlux": total_wf_all,
            "below20MeV_fraction_of_total_photon_flux": below_frac_of_total,
            "G4interface_over_FLUKA_ratio": ratio,
            "residual_overshoot": overshoot,
        })

    out_csv = os.path.join(KESPLIT_DIR, "kesplit_vs_residual_summary.csv")
    with open(out_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary_rows[0].keys()))
        writer.writeheader()
        writer.writerows(summary_rows)
    print(f"\nSaved {out_csv}")

    # Shape check: does below20MeV fraction rank-order the same way across
    # energy as the residual overshoot? (Simple, assumption-free check for
    # 3 points: compare the ordering, not a fitted correlation.)
    below_of_total = [r["below20MeV_fraction_of_total_photon_flux"] for r in summary_rows]
    overshoot = [r["residual_overshoot"] for r in summary_rows]
    below_order = sorted(range(3), key=lambda i: below_of_total[i])
    overshoot_order = sorted(range(3), key=lambda i: overshoot[i])
    tracks = (below_order == overshoot_order)
    print(f"\nEnergy order by below20MeV-of-total fraction (low->high): "
          f"{[ENERGIES_MEV[i] for i in below_order]}")
    print(f"Energy order by residual overshoot (low->high):            "
          f"{[ENERGIES_MEV[i] for i in overshoot_order]}")
    print(f"Shapes track: {tracks}")


if __name__ == "__main__":
    main()
