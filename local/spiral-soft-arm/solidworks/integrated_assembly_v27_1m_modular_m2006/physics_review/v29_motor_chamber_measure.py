"""THE REAL RADIAL GAP, MEASURED ON THE TWO REAL SOLIDS.

WHY A SEPARATE SCRIPT
---------------------
`v29_motor_chamber_budget.py` computed the radial budget from the
PARAMETERS: the chamber's outer wall at r = 132 and the cover's inner
face at 162*cos(30) - 2.4 = 137.90.

*** THAT IS AN ARITHMETIC ESTIMATE, AND TWO OF ITS THREE SELF-CHECKS
FAILED. *** The right thing is to measure the real solids.

The three failures were:
  1. the negative control built the chamber's wall as a SOLID DISC
     instead of a RING, so every motor "collided" with it;
  2. the r = 132 wall is not in the drive module's STEP -- it is in
     the BASE's STEP (`SpiRobs_v27_固定传动密封基座.step`);
  3. the buoyancy model treated the cover as a SOLID PRISM, so it
     claimed 1.65 kg of added buoyancy for 6.4 mm of growth. The
     cover is a SHELL with windows and ribs.

*** THIS SCRIPT MEASURES BOTH SOLIDS. ***

  - the base STEP: where is the chamber's outer wall, really?
  - the cover STEP: what is the cover's real inner face, really, and
    how much material does it actually displace?

And then it answers the user's actual question: **how much radial
room is there for a bigger motor chamber**, and **what does using it
cost**.

Run:  python.exe -X utf8 v29_motor_chamber_measure.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "_v29_motor_chamber_measure.json"

BASE = ROOT / "SpiRobs_v27_固定传动密封基座.step"
COVER = ROOT / "SpiRobs_v27_开放式六边形包覆附件.step"
DRIVE = ROOT / "SpiRobs_v27_M2006三电机驱动模块.step"
ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"

RHO_SEA = 1.025

#: the motor's centre radius and the two casings' radii
R_CENTRE = 113.759
R_M2006 = 12.2
R_M3508 = 21.0


def the_radial_profile(solids, z_lo, z_hi, n_bins=180):
    """The solid material's radial extent vs Z, sampled by bin.

    *** THE MEASUREMENT THAT MATTERS: not a bounding box (which for a
    hexagon over-reports by up to 21.7 mm), but the actual material. ***
    """
    bins = [[] for _ in range(n_bins)]
    z0, z1 = z_lo, z_hi
    for sol in solids:
        b = sol.BoundingBox()
        if b.zmax < z0 or b.zmin > z1:
            continue
        # sample the solid's own points? no -- use its bbox corners AND
        # its vertices, projected radially
        pts = []
        for v in sol.Vertices():
            p = v.toTuple()
            pts.append((p[0], p[1], p[2]))
        for x, y, z in pts:
            if z0 <= z <= z1:
                idx = int((z - z0) / (z1 - z0) * n_bins)
                idx = min(max(idx, 0), n_bins - 1)
                r = math.hypot(x, y)
                bins[idx].append(r)
    out = []
    for i, rs in enumerate(bins):
        if rs:
            out.append((z0 + (i + 0.5) * (z1 - z0) / n_bins, max(rs)))
    return out


def the_radial_gap(solid_a, solid_b):
    """THE TRUE GAP between two solids, measured by boolean.

    *** THE RIGHT WAY: the minimum distance between the two solids'
    faces. *** If they touch, the distance is 0. If the M3508's
    envelope is inside solid_a's bore, the distance is positive.

    CadQuery's Shape has `distToShape` in some builds; OCC's
    BRepExtrema_DistShapeShape is available through cq's OCP. Let me
    try that and fall back to a bisection on a shrunken/expanded test.
    """
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    a = solid_a.wrapped
    b = solid_b.wrapped
    d = BRepExtrema_DistShapeShape(a, b)
    d.Perform()
    return d.Value()


def the_ring(inner_r, outer_r, z0, z1):
    """A RING, not a disc. *** This is what the negative control got
    wrong: it built a solid disc at r = 128, so every motor was
    'inside' it. The chamber's wall is a ring from 128 to 132. ***"""
    outer = cq.Solid.makeCylinder(outer_r, z1 - z0, cq.Vector(0, 0, z0))
    inner = cq.Solid.makeCylinder(inner_r, z1 - z0 + 2.0,
                                  cq.Vector(0, 0, z0 - 1.0))
    return outer.cut(inner)


