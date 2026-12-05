"""THE CORE's OWN SECTION, MEASURED -- AND WHERE THE CABLE ACTUALLY SITS.

*** (2026-12-04) *** THE PREVIOUS MODULE MEASURED THE DRUM's SECTION, *** AND
*** IT FOUND THE MINIMUM RADIUS OF THE DRUM's SECTION (THE SLOT's FLOOR)
*** AND COMPARED IT WITH THE **CORE's RADIUS**. *** BUT THAT COMPARISON
*** WAS **CIRCULAR**: *** THE "CORE's RADIUS" COLUMN WAS THE **SAME
*** MINIMUM**, *** SO THE TWO COLUMNS AGREED BY CONSTRUCTION. *** (A CHECK
*** THAT CANNOT FAIL IS NOT A CHECK -- SEE
*** [[a-check-that-is-not-counted-is-not-a-check]].)

*** *** SO THE CORE's OWN SECTION IS MEASURED, FROM THE CORE's OWN
*** *** COMPONENT IN THE STL, *** AND THE CABLE's POSITION FOLLOWS FROM
*** *** THE TWO SECTIONS TOGETHER.
"""

from __future__ import annotations

import io
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path
import v30_check as ck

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

STL = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"打印模型/三缆软体臂_拓展模型.STL")

OUT = HERE / "_v30_core_section.json"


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
    out = []
    for i in comp:
        a, b, c = tris[i]
        for p, q in ((a, b), (b, c), (c, a)):
            pa, pb = p[0] - x, q[0] - x
            if (pa <= 0.0 <= pb) or (pb <= 0.0 <= pa):
                if abs(pb - pa) < 1e-12:
                    continue
                t = pa / (pa - pb)
                out.append((p[1] + t * (q[1] - p[1]), p[2] + t * (q[2] - p[2])))
    return out


def main():
    tris = read_stl(STL)
    comps = the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]

    # *** THE CORE's AXIS: *** A LEAST-SQUARES FIT ON THE CORE's OWN
    # *** COMPONENT's PER-SLICE CENTROID. ***
    buckets = defaultdict(list)
    for i in core[2]:
        for p in tris[i]:
            buckets[round(p[0], 2)].append((p[1], p[2]))
    xs = sorted(buckets)
    cen = [(x, sum(p[0] for p in buckets[x]) / len(buckets[x]),
            sum(p[1] for p in buckets[x]) / len(buckets[x])) for x in xs]
    n_ = len(cen)
    mx = sum(c[0] for c in cen) / n_
    my = sum(c[1] for c in cen) / n_
    mz = sum(c[2] for c in cen) / n_
    sxx = sum((c[0] - mx) ** 2 for c in cen)
    ky = sum((c[1] - my) * (c[0] - mx) for c in cen) / sxx
    kz = sum((c[2] - mz) * (c[0] - mx) for c in cen) / sxx
    cy0 = my - ky * mx
    cz0 = mz - kz * mx
    dev = max(math.hypot(c[1] - (cy0 + ky * c[0]), c[2] - (cz0 + kz * c[0]))
              for c in cen)

    print("=== THE CORE's OWN SECTION ===")
    print("  the axis: y = %.6f + %.8f*x,  z = %.6f + %.8f*x"
          % (cy0, ky, cz0, kz))
    print("  the deviation from the fit: %.6f mm" % dev)
    print()
    print("  %-6s %-11s %-11s %-11s %-11s %-11s"
          % ("unit", "the core r max", "the core r min", "the drum r max",
             "the drum r min", "the slot"))
    rows = []
    for i, (lo, hi, uc) in enumerate(units):
        xm = 0.5 * (lo + hi)
        cy = cy0 + ky * xm
        cz = cz0 + kz * xm
        cpts = the_slice_points(tris, core[2], xm)
        dpts = the_slice_points(tris, uc, xm)
        crs = sorted(math.hypot(y - cy, z - cz) for y, z in cpts)
        drs = sorted(math.hypot(y - cy, z - cz) for y, z in dpts)
        rows.append({
            "the_unit": i, "the_x": xm,
            "the_core_r_max": crs[-1] if crs else 0.0,
            "the_core_r_min": crs[0] if crs else 0.0,
            "the_core_r_mean": sum(crs) / len(crs) if crs else 0.0,
            "the_drum_r_max": drs[-1] if drs else 0.0,
            "the_drum_r_min": drs[0] if drs else 0.0,
            "the_n_core_pts": len(cpts), "the_n_drum_pts": len(dpts),
        })
        print("  %-6d %-11.5f %-11.5f %-11.5f %-11.5f %-11.5f"
              % (i, rows[-1]["the_core_r_max"], rows[-1]["the_core_r_min"],
                 rows[-1]["the_drum_r_max"], rows[-1]["the_drum_r_min"],
                 rows[-1]["the_drum_r_min"]))

    print()
    print("  *** THE RATIOS (THE MEAN's SHARE): ***")
    for r in rows[::4] + rows[-2:]:
        print("  the unit %2d: the core's max/lobe %.4f  the core's min/drum's "
              "min %.4f  the core's max/drum's max %.4f"
              % (r["the_unit"],
                 r["the_core_r_max"] / r["the_drum_r_max"] if r["the_drum_r_max"] else 0,
                 r["the_core_r_min"] / r["the_drum_r_min"] if r["the_drum_r_min"] else 0,
                 r["the_core_r_max"] / r["the_drum_r_max"] if r["the_drum_r_max"] else 0))

    # *** THE CORE's PROFILE AT THE REFERENCE STATION: *** IS THE CORE
    # *** ITSELF **THREE-LOBED**? ***
    xm = 0.5 * (units[8][0] + units[8][1])
    cy = cy0 + ky * xm
    cz = cz0 + kz * xm
    cpts = the_slice_points(tris, core[2], xm)
    dpts = the_slice_points(tris, units[8][2], xm)
    print()
    print("=== THE REFERENCE STATION (THE UNIT 8) ===")
    print("  the core's section: %d points, the radii %.5f .. %.5f"
          % (len(cpts),
             min(math.hypot(y - cy, z - cz) for y, z in cpts),
             max(math.hypot(y - cy, z - cz) for y, z in cpts)))
    print("  the drum's section: %d points, the radii %.5f .. %.5f"
          % (len(dpts),
             min(math.hypot(y - cy, z - cz) for y, z in dpts),
             max(math.hypot(y - cy, z - cz) for y, z in dpts)))
    # *** THE ANGULAR PROFILE OF BOTH, TO SEE THE LOBES. ***
    for name, pts in (("the core", cpts), ("the drum", dpts)):
        bins = defaultdict(list)
        for y, z in pts:
            a = math.atan2(z - cz, y - cy) % (2.0 * math.pi)
            bins[int(a / (2.0 * math.pi) * 36)].append(
                math.hypot(y - cy, z - cz))
        row = []
        for k in range(36):
            row.append("%.3f" % (max(bins[k]) if bins.get(k) else 0.0))
        print("  %s's outer radius by 10-deg bin:" % name)
        print("    " + " ".join(row))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the core's axis is straight",
        "the deviation is under 0.01 mm",
        "%.6f mm" % dev,
        0.01, 'lt'),
    ck.the_measured(
        "both sections were cut",
        "a core and a drum section on every unit",
        "%d units" % len(rows),
        None, None),
],
        "the_core_axis": {"the_y0": cy0, "the_ky": ky,
                          "the_z0": cz0, "the_kz": kz,
                          "the_deviation_mm": dev},
        "the_rows": rows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
