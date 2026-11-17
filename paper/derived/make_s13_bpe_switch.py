#!/usr/bin/env python3
"""
make_s13_bpe_switch.py -- register S13 (settings step table) and the BPE
per-switch mechanism figure, prompt-tagged form (meeting-update note line 77).

Read-only: uses the already-extracted job outputs under phase0/results/ through
the phase0 readers (analyze_wave2.collect, plot_wave2.stats). Guards make it
fail instead of extracting a tarball or running a FLUKA merge, so nothing under
phase0/ is written. Outputs go next to this script.

Steps (cumulative; G4 11.4.2 + FLUKA.CERN interface, all hadrons, c0h0):
  S0  interface, Geant4 defaults otherwise      v114  allhad_c0h0_v114        all radiation scored
  S1  + NRESP71 + capture-isotope fix (PR #119)  v114p allhad_c0h0_v114p_total all radiation scored
  S2  + prompt scoring                           v114p allhad_c0h0_v114p        prompt scorers
  S3  + FLUKA photonuclear (= unified configuration, D16)
                                                 v114f allhad_c0h0_v114f        prompt scorers
  alt NRESP71, radioactive decay switched off    v114m allhad_c0h0_v114m        (the earlier "matched" arm)
No campaign separates NRESP71 from the capture fix. NRESP71 is a carbon model,
so it cannot act in W; the capture fix is expected to be negligible in BPE
(phase0/CAPTURE_ISOTOPE_BUG.md:151, untested).

Reference: FLUKA 4-5.2, flukapn_ref fluka_pn (since 2026-11-17, D16: the
wave2 + wave2_ext deck with PHOTONUC on all materials; BPE 20 cycles per point,
W 10). The 2026-11-09 tables used --ref wave2+wave2_ext --ref-cfg fluka_none
(git 4ffcdf0 has those outputs); S3 did not exist then.

    python3 make_s13_bpe_switch.py [--ref flukapn_ref --ref-cfg fluka_pn]
"""
import argparse
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE0 = HERE.parent.parent / "phase0"
sys.path.insert(0, str(PHASE0))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import analyze_wave2 as aw  # noqa: E402
import plot_wave2 as pw  # noqa: E402


# ---- read-only guards -------------------------------------------------------
def _extract_readonly(jobdir):
    out = jobdir / "extract"
    tars = list(jobdir.glob("out_*.tar.gz"))
    if not out.exists():
        return None if not tars else _fail(f"{jobdir.name}: not extracted")
    if tars and tars[0].stat().st_mtime > out.stat().st_mtime:
        _fail(f"{jobdir.name}: extract older than tarball")
    return out


def _fail(msg):
    raise RuntimeError(f"read-only guard: {msg} (would write under phase0/results)")


aw.extract = _extract_readonly
aw.pp.run_merge = lambda *a, **k: _fail(f"FLUKA merge needed: {a[2] if len(a) > 2 else a}")

# ---- arms ---------------------------------------------------------------------
STEPS = [  # id, label, campaign(s), config
    ("S0", "Interface, Geant4 defaults otherwise (all radiation scored)", "v114", "allhad_c0h0_v114"),
    ("S1", "+ NRESP71 + capture-isotope fix (all radiation scored)", "v114p", "allhad_c0h0_v114p_total"),
    ("S2", "+ prompt scoring", "v114p", "allhad_c0h0_v114p"),
    ("S3", "+ FLUKA photonuclear = unified configuration", "v114f", "allhad_c0h0_v114f"),
]
ALT = ("alt", "NRESP71, radioactive decay off (earlier matched arm)", "v114m", "allhad_c0h0_v114m")
OBS = [("BdxNeut", "neutrons exiting"), ("NeutTL_total", "neutron track length"),
       ("Edep_total", "energy deposited"), ("BdxPhot", "photons exiting"), ("BdxProt", "protons exiting")]
MATS = ("W", "BPE")

