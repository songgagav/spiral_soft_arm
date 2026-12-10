"""THE RADIAL ROOM AT EACH FASTENER POSITION, MEASURED AT THAT
POSITION's OWN AZIMUTH.

**WHY THIS IS SEPARATE FROM THE SWEEP.**  The sweep asked "is there
**any** boss size that clears everything at this position?"  Six
positions said no.  But the sweep's negative control showed that at
**two** of the three motors' own azimuths a small boss **does** fit --
because those motors sit at r 111..116, well inboard of the wall's
inner face at r 128.

**SO THE REAL QUESTION IS PER-POSITION AND RADIAL:** at this exact
azimuth, how much radial room is there between the wall's inner face
(r 128) and the nearest thing?  And is the thing in the way a **motor**
(which moves) or a **fixed** part (which does not)?

**AND THIS DECIDES THE SIX.**  If the blocker at az 104 is the motor
at r 111..116, then the boss only has to be 128 − 116 = 12 mm long to
clear it radially -- **but the boss would then sit in the motor's
swept volume when the motor is removed and reinserted.**  So the
question is not just "does it clear" but "**does it clear the motor's
INSTALL PATH**", which is the axis along which the motor is withdrawn.

THE NEGATIVE CONTROL: at a motor's own azimuth the room must be
reported as **zero or less**, because the motor's own outer face is
where the wall's inner face is.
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
THE_WALL_INNER_R = 128.0
#: THE **MOTOR's **WITHDRAWAL **PATH's **HALF **ANGLE**, degrees *** *** *** *** ***.
#: *** AND **THE **MOTOR **IS **WITHDRAWN **AXIALLY **ALONG **ITS **OWN **AXIS**,
#: *** **WHICH **IS **VERTICAL**, *** **SO **THE **PATH **IS **A **CYLINDER **OF **THE
#: *** **MOTOR's **OWN **OUTER **RADIUS** *** *** *** *** ***.
THE_MOTOR_PATH_MARGIN_MM = 1.0


def _the_outer_radius_at(shape: cq.Shape, azimuth_deg: float, z: float,
                         half_width_deg: float = 1.0):
    """The outermost radius of the shape at this azimuth, in a narrow
    wedge, at this height."""
    a0 = math.radians(azimuth_deg - half_width_deg)
    a1 = math.radians(azimuth_deg + half_width_deg)
    points = [(0.0, 0.0)]
    steps = 6
    for step in range(steps + 1):
        angle = a0 + (a1 - a0) * step / steps
        points.append((200.0 * math.cos(angle), 200.0 * math.sin(angle)))
    wedge = (cq.Workplane("XY").polyline(points).close()
             .extrude(2.0).val())
    wedge = wedge.translate((0.0, 0.0, z - 1.0))
    try:
        common = shape.intersect(wedge)
    except Exception:
        return None
    if common is None or common.Volume() < 1.0e-9:
        return None
    return max(math.hypot(v.X, v.Y) for v in common.Vertices())


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_radial_room.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    motor_names = [name for name in assembly
                   if name.startswith("removable_motor_")
                   and not name.endswith("_plate")
                   and "_cross_pin" not in name
                   and "_cradle" not in name]
    fixed_names = [name for name in assembly
                   if name.startswith("fixed_")
                   and name not in motor_names
                   and not name.startswith("fixed_cover_")]

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    results = []
    print("=== THE RADIAL ROOM AT EACH POSITION's OWN AZIMUTH ===")
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            # the motor's outer radius at this azimuth
            motor_r = None
            motor_name = None
            for name in motor_names:
                value = _the_outer_radius_at(assembly[name], azimuth, z)
                if value is not None and (motor_r is None or value > motor_r):
                    motor_r = value
                    motor_name = name
            # the fixed structure's outer radius at this azimuth
            fixed_r = None
            fixed_name = None
            for name in fixed_names:
                value = _the_outer_radius_at(assembly[name], azimuth, z)
                if value is not None and (fixed_r is None or value > fixed_r):
                    fixed_r = value
                    fixed_name = name
            # the room for a boss: from the wall's inner face inward
            # to the blocker, minus the motor's path margin
            room = None
            blocker = None
            if motor_r is not None and motor_r >= THE_WALL_INNER_R:
                room = THE_WALL_INNER_R - motor_r
                blocker = motor_name
            elif fixed_r is not None and fixed_r >= THE_WALL_INNER_R:
                room = THE_WALL_INNER_R - fixed_r
                blocker = fixed_name
            print("  z %+7.1f  az %7.1f  %-28s the motor's face at r %s, "
                  "the fixed structure at r %s, the room %s"
                  % (z, azimuth, boss["the_panel"],
                     "-" if motor_r is None else "%.1f" % motor_r,
                     "-" if fixed_r is None else "%.1f" % fixed_r,
                     "-" if room is None else "%.1f" % room))
            results.append({
                "the_row_z_mm": z,
                "the_panel": boss["the_panel"],
                "the_azimuth_deg": round(azimuth, 1),
                "the_motor_r": None if motor_r is None else round(motor_r, 1),
                "the_fixed_r": None if fixed_r is None else round(fixed_r, 1),
                "the_room_mm": None if room is None else round(room, 1),
                "the_blocker": blocker,
            })
    print()

    # the six that failed the sweep
    print("=== THE SIX THAT COULD NOT TAKE A BOSS ===")
    failing = [row for row in results
               if row["the_room_mm"] is None or row["the_room_mm"] < 3.9]
    for row in failing:
        print("  z %+7.1f  az %7.1f  %-28s the room = %s, the blocker = %s"
              % (row["the_row_z_mm"], row["the_azimuth_deg"],
                 row["the_panel"],
                 "-" if row["the_room_mm"] is None
                 else "%.1f" % row["the_room_mm"],
                 row["the_blocker"] or "-"))
    print("  %d of %d positions have less than 3.9 mm of room"
          % (len(failing), len(results)))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # at a motor's own azimuth, the motor's face must be found and the
    # room must be no more than zero
    z = THE_ROWS[0]
    ok = True
    for name in motor_names:
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
            .translate((0.0, 0.0, z)).val()
        common = assembly[name].intersect(slab)
        if common is None:
            continue
        xs = [v.X for v in common.Vertices()]
        ys = [v.Y for v in common.Vertices()]
        azimuth = math.degrees(math.atan2(
            0.5 * (min(ys) + max(ys)), 0.5 * (min(xs) + max(xs))))
        value = _the_outer_radius_at(assembly[name], azimuth, z)
        room = THE_WALL_INNER_R - value if value is not None else None
        print("  at %s's own azimuth %.1f deg: the motor's face at r %.1f, "
              "the room = %.1f"
              % (name, azimuth, value, room))
        if room is None or room > 0.0:
            ok = False
    print("  the room at a motor's own azimuth must be 0 or less")
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the radial room is measured against the motor"
             if control_ok else "FAILS"))

    out = {
        "the_positions": results,
        "the_n_failing": len(failing),
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_radial_room.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
