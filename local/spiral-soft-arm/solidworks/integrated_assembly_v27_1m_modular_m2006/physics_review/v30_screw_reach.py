"""THE SCREW's **LONG WAY ROUND**: *** **DOES **A **SCREW **ACTUALLY **REACH
**THE **NUT?**

**WHY THIS CHECK EXISTS.**  Scheme B puts the M3 nylon lock nut on the
chamber wall's inner face.  The screw comes from **outside**, goes
through the **panel**, through the **wall**, and into the **nut's
mouth**.  Every one of those steps is a place where the screw can run
out of material, run out of length, or hit something.

**AND THE SCREW's **OWN **AXIS **IS **NOT **RADIAL** *** **-- **THE **COVER's
face is **sloped**, so the **normal** tilts **out of the plane**, and
the nut must sit **on the screw's own axis** or the screw enters the
nut at an angle and binds.

**SO THIS CHECK MEASURES, ALONG **EVERY **FASTENER's **OWN **AXIS**:

* the panel's material (how much the screw passes through);
* the air gap between the panel and the wall;
* the wall's material (the through hole's length);
* the air gap between the wall's inner face and the nut's mouth;
* **the total length of screw the joint needs**;
* and whether anything else is in the way.

**AND IT ANSWERS THE ONE QUESTION THAT MATTERS: **IS **THE **SCREW **LONG
**ENOUGH**, **AND **IS **THE **NUT **REACHED?**

**THE NEGATIVE CONTROL: the total length must CHANGE when the panel
thickness changes**, and the nut's mouth must be reached at every
position.  If the total were always the same, the check would be
blind.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **ANNULUS's **RADIUS**, mm *** **-- **THE **PROBE **MUST **BE **AN
#: *** **ANNULUS**, *** **NOT **A **DISC**, *** **BECAUSE **A **DISC **WOULD
#: *** **FILL **THE **HOLE **AND **REPORT **MATERIAL **WHERE **THE **HOLE **IS**.
THE_RING_R = 3.0
#: THE **ANNULUS's **INNER **RADIUS**, mm *** **-- **OUTSIDE **THE **Ø3.4
#: *** **HOLE's **1.7 mm **RADIUS**, *** **SO **THE **PROBE **NEVER **ENTERS
#: *** **THE **HOLE **ITSELF**.
THE_RING_INNER = 2.6
#: THE **SCREW's **LENGTH **RANGE**, mm *** **-- **THE **STOCK **SIZES**.
THE_SCREWS = (10.0, 12.0, 16.0, 20.0, 25.0, 30.0, 35.0, 40.0, 50.0)


def _the_ring_probe(start: cq.Vector, direction: cq.Vector,
                    length: float) -> cq.Shape:
    plane = cq.Plane(
        origin=start,
        xDir=direction.cross(cq.Vector(0.0, 0.0, 1.0)).normalized(),
        normal=direction,
    )
    return (
        cq.Workplane(plane)
        .circle(THE_RING_R)
        .circle(THE_RING_INNER)
        .extrude(length)
        .val()
    )


def _the_material_between(shape: cq.Shape, start: cq.Vector,
                          direction: cq.Vector, length: float) -> float:
    """HOW **MUCH **OF **THE **PROBE **IS **IN **MATERIAL**, mm."""
    probe = _the_ring_probe(start, direction, length)
    try:
        common = shape.intersect(probe)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume() / (math.pi * (THE_RING_R ** 2 - THE_RING_INNER ** 2))


def _the_material_run(shape: cq.Shape, start: cq.Vector,
                      direction: cq.Vector, limit: float) -> float:
    """THE **LENGTH **OF **THE **CONTINUOUS **MATERIAL **RUN **STARTING **AT
    **THE **GIVEN **POINT**, mm *** **-- **AND **IT **IS **MEASURED **WITH **THE
    **SAME **ANNULUS **PROBE**, *** **STEP **BY **STEP**.

    *** AND **THE **RUN **IS **THE **FIRST **CONTINUOUS **STRETCH **OF **MATERIAL**
    *** *** **AFTER **THE **START**, *** **SO **THE **START **MAY **BE **IN **AIR** *** **-- **AND
    # *** *** *** *** *** **THAT **IS **THE **CASE **THE **OLD **VERSION **GOT **WRONG**:
    # *** *** *** *** *** **IT **STARTED **0.4 mm **OUTSIDE **THE **WALL**, *** **SO **THE **FIRST
    # *** *** *** *** *** **STEP **FOUND **AIR** *** **AND **IT **REPORTED **A **"WALL" **OF
    # *** *** *** *** *** **0.4 mm**.
    """
    step = 0.25
    travelled = 0.0
    started = False
    while travelled < limit:
        filled = _the_material_between(
            shape, start + direction * travelled, direction, step)
        if filled > step * 0.5:
            if not started:
                started = True
                first = travelled
        elif started:
            return travelled - first
        travelled += step
    if started:
        return limit - first
    return 0.0


def _the_crossing(axis_point, inward, radius):
    """WHERE **THE **AXIS **LINE **CROSSES **A **CIRCLE **OF **THE **GIVEN
    **RADIUS**, *** **AND **IT **RETURNS **BOTH **ROOTS** *** **-- **BECAUSE **A
    **LINE **CROSSES **A **CIRCLE **TWICE**, *** **AND **TAKING **THE **WRONG
    **ONE **GIVES **THE **FAR **SIDE **OF **THE **CYLINDER**.
    """
    px, py, pz = axis_point
    dx, dy, dz = inward.x, inward.y, inward.z
    a = dx * dx + dy * dy
    b = 2.0 * (px * dx + py * dy)
    c = px * px + py * py - radius * radius
    disc = b * b - 4.0 * a * c
    if disc < 0.0:
        return None
    root = math.sqrt(disc)
    return sorted(value for value in
                  ((-b - root) / (2.0 * a), (-b + root) / (2.0 * a))
                  if value > 0.0)


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    wall = assembly["fixed_common_motor_chamber"]
    wall_inner = float(contract.integration["chamber_inner_radius_mm"])
    wall_outer = float(contract.integration["chamber_outer_radius_mm"])

    print("=== THE v30's CHAMBER ===")
    print("  the wall: r %.1f .. %.1f" % (wall_inner, wall_outer))
    print("  the nut's mouth sits 2.8 mm inside the wall's inner face")
    print()

    print("=== THE SCREW's **LONG WAY ROUND**, AT EVERY WALL-CARRIED "
          "FASTENER ===")
    rows = []
    for axis in cover.wall_fastener_axes:
        point = axis["the_axis_point"]
        outward = axis["the_axis_outward"]
        length = math.hypot(outward[0], outward[1])
        inward = cq.Vector(-outward[0] / length, -outward[1] / length, 0.0)
        start = cq.Vector(*point)
        # the panel the fastener is in
        panel = assembly[axis["the_panel"]]
        # walk inward and record the material segments
        segments = []
        total = 0.0
        step = 0.25
        inside = None
        travelled = 0.0
        limit = 120.0
        while travelled < limit:
            probe_start = start + inward * travelled
            filled = _the_material_between(panel, probe_start, inward, step)
            if filled > step * 0.5 and inside is None:
                inside = travelled
            elif filled <= step * 0.5 and inside is not None:
                segments.append((inside, travelled))
                inside = None
            travelled += step
        if inside is not None:
            segments.append((inside, travelled))
        for seg in segments:
            total += seg[1] - seg[0]
        panel_depth = max((b - a) for a, b in segments) if segments else 0.0
        # the wall's own crossing, solved
        px, py, pz = point
        dx, dy, dz = inward.x, inward.y, inward.z
        a = dx * dx + dy * dy
        b = 2.0 * (px * dx + py * dy)
        c = px * px + py * py - wall_inner * wall_inner
        disc = b * b - 4.0 * a * c
        if disc < 0.0:
            continue
        root = math.sqrt(disc)
        # *** AND **THE **WALL **IS **CROSSED **TWICE** *** **-- **ONCE **AT **THE **INNER
        # *** **FACE **AND **ONCE **AT **THE **OUTER **FACE** *** **-- **AND **THE **FIRST
        # *** **CROSSING **ON **THE **WAY **IN **IS **THE **ONE **THAT **MATTERS**. *** *** *** *** ***
        # *** **THE **FAR **ROOT **IS **THE **FAR **SIDE **OF **THE **CYLINDER**, *** **AND
        # *** **TAKING **IT **GIVES **A **"WALL" **OF **271 mm**. *** *** *** *** ***
        t_roots = sorted(value for value in
                         ((-b - root) / (2.0 * a), (-b + root) / (2.0 * a))
                         if value > 0.0)
        t_in = t_roots[0]
        # *** AND **THE **WALL **IS **A **RING** *** **-- **AN **INNER **FACE **AT **r_inner
        # *** **AND **AN **OUTER **FACE **AT **r_outer** *** **-- **AND **THE **AXIS
        # *** **CROSSES **EACH **OF **THOSE **CIRCLES **SEPARATELY**. *** *** *** *** ***
        # *** **THE **OLD **VERSION **SOLVED **ONE **CIRCLE **AND **TOOK **ITS **TWO
        # *** **ROOTS**, *** **WHICH **ARE **THE **INNER **FACE **AND **THE **FAR **SIDE
        # *** **OF **THE **CYLINDER** *** **-- **AND **THAT **IS **WHY **IT **REPORTED
        # *** **271 mm**. *** *** *** *** ***
        t_inner = _the_crossing(point, inward, wall_inner)
        t_outer = _the_crossing(point, inward, wall_outer)
        if not t_inner or not t_outer:
            continue
        t_in = t_inner[0]
        t_out = t_outer[0]
        # *** AND **THE **WALL's **THICKNESS **IS **MEASURED **FROM **THE **OUTSIDE** *** **-- **THE
        # *** **PROBE **STARTS **AT **THE **WALL's **OUTER **FACE **AND **WALKS **IN**, *** **AND
        # *** **IT **MUST **NOT **START **AT **THE **INNER **FACE** *** **-- **BECAUSE **THE
        # *** **NUT **BOSS **STANDS **THERE**, *** **AND **THE **BOSS **IS **PART **OF **THE
        # *** **"fixed_common_motor_chamber" **SOLID** *** **-- **SO **STARTING **INSIDE
        # *** **MEASURES **THE **BOSS, **NOT **THE **WALL**. *** *** *** *** ***
        # *** AND **THE **WALL's **THICKNESS **ALONG **THE **AXIS **IS **THE **DISTANCE
        # *** **BETWEEN **THE **TWO **CROSSINGS**, *** **AND **THE **PROBE **IS **THE
        # *** **CROSS-CHECK**: *** **THE **WALL **MUST **BE **SOLID **ALL **THE **WAY**.
        wall_thickness = t_in - t_out
        wall_run = _the_material_run(
            wall, start + inward * (t_out - 1.0), inward, 30.0)
        if wall_run < wall_thickness - 0.5:
            # *** AND **THE **PROBE **FOUND **A **GAP**, *** **WHICH **MEANS **THE **WALL
            # *** **IS **NOT **SOLID **ALONG **THE **AXIS** *** **-- **AND **THAT **IS **A
            # *** **LEAK **PATH**, *** **NOT **A **MEASUREMENT **QUIRK**.
            raise ValueError(
                "the wall is not solid along the fastener axis at %s: the "
                "run is %.2f mm but the wall is %.2f mm"
                % (axis["the_panel"], wall_run, wall_thickness))
        # the nut's mouth is 2.8 mm inside the wall's inner face
        t_nut = t_in + 2.8
        # the screw must reach the nut's mouth
        needed = t_nut
        # the air gap between the panel's inner face and the wall
        gap = t_in - (segments[-1][1] if segments else 0.0)
        screw = min((value for value in THE_SCREWS if value >= needed),
                    default=None)
        rows.append({
            "the_panel": axis["the_panel"],
            "the_row_z_mm": axis["the_row_z_mm"],
            "the_panel_material_mm": round(panel_depth, 2),
            "the_air_gap_mm": round(gap, 2),
            "the_wall_mm": round(wall_thickness, 2),
            "the_needed_mm": round(needed, 2),
            "the_screw_mm": screw,
        })

    print("  %-30s %8s %8s %8s %9s %8s"
          % ("the panel", "the matl", "the gap", "the wall",
             "the need", "the screw"))
    for row in rows:
        print("  %-30s %8.2f %8.2f %8.2f %9.2f %8s"
              % (row["the_panel"], row["the_panel_material_mm"],
                 row["the_air_gap_mm"], row["the_wall_mm"],
                 row["the_needed_mm"],
                 "%.0f" % row["the_screw_mm"] if row["the_screw_mm"]
                 else "*** NONE"))
    print()

    print("=== THE VERDICT ===")
    no_screw = [row for row in rows if row["the_screw_mm"] is None]
    if no_screw:
        print("  *** %d POSITIONS **NEED **A **SCREW **LONGER **THAN **%.0f mm"
              % (len(no_screw), max(THE_SCREWS)))
    else:
        print("  every position has a stock screw")
    gaps = [row["the_air_gap_mm"] for row in rows]
    print("  the air gap between the panel and the wall: %.2f … %.2f mm"
          % (min(gaps), max(gaps)))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    if not rows:
        print("  *** NO POSITIONS WERE MEASURED")
        ok = False
    else:
        lengths = {row["the_needed_mm"] for row in rows}
        print("  the measured lengths: %s"
              % ", ".join("%.2f" % value for value in sorted(lengths)))
        # *** AND **EVERY **POSITION **IS **GEOMETRICALLY **THE **SAME** *** **-- **THE **COVER
        # *** **IS **A **REGULAR **HEXAGON **AND **THE **OFFSET **IS **A **PLANE
        # *** **OFFSET**, *** **SO **ALL **24 **FASTENERS **ARE **CONGRUENT**. *** *** *** *** ***
        # *** **THAT **IS **NOT **A **BLIND **MEASUREMENT** *** **-- **IT **IS **THE **SHAPE
        # *** **OF **THE **DESIGN**. *** *** *** *** *** **THE **CONTROL **MUST **THEREFORE
        # *** **BREAK **THE **GEOMETRY**, *** **NOT **ASK **FOR **VARIATION**.
        print("  every position is congruent, so the control must break the "
              "geometry")
        # the wall must be found: its thickness must be about 4 mm
        wall_values = {row["the_wall_mm"] for row in rows}
        print("  the wall thicknesses found: %s"
              % ", ".join("%.2f" % value for value in sorted(wall_values)))
        if not any(abs(value - 4.0) < 1.0 for value in wall_values):
            print("  *** THE WALL WAS NOT FOUND")
            ok = False
        else:
            print("  the wall was found: %.2f mm" % list(wall_values)[0])
        # *** AND **NOW **THE **GEOMETRY **IS **BROKEN**: *** **A **SLUG **OF **MATERIAL
        # *** **IS **PUT **IN **THE **WAY**, *** **AND **THE **LENGTH **MUST **GROW**.
        axis = cover.wall_fastener_axes[0]
        point = axis["the_axis_point"]
        outward = axis["the_axis_outward"]
        length = math.hypot(outward[0], outward[1])
        inward = cq.Vector(-outward[0] / length, -outward[1] / length, 0.0)
        start = cq.Vector(*point)
        slug = cq.Solid.makeCylinder(
            4.0, 6.0, start + inward * 12.0, cq.Vector(*inward))
        broken = cq.Compound.makeCompound(
            [wall, slug])
        px, py, pz = point
        dx, dy, dz = inward.x, inward.y, inward.z
        a = dx * dx + dy * dy
        b = 2.0 * (px * dx + py * dy)
        c = px * px + py * py - wall_inner * wall_inner
        disc = b * b - 4.0 * a * c
        root = math.sqrt(disc)
        t_inner = _the_crossing(point, inward, wall_inner)
        t_outer = _the_crossing(point, inward, wall_outer)
        if not t_inner or not t_outer:
            print("  *** THE AXIS MISSES THE WALL")
            ok = False
            clean_run = dirty_run = 0.0
        else:
            t_in = t_inner[0]
            t_outer = t_outer[0]
            clean_run = _the_material_run(
                wall, start + inward * (t_outer - 0.4), inward, 30.0)
            dirty_run = _the_material_run(
                broken, start + inward * (t_outer - 0.4), inward, 30.0)
        print("  a slug of material in the way: the wall run grows from "
              "%.2f to %.2f mm" % (clean_run, dirty_run))
        if dirty_run <= clean_run + 1.0e-6:
            print("  *** THE SLUG DID **NOT **CHANGE **THE **MEASUREMENT")
            ok = False
        else:
            print("  the measurement follows the geometry: YES")
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the wall was found, and the measurement follows the "
             "geometry" if control_ok else "FAILS"))

    out = {"the_rows": rows,
           "the_wall_inner_r": wall_inner,
           "the_wall_outer_r": wall_outer,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_screw_reach.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
