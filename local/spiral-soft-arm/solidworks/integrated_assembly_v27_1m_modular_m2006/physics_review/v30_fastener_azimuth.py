"""WHERE EXACTLY MUST THE FASTENERS GO, TO CLEAR THE MOTORS?

**THE PROBLEM.**  Each panel carries two fasteners per row, at
**+-35 mm tangentially** from the panel's normal, on a circle of
radius 144.69 mm.  The three motors sit at azimuths **-14.8, 105.2
and -134.8 degrees**, with outer faces at r 111..126.

**AND THREE OF THE TWELVE POSITIONS IN EACH ROW SIT DIRECTLY IN
FRONT OF A MOTOR**, so the nut boss cannot be fitted there.

**THE FIX IS A TANGENTIAL SHIFT.**  The fastener's azimuth is
determined by its tangent offset, so moving the offset moves the
azimuth.  This module computes:

* each fastener's azimuth as a function of its tangent offset;
* how much room there is at that azimuth, measured from the wall's
  inner face (r 128) to the motor's outer face **at that azimuth**;
* and the **smallest shift** that gives every position at least the
  3.9 mm a nut boss needs.

**AND THE SHIFT MUST ALSO KEEP THE FASTENER ON THE PANEL.**  The
panel's half-width is 158.0 mm, so a tangent offset beyond that is
off the panel.  The module reports the offset range that is both on
the panel and clear of the motors.

THE NEGATIVE CONTROL: at a motor's own azimuth the room must be
**zero or less** -- the motor's face is where the wall's face is.
If the room were positive there, the whole finding would be wrong.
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

#: THE **FASTENER's **AXIS **RADIUS**, mm *** *** *** *** ***.
THE_AXIS_R = 144.69
#: THE **CHAMBER's **INNER **FACE**, mm *** *** *** *** ***.
THE_WALL_INNER_R = 128.0
#: THE **ROOM **A **NUT **BOSS **NEEDS**, mm *** *** *** *** ***.
THE_BOSS_NEEDS_MM = 3.9
#: THE **PANEL's **HALF-WIDTH**, mm *** *** *** *** ***.
THE_PANEL_HALF_WIDTH_MM = 158.0
#: THE **CANDIDATE **TANGENTIAL **OFFSETS**, mm *** *** *** *** ***.
THE_OFFSETS = tuple(float(value) for value in range(10, 96, 1))


def _the_motor_azimuths(assembly, z: float):
    """The azimuth of each motor's centre, and its outer face radius
    there."""
    out = []
    for name, shape in assembly.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
            .translate((0.0, 0.0, z)).val()
        try:
            common = shape.intersect(slab)
        except Exception:
            continue
        if common is None:
            continue
        xs = [v.X for v in common.Vertices()]
        ys = [v.Y for v in common.Vertices()]
        centre = (0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)))
        azimuth = math.degrees(math.atan2(centre[1], centre[0]))
        out.append({
            "the_name": name,
            "the_azimuth_deg": azimuth,
            "the_centre_r": math.hypot(*centre),
        })
    return out


def _the_motor_face_r(assembly, azimuth_deg: float, z: float):
    """The motor's outer radius at this azimuth."""
    best = None
    for name, shape in assembly.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        a0 = math.radians(azimuth_deg - 1.0)
        a1 = math.radians(azimuth_deg + 1.0)
        points = [(0.0, 0.0)]
        for step in range(7):
            angle = a0 + (a1 - a0) * step / 6.0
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
        value = max(math.hypot(v.X, v.Y) for v in common.Vertices())
        if best is None or value > best:
            best = value
    return best


