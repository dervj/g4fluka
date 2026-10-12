#!/usr/bin/env python3
"""Render slab_neutron.inp.template with USRCOLL + USRTRACK cards added for NEUTRON
in SLABREG, to extract FLUKA's own total (elastic+inelastic+capture) macroscopic
cross section via Sigma_tot(E) = collision-density-fluence(E) / track-length-
fluence(E) (standard FLUKA collision-estimator identity; both cards normalise by
the same region volume, so the ratio is unit-consistent regardless of the volume
value chosen). Logarithmic bins from 20 MeV (our band floor) to just above the
beam energy. Formatted output: USRCOLL -> fort.51, USRTRACK -> fort.52.
"""
import re, sys

def fnum(x):
    if isinstance(x, str):
        return x
    return f"{x:.6g}"

def field(x, w=10):
    return f"{fnum(x):>{w}}"

def card(keyword, whats, sdum=""):
    body = f"{keyword:<10}" + "".join(field(w) for w in whats)
    body = f"{body:<70}"
    return body + f"{sdum:>10}"

def make(E_MeV, thick_cm, material, nprimary, seed, out_path):
    T = open("/scratch/jdervan/flukastudy/fluka_reference/input/slab_neutron.inp.template").read()
    egev = E_MeV / 1000.0
    T = T.replace("@THICK@", str(thick_cm)).replace("@MATERIAL@", f"{material:>10}")
    T = T.replace("@BEAM_E@", field(-egev)).replace("@NPRIMARY@", field(nprimary))
    vol = 200.0 * 200.0 * thick_cm
    emax = egev * 1.05
    cards = "\n".join([
        card("USRCOLL", [-1.0, "NEUTRON", 51.0, "SLABREG", vol, 60.0], sdum="NCollW"),
        card("USRCOLL", [emax, 0.02, 0.0, 0.0, 0.0, 0.0], sdum="&"),
        card("USRTRACK", [-1.0, "NEUTRON", 52.0, "SLABREG", vol, 60.0], sdum="NTrkW"),
        card("USRTRACK", [emax, 0.02, 0.0, 0.0, 0.0, 0.0], sdum="&"),
        card("RANDOMIZ", [1.0, seed]),
    ])
    # Only the real START card (start of line, in the actual card section) -- not
    # any mention of "START" inside the template's header comment block.
    T, n = re.subn(r"(?m)^START ", cards + "\nSTART ", T, count=1)
    assert n == 1, "did not find START card to anchor before"
    open(out_path, "w").write(T)

if __name__ == "__main__":
    E, thick, mat, nprim, seed, out = sys.argv[1:7]
    make(float(E), float(thick), mat, int(nprim), int(seed), out)
