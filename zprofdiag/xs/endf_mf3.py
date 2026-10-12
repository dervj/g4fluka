"""Minimal ENDF-6 MF3 reader (TAB1 sections) for cross-section comparison."""
import numpy as np, re

def _f(s):
    s = s.strip()
    if not s: return 0.0
    m = re.match(r'^([+-]?[\d.]+)([+-]\d+)$', s)   # ENDF '1.234567+3' style
    return float(m.group(1) + 'e' + m.group(2)) if m else float(s)

def read_mf3(path):
    """returns {MT: (E[eV], sigma[b], INT-list)} for MF3"""
    secs, cur = {}, None
    lines = open(path).read().splitlines()
    i = 0
    while i < len(lines):
        L = lines[i]
        mf, mt = L[70:72].strip(), L[72:75].strip()
        if mf == '3' and mt not in ('', '0'):
            # line i is HEAD, i+1 is TAB1 CONT
            c = lines[i+1]
            nr, npts = int(c[44:55]), int(c[55:66])
            j = i + 2
            nrl = (nr + 2) // 3
            regs = []
            vals = []
            for k in range(nrl):
                vals += [int(lines[j+k][q*11:(q+1)*11]) for q in range(6) if lines[j+k][q*11:(q+1)*11].strip()]
            regs = list(zip(vals[0::2], vals[1::2]))   # (NBT, INT)
            j += nrl
            npl = (npts + 2) // 3
            xs = []
            for k in range(npl):
                ln = lines[j+k]
                xs += [_f(ln[q*11:(q+1)*11]) for q in range(6) if ln[q*11:(q+1)*11].strip()]
            E = np.array(xs[0::2]); S = np.array(xs[1::2])
            secs[int(mt)] = (E, S, regs)
            i = j + npl
            continue
        i += 1
    return secs

def interp(E, S, regs, x):
    """interpolate honouring ENDF INT laws (1 hist,2 lin-lin,3 lin-log,4 log-lin,5 log-log)"""
    x = np.atleast_1d(x); out = np.zeros_like(x, dtype=float)
    bounds = [0] + [r[0] for r in regs]
    for n, xv in enumerate(x):
        if xv < E[0] or xv > E[-1]: out[n] = np.nan; continue
        k = max(1, min(np.searchsorted(E, xv), len(E)-1))
        x0, x1, y0, y1 = E[k-1], E[k], S[k-1], S[k]
        law = next((r[1] for r in regs if k < r[0]), regs[-1][1])
        if x1 == x0: out[n] = y1
        elif law == 1: out[n] = y0
        elif law == 3: out[n] = y0 + (y1-y0)*np.log(xv/x0)/np.log(x1/x0)
        elif law == 4 and y0 > 0 and y1 > 0: out[n] = y0*(y1/y0)**((xv-x0)/(x1-x0))
        elif law == 5 and y0 > 0 and y1 > 0: out[n] = y0*(y1/y0)**(np.log(xv/x0)/np.log(x1/x0))
        else: out[n] = y0 + (y1-y0)*(xv-x0)/(x1-x0)
    return out
