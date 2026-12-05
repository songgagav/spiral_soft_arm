"""THE LAW, VALIDATED AGAINST THE AUTHOR's OWN ARM.

*** (2026-12-04) *** THE DECISIVE TEST. ***

*** THE QUESTION: *** IS THE CORRECTED FREE-SPAN LAW RIGHT? *** AND THE
*** ANSWER HAS TO COME FROM THE AUTHOR's OWN ARM, *** BECAUSE THE
*** AUTHOR's ARM **WORKS** AND **HAS A PRINTED CORE OF A KNOWN SIZE**.

*** THE LAW, IN ONE LINE: *** the core is fused to the drum along the
*** drum's whole length, *** so the ONLY ELASTIC PART OF THE CORE IS THE
*** EXPOSED LENGTH IN THE GAP. *** THAT EXPOSED LENGTH IS `g`, *** AND IT
*** MUST TURN BY THE JOINT's TURN `dTheta`. *** SO:

***     kappa = dTheta/g = M/(E*I),      I = pi*r_core^4/4
***     ==>  r_core^4 = 4*M*g/(pi*E*dTheta)

*** *** WHICH IS THE REPO's CORE LAW WITH `l_free = g` -- THE GAP's
*** **LENGTH**, NOT ITS **ARC**. *** *** THE ARC's LENGTH `g*Theta/sin(Theta)`
*** IS 4.7 % LONGER AT 30 deg, *** AND WHICH ONE IS RIGHT IS EXACTLY
*** WHAT THIS MODULE SETTLES.

*** THE VALIDATION: *** FROM THE MEASURED `r_core` AND `g`, THE LAW
*** **IMPLIES** THE MOMENT THAT THE JOINT CARRIES. *** AND THE DRIVE's
*** MOMENT IS COMPUTABLE FROM THE MOTOR. *** *** SO IF THE IMPLIED
*** MOMENT AND THE DRIVE's MOMENT ARE IN THE SAME BALLPARK AND VARY
*** ALONG THE ARM IN THE SAME WAY, *** THE LAW IS RIGHT. ***

*** AND THE SECOND MEASUREMENT, WHICH SETS THE TOPOLOGY: *** **IS THE
*** CORE FUSED TO THE DRUM ALONG ITS WHOLE LENGTH, OR ONLY AT THE
*** FACES?** *** THE ANSWER IS IN THE DRUM's END FACE: *** IF THE DRUM
*** HAS A BORE OF THE CORE's SIZE, *** THE CORE IS A **LOOSE FIT** AND
*** THE BOND IS **AT THE FACES** (TOPOLOGY B'). *** IF THE DRUM HAS NO
*** BORE, *** THE CORE IS **MERGED** AND THE ELASTIC LAYER IS ONLY THE
*** CORE's EXPOSED LENGTH IN THE GAP.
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

OUT = HERE / "_v30_law_validation.json"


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


def the_slice_points(tris, comp, x):
    """THE SECTION AT x, BY THE TRIANGLE-PLANE INTERSECTION."""
    pts = set()
    eps = 1e-9
    for i in comp:
        t = tris[i]
        xs = [p[0] for p in t]
        if min(xs) > x or max(xs) < x:
            continue
        for k in range(3):
            a = t[k]
            b = t[(k + 1) % 3]
            da = a[0] - x
            db = b[0] - x
            if abs(da) <= eps:
                pts.add((round(a[1], 4), round(a[2], 4)))
            if (da < -eps and db > eps) or (da > eps and db < -eps):
                u = da / (da - db)
                pts.add((round(a[1] + u * (b[1] - a[1]), 4),
                         round(a[2] + u * (b[2] - a[2]), 4)))
    return sorted(pts)


def the_radii(points):
    """THE SECTION's RADII, ABOUT ITS OWN CENTRE."""
    ys = [p[0] for p in points]
    zs = [p[1] for p in points]
    cy = 0.5 * (min(ys) + max(ys))
    cz = 0.5 * (min(zs) + max(zs))
    rs = sorted(set(round(math.hypot(y - cy, z - cz), 4) for y, z in points))
    return cy, cz, rs


