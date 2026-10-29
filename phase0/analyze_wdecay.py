#!/usr/bin/env python3
"""
analyze_wdecay.py -- the W prompt energy-deposit gap (W_DECAY_EDEP.md).

With RadioactiveDecay off (v114m), the G4 interface W energy deposit sits
at 0.94-0.98 of the FLUKA reference (no RADDECAY, prompt only). Local runs
(run_wdecay.sh, outputs in results/wdecay/) split this into:

  1. Capture isotope mix. Stock FTFP_BERT_HP pairs nRadCaptureHP with
     G4NeutronHPCaptureData, whose per-isotope cross section is the element
     one, so the capturing isotope follows abundance. G4 arms "capxs*" add
     G4NeutronHPCaptureXS (G4FLUKA_CAPXS=hp), which is per isotope. The
     FLUKA side is the USDRAW capture tally (fluka_prodtally/run_captally2.sh,
     target isotope from RESNUC).
  2. Decay energy. EdepTime_*.csv splits the G4 slab deposit by global time
     and counts RadioactiveDecay steps by nuclide. FLUKA arm "evrd" adds
     RADDECAY 2 + DCYSCORE -1 on EdepSlab and the USRBDX range.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_wdecay.py
Writes results/wdecay/analysis.txt.
"""
import sys

import numpy as np

import analyze_wave2 as aw
import fluka_usrbin as fu
import postprocess as pp

OUT = aw.RESULTS / "wdecay"
ENERGIES = [0.1, 200.0]
G4_ARMS = [("G4 stock (=v114)", "std"), ("G4 stock -RadDecay (=v114m)", "nordm"),
           ("G4 capXS", "capxs"), ("G4 capXS -RadDecay", "capxsnordm"),
           ("G4 PR #119", "pr119")]
FLUKA_ARMS = [("FLUKA local ref", "ref"), ("FLUKA +RADDECAY", "evrd")]
TBINS = ["lt1us", "1us-1s", "1s-1h", "gt1h"]
# capture compound nucleus A -> target isotope (natural W)
TARGET = {187: "186W", 185: "184W", 183: "182W", 184: "183W", 181: "180W"}
# captally2.f isotope classes -> target isotope
FLUKA_ISO = {1: "186W", 2: "184W", 3: "182W", 4: "183W", 5: "180W"}


def g4_dirs(e, arm):
    return [d for d in sorted((OUT / "g4").glob(f"W_{e:g}MeV_{arm}_s0[0-9]"))
            if list(d.glob("EdepTime_*.csv"))]


def edep_time(d):
    """({time bin: GeV/primary}, {nuclide: (decays/primary, mean time s)})."""
    t, dec = {}, {}
    for line in open(next(d.glob("EdepTime_*.csv"))):
        if line.startswith(("#", "kind")):
            continue
        kind, key, val, extra = line.strip().split(",")
        if kind == "edep":
            t[key] = float(val)
        else:
            dec[key] = (float(val), float(extra))
    return t, dec


def g4_capture(d):
    """(captures/primary, gamma MeV/capture, {target: (share, MeV/capture)})."""
    rows, n, eg = {}, None, None
    for line in open(next(d.glob("CaptureGammaEnergetics_*.csv"))):
        p = line.strip().split(",")
        if p[0] == "# N_events":
            n = float(p[1])
        elif p[0] == "capture_reaction_count":
            ncap = float(p[1])
        elif p[0] == "prod_gamma_energy_per_capture_MeV":
            eg = float(p[1])
        elif p[0] == "byA":
            rows[TARGET.get(int(p[1]), p[1])] = (float(p[2]), float(p[3]))
    tot = sum(c for c, _ in rows.values())
    return ncap / n, eg, {k: (c / tot, e) for k, (c, e) in rows.items()}


def fluka_capture(path):
    iso, cap, eg, nev = {}, None, None, None
    for line in open(path):
        p = line.split()
        if p[0] == "events":
            nev = float(p[1])
        elif p[0] == "captures":
            cap = float(p[1])
        elif p[0] == "capture_gamma_energy_MeV":
            eg = float(p[1])
        elif p[0] == "iso" and float(p[2]) > 0:
            iso[FLUKA_ISO.get(int(p[1]), "other")] = (float(p[2]), float(p[3]) / float(p[2]))
    return cap / nev, eg / cap, {k: (c / cap, e) for k, (c, e) in iso.items()}


def fluka_local(d):
    """Edep_total and BdxPhot per primary from one local FLUKA cycle."""
    edep = float(fu.z_projection(d / "p001_fort.21", "edep")[2].sum())
    tab = d / "phot_tab.lis"
    if not tab.exists():
        pp.run_merge("usxsuw", ["p001_fort.33"], "phot", str(d))
    r = np.asarray(pp.parse_tab_lis_1d(str(tab)))
    return {"Edep_total": edep, "BdxPhot": float(np.sum(r[:, 2] * (r[:, 1] - r[:, 0])))}


