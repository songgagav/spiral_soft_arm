"""THE AUTHOR'S ARM, MEASURED PROPERLY: the assembly arithmetic.

WHAT WAS WRONG BEFORE
---------------------
An earlier measurement took each part's LONGEST extent as its axial
length. For a drum whose diameter exceeds its length (which is most of
them), that measures the TRANSVERSE extent, so every length and every
ratio was wrong. The axis is X for every part: the elastic axis
(object 25) spans 464.08 mm in X with a radius of 25.1, and the drums
are printed with their axis along X too.

THE NUMBERS THIS NEEDS TO EXTRACT
---------------------------------
1. Each drum's true axial length (its X extent) and its outer radius
   at each end - so the envelope's cone can be fitted.
2. The BORE: the inner radius of each drum's end face. The elastic
   axis passes through it, so this must exceed the axis's radius there.
3. THE GAP: the drums' lengths summed, against the elastic axis's
   length. The difference is the total of the gaps (plus the connector
   overlap). This is the parameter the paper calls first-class ("SR- /
   SR+ ... decreasing/increasing the gaps by 10 degrees") and the user
   has no printed data for, so it has to come from here.
4. The elastic axis's radius at each drum's station, and whether the
   drum's bore clears it.
5. The cross-section's shape: the paper says the revolved solid is
   "cut to obtain a hexagonal cross-section".

The arm this file describes is the 45 cm, 24-unit robot. The 1 m
robot in the project has 42 units and the same construction, so the
arithmetic scales.
"""
from __future__ import annotations

import io
import json
import math
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
THREE_MF = None
for _base in Path(__file__).resolve().parents:
    _c = _base / "fabrication" / "example" / "spi_rob_3dprinting.3mf"
    if _c.exists():
        THREE_MF = _c
        break
if THREE_MF is None:
    raise SystemExit("the author's 3MF was not found")

OUT = Path(__file__).with_name("_author_arm_measured.json")


