#!/usr/bin/env python3
"""analyze_ceilv100.py -- fraction of the Celeritas speed-up ceiling reached on a V100, with the
ceiling measured on the same node (CELERITAS_BIB_LOG.md Q16 follow-up).

Campaign ceilv100 (jobs/ceilv100_gpu.txt): gamma 200 MeV on W 50 cm, FLUKA 100 keV cuts, no slab
mesh. Passes per job, back to back on one node: g4 (plain G4 + interface), g4 k6 (router mimic:
sub-threshold e+-/gamma killed, i.e. the CPU-resident work), gpu (Celeritas, T = 6 MeV), g4 again
(node drift check). Time = warm wall seconds per primary from the [timing] line (1-core slots).
ceiling = g4/k6, speed-up = g4/gpu, fraction = speed-up/ceiling.

    python3 analyze_ceilv100.py [results/ceilv100]
"""
import glob, math, os, re, sys, tarfile

d = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "ceilv100")
TIM = re.compile(r"\[timing\] event_loop .*warm_nevents=(\d+) .*warm_wall_s=([\d.]+) primaries_per_event=(\d+)")


def per_primary(text):
    m = TIM.search(text)
    return float(m.group(2)) / (int(m.group(1)) * int(m.group(3))) * 1e3 if m else math.nan  # ms


rows = []
for tgz in sorted(glob.glob(os.path.join(d, "*", "out_*.tar.gz"))):
    t = {}
    gpu = cpu = "?"
    with tarfile.open(tgz) as tf:
        for m in tf.getmembers():
            if m.name.endswith("/g4.log"):
                t[m.name.split("/")[1]] = per_primary(tf.extractfile(m).read().decode(errors="replace"))
            elif m.name == "provenance.txt":
                p = tf.extractfile(m).read().decode(errors="replace")
                gpu = next((l.split(",")[0] for l in p.splitlines() if "Tesla" in l or "NVIDIA" in l), "?")
                cpu = next((l.split(":", 1)[1].strip() for l in p.splitlines() if l.startswith("model name")), "?")
    g4a, g4b = t.get("g4_pe100_c100_nomesh", math.nan), t.get("g4_pe100_c100_nomesh_n200", math.nan)
    k6, gp = t.get("g4_pe100_c100_nomesh_k6", math.nan), t.get("gpu_pe1000_r6_c100_nomesh", math.nan)
    g4 = (g4a + g4b) / 2 if not math.isnan(g4b) else g4a
    rows.append((os.path.basename(os.path.dirname(tgz)), gpu, cpu, g4a, g4b, k6, gp, g4 / k6, g4 / gp))

print(f"{'job':11s} {'GPU':22s} {'g4 ms':>7s} {'g4 again':>8s} {'k6 ms':>7s} {'gpu ms':>7s} {'ceiling':>8s} {'speed-up':>8s} {'fraction':>8s}")
for r in rows:
    print(f"{r[0]:11s} {r[1][:22]:22s} {r[3]:7.3f} {r[4]:8.3f} {r[5]:7.3f} {r[6]:7.3f} {r[7]:8.2f} {r[8]:8.2f} {r[8] / r[7]:8.1%}")
if rows:
    print("CPUs:", sorted({r[2] for r in rows}))
    fr = [r[8] / r[7] for r in rows if not math.isnan(r[8] / r[7])]
    if fr:
        m = sum(fr) / len(fr)
        sd = math.sqrt(sum((x - m) ** 2 for x in fr) / (len(fr) - 1)) if len(fr) > 1 else math.nan
        print(f"fraction of ceiling: mean {m:.1%} +- {sd / math.sqrt(len(fr)):.1%} (sem, {len(fr)} jobs); "
              f"ceiling mean {sum(r[7] for r in rows) / len(rows):.2f}, speed-up mean {sum(r[8] for r in rows) / len(rows):.2f}")
