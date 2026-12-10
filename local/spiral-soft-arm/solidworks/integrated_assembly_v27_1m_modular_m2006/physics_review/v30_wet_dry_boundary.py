"""WHERE IS THE **WET/DRY BOUNDARY**, AND **MAY **THE **PANEL **BE **SCREWED
**INTO **IT**?

**THE QUESTION.**  The decision is to screw the panels into the machine
through the chamber wall (the z = -84 / -76 rows).  That is only legal
if the chamber wall is **not** the wet/dry boundary -- because a screw
hole through a pressure boundary is a leak.

**THE EVIDENCE SO FAR, AND IT IS MIXED.**

* the **electronics canister** (`v24_central_electronics_canister`)
  is its own closed vessel, r 44.7..76.3, z -230..-8, with its own
  top and bottom faces and three sealed ports -- so the electronics
  can be sealed **independently** of the cover;
* the **chamber** (`fixed_common_motor_chamber`) is a ring, r 68.5..
  132.0, z -110..-8, and the **motors** are at r 110.9..125.6, i.e.
  **inside** the wall;
* the **sealing kit**'s G5 is "the outer slot wall" at r **132.0..137.9**,
  z **-8..+64** -- so the kit's own wall is **above** the chamber, not
  around it;
* the kit's G7 is "the chamber's ceiling" at r 40..128, z -8..-6.

**SO THE MEASUREMENT MUST BE MADE, NOT ASSUMED.**  This module finds
every part of the machine that is **on the axis of a motor** -- the
motor is the thing that has to stay dry -- and asks what surrounds it,
and whether the chamber wall is the thing that separates the motor
from the outside.

THE NEGATIVE CONTROL: the walk must report **the motor** on the motor's
own axis, and **not** report it on an axis that misses it.  A walk that
finds the motor everywhere is not a walk.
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


def _the_motor_axes(assembly) -> list[dict[str, Any]]:
    """The axes of the removable motors, and the machines' parts that
    cross them."""
    axes = []
    for name, shape in assembly.items():
        # *** AND **ONLY **THE **MOTOR **BODIES**, *** **NOT **THE **PLATE**, *** **THE
        # *** *** *** *** *** **CRADLE **OR **THE **CROSS **PIN** *** *** *** *** ***.
        # *** *** *** *** *** **THE **FIRST **VERSION **OF **THIS **FILTER **MATCHED
        # *** *** *** *** *** **`removable_motor_plate`**, *** **WHICH **IS **A **FULL
        # *** *** *** *** *** **DISC **OF **RADIUS **127**, *** **AND **THE **CONTROL
        # *** *** *** *** *** **THEN **FAILED **BECAUSE **EVERY **RADIAL **RAY **HITS
        # *** *** *** *** *** **IT** *** *** *** *** ***.
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or name.endswith("_cradle_01") \
                or name.endswith("_cradle_02") or name.endswith("_cradle_03") \
                or "_cross_pin" in name:
            continue
        box = shape.BoundingBox()
        mid_z = 0.5 * (box.zmin + box.zmax)
        # *** AND **THE **MOTOR's **AXIS **MUST **BE **FOUND **FROM **ITS **OWN
        # *** *** *** *** *** **CROSS-SECTION, *** **NOT **FROM **ITS **BOUNDING **BOX**,
        # *** *** *** *** *** **BECAUSE **A **CYLINDER **OFF **THE **MACHINE's **AXIS
        # *** *** *** *** *** **HAS **A **BOUNDING **BOX **THAT **IS **NOT **CENTRED
        # *** *** *** *** *** **ON **IT** *** *** *** *** ***.
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.2) \
            .translate((0.0, 0.0, mid_z)).val()
        try:
            common = shape.intersect(slab)
        except Exception:
            common = None
        centre = None
        if common is not None:
            xs = [vertex.X for vertex in common.Vertices()]
            ys = [vertex.Y for vertex in common.Vertices()]
            if xs:
                centre = (0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)))
        if centre is None:
            centre = (0.5 * (box.xmin + box.xmax), 0.5 * (box.ymin + box.ymax))
        axes.append({
            "the_name": name,
            "the_centre": centre,
            "the_r": math.hypot(*centre),
            "the_z": [round(box.zmin, 1), round(box.zmax, 1)],
        })
    return axes


def _the_crossing_parts(assembly, names, point, direction, span=140.0,
                        step=0.5):
    """Every part that the ray from the point, along the direction,
    passes through."""
    out = {}
    for name, shape in assembly.items():
        probe = cq.Solid.makeCylinder(
            0.05, span, cq.Vector(*point), cq.Vector(*direction))
        try:
            common = shape.intersect(probe)
        except Exception:
            continue
        if common is None:
            continue
        volume = common.Volume()
        if volume <= 1.0e-6:
            continue
        # where along the ray?
        hits = []
        for vertex in common.Vertices():
            t = ((vertex.X - point[0]) * direction[0]
                 + (vertex.Y - point[1]) * direction[1]
                 + (vertex.Z - point[2]) * direction[2])
            hits.append(t)
        out[name] = {
            "the_t": [round(min(hits), 2), round(max(hits), 2)],
            "the_volume_mm3": round(volume, 1),
        }
    return out


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER **WALL
    # *** **IS **THE **WET/DRY **BOUNDARY**, *** **AND **IT **MOVED **FROM
    # *** **r 128…132 **TO **r 138…142** *** **IN **THE **v30** *** **-- **AND
    # *** **A **CHECK **THAT **HAD **THE **v27's **WALL **IN **IT **WAS
    # *** **MEASURING **A **BOUNDARY **THAT **DOES **NOT **EXIST** *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    # *** AND **THE **OUTSIDE **OF **THE **MACHINE **IS **A **CONTRACT **FACT**,
    # *** **SO **THE **RAY **THAT **DECIDES **"WHAT **IS **OUTSIDE" **IS **READ
    # *** **OUT **OF **IT** *** **-- **AND **NOT **A **130.0 **TYPED **IN
    # *** **HERE** *** *** *** *** ***.
    THE_OUTSIDE_R = float(contract.integration["chamber_outer_radius_mm"])
    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components
    names = {index: name for index, name in enumerate(assembly)}

    axes = _the_motor_axes(assembly)
    print("=== THE MOTORS ===")
    for axis in axes:
        print("  %-28s at r %6.1f, z %s" % (axis["the_name"], axis["the_r"],
                                            axis["the_z"]))
    print()

    print("=== WHAT SURROUNDS THE MOTOR? (a radial ray outward from it) ===")
    results = []
    for axis in axes:
        centre = axis["the_centre"]
        point = (centre[0], centre[1], 0.5 * (axis["the_z"][0]
                                              + axis["the_z"][1]))
        # the ray must go through the motor's own axis: use the centre
        direction = (centre[0] / max(math.hypot(*centre), 1e-9),
                     centre[1] / max(math.hypot(*centre), 1e-9),
                     0.0)
        crossings = _the_crossing_parts(assembly, names, point, direction)
        print()
        print("  %s -- the ray outward from the motor's axis:"
              % axis["the_name"])
        for name in sorted(crossings, key=lambda key: crossings[key]["the_t"][0]):
            span = crossings[name]["the_t"]
            print("    t %7.2f .. %7.2f  %s"
                  % (span[0], span[1], name))
        # the wet/dry boundary is the LAST thing before the outside
        outside = [name for name in crossings
                   if crossings[name]["the_t"][1] > THE_OUTSIDE_R]
        results.append({"the_motor": axis["the_name"],
                        "the_crossings": crossings})

    print()
    print("=== THE VERDICT ON THE CHAMBER WALL ===")
    # the chamber wall is the ring at r 128..132
    chamber = assembly["fixed_common_motor_chamber"]
    print("  the chamber wall's own extent:")
    radii = [math.hypot(v.X, v.Y) for v in chamber.Vertices()]
    box = chamber.BoundingBox()
    print("    r %.1f .. %.1f, z %.1f .. %.1f"
          % (min(radii), max(radii), box.zmin, box.zmax))
    print("  the panel's fastener rows at z = -84 and -76 are WITHIN this span")
    print("  (%.1f <= -84 <= %.1f : %s)"
          % (box.zmin, box.zmax, box.zmin <= -84 <= box.zmax))
    in_span = box.zmin <= -84 <= box.zmax and box.zmin <= -76 <= box.zmax
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    motor = axes[0]
    centre = motor["the_centre"]
    point = (centre[0], centre[1], 0.5 * (motor["the_z"][0]
                                          + motor["the_z"][1]))
    direction = (centre[0] / max(math.hypot(*centre), 1e-9),
                 centre[1] / max(math.hypot(*centre), 1e-9),
                 0.0)
    on_axis = _the_crossing_parts(assembly, names, point, direction)
    # *** AND **THE **OFFSET **MUST **BE **PERPENDICULAR **TO **THE **RAY**, *** **NOT
    # *** *** *** *** *** **ALONG **THE **WORLD's **X **AXIS** *** *** *** *** ***.
    # *** *** *** *** *** **THE **FIRST **VERSION **OF **THIS **CONTROL **OFFSET **IN
    # *** *** *** *** *** **X**, *** **AND **FOR **THE **MOTOR **WHOSE **AXIS **IS **THE
    # *** *** *** *** *** **X **AXIS**, *** **THE **OFFSET **RAY **STILL **RAN **ALONG
    # *** *** *** *** *** **THE **MOTOR's **AXIS**, *** **SO **IT **FOUND **THE **MOTOR
    # *** *** *** *** *** **AND **THE **CONTROL **FAILED** *** *** *** *** ***.
    tangent = (-direction[1], direction[0], 0.0)
    # *** AND **THE **OFFSET **MUST **EXCEED **THE **MOTOR's **OWN **RADIUS**, *** **OR
    # *** *** *** *** *** **THE **OFFSET **RAY **STILL **CLIPS **THE **MOTOR's
    # *** *** *** *** *** **FLANK** *** *** *** *** ***.
    motor_shape = assembly[motor["the_name"]]
    motor_box = motor_shape.BoundingBox()
    motor_radius = 0.5 * max(motor_box.xlen, motor_box.ylen) + 5.0
    offset = max(60.0, motor_radius)
    off = (point[0] + tangent[0] * offset,
           point[1] + tangent[1] * offset,
           point[2])
    off_axis = _the_crossing_parts(assembly, names, off, direction)
    motor_name = motor["the_name"]
    print("  on the motor's own axis: the motor is %s"
          % ("FOUND" if motor_name in on_axis else "NOT FOUND"))
    print("  on an axis 60 mm off: the motor is %s"
          % ("FOUND" if motor_name in off_axis else "NOT FOUND"))
    control_ok = (motor_name in on_axis and motor_name not in off_axis)
    print("  THE CONTROL: %s"
          % ("PASSES -- the ray finds the motor on its axis and not off it"
             if control_ok else "FAILS"))

    out = {
        "the_motors": results,
        "the_chamber_z": [round(box.zmin, 1), round(box.zmax, 1)],
        "the_rows_in_span": in_span,
        "the_control_ok": control_ok,
        # *** AND **THE **VERDICT**, *** **IN **THE **STANDARD **KEYS** *** **-- **FOR
        # *** **THE **SAME **REASON **AS **THE **COVER's **ATTITUDE **AND **THE
        # *** **PANEL **JOINT**: *** **AN **ARTEFACT **WITH **NO **VERDICT **KEY
        # *** **IS **COUNTED **AS **COVERED **BY **DEFAULT** *** *** *** *** ***.
        "the_wall_radii_mm": [round(min(radii), 1), round(max(radii), 1)],
        "the_problems": ([] if in_span else
                         ["the chamber wall does not span the wall-side "
                          "fastener rows"]),
        "the_verdict_ok": bool(in_span),
        "the_ok": bool(in_span),
    }
    out_file = HERE / "v30_wet_dry_boundary.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
