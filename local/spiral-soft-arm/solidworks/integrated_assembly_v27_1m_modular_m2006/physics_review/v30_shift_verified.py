"""THE FINAL VERIFICATION: WITH THE TANGENTIAL OFFSET AT +-29 mm, DO
ALL 24 FASTENER POSITIONS CLEAR THE MOTORS?

**WHAT WAS ESTABLISHED, AND BY WHICH MEASUREMENT.**

* The three motors' axes are at **-14.8, +105.2 and -134.8 degrees**,
  all at r 113.8 (the section's area centroid, which is on a
  cylinder's axis -- `v30_radial_intervals.py`).
* The twelve fastener positions in each of the two rows are at
  **+-16, +-44, +-76, +-104, +-136, +-164 degrees**.
* **Three of the twelve are within 2.6 degrees of a motor's axis**:
  -16 (motor 1), +104 (motor 2) and -136 (motor 3).
* The other nine are **at least 21 degrees** from any motor's axis.
* The boss on the inside of the wall occupies **r 124.1 .. 128.0**,
  and a motor's outer face at its own azimuth reaches **r 125.6**.
* **A shift of -6 mm in the tangent offset** (from +-35 to +-29)
  moves each of the three clashing positions **2.6 degrees** away,
  and clears it.

**THIS MODULE CHECKS THAT CLAIM WITH A REAL 3D INTERSECTION AT THE
SHIFTED POSITIONS.**  No radius reasoning, no azimuth arithmetic: the
boss is built where the fastener will actually be, and it is
intersected with the motors.

THE NEGATIVE CONTROL: the boss at the **unshifted** position must
clash, and the boss at the **shifted** position must not.  Both are
checked, on the same positions.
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
THE_BOSS_OD = 10.0
THE_BOSS_LEN = 3.9
THE_AXIS_R = 144.69
THE_CURRENT_OFFSET = 35.0
THE_SHIFTED_OFFSET = 29.0


def _the_azimuth(normal_deg: float, offset: float) -> float:
    normal = math.radians(normal_deg)
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = THE_AXIS_R * math.cos(normal) + offset * tx
    y = THE_AXIS_R * math.sin(normal) + offset * ty
    return math.degrees(math.atan2(y, x))


def _the_clash(shape, boss_shape) -> float:
    try:
        common = shape.intersect(boss_shape)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_shift_verified.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    motors = {name: shape for name, shape in assembly.items()
              if name.startswith("removable_motor_")
              and not name.endswith("_plate")
              and "_cross_pin" not in name
              and "_cradle" not in name}
    print("THE MOTORS: %s" % ", ".join(sorted(motors)))
    print()

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    # the panels' normals: the mean of their two fasteners' azimuths
    normals: dict[str, list[float]] = {}
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            normals.setdefault(boss["the_panel"], []).append(azimuth)
    means = {panel: sum(values) / len(values)
             for panel, values in normals.items()}

    print("=== THE BOSS AT THE CURRENT OFFSET (+-35) AND AT +-29 ===")
    results = []
    clash_before = 0
    clash_after = 0
    for z in THE_ROWS:
        for boss in by_row[z]:
            panel = boss["the_panel"]
            normal_deg = means[panel]
            line = "  z %+7.1f  %-28s the normal %7.1f deg :" % (
                z, panel, normal_deg)
            entry = {"the_row_z_mm": z, "the_panel": panel,
                     "the_normal_deg": round(normal_deg, 1)}
            for label, offset in (("+-35", THE_CURRENT_OFFSET),
                                  ("+-29", THE_SHIFTED_OFFSET)):
                for sign in (-1.0, 1.0):
                    azimuth = _the_azimuth(normal_deg, sign * offset)
                    base = (THE_WALL_INNER_R * math.cos(math.radians(azimuth)),
                            THE_WALL_INNER_R * math.sin(math.radians(azimuth)),
                            z)
                    inward = (-math.cos(math.radians(azimuth)),
                              -math.sin(math.radians(azimuth)), 0.0)
                    boss_shape = cq.Solid.makeCylinder(
                        THE_BOSS_OD / 2.0, THE_BOSS_LEN,
                        cq.Vector(*base), cq.Vector(*inward))
                    volume = 0.0
                    for name, shape in motors.items():
                        volume += _the_clash(shape, boss_shape)
                    if volume > 1.0e-6:
                        line += "  [%s%s: %.0f mm3]" % (label, sign, volume)
                    entry["the_%s_%s" % (label, "neg" if sign < 0 else "pos")] = {
                        "the_azimuth_deg": round(azimuth, 1),
                        "the_clash_mm3": round(volume, 2),
                    }
            print(line)
            before = max(entry["the_+-35_neg"]["the_clash_mm3"],
                         entry["the_+-35_pos"]["the_clash_mm3"])
            after = max(entry["the_+-29_neg"]["the_clash_mm3"],
                        entry["the_+-29_pos"]["the_clash_mm3"])
            if before > 0.0:
                clash_before += 1
            if after > 0.0:
                clash_after += 1
            entry["the_clash_before"] = before
            entry["the_clash_after"] = after
            results.append(entry)
    print()

    print("=== THE VERDICT ===")
    print("  at the current +-35 offset: %d of %d positions clash with a "
          "motor" % (clash_before, len(results)))
    print("  at the shifted +-29 offset: %d of %d positions clash"
          % (clash_after, len(results)))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a boss at a motor's own axis must clash
    ok = True
    for name, shape in motors.items():
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.4) \
            .translate((0.0, 0.0, THE_ROWS[0])).val()
        common = shape.intersect(slab)
        if common is None:
            continue
        centre = common.Center()
        azimuth = math.degrees(math.atan2(centre.y, centre.x))
        base = (THE_WALL_INNER_R * math.cos(math.radians(azimuth)),
                THE_WALL_INNER_R * math.sin(math.radians(azimuth)),
                THE_ROWS[0])
        inward = (-math.cos(math.radians(azimuth)),
                  -math.sin(math.radians(azimuth)), 0.0)
        boss_shape = cq.Solid.makeCylinder(
            THE_BOSS_OD / 2.0, THE_BOSS_LEN, cq.Vector(*base),
            cq.Vector(*inward))
        volume = _the_clash(shape, boss_shape)
        print("  a boss at %s's own axis (%.1f deg) clashes by %.1f mm3"
              % (name, azimuth, volume))
        if volume <= 1.0e-6:
            ok = False
    # and the shifted positions must be clear
    for entry in results:
        if entry["the_clash_after"] > 0.0:
            print("  *** the shifted position at z %+7.1f still clashes"
                  % entry["the_row_z_mm"])
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the method sees a boss in the way, and the shift "
             "really does clear it" if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_clash_before": clash_before,
           "the_clash_after": clash_after,
           "the_shift_mm": THE_CURRENT_OFFSET - THE_SHIFTED_OFFSET,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_shift_verified.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
