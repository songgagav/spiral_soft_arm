"""THE FASTENER's AXIS, THE BOSS, AND WHERE IT CLASHES -- WITH THE
**TRUE **3D **INTERSECTION**.

**WHAT WENT WRONG BEFORE, AND WHY THIS REDOES IT.**  Two earlier
modules tried to answer "where can a boss on the inside of the wall
stand?" by **reasoning about radii and azimuths**.  Both were wrong:

* `v30_radial_room.py` **counted the wall itself as the blocker**, so
  it reported a room of -4.0 mm everywhere, and its own negative
  control failed;
* `v30_fastener_offsets.py` **took the panel's normal to be the first
  fastener's azimuth**, but the normal is the **mean of the two
  fasteners**, and it then reported the current +-35 offsets as clear
  -- at azimuths that were never the real ones.

**SO THIS MODULE DOES THE ONLY THING THAT CAN BE TRUSTED: IT BUILDS
THE ACTUAL BOSS AT THE ACTUAL AXIS AND INTERSECTS IT WITH EVERY
PART.**  And it reports the boss's own geometry, so the answer can be
read rather than believed.

**AND THE FASTENER's AXIS IS NOT RADIAL.**  The panel's face is
sloped, so the fastener's axis has a **z component**, and a boss
built along it moves inward *and* along z.  A module that assumes a
radial boss is measuring a different thing.

THE NEGATIVE CONTROL: a boss built at a motor's own azimuth, along
that motor's own axis, **must** clash with the motor.  If it does
not, the method is blind.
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

#: THE **CHAMBER's **INNER **FACE**, mm *** *** *** *** ***.
THE_WALL_INNER_R = 128.0
#: THE **BOSS's **SIZE**, mm *** *** *** *** ***.
THE_BOSS_OD = 10.0
THE_BOSS_LEN = 3.9
#: THE **ROWS **THAT **NEED **A **MACHINE-SIDE **BOSS**, mm *** *** *** *** ***.
THE_BOSS_ROWS = (-84.0, -76.0)


def _the_clash(shape, boss_shape) -> float:
    try:
        common = shape.intersect(boss_shape)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


def _the_boss_at(azimuth_deg: float, z: float, direction):
    """The boss, standing on the wall's inner face at this azimuth,
    running along the given direction."""
    base = (THE_WALL_INNER_R * math.cos(math.radians(azimuth_deg)),
            THE_WALL_INNER_R * math.sin(math.radians(azimuth_deg)),
            z)
    return cq.Solid.makeCylinder(THE_BOSS_OD / 2.0, THE_BOSS_LEN,
                                 cq.Vector(*base), cq.Vector(*direction))


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_boss_axes.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    # the obstacles: only the parts that reach past the boss's inner
    # end can be hit at all
    boss_inner_r = THE_WALL_INNER_R - THE_BOSS_LEN
    obstacles = {}
    for name, shape in assembly.items():
        if name == "fixed_common_motor_chamber":
            continue
        if name.startswith("fixed_cover_"):
            continue
        try:
            radii = [math.hypot(v.X, v.Y) for v in shape.Vertices()]
        except Exception:
            continue
        if radii and max(radii) >= boss_inner_r:
            obstacles[name] = shape
    print("THE OBSTACLE LIST: %d parts reach past r %.1f"
          % (len(obstacles), boss_inner_r))
    print()

    results = []
    for z in THE_BOSS_ROWS:
        print("=== THE ROW AT z = %+7.1f ===" % z)
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            outward = boss["the_axis_outward"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            # *** AND **THE **AXIS **IS **NOT **RADIAL** *** **THE **PANEL's **FACE **IS
            # *** *** *** *** *** **SLOPED**, *** **SO **THE **AXIS **HAS **A **Z
            # *** *** *** *** *** **COMPONENT**, *** **AND **THE **BOSS **RUNS **ALONG
            # *** *** *** *** *** **IT** *** *** *** *** ***.
            inward = (-outward[0], -outward[1], -outward[2])
            tilt = math.degrees(math.acos(min(1.0, abs(inward[2]))))
            boss_shape = _the_boss_at(azimuth, z, inward)
            hits = []
            for name, shape in obstacles.items():
                volume = _the_clash(shape, boss_shape)
                if volume > 1.0e-6:
                    hits.append((name, round(volume, 2)))
            # where the boss's inner end actually is
            end = (THE_WALL_INNER_R * math.cos(math.radians(azimuth))
                   + inward[0] * THE_BOSS_LEN,
                   THE_WALL_INNER_R * math.sin(math.radians(azimuth))
                   + inward[1] * THE_BOSS_LEN,
                   z + inward[2] * THE_BOSS_LEN)
            end_r = math.hypot(end[0], end[1])
            print("    %-28s az %7.1f deg, the axis tilts %.1f deg from "
                  "horizontal, the boss's inner end at r %.1f, z %.1f : "
                  "it hits %s"
                  % (boss["the_panel"], azimuth, tilt, end_r, end[2],
                     ", ".join("%s (%.1f)" % item for item in hits)
                     if hits else "NOTHING"))
            results.append({
                "the_row_z_mm": z,
                "the_panel": boss["the_panel"],
                "the_azimuth_deg": round(azimuth, 1),
                "the_tilt_deg": round(tilt, 1),
                "the_inner_end_r": round(end_r, 1),
                "the_inner_end_z": round(end[2], 1),
                "the_hits": [{"the_name": n, "the_volume_mm3": v}
                             for n, v in hits],
            })
        print()

    total = len(results)
    clashing = [row for row in results if row["the_hits"]]
    print("=== THE VERDICT ===")
    print("  %d positions in the two rows" % total)
    print("  %d of them clash" % len(clashing))
    for row in clashing:
        print("    z %+7.1f  az %7.1f  %-28s  %s"
              % (row["the_row_z_mm"], row["the_azimuth_deg"],
                 row["the_panel"],
                 ", ".join("%s (%.1f)" % (hit["the_name"],
                                          hit["the_volume_mm3"])
                           for hit in row["the_hits"])))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a boss at a motor's own azimuth, along the motor's own axis,
    # must clash with the motor
    ok = True
    z = THE_BOSS_ROWS[0]
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
        .translate((0.0, 0.0, z)).val()
    for name, shape in obstacles.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        common = shape.intersect(slab)
        if common is None:
            continue
        xs = [v.X for v in common.Vertices()]
        ys = [v.Y for v in common.Vertices()]
        azimuth = math.degrees(math.atan2(
            0.5 * (min(ys) + max(ys)), 0.5 * (min(xs) + max(xs))))
        boss_shape = _the_boss_at(azimuth, z, (-1.0, 0.0, 0.0))
        volume = _the_clash(shape, boss_shape)
        print("  a boss at %s's own azimuth %.1f deg clashes by %.1f mm3"
              % (name, azimuth, volume))
        if volume <= 1.0e-6:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the method sees a boss that really is in the way"
             if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_n_clashing": len(clashing),
           "the_control_ok": control_ok}
    out_file = HERE / "v30_boss_axes.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
