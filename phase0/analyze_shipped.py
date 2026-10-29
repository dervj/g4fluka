#!/usr/bin/env python3
"""
analyze_shipped.py -- the FLUKA interface's own example physics list
(G4_HP_CernFLUKAHadronInelastic_PhysicsList, flags off; build_shipped.sh,
with and without /process/had/particle_hp/use_photo_evaporation true;
campaign shipped_test, run_shipped_local.sh) vs our unified configuration
(v114u + v114u_ext) and FLUKA (wave2), at the points it was run: ratio to
FLUKA per observable, prompt scorers in both Geant4 arms.

    FLUKA_DIR=/scratch/jdervan/flukastudy/fluka4-5.2 python3 analyze_shipped.py
"""
import analyze_wave2 as aw

OBS = ["BdxNeut", "NeutTL_total", "Edep_total", "BdxPhot", "BdxProt"]
ARMS = [("shipped list", ("shipped_test",), "shipped"),
        ("shipped + PE", ("shipped_test",), "shippedpe"),
        ("unified", ("v114u", "v114u_ext"), "allhad_c0h0_v114u")]


def main():
    camps = {c: aw.collect(c)[0] for c in ("wave2", "shipped_test", "v114u", "v114u_ext")}
    points = sorted({(k[0], k[1]) for k in camps["shipped_test"]})
    print(f"{'point':>12s} {'arm':14s}" + "".join(f"{o:>18s}" for o in OBS))
    for mat, e in points:
        ref = camps["wave2"][(mat, e, "fluka_none")]
        for label, cs, cfg in ARMS:
            samples = sum((camps[c].get((mat, e, cfg), []) for c in cs), [])
            if not samples:
                continue
            cells = []
            for o in OBS:
                r, err = aw.ratio(aw.mean_err([s[o] for s, _ in samples]), aw.mean_err([s[o] for s, _ in ref]))
                cells.append(f"{r:8.3f}+-{err:<7.3f}")
            print(f"{mat + ' ' + format(e, 'g') + ' MeV':>12s} {label:14s}" + "".join(f"{c:>18s}" for c in cells)
                  + f"   ({len(samples)} seeds)")


if __name__ == "__main__":
    main()