# Figure identities: FLUKA and unified per the paper convention; two step arms added.
FIG_ARMS = [
    ("S0", "Interface, Geant4 defaults", "#8c8c8c", "-."),
    ("S1", "+ NRESP71 (all radiation scored)", "#8e44ad", (0, (5, 1.5))),
    ("S3", "+ prompt scoring, FLUKA photonuclear (unified)", "#2a78d6", "-"),
]
FIG_ENERGIES = (10.0, 200.0, 1000.0)
RATIO_LIM = (0.5, 2.0)
MAX_REL_ERR = 0.25

plt.rcParams.update({
    "font.size": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.linewidth": 0.8, "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True,
    "ytick.right": True, "mathtext.fontset": "dejavusans", "savefig.dpi": 300,
})


class Data:
    def __init__(self, camps):
        self.c = {}
        for camp in sorted(camps):
            d, missing = aw.collect(camp)
            if missing:
                print(f"{camp}: {len(missing)} job(s) without usable output skipped: {missing[:4]}")
            self.c[camp] = d

    def get(self, camps, cfg, mat, e):
        return sum((self.c[x].get((mat, e, cfg), []) for x in camps.split("+")), [])


def fmt(r, e):
    if not math.isfinite(r):
        return "–"
    return f"{r:.4f} ± {e:.4f}" if math.isfinite(e) else f"{r:.4f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="flukapn_ref", help='FLUKA campaign(s), e.g. "wave2+wave2_ext"')
    ap.add_argument("--ref-cfg", default="fluka_pn", help="FLUKA config (fluka_none for wave2+wave2_ext)")
    args = ap.parse_args()
    ref = (args.ref, args.ref_cfg)
    arms = STEPS + [ALT]
    data = Data({c for _, _, cs, _ in arms for c in cs.split("+")} | set(args.ref.split("+")))

    energies = sorted({k[1] for camp in args.ref.split("+") for k in data.c[camp]
                       if k[2] == args.ref_cfg})
    rows = []
    for mat in MATS:
        for e in energies:
            den = data.get(*ref, mat, e)
            if not den:
                continue
            for o, _ in OBS:
                dm = aw.mean_err([s[o] for s, _ in den])
                for sid, lab, camps, cfg in arms:
                    num = data.get(camps, cfg, mat, e)
                    if not num:
                        continue
                    r, err = aw.ratio(aw.mean_err([s[o] for s, _ in num]), dm)
                    rows.append(dict(material=mat, energy_MeV=e, observable=o, step=sid, campaign=camps,
                                     config=cfg, n_g4=len(num), n_fluka=len(den), ratio=r, ratio_err=err))

    with open(HERE / "s13_settings_steps.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    idx = {(r["material"], r["energy_MeV"], r["observable"], r["step"]): r for r in rows}
    md = ["# S13: settings step table (interface / FLUKA)", "",
          f"Made by `paper/derived/make_s13_bpe_switch.py` (read-only, existing outputs). "
          f"FLUKA reference: `{args.ref}` `{args.ref_cfg}`. Values: ratio ± standard error "
          "(G4 seeds and FLUKA cycles). Full precision in `s13_settings_steps.csv`.", "",
          "Steps (cumulative):"]
    md += [f"- **{sid}** {lab}: `{camps}` / `{cfg}`" for sid, lab, camps, cfg in STEPS]
    md += [f"- *{ALT[0]}* {ALT[1]}: `{ALT[2]}` / `{ALT[3]}` (not cumulative; shown for comparison)", "",
           "NRESP71 cannot act in W (no carbon). The capture fix is expected to be negligible in BPE "
           "(`phase0/CAPTURE_ISOTOPE_BUG.md:151`, untested). So S0→S1 is the capture fix in W and "
           "effectively NRESP71 in BPE. S2→S3 swaps γ photonuclear to FLUKA (D16); "
           "photonuclear is ≤0.07% of the neutrons leaving the slab in neutron beams (register G8).", ""]
    cols = [s[0] for s in STEPS] + [ALT[0]]
    for mat in MATS:
        for o, oname in OBS:
            md += [f"## {mat}: {oname} (`{o}`)", "",
                   "| Beam [MeV] | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
            for e in energies:
                cells = [fmt(idx[(mat, e, o, c)]["ratio"], idx[(mat, e, o, c)]["ratio_err"])
                         if (mat, e, o, c) in idx else "–" for c in cols]
                if all(c == "–" for c in cells):
                    continue
                md.append(f"| {e:g} | " + " | ".join(cells) + " |")
            md.append("")
    (HERE / "s13_settings_steps.md").write_text("\n".join(md))
    print(f"wrote {HERE / 's13_settings_steps.csv'} and .md ({len(rows)} rows)")

    # ---- BPE per-switch figure: exit photon spectra, steps vs FLUKA ----
    cfg_of = {sid: (camps, cfg) for sid, _, camps, cfg in STEPS}
    fig = plt.figure(figsize=(7.0, 3.6))
    outer = fig.add_gridspec(1, len(FIG_ENERGIES), wspace=0.12)
    for c, e in enumerate(FIG_ENERGIES):
        inner = outer[0, c].subgridspec(2, 1, height_ratios=[2.0, 1.2], hspace=0.05)
        ax, axr = fig.add_subplot(inner[0]), None
        axr = fig.add_subplot(inner[1], sharex=ax)
        flo, fhi, fm, fe = pw.stats(data.get(*ref, "BPE", e), "spec:BdxPhot", rebin=2)
        mid = np.sqrt(flo * fhi)
        edges = np.append(flo, fhi[-1])
        ax.stairs(fm * mid, edges, color="#000000", linestyle="--", linewidth=1.1)
        top = (fm * mid).max()
        for sid, _, col, ls in FIG_ARMS:
            lo, hi, m, err = pw.stats(data.get(*cfg_of[sid], "BPE", e), "spec:BdxPhot", rebin=2)
            ax.stairs(m * mid, edges, color=col, linestyle=ls, linewidth=1.1)
            top = max(top, (m * mid).max())
            rr, re_ = pw.ratio_band((m, err), (fm, fe))
            with np.errstate(divide="ignore", invalid="ignore"):
                ok = (re_ / rr <= MAX_REL_ERR) & np.isfinite(rr)
            rr = np.where(ok, rr, np.nan)
            axr.stairs(np.clip(rr, *RATIO_LIM), edges, color=col, linestyle=ls, linewidth=1.0)
            axr.fill_between(edges, np.append(rr - re_, np.nan), np.append(rr + re_, np.nan), step="post",
                             color=col, alpha=0.18, linewidth=0)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(top * 3e-4, top * 12)
        nz = np.nonzero(fm)[0]
        ax.set_xlim(flo[nz[0]], fhi[nz[-1]] * 1.5)
        axr.axhline(1.0, color="#555555", linewidth=0.8, linestyle="--")
        axr.set_ylim(*RATIO_LIM)
        for a in (ax, axr):
            a.grid(True, which="major", color="#e8e8e8", linewidth=0.5)
            a.set_axisbelow(True)
        axr.xaxis.set_major_locator(matplotlib.ticker.LogLocator(numticks=4))
        axr.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.tick_params(labelbottom=False)
        ax.text(0.04, 0.95, f"BPE, 10.5 cm, {e:g} MeV", transform=ax.transAxes, va="top", fontsize=8)
        axr.set_xlabel("Photon energy [GeV]")
        if c == 0:
            ax.set_ylabel(r"$E\,d\Phi/dE$ [cm$^{-2}$]")
            axr.set_ylabel("G4 / FLUKA")
        else:
            ax.tick_params(labelleft=False)
            axr.tick_params(labelleft=False)
    handles = [plt.Line2D([], [], color="#000000", linestyle="--", linewidth=1.3)]
    handles += [plt.Line2D([], [], color=col, linestyle=ls, linewidth=1.3) for _, _, col, ls in FIG_ARMS]
    labels = ["FLUKA 4-5.2"] + [lab for _, lab, _, _ in FIG_ARMS]
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.07))
    for ext in ("pdf", "png"):
        fig.savefig(HERE / f"bpe_switch_photons.{ext}", bbox_inches="tight")
    print(f"wrote {HERE / 'bpe_switch_photons.pdf'}")


if __name__ == "__main__":
    main()
