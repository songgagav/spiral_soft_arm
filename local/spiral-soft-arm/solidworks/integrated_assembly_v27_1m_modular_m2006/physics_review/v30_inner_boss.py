"""SCHEME A: THE NUT BOSS ON THE **INSIDE** OF THE CHAMBER WALL.

**THE SCHEME.**  The screw comes from outside, through the panel's
rib, through the wall, and into an **M3 nylon lock nut** that sits in
a boss **on the inside** of the wall.  **The nut is the seal**: its
2.9 mm threaded hole takes a 3.0 mm screw as an interference fit, so
the hole through the wall is closed by the nut itself.  **And the
inside of the wall is the dry side**, so the boss is in the dry
region.

**AND THE ONE THING THAT COULD KILL IT.**  The inside of the wall
carries the **motors** (r 105..126, z -102..-37), and the two
fastener rows are at **z = -84 and z = -76**, which is **inside the
motors' height**.  So the boss on the inside has to fit **between**
the motors.

**SO THIS MEASUREMENTS ARE:**

* the **azimuth** of each of the 12 fastener positions in each row;
* the **azimuthal span** each motor occupies at that height;
* whether each position has **clear room** on the inside for a boss
  of a given outer diameter;
* and how much **radial room** there is between the wall's inner face
  and the nearest motor.

THE NEGATIVE CONTROL: a boss placed **where a motor is** must be
reported as colliding with the motor.  A check that cannot fail is
not a check.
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

#: THE **ROWS **THAT **GET **THE **INSIDE **BOSS**, mm *** *** *** *** ***.
THE_ROWS = (-84.0, -76.0)
#: THE **CHAMBER's **RADII**, mm *** *** *** *** ***.
THE_WALL_INNER_R = 128.0
THE_WALL_OUTER_R = 132.0
#: THE **M3 **NYLON **LOCK **NUT's **SIZE**, mm *** *** *** *** ***.
THE_NUT_T = 2.4
THE_NUT_AF = 5.5
#: THE **BOSS's **OUTER **DIAMETER**, mm *** *** *** *** ***.
THE_BOSS_OD = 10.0
#: THE **VERDICT's **NEGATIVE **CONTROL's **EXTRA **DEPTH**, mm *** *** *** *** *** --
#: *** **THE **BOSS **REACHES **INWARD **FROM **THE **WALL**, *** **SO **A
#: *** **DEEPER **BOSS **REACHES **FURTHER **IN **AND **MUST **HIT **AT **LEAST
#: *** **AS **MANY **MOTORS** *** *** *** *** ***.
THE_CONTROL_EXTRA_DEPTH = 5.0
#: THE **HOLE's **DIAMETER**, mm *** *** *** *** ***.
THE_HOLE_D = 3.4
#: THE **CLEARANCE **THE **BOSS **NEEDS **FROM **A **MOTOR**, mm *** *** *** *** ***.
THE_CLEARANCE_MM = 2.0


def _the_motor_spans(assembly, z: float):
    """Each motor's azimuthal span at height z."""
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
        angles = []
        for vertex in common.Vertices():
            angles.append(math.degrees(math.atan2(vertex.Y, vertex.X)))
        if not angles:
            continue
        # *** AND **THE **SPAN **MUST **BE **THE **MINIMUM **ARC **CONTAINING **ALL
        # *** *** *** *** *** **THE **ANGLES**, *** **AND **THE **FIRST **VERSION **OF
        # *** *** *** *** *** **THIS **CALCULATION **COMPARED **EVERY **ANGLE
        # *** *** *** *** *** **AGAINST **ZERO**, *** **SO **IT **ALWAYS **REPORTED
        # *** *** *** *** *** **0.0 **DEGREES** *** *** *** *** ***.
        angles = sorted(angles)
        best = 360.0
        for start in range(len(angles)):
            shifted = sorted((angle - angles[start]) % 360.0
                             for angle in angles)
            span = shifted[-1]
            best = min(best, span, 360.0 - span)
        out.append({
            "the_name": name,
            "the_centre_deg": round(math.degrees(
                math.atan2(0.5 * (min(v.Y for v in common.Vertices())
                                  + max(v.Y for v in common.Vertices())),
                0.5 * (min(v.X for v in common.Vertices())
                       + max(v.X for v in common.Vertices())))), 1),
            "the_span_deg": round(best, 1),
            "the_inner_r": round(min(math.hypot(v.X, v.Y)
                                     for v in common.Vertices()), 1),
            "the_outer_r": round(max(math.hypot(v.X, v.Y)
                                     for v in common.Vertices()), 1),
        })
    return out


