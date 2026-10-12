#!/usr/bin/env python3
"""Reference plot of the natural-W neutron nonelastic cross section: G4 native (BGG),
G4+FLUKA-interface (FLUKAInelasticScatteringXS/PEANUT), and two evaluated libraries,
for citation. Data: xs_vs_evaluated.csv (built by compare_evaluated.py from xsprobe's
G4 query + IAEA-NDS ENDF-6 files in evaluated/, natural-abundance-weighted over
W-182/183/184/186 using NNDC isotopic abundances).

Evaluated-library provenance (retrieved 2026-09-25 from IAEA Nuclear Data Services,
https://www-nds.iaea.org/public/download-endf/, as ENDF-6 formatted files):
  JENDL/HE-2007 -- Japan Atomic Energy Agency's high-energy extension of JENDL,
    Kosako, K. et al. (nonelastic here = MT1-MT2; the file does not tabulate MT3).
  TENDL-2023 -- TALYS-based Evaluated Nuclear Data Library, Koning, A.J. et al.,
    PSI (MT3, tabulated directly, to 200 MeV).
Exact citation strings should be checked against each library's own documentation
before use in a publication; the file-name/version above is what was actually
retrieved and used.
"""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("xs_vs_evaluated.csv")))
E = [float(r["E_MeV"]) for r in rows]
nat = [float(r["G4native_b"]) for r in rows]
ifc = [float(r["G4interface_b"]) for r in rows]
jhe = [float(r["JENDL_HE_2007_b"]) for r in rows]
tnd = [float(r["TENDL_2023_b"]) for r in rows]

fig, (ax, axr) = plt.subplots(2, 1, figsize=(7, 6.5), sharex=True,
                               gridspec_kw={"height_ratios": [3, 1.3], "hspace": 0.08})
ax.plot(E, nat, "o-", color="tab:blue", label="G4 native (BGG)")
ax.plot(E, ifc, "o-", color="tab:purple", label="G4+FLUKA-interface (FLUKAInelasticScatteringXS)")
ax.plot(E, jhe, "s--", color="black", label="JENDL/HE-2007 (evaluated)")
ax.plot(E, tnd, "^--", color="dimgray", label="TENDL-2023 (evaluated)")
ax.set_xscale("log")
ax.set_ylabel(r"$\sigma_{nonel}$(n + $^{nat}$W)  [barn]")
ax.set_title("Neutron nonelastic cross section on natural W\nGeant4 data sets vs. evaluated libraries")
ax.legend(fontsize=8)

for y, lab, c in ((nat, "native", "tab:blue"), (ifc, "interface", "tab:purple")):
    axr.plot(E, [a / b for a, b in zip(y, jhe)], "o-", color=c, ms=4, label=f"{lab}/JENDL-HE")
    axr.plot(E, [a / b for a, b in zip(y, tnd)], "o--", color=c, ms=4, alpha=0.5, label=f"{lab}/TENDL-2023" if lab == "native" else None)
axr.axhline(1.0, color="k", lw=0.8, ls=":")
axr.set_ylabel("ratio to evaluated")
axr.set_xlabel("neutron energy [MeV]")
axr.legend(fontsize=6.5, ncol=2)
axr.text(0.01, 0.02, "no error bars: G4 values are deterministic data-set queries (xsprobe),\n"
                      "not MC; evaluated-library uncertainties not propagated here",
          transform=axr.transAxes, fontsize=6, va="bottom", style="italic", color="dimgray")

fig.tight_layout()
fig.savefig("../plots/XS_reference_W_nonelastic.png", dpi=130)
print("Saved ../plots/XS_reference_W_nonelastic.png")
