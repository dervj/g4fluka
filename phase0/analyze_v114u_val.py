#!/usr/bin/env python3
"""
analyze_v114u_val.py -- local validation of the unified matched configuration
allhad_c0h0_v114u (interface, NRESP71, per-isotope capture cross section,
RadioactiveDecay ON; prompt-only observables from the decay-type tagged
*Prompt_*.csv scorers, totals from the usual ones; W_DECAY_EDEP.md).

Pass criteria, fixed before the runs (2026-10-27):
  BPE 10, 200 MeV  prompt photons reproduce v114m (decay off) within errors
  W 0.1 MeV        prompt energy deposited ~0.998 of FLUKA (the 1 h time-cut
                   result of run_wdecay.sh); total / FLUKA RADDECAY ~1.003
  W 200 MeV        prompt energy deposited 0.98-0.99; total / FLUKA RADDECAY ~0.989
  all              prompt neutrons and neutron track length equal the totals

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_v114u_val.py
Writes results/v114u_val/analysis.txt.
"""
import sys

import numpy as np

import analyze_wave2 as aw
import analyze_wdecay as awd

CAMPAIGN = "v114u_val"
POINTS = [("BPE", 10.0), ("BPE", 200.0), ("W", 0.1), ("W", 200.0)]
OBS = ["Edep_total", "BdxPhot", "BdxNeut", "NeutTL_total", "BdxElec"]


def bdx_total(path):
    a = np.loadtxt(path, delimiter=",", comments="#")
    return float(np.sum(a[:, 2] * (a[:, 1] - a[:, 0])))


def prompt_sample(ex):
    """Prompt-only scalars from one v114u job (same conventions as aw.g4_sample)."""
    s = {o: bdx_total(aw.one(ex, f"{o}Prompt_*.csv")) for o in aw.BDX}
    s["Edep_total"] = float(np.loadtxt(aw.one(ex, "EdepPrompt_Zproj_*.csv"), delimiter=",", comments="#")[:, 2].sum())
    n = np.loadtxt(aw.one(ex, "NeutFluxPrompt_Zproj_*.csv"), delimiter=",", comments="#")
    s["NeutTL_total"] = float(np.sum(n[:, 2] * aw.G4_NEUT_VOXEL_AREA * (n[:, 1] - n[:, 0])))
    return s


def fluka_obs(d):
    """Photons (and energy deposit, if the USRBIN was kept) from one local FLUKA cycle."""
    if (d / "p001_fort.21").exists():
        return awd.fluka_local(d)
    tab = d / "phot_tab.lis"
    if not tab.exists():
        awd.pp.run_merge("usxsuw", ["p001_fort.33"], "phot", str(d))
    r = np.asarray(awd.pp.parse_tab_lis_1d(str(tab)))
    return {"BdxPhot": float(np.sum(r[:, 2] * (r[:, 1] - r[:, 0])))}


def fluka_raddecay(mat, e):
    """Local FLUKA RADDECAY run and its same-seed ref, if one exists."""
    for base in (aw.RESULTS / "wdecay" / "fluka" / f"E{e:g}_{{}}_r54321",
                 aw.RESULTS / "bpe_shared" / "fluka" / f"E{e:g}_{{}}"):
        if mat == "BPE" and "wdecay" in str(base):
            continue
        if mat == "W" and "bpe_shared" in str(base):
            continue
        d_ev, d_ref = (base.parent / base.name.format(a) for a in ("evrd", "ref"))
        if (d_ev / "p001_fort.33").exists() and (d_ref / "p001_fort.33").exists():
            return fluka_obs(d_ev), fluka_obs(d_ref)
    return None


def fmt(m, e):
    return f"{m:.4f}+-{e:.4f}" if np.isfinite(m) else "--"


def main():
    np.seterr(divide="ignore", invalid="ignore")
    wave2, _ = aw.collect("wave2")
    v114, _ = aw.collect("v114")
    v114m, _ = aw.collect("v114m")
    val, missing = aw.collect(CAMPAIGN)
    L = [f"Unified configuration validation ({CAMPAIGN}); ratios to the wave2 FLUKA reference (prompt only)."]
    if missing:
        L.append(f"missing outputs: {missing}")
    for mat, e in POINTS:
        ref = wave2[(mat, e, "fluka_none")]
        f = {o: np.float64(aw.mean_err([s[o] for s, _ in ref])[0]) for o in OBS}  # 0 -> nan, not an error
        dirs = sorted((aw.RESULTS / CAMPAIGN).glob(f"g4_allhad_c0h0_v114u_{mat}_{e:g}MeV_s*"))
        prompt = [prompt_sample(ex) for d in dirs if (ex := aw.extract(d)) is not None]
        rows = [("v114 default (decay on, total)", [s for s, _ in v114.get((mat, e, "allhad_c0h0_v114"), [])]),
                ("v114m (decay off)", [s for s, _ in v114m.get((mat, e, "allhad_c0h0_v114m"), [])]),
                ("v114u total (decay on)", [s for s, _ in val.get((mat, e, "allhad_c0h0_v114u_total"), [])]),
                ("v114u PROMPT", prompt)]
        L.append("")
        L.append(f"=== {mat} {e:g} MeV")
        L.append(f"{'':34}" + "".join(f"{o:>18}" for o in OBS) + "   n")
        for lab, ss in rows:
            if not ss:
                continue
            L.append(f"{lab:34}" + "".join(
                f"{fmt(*aw.mean_err([s[o] / f[o] for s in ss])):>18}" for o in OBS) + f"   {len(ss)}")
        tot = [s for s, _ in val.get((mat, e, "allhad_c0h0_v114u_total"), [])]
        if tot and prompt:
            L.append("  delayed share of v114u total: " + "  ".join(
                f"{o} {1 - np.mean([p[o] for p in prompt]) / np.mean([t[o] for t in tot]):.4f}" for o in OBS))
        fr = fluka_raddecay(mat, e)
        if fr and tot:
            ev, rf = fr
            # bpe_shared's RADDECAY arm had DCYSCORE on the USRBDX only, so
            # its energy deposit excludes decay: photons only for BPE
            for o in (("BdxPhot",) if mat == "BPE" else ("Edep_total", "BdxPhot")):
                # FLUKA decay-on = reference x (local RADDECAY / same-seed local ref)
                fev = f[o] * ev[o] / rf[o]
                L.append(f"  v114u total / FLUKA RADDECAY, {o}: {fmt(*aw.mean_err([s[o] / fev for s in tot]))}"
                         f"  (FLUKA RADDECAY/ref {ev[o] / rf[o]:.4f})")
    text = "\n".join(L)
    print(text)
    (aw.RESULTS / CAMPAIGN / "analysis.txt").write_text(text + "\n")


if __name__ == "__main__":
    sys.exit(main())
