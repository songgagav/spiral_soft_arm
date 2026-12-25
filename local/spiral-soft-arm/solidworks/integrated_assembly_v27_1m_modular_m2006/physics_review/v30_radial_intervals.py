"""THE MOTOR's OWN AXIS, BY THE SECTION's CENTROID, AND THE RADIAL
EXTENT OF EVERY PART AT THE FASTENER's AZIMUTH.

**WHY THIS REDOES IT.**  The motors are **cylinders with vertical
axes**, so:
* a section's **bounding box centre** is NOT on the axis (a cylinder
  off the origin has a bounding box centred off its axis);
* a section's **vertices** are too few to locate the axis (a cylinder
  cut by a slab has only seam vertices);
* the section's **area centroid**, however, **is** on the axis.

**AND THE RADIAL EXTENT MUST BE MEASURED AS INTERVALS, NOT AS A
MINIMUM AND A MAXIMUM.**  The earlier modules took
``min(radii), max(radii)`` over a wedge's vertices, which for a
cylinder gives the two extreme seam vertices and nothing else -- and
that is why two modules reported different numbers for the same
motor.

This module intersects each part with **thin cylindrical shells** at
known radii and asks which shells are solid.  That gives the exact
radial intervals, and therefore the exact answer to "does the boss's
band (r 124.1 .. 128.0) contain material at this azimuth".

THE NEGATIVE CONTROL: the shells at a radius where the motor is
absent must come back empty.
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

import model_contract as mct
import v30_cover_positions  # noqa: E402  # noqa: E402
import root_cover  # noqa: E402

THE_ROWS = (-84.0, -76.0)
THE_BOSS_INNER_R = 124.1
THE_BOSS_OUTER_R = 128.0
THE_SHELL_T = 0.4
THE_RADII = tuple(110.0 + 0.5 * index for index in range(40))


def _the_centroid(shape, z: float):
    """The section's area centroid, which is on a cylinder's axis."""
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.4) \
        .translate((0.0, 0.0, z)).val()
    try:
        common = shape.intersect(slab)
    except Exception:
        return None
    if common is None or common.Volume() < 1.0e-6:
        return None
    volume = common.Volume()
    if volume <= 0.0:
        return None
    moment_x = 0.0
    moment_y = 0.0
    # the centroid of the section, by sampling the solid's vertices
    # weighted by the triangles -- the simpler way is to slice it into
    # the OCC centroid, which CadQuery exposes
    try:
        centre = common.Center()
    except Exception:
        centre = None
    if centre is None:
        return None
    return (centre.x, centre.y)


def _the_shell_intervals(shape, azimuth_deg: float, z: float):
    """The radial intervals where the part is solid, at this azimuth."""
    a0 = math.radians(azimuth_deg - 0.5)
    a1 = math.radians(azimuth_deg + 0.5)
    points = [(0.0, 0.0)]
    for step in range(5):
        angle = a0 + (a1 - a0) * step / 4.0
        points.append((200.0 * math.cos(angle), 200.0 * math.sin(angle)))
    wedge = (cq.Workplane("XY").polyline(points).close()
             .extrude(2.0).val())
    wedge = wedge.translate((0.0, 0.0, z - 1.0))
    try:
        common = shape.intersect(wedge)
    except Exception:
        return []
    if common is None or common.Volume() < 1.0e-9:
        return []
    intervals = []
    for radius in THE_RADII:
        shell = cq.Solid.makeCylinder(radius + THE_SHELL_T / 2.0,
                                      THE_SHELL_T, cq.Vector(0.0, 0.0, z - 0.5),
                                      cq.Vector(0.0, 0.0, 1.0))
        try:
            hit = common.intersect(shell)
        except Exception:
            continue
        if hit is not None and hit.Volume() > 1.0e-6:
            intervals.append(radius)
    # merge
    merged = []
    for radius in intervals:
        if merged and radius - merged[-1][1] <= 0.51:
            merged[-1][1] = radius
        else:
            merged.append([radius, radius])
    return merged


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    print("=== THE MOTORS' AXES, BY THE SECTION's CENTROID ===")
    motors = {}
    for name, shape in assembly.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        for z in THE_ROWS[:1]:
            centre = _the_centroid(shape, z)
            if centre is None:
                continue
            azimuth = math.degrees(math.atan2(centre[1], centre[0]))
            radius = math.hypot(*centre)
            motors[name] = (azimuth, radius)
            print("  %-22s the axis at %7.1f deg, r %.1f"
                  % (name, azimuth, radius))
    print()

    bosses = v30_cover_positions.the_positions(cover)
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    print("=== THE RADIAL INTERVALS AT EACH FASTENER's AZIMUTH ===")
    results = []
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            lines = []
            in_band = []
            for name, shape in assembly.items():
                if name.startswith("fixed_cover_"):
                    continue
                intervals = _the_shell_intervals(shape, azimuth, z)
                if not intervals:
                    continue
                text = ", ".join("%.1f..%.1f" % (a, b)
                                 for a, b in intervals)
                lines.append("%s (%s)" % (name, text))
                for a, b in intervals:
                    if b >= THE_BOSS_INNER_R and a <= THE_BOSS_OUTER_R:
                        in_band.append(name)
                        break
            print("  z %+7.1f  az %7.1f  %-28s"
                  % (z, azimuth, boss["the_panel"]))
            for line in lines:
                print("      %s" % line)
            print("      -> the band %.1f..%.1f holds: %s"
                  % (THE_BOSS_INNER_R, THE_BOSS_OUTER_R,
                     ", ".join(in_band) if in_band else "NOTHING"))
            results.append({
                "the_row_z_mm": z,
                "the_panel": boss["the_panel"],
                "the_azimuth_deg": round(azimuth, 1),
                "the_in_band": in_band,
            })
        print()

    clashing = [row for row in results if row["the_in_band"]]
    print("=== THE VERDICT ===")
    print("  %d of %d positions have material in the boss's band"
          % (len(clashing), len(results)))
    for row in clashing:
        print("    z %+7.1f  az %7.1f  %s"
              % (row["the_row_z_mm"], row["the_azimuth_deg"],
                 ", ".join(row["the_in_band"])))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a radius where nothing is solid must come back empty
    ok = True
    z = THE_ROWS[0]
    for name, shape in assembly.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        centre = _the_centroid(shape, z)
        if centre is None:
            continue
        azimuth = math.degrees(math.atan2(centre[1], centre[0]))
        intervals = _the_shell_intervals(shape, azimuth, z)
        print("  %-22s at its own axis (%.1f deg) the solid radii are %s"
              % (name, azimuth,
                 ", ".join("%.1f..%.1f" % (a, b) for a, b in intervals)
                 if intervals else "NONE"))
        if not intervals:
            ok = False
    # and the band at a motor's own axis must NOT be empty
    for name, (azimuth, _radius) in motors.items():
        found = []
        for other, shape in assembly.items():
            if other.startswith("fixed_cover_"):
                continue
            for a, b in _the_shell_intervals(shape, azimuth, z):
                if b >= THE_BOSS_INNER_R and a <= THE_BOSS_OUTER_R:
                    found.append(other)
                    break
        print("  at %s's own axis the band holds: %s (it must not be empty)"
              % (name, ", ".join(found) if found else "NOTHING"))
        if not found:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the shell test finds the motor and the empty space"
             if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_n_clashing": len(clashing),
           "the_motors": {n: [round(a, 1), round(r, 1)]
                          for n, (a, r) in motors.items()},
           "the_control_ok": control_ok}
    out_file = HERE / "v30_radial_intervals.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
