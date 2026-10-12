"""Parser for FLUKA USRCOLL/USRTRACK formatted output (unit-per-detector text blocks)."""
import re

def parse_detector(path):
    """Returns (nbins, emin_GeV, emax_GeV, values[nbins]) for the (single) detector in `path`."""
    lines = open(path).read().splitlines()
    for i, l in enumerate(lines):
        if "logar. energy binning from" in l:
            m = re.search(r"from\s+([\d.E+-]+)\s+to\s+([\d.E+-]+)\s+GeV,\s+(\d+)\s+bins", l)
            emin, emax, nbins = float(m.group(1)), float(m.group(2)), int(m.group(3))
        if "Data follow" in l:
            data_start = i + 1
            break
    vals = []
    for l in lines[data_start:]:
        nums = re.findall(r"[-+]?\d+\.\d+E[-+]\d+", l)
        if not nums:
            if vals:
                break   # blank/non-data line after data has started -> end of block
            continue    # blank line before data starts (right after "Data follow")
        vals.extend(float(x) for x in nums)
        if len(vals) >= nbins:
            break
    return nbins, emin, emax, vals[:nbins]
