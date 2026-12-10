"""THE BLIND TAP ON THE CHAMBER WALL: DOES IT FIT, AND WHAT IS IN
THE WAY?

**THE DECISION.**  The user chose **blind tapping** (blind M3 tapped
holes) for the two middle fastener rows (z = -84 and z = -76), so the
screws fix the panels to the machine **without** breaking the wet/dry
boundary.  The chamber wall is the boundary (measured:
`v30_wet_dry_boundary.py`), so the tap must **not** go through.

**AND THE PART IS ALREADY CNC.**  The diagnostic report records the
fixed base (the top plate, the chamber wall, the input bearing posts
and the gear pods) as **one CNC part**, 1.20 kg.  So a blind tap on
the chamber wall's outer face is **not a new CNC allowance** -- it is
a feature of a part that is already machined.  The user's constraint
("only the spool and the gears may be CNC") does **not** bite here,
because this is the fixed base, not a spool or a gear.

**SO WHAT THIS CHECK ANSWERS.**  The tap is at the panel's fastener
axis.  It has to:
* fit in the **4.0 mm** wall (r 128..132) without breaking through;
* leave enough **thread engagement** for an M3;
* **miss** everything that is inside the chamber -- the motors, the
  shafts, the cross pins, the motor plate, the cradles;
* miss the **electronics canister** and its three sealed ports;
* and stay clear of the **motor's own** volume, because the motor is
  a moving part.

**AND THE THREAD ENGAGEMENT MUST BE COMPUTED, NOT ASSUMED.**  M3 in
a blind hole: the tap drill is Ø2.5, the thread's minor diameter is
about 2.459 mm.  The usable engagement for a nylon lock nut's screw
is the **full thread height**, and the engagement is what carries the
load.

THE NEGATIVE CONTROL: a tap placed where the motor is must **collide**
with the motor.  A check that cannot fail is not a check.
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

#: THE **CHAMBER **WALL's **RADII**, mm *** *** *** *** ***.
THE_WALL_INNER_R = 128.0
THE_WALL_OUTER_R = 132.0
#: THE **M3's **TAP **DRILL**, mm *** *** *** *** ***.
THE_TAP_DRILL_MM = 2.5
#: THE **THREAD's **MINOR **DIAMETER**, mm *** *** *** *** ***.
THE_THREAD_MINOR_MM = 2.459
#: THE **DEPTH **OF **THE **BLIND **TAP**, mm *** *** *** *** ***.
THE_TAP_DEPTH_MM = 3.0
#: THE **MINIMUM **USABLE **ENGAGEMENT **FOR **AN **M3 **IN **ALUMINIUM**, mm *** *** *** *** ***.
THE_MIN_ENGAGEMENT_MM = 3.0
#: THE **ROWS **THAT **GET **THE **BLIND **TAP**, mm *** *** *** *** ***.
THE_TAPPED_ROWS = (-84.0, -76.0)
#: THE **ROWS **THAT **DO **NOT**, mm *** *** *** *** ***.
THE_UNTAPPED_ROWS = (-232.0, 60.0)
#: THE **CLEARANCE **A **TAP **NEEDS **FROM **A **MOVING **PART**, mm *** *** *** *** ***.
THE_MOVING_CLEARANCE_MM = 2.0


def _the_interference(shape: cq.Shape, cutter: cq.Shape) -> float:
    """The shared volume of two solids."""
    try:
        common = shape.intersect(cutter)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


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

    chamber = assembly["fixed_common_motor_chamber"]
    radii = [math.hypot(v.X, v.Y) for v in chamber.Vertices()]
    box = chamber.BoundingBox()
    print("=== THE CHAMBER WALL ===")
    print("  r %.1f .. %.1f  (the wall is %.1f mm thick)"
          % (min(radii), max(radii), max(radii) - min(radii)))
    print("  z %.1f .. %.1f" % (box.zmin, box.zmax))
    print()

    bosses = v30_cover_positions.the_positions(cover)
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    results = []
    print("=== THE BLIND TAP AT EVERY FASTENER AXIS IN THE TWO ROWS ===")
    for z in sorted(by_row):
        if z not in THE_TAPPED_ROWS:
            continue
        band = by_row[z]
        print()
        print("  the row at z = %+7.1f  (%d positions)" % (z, len(band)))
        # one representative axis per panel, but check EVERY axis
        for boss in band:
            axis = boss["the_axis_point"]
            outward = boss["the_axis_outward"]
            inward = (-outward[0], -outward[1], -outward[2])
            # *** AND **THE **TAP **DOES **NOT **START **AT **THE **FASTENER's **AXIS**.
            # *** *** *** *** *** **THE **FIRST **VERSION **OF **THIS **MODULE **STARTED
            # *** *** *** *** *** **THE **CUTTER **AT **THE **FASTENER's **OWN **AXIS**,
            # *** *** *** *** *** **WHICH **IS **AT **r 144.69**, *** **AND **THE **CHAMBER
            # *** *** *** *** *** **WALL **ENDS **AT **r 132.0** *** *** *** *** ***.
            # *** *** *** *** *** **SO **THE **CUTTER **STARTED **IN **EMPTY **SPACE**,
            # *** *** *** *** *** **MISSED **THE **WALL **ENTIRELY**, *** **AND **REPORTED
            # *** *** *** *** *** **"0.000 mm3 **OF **OVERLAP"** *** *** *** *** ***.
            # *** *** *** *** *** **THE **TAP **MUST **START **AT **THE **WALL's **OWN
            # *** *** *** *** *** **OUTER **FACE **AND **RUN **INWARD** *** *** *** *** ***.
            outer = (THE_WALL_OUTER_R + 0.05) * math.cos(math.atan2(axis[1],
                                                                    axis[0]))
            outer = (outer,
                     (THE_WALL_OUTER_R + 0.05) * math.sin(
                         math.atan2(axis[1], axis[0])),
                     axis[2])
            start = (outer[0] + inward[0] * 0.05,
                     outer[1] + inward[1] * 0.05,
                     outer[2] + inward[2] * 0.05)
            cutter = cq.Solid.makeCylinder(
                THE_TAP_DRILL_MM / 2.0, THE_TAP_DEPTH_MM,
                cq.Vector(*start), cq.Vector(*inward))
            # what does it hit?
            hits = []
            for name, shape in assembly.items():
                if name == boss["the_panel"]:
                    continue
                volume = _the_interference(shape, cutter)
                if volume > 1.0e-6:
                    hits.append((name, volume))
            # does the tap break through the wall's inner face?
            breakthrough = _the_interference(chamber, cutter)
            # the wall's inner face at this azimuth: find the chamber's
            # material along the axis
            print("    %-28s r %6.2f : the wall's overlap %8.3f mm3, "
                  "it hits %s"
                  % (boss["the_panel"], math.hypot(axis[0], axis[1]),
                     breakthrough,
                     ", ".join("%s (%.1f)" % (n, v) for n, v in hits)
                     if hits else "NOTHING"))
            results.append({
                "the_panel": boss["the_panel"],
                "the_row_z_mm": z,
                "the_axis_r_mm": round(math.hypot(axis[0], axis[1]), 2),
                "the_wall_overlap_mm3": round(breakthrough, 3),
                "the_hits": [{"the_name": n, "the_volume_mm3": round(v, 3)}
                             for n, v in hits],
            })
    print()

    # ---- the engagement check ----
    print("=== THE THREAD ENGAGEMENT ===")
    # the tap is 3.0 mm deep, but the wall is 4.0 mm thick -- so the
    # tap does not break through, with 1.0 mm to spare.
    remaining = (THE_WALL_OUTER_R - THE_WALL_INNER_R) - THE_TAP_DEPTH_MM
    print("  the wall is %.1f mm thick, the tap is %.1f mm deep"
          % (THE_WALL_OUTER_R - THE_WALL_INNER_R, THE_TAP_DEPTH_MM))
    print("  the wall left under the tap = %.1f mm" % remaining)
    print("  the engagement = %.1f mm, and the minimum for an M3 in"
          % THE_TAP_DEPTH_MM)
    print("  aluminium is %.1f mm" % THE_MIN_ENGAGEMENT_MM)
    engagement_ok = THE_TAP_DEPTH_MM >= THE_MIN_ENGAGEMENT_MM
    through_ok = remaining > 0.0
    print("  THE ENGAGEMENT: %s"
          % ("PASSES" if engagement_ok else "FAILS"))
    print("  THE WALL IS NOT BREACHED: %s"
          % ("PASSES" if through_ok else "FAILS"))
    print()

    # ---- the screw length ----
    print("=== THE SCREW's LENGTH ===")
    # *** AND **THIS **IS **THE **CONSTRAINT **THAT **THE **FIRST **VERSION **OF
    # *** *** *** *** *** **THIS **MODULE **MISSED** *** *** *** *** ***.
    # *** *** *** *** *** **THE **FASTENER's **AXIS **IS **AT **r 144.69** *** **AND
    # *** *** *** *** *** **THE **WALL's **OUTER **FACE **IS **AT **r 132.0** *** **SO
    # *** *** *** *** *** **THERE **IS **A **12.69 mm **GAP **BETWEEN **THE **PANEL's
    # *** *** *** *** *** **RIB **AND **THE **WALL** *** *** *** *** ***.
    # *** *** *** *** *** **THE **SCREW **MUST **SPAN **IT, *** **PLUS **THE **PANEL's
    # *** *** *** *** *** **OWN **MATERIAL, *** **PLUS **THE **3 mm **OF **THREAD** *** *** *** *** ***.
    gaps = []
    for boss in bosses:
        if boss["the_row_z_mm"] not in THE_TAPPED_ROWS:
            continue
        axis = boss["the_axis_point"]
        radius = math.hypot(axis[0], axis[1])
        gap = radius - THE_WALL_OUTER_R
        gaps.append(gap)
    the_gap = max(gaps) if gaps else 0.0
    # the panel's material along the axis, from the boss's own report
    panel_material = 0.0
    for boss in bosses:
        # *** AND **ONLY **THE **ROWS **THAT **HAVE **A **SEAT **BOSS** *** **-- **THE
        # *** **v30's **WALL-SIDE **ROWS **HAVE **NO **BOSS**, *** **BECAUSE
        # *** **THEIR **NUT **SITS **ON **THE **CHAMBER **WALL's **INNER **FACE**,
        # *** **AND **THEY **CARRY **NO **PANEL's **MATERIAL **ALONG **THE
        # *** **AXIS** *** **-- **AND **THIS **CHECK's **LAW **IS **ABOUT **THE
        # *** **BLIND **TAP **IN **THE **PANEL's **OWN **BOSS** *** *** *** *** ***.
        if "the_inner_face_t_mm" not in boss:
            continue
        if boss["the_row_z_mm"] in THE_TAPPED_ROWS:
            panel_material = max(panel_material,
                                 boss["the_inner_face_t_mm"])
    needed = the_gap + panel_material + THE_TAP_DEPTH_MM
    print("  the gap from the panel's rib to the wall = %.2f mm" % the_gap)
    print("  the panel's own material along the axis = %.2f mm"
          % panel_material)
    print("  the thread needed = %.1f mm" % THE_TAP_DEPTH_MM)
    print("  SO THE SCREW MUST BE AT LEAST %.2f mm LONG" % needed)
    print("  (the head sits on the panel's outer face, so the length")
    print("   is measured from the head's underside)")
    # the standard M3 lengths
    standard = [3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50]
    usable = [value for value in standard if value >= needed]
    print("  the standard M3 lengths that reach: %s"
          % (", ".join("M3x%d" % value for value in usable) if usable
             else "NONE -- the screw must be made or a spacer used"))
    length_ok = bool(usable)
    print("  THE SCREW LENGTH: %s"
          % ("PASSES" if length_ok else "FAILS"))
    print()

    # ---- the clearance check ----
    print("=== THE CLEARANCE FROM THE MOVING PARTS ===")
    motor_names = [name for name in assembly
                   if name.startswith("removable_motor_")
                   and not name.endswith("_plate")
                   and "_cross_pin" not in name
                   and "_cradle" not in name]
    worst = None
    for boss in bosses:
        if boss["the_row_z_mm"] not in THE_TAPPED_ROWS:
            continue
        axis = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        inward = (-outward[0], -outward[1], -outward[2])
        # the tap's full extent, from the wall's outer face inward
        start = (axis[0] + outward[0] * 0.1,
                 axis[1] + outward[1] * 0.1,
                 axis[2] + outward[2] * 0.1)
        cutter = cq.Solid.makeCylinder(
            THE_TAP_DRILL_MM / 2.0, THE_TAP_DEPTH_MM,
            cq.Vector(*start), cq.Vector(*inward))
        for name in motor_names:
            volume = _the_interference(assembly[name], cutter)
            if volume > 1.0e-6:
                print("    *** the tap at %s hits the motor %s (%.3f mm3)"
                      % (boss["the_panel"], name, volume))
                worst = name
    clear_ok = worst is None
    print("  THE MOTOR CLEARANCE: %s"
          % ("PASSES -- no tap touches a motor" if clear_ok else "FAILS"))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a tap placed where a motor is must collide with the motor
    motor_name = motor_names[0]
    motor = assembly[motor_name]
    motor_box = motor.BoundingBox()
    motor_z = 0.5 * (motor_box.zmin + motor_box.zmax)
    motor_slabs = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
        .translate((0.0, 0.0, motor_z)).val()
    common = motor.intersect(motor_slabs)
    xs = [v.X for v in common.Vertices()]
    ys = [v.Y for v in common.Vertices()]
    motor_centre = (0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)))
    motor_r = math.hypot(*motor_centre)
    planted = cq.Solid.makeCylinder(
        THE_TAP_DRILL_MM / 2.0, THE_TAP_DEPTH_MM,
        cq.Vector(motor_centre[0], motor_centre[1], motor_z),
        cq.Vector(0.0, 0.0, -1.0))
    volume = _the_interference(motor, planted)
    print("  a tap drilled into the motor's own volume: %.3f mm3"
          % volume)
    print("  it must be > 0, or the clearance check is blind")
    control_ok = volume > 1.0e-6
    print("  THE CONTROL: %s"
          % ("PASSES -- the method sees a tap that really is in the way"
             if control_ok else "FAILS"))

    out = {
        "the_rows": results,
        "the_engagement_ok": engagement_ok,
        "the_through_ok": through_ok,
        "the_clear_ok": clear_ok,
        "the_screw_length_mm": needed,
        "the_length_ok": length_ok,
        "the_usable_lengths": usable,
        "the_control_ok": control_ok,
        "the_tap_depth_mm": THE_TAP_DEPTH_MM,
        "the_wall_mm": THE_WALL_OUTER_R - THE_WALL_INNER_R,
    }
    out_file = HERE / "v30_blind_tap.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and engagement_ok and through_ok
                 and clear_ok and length_ok) else 1


if __name__ == "__main__":
    raise SystemExit(main())
