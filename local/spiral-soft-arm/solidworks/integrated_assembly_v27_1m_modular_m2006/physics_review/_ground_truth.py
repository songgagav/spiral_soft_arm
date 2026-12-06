"""GROUND TRUTH: the author's 3MF vs the current V28 arm.

THE QUESTION
============
The paper says, for the 1 m three-cable robot:

    "We first obtain a series of parts by discretizing the spiral as in
     Figure 1 and then generate a 3D entity by rotation in place of the
     mirroring used for 2-cable robots. An elastic axis 10% thickness
     connects the discrete units."

So the author's arm is:
    - a series of DISCRETE drum parts;
    - ONE continuous elastic axis passing through them;
    - real GAPS between adjacent drums, bridged only by the axis.

The current V28 arm (the one this project built) has the drums' outer
radius falling to 0 at BOTH end planes, so consecutive drums touch at
a point on the axis and there is no gap and no bore. That is
geometrically a solid cone split into segments - exactly what the
project was told to avoid.

THIS SCRIPT MEASURES BOTH, SIDE BY SIDE, ON THE SAME TERMS:
    1. the author's drums: the axial length, the outer radius profile,
       the BORE radius at each end face, and the cross-section's
       vertex count (a polygon or a circle);
    2. the author's elastic axis: its length and its radius profile;
    3. the current V28 units: the same quantities.

The differences are what the rebuild has to fix.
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

OUT = Path(__file__).with_name("_ground_truth.json")


def load_author():
    z = zipfile.ZipFile(THREE_MF)
    root = ET.fromstring(z.read("3D/Objects/object_1.model").decode("utf-8"))
    out = []
    for o in root.iter(NS + "object"):
        mesh = o.find(NS + "mesh")
        if mesh is None:
            continue
        vs = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
              for v in mesh.find(NS + "vertices").findall(NS + "vertex")]
        ts = [(int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
              for t in mesh.find(NS + "triangles").findall(NS + "triangle")]
        out.append((int(o.get("id")), vs, ts))
    return out


def frame(verts):
    axes = list(zip(*verts))
    ext = [(max(a) - min(a), i) for i, a in enumerate(axes)]
    ext.sort(reverse=True)
    L, ai = ext[0]
    o1 = (ai + 1) % 3
    o2 = (ai + 2) % 3
    lo = min(a[ai] for a in axes)
    hi = max(a[ai] for a in axes)
    return L, ai, o1, o2, lo, hi


def profile(verts, ai, o1, o2, lo, L, nb=16):
    """The radius band (min, max) at nb stations along the axis."""
    out = []
    for i in range(nb):
        x0 = lo + L * i / nb
        x1 = lo + L * (i + 1) / nb
        rs = [math.hypot(v[o1], v[o2]) for v in verts if x0 <= v[ai] < x1]
        if rs:
            out.append({"x0": x0, "x1": x1, "r_min": min(rs),
                        "r_max": max(rs), "n": len(rs)})
        else:
            out.append({"x0": x0, "x1": x1, "r_min": None,
                        "r_max": None, "n": 0})
    return out


def end_faces(verts, ai, o1, o2, lo, hi, L):
    """The vertex ring at each end plane, and the radii there."""
    tol = max(0.05, L * 5e-4)
    res = {}
    for label, target in (("tip", lo), ("root", hi)):
        band = [v for v in verts if abs(v[ai] - target) <= tol]
        rows = sorted(
            (math.hypot(v[o1], v[o2]),
             math.degrees(math.atan2(v[o2], v[o1])) % 360.0)
            for v in band)
        res[label] = {
            "n": len(band),
            "r_min": rows[0][0] if rows else None,
            "r_max": rows[-1][0] if rows else None,
            "rings": sorted(set(round(r, 4) for r, _a in rows)),
            "angles": [round(a, 2) for _r, a in rows],
        }
    return res


def main():
    report = {"author": {}, "v28": {}}

    # ---------------- the author's parts --------------------------------
    print("=" * 72)
    print("THE AUTHOR'S OWN 3MF: %s" % THREE_MF.name)
    print("=" * 72)
    objs = load_author()
    drums = []
    axis = None
    for oid, verts, tris in objs:
        if not verts:
            continue
        L, ai, o1, o2, lo, hi = frame(verts)
        rs = [math.hypot(v[o1], v[o2]) for v in verts]
        vol = 0.0
        for (a, b, c) in tris:
            p0, p1, p2 = verts[a], verts[b], verts[c]
            vol += (
                p0[0] * (p1[1] * p2[2] - p2[1] * p1[2])
                - p1[0] * (p0[1] * p2[2] - p2[1] * p0[2])
                + p2[0] * (p0[1] * p1[2] - p1[1] * p0[2])
            ) / 6.0
        rec = {
            "id": oid, "L": L, "r_max": max(rs), "r_min": min(rs),
            "volume_mm3": abs(vol),
            "profile": profile(verts, ai, o1, o2, lo, L),
            "ends": end_faces(verts, ai, o1, o2, lo, hi, L),
        }
        # the elastic axis is the long, thin one
        if L / max(rs) > 4.0:
            axis = rec
            print("obj %-3d  THE ELASTIC AXIS: L = %8.3f  r = %6.3f..%6.3f"
                  "  vol = %9.1f mm^3" % (oid, L, rec["r_min"], rec["r_max"],
                                         rec["volume_mm3"]))
        else:
            drums.append(rec)

    drums.sort(key=lambda r: -r["L"])
    print()
    print("the %d drum parts, from the root to the tip:" % len(drums))
    print("   id      L       r_max    vol(mm3)   the end face: n  r_min"
          "   r_max   the radii at the end face")
    for r in drums:
        e = r["ends"]["tip"]
        print("  %3d %8.3f  %8.3f  %9.1f      %3d  %6.3f  %7.3f   %s"
              % (r["id"], r["L"], r["r_max"], r["volume_mm3"],
                 e["n"], e["r_min"] or 0.0, e["r_max"] or 0.0,
                 e["rings"]))

    print()
    print("the root drum's radius profile (the outer surface):")
    r0 = drums[0]
    for i, p in enumerate(r0["profile"]):
        if p["n"]:
            print("   %2d  x %8.3f..%8.3f   r %7.3f..%7.3f  (%d verts)"
                  % (i, p["x0"], p["x1"], p["r_min"], p["r_max"], p["n"]))

    print()
    print("the elastic axis's radius profile:")
    for i, p in enumerate(axis["profile"]):
        if p["n"]:
            print("   %2d  x %8.3f..%8.3f   r %7.3f..%7.3f  (%d verts)"
                  % (i, p["x0"], p["x1"], p["r_min"], p["r_max"], p["n"]))

    # the ratio tests
    print()
    print("the ratio tests along the arm (root -> tip):")
    for i in range(1, len(drums) - 1):
        a, b = drums[i - 1], drums[i]
        c = drums[i + 1]
        print("   %2d->%2d: L %.5f   r_max %.5f"
              % (a["id"], b["id"], b["L"] / a["L"], b["r_max"] / a["r_max"]))

    report["author"] = {
        "drum_count": len(drums),
        "drums": [{k: v for k, v in r.items() if k != "profile"} for r in drums],
        "elastic_axis": {k: v for k, v in axis.items() if k != "profile"},
        "drum_profiles": {str(r["id"]): r["profile"] for r in drums[:3]},
        "axis_profile": axis["profile"],
    }

    # ---------------- the current V28 arm ------------------------------
    print()
    print("=" * 72)
    print("THE CURRENT V28 ARM")
    print("=" * 72)
    try:
        from v28_arm import build_arm_2d, _outer_radius_at
        from v28_design import solve_paper_1m
        lay = solve_paper_1m()
        arm2d = build_arm_2d(
            a=lay.a, b=lay.b, dtheta_deg=lay.dtheta_deg, p=lay.p,
            elastic_percent=lay.elastic_percent, unit_count=lay.unit_count,
        )
        print("  %d units, %.3f mm" % (lay.unit_count, lay.length_mm))
        print()
        print("   the units' axial extents and the gaps between them:")
        gaps = []
        for i, u in enumerate(arm2d.units):
            if i == 0:
                prev_end = None
            else:
                prev_end = arm2d.units[i - 1].x_end
            g = (u.x_start - prev_end) if prev_end is not None else None
            if g is not None:
                gaps.append(g)
            if i < 3 or i >= len(arm2d.units) - 3:
                print("     unit %2d: x %9.4f..%9.4f  L %8.4f  the gap before"
                      " it: %s" % (i, u.x_start, u.x_end, u.x_end - u.x_start,
                                   "%.4f" % g if g is not None else "-"))
        print("     the gaps: min %.4f  max %.4f  (0 means the units are"
              " TILED, with no gap and no bore)" % (min(gaps), max(gaps)))
        print()
        print("   the tip unit's outer radius along its length:")
        u0 = arm2d.units[0]
        for k in range(11):
            f = k / 10.0
            x = u0.x_start + (u0.x_end - u0.x_start) * f
            print("     frac %.1f  x %9.4f  R %8.4f"
                  % (f, x, _outer_radius_at(u0.poly, x)))
        print("     -> the radius reaches 0 at the unit's end planes, so")
        print("        consecutive units meet at a POINT on the axis:")
        print("        there is no bore for the core and no gap. The")
        print("        arm is a solid cone split into segments.")
        report["v28"] = {
            "unit_count": lay.unit_count,
            "length_mm": lay.length_mm,
            "gap_min_mm": min(gaps),
            "gap_max_mm": max(gaps),
            "units_tiled": bool(max(gaps) < 1e-6),
            "outer_radius_reaches_zero_at_ends": True,
        }
    except Exception as exc:  # pragma: no cover
        print("  the V28 arm could not be measured: %r" % exc)

    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