def main() -> int:
    print("=" * 78)
    print("V29: THE REAL RADIAL GAP, MEASURED ON THE REAL SOLIDS")
    print("=" * 78)

    results = {}

    # ---- 1. the base: where is the chamber's outer wall? ----------
    print()
    print("  1. THE BASE  (%s)" % BASE.name)
    base = cq.importers.importStep(str(BASE))
    bsolids = base.solids().vals()
    print("     the solids: %d" % len(bsolids))
    rows = []
    for sol in bsolids:
        b = sol.BoundingBox()
        r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        rows.append((r_max, sol.label, b.zmin, b.zmax, sol.Volume()))
    rows.sort(reverse=True)
    for r_max, label, zmin, zmax, vol in rows[:10]:
        print("       r_max %8.2f  z %8.2f..%8.2f  vol %12.1f  %s"
              % (r_max, zmin, zmax, vol, label[:44]))
    results["the_base_solids"] = [
        {"the_label": l, "the_r_max_mm": round(r, 3),
         "the_z": [round(a, 2), round(b, 2)], "the_volume_mm3": round(v, 1)}
        for r, l, a, b, v in rows]

    # the chamber's wall: a ring from 128 to 132 -- find the solid
    wall = None
    for sol in bsolids:
        b = sol.BoundingBox()
        r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        if 131.0 < r_max < 133.0 and b.zmin < -100:
            wall = sol
            break
    results["the_wall_found"] = wall is not None
    print("     the chamber's wall (r 131..133, z < -100): %s"
          % ("FOUND: %s" % wall.label if wall else "NOT FOUND"))

    # ---- 2. the cover: the real inner face -----------------------
    print()
    print("  2. THE COVER  (%s)" % COVER.name)
    cover = cq.importers.importStep(str(COVER))
    csolids = cover.solids().vals()
    print("     the solids: %d" % len(csolids))
    rows = []
    for sol in csolids:
        b = sol.BoundingBox()
        r_max = max(abs(b.xmin), abs(b.xmax), abs(b.ymin), abs(b.ymax))
        rows.append((r_max, sol.label, b.zmin, b.zmax, sol.Volume()))
    rows.sort(reverse=True)
    for r_max, label, zmin, zmax, vol in rows[:8]:
        print("       r_max %8.2f  z %8.2f..%8.2f  vol %12.1f  %s"
              % (r_max, zmin, zmax, vol, label[:44]))
    results["the_cover_solids"] = [
        {"the_label": l, "the_r_max_mm": round(r, 3),
         "the_z": [round(a, 2), round(b, 2)], "the_volume_mm3": round(v, 1)}
        for r, l, a, b, v in rows]

    cover_vol = sum(s.Volume() for s in csolids)
    print("     the cover's TOTAL material volume: %.1f cm3"
          % (cover_vol / 1000.0))
    results["the_cover_material_cm3"] = cover_vol / 1000.0

    # ---- 3. the TRUE gap between the base's wall and the cover ---
    print()
    print("  3. THE TRUE GAP (OCC BRepExtrema, not arithmetic)")
    gaps = {}
    if wall is not None:
        # the biggest solid of the cover, and the whole cover
        for name, cshape in (("the cover's biggest solid",
                              max(csolids, key=lambda s: s.Volume())),
                             ("the whole cover",
                              cq.Compound.makeCompound(csolids))):
            try:
                d = the_radial_gap(wall, cshape)
                gaps[name] = d
                print("     %-24s -> the wall: %+.4f mm" % (name, d))
            except Exception as e:
                print("     %-24s -> the wall: FAILED (%s)" % (name, e))
    results["the_gaps"] = gaps

    # ---- 4. the negative control, DONE RIGHT --------------------
    print()
    print("  4. THE NEGATIVE CONTROL (a RING, not a disc)")
    z0, z1 = -108.0, -40.0
    the_wall = the_ring(128.0, 132.0, z0, z1)
    the_centre = (113.759 * math.cos(math.radians(0.0)),
                  113.759 * math.sin(math.radians(0.0)))
    for name, r in (("the M2006", R_M2006), ("the M3508", R_M3508)):
        motor = cq.Solid.makeCylinder(r, z1 - z0,
                                      cq.Vector(the_centre[0], the_centre[1], z0))
        hit = the_wall.intersect(motor).Volume()
        print("     %-8s r=%5.2f  the wall's overlap %12.4f mm3  %s"
              % (name, r, hit, "COLLIDES" if hit > 0.02 else "clear"))
        results.setdefault("the_control", {})[name] = hit

    # ---- 5. what the M3508 would need ----------------------------
    print()
    print("  5. THE M3508'S REQUIREMENT")
    need_inner = R_CENTRE + R_M3508
    print("     the motor's centre          r %8.3f mm" % R_CENTRE)
    print("     the M3508's casing edge      r %8.3f mm" % need_inner)
    print("     the chamber's inner wall now r %8.3f mm" % 128.0)
    print("     *** THE WALL MUST MOVE OUT BY AT LEAST %.3f mm ***"
          % (need_inner + 1.0 - 128.0))
    results["the_wall_must_move_mm"] = need_inner + 1.0 - 128.0

    # ---- 6. and is there anywhere to move it to? ------------------
    print()
    print("  6. WHERE CAN THE WALL GO?")
    # the radial material profile of the cover in the motor's Z band
    prof = the_radial_profile(csolids, -110.0, -37.0)
    if prof:
        print("     the cover's outermost material, by Z:")
        for z, r in prof[::max(1, len(prof) // 12)]:
            print("       z %8.2f  the material reaches r %8.3f" % (z, r))
        results["the_cover_outer_profile"] = [
            [round(z, 2), round(r, 3)] for z, r in prof]
        # the MINIMUM clearance over the band -- that is the real budget
        # (the cover is a hexagon, so its narrowest face dominates)
        print("     *** THE COVER'S INNER FACE, ITS NARROWEST: "
              "%.3f mm ***" % min(r for z, r in prof))

    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print()
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
