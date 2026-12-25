"""THE MATERIAL AROUND EACH FASTENER's AXIS, AND THE SCREW's LENGTH.

**WHY AN ANNULUS.**  The fastener's own axis goes down the
**Ø3.4 hole**, so a probe on the axis finds **air where the panel
is**.  The material the screw actually passes through is **around**
the hole.  So the probe is a **ring of radius 3.0 mm** -- just
outside the hole's edge, inside the boss's OD of 10 mm -- swept along
the axis.

**WHAT THIS SETTLES.**  The blind-tap scheme needs three numbers at
each of the 24 middle-row positions:

* **the panel's material thickness along the axis** -- the length of
  the rib and the shell the screw passes through;
* **the air gap** between the panel's material and the wall's outer
  face -- the part of the screw that is exposed;
* **the screw's total length** -- panel + gap + the thread's depth.

And it settles the **seal**: the screw must cross the wall's outer
face, and everything outside the wall's inner face is the wet side.

**THE NEGATIVE CONTROL.**  The same annulus at an azimuth where
there is no panel must find **no panel material**, and the annulus
at a motor's own axis must find the motor.  A sweep that cannot tell
those apart is blind.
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
THE_RING_R = 3.0
THE_STEP = 0.25
THE_REACH = 60.0
#: THE **DEPTH **OF **THE **THREAD **IN **THE **WALL**, mm.
THE_TAP_DEPTH = 3.0
#: THE **SCREW's **SHANK **DIAMETER**, mm.
THE_SCREW_D = 3.0


def _the_ring_probe(start, direction, length):
    """A thin annulus at radius THE_RING_R, swept along the axis.

    *** AND **IT **MUST **BE **AN **ANNULUS**, *** **NOT **A **DISC**: *** **A **DISC
    # *** *** *** *** *** **WOULD **FILL **THE **Ø3.4 **HOLE** *** **AND **SO **IT
    # *** *** *** *** *** **WOULD **REPORT **MATERIAL **WHERE **THE **HOLE **IS**.
    # *** *** *** *** *** **THE **ANNULUS's **INNER **RADIUS **IS **2.6 mm**, *** **WHICH
    # *** *** *** *** *** **IS **OUTSIDE **THE **HOLE's **1.7 mm **RADIUS** *** *** *** *** ***.
    """
    direction = cq.Vector(direction[0], direction[1], direction[2])
    ref = cq.Vector(0.0, 0.0, 1.0)
    if abs(direction.z) > 0.9:
        ref = cq.Vector(1.0, 0.0, 0.0)
    u = direction.cross(ref).normalized()
    v = direction.cross(u).normalized()
    plane = cq.Plane(origin=cq.Vector(*start),
                     xDir=cq.Vector(u.x, u.y, u.z),
                     normal=cq.Vector(direction.x, direction.y, direction.z))
    return (cq.Workplane(plane)
            .circle(THE_RING_R)
            .circle(THE_RING_R - 0.4)
            .extrude(length)
            .val())


def _the_intervals(shapes: dict[str, cq.Shape], start, direction) -> list:
    steps = int(THE_REACH / THE_STEP)
    intervals = []
    open_at = None
    open_name = None
    for index in range(steps):
        t = index * THE_STEP
        probe = _the_ring_probe(
            (start[0] + direction[0] * t,
             start[1] + direction[1] * t,
             start[2] + direction[2] * t),
            direction, THE_STEP)
        found = None
        for name, shape in shapes.items():
            try:
                common = shape.intersect(probe)
            except Exception:
                continue
            if common is not None and common.Volume() > 1.0e-7:
                found = name
                break
        if found is not None and open_at is None:
            open_at = t
            open_name = found
        elif found is None and open_at is not None:
            intervals.append({"the_name": open_name,
                              "the_from_mm": round(open_at, 2),
                              "the_to_mm": round(t, 2)})
            open_at = None
            open_name = None
    if open_at is not None:
        intervals.append({"the_name": open_name,
                          "the_from_mm": round(open_at, 2),
                          "the_to_mm": round(THE_REACH, 2)})
    return intervals


def _the_relevant(shapes: dict[str, cq.Shape], axis_point, z: float
                   ) -> dict[str, cq.Shape]:
    """The parts that can possibly meet this axis.

    *** AND **THE **FILTER **IS **BY **RADIUS**, *** **NOT **BY **NAME** *** **-- **A
    # *** *** *** *** *** **PART **CAN **ONLY **MEET **THE **AXIS **IF **IT **REACHES
    # *** *** *** *** *** **THE **AXIS's **OWN **RADIUS** *** *** *** *** ***.
    """
    axis_r = math.hypot(axis_point[0], axis_point[1])
    relevant = {}
    for name, shape in shapes.items():
        try:
            radii = [math.hypot(vertex.X, vertex.Y)
                     for vertex in shape.Vertices()]
        except Exception:
            continue
        if not radii:
            continue
        if min(radii) <= axis_r + THE_RING_R + 1.0 \
                and max(radii) >= axis_r - THE_RING_R - 1.0:
            relevant[name] = shape
    return relevant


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
    motors = {name: shape for name, shape in assembly.items()
              if name.startswith("removable_motor_")
              and not name.endswith("_plate")
              and "_cross_pin" not in name
              and "_cradle" not in name}

    print("=== THE MATERIAL AROUND EACH MIDDLE-ROW FASTENER's AXIS ===")
    print("  (the probe is a ring of radius %.1f mm, just outside the "
          "Ø3.4 hole)" % THE_RING_R)
    print("  (the ray starts 1.0 mm outside the panel's outer face)")
    print()
    results = []
    for boss in cover.nut_bosses:
        if boss["the_row_z_mm"] not in THE_ROWS:
            continue
        axis_point = boss["the_axis_point"]
        outward = boss["the_axis_outward"]
        inward = (-outward[0], -outward[1], -outward[2])
        start = (axis_point[0] + outward[0] * 1.0,
                 axis_point[1] + outward[1] * 1.0,
                 axis_point[2] + outward[2] * 1.0)
        shapes = {name: shape for name, shape in assembly.items()
                  if not name.startswith("fixed_cover_")}
        shapes[boss["the_panel"]] = cover.components[boss["the_panel"]]
        relevant = _the_relevant(shapes, axis_point, boss["the_row_z_mm"])
        intervals = _the_intervals(relevant, start, inward)
        text = "  z %+7.1f  %-28s : " % (boss["the_row_z_mm"], boss["the_panel"])
        for item in intervals:
            text += "%s %.2f..%.2f  " % (item["the_name"][:26],
                                         item["the_from_mm"],
                                         item["the_to_mm"])
        print(text)
        results.append({"the_row_z_mm": boss["the_row_z_mm"],
                        "the_panel": boss["the_panel"],
                        "the_intervals": intervals})
    print()

    # ---- the screw's length ----
    print("=== THE SCREW's LENGTH AT EACH POSITION ===")
    print("  (the panel's material + the gap + the thread's depth)")
    lengths = []
    for row in results:
        panel_t = None
        gap = None
        wall_from = None
        for item in row["the_intervals"]:
            if item["the_name"] == row["the_panel"]:
                panel_t = item["the_to_mm"] - item["the_from_mm"]
            elif item["the_name"] == "fixed_common_motor_chamber":
                wall_from = item["the_from_mm"]
            elif panel_t is not None and gap is None and wall_from is None:
                gap = item["the_to_mm"] - item["the_from_mm"]
        # the ray starts 1.0 mm outside the panel's outer face, so the
        # panel's own thickness plus its distance from the start
        panel_end = None
        for item in row["the_intervals"]:
            if item["the_name"] == row["the_panel"]:
                panel_end = item["the_to_mm"]
        wall_to = None
        for item in row["the_intervals"]:
            if item["the_name"] == "fixed_common_motor_chamber":
                wall_to = item["the_to_mm"]
        need = None
        if wall_to is not None:
            need = wall_to + THE_TAP_DEPTH
        lengths.append(need)
        print("  z %+7.1f  %-28s the screw must be %.2f mm long"
              % (row["the_row_z_mm"], row["the_panel"], need))
    print()
    finite = [value for value in lengths if value is not None]
    if finite:
        longest = max(finite)
        print("  the longest screw: %.2f mm" % longest)
        print("  the shortest standard length above it: M3x%.0f"
              % (math.ceil(longest / 5.0) * 5))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # a ring at an azimuth with no panel must find no panel
    empty_azimuth = 30.0
    start = ((140.0) * math.cos(math.radians(empty_azimuth)),
             (140.0) * math.sin(math.radians(empty_azimuth)), THE_ROWS[0])
    direction = (-math.cos(math.radians(empty_azimuth)),
                 -math.sin(math.radians(empty_azimuth)), 0.0)
    intervals = _the_intervals(
        {name: shape for name, shape in assembly.items()
         if name.startswith("fixed_cover_")},
        start, direction)
    found = [item["the_name"] for item in intervals]
    print("  a ring at %.0f deg finds: %s (it must be empty)"
          % (empty_azimuth, ", ".join(found) if found else "NOTHING"))
    if found:
        ok = False
    # and a ring at a motor's own axis must find the motor
    for name, shape in motors.items():
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.4) \
            .translate((0.0, 0.0, THE_ROWS[0])).val()
        common = shape.intersect(slab)
        if common is None:
            continue
        centre = common.Center()
        azimuth = math.degrees(math.atan2(centre.y, centre.x))
        start = ((140.0) * math.cos(math.radians(azimuth)),
                 (140.0) * math.sin(math.radians(azimuth)), THE_ROWS[0])
        direction = (-math.cos(math.radians(azimuth)),
                     -math.sin(math.radians(azimuth)), 0.0)
        intervals = _the_intervals(dict(motors), start, direction)
        found = [item["the_name"] for item in intervals]
        print("  a ring at %s's own axis (%.1f deg) finds: %s"
              % (name, azimuth, ", ".join(found) if found else "NOTHING"))
        if not found:
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the ring finds a motor where there is one and "
             "nothing where there is none" if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_screw_lengths_mm": lengths,
           "the_tap_depth_mm": THE_TAP_DEPTH,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_axis_profile.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
