#!/usr/bin/env python3
"""make_field_table.py -- magnetic-field table for the Geant4 beamline model,
read from the FLUKA BIB input (Daniele Calzolari's LineBuilder lattice v0.8,
bib_daniele/mucoll-mdi-simulation-lattice-0.8). See
g4fluka/phase0/CELERITAS_BIB_LOG.md (Q17, Q18).

    python3 make_field_table.py <input.inp> <out.json>

FLUKA side (manual 7.22.48 MGNCREAT, 7.22.50 MGNFIELD):
  MGNCREAT  WHAT(1) = type (1 CONSTANT, 2 DIPOLE, 4 QUADRUPOLE), WHAT(2) =
            core radius in cm (field zero outside; 0 = whole region),
            WHAT(3,4) core offsets, WHAT(5) symmetries, SDUM = name.
            Continuation: CONSTANT -> (u, v, w); otherwise azimuth (deg) and
            radius of curvature along X.
  MGNFIELD  (SDUM = field name) WHAT(1) = K (DIPOLE: T; QUADRUPOLE: T/cm;
            CONSTANT: scale), WHAT(2) = ROT-DEFI name, WHAT(3) = 0 region /
            1 lattice-region, prototype -> field / 2 lattice-region,
            replica -> field, WHAT(4..6) = region range.
  Field components in the field frame: DIPOLE (0, K, 0); QUADRUPOLE
  (K y, K x, 0) with x, y in cm; CONSTANT K (u, v, w).
  Only regions with ASSIGNMA WHAT(5) != 0 carry a field.

ROT-DEFI chains come from pyg4ometry (RecursiveRotoTranslation.to4DMatrix(),
mm), the same implementation the lattice conversion (lattice_fix/
convert_lattice.py) was validated with against FLUKA ray tracing. For
MGNFIELD WHAT(3) = 0 the matrix maps global coordinates to the field frame
(checked: IB201____2 puts the dipole centre on the design orbit, at
z = -65.70 m, x = -0.44 cm).

Output JSON: {"fields": [...], "field_regions": [...], "lattices": {...}}
with each field's 4x4 global->field matrix in mm.
"""
import json

CREDIT = ("Magnet settings from Daniele Calzolari's FLUKA BIB input (LineBuilder lattice v0.8, "
          "mucoll-mdi-simulation-lattice-0.8, CERN GitLab)")
import re
import sys

import numpy as np


def preprocess(lines):
    """FLUKA preprocessor: #define / #undef / #if / #ifdef / #else / #endif."""
    defs, out, stack = {}, [], []
    for ln in lines:
        s = ln.strip()
        if s.startswith("#"):
            w = s.split()
            d = w[0]
            if d == "#define":
                if all(stack):
                    defs[w[1]] = w[2] if len(w) > 2 else ""
            elif d == "#undef":
                if all(stack):
                    defs.pop(w[1], None)
            elif d in ("#if", "#ifdef"):
                stack.append(w[1] in defs)
            elif d == "#elif":
                stack[-1] = (not stack[-1]) and (w[1] in defs)
            elif d == "#else":
                stack[-1] = not stack[-1]
            elif d == "#endif":
                stack.pop()
            continue
        if all(stack):
            out.append(ln.rstrip("\n"))
    return out, defs


def card_fields(ln, free):
    """(keyword, [WHAT1..WHAT6], SDUM) for a fixed- or free-format card."""
    if free or ("," in ln[:12] and ln[10:11] != " " or ln.split()[0].endswith(",")) or ", " in ln:
        parts = [p.strip() for p in ln.split(",")]
        kw = parts[0]
        w = parts[1:7] + [""] * (6 - len(parts[1:7]))
        sdum = parts[7] if len(parts) > 7 else ""
        return kw, w, sdum
    kw = ln[0:10].strip()
    w = [ln[10 + 10 * i: 20 + 10 * i].strip() for i in range(6)]
    sdum = ln[70:80].strip()
    return kw, w, sdum


def num(s, default=0.0):
    s = s.strip()
    if s == "":
        return default
    return float(s.replace("D", "E").replace("d", "e"))