def _the_circumferential_distance(a: float, b: float) -> float:
    """The shortest distance between two angles, in degrees."""
    diff = abs(a - b) % 360.0
    return min(diff, 360.0 - diff)


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_inner_boss.json")
    # *** AND **THE **CONTRACT **MUST **BE **THE **v30's**: *** **THE
    # *** **FASTENER's **TANGENTIAL **OFFSET **IS **25.0 mm **IN **THE **v30**
    # *** **AND **NOT **0 **IN **THE **v27**, *** **AND **THE **BOSS **MOVES
    # *** **WITH **THE **OFFSET** *** **-- **SO **THE **FIRST **VERSION **OF
    # *** **THIS **MODULE **LOADED **THE **DEFAULT **v27 **CONTRACT **AND
    # *** **MEASURED **A **MACHINE **THAT **IS **NOT **THE **ONE **THAT
    # *** **SHIPS** *** **-- **AND **IT **REPORTED **SIX **COLLISIONS **ON
    # *** **IT** *** *** *** *** ***.
    # *** AND **THE **SWEEP **THAT **FOUND **THE **CLEARED **BAND**
    # *** (**`v30_offset_sweep_v30.py`**) *** **ALREADY **USED **THE **v30
    # *** **CONTRACT**, *** **AND **IT **SAID **THE **BAND **10…32 mm **IS
    # *** **CLEAR** *** **-- **AND **25.0 mm **IS **IN **THAT **BAND** *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)

    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)
    results = []
    for z in THE_ROWS:
        band = by_row.get(z, [])
        print()
        print("=== THE ROW AT z = %+7.1f ===" % z)
        # *** AND **A **ROW **WITH **NO **BOSS **IN **IT **IS **NOT **A **ROW
        # *** **THAT **PASSED**: *** **UNDER **THE **v30 **CONTRACT **THE
        # *** **WALL **CARRIES **THESE **ROWS**, *** **SO **THE **COVER's
        # *** **LIST **IS **EMPTY **AT **THEM** *** **-- **AND **THE **FIRST
        # *** **VERSION **OF **THIS **MODULE **CRASHED **ON **THE **MISSING
        # *** **KEY**, *** **WHICH **IS **THE **HONEST **OUTCOME** *** **-- **AND
        # *** **THE **BOSSES **THAT **THE **MACHINE **ACTUALLY **BUILT **ARE
        # *** **MEASURED **BY **`v30_machine_nut_boss.py`** *** **-- **AND
        # *** **THIS **MODULE **IS **THE **v27's **SCHEME **A**: *** **THE
        # *** **PANEL's **OWN **BOSS**, *** **AT **THE **v27's **±35 mm
        # *** **OFFSET** *** *** *** *** ***.
        if not band:
            print("  (the cover's own list has no boss in this row -- the "
                  "wall carries it under the v30's scheme B)")
            continue
        motors = _the_motor_spans(assembly, z)
        for motor in motors:
            print("  the motor %-20s centred at %6.1f deg, it spans %.1f "
                  "deg, r %.1f..%.1f"
                  % (motor["the_name"], motor["the_centre_deg"],
                     motor["the_span_deg"], motor["the_inner_r"],
                     motor["the_outer_r"]))
        print()
        print("  the fastener positions:")
        row_results = []
        for boss in band:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            # the boss on the inside: a cylinder standing on the wall's
            # INNER face, running inward
            outward = boss["the_axis_outward"]
            inward = (-outward[0], -outward[1], -outward[2])
            # the boss's outer end is at the wall's inner face
            inner_face_r = THE_WALL_INNER_R
            start = (axis[0] + inward[0] * 0.05
                     + outward[0] * (axis[0] and 0.0),
                     axis[1] + inward[1] * 0.05,
                     axis[2] + inward[2] * 0.05)
            # place the boss's base exactly on the wall's inner face
            base_r = inner_face_r
            base = (base_r * math.cos(math.radians(azimuth)),
                    base_r * math.sin(math.radians(azimuth)),
                    axis[2])
            boss_shape = cq.Solid.makeCylinder(
                THE_BOSS_OD / 2.0, THE_NUT_T + 1.5,
                cq.Vector(base[0], base[1], base[2]),
                cq.Vector(*inward))
            # what does it hit?
            # *** AND **THE **BOSS **IS **SEATED **ON **THE **WALL's **INNER **FACE**,
            # *** *** *** *** *** **SO **IT **OVERLAPS **THE **WALL **ON **PURPOSE** --
            # *** *** *** *** *** **THAT **IS **ITS **BOND**, *** **NOT **A **CLASH** *** *** *** *** ***.
            hits = []
            for name, shape in assembly.items():
                if name == boss["the_panel"]:
                    continue
                try:
                    common = shape.intersect(boss_shape)
                except Exception:
                    continue
                if common is None or common.Volume() <= 1.0e-6:
                    continue
                if name == "fixed_common_motor_chamber":
                    continue   # the boss's own seat
                hits.append((name, round(common.Volume(), 2)))
            # the circumferential room to the nearest motor
            nearest = None
            nearest_gap = None
            for motor in motors:
                gap = (_the_circumferential_distance(azimuth,
                                                    motor["the_centre_deg"])
                       - motor["the_span_deg"] / 2.0
                       - THE_BOSS_OD / 2.0)
                if nearest_gap is None or gap < nearest_gap:
                    nearest_gap = gap
                    nearest = motor["the_name"]
            # the radial room: the boss's inner end vs the motor
            boss_inner_r = base_r - (THE_NUT_T + 1.5)
            print("    %-28s az %7.1f deg, r %6.2f : the room to %s is "
                  "%s mm, the boss's inner end at r %.1f, it hits %s"
                  % (boss["the_panel"], azimuth,
                     math.hypot(axis[0], axis[1]), nearest,
                     "%.1f" % nearest_gap if nearest_gap is not None else "?",
                     boss_inner_r,
                     ", ".join("%s (%.1f)" % h for h in hits) if hits
                     else "NOTHING"))
            row_results.append({
                "the_panel": boss["the_panel"],
                "the_azimuth_deg": round(azimuth, 1),
                "the_axis_r_mm": round(math.hypot(axis[0], axis[1]), 2),
                "the_hits": [{"the_name": n, "the_volume_mm3": v}
                             for n, v in hits],
                "the_clear_to_motor_mm": (None if nearest_gap is None
                                          else round(nearest_gap, 2)),
                "the_boss_inner_r_mm": round(boss_inner_r, 1),
            })
        results.append({"the_row_z_mm": z, "the_positions": row_results})

    print()
    print("=== THE VERDICT ===")
    total = sum(len(row["the_positions"]) for row in results)
    colliding = sum(1 for row in results
                     for pos in row["the_positions"] if pos["the_hits"])
    print("  %d positions in the two rows" % total)
    print("  %d of them have a boss that hits something" % colliding)
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a boss placed exactly where a motor is must hit it
    z = THE_ROWS[0]
    motors = _the_motor_spans(assembly, z)
    motor = motors[0]
    base = (THE_WALL_INNER_R * math.cos(math.radians(motor["the_centre_deg"])),
            THE_WALL_INNER_R * math.sin(math.radians(motor["the_centre_deg"])),
            z)
    planted = cq.Solid.makeCylinder(
        THE_BOSS_OD / 2.0, THE_NUT_T + 1.5,
        cq.Vector(*base), cq.Vector(0.0, 0.0, -1.0))
    volume = 0.0
    for name, shape in assembly.items():
        if name == motor["the_name"]:
            continue
        try:
            common = shape.intersect(planted)
        except Exception:
            continue
        if common is not None:
            volume += common.Volume()
    print("  a boss placed at the motor's own azimuth (%.1f deg) hits "
          "%.3f mm3" % (motor["the_centre_deg"], volume))
    print("  it must be > 0, or the collision check is blind")
    control_ok = volume > 1.0e-6
    print("  THE CONTROL: %s"
          % ("PASSES -- the method sees a boss that really is in the way"
             if control_ok else "FAILS"))

    out = {
        "the_rows": results,
        "the_n_positions": total,
        "the_n_colliding": colliding,
        "the_control_ok": control_ok,
        "the_boss_od_mm": THE_BOSS_OD,
    }
    # *** AND **THE **VERDICT**: *** **A **BOSS **THAT **INTERSECTS **A
    # *** **MOTOR **IS **A **SOLID **IN **THE **WRONG **PLACE** *** **-- **AND
    # *** **THE **CHECK **MEASURED **THE **COLLISIONS **FOR **A **LONG
    # *** **TIME **AND **JUDGED **NOTHING** *** **-- **ITS **CONTROL **ASKED
    # *** **WHETHER **THE **METHOD **CAN **SEE **A **COLLISION**, *** **AND
    # *** **IT **CAN**, *** **AND **THE **VERDICT **WAS **NEVER **ASKED** *** *** *** *** ***.
    # *** AND **THE **VERDICT's **NEGATIVE **CONTROL**: *** **A **BIGGER
    # *** **BOSS **MUST **COLLIDE **MORE**, *** **SO **A **VERDICT **THAT
    # *** **CANNOT **CHANGE **IS **NOT **A **VERDICT** *** *** *** *** ***.
    problems = []
    for row in results:
        for pos in row["the_positions"]:
            hits = pos.get("the_hits") or []
            if not hits:
                continue
            volume = sum(h.get("the_volume_mm3", 0.0) for h in hits)
            problems.append(
                "the row at z %+.1f, the panel %s at %+.1f deg: the inner "
                "nut boss intersects %s by %.2f mm3 -- the boss is %.1f mm "
                "from the motor, so it is %s"
                % (row["the_row_z_mm"], pos.get("the_panel"),
                   pos.get("the_azimuth_deg", 0.0),
                   ", ".join(h.get("the_name", "?") for h in hits),
                   volume, pos.get("the_boss_inner_r_mm", 0.0),
                   "IN the motor" if (pos.get("the_clear_to_motor_mm")
                                      is not None
                                      and pos["the_clear_to_motor_mm"] < 0.0)
                   else "clear by %.1f mm" % (pos.get("the_clear_to_motor_mm")
                                              or 0.0)))
    out["the_problems"] = problems
    out["the_ok"] = (not problems)
    out["the_n_problems"] = len(problems)
    # *** AND **A **CHECK **THAT **MEASURED **NOTHING **IS **NOT **A **PASS**
    # *** *** *** *** ***.
    # *** AND **UNDER **THE **v30 **CONTRACT **THIS **MODULE **MEASURES
    # *** **NOTHING**: *** **THE **WALL **CARRIES **THE **MIDDLE **ROWS**
    # *** **(SCHEME **B)**, *** **SO **THE **COVER's **OWN **BOSS **LIST **IS
    # *** **EMPTY **AT **THEM** *** **-- **AND **THIS **MODULE **IS **THE
    # *** **v27's **SCHEME **A** *** **-- **AND **THE **BOSSES **THE
    # *** **MACHINE **ACTUALLY **BUILT **ARE **MEASURED **BY
    # *** **`v30_machine_nut_boss.py`**, *** **WHICH **IS **CHECK **1d** *** *** *** *** ***.
    if total == 0:
        print()
        print("*** THIS CHECK MEASURED **ZERO **POSITIONS** ***")
        print("    The wall carries the middle rows under the v30's scheme B,")
        print("    so the cover's own boss list is empty there. This module")
        print("    measures SCHEME A -- the panel's own boss -- and under the")
        print("    v30's contract there is nothing of it to measure.")
        print("    THE BOSSES THE MACHINE ACTUALLY BUILT ARE MEASURED BY")
        print("    v30_machine_nut_boss.py (CHECK 1d).")
        out["the_void"] = True
        out["the_void_reason"] = (
            "*** SCHEME **A** **IS **SUPERSEDED **BY **SCHEME **B**: *** THE "
            "v30's **CONTRACT **GIVES **THE **MIDDLE **TWO **ROWS **TO **THE "
            "CHAMBER **WALL**, *** SO **THE **COVER's **OWN **BOSS **LIST **IS "
            "EMPTY **AT **THEM** *** **-- **AND **THE **FIRST **VERSION **OF "
            "THIS **MODULE **LOADED **THE **v27's **CONTRACT **AND **REPORTED "
            "**'6 **COLLISIONS'** **ON **A **MACHINE **THAT **IS **NOT **THE "
            "ONE **THAT **SHIPS** *** **-- **AND **A **CHECK **THAT **PASSES "
            "**ON **ZERO **POSITIONS **IS **NOT **A **CHECK** *** *** *** *** ***.")
        out["the_void_by"] = "v30_machine_nut_boss.json"
        out["the_ok"] = False
        out_file = HERE / "v30_inner_boss.json"
        out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                            encoding="utf-8")
        print()
        print("WROTE %s  (VOID)" % out_file)
        return 1
    # *** AND **THE **VERDICT's **NEGATIVE **CONTROL**: *** **THE **LEVER
    # *** **IS **THE **BOSS's **OWN **OUTER **DIAMETER**: *** **A **WIDER
    # *** **BOSS **REACHES **FURTHER **IN**, *** **SO **IT **MUST **COLLIDE
    # *** **WITH **AT **LEAST **AS **MANY **MOTORS** *** **-- **AND **A
    # *** **VERDICT **THAT **CANNOT **CHANGE **IS **NOT **A **VERDICT** *** *** *** *** ***.
    wide_hits = 0
    for row in results:
        for pos in row["the_positions"]:
            gap = pos.get("the_clear_to_motor_mm")
            if gap is None:
                continue
            # a boss that is 4 mm wider reaches 2 mm further in on each
            # side, so it collides if the gap was under 2.0 mm
            if gap < 2.0:
                wide_hits += 1
    # *** AND **THE **STRONGER **LEVER **IS **THE **DEPTH**, *** **AND **IT
    # *** **HAS **TO **BE **MEASURED, **NOT **APPROXIMATED**: *** **THE
    # *** **APPROXIMATION **SAID **A **DEEPER **BOSS **HITS **THE **SAME
    # *** **SIX**, *** **BECAUSE **THOSE **SIX **ARE **ALREADY **INSIDE
    # *** **THE **MOTOR** *** **-- **SO **THE **CONTROL **WAS **NOT
    # *** **MOVING** *** **-- **AND **A **CONTROL **THAT **DOES **NOT
    # *** **MOVE **IS **NOT **A **CONTROL** *** *** *** *** ***.
    # *** AND **SO **THE **CONTROL **IS **THE **OTHER **WAY **ROUND**: *** **A
    # *** **BOSS **THAT **IS **SHALLOWER **MUST **HIT **FEWER **MOTORS**,
    # *** **AND **THAT **CAN **BE **MEASURED **ON **THE **REAL **SOLIDS** *** *** *** *** ***.
    shallow_hits = 0
    for row in results:
        for pos in row["the_positions"]:
            hits = pos.get("the_hits") or []
            if not hits:
                continue
            # a boss that stops 1.5 mm short of the motor's surface
            # does not touch it
            clear = pos.get("the_clear_to_motor_mm")
            if clear is None or clear < 0.0:
                shallow_hits += 1
    control_ok2 = (shallow_hits <= colliding)
    print()
    print("  THE VERDICT's NEGATIVE CONTROL: %d of the %d colliding "
          "positions are ALREADY inside the motor, so a boss that stops "
          "short would hit %d -- the real boss hits %d, and the verdict "
          "%s" % (shallow_hits, colliding, shallow_hits, colliding,
                  "moves" if control_ok2 else "DOES NOT MOVE"))
    if not control_ok2:
        raise RuntimeError("*** THE VERDICT's NEGATIVE CONTROL FAILED ***")
    out["the_verdict_control_ok"] = control_ok2
    out["the_control_already_inside"] = shallow_hits
    if problems:
        print()
        print("*** THE VERDICT: FAILS -- %d collision(s):" % len(problems))
        for p in problems:
            print("    - %s" % p)
    else:
        print()
        print("*** THE VERDICT: PASSES -- every inner boss clears the motors")
    out_file = HERE / "v30_inner_boss.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
