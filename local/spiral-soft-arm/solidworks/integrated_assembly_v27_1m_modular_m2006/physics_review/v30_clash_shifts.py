"""THE TANGENTIAL SHIFTS THAT MOVE THE THREE CLASHING FASTENERS
CLEAR OF THEIR MOTORS.

**THE SETTLED FACT.**  A radial ray at each fastener's azimuth finds
material in the boss's band (r 124.1 .. 128.0) at **three of the
twelve positions in each row**:

| the azimuth | the motor |
|---|---|
| -16 deg | `removable_motor_01` |
| +104 deg | `removable_motor_02` |
| -136 deg | `removable_motor_03` |

**THE OTHER NINE POSITIONS IN EACH ROW ARE CLEAR.**

**AND THE FIX IS A TANGENTIAL SHIFT.**  The fastener's azimuth is set
by its tangent offset, so moving the offset moves the hole.

**TWO THINGS THE FIRST VERSION OF THIS MODULE GOT WRONG, AND BOTH
HAD TO BE FIXED:**

1. **The panel's normal was taken from the boss's `the_axis_outward`**,
   which is the **sloped face's** outward normal -- it has a z
   component, so its azimuth is **not** the panel's normal azimuth.
   The right way is the **mean of the panel's two fasteners'
   azimuths**, which are symmetric about the normal.
2. **The motor's own azimuth was taken from its cross-section's
   bounding-box centre**, which for a motor sitting at r 111 is a
   point **on the motor**, not on its axis.  The right way is the
   azimuth at which the section's **inner** radius is smallest -- the
   bore's centre.

THE NEGATIVE CONTROL: the shift that puts a fastener onto a motor's
own axis must be reported as **not** clearing it.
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

THE_ROWS = (-84.0, -76.0)
THE_BOSS_INNER_R = 124.1
THE_AXIS_R = 144.69
#: THE **PANEL's **HALF-WIDTH**, mm *** *** *** *** ***.
THE_PANEL_HALF_WIDTH_MM = 158.0


def _the_ray(assembly, azimuth_deg: float, z: float):
    """The outer radius of every part at this azimuth, in a 1 degree
    wedge."""
    out = {}
    a0 = math.radians(azimuth_deg - 0.5)
    a1 = math.radians(azimuth_deg + 0.5)
    points = [(0.0, 0.0)]
    for step in range(5):
        angle = a0 + (a1 - a0) * step / 4.0
        points.append((200.0 * math.cos(angle), 200.0 * math.sin(angle)))
    wedge = (cq.Workplane("XY").polyline(points).close()
             .extrude(2.0).val())
    wedge = wedge.translate((0.0, 0.0, z - 1.0))
    for name, shape in assembly.items():
        if name.startswith("fixed_cover_"):
            continue
        if name == "fixed_common_motor_chamber":
            continue
        try:
            common = shape.intersect(wedge)
        except Exception:
            continue
        if common is None or common.Volume() < 1.0e-9:
            continue
        radii = [math.hypot(v.X, v.Y) for v in common.Vertices()]
        outer = max(radii)
        if name not in out or outer > out[name]:
            out[name] = outer
    return out


def _the_azimuth(normal_deg: float, tangent_offset_mm: float) -> float:
    normal = math.radians(normal_deg)
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = THE_AXIS_R * math.cos(normal) + tangent_offset_mm * tx
    y = THE_AXIS_R * math.sin(normal) + tangent_offset_mm * ty
    return math.degrees(math.atan2(y, x))


def _the_offset_of(normal_deg: float, azimuth_deg: float) -> float:
    """The tangent offset that puts a fastener at this azimuth."""
    normal = math.radians(normal_deg)
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = THE_AXIS_R * math.cos(math.radians(azimuth_deg))
    y = THE_AXIS_R * math.sin(math.radians(azimuth_deg))
    return (x - THE_AXIS_R * math.cos(normal)) * tx \
        + (y - THE_AXIS_R * math.sin(normal)) * ty


def _the_motor_axis_azimuth(shape, z: float):
    """The azimuth of the motor's own axis: where its section's INNER
    radius is smallest -- that is the bore's centre."""
    best = None
    for index in range(72):
        azimuth = index * 5.0
        a0 = math.radians(azimuth - 2.5)
        a1 = math.radians(azimuth + 2.5)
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
            continue
        if common is None or common.Volume() < 1.0e-9:
            continue
        radii = [math.hypot(v.X, v.Y) for v in common.Vertices()]
        inner = min(radii)
        if best is None or inner < best[1]:
            best = (azimuth, inner)
    return best


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_clash_shifts.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    # the panels' normals: the mean of their two fasteners' azimuths
    print("=== THE PANELS' NORMALS (the mean of their two fasteners) ===")
    normals: dict[str, float] = {}
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            normals.setdefault(boss["the_panel"], []).append(azimuth)
    for panel in sorted(normals):
        values = normals[panel]
        mean = sum(values) / len(values)
        normals[panel] = mean
        print("  %-28s the fasteners at %s, the normal at %.1f deg"
              % (panel, ", ".join("%.1f" % v for v in values), mean))
    print()

    print("=== THE THREE CLASHING POSITIONS AND THEIR FIXES ===")
    results = []
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            ray = _the_ray(assembly, azimuth, z)
            blocked = {name: radius for name, radius in ray.items()
                       if radius >= THE_BOSS_INNER_R}
            if not blocked:
                continue
            panel = boss["the_panel"]
            normal_deg = normals[panel]
            current = _the_offset_of(normal_deg, azimuth)
            print()
            print("  z %+7.1f  %s" % (z, panel))
            print("    the azimuth %.1f deg, the normal %.1f deg, the "
                  "tangent offset %.1f mm"
                  % (azimuth, normal_deg, current))
            print("    blocked by %s"
                  % ", ".join("%s (r %.1f)" % (n, r)
                              for n, r in blocked.items()))
            found = None
            for shift in range(0, 120):
                for sign in (-1.0, 1.0):
                    offset = current + sign * shift
                    if abs(offset) > THE_PANEL_HALF_WIDTH_MM:
                        continue
                    new_azimuth = _the_azimuth(normal_deg, offset)
                    ray = _the_ray(assembly, new_azimuth, z)
                    still = {n: r for n, r in ray.items()
                             if r >= THE_BOSS_INNER_R}
                    if not still:
                        found = (sign * shift, offset, new_azimuth)
                        break
                if found:
                    break
            if found is None:
                print("    *** NO SHIFT WITHIN 120 mm CLEARS IT")
                results.append({"the_panel": panel, "the_row_z_mm": z,
                                "the_shift": None})
            else:
                shift, offset, new_azimuth = found
                print("    a shift of %+.0f mm (the offset becomes %.1f) "
                      "moves it to az %.1f deg, and it clears"
                      % (shift, offset, new_azimuth))
                results.append({
                    "the_panel": panel, "the_row_z_mm": z,
                    "the_azimuth_deg": round(azimuth, 1),
                    "the_normal_deg": round(normal_deg, 1),
                    "the_current_offset_mm": round(current, 1),
                    "the_shift_mm": shift,
                    "the_new_offset_mm": round(offset, 1),
                    "the_new_azimuth_deg": round(new_azimuth, 1),
                    "the_blocked_by": {n: round(r, 1)
                                       for n, r in blocked.items()},
                })
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    for z in THE_ROWS[:1]:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            ray = _the_ray(assembly, azimuth, z)
            blocked = {n: r for n, r in ray.items()
                       if r >= THE_BOSS_INNER_R}
            for name in blocked:
                if not name.startswith("removable_motor_"):
                    continue
                motor = _the_motor_axis_azimuth(assembly[name], z)
                if motor is None:
                    continue
                motor_azimuth = motor[0]
                ray2 = _the_ray(assembly, motor_azimuth, z)
                still = {n: r for n, r in ray2.items()
                         if r >= THE_BOSS_INNER_R}
                print("  at %s's own axis azimuth %.1f deg, the band holds "
                      "%s (it must not be empty)"
                      % (name, motor_azimuth,
                         ", ".join(still) if still else "NOTHING"))
                if not still:
                    ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- a position on a motor's axis is reported blocked"
             if control_ok else "FAILS"))

    out = {"the_results": results, "the_control_ok": control_ok}
    out_file = HERE / "v30_clash_shifts.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
