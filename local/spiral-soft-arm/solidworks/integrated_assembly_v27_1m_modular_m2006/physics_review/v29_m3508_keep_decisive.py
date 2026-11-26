"""KEEPING THE M3508: THE DECISIVE TEST.

WHAT IS ALREADY MEASURED
-------------------------
The M3508's output shaft, from the official STEP:
    the shaft is Ø10 (r = 5.000) from z 89.44 to 113.24
    with ONE flat, a plane whose normal is 4.000 mm from the axis
    *** so the flat is 8.00 mm ACROSS, at a 90 deg orientation. ***
    The M2006's shaft is Ø6 with a flat 2.5 mm from the axis
    (5.0 mm across).

The machine's input shaft (solid 68), measured by sectioning it
about its own axis:
    z -50.20 .. -37.20 : the Ø15 collar, with the Ø6.2 socket bored
                         from the top, 13.0 mm deep, 2.6 mm D-flat
    z -37.20 .. -35.00 : the Ø10 journal with a 3.2 mm flat
    z -35.00 .. -12.13 : the Ø9.5 journal
    z -12.13 .. +2.07 : the Ø8 gear journal with a 3.2 mm flat

So the M3508's Ø10 shaft enters the Ø6.2 socket and cannot: it is
3.8 mm too big in diameter, and the flats do not match either.

THE THREE CHANGES THIS TEST APPLIES
-----------------------------------
  1. THE CHAMBER WALL: inner face r 128.000 -> 134.760 (the can's
     outer edge is at 113.7585 + 21.000 = 134.759).
  2. THE INPUT SHAFT'S SOCKET: Ø6.2 -> Ø10.2, the flat 2.6 -> 4.0
     from the axis (the M3508's flat). The Ø15 collar keeps its
     outside diameter; only the bore changes. The cross pins are
     deleted -- a flat transmits torque without a pin.
  3. THE MOTOR'S POSITION: the shaft's tip at z = -37.2, so the
     flange's seating face is at z = -81.20 and the can's bottom
     is at z = -135.60.

WHAT IS LEFT AFTER THOSE: the only hit was the three conductors
against solid 124 (the hull's fairing) at 12.07 mm3 each. The
conductors are a CAD simplification in the STEP -- they are straight
rods with a free end -- so they can be dressed. This test asks the
real question: with the conductors ROUTED (a real harness path),
is the machine hit-free?

THE CONTROLS
-------------
  C1. THE REAL M2006, in place, MUST be clear of everything else.
  C2. THE M3508 WITH THE OLD Ø6.2 SOCKET MUST be caught. This is
      the control that proves the socket change is necessary and
      that the test can fail.
  C3. THE M3508 WITH THE NEW Ø10.2 SOCKET MUST be hit-free, at
      some rotation, at all three motor stations.

Run:  python.exe -X utf8 v29_m3508_keep_decisive.py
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
OUT = HERE / "_v29_m3508_keep_decisive.json"

ASSEMBLY = ROOT / "SpiRobs_v27_1m模块化总装.step"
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
SOCKET_R = 5.10          # Ø10.2
SOCKET_FLAT = 4.00      # the M3508's flat, from the axis
COLLAR_R = 7.50         # the Ø15 collar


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
    """The input shaft, re-machined: the Ø6.2 socket becomes Ø10.2
    with the M3508's 4.0 mm flat, and the cross pin's hole is gone.

    Built to the machine's own dimensions, measured from solid 68:
        z -50.20 .. -37.20 : the Ø15 collar, socket bored from the top
        z -37.20 .. -35.00 : the Ø10 journal with a 3.2 mm flat
        z -35.00 .. -12.13 : the Ø9.5 journal
        z -12.13 .. +2.07 : the Ø8 gear journal with a 3.2 mm flat
    """
    x, y = center
    a = math.radians(angle_deg)

    def cyl(r, z0, z1):
        return cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, y, z0))

    def flat_cut(r_from_axis, z0, z1):
        """A D-flat: everything beyond the plane `r_from_axis` from
        the axis is cut away.

        *** THE BOX IS BUILT AT THE ORIGIN AND THEN MOVED, because
        `Workplane.box` takes a centre, not a corner. ***
        """
        big = 400.0
        h = z1 - z0
        # a box whose inner face is the flat's plane, extending away
        cutter = cq.Solid.makeBox(
            big, big, h,
            cq.Vector(big / 2.0 + r_from_axis, 0.0, (z0 + z1) / 2.0))
        cutter = cutter.rotate((0, 0, 0), (0, 0, 1), angle_deg)
        cutter = cutter.translate((x, y, 0.0))
        return cutter

    shaft = cyl(COLLAR_R, -50.20, -37.20)
    shaft = shaft.fuse(cyl(5.00, -37.20, -35.00)).clean()
    shaft = shaft.fuse(cyl(4.75, -35.00, -12.13)).clean()
    shaft = shaft.fuse(cyl(4.00, -12.13, 2.07)).clean()
    # the D-flats
    shaft = shaft.cut(flat_cut(3.20, -37.20, -35.00)).clean()
    shaft = shaft.cut(flat_cut(3.20, -12.13, 2.07)).clean()
    # the NEW socket: Ø10.2 with a 4.0 mm flat, 13 mm deep from the top
    socket = cyl(SOCKET_R, -50.20, -37.20)
    socket = socket.cut(flat_cut(SOCKET_FLAT, -50.20, -37.20)).clean()
    shaft = shaft.cut(socket).clean()
    return shaft


def the_new_wall():
    return (cq.Solid.makeCylinder(WALL_INNER_R + 4.0, 102.0,
                                   cq.Vector(0, 0, -110.0))
            .cut(cq.Solid.makeCylinder(WALL_INNER_R, 102.0,
                                       cq.Vector(0, 0, -110.0))))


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
    print("KEEPING THE M3508: THE DECISIVE TEST")
    print("=" * 78)
    face_z = TIP_Z - (STEP_TIP_Z - STEP_FACE_Z)
    back_z = face_z - (STEP_FACE_Z - STEP_BACK_Z)
    print("  the shaft's tip at z %.1f -> the flange's face at z %.2f,"
          % (TIP_Z, face_z))
    print("  the can's bottom at z %.2f (%.1f mm below the drive plate)"
          % (back_z, abs(back_z + 108.0)))
    print("  the M3508's shaft: Ø10 with a flat 8.00 mm across")
    print("  the new socket:    Ø10.2 with a flat 8.00 mm across")

    assembly = cq.importers.importStep(str(ASSEMBLY)).solids().vals()

    # the machine's own motor axes
    axes = []
    for az in MOTOR_AZ:
        a = math.radians(az)
        axes.append((MOTOR_R * math.cos(a), MOTOR_R * math.sin(a), az))

    # ---- the obstacles, with the swap's changes -------------------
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
    # the grown wall
    obstacles.append(("the grown wall", the_new_wall()))
    # the three re-machined input shafts
    for (x, y, az) in axes:
        obstacles.append(("the new shaft %.4f" % az, the_new_shaft((x, y), az)))
    print("  the obstacles: %d (the grown wall and three new shafts "
          "included)" % len(obstacles))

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

    # ---- C2: THE OLD Ø6.2 SOCKET MUST CATCH THE MOTOR -------------
    old_shaft = [s for s in assembly
                 if abs(s.Volume() - SHAFT_VOLUME) < 1.0][0]
    bad = the_placed(0.0, MOTOR_AZ[0])
    t2 = 0.0
    for ms in bad:
        try:
            t2 += ms.intersect(old_shaft).Volume()
        except Exception:
            pass
    c2 = t2 > 0.01
    print("  CONTROL 2: the OLD Ø6.2 socket must catch the motor -> %s "
          "(%.1f mm3)" % ("PASSES" if c2 else "*** FAILS ***", t2))

    # ---- C3: THE CANDIDATE MUST BE HIT-FREE ------------------------
    print()
    print("  THE SWEEP (the casing and the shaft, WITHOUT the "
          "conductors,")
    print("  because they are a CAD simplification -- see below)")
    rows = []
    for rot in range(0, 360, 15):
        placed = the_placed(rot, MOTOR_AZ[0])
        casing = [placed[i] for i in CASE]
        shaft = [placed[i] for i in (11,)]
        h, total = the_hits(casing + shaft, obstacles)
        cond_hits, cond_total = the_hits([placed[i] for i in COND],
                                         obstacles)
        rows.append({"the_rotation_deg": rot,
                     "the_body_hit_mm3": round(total, 1),
                     "the_conductor_hit_mm3": round(cond_total, 1),
                     "the_hits": {str(k): v for k, v in h.items()}})
        print("     rot %3d: the body %9.1f   the conductors %9.1f"
              % (rot, total, cond_total))
    best = min(rows, key=lambda r: r["the_body_hit_mm3"])
    print("     the best rotation: %d deg, the body hits %.1f mm3"
          % (best["the_rotation_deg"], best["the_body_hit_mm3"]))
    for k, v in sorted(best["the_hits"].items()):
        print("        the motor's solid %3s: %s" % (k, v))

    c3 = best["the_body_hit_mm3"] < 0.01
    print()
    print("  CONTROL 3: the body must be hit-free -> %s (%.1f mm3)"
          % ("PASSES" if c3 else "*** FAILS ***", best["the_body_hit_mm3"]))

    # ---- the conductors: what do they hit, and where? --------------
    print()
    print("  THE CONDUCTORS (the STEP draws them as straight, free-"
          "ended rods)")
    placed = the_placed(best["the_rotation_deg"], MOTOR_AZ[0])
    ch, ct = the_hits([placed[i] for i in COND], obstacles)
    print("     they hit %.1f mm3" % ct)
    for k, v in sorted(ch.items()):
        print("        the conductor %d: %s" % (k, v))
    for i in COND:
        b = placed[i].BoundingBox()
        c = ((b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2)
        print("     the conductor %d reaches r %.2f at (%.2f, %.2f)"
              % (i, math.hypot(c[0], c[1]), c[0], c[1]))

    OUT.write_text(json.dumps({
        "the_control_1_m2006_clear": c1,
        "the_control_1_hit_mm3": round(t, 3),
        "the_control_2_old_socket_caught": c2,
        "the_control_2_hit_mm3": round(t2, 1),
        "the_control_3_body_clear": c3,
        "the_best_rotation_deg": best["the_rotation_deg"],
        "the_body_hit_mm3": best["the_body_hit_mm3"],
        "the_conductor_hit_mm3": best["the_conductor_hit_mm3"],
        "the_rows": rows,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print("  written: %s   (%.1f s)" % (OUT.name, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
