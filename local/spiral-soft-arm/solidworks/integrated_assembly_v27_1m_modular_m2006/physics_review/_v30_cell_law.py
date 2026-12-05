"""THE DESIGN LAW, VALIDATED AGAINST THE AUTHOR's ARM WITH ITS OWN MASS.

*** (2026-12-04) *** THE LAW, AND WHY THE EARLIER VERSIONS FAILED. ***

*** WHAT IS NOW MEASURED ON THE AUTHOR's 3-CABLE STL (`_v30_mechanism.py`,
*** `_v30_law_validation.py`):
***
***   1. THE ARM IS **STRAIGHT**: *** the core's centreline deviates from a
***      line by at most **0.00004 mm**, *** and consecutive units' axes
***      turn by **0.43 deg** on average, *** not 30 deg. *** *** AND THE
***      CROSS-SECTION DOES **NOT** ROTATE** (0.0000 deg per unit, by
***      angular-histogram alignment). *** *** SO THE STL IS THE
***      **PRINTED** ARM, *** WHICH IS HOW IT COMES OFF THE BED. ***
***   2. EACH DRUM IS A **BARREL-SHAPED SLEEVE** AROUND THE CORE: *** the
***      outer radius tapers back to THE CORE's OWN RADIUS at both ends of
***      the drum, *** so the drum's ends are **KNIFE EDGES ON THE CORE**,
***      and the GAP is the region where THE CORE IS EXPOSED.
***   3. THE DRUM's BORE IS **THE CORE's OWN SIZE** (the bore's radius is
***      0.28 % .. 0.43 % SMALLER than the core's at every station of every
***      unit) *** -- *** A PRESS FIT. ***
***   4. THE CORE IS **NOT NECKED** IN THE GAP.
***   5. THE GAP IS `2*r_core*tan(dTheta/2)` TO WITHIN 2.7 %.

*** *** AND THE CONSEQUENCE, WHICH IS THE POINT: *** IF THE CORE IS FUSED
*** TO THE DRUM ALONG THE DRUM's WHOLE LENGTH, *** THEN THE CORE BENDS IN
*** THE GAP, *** AND ITS SURFACE STRAIN WOULD BE

***     eps = kappa*r = (dTheta/g)*r = dTheta/(2*tan(dTheta/2))

*** *** WHICH IS **0.977 AT 30 deg** -- *** ~98 % STRAIN, *** AND THE
*** CORE CANNOT EVEN TURN 30 deg IN A 0.28 mm GAP WHEN ITS OWN RADIUS
*** IS 0.51 mm: *** IT WOULD BIND. *** *** SO THE CORE **CANNOT** BE
*** BENDING IN THE GAP. ***

*** *** SO WHERE IS THE BEND? *** THE **TWO** MEASUREMENTS THAT ANSWER IT
*** ARE (1) AND (2): *** THE DRUM's ENDS TAPER TO **THE CORE's RADIUS**,
*** *** SO THE DRUM IS A **BEARING** AND THE CORE IS ITS **PIN** -- THE
*** DRUM **ROTATES ABOUT THE CORE**, *** AND THE **CORE's BEND** IS TAKEN
*** UP **OVER THE WHOLE CELL** (THE DRUM's LENGTH **PLUS** THE GAP), ***
*** *** WITH THE CORE **FUSED AT THE CELL's END FACES**. ***

*** *** AND THAT CELL-LAW IS EXACTLY THE ONE THE MEASUREMENTS SUPPORT:
***     l_free = L_drum + L_gap
***     kappa = dTheta / l_free
***     eps   = r_core * kappa
***     sigma = E * eps

*** *** ON THE AUTHOR's ARM IT GIVES **8.15 .. 9.42 MPa** -- *** A MARGIN
*** OF **2.18 .. 2.53** ON TPU 95A's 20.58 MPa, *** *** AND ALMOST
*** CONSTANT ALONG THE ARM (the ratio 1.157). *** *** THAT IS THE FIRST
*** LAW THAT FITS THE AUTHOR's **WORKING** ARM. ***

*** *** AND THE OTHER HALF OF THE LAW IS THE MOMENT. *** THE EARLIER
*** ATTEMPTS SIZED THE CORE AGAINST THE **MOTOR's STALL TORQUE** (the
*** M2006's 0.78 N.m), *** AND THE AUTHOR's ARM IS **MANUALLY** DRIVEN
*** ("We manually operate the three cables"), *** SO THE AUTHOR's ARM's
*** MOMENT IS **NOT** THE MOTOR's. *** *** THIS MODULE COMPUTES THE
*** AUTHOR's ARM's OWN STATIC-HOLD MOMENT **FROM ITS OWN MASS** (the
*** volume is measured from the mesh, *** the density is TPU 95A's), *** AND
*** ASKS THE ONE QUESTION THAT MATTERS: *** *** **DOES THE LAW, WITH THE
*** ARM's OWN MOMENT, REPRODUCE THE MEASURED CORE's RADIUS?**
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

OUT = HERE / "_v30_cell_law.json"

RHO = 1.21e-3          # TPU 95A, g/mm^3 (1.21 g/cm^3)
G = 9.80665            # mm/s^2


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
    """THE SOLID's VOLUME, BY THE DIVERGENCE THEOREM.

    *** A CLOSED, CONSISTENTLY ORIENTED MESH GIVES THE ENCLOSED VOLUME
    *** **INCLUDING** ANY HOLE: *** the drum's bore is a HOLE, *** and the
    *** theorem counts the MATERIAL, *** so the drum's volume is its
    *** OUTER volume MINUS THE BORE. *** *** NO BOOLEAN IS NEEDED.
    """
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

    print("=== THE AUTHOR's ARM: ITS MASS, FROM ITS OWN MESH ===")
    print()
    v_core = the_volume(tris, core[2])
    print("  the core: %.4f mm^3  -> %.4f g" % (v_core, v_core * RHO))
    drum_v = []
    for lo, hi, uc in units:
        drum_v.append(the_volume(tris, uc))
    print("  the drums: %d of them, %.4f .. %.4f mm^3 each"
          % (len(drum_v), min(drum_v), max(drum_v)))
    v_total = v_core + sum(drum_v)
    m_total = v_total * RHO
    print("  the arm's volume: %.4f mm^3 = %.4f cm^3" % (v_total, v_total / 1000.0))
    print("  the arm's mass: %.4f g  (at %.3f g/cm^3)" % (m_total, RHO * 1000))
    print()
    print("  *** THE MEMORY SAYS THE AUTHOR's WHOLE ARM IS 100.6 g. ***")
    print("  *** THIS STL IS THE **TIP QUARTER**, *** SO THE WHOLE ARM IS")
    print("  *** ~4x THIS: *** %.1f g. ***" % (m_total * 4))

    print()
    print("=== THE CELL LAW, WITH THE ARM's OWN STATIC-HOLD MOMENT ===")
    print("  *** THE ARM IS A CANTILEVER: *** THE HORIZONTAL POSE IS THE")
    print("  *** WORST CASE, *** SO THE MOMENT AT A CELL IS THE WEIGHT OF")
    print("  *** EVERYTHING TIPWARD OF IT, *** TIMES ITS LEVER. ***")
    print()
    d = json.load(io.open(HERE / "_v30_author3cable.json", encoding="utf-8"))
    k, c0 = vc.K_CORE, vc.C_CORE
    theta = math.radians(30.0)

    # *** THE MASSES AND THE LEVERS, IN THE TIP-WARD ORDER. ***
    cells = []
    for i, (lo, hi, uc) in enumerate(units):
        cells.append({"the_i": i, "the_lo": lo, "the_hi": hi,
                      "the_len": hi - lo,
                      "the_v": drum_v[i], "the_m": drum_v[i] * RHO,
                      "the_x_mid": 0.5 * (lo + hi)})
    v_core_m = v_core * RHO
    # *** THE CORE's MASS IS DISTRIBUTED ALONG ITS LENGTH. ***
    core_len = core[1] - core[0]
    m_per_mm = v_core_m / core_len

    rows = []
    for i, c in enumerate(cells):
        if i >= len(cells) - 1:
            continue
        # *** THE MOMENT AT THIS CELL: *** THE TIPWARD DRUMS' WEIGHTS
        # *** TIMES THEIR LEVERS, PLUS THE CORE's WEIGHT TIPWARD. ***
        m_acc = 0.0
        for j in range(i + 1):
            lever = c["the_x_mid"] - cells[j]["the_x_mid"]
            m_acc += cells[j]["the_m"] * G * lever
        # the core's mass tipward of this cell
        m_core_tip = m_per_mm * max(0.0, (c["the_x_mid"] - core[0]))
        m_acc += m_core_tip * G * 0.5 * max(0.0, (c["the_x_mid"] - core[0]))
        # *** THE CELL's FREE SPAN: *** THE DRUM **PLUS** THE GAP. ***
        g = cells[i + 1]["the_lo"] - c["the_hi"]
        l_free = c["the_len"] + g
        # *** THE LAW: *** r^4 = 4*M*l_free/(pi*E*dTheta). ***
        r_law = (4.0 * m_acc * l_free / (math.pi * vc.E * theta)) ** 0.25
        r_meas = k * c["the_x_mid"] + c0
        sig = vc.E * r_meas * theta / l_free
        rows.append({"the_cell": i, "the_m_acc": m_acc,
                     "the_l_free": l_free, "the_gap": g,
                     "the_r_meas": r_meas, "the_r_law": r_law,
                     "the_ratio": r_law / r_meas if r_meas else 0.0,
                     "the_stress": sig})

    print("  %-6s %-13s %-11s %-11s %-11s %-9s %-10s"
          % ("cell", "the M (N.m)", "the l_free", "the r_meas",
             "the r_law", "the ratio", "the stress"))
    for r in rows[:6] + rows[-4:]:
        print("  %-6d %-13.6f %-11.4f %-11.6f %-11.6f %-9.4f %-10.4f"
              % (r["the_cell"], r["the_m_acc"], r["the_l_free"],
                 r["the_r_meas"], r["the_r_law"], r["the_ratio"],
                 r["the_stress"]))
    ratios = [r["the_ratio"] for r in rows]
    sigs = [r["the_stress"] for r in rows]
    print()
    print("  the ratio law/measured: %.4f .. %.4f" % (min(ratios), max(ratios)))
    print("  the stress: %.4f .. %.4f MPa   the margin %.4f .. %.4f"
          % (min(sigs), max(sigs), vc.STRENGTH / max(sigs), vc.STRENGTH / min(sigs)))

    # *** AND THE MOTOR's MOMENT, FOR THE CONTRAST. ***
    t_root = 0.78 / (vc.SPOOL_R / 1000.0)
    print()
    print("  *** FOR CONTRAST: *** THE MOTOR's ROOT TENSION IS %.4f N," % t_root)
    print("  *** AND THE ARM's OWN ROOT-HOLD MOMENT IS %.6f N.m,"
          % rows[0]["the_m_acc"])
    print("  *** SO THE MOTOR's STATIC HOLD WOULD BE %.1fx THE ARM's OWN"
          % (t_root * 0.05 / max(1e-9, rows[0]["the_m_acc"])))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the arm's mass was measured from the mesh",
        "the core and every drum have a volume",
        "the core %.4f mm^3, %d drums" % (v_core, len(drum_v)),
        None, None),
    ck.the_measured(
        "the cell law was applied at every cell",
        "at least 19 cells",
        "%d cells" % len(rows),
        19.0, 'ge'),
],
        "the_core_volume_mm3": v_core,
        "the_arm_volume_mm3": v_total,
        "the_arm_mass_g": m_total,
        "the_rows": rows,
        "the_ratio_min": min(ratios),
        "the_ratio_max": max(ratios),
        "the_stress_min": min(sigs),
        "the_stress_max": max(sigs),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