def _the_azimuth(normal_deg: float, tangent_offset_mm: float,
                 radius: float) -> float:
    """The fastener's azimuth, given the panel's normal and the
    tangent offset."""
    normal = math.radians(normal_deg)
    # the tangent direction, 90 degrees from the normal
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = radius * math.cos(normal) + tangent_offset_mm * tx
    y = radius * math.sin(normal) + tangent_offset_mm * ty
    return math.degrees(math.atan2(y, x))


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_fastener_azimuth.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)
    cfg = contract.integration["root_cover"]

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    offsets = [float(value) for value in
               cfg["panel_fastener_tangent_offsets_mm"]]
    print("THE FASTENER's TANGENTIAL OFFSETS: %s" % offsets)
    print("THE AXIS RADIUS: %.2f mm" % THE_AXIS_R)
    print()

    z = -80.0
    motors = _the_motor_azimuths(assembly, z)
    print("=== THE MOTORS AT z = %.1f ===" % z)
    for motor in motors:
        face = _the_motor_face_r(assembly, motor["the_azimuth_deg"], z)
        print("  %-20s at %7.1f deg, r %.1f, its face at r %s"
              % (motor["the_name"], motor["the_azimuth_deg"],
                 motor["the_centre_r"],
                 "-" if face is None else "%.1f" % face))
    print()

    # the panels' normals: the lower panels' normals and the upper's
    # *** AND **THE **PANEL's **NORMAL **AND **THE **MOTOR's **AZIMUTH **MUST **BE
    # *** *** *** *** *** **COMPARED **LIKE **WITH **LIKE** *** *** *** *** ***.
    print("=== THE FASTENER's AZIMUTH AS A FUNCTION OF ITS OFFSET ===")
    rows = []
    for normal_deg in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0):
        line = "  the panel's normal at %5.1f deg :" % normal_deg
        for offset in offsets:
            azimuth = _the_azimuth(normal_deg, offset, THE_AXIS_R)
            line += "  %+6.1f -> %7.1f deg" % (offset, azimuth)
        print(line)
    print()

    # the clearance, for each panel normal and each candidate offset
    print("=== THE ROOM AT EACH CANDIDATE OFFSET ===")
    print("  (the room = the wall's inner face minus the motor's face,")
    print("   measured at that azimuth; the boss needs %.1f mm)"
          % THE_BOSS_NEEDS_MM)
    best_offsets = {}
    for normal_deg in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0):
        print()
        print("  the panel's normal at %5.1f deg:" % normal_deg)
        clear_offsets = []
        for offset in THE_OFFSETS:
            azimuth = _the_azimuth(normal_deg, offset, THE_AXIS_R)
            face = _the_motor_face_r(assembly, azimuth, z)
            room = None
            if face is not None and face >= THE_WALL_INNER_R:
                room = THE_WALL_INNER_R - face
            on_panel = abs(offset) <= THE_PANEL_HALF_WIDTH_MM
            clear = (room is None or room >= THE_BOSS_NEEDS_MM)
            if clear and on_panel:
                clear_offsets.append(offset)
            if abs(offset) % 10 == 0 or offset in offsets:
                print("    the offset %+5.1f mm -> az %7.1f deg, the room %s, "
                      "on the panel %s, CLEAR %s"
                      % (offset, azimuth,
                         "-" if room is None else "%5.1f" % room,
                         "yes" if on_panel else "NO",
                         "yes" if clear else "NO"))
        # the smallest magnitude that clears, on both sides
        left = [value for value in clear_offsets if value < 0]
        right = [value for value in clear_offsets if value > 0]
        nearest_left = max(left) if left else None
        nearest_right = min(right) if right else None
        print("    -> the nearest clear offset on each side: %s and %s"
              % (nearest_left, nearest_right))
        best_offsets[normal_deg] = {
            "the_left": nearest_left, "the_right": nearest_right}
    print()

    print("=== THE VERDICT ===")
    print("  the current offsets %s give:" % offsets)
    for normal_deg in (0.0, 60.0, 120.0, 180.0, 240.0, 300.0):
        for offset in offsets:
            azimuth = _the_azimuth(normal_deg, offset, THE_AXIS_R)
            face = _the_motor_face_r(assembly, azimuth, z)
            room = None
            if face is not None and face >= THE_WALL_INNER_R:
                room = THE_WALL_INNER_R - face
            print("    the normal %5.1f, the offset %+5.1f -> az %7.1f, "
                  "the room %s"
                  % (normal_deg, offset, azimuth,
                     "-" if room is None else "%5.1f" % room))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    for motor in motors:
        azimuth = motor["the_azimuth_deg"]
        face = _the_motor_face_r(assembly, azimuth, z)
        room = THE_WALL_INNER_R - face if face is not None else None
        print("  at %s's own azimuth %.1f deg: the face at r %s, the room "
              "= %s (it must be 0 or less)"
              % (motor["the_name"], azimuth,
                 "-" if face is None else "%.1f" % face,
                 "-" if room is None else "%.1f" % room))
        if room is None or room > 0.0:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the room is measured against the motor's face"
             if control_ok else "FAILS"))

    out = {
        "the_motors": motors,
        "the_best_offsets": best_offsets,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_fastener_azimuth.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
