#!/usr/bin/env python3
"""
analyze_photon_tail_origin.py
──────────────────────────────
Handoff 2 -- BPE >200 MeV photon tail: creator-process breakdown, 200 vs.
500 MeV, native G4 vs. G4+FLUKA-interface (PEANUT). Read-only aggregation
of PhotOriginTail_*.csv (written by SteppingAction.cc::WriteTailOriginCSV,
new instrumentation added for this handoff -- see SteppingAction.hh header
note). No new G4 runs performed by this script.

Source data:
  procdiag/BPE105/PhotOriginTail_FlukaBPE_10.5cm_<E>MeV.csv       (native)
  interfacediag/BPE105/PhotOriginTail_FlukaBPE_10.5cm_<E>MeV.csv  (interface)
  E in {200, 500}. 200 MeV points are the 10x-statistics re-run
  (5M events; the original 500k-event pass left only 14-27 raw tail
  photons total -- too thin to read a composition off of; see the
  tail_total_rawCount header field this script also reports).

Output (this directory): photon_tail_origin_comparison.csv
  code,energy_MeV,energy_bin_index,Elow_MeV,Ehigh_MeV,process_tag,category,
  rawCount,fraction_of_bin_flux,fraction_of_tail_flux
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
G4FLUKA_DIR = os.path.dirname(HERE)

SOURCES = [
    ("native",    os.path.join(G4FLUKA_DIR, "procdiag", "BPE105")),
    ("interface", os.path.join(HERE, "BPE105")),
]
ENERGIES_MEV = [200, 500]

OUT_CSV = os.path.join(HERE, "photon_tail_origin_comparison.csv")


def load_tail_csv(path):
    """Returns (header_fields: dict, rows: list[dict])."""
    header = {}
    rows = []
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("# energy_bin_index"):
                continue
            if line.startswith("#"):
                parts = line[1:].strip().split(",")
                if len(parts) >= 2:
                    header[parts[0]] = parts[1:]
                continue
            if not line.strip():
                continue
            fields = line.split(",")
            rows.append({
                "energy_bin_index": int(fields[0]),
                "Elow_GeV": float(fields[1]),
                "Ehigh_GeV": float(fields[2]),
                "category": fields[3],
                "process_tag": fields[4],
                "rawCount": float(fields[5]),
                "fraction_of_bin_flux": float(fields[6]),
                "fraction_of_tail_flux": float(fields[7]),
                "weightedFlux": float(fields[8]),
            })
    return header, rows


def main():
    out_rows = []
    print(f"{'code':10s} {'E(MeV)':>7s} {'tail_rawCount':>13s} {'tail_weightedFlux':>18s}")
    for code, srcdir in SOURCES:
        for E in ENERGIES_MEV:
            path = os.path.join(srcdir, f"PhotOriginTail_FlukaBPE_10.5cm_{E}MeV.csv")
            header, rows = load_tail_csv(path)
            total_count = float(header["tail_total_rawCount"][0])
            total_weight = float(header["tail_total_weightedFlux"][0])
            print(f"{code:10s} {E:7d} {total_count:13.0f} {total_weight:18.6e}")
            for r in rows:
                if r["process_tag"] == "None":
                    continue  # empty sub-bin, not a real process
                out_rows.append({
                    "code": code,
                    "energy_MeV": E,
                    "energy_bin_index": r["energy_bin_index"],
                    "Elow_MeV": r["Elow_GeV"] * 1000.,
                    "Ehigh_MeV": r["Ehigh_GeV"] * 1000.,
                    "process_tag": r["process_tag"],
                    "category": r["category"],
                    "rawCount": r["rawCount"],
                    "fraction_of_bin_flux": r["fraction_of_bin_flux"],
                    "fraction_of_tail_flux": r["fraction_of_tail_flux"],
                })

    with open(OUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "code", "energy_MeV", "energy_bin_index", "Elow_MeV", "Ehigh_MeV",
            "process_tag", "category", "rawCount",
            "fraction_of_bin_flux", "fraction_of_tail_flux",
        ])
        writer.writeheader()
        for row in out_rows:
            writer.writerow(row)
    print(f"\nWrote {OUT_CSV} ({len(out_rows)} rows)")


if __name__ == "__main__":
    main()
