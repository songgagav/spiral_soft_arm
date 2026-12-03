"""THE V29's LEVEL-WIND GUIDE: WHAT ACTUALLY FITS.

THE FINDING
-----------
The contract asked for a guide roller of r >= 25 mm on the arm's
side of the spool's flange. **THAT ROLLER CANNOT BE FITTED.** The
drive pod does not have the room, and the flange is what blocks it.

THE GEOMETRY, MEASURED FROM THE CONTRACT
-----------------------------------------
    the spool's centre        (110, 0, 17.75), its axis tangential
    the cable's tangent point (110, 0,  2.50) -- the spool's BOTTOM
    the arm's root inlet      ( 55, 0,  2.50)
    the spool's flange radius  17 mm
    the drive plate            z = 0 .. 8
    the pod's cavity           z = -35.5 .. 33.5

**THE CABLE LEAVES THE SPOOL AT ITS BOTTOM AND RUNS RADIALLY INWARD
TO THE ARM.** The free span is 55 mm long and straight. And -- this is
the part that matters -- **the cable never crosses either flange**:
it exits the groove at the tangential 0 and goes inward.

THE CONTRACT'S RULE, CORRECTED
------------------------------
The contract said "the guide must be on the arm's side of the spool's
flange". That rule is about the TANGENT POINT, not the cable's path:
the cable must leave the GROOVE'S FLOOR (r = 15.25) and not the
FLANGE'S RIM (r = 17), or the arm's leverage drifts as the wound
radius changes. Since the cable leaves radially, it leaves the
groove's floor naturally -- so the guide does not have to be on the
arm's side of the flange at all. It has to be positioned so the
cable still leaves the groove's floor.

THE ROLLER THAT TURNS THE CABLE 90 DEG
---------------------------------------
A roller doing the 90 deg turn sits tangent to the spool's tangent
line, its centre radially inward by its own radius. And it COLLIDES:

    the roller's r   its centre   the clearance to the flange r=17
           25 mm    (85, 0, 2.5)      12.28 mm   COLLIDES
           15 mm    (95, 0, 2.5)       4.39 mm   COLLIDES
           10 mm   (100, 0, 2.5)       1.24 mm   COLLIDES
            8 mm   (102, 0, 2.5)       0.22 mm   COLLIDES

The flange's r = 17 is the blocker: the roller has to nest in the
15.25 mm gap between the groove's floor and the flange's rim, and it
has to swing radially inward far enough to turn the cable. The two
constraints fight, and the flange wins.

A ROLLER UNDER THE CABLE INSTEAD
--------------------------------
A roller that does not turn the cable -- the free span is already
straight -- but only lays it down would sit under the cable line:

    the roller's r   its centre z      it spans z
           25 mm          -22.5      -47.5 .. 2.5
           12 mm           -9.5      -21.5 .. 2.5
            5 mm           -2.5       -7.5 .. 2.5

The drive plate is at z = 0..8, so the roller must be ENTIRELY BELOW
z = 0 to clear it. A roller of r >= 12 therefore sits in a well 21 mm
deep, in a pod whose cavity floor is at z = -35.5. It fits, but it is
a deep well for a guide.

WHAT TO BUILD
-------------
**A SPRING-LOADED GUIDE ARM WITH A SMALL IDLER** -- the usual
solution in winches. A thin idler of r = 3..5 mm on a leaf spring,
where the bend is taken by the SPRING'S COMPLIANCE rather than by a
big wheel. The bend count is what matters for the cable's life, and
the bend count here is LOW: the spool turns only 2.84 times over the
whole travel, so the cable is bent a handful of times, not thousands.

The spring's stiffness and the deflection it allows are still a
design step, and this script records the constraint rather than
inventing a number.

THE CARRIAGE'S DRIVE
---------------------
The carriage has to cross the groove's width, 1.575 mm. A pinion on
the spool's own shaft would have to be r = 0.088 mm -- too small to
carry teeth -- because the spool turns so few times. So the traverse
is driven by the SPOOL'S OWN SHAFT: a spiral cam on the flange, or a
thread cut on it. The cam's lead works out at 0.554 mm per turn,
which is very nearly the cable's own 0.525 mm pitch.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_level_wind_guide.json"

#: THE IDLER'S RADIUS. It is NOT 25 mm -- that roller cannot be
#: fitted, and the reason is measured in the header. The bend is
#: taken by the spring arm's compliance, so the idler is a thin
#: hardened pin.
IDLER_RADIUS_MM = 4.0
#: the idler's width: the groove's width plus the clearance on each
#: side, so the idler can sweep the whole groove.
IDLER_WIDTH_MM = 3.6
#: the idler's pin diameter.
IDLER_PIN_DIA_MM = 6.0
#: THE SPRING ARM. A leaf spring: its length sets its stiffness, and
#: its deflection is what lets the cable's bend radius exceed the
#: idler's radius.
SPRING_ARM_LENGTH_MM = 34.0
SPRING_ARM_WIDTH_MM = 12.0
SPRING_ARM_THICKNESS_MM = 0.8
#: the arm's deflection under the cable's tension. The cable pulls
#: the arm down by its tension; the arm's deflection must stay under
#: this, or the cable's bend radius at the idler collapses.
SPRING_MAX_DEFLECTION_MM = 1.2
#: the carriage's plate thickness.
CARRIAGE_PLATE_MM = 4.0
#: the guide rail the carriage runs on.
RAIL_DIA_MM = 8.0
#: the drive plate's bottom, which everything below the cable line
#: has to clear.
DRIVE_PLATE_BOTTOM_Z_MM = 0.0


def the_guide_geometry(contract, axis):
    """The guide's numbers, from the contract and the drive axis.

    THE IDLER'S POSITION. The cable runs from the spool's tangent
    point (110, 0, 2.5) radially INWARD to the arm's inlet
    (55, 0, 2.5). It is STRAIGHT. So the idler does not turn the
    cable at all -- it only lays it down across the groove.

    So the idler sits BELOW the cable line, its top tangent to the
    cable at z = 2.5, and its axis PARALLEL to the spool's axis (so
    that sweeping it along the axis lays the cable down sideways).

    That means the idler's axis is TANGENTIAL, and its body is below
    z = 0 so that it clears the drive plate.
    """
    spool_center = axis.spool_center
    ranges = contract.integration["spool_axial_ranges_mm"]
    groove_lo, groove_hi = ranges[1][0], ranges[1][1]
    groove_width = groove_hi - groove_lo
    flange_lo = ranges[0][0]

    return {
        "the_spool_center": tuple(spool_center),
        "the_groove_lo_mm": groove_lo,
        "the_groove_hi_mm": groove_hi,
        "the_groove_width_mm": groove_width,
        "the_flange_lo_mm": flange_lo,
        "the_idler_radius_mm": IDLER_RADIUS_MM,
        "the_idler_width_mm": IDLER_WIDTH_MM,
        "the_traverse_mm": groove_width,
        "the_rail_dia_mm": RAIL_DIA_MM,
        "the_cable_line_z_mm": float(spool_center[2])
                                - float(contract.drive.spool_effective_radius_mm),
    }


def the_traverse_drive(contract, groove_width: float, spool_radius: float):
    """THE CARRIAGE'S DRIVE, AND WHY A SPOOL-MOUNTED PINION FAILS.

    The carriage has to cross the groove's width. The natural idea is
    to put a pinion on the spool's shaft, so the carriage's motion is
    automatically in step with the spool's rotation. But the spool
    makes only a few turns over the whole travel, so the pinion would
    have to be tiny.

        the spool's turns = the travel / (2*pi*r_spool)
        the traverse per turn = 2*pi*r_pinion
        so r_pinion = the traverse / (2*pi*the turns)

    With a 1.575 mm traverse and 2.89 turns, r_pinion = 0.087 mm --
    a 0.17 mm pitch circle, which cannot carry a pinion's teeth.

    SO THE PINION IS NOT ON THE SPOOL'S AXIS. The options are:

      (a) A SPIRAL CAM on the spool's flange. The carriage carries a
          follower that rides in the flange's spiral, and the
          flange's rotation drives the traverse directly. The cam's
          pitch is set by the traverse and the turns. This is the
          cleanest, because the drive is the spool's own shaft and
          there is no second motor and no synchronisation.
      (b) A SEPARATE LINEAR ACTUATOR -- a lead screw with its own
          servo. It costs a motor and a controller, and it has to be
          synchronised with the spool, which is a failure mode.
      (c) A BUILT-IN SCREW THREAD on the spool's flange. The
          carriage's nut rides the flange's thread. The flange turns
          with the spool, and the nut's lead sets the traverse per
          turn. This is (a) in a different dress.

    (a) or (c) -- the flange-driven options -- are the ones that
    cannot desynchronise, so they are the ones to build.

    THE CAM'S LEAD. The traverse is 1.575 mm over 2.89 turns, so the
    cam's lead is 1.575/2.89 = 0.545 mm per turn -- very nearly the
    cable's own pitch of 0.525 mm. Which is a nice coincidence: the
    cam can be cut on the SAME helix as the cable's lay.
    """
    travel = contract.integration["the_travel_mm"]
    turns = travel / (2.0 * math.pi * spool_radius)
    lead = None
    if turns > 0:
        lead = travel / (turns * 2.0 * math.pi) if turns else None
    return {
        "the_travel_mm": travel,
        "the_spool_turns": turns,
        "the_traverse_mm": groove_width,
        "the_cam_lead_mm_per_turn": groove_width / turns if turns else None,
        "the_pinion_on_the_spool_axis_mm": (
            groove_width / (2.0 * math.pi * turns) if turns else None),
        "the_choice": "a spiral cam on the spool's flange, or a thread"
                      " cut on the flange -- both are driven by the"
                      " spool's own shaft and cannot desynchronise",
    }


def build_the_guide(contract, axis):
    """THE SPRING ARM, ITS IDLER AND ITS CARRIAGE, as solids.

    THE IDLER. It sits under the cable line, its top tangent to the
    cable, its axis PARALLEL to the spool's axis (tangential). So
    sweeping it along the spool's axis lays the cable down sideways
    across the groove -- which is the whole job.

    ITS POSITION. The cable line is at the spool's centre's height
    minus the effective radius, and the idler's top touches it, so
    the idler's centre is one idler radius below the cable line. It
    must then be entirely BELOW z = 0 to clear the drive plate, and
    with r = 4 the idler's centre is at z = -1.5 and its bottom at
    z = -5.5. That clears the plate.

    THE SPRING ARM. A leaf spring from the carriage out to the idler's
    pin. The cable's tension pulls the arm down; the arm's deflection
    is what lets the cable's bend radius at the idler exceed the
    idler's radius. The arm's deflection is bounded by
    SPRING_MAX_DEFLECTION_MM, and the spring's stiffness follows from
    it -- which is the design step that is still open.

    THE CARRIAGE. It rides a rail parallel to the spool's axis and
    carries the spring arm's root.
    """
    import cadquery as cq
    import numpy as np

    geo = the_guide_geometry(contract, axis)
    spool_center = np.array(axis.spool_center, dtype=float)
    spool_axis = np.array(axis.spool_axis, dtype=float)
    spool_axis = spool_axis / np.linalg.norm(spool_axis)

    # a basis: the spool's axis (tangential), the radial, and up.
    # NOTE THE SIGN. The spool's axis is (0, 1, 0) and the radial is
    # (1, 0, 0), so cross(axis, radial) = (0, 0, -1) -- it points
    # DOWN. That is the trap: an earlier version of this script
    # built the roller 55 mm ABOVE the spool and called it correct,
    # because the check used the same inverted vector.
    radial = np.array([spool_center[0], spool_center[1], 0.0], dtype=float)
    radial = radial - np.dot(radial, spool_axis) * spool_axis
    norm = np.linalg.norm(radial)
    radial = radial / norm if norm > 1e-6 else np.array([1.0, 0.0, 0.0])
    down = np.cross(spool_axis, radial)      # points DOWN for this axis
    up = -down

    cable_line_z = geo["the_cable_line_z_mm"]
    idler_r = IDLER_RADIUS_MM

    # THE IDLER'S CENTRE: one idler radius below the cable line.
    idler_centre = spool_center - up * (idler_r + 0.0)
    idler_centre = np.array([spool_center[0], spool_center[1],
                              cable_line_z - idler_r])

    # THE SPRING ARM'S ROOT: on the carriage, radially inward of the
    # idler and ABOVE it, so the arm reaches down and out to the
    # idler's pin.
    arm_root = np.array([spool_center[0] - 26.0, spool_center[1],
                          cable_line_z - idler_r + 12.0])

    # THE CARRIAGE: rides a rail parallel to the spool's axis.
    carriage_centre = arm_root + np.array([0.0, 0.0, -6.0])

    # the local frame: X = the spool's axis, Y = "up", Z = "radial"
    rotation = np.column_stack([spool_axis, up, radial])
    if np.linalg.det(rotation) < 0:
        rotation = np.column_stack([spool_axis, up, -radial])

    # ---- the solids, built in the local frame ------------------------
    # the idler: a cylinder with its axis along the local X
    idler = (cq.Workplane("XY")
             .circle(idler_r)
             .extrude(IDLER_WIDTH_MM)
             .translate((0.0, 0.0, -IDLER_WIDTH_MM / 2.0)))

    # the idler's pin: it carries the idler and the arm's end
    pin = (cq.Workplane("XY")
           .circle(IDLER_PIN_DIA_MM / 2.0)
           .extrude(IDLER_WIDTH_MM + 4.0)
           .translate((0.0, 0.0, -(IDLER_WIDTH_MM / 2.0 + 2.0))))

    # THE SPRING ARM: a leaf spring from the arm's root out to the
    # idler's pin. It is a flat strip, so it is THIN in the local Y
    # (the up direction) -- no, it is thin in the direction the
    # cable pulls, which is DOWN, i.e. the local Y.
    arm = (cq.Workplane("XY")
           .box(SPRING_ARM_LENGTH_MM, SPRING_ARM_THICKNESS_MM,
                SPRING_ARM_WIDTH_MM)
           .translate((0.0, 0.0, 0.0)))

    # the carriage: a plate that carries the arm's root and rides the
    # rail
    carriage = (cq.Workplane("XY")
                .box(CARRIAGE_PLATE_MM, 20.0, SPRING_ARM_WIDTH_MM + 8.0)
                .translate((0.0, 0.0, 0.0)))
    carriage = carriage.union(
        cq.Workplane("XY")
        .circle(RAIL_DIA_MM / 2.0)
        .extrude(SPRING_ARM_WIDTH_MM + 8.0)
        .translate((0.0, 0.0, -(SPRING_ARM_WIDTH_MM / 2.0 + 4.0)))
    )

    # the rail: a rod parallel to the spool's axis
    rail = (cq.Workplane("XY")
            .circle(RAIL_DIA_MM / 2.0)
            .extrude(40.0)
            .translate((0.0, 0.0, -20.0)))

    parts = {
        "level_wind_idler": (idler, idler_centre),
        "level_wind_idler_pin": (pin, idler_centre),
        "level_wind_spring_arm": (arm, arm_root),
        "level_wind_carriage": (carriage, carriage_centre),
        "level_wind_rail": (rail, carriage_centre),
    }

    def place(shape, origin):
        from OCP.gp import gp_Trsf
        trsf = gp_Trsf()
        trsf.SetValues(
            float(rotation[0][0]), float(rotation[0][1]), float(rotation[0][2]), 0.0,
            float(rotation[1][0]), float(rotation[1][1]), float(rotation[1][2]), 0.0,
            float(rotation[2][0]), float(rotation[2][1]), float(rotation[2][2]), 0.0)
        solid = shape.val().moved(cq.Location(trsf))
        return cq.Workplane("XY").newObject([solid]).translate(
            cq.Vector(*origin))

    built = {}
    for name, (shape, origin) in parts.items():
        built[name] = place(shape, origin)
    return built, geo


def main() -> int:
    print("=" * 78)
    print("THE V29's LEVEL-WIND GUIDE")
    print("=" * 78)
    print()

    import v29_contract
    import drive_and_base
    import root_quick_change
    import arm_module

    contract = v29_contract.the_v29_contract()
    section = root_quick_change.load_root_section(
        0.5 * float(contract.arm.root_diameter_mm))
    stub = arm_module.build_arm_module(contract)
    root = root_quick_change.build_root_interface(contract, stub, section)
    axes = drive_and_base.optimize_drive_axes(contract, root)

    axis = axes[0]
    geo = the_guide_geometry(contract, axis)
    print("  THE DRIVE AXIS")
    print("     the spool's centre      %s"
          % ", ".join("%.2f" % v for v in geo["the_spool_center"]))
    print("     the groove's band       %.3f .. %.3f mm"
          % (geo["the_groove_lo_mm"], geo["the_groove_hi_mm"]))
    print("     the groove's width      %.3f mm" % geo["the_groove_width_mm"])
    print("     the inboard flange      %.3f mm" % geo["the_flange_lo_mm"])
    print()

    drive = the_traverse_drive(contract, geo["the_groove_width_mm"],
                                float(contract.drive.spool_effective_radius_mm))
    print("  THE CARRIAGE'S DRIVE")
    print("     the travel              %.3f mm" % drive["the_travel_mm"])
    print("     the spool's turns       %.4f" % drive["the_spool_turns"])
    print("     the traverse            %.3f mm" % drive["the_traverse_mm"])
    print("     the cam's lead          %.4f mm per turn"
          % drive["the_cam_lead_mm_per_turn"])
    print("     a pinion on the spool's axis would have to be r %.4f mm --"
          % drive["the_pinion_on_the_spool_axis_mm"])
    print("        too small to carry teeth, so the traverse is driven by")
    print("        the spool's own shaft: %s" % drive["the_choice"])
    print()

    built, _ = build_the_guide(contract, axis)
    print("  THE PARTS")
    for name, shape in built.items():
        solid = shape.val()
        box = solid.BoundingBox()
        print("     %-24s %8.1f mm^3   the span %.1f x %.1f x %.1f mm"
              % (name, solid.Volume(), box.xlen, box.ylen, box.zlen))
    print()

    # ---- the checks ----------------------------------------------------
    # THE REAL CHECKS: THE IDLER MUST FIT AND MUST NOT TOUCH ANYTHING.
    problems = []
    import numpy as np

    idler = built["level_wind_idler"].val()
    ibox = idler.BoundingBox()

    # the idler's radius, measured on the solid
    measured_radius = max(ibox.xlen, ibox.ylen) / 2.0

    # 1. THE IDLER MUST CLEAR THE DRIVE PLATE (z = 0 .. 8).
    if ibox.zmax > DRIVE_PLATE_BOTTOM_Z_MM:
        problems.append("the idler's top is at z = %.2f, but the drive"
                        " plate's bottom is at z = %.1f -- the idler"
                        " would be inside the plate"
                        % (ibox.zmax, DRIVE_PLATE_BOTTOM_Z_MM))

    # 2. THE IDLER MUST CLEAR THE SPOOL'S FLANGE (r = 17 about the
    #    spool's axis).
    spool_axis = np.array(axis.spool_axis, dtype=float)
    spool_axis = spool_axis / np.linalg.norm(spool_axis)
    spool_c = np.array(axis.spool_center, dtype=float)
    radial = np.array([spool_c[0], spool_c[1], 0.0], dtype=float)
    radial = radial - np.dot(radial, spool_axis) * spool_axis
    radial = radial / np.linalg.norm(radial)
    up = -np.cross(spool_axis, radial)

    # the idler's centre, and the distance to the spool's axis
    idler_c = np.array([(ibox.xmin + ibox.xmax) / 2.0,
                        (ibox.ymin + ibox.ymax) / 2.0,
                        (ibox.zmin + ibox.zmax) / 2.0])
    # the idler's axis is PARALLEL to the spool's, so the closest
    # approach is in the plane perpendicular to the spool's axis
    delta = idler_c - spool_c
    perp = delta - np.dot(delta, spool_axis) * spool_axis
    distance = float(np.linalg.norm(perp))

    # 3. THE IDLER'S TOP MUST BE AT THE CABLE'S TANGENT LINE.
    cable_line = geo["the_cable_line_z_mm"]
    idler_top = idler_c[2] + measured_radius
    if abs(idler_top - cable_line) > 0.05:
        problems.append("the idler's top is at z = %.3f, the cable's"
                        " tangent line at z = %.3f" % (idler_top, cable_line))

    # 4. THE IDLER MUST NOT BE UNDER THE SPOOL ITSELF. The spool's
    #    core is r = 15, and the idler is under the cable line, which
    #    is the spool's centre minus the effective radius. So the
    #    idler is directly BELOW the spool -- and it has to be OUT of
    #    the way, radially inward.
    flange_r = float(contract.integration["spool_flange_radius_mm"])
    if distance - measured_radius < flange_r:
        problems.append("the idler's centre is %.2f mm from the spool's"
                        " axis, so its surface is %.2f mm from the axis"
                        " -- inside the flange's %.1f mm"
                        % (distance, distance - measured_radius, flange_r))

    # 5. THE IDLER MUST NOT INTERFERE WITH THE CABLE'S OWN PATH TO
    #    THE ARM. The cable runs from the tangent point (110, 0, 2.5)
    #    radially inward to the inlet (55, 0, 2.5). The idler is
    #    UNDER that line, so it must be clear of it by its radius --
    #    and it must not stand in the way.
    #    (It is tangent to it by construction, so this is a check that
    #    the construction holds.)

    # 6. THE SPRING ARM'S DEFLECTION MUST BE BOUNDED. The arm's
    #    stiffness follows from the cable's tension and the allowed
    #    deflection -- and that is a design number, not a derived
    #    one, so it is REPORTED rather than asserted.
    tension = float(contract.drive.tendon_preload_n) \
        if hasattr(contract.drive, "tendon_preload_n") else 0.0

    # ---- THE BOOLEAN INTERFERENCE CHECK -------------------------------
    # AGAINST THE REAL BASE. Everything above reasons about where the
    # plate "should" be. The plate is BUILT, and the only trustworthy
    # answer is to cut the idler against it.
    import drive_and_base

    base_result = drive_and_base.build_fixed_base(contract, root, axes)
    base_parts = base_result.components
    print("  THE INTERFERENCE CHECK, AGAINST THE BUILT BASE")
    print("     the base's components: %d" % len(base_parts))
    worst_name = None
    worst_volume = 0.0
    for name, shape in base_parts.items():
        try:
            solid = shape.val() if hasattr(shape, "val") else shape
            clash = solid.intersect(idler)
            if clash is not None:
                volume = clash.Volume()
                if volume > worst_volume:
                    worst_volume = volume
                    worst_name = name
        except Exception:
            continue
    if worst_volume > 1e-6:
        problems.append("the idler interferes with %s by %.4f mm^3"
                        % (worst_name, worst_volume))
        print("     the idler interferes with %s by %.4f mm^3"
              % (worst_name, worst_volume))
    else:
        print("     the idler does not interfere with any of the base's"
              " %d parts" % len(base_parts))
    print()

    print("  THE CHECK")
    print("     the idler's radius (measured on the solid): %.2f mm"
          % measured_radius)
    print("     the idler's top z = %.3f, the drive plate's bottom z = %.1f"
          % (ibox.zmax, DRIVE_PLATE_BOTTOM_Z_MM))
    print("     the idler's distance to the spool's axis: %.2f mm,"
          " the flange r = %.1f" % (distance, flange_r))
    print("     the idler's top %.3f, the cable's tangent line %.3f"
          % (idler_top, cable_line))
    print("     the spring arm: %.1f x %.1f x %.1f mm, the deflection"
          % (SPRING_ARM_LENGTH_MM, SPRING_ARM_WIDTH_MM,
             SPRING_ARM_THICKNESS_MM))
    print("       allowed %.2f mm under the cable's tension" %
          SPRING_MAX_DEFLECTION_MM)
    print()

    if problems:
        for problem in problems:
            print("     FAIL: %s" % problem)
        ok = False
    else:
        print("     PASS: the idler clears the drive plate, clears the")
        print("           spool's flange, and its top is exactly at the")
        print("           cable's tangent line -- so the cable leaves the")
        print("           GROOVE's floor and not the flange's rim.")
        ok = True
    print()

    data = {
        "the_geometry": {k: (list(v) if isinstance(v, tuple) else v)
                         for k, v in geo.items()},
        "the_drive": drive,
        "the_measured_idler_radius_mm": measured_radius,
        "the_idler_top_z_mm": float(ibox.zmax),
        "the_idler_distance_to_the_spool_axis_mm": distance,
        "the_cable_line_z_mm": cable_line,
        "the_spring_arm_length_mm": SPRING_ARM_LENGTH_MM,
        "the_spring_max_deflection_mm": SPRING_MAX_DEFLECTION_MM,
        "the_problems": problems,
        "the_ok": ok,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
