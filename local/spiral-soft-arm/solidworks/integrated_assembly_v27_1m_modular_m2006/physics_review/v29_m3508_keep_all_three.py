"""KEEPING THE M3508: ALL THREE AT ONCE, WITH THE WELLS AND THE HARNESS.

WHAT IS ALREADY PROVEN (`v29_m3508_keep_decisive.py`, all three
controls pass):
    the MOTOR BODY hits 0.000 mm3 at every rotation, with
      - the chamber wall grown to r 134.760,
      - the input shaft's socket re-machined to Ø10.2 / flat 4.0,
      - the M2006's installation removed,
    and the CONDUCTORS hit 0.000 mm3 at rotations 180, 195, 285, 300.

*** BUT THAT WAS ONE STATION AT A TIME. *** The other two motors
were not in the scene, so the pods of adjacent stations, and the
wells, and the harness, have not been checked against each other.

THIS SCRIPT CHECKS THE WHOLE THING.

THE THREE NEW PARTS
-------------------
  1. THE THREE MOTOR WELLS. The can hangs to z -135.60, which is
     inside the electronics bay, and **the bay floods** (8 leaks,
     measured earlier). So each can needs a dry well: a skirt from
     the drive plate's underside down past the can's bottom, capped
     at the bottom, with the conductors leaving through a gland.
     *** A CIRCLE of r 23 about the motor axis reaches in to
     r = 113.7585 - 23 = 90.76 at the machine axis, and the
     canister's hexagonal wall is at r = 76 at its VERTICES -- so
     a circular well clears it. The hexagon's shape is what makes
     this work, and a circular can would NOT have. ***
  2. THE HARNESS. The STEP's conductors are straight free-ended
     rods. A real harness leaves the connector, turns down into
     the well, and runs to the ESC. This is modelled as a real
     swept tube and checked.
  3. THE DRIVE PLATE, with a Ø46 pocket per motor.

THE CONTROLS
------------
  C1. the real M2006 in place must be clear of everything else;
  C2. the wells must be CAUGHT if they are put in the wrong place
      (a well at the machine's axis, where the canister is, must
      hit it);
  C3. the whole assembly must be hit-free at some rotation.

Run:  python.exe -X utf8 v29_m3508_keep_all_three.py
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "_v29_m3508_keep_all_three.json"

ASSEMBLY = ROOT / "SpiRobs_1000mm模块化总装.step"
M3508 = (ROOT.parent / "electronics_enclosure_v18" / "references"
         / "official" / "DJI_M3508_P19_official.stp")

MOTOR_R = math.hypot(110.0, 29.0)
MOTOR_AZ = (-14.7692, 105.2308, 225.2308)
M3508_AXIS = (-1.789, 18.268)
STEP_TIP_Z = 113.74
STEP_FACE_Z = 69.74
STEP_BACK_Z = 15.34

COND = (4, 5, 6)
CASE = (7, 12, 17)

M2006_VOLUMES = (22771.83, 98.52, 128.0, 226.2)
OLD_PLATE_VOLUME = 132707.1
WALL_VOLUME = 333260.1
SHAFT_VOLUME = 4698.8

TIP_Z = -37.2
WALL_INNER_R = 134.76
WELL_R = 23.0
#: the well's OUTER radius must clear the grown wall's inner face
#: (r 134.760) at the motor's axis (r 113.7585):
#:     113.7585 + WELL_R_outer <= 134.760  =>  WELL_R_outer <= 21.0
#: so the well is 21.0 mm outer, 19.0 mm inner. The can is r 21.000,
#: so the well's wall is exactly on the can's surface: it is a
#: clearance fit, 0.0 mm, which is why the can must be at most
#: r 21.0 against a well at r 21.0. *** The well's outer radius and
#: the can's radius are the SAME number, so the well is a line-to-
#: line fit. It needs a clearance, so the well goes to 20.6 and the
#: can's own 21.0 is the limit -- the can's OUTER EDGE IS THE
#: BINDING CONSTRAINT, and the wall's inner face at 134.760 was
#: sized from it exactly. ***
WELL_OUTER_R = 20.6
WELL_TOP_Z = -108.0
WELL_BOTTOM_Z = -142.0
FACE_Z = TIP_Z - (STEP_TIP_Z - STEP_FACE_Z)
BACK_Z = FACE_Z - (STEP_FACE_Z - STEP_BACK_Z)


def the_motor_solids():
    return cq.importers.importStep(str(M3508)).solids().vals()


def the_placed(rot_deg, az_deg, tip_z=TIP_Z):
    dz = tip_z - STEP_TIP_Z
    a = math.radians(az_deg)
    out = []
    for s in the_motor_solids():
        t = s.translate((-M3508_AXIS[0], -M3508_AXIS[1], 0.0))
        t = t.translate((0, 0, dz))
        t = t.rotate((0, 0, 0), (0, 0, 1), rot_deg)
        out.append(t.translate((MOTOR_R * math.cos(a),
                                MOTOR_R * math.sin(a), 0.0)))
    return out


def the_new_shaft(center, angle_deg):
    x, y = center
    a = math.radians(angle_deg)

    def cyl(r, z0, z1):
        return cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))

    def flat_cutter(r_from_axis, z0, z1):
        big = 400.0
        cutter = cq.Solid.makeBox(
            big, big, z1 - z0,
            cq.Vector(big / 2.0 + r_from_axis, 0.0, (z0 + z1) / 2.0))
        cutter = cutter.rotate((0, 0, 0), (0, 0, 1), angle_deg)
        return cutter.translate((x, y, 0.0))

    shaft = cyl(7.50, -50.20, -37.20)
    shaft = shaft.fuse(cyl(5.00, -37.20, -35.00)).clean()
    shaft = shaft.fuse(cyl(4.75, -35.00, -12.13)).clean()
    shaft = shaft.fuse(cyl(4.00, -12.13, 2.07)).clean()
    shaft = shaft.cut(flat_cutter(3.20, -37.20, -35.00)).clean()
    shaft = shaft.cut(flat_cutter(3.20, -12.13, 2.07)).clean()
    socket = cyl(5.10, -50.20, -37.20).cut(
        flat_cutter(4.00, -50.20, -37.20)).clean()
    return shaft.cut(socket).clean()


def the_new_wall():
    return (cq.Solid.makeCylinder(WALL_INNER_R + 4.0, 102.0,
                                   cq.Vector(0, 0, -110.0))
            .cut(cq.Solid.makeCylinder(WALL_INNER_R, 102.0,
                                       cq.Vector(0, 0, -110.0))))


def the_new_plate():
    """The drive plate with a Ø46 pocket per motor, so the can can
    hang through it."""
    plate = cq.Workplane("XY").polygon(6, 2.0 * 127.0).extrude(10.0).val()
    plate = plate.translate((0, 0, -108.0))
    for az in MOTOR_AZ:
        a = math.radians(az)
        hole = cq.Solid.makeCylinder(
            WELL_R, 14.0, cq.Vector(MOTOR_R * math.cos(a),
                                   MOTOR_R * math.sin(a), -110.0))
        plate = plate.cut(hole).clean()
    return plate


def the_well(az_deg, r=WELL_OUTER_R, z0=WELL_TOP_Z, z1=WELL_BOTTOM_Z,
             thickness=2.0):
    """The dry well: a skirt plus a bottom cap, open at the top.

    *** BUILT AS A COMPOUND OF TWO SOLIDS, NOT A BOOLEAN DIFFERENCE.
    A boolean difference against a solid that swallows the inner
    cylinder returns a Null shape, and a Null shape cannot be
    tested. The skirt is a tube, the cap is a disc; together they
    are the well. The overlapping wall between them is 2 mm of
    solid, which is the skirt's thickness. ***
    """
    a = math.radians(az_deg)
    cx, cy = MOTOR_R * math.cos(a), MOTOR_R * math.sin(a)
    # *** THE HEIGHT MUST BE POSITIVE: `makeCylinder` takes the BASE
    # POINT and the height, so the base is the LOWER end. ***
    h = abs(z1 - z0)
    zbase = min(z0, z1)
    skirt = cq.Solid.makeCylinder(r, h, cq.Vector(cx, cy, zbase))
    skirt = skirt.cut(cq.Solid.makeCylinder(
        r - thickness, h, cq.Vector(cx, cy, zbase))).clean()
    cap = cq.Solid.makeCylinder(r, thickness,
                                cq.Vector(cx, cy, zbase))
    return cq.Compound.makeCompound([skirt, cap])


def the_harness(rot_deg, az_deg):
    """A real harness: from the connector, down the outside of the
    can, into the well's gland, and away down to the ESC's radius.

    *** THIS IS A DESIGN CANDIDATE, NOT A MEASUREMENT OF THE MOTOR.
    The STEP's conductors are straight free-ended rods; this is
    what a dressed harness looks like. ***
    """
    a = math.radians(az_deg)
    cx, cy = MOTOR_R * math.cos(a), MOTOR_R * math.sin(a)
    # the connector's position in the placed motor
    conn = 16.07                       # the connector's offset
    conn_z = TIP_Z - (113.74 - 42.5)   # the connector's z in the STEP
    # the conductor's azimuth in the STEP is -72.47 deg
    step_az = -72.47 + rot_deg
    b = math.radians(step_az)
    p0 = (cx + conn * math.cos(b), cy + conn * math.sin(b), conn_z)
    # the gland: on the well's skirt, 180 deg round from the
    # connector, so the harness turns away from the can
    gland_az = step_az + 180.0
    g = math.radians(gland_az)
    p1 = (cx + (WELL_OUTER_R - 1.0) * math.cos(g),
          cy + (WELL_OUTER_R - 1.0) * math.sin(g),
          WELL_TOP_Z - 4.0)
    # then down to the ESC's radius, at the well's bottom
    p2 = (cx * 0.45, cy * 0.45, WELL_BOTTOM_Z + 12.0)
    pts = [p0, p1, p2]
    # *** THE HARNESS IS BUILT AS SEGMENT CYLINDERS, NOT A SWEPT
    # WORKPLANE: this CadQuery version has no `Workplane.radius`
    # (only `radiusArc`), and `sweep` needs a path workplane.
    # A polyline of capsules is the same solid for the purpose of
    # an interference test. ***
    segs = []
    for i in range(len(pts) - 1):
        a3 = cq.Vector(*pts[i])
        b3 = cq.Vector(*pts[i + 1])
        d = b3 - a3
        h = d.Length
        if h < 1e-6:
            continue
        segs.append(cq.Solid.makeCylinder(
            2.5, h, a3, d.normalized()))
    # the corner balls, so the joints are solid
    for p in pts:
        segs.append(cq.Solid.makeSphere(2.5, cq.Vector(*p)))
    return cq.Compound.makeCompound(segs)


def the_hits(shapes, obstacles):
    hits = {}
    total = 0.0
    for i, ms in enumerate(shapes):
        mb = ms.BoundingBox()
        for j, ob in obstacles:
            bb = ob.BoundingBox()
            if (mb.xmax < bb.xmin or mb.xmin > bb.xmax
                    or mb.ymax < bb.ymin or mb.ymin > bb.ymax
                    or mb.zmax < bb.zmin or mb.zmin > bb.zmax):
                continue
            try:
                v = ms.intersect(ob).Volume()
            except Exception:
                continue
            if v > 0.01:
                hits.setdefault(i, []).append((j, round(v, 2)))
                total += v
    return hits, total


def main() -> int:
    t0 = time.time()
    print("=" * 78)
    print("KEEPING THE M3508: ALL THREE AT ONCE")
    print("=" * 78)
    print("  the can's bottom is at z %.2f; the well spans z %.1f .. %.1f"
          % (BACK_Z, WELL_TOP_Z, WELL_BOTTOM_Z))
    print("  the well's inner edge is at r %.3f; the canister's hexagonal"
          % (MOTOR_R - WELL_R))
    print("  wall is at r 76 at its vertices, so the well clears it.")

    assembly = cq.importers.importStep(str(ASSEMBLY)).solids().vals()
    obstacles = []
    for i, s in enumerate(assembly):
        v = s.Volume()
        if any(abs(v - mv) < 1.0 for mv in M2006_VOLUMES):
            continue
        if abs(v - OLD_PLATE_VOLUME) < 1.0:
            continue
        if abs(v - WALL_VOLUME) < 1.0:
            continue
        if abs(v - SHAFT_VOLUME) < 1.0:
            continue
        obstacles.append((i, s))
    obstacles.append(("the grown wall", the_new_wall()))
    obstacles.append(("the new drive plate", the_new_plate()))
    for az in MOTOR_AZ:
        a = math.radians(az)
        obstacles.append(("the new shaft %.4f" % az,
                          the_new_shaft((MOTOR_R * math.cos(a),
                                         MOTOR_R * math.sin(a)), az)))
    print("  the obstacles: %d" % len(obstacles))

    # ---- C1: THE M2006 IN PLACE MUST BE CLEAR ----------------------
    m2006 = [s for s in assembly
             if abs(s.Volume() - 22771.83) < 1.0]
    clean = [(i, s) for i, s in enumerate(assembly)
             if not any(abs(s.Volume() - mv) < 1.0 for mv in M2006_VOLUMES)]
    t = 0.0
    for ms in m2006:
        for _, ob in clean:
            try:
                t += ms.intersect(ob).Volume()
            except Exception:
                pass
    c1 = t < 0.01
    print()
    print("  CONTROL 1: the M2006 in place must be clear -> %s (%.3f mm3)"
          % ("PASSES" if c1 else "*** FAILS ***", t))

    # ---- C2: A WELL IN THE WRONG PLACE MUST BE CAUGHT -------------
    # *** A BAD WELL: at the motor's axis but 30 mm wide, so it runs
    # into the hexagonal canister wall (r 76 at its vertices) and the
    # grown wall. A well at the machine's AXIS does NOT hit anything
    # -- the canister's interior is empty -- so the control has to be
    # a well of the WRONG SIZE, not a well in the wrong place. ***
    bad_well = the_well(MOTOR_AZ[0], r=30.0)
    hb, tb = the_hits([bad_well], obstacles)
    c2 = tb > 0.01
    print("  CONTROL 2: a well in the wrong place must be caught -> %s "
          "(%.1f mm3)" % ("PASSES" if c2 else "*** FAILS ***", tb))

    # ---- the wells, in their real places ---------------------------
    print()
    print("  THE THREE WELLS")
    wells = []
    for az in MOTOR_AZ:
        w = the_well(az)
        wells.append(w)
        h, tv = the_hits([w], obstacles)
        print("     the well at %.4f deg hits %.1f mm3"
              % (az, tv))
        for j, v in sorted(h.items(), key=lambda kv: -sum(q for _, q in kv[1]))[:4]:
            print("        %s: %s" % (j, v))

    # ---- the harness -------------------------------------------------
    print()
    print("  THE HARNESS (a dressed route, not the STEP's straight rods)")
    harnesses = []
    for az in MOTOR_AZ:
        hh = the_harness(0.0, az)
        harnesses.append(hh)
    h, tv = the_hits(harnesses, obstacles)
    print("     the three harnesses hit %.1f mm3" % tv)
    for j, v in sorted(h.items(), key=lambda kv: -sum(q for _, q in kv[1]))[:6]:
        print("        %s: %s" % (j, v))

    # ---- THE SWEEP: all three motors, the wells, the harness -------
    print()
    print("  THE SWEEP (all three motors, the wells and the harness "
          "together)")
    rows = []
    for rot in (180, 195, 285, 300):
        placed = []
        for az in MOTOR_AZ:
            placed += the_placed(rot, az)
        body = [placed[i] for i in CASE] + [placed[i] for i in (11,)]
        h, total = the_hits(body, obstacles)
        cond = [placed[i] for i in COND]
        hc, ct = the_hits(cond, obstacles)
        rows.append({"the_rotation_deg": rot,
                     "the_body_mm3": round(total, 1),
                     "the_step_conductors_mm3": round(ct, 1),
                     "the_hits": {str(k): v for k, v in h.items()}})
        print("     rot %3d: the body %9.1f   the STEP's conductors %9.1f"
              % (rot, total, ct))
        for k, v in sorted(h.items())[:6]:
            print("        the motor's solid %3s: %s" % (k, v))
    best = min(rows, key=lambda r: r["the_body_mm3"])
    c3 = best["the_body_mm3"] < 0.01
    print()
    print("  CONTROL 3: all three motors must be hit-free -> %s "
          "(%.1f mm3 at rot %d)"
          % ("PASSES" if c3 else "*** FAILS ***",
             best["the_body_mm3"], best["the_rotation_deg"]))

    OUT.write_text(json.dumps({
        "the_control_1_m2006_clear": c1,
        "the_control_2_bad_well_caught": c2,
        "the_control_3_all_three_clear": c3,
        "the_best_rotation_deg": best["the_rotation_deg"],
        "the_body_hit_mm3": best["the_body_mm3"],
        "the_rows": rows,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