def load():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = {}
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
              for v in mesh.find(NS + "vertices").findall(NS + "vertex")]
        ts = [(int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
              for t in mesh.find(NS + "triangles").findall(NS + "triangle")]
        out[int(o.get("id"))] = (vs, ts)
    return out


def end_face(verts, target, tol):
    """The vertices at an end plane, as (radius, angle) pairs."""
    rows = []
    for v in verts:
        if abs(v[0] - target) <= tol:
            r = math.hypot(v[1], v[2])
            a = math.degrees(math.atan2(v[2], v[1])) % 360.0
            rows.append((r, a))
    rows.sort()
    return rows


def main():
    objs = load()
    print("=" * 74)
    print("THE AUTHOR'S ARM, MEASURED ON THE AXIS (X)")
    print("=" * 74)

    axis_v, axis_t = objs[25]
    axis_len = max(v[0] for v in axis_v) - min(v[0] for v in axis_v)
    print()
    print("the elastic axis (object 25):")
    print("  L = %.4f mm" % axis_len)
    # the axis's radius at each of its end planes and at the middle
    for name, target in (("tip", min(v[0] for v in axis_v)),
                         ("mid", 0.0),
                         ("root", max(v[0] for v in axis_v))):
        rows = end_face(axis_v, target, 1e-6)
        if rows:
            print("  the %s end: r = %.4f (%d verts)" % (name, rows[0][0], len(rows)))
    # the axis's radius at a sample of stations
    axis_r = []
    for i in range(11):
        x = min(v[0] for v in axis_v) + axis_len * i / 10.0
        near = [math.hypot(v[1], v[2]) for v in axis_v if abs(v[0] - x) < 1e-6]
        if near:
            axis_r.append((x, max(near)))
    print("  the radius along it:")
    for x, r in axis_r:
        print("     x %9.3f  r %8.4f" % (x, r))
    # the fit: r = m*(x - x_tip) + r_tip  -> a cone
    (x0, r0), (x1, r1) = axis_r[0], axis_r[-1]
    m_axis = (r1 - r0) / (x1 - x0)
    print("  the cone's half-angle: %.4f deg (slope %.6f)"
          % (math.degrees(math.atan(m_axis)), m_axis))

    # ---------------- the drums -----------------------------------------
    print()
    print("the drums:")
    print("   id      L(ax)     r_out(tip)  r_out(root)  the bore(min r)"
          "   the end face's radii")
    drums = []
    for oid in sorted(objs):
        if oid == 25:
            continue
        vs, ts = objs[oid]
        if not vs:
            continue
        lo = min(v[0] for v in vs)
        hi = max(v[0] for v in vs)
        L = hi - lo
        tol = max(0.02, L * 2e-4)
        tip_rows = end_face(vs, lo, tol)
        root_rows = end_face(vs, hi, tol)
        r_out_tip = max((r for r, _a in tip_rows), default=None)
        r_out_root = max((r for r, _a in root_rows), default=None)
        r_bore_tip = min((r for r, _a in tip_rows), default=None)
        r_bore_root = min((r for r, _a in root_rows), default=None)
        allr = [math.hypot(v[1], v[2]) for v in vs]
        drums.append({
            "id": oid, "L": L, "lo": lo, "hi": hi,
            "r_out_tip": r_out_tip, "r_out_root": r_out_root,
            "r_bore_tip": r_bore_tip, "r_bore_root": r_bore_root,
            "r_max": max(allr), "r_min": min(allr),
            "n_tip_face": len(tip_rows), "n_root_face": len(root_rows),
        })
        print("  %3d %9.4f   %9.4f   %9.4f   %9.4f   %s"
              % (oid, L, r_out_tip or 0, r_out_root or 0, r_bore_tip or 0,
                 sorted(set(round(r, 3) for r, _a in tip_rows))))

    # ---------------- the assembly arithmetic ----------------------------
    print()
    print("=" * 74)
    print("THE ASSEMBLY ARITHMETIC")
    print("=" * 74)
    # order the drums by their outer radius (the root is the biggest)
    drums.sort(key=lambda d: -(d["r_out_root"] or 0))
    total = sum(d["L"] for d in drums)
    print("  the drums, ordered from the root:")
    for i, d in enumerate(drums):
        print("   %2d  obj %-3d  L %9.4f  r_out %9.4f -> %9.4f   bore"
              " %8.4f -> %8.4f"
              % (i, d["id"], d["L"], d["r_out_tip"] or 0, d["r_out_root"] or 0,
                 d["r_bore_tip"] or 0, d["r_bore_root"] or 0))
    print()
    print("  the number of drums:      %d" % len(drums))
    print("  the sum of their lengths: %.4f mm" % total)
    print("  the elastic axis's length: %.4f mm" % axis_len)
    print("  -> the difference: %.4f mm over %d joints = %.4f mm per joint"
          % (axis_len - total, len(drums) - 1,
             (axis_len - total) / (len(drums) - 1)))

    # the ratio tests, along the arm
    print()
    print("  the self-similarity, along the arm:")
    ratios_L = []
    ratios_R = []
    for i in range(1, len(drums)):
        a, b = drums[i - 1], drums[i]
        if a["L"] > 0 and (a["r_out_root"] or 0) > 0:
            ratios_L.append(b["L"] / a["L"])
            ratios_R.append((b["r_out_root"] or 0) / (a["r_out_root"] or 0))
    print("     the length ratios:   min %.6f  max %.6f  mean %.6f"
          % (min(ratios_L), max(ratios_L), sum(ratios_L) / len(ratios_L)))
    print("     the radius ratios:   min %.6f  max %.6f  mean %.6f"
          % (min(ratios_R), max(ratios_R), sum(ratios_R) / len(ratios_R)))
    gamma_L = 1.0 / (sum(ratios_L) / len(ratios_L))
    gamma_R = 1.0 / (sum(ratios_R) / len(ratios_R))
    print("     -> gamma from the lengths: %.6f" % gamma_L)
    print("     -> gamma from the radii:   %.6f" % gamma_R)
    print("     (they differ because the radius is measured on the")
    print("      HEXAGONAL cut, not on the true envelope.)")

    # the bore vs the axis
    print()
    print("  the bore vs the elastic axis:")
    print("     the drums' bore radii: %s .. %s"
          % (min(d["r_bore_tip"] or 0 for d in drums),
             max(d["r_bore_root"] or 0 for d in drums)))
    print("     the axis's radius:     %.4f .. %.4f" % (r0, r1))
    print("     -> the clearance at the tip end: %.4f mm"
          % (min(d["r_bore_tip"] or 0 for d in drums) - r0))

    # ---------------- the envelope's cone --------------------------------
    print()
    print("  the envelope's cone (the drums' outer radius vs their station):")
    print("     the tip unit's r_out = %.4f, the root unit's = %.4f"
          % (drums[-1]["r_out_tip"] or 0, drums[0]["r_out_root"] or 0))

    data = {
        "axis": {"length_mm": axis_len, "r_tip": r0, "r_root": r1,
                 "half_angle_deg": math.degrees(math.atan(m_axis))},
        "drums": drums,
        "sum_drum_lengths_mm": total,
        "per_joint_gap_mm": (axis_len - total) / (len(drums) - 1),
        "gamma_from_lengths": gamma_L,
        "gamma_from_radii": gamma_R,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