def fmt(x, e):
    return f"{x:.4f}+-{e:.4f}"


def main():
    wave2, _ = aw.collect("wave2")
    v114, _ = aw.collect("v114")
    v114m, _ = aw.collect("v114m")
    L = []
    for e in ENERGIES:
        ref = wave2[("W", e, "fluka_none")]
        fe = aw.mean_err([s["Edep_total"] for s, _ in ref])[0]
        fp = aw.mean_err([s["BdxPhot"] for s, _ in ref])[0]
        L.append(f"=== W {e:g} MeV: ratios to the wave2 FLUKA reference "
                 f"(Edep {fe:.5g} GeV, photons {fp:.4g} per primary)")
        L.append(f"{'':30}{'Edep':>18}{'photons':>18}  n")
        rows = [("grid v114", v114[("W", e, "allhad_c0h0_v114")]),
                ("grid v114m", v114m[("W", e, "allhad_c0h0_v114m")])]
        rows += [(lab, [aw.g4_sample(d)[0] for d in g4_dirs(e, arm)]) for lab, arm in G4_ARMS]
        for lab, ss in rows:
            if not ss:
                continue
            me, ee = aw.mean_err([s["Edep_total"] / fe for s, _ in ss])
            mp, ep = aw.mean_err([s["BdxPhot"] / fp for s, _ in ss])
            L.append(f"{lab:30}{fmt(me, ee):>18}{fmt(mp, ep):>18}  {len(ss)}")
        floc = {}
        for lab, arm in FLUKA_ARMS:
            d = OUT / "fluka" / f"E{e:g}_{arm}_r54321"
            if (d / "p001_fort.21").exists():
                floc[arm] = fluka_local(d)
                L.append(f"{lab:30}{floc[arm]['Edep_total'] / fe:18.4f}{floc[arm]['BdxPhot'] / fp:18.4f}  1")
        if len(floc) == 2:
            L.append(f"FLUKA evrd/ref (same seed): Edep {floc['evrd']['Edep_total'] / floc['ref']['Edep_total']:.4f}"
                     f"  photons {floc['evrd']['BdxPhot'] / floc['ref']['BdxPhot']:.4f}")
        L.append("")
        L.append("G4 slab Edep by global time, fraction of the arm's total; decays/primary by nuclide")
        for lab, arm in G4_ARMS:
            ds = g4_dirs(e, arm)
            if not ds:
                continue
            tt = [edep_time(d) for d in ds]
            tot = np.array([[t[b] for b in TBINS] for t, _ in tt])
            frac = (tot / tot.sum(axis=1, keepdims=True)).mean(axis=0)
            # <1 us is not prompt-only in 50 cm W: slow-neutron captures land
            # after 1 us even with decay off. <1 h keeps the 183mW/185mW
            # isomers (FLUKA's capture cascade emits them promptly) and drops
            # the 181W/185W/187W decays.
            L.append(f"  {lab:28}" + "  ".join(f"{b} {f:.4f}" for b, f in zip(TBINS, frac))
                     + f"   Edep/FLUKA <1us {np.mean(tot[:, 0]) / fe:.4f}"
                     + f"  <1s {np.mean(tot[:, :2].sum(axis=1)) / fe:.4f}"
                     + f"  <1h {np.mean(tot[:, :3].sum(axis=1)) / fe:.4f}"
                     + f"  >1h MeV/primary {1e3 * np.mean(tot[:, 3]):.4f}")
            dec = {}
            for _, dd in tt:
                for k, (n, tm) in dd.items():
                    dec.setdefault(k, []).append((n, tm))
            top = sorted(dec.items(), key=lambda kv: -np.mean([n for n, _ in kv[1]]))[:8]
            L.append("      " + "  ".join(f"{k} {np.sum([n for n, _ in v]) / len(ds):.4f}"
                                          f" ({np.mean([t for _, t in v]):.3g}s)" for k, v in top))
        L.append("")
        if e < 20:
            L.append("Capture isotope mix (share of captures, gamma MeV per capture)")
            caps = [("FLUKA (captally2, RESNUC)", fluka_capture(OUT / "fluka" / "captally_W_0.1MeV" / "cap.dat"))]
            for lab, arm in G4_ARMS:
                for d in g4_dirs(e, arm)[:1]:
                    caps.append((f"{lab} s01", g4_capture(d)))
            for lab, (cpp, eg, iso) in caps:
                L.append(f"  {lab:32} cap/primary {cpp:.4f}  MeV/capture {eg:.3f}  " + "  ".join(
                    f"{k} {iso[k][0]:.3f}/{iso[k][1]:.2f}" for k in ["182W", "183W", "184W", "186W"] if k in iso))
            L.append("")
    text = "\n".join(L)
    print(text)
    (OUT / "analysis.txt").write_text(text + "\n")


if __name__ == "__main__":
    sys.exit(main())
