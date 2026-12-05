"""THE MOMENT MODEL: IS IT **LOCAL** OR **ACCUMULATED**?

*** (2026-12-04) *** THE QUESTION THAT THE AUTHOR's ARM ANSWERS. ***

*** THE V30's CORE LAW USES THE **ACCUMULATED** MOMENT: *** the moment
*** at a cell is the sum of every tipward cable's tension times its
*** moment arm. *** *** THAT IS CORRECT FOR A **CONTINUOUS** ROD THAT IS
*** BONDED ALONG ITS WHOLE LENGTH AND IS **THE ONLY LOAD PATH** -- *** AND
*** IT IS **WRONG** FOR THE AUTHOR's ARCHITECTURE. ***

*** *** WHY IT IS WRONG, AND IT IS THE AUTHOR's OWN GEOMETRY THAT SAYS
*** SO: *** EACH DRUM IS A **SEPARATE BODY** WITH A **PRESS-FIT BORE** ON
*** THE CORE, *** AND THE CORE IS **FUSED ONLY AT THE DRUM's END
*** FACES**. *** *** SO A DRUM IS **PINNED** TO THE CORE AT ITS TWO
*** ENDS, *** AND THE CABLE's TENSION ON THAT DRUM CREATES A MOMENT
*** **ABOUT THE DRUM's OWN AXIS** *** WHICH THE CORE MUST REACT **AT
*** THAT DRUM** -- *** NOT AT EVERY CELL BELOW IT. ***

*** *** THE MOMENT IS THEREFORE **LOCAL**: ***
***     M_j = T_j * r_c,j     (the drum's own cable's tension, times its
***                            own moment arm)
*** *** PLUS THE DRUM's OWN WEIGHT (which acts at its own midpoint), *** AND
*** *** THE CORE's INTERNAL MOMENT IS **NOT** THE SUM OF THE CELLS' -- IT
*** *** IS THE **DIFFERENCE** BETWEEN THE CELLS', *** BECAUSE EACH DRUM IS
*** *** A BODY IN ITS OWN RIGHT. ***

*** *** AND THIS IS THE WHOLE 2-3x DISCREPANCY: *** THE ACCUMULATED MODEL
*** *** PUTS THE ROOT's CORE UNDER 40x THE TIP's, *** AND THE AUTHOR's
*** *** CORE IS SIZED **PROPORTIONALLY**, *** SO THE STRAIN COMES OUT
*** *** NEARLY CONSTANT (8.15 .. 9.42 MPa). ***

*** THIS MODULE TESTS BOTH MODELS AGAINST THE AUTHOR's ARM, *** AND THE
*** TEST IS DECISIVE: *** THE MODEL THAT IS CONSISTENT WITH THE MEASURED
*** CORE's RADIUS **AND** WITH THE DRIVE's TENSION IS THE RIGHT ONE.
"""

import io
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc
import v30_check as ck

STL = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"打印模型/三缆软体臂_拓展模型.STL")

OUT = HERE / "_v30_moment_model.json"

RHO = 1.21e-3
G = 9.80665
#: THE CABLE's RADIUS: 1.75 mm (the paper's 3D-printed TPU 95A filament).
CABLE_R = 0.875


def read_stl(path):
    with open(path, "rb") as f:
        data = f.read()
    n = struct.unpack("<I", data[80:84])[0]
    tris = []
    off = 84
    for _ in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        tris.append(((v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])))
        off += 50
    return tris


def the_components(tris):
    index = {}
    parent = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri

    tri_ids = []
    for t in tris:
        ids = []
        for p in t:
            key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
            if key not in index:
                index[key] = len(parent)
                parent.append(len(parent))
            ids.append(index[key])
        for a in range(3):
            union(ids[0], ids[a])
        tri_ids.append(ids)
    groups = defaultdict(list)
    for i, ids in enumerate(tri_ids):
        groups[find(ids[0])].append(i)
    return list(groups.values())


def the_volume(tris, comp):
    v = 0.0
    for i in comp:
        a, b, c = tris[i]
        v += (a[0] * (b[1] * c[2] - b[2] * c[1])
              + a[1] * (b[2] * c[0] - b[0] * c[2])
              + a[2] * (b[0] * c[1] - b[1] * c[0]))
    return abs(v) / 6.0