def subst(s, defs):
    return re.sub(r"\$(\w+)", lambda m: defs.get(m.group(1), m.group(0)), s)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    lines, defs = preprocess(open(src).readlines())

    # Region order (for ASSIGNMA ranges) and cards; FREE/FIXED toggles.
    free = False
    in_geo = False
    regions, creat, fields, assign = [], {}, [], []
    pending_creat = None
    for ln in lines:
        if not ln.strip() or ln.startswith("*") or ln.startswith("!"):
            continue
        ln = subst(ln, defs)
        head = ln.split(",")[0].split()[0] if ln.split() else ""
        if head == "GEOBEGIN":
            in_geo = True
            continue
        if head == "GEOEND":
            in_geo = False
            continue
        if in_geo:
            # region definition lines: NAME  NAZ  expression (after END of bodies)
            m = re.match(r"^([A-Za-z][A-Za-z0-9_]{0,7})\s+(\d+)\s", ln)
            if m and m.group(1) not in ("END", "LATTICE") and not ln.startswith(" "):
                regions.append(m.group(1))
            continue
        if head == "FREE":
            free = True
            continue
        if head == "FIXED":
            free = False
            continue
        kw, w, sdum = card_fields(ln, free)
        if kw == "MGNCREAT":
            if sdum == "&" or (pending_creat and w[0] == "" and sdum in ("", "&")):
                # continuation of the previous MGNCREAT
                c = creat[pending_creat]
                c["cont"] = [num(x) for x in w]
            else:
                creat[sdum] = {"type": int(num(w[0])), "core_cm": num(w[1]), "off_cm": [num(w[2]), num(w[3])],
                               "sym": int(num(w[4])), "cont": None}
                pending_creat = sdum
        elif kw == "MGNFIELD" and sdum:
            fields.append({"K": num(w[0]), "rot": w[1], "mode": int(num(w[2])), "from": w[3],
                           "to": w[4] or w[3], "step": int(num(w[5], 1)) or 1, "name": sdum})
        elif kw == "ASSIGNMA":
            assign.append({"mat": w[0], "from": w[1], "to": w[2] or w[1], "step": int(num(w[3], 1)) or 1,
                           "field": num(w[4])})

    # Field-carrying regions from ASSIGNMA WHAT(5)
    idx = {r: i for i, r in enumerate(regions)}
    field_regions = []
    for a in assign:
        if a["field"] == 0:
            continue
        if a["from"] not in idx or a["to"] not in idx:
            raise SystemExit(f"ASSIGNMA region not found: {a}")
        for i in range(idx[a["from"]], idx[a["to"]] + 1, a["step"]):
            field_regions.append(regions[i])

    # ROT-DEFI matrices via pyg4ometry (global -> field, mm)
    import pyg4ometry.fluka as fl
    reg = fl.Reader(src).getRegistry()
    rt = reg.rotoTranslations
    lattices = {}
    for name, lat in reg.latticeDict.items():
        M = lat.rotoTranslation.to4DMatrix()
        if lat.invertRotoTranslation:
            M = np.linalg.inv(M)
        lattices[name] = {"cell_to_proto_mm": M.tolist()}

    typename = {1: "CONSTANT", 2: "DIPOLE", 4: "QUADRUPOLE"}
    out_fields = []
    for f in fields:
        c = creat[f["name"]]
        t = typename.get(c["type"] % 100)
        if t is None or c["type"] >= 100:
            raise SystemExit(f"unsupported MGNCREAT type {c['type']} for {f['name']}")
        if c["sym"] != 0 or any(c["off_cm"]):
            raise SystemExit(f"symmetry/offset not implemented for {f['name']}")
        M = np.identity(4) if f["rot"] in ("", "0", "0.0") else rt[f["rot"]].to4DMatrix()
        cont = c["cont"] or [0.0] * 6
        if t != "CONSTANT" and (cont[0] != 0 or cont[1] != 0):
            raise SystemExit(f"azimuth/curvature not implemented for {f['name']}")
        targets = [f["from"]] if f["from"] == f["to"] else None
        if targets is None:
            raise SystemExit(f"region ranges in MGNFIELD not implemented: {f}")
        out_fields.append({
            "name": f["name"], "type": t, "K": f["K"], "core_cm": c["core_cm"],
            "const_dir": cont[:3] if t == "CONSTANT" else None,
            "mode": f["mode"], "target": f["from"], "rot": f["rot"],
            "global_to_field_mm": M.tolist(),
        })
    json.dump({"credit": CREDIT, "source": src, "fields": out_fields, "field_regions": field_regions,
               "lattices": lattices, "n_regions": len(regions)}, open(dst, "w"), indent=1)
    # Plain-text copy for the C++ reader (BeamlineField.cc): one FIELD line
    # per field (name type K core_mm ux uy uz target then the 3x4 global->field
    # matrix, mm, row-major) and one REGION line per field-carrying region.
    with open(dst.rsplit(".", 1)[0] + ".txt", "w") as f:
        f.write(f"# {CREDIT}\n# from {src}\n# FIELD name type K core_mm ux uy uz target m00 m01 m02 m03 m10 ... m23\n")
        for x in out_fields:
            d = x["const_dir"] or [0.0, 0.0, 0.0]
            M = np.array(x["global_to_field_mm"])[:3, :].ravel()
            f.write(f"FIELD {x['name']} {x['type']} {x['K']:.12g} {x['core_cm'] * 10:.12g} "
                    f"{d[0]:.12g} {d[1]:.12g} {d[2]:.12g} {x['target']} " + " ".join(f"{v:.15g}" for v in M) + "\n")
        for r in field_regions:
            f.write(f"REGION {r}\n")
    print(f"{len(regions)} regions, {len(out_fields)} fields, {len(field_regions)} field regions -> {dst}")
    for f in out_fields:
        M = np.array(f["global_to_field_mm"])
        origin = -M[:3, :3].T @ M[:3, 3]
        print(f"  {f['target']:9s} {f['type']:10s} K={f['K']:+.4f}  core={f['core_cm']:g} cm  mode={f['mode']}"
              f"  field origin (global, m): x={origin[0]/1000:+.5f} y={origin[1]/1000:+.3f} z={origin[2]/1000:+.3f}")


if __name__ == "__main__":
    main()