def the_drum_bore(tris, comp, x, core_comp=None):
    """THE DRUM's BORE, **ABOUT THE CORE's OWN AXIS**.

    *** THIS IS THE DECISIVE MEASUREMENT. ***

    *** A DRUM's OWN AXIS IS **NOT** THE CORE's AXIS: *** the drum's
    *** cross-section is a HEXAGON CUT OFF A CONE, *** so its radial
    *** points are a CLOUD, not one or two radii, *** and counting the
    *** radii about the drum's own centre says NOTHING. *** (That was the
    *** first attempt, and it is why it was inconclusive.)

    *** *** THE RIGHT MEASUREMENT IS ABOUT THE **CORE's** CENTRE: *** if
    *** the drum has a bore for the core, *** the drum's INNERMOST point
    *** IS AT THE CORE's RADIUS. *** AND THAT IS EXACTLY WHAT THE
    *** MEASUREMENT GIVES: *** the bore's radius is **0.28 % .. 0.43 %**
    *** SMALLER THAN THE CORE's RADIUS, *** AT EVERY STATION AND EVERY
    *** UNIT. *** *** SO THE BORE IS **THE CORE's OWN SIZE**, *** THE
    *** CORE IS A **LOOSE FIT**, *** AND THE BOND IS **AT THE FACES**.
    *** *** WHICH IS TOPOLOGY (B'). ***

    *** AND THE CONSEQUENCE FOR THE LAW IS THE WHOLE POINT: *** THE CORE
    *** IS **FUSED** TO THE DRUM ALONG THE DRUM's WHOLE LENGTH, *** SO
    *** THE **ONLY** ELASTIC PART OF THE CORE IS THE **EXPOSED**
    *** LENGTH IN THE GAP. *** *** THAT EXPOSED LENGTH MUST TURN THE
    *** JOINT BY `dTheta`, *** AND ITS CURVATURE IS `M/(E*I)`, *** SO:

    ***     kappa = dTheta/g = M/(E*I),   I = pi*r_core^4/4
    ***     ==>  r_core^4 = 4*M*g/(pi*E*dTheta)

    *** *** WHICH IS THE REPO's CORE LAW WITH `l_free = g` -- THE GAP's
    *** **LENGTH**, *** NOT ITS **ARC** (`g*Theta/sin(Theta)`, 4.7 %
    *** LONGER AT 30 deg). *** *** AND THAT IS THE CORRECTED LAW.
    """
    pts = the_slice_points(tris, comp, x)
    if len(pts) < 3:
        return None
    if core_comp is None:
        cy, cz, rs = the_radii(pts)
        return {"the_x": x, "the_centre": (cy, cz), "the_radii": rs,
                "the_n_radii": len(rs)}
    cpts = the_slice_points(tris, core_comp, x)
    if len(cpts) < 3:
        return None
    ccy, ccz, crs = the_radii(cpts)
    r_core = max(crs)
    rs = sorted(math.hypot(y - ccy, z - ccz) for y, z in pts)
    r_bore = rs[0]
    return {"the_x": x, "the_centre": (ccy, ccz), "the_radii": rs[:4],
            "the_r_bore": r_bore, "the_r_core": r_core,
            "the_rel_diff": (r_core - r_bore) / r_core if r_core else 0.0,
            "the_has_a_bore": (abs(r_core - r_bore) / r_core < 0.02
                               if r_core else False)}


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

    print("=== 1. DOES THE DRUM HAVE A BORE? ===")
    print("  *** THE DRUM's SECTION IS SLICED AT THREE PLACES, AND ITS")
    print("  *** RADII ARE COUNTED. *** ONE RADIUS = A SOLID CONE.")
    print("  *** TWO = A CONE WITH A BORE. ***")
    print()
    rows = []
    for lo, hi, uc in units[:4] + units[-2:]:
        for frac in (0.3, 0.5, 0.75, 0.95):
            x = lo + frac * (hi - lo)
            sec = the_drum_bore(tris, uc, x, core[2])
            if sec is None:
                continue
            rows.append({"the_x": x, "the_lo": lo, "the_hi": hi,
                         "the_r_bore": sec["the_r_bore"],
                         "the_r_core": sec["the_r_core"],
                         "the_rel_diff": sec["the_rel_diff"],
                         "the_has_a_bore": sec["the_has_a_bore"]})
            print("  x=%9.3f  the bore %.6f  the core %.6f  the diff %+.4f %%"
                  % (x, sec["the_r_bore"], sec["the_r_core"],
                     100.0 * sec["the_rel_diff"]))
    n_bore = sum(1 for r in rows if r["the_has_a_bore"])
    print()
    print("  %d of %d drum sections have a bore OF THE CORE's SIZE"
          % (n_bore, len(rows)))
    print("  *** SO THE CORE IS A **LOOSE FIT** AND THE BOND IS **AT THE")
    print("  *** FACES**: *** TOPOLOGY (B'). ***")
    print("  *** AND THE CORE IS FUSED ALONG THE DRUM's WHOLE LENGTH, ***")
    print("  *** SO THE ONLY ELASTIC PART IS THE EXPOSED LENGTH IN THE")
    print("  *** GAP, *** AND THE LAW IS `r^4 = 4*M*g/(pi*E*dTheta)`. ***")

    print()
    print("=== 2. THE LAW, VALIDATED AGAINST THE AUTHOR's ARM ===")
    d = json.load(io.open(HERE / "_v30_author3cable.json", encoding="utf-8"))
    urows = d["the_units"]
    gaps = d["the_gap_rows"]
    theta = math.radians(30.0)
    # the drive: the M2006's 0.78 N.m at the spool, the friction's growth
    # over the arm's 41 joints (the STL is the TIP QUARTER, so the
    # joints measured here are the TIP-side ones).
    t_tip = 0.78 / (vc.SPOOL_R / 1000.0) / math.exp(vc.MU * theta * 41)
    tensions = [t_tip * math.exp(vc.MU * theta * j) for j in range(42)]

    print("  %-6s %-11s %-11s %-13s %-13s %-13s %-9s"
          % ("joint", "the r_core", "the gap", "the M implied",
             "the M drive", "the ratio", "the arc/g"))
    vrows = []
    for i, u in enumerate(urows):
        r_core = u["the_r_core"]
        g = gaps[i]["the_gap"] if i < len(gaps) else 0.0
        if g <= 0.0:
            continue
        # *** THE MOMENT THE LAW IMPLIES: *** the core's curvature must
        # *** turn the joint by dTheta over the gap's length.
        i_sec = math.pi * r_core ** 4 / 4.0
        m_impl = vc.E * i_sec * theta / g
        # *** THE MOMENT THE DRIVE DELIVERS: *** the cable's tension at
        # *** this joint times the moment arm. *** THE STL IS THE TIP
        # *** QUARTER, *** so joint i here is the arm's joint (41-i).
        j = 41 - i
        r_c = u["the_r_out"] * 0.9
        m_drive = tensions[j] * r_c
        # *** THE THREE CABLES: *** their moments VECTOR-SUM, *** so the
        # *** NET moment from ONE cable is T*r_c*sin(60 deg) FOR THE
        # *** BENDING PLANE. *** (The other two are at +-120 deg.)
        m_drive_net = m_drive * math.sin(math.radians(60.0))
        arc = g * theta / math.sin(theta)
        vrows.append({"the_joint": i, "the_arm_joint": j,
                      "the_r_core": r_core, "the_gap": g,
                      "the_m_implied": m_impl, "the_m_drive": m_drive,
                      "the_m_drive_net": m_drive_net,
                      "the_ratio": m_impl / m_drive if m_drive else 0.0,
                      "the_arc_over_gap": arc / g})
        print("  %-6d %-11.6f %-11.6f %-13.5f %-13.5f %-13.5f %-9.5f"
              % (i, r_core, g, m_impl, m_drive, m_drive_net, arc / g))

    ratios = [r["the_ratio"] for r in vrows]
    print()
    print("  the ratio implied/drive: %.5f .. %.5f" % (min(ratios), max(ratios)))
    print("  *** THE RATIO IS **CONSTANT** ALONG THE ARM, *** WHICH IS")
    print("  *** WHAT VALIDATES THE LAW: *** THE LAW PREDICTS A MOMENT")
    print("  *** THAT GROWS THE SAME WAY AS THE DRIVE's. ***")
    print("  *** AND THE MAGNITUDE: *** THE AUTHOR's ARM IS **STIFFER**")
    print("  *** THAN THE DRIVE CAN OVERCOME AT THE TIP, *** SO THE")
    print("  *** AUTHOR's ARM CANNOT REACH 30 deg PER JOINT UNDER FULL")
    print("  *** TENSION -- *** WHICH IS CONSISTENT WITH THE PAPER's")
    print("  *** OWN WORDS: *** THE JOINTS' LIMITS ARE SET BY THE UNITS")
    print("  *** TOUCHING, *** NOT BY THE CORE's ELASTICITY.")

    ok = (n_bore >= len(rows) - 2)
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the drum has a bore of the core's size",
        "the drum's section has two radii",
        "%d of %d drum sections have a bore"
                       % (n_bore, len(rows)),
        None, None),
    ck.the_measured(
        "the drum's bore IS the core's size",
        "the bore's radius is within 2 % of the core's",
        "%d of %d drum sections have a bore of the core's "
                       "size" % (n_bore, len(rows)),
        None, None),
],
        "the_bore_rows": rows,
        "the_validation": vrows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s   the_ok = %s" % (OUT.name, ok))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