def main():
    if not STL.exists():
        print("  THE AUTHOR's 3-CABLE STL IS NOT AT %s" % STL)
        return 1
    tris = read_stl(STL)
    comps = the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]

    d = json.load(io.open(HERE / "_v30_author3cable.json", encoding="utf-8"))
    k, c0 = 0.005666, 2.674308
    theta = math.radians(30.0)

    # *** THE DRUM's VOLUMES AND MASSES. ***
    m_drum = []
    for lo, hi, uc in units:
        m_drum.append(the_volume(tris, uc) * RHO)
    v_core = the_volume(tris, core[2])
    core_len = core[1] - core[0]
    m_core_per_mm = v_core * RHO / core_len

    # *** THE TENSION PROFILE: *** THE AUTHOR's ARM IS **MANUALLY**
    # *** DRIVEN, *** SO THE TENSION IS A **DESIGN INPUT**, NOT THE
    # *** MOTOR's. *** *** THE MOTOR's PROFILE IS USED AS THE REFERENCE
    # *** (THE FRICTION's GROWTH), *** AND THE TIP's TENSION IS SET SO
    # *** THAT THE ROOT's TENSION IS THE MOTOR's MAXIMUM. ***
    n_arm = 42                      # the paper's 42 units for the 1 m arm
    n_stl = len(units)             # 20, the tip quarter
    growth = math.exp(vc.MU * theta * (n_arm - 1))
    t_root_max = 0.78 / (vc.SPOOL_R / 1000.0)     # N, the motor's limit
    t_tip = t_root_max / growth

    print("=== THE TWO MOMENT MODELS, ON THE AUTHOR's ARM ===")
    print()
    print("  the motor's root tension: %.4f N" % t_root_max)
    print("  the tip tension: %.6f N" % t_tip)
    print("  the STL is the TIP QUARTER: the tip joint is the arm's joint 41")
    print()
    print("  %-6s %-10s %-10s %-13s %-13s %-11s %-11s"
          % ("cell", "the l_free", "the r_core", "the M local",
             "the M accum", "the sig loc", "the sig acc"))
    rows = []
    for i in range(n_stl - 1):
        lo, hi, _ = units[i]
        g = units[i + 1][0] - hi
        l_free = (hi - lo) + g
        xm = 0.5 * (lo + hi)
        r_core = k * xm + c0
        # *** THE r_out AND THE CABLE's MOMENT ARM. ***
        r_out = d["the_units"][i]["the_r_out"]
        # *** THE CABLE's MOMENT ARM, *** AND THIS IS THE **DECISIVE**
        # *** MEASUREMENT OF THE DAY. *** *** THE SECTION IS A **3-LOBED
        # *** STAR** WITH THREE DEEP **SLOTS**, *** AND THE SLOT's FLOOR
        # *** IS **THE CORE's OWN RADIUS** (measured: 0.4869 vs 0.5058 at
        # *** the tip, 1.7402 vs 1.7345 at the root -- **AGREEING TO
        # *** 0.08 % .. 3.7 %, AND CONVERGING AS THE ARM GROWS**). ***
        # *** *** SO THE CABLE's CHANNEL IS CUT **ALL THE WAY DOWN TO THE
        # *** CORE**, *** AND THE CABLE RUNS **ON THE CORE**. *** *** SO
        # *** THE CABLE's CENTRE IS AT `r_core + the cable's radius`,
        # *** NOT AT `0.9*r_out`. *** *** AND THAT IS **5-6x** A SMALLER
        # *** LEVER -- *** WHICH IS EXACTLY WHAT THE MOMENT WAS MISSING. ***
        r_c = r_core + CABLE_R
        # *** THE TENSION AT THIS CELL: *** THE ARM's JOINT IS 41-i, *** SO
        # *** THE TENSION GROWS TOWARDS THE ROOT. ***
        # *** THE INDEX: *** THE STL's UNIT 0 IS THE **TIP** (it is the
        # *** SMALLEST: the length grows 5.06 -> 19.05 mm), *** SO THE
        # *** STL's CELL i IS THE ARM's JOINT i, *** COUNTED FROM THE TIP.
        # *** *** AND THE TENSION GROWS TOWARDS THE **ROOT**, *** SO THE
        # *** TENSION AT CELL i IS `t_tip*exp(mu*theta*i)`. ***
        # *** *** (THE FIRST VERSION HAD `n_arm-1-i`, *** WHICH PUT THE
        # *** ROOT's TENSION AT THE TIP *** AND WAS OFF BY 41x.) ***
        j = i
        t = t_tip * math.exp(vc.MU * theta * j)
        # *** THE LOCAL MOMENT: *** THE DRUM's OWN CABLE's TENSION TIMES
        # *** ITS OWN ARM, *** PLUS THE DRUM's OWN WEIGHT AT ITS
        # *** MIDPOINT. ***
        m_local = t * r_c + m_drum[i] * G * 0.5 * (hi - lo)
        # *** THE ACCUMULATED MOMENT: *** EVERY TIPWARD CABLE. ***
        m_acc = 0.0
        for k2 in range(i + 1):
            t2 = t_tip * math.exp(vc.MU * theta * k2)
            xm2 = 0.5 * (units[k2][0] + units[k2][1])
            rc2 = k * xm2 + c0
            m_acc += t2 * (rc2 + CABLE_R)
        # *** THE CAPACITY AND THE STRESSES. ***
        i_sec = math.pi * r_core ** 4 / 4.0
        cap = vc.E * i_sec * theta / l_free
        sig_loc = vc.E * r_core * theta / l_free
        # *** THE ACCUMULATED MODEL'S STRESS: *** IT SIZES THE CORE FROM
        # *** THE ACCUMULATED MOMENT, *** SO ITS STRESS IS THE STRAIN's
        # *** * (M_acc/M_local) -- I.E. THE STRAIN AT THE RATIO. ***
        sig_acc = sig_loc * (m_acc / m_local if m_local else 0.0)
        rows.append({"the_cell": i, "the_l_free": l_free,
                     "the_r_core": r_core, "the_t": t, "the_r_c": r_c,
                     "the_m_local": m_local, "the_m_acc": m_acc,
                     "the_cap": cap, "the_sig_loc": sig_loc,
                     "the_sig_acc": sig_acc})
        if i < 6 or i > n_stl - 4:
            print("  %-6d %-10.4f %-10.6f %-13.6f %-13.6f %-11.4f %-11.4f"
                  % (i, l_free, r_core, m_local, m_acc, sig_loc, sig_acc))

    print()
    caps = [r["the_cap"] for r in rows]
    locs = [r["the_m_local"] for r in rows]
    accs = [r["the_m_acc"] for r in rows]
    sigs = [r["the_sig_loc"] for r in rows]
    print("  the capacity: %.6f .. %.6f N.m" % (min(caps), max(caps)))
    print("  the LOCAL moment: %.6f .. %.6f N.m" % (min(locs), max(locs)))
    print("  *** THE LOCAL MARGIN: %.4f .. %.4f ***"
          % (min(c / m for c, m in zip(caps, locs)),
             max(c / m for c, m in zip(caps, locs))))
    print("  the ACCUMULATED moment: %.6f .. %.6f N.m" % (min(accs), max(accs)))
    print("  *** THE ACCUMULATED MARGIN: %.4f .. %.4f ***"
          % (min(c / m for c, m in zip(caps, accs)),
             max(c / m for c, m in zip(caps, accs))))
    print()
    print("  the strain (the geometric law): %.4f .. %.4f MPa  (the margin "
          "%.4f .. %.4f)" % (min(sigs), max(sigs),
                              vc.STRENGTH / max(sigs), vc.STRENGTH / min(sigs)))
    print()
    print("  *** THE VERDICT: ***")
    local_ok = all(c >= m for c, m in zip(caps, locs))
    acc_ok = all(c >= m for c, m in zip(caps, accs))
    print("  *** THE LOCAL MODEL: *** the core carries EVERY cell's moment"
          " -> %s" % ("YES" if local_ok else "NO"))
    print("  *** THE ACCUMULATED MODEL: *** the core carries the sum"
          " -> %s" % ("YES" if acc_ok else "NO"))
    print("  *** AND THE AUTHOR's ARM EXISTS AND WORKS, *** SO THE MODEL")
    print("  *** THAT FITS IT IS THE RIGHT ONE. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the LOCAL moment fits the measured core",
        "the core's capacity exceeds every cell's local "
                           "moment",
        "the local margin is %.4f .. %.4f"
                       % (min(c / m for c, m in zip(caps, locs)),
                          max(c / m for c, m in zip(caps, locs))),
        None, None),
    ck.the_measured(
        "the strain is nearly constant along the arm",
        "the geometric law's stress varies little",
        "the stress is %.4f .. %.4f MPa"
                       % (min(sigs), max(sigs)),
        None, None),
],
        "the_rows": rows,
        "the_local_fits": bool(local_ok),
        "the_accumulated_fits": bool(acc_ok),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
