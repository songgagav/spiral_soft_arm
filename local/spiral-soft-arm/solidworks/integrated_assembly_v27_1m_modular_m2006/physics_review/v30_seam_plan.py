"""WHERE CAN THE PRINTED CHAMBER WALL BE SPLIT?

**THE CONSTRAINT.**  The chamber wall is the **wet/dry boundary for
the three motors**.  If it is printed in segments, the **joints
between the segments are holes in that boundary** -- and the joints
are in the wet zone.  So a joint must either be:

* **outside the wet zone** -- the wet zone is the annulus between the
  wall's inner face (r 128) and the panels' inner material, so a
  joint that is **sealed** (an O-ring groove, or a tongue-and-groove
  that closes on itself) is required wherever the joint is; or
* **on the dry side** -- a joint that lands where the wall's inner
  face is dry.

**AND THE SEGMENT COUNT IS CHOSEN BY THE PRINT BED.**  Measured
(`v30_printable_base.py`): the chamber is **264 mm** across, so it
needs **3 segments** of 120 deg each, and the biggest piece is
**198.0 mm** -- inside the 240 mm bed.  **Two segments of 180 deg**
would be 264 mm wide and **do not fit**.

**SO THE SEAMS MUST BE AT 3 AZIMUTHS, 120 deg APART.**  And they must
not land on a fastener.

**THIS MODULE ANSWERS: WHERE ARE THE SEAMS, AND DO THEY CLEAR THE
FASTENERS AND THE MOTORS?**

THE NEGATIVE CONTROL: a seam at an azimuth with a motor behind it
must find that motor, and a seam at an azimuth with nothing must find
nothing.  A seam plan that cannot tell those apart is blind.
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
THE_WALL_OUTER_R = 132.0
THE_SEGMENTS = 3
THE_SEAM_WIDTH = 2.0
THE_STEP = 0.5


def _the_motor_azimuths(assembly) -> dict[str, float]:
    """Each motor's axis azimuth, by its section's area centroid."""
    out = {}
    for name, shape in assembly.items():
        if not name.startswith("removable_motor_"):
            continue
        if name.endswith("_plate") or "_cross_pin" in name \
                or "_cradle" in name:
            continue
        slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.4) \
            .translate((0.0, 0.0, THE_ROWS[0])).val()
        try:
            common = shape.intersect(slab)
        except Exception:
            continue
        if common is None or common.Volume() < 1.0e-6:
            continue
        centre = common.Center()
        out[name] = math.degrees(math.atan2(centre.y, centre.x))
    return out


def _the_material_at(assembly, azimuth_deg: float, z: float) -> list[str]:
    """The parts a radial ray meets at this azimuth."""
    hits = []
    for name, shape in assembly.items():
        if name.startswith("fixed_cover_"):
            continue
        points = [(0.0, 0.0)]
        for step in range(9):
            angle = math.radians(azimuth_deg - 0.25
                                 + 0.5 * step / 4.0)
            points.append((200.0 * math.cos(angle), 200.0 * math.sin(angle)))
        wedge = (cq.Workplane("XY").polyline(points).close()
                 .extrude(2.0).val())
        wedge = wedge.translate((0.0, 0.0, z - 1.0))
        try:
            common = shape.intersect(wedge)
        except Exception:
            continue
        if common is not None and common.Volume() > 1.0e-6:
            hits.append(name)
    return hits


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

    motors = _the_motor_azimuths(assembly)
    print("=== THE MOTORS' AXES ===")
    for name, azimuth in sorted(motors.items()):
        print("  %-22s %8.2f deg" % (name, azimuth))
    print()

    print("=== THE FASTENER's AZIMUTHS ===")
    fastener_azimuths = {}
    for boss in cover.nut_bosses:
        if boss["the_row_z_mm"] not in THE_ROWS:
            continue
        axis = boss["the_axis_point"]
        azimuth = math.degrees(math.atan2(axis[1], axis[0]))
        fastener_azimuths.setdefault(boss["the_row_z_mm"], []).append(
            (azimuth, boss["the_panel"]))
    for z in sorted(fastener_azimuths):
        print("  z %+7.1f : %s" % (z, ", ".join(
            "%.1f" % azimuth for azimuth, _panel
            in sorted(fastener_azimuths[z]))))
    print()

    print("=== THE SEAM PLAN ===")
    print("  (the wall is split into %d segments of %.0f deg)"
          % (THE_SEGMENTS, 360.0 / THE_SEGMENTS))
    # the candidate seam azimuths: a free start, swept in 1 deg steps
    best = None
    for start in range(360):
        seams = [(start + 360.0 / THE_SEGMENTS * index) % 360.0
                 for index in range(THE_SEGMENTS)]
        # a seam must clear every fastener by half its width plus a
        # clearance
        clearance = 6.0
        ok = True
        for z, rows in fastener_azimuths.items():
            for azimuth, _panel in rows:
                for seam in seams:
                    delta = abs((azimuth - seam + 180.0) % 360.0 - 180.0)
                    if delta < clearance:
                        ok = False
        if not ok:
            continue
        # and it must not land on a motor
        motor_hits = 0
        for seam in seams:
            hits = _the_material_at(assembly, seam, THE_ROWS[0])
            for hit in hits:
                if hit in motors:
                    motor_hits += 1
        if motor_hits:
            continue
        # prefer the plan whose seams are farthest from the motors
        worst = 0.0
        for seam in seams:
            for azimuth in motors.values():
                delta = abs((azimuth - seam + 180.0) % 360.0 - 180.0)
                worst = max(worst, delta)
        if best is None or worst > best[0]:
            best = (worst, seams)
    if best is None:
        print("  *** NO SEAM PLAN CLEARS EVERY FASTENER AND EVERY MOTOR")
        results = {"the_seams": None}
    else:
        print("  the best plan: the seams at %s deg"
              % ", ".join("%.1f" % seam for seam in best[1]))
        print("  the closest approach to a motor's axis: %.1f deg" % best[0])
        results = {"the_seams": [round(seam, 1) for seam in best[1]],
                   "the_motor_clearance_deg": round(best[0], 1)}
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    # a seam AT a motor's axis must find the motor
    for name, azimuth in motors.items():
        hits = _the_material_at(assembly, azimuth, THE_ROWS[0])
        found = name in hits
        print("  at %s's own axis (%.1f deg): the motor is %s"
              % (name, azimuth, "FOUND" if found else "*** MISSED"))
        if not found:
            ok = False
    # a seam where nothing is must find nothing
    quiet = 60.0
    for name, azimuth in motors.items():
        if abs((azimuth - quiet + 180.0) % 360.0 - 180.0) > 20.0:
            break
    else:
        quiet = 20.0
    hits = _the_material_at(assembly, quiet, THE_ROWS[0])
    motors_hit = [hit for hit in hits if hit in motors]
    print("  at %.0f deg: the motors found: %s"
          % (quiet, ", ".join(motors_hit) if motors_hit else "NONE"))
    if motors_hit:
        ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the ray finds a motor where there is one and "
             "none where there is none" if control_ok else "FAILS"))

    results["the_motors"] = {n: round(a, 2) for n, a in motors.items()}
    results["the_control_ok"] = control_ok
    out_file = HERE / "v30_seam_plan.json"
    out_file.write_text(json.dumps(results, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
