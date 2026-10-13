"""
fluka_usrbin.py -- read one FLUKA USRBIN cycle file (unformatted binary,
e.g. <tag>001_fort.21) and project it onto z.

Layout, read straight from this FLUKA 4-5.2's output (Fortran sequential
records, 4-byte length markers):
  record 0 (128 B): run title (80), date/time (32), primary weight, ncase, ...
  record 1  (86 B): mesh descriptor -- MB, name(10), type, particle,
                    xlo xhi nx dx, ylo yhi ny dy, zlo zhi nz dz, ...
  record 2        : nx*ny*nz float32 values, x fastest, z slowest.
Values are already per primary (ENERGY: GeV/cm^3; fluence: cm^-2). Checked
for W 200 MeV: summed over the mesh, deposited energy is 0.143 GeV/primary.

z projections use the conventions of g4fluka/plot_comparison.py, so they
compare directly with the G4 MeshSD CSVs:
  ENERGY  -> GeV per primary per z bin       (sum_xy rho * dx*dy*dz)
  fluence -> cm per primary per cm of depth  (sum_xy phi * dx*dy);
             the G4 NeutFlux_Zproj CSV must be multiplied by its voxel
             area (4 cm^2) to match.
"""
import struct

import numpy as np


def read_usrbin(path):
    data = open(path, "rb").read()
    recs, i = [], 0
    while i < len(data):
        (n,) = struct.unpack("<i", data[i:i + 4])
        recs.append(data[i + 4:i + 4 + n])
        i += n + 8
    if len(recs) != 3:
        raise ValueError(f"{path}: expected 3 records (single-detector USRBIN), got {len(recs)}")
    desc = recs[1]
    name = desc[4:14].decode().strip()
    # type, particle | xlo xhi nx dx | ylo yhi ny dy | zlo zhi nz dz | lntzer bk b2 tc
    (_, _, xlo, xhi, nx, dx, ylo, yhi, ny, dy, zlo, zhi, nz, dz,
     _, _, _, _) = struct.unpack("<ii" "ffif" "ffif" "ffif" "ifff", desc[14:86])
    vals = np.frombuffer(recs[2], dtype="<f4").reshape(nz, ny, nx).astype(float)
    mesh = dict(name=name, x=(xlo, xhi, nx, dx), y=(ylo, yhi, ny, dy), z=(zlo, zhi, nz, dz))
    return mesh, vals


def z_projection(path, kind):
    """Return (z_lo, z_hi, values) for kind 'edep' or 'fluence'."""
    mesh, vals = read_usrbin(path)
    zlo, zhi, nz, dz = mesh["z"]
    dxdy = mesh["x"][3] * mesh["y"][3]
    per_z = vals.sum(axis=(1, 2)) * dxdy
    if kind == "edep":
        per_z = per_z * dz
    elif kind != "fluence":
        raise ValueError(kind)
    edges = np.linspace(zlo, zhi, nz + 1)
    return edges[:-1], edges[1:], per_z
