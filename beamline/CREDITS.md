# Credits: Daniele Calzolari's BIB package

The beamline studies here build on Daniele Calzolari's muon-collider BIB
simulation package, `mucoll-mdi-simulation-lattice-0.8` (CERN GitLab, not
public): the FLUKA production input for the LineBuilder lattice v0.8, its
muon-decay source routine, the DET_LAT scoring routine, and the beam
trajectory file `TRAJb.dat`.

None of his files are in this repo. Copy them in from his package where needed
(see `.gitignore`); `make_fluka_inputs.py` rebuilds our FLUKA inputs from his
`fluka_inputs/lattice_v_0p8_EU_BIB_.inp`.

What in this repo comes from his work:

| File | What is his |
|---|---|
| `../include/BibSource.hh`, `../src/BibSource.cc` | Geant4 port of his source routine `source_linopt_muondec_v0.f`: sampling algorithm and default beam settings |
| `yieldgap/mgdraw_detlat.f`, `fluka_bib_timing/mgdraw_detlat.f`, `yieldgap/mgdraw_origin.f` | DET_LAT entry scoring adapted from his `mgdraw_in_noz_area.f` |
| `yieldgap/mgdraw_firsthit.f` | Structure follows his `mgdraw_in_noz_area.f` |
| `yieldgap/source_list.f` | Stack initialisation and age convention from his source routine |
| `field_table.txt`, `field_table.json` | Magnet settings from his FLUKA input (via `make_field_table.py`) |
| `yieldgap/vacuum_regions.txt` | Region names from his FLUKA input (via `yieldgap/vacuum_regions.py`) |
| `yieldgap/prim_hot.csv`, `prim_hot6k.csv`, `prim_cold.csv`, `prim_d438x20.csv` | Muon decays sampled from his `TRAJb.dat` with `BibSource` (seed 20261201; `ospool/README.md`) |
| `make_fluka_inputs.py`, `yieldgap/make_inputs.py` | Edits to his FLUKA input (the input itself is not here) |

The FLUKA routines also need his `part_info.inc` and `usrglo.f`.
