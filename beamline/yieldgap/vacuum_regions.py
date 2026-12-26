#!/usr/bin/env python3
"""vacuum_regions.py <fluka.inp> -- region -> material from ASSIGNMA (FLUKA preprocessing, last
assignment wins), using make_field_table.py's parser. Prints vacuum regions and whether each
carries a field (ASSIGNMA WHAT(5))."""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from make_field_table import preprocess, card_fields, num, subst
lines, defs = preprocess(open(sys.argv[1]).readlines())
free = in_geo = False; regions = []; mat = {}; fld = {}
assign = []
for ln in lines:
    if not ln.strip() or ln.startswith("*") or ln.startswith("!"): continue
    ln = subst(ln, defs); head = ln.split(",")[0].split()[0] if ln.split() else ""
    if head == "GEOBEGIN": in_geo = True; continue
    if head == "GEOEND": in_geo = False; continue
    if in_geo:
        m = re.match(r"^([A-Za-z][A-Za-z0-9_]{0,7})\s+(\d+)\s", ln)
        if m and m.group(1) not in ("END", "LATTICE") and not ln.startswith(" "): regions.append(m.group(1))
        continue
    if head == "FREE": free = True; continue
    if head == "FIXED": free = False; continue
    kw, w, sdum = card_fields(ln, free)
    if kw == "ASSIGNMA": assign.append((w[0], w[1], w[2] or w[1], int(num(w[3], 1)) or 1, num(w[4])))
idx = {r: i for i, r in enumerate(regions)}
for m_, a, b, st, f in assign:
    for i in range(idx[a], idx[b] + 1, st): mat[regions[i]] = m_; fld[regions[i]] = f
vac = [r for r in regions if mat.get(r) == "VACUUM"]
print("# Region names from Daniele Calzolari's FLUKA BIB input (LineBuilder lattice v0.8, "
      "mucoll-mdi-simulation-lattice-0.8, CERN GitLab)")
print(f"# {len(regions)} regions, {len(vac)} vacuum, {sum(1 for r in vac if fld[r])} vacuum with field flag")
for r in vac: print(r, int(fld[r] != 0))
