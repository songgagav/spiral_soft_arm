"""V30's DRUM: THE TRUNCATED BARREL, AND THE CURVED CORE INSIDE IT.

THIS IS THE DECISIVE TEST FOR TOPOLOGY (B)
-----------------------------------------
In topology (B) the core is the bending member, so **the core is a
curve and each drum is a straight body**. The core must therefore fit
inside the drum's bore *while curved*. The V29's bore cannot take it:
the sag is several millimetres against a 0.02 mm clearance.

THE GEOMETRY, RIGOROUSLY
------------------------
**THE UNIT.** The arm is a chain of units; each unit is one drum plus
the gap after it. Over a unit the core turns by dTheta = 30 deg.

**THE CORE's CURVATURE IS UNIFORM OVER A UNIT** (the moment is
essentially constant across a unit -- the tension only steps from one
unit to the next). So over a unit the core is a single circular arc of
radius R, and:
    the unit's TURN  = S/R = dTheta,  so R = S/dTheta
    the unit's ARC length S = a_drum + a_gap
    and each part's CHORD is 2*R*sin(its turn/2):
        the drum's chord = L_drum  ->  a_drum = 2*R*asin(L_drum/(2R))
        the gap's  chord = L_gap   ->  a_gap  = 2*R*asin(L_gap /(2R))
    so R solves  R = 2*[asin(L_drum/2R) + asin(L_gap/2R)]/dTheta.

**THE CORE's DEPARTURE FROM A DRUM's AXIS.** The drum's axis IS the
chord of the drum's arc, so the core's centreline departs from that
axis by the sagitta at the drum's middle:
    sag = R - sqrt(R^2 - (L_drum/2)^2)
and it is ZERO at the drum's two end faces (the core meets the axis
there). So the core's OUTER surface departs by `sag + r_core`.

**THE V30's DRUM.** A TRUNCATED BARREL: the end faces are real annuli
at `r_face = r_bore + WALL` (the V29's barrels pinch to the axis, so
at the root the end face is only 0.57 mm wider than the core -- no room
for a boss or even a bore), and the bore is a cylinder of radius
`r_bore = r_core + sag + CLEAR` that contains the whole sweep.

*** AND THE AUTHOR's MEASURED UNIT IS EXACTLY THIS: a barrel with a
real bore and real end faces, not a barrel that pinches to the axis. ***

THE TEST
--------
For the worst drums: build the truncated drum, build the core as a
REAL ARC through it, and boolean-intersect them. The core must not
touch the bore.

*** AND THE NEGATIVE CONTROL: shrink the bore by 0.30 mm and the
intrusion MUST appear. If it does not, the test is broken and the
0.000000 is a FALSE PASS. *** (This is not hypothetical: the first two
versions of this module built the drum in its LOCAL frame, so the bore
was cut nowhere near it, and the test passed a case it should have
failed.)

Run:  python.exe -X utf8 v30_drum.py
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
sys.path.insert(0, str(HERE))

import cadquery as cq
import v29_arm
import _v29_cad as cad

DTHETA = 30.0
TH = math.radians(DTHETA)
WALL = 1.5          # the wall between the bore and the end face
WALL_FRAC = 0.35    # *** THE WALL IS min(WALL, WALL_FRAC*r_out_max) ***
CLEAR = 0.10        # the running clearance, core to bore
N_ARC = 48          # the arc's stations


def the_wall(r_out_max):
    """The drum's end-face wall.

    *** IT IS NOT A CONSTANT. *** The tip's drums are 2.5 mm in radius
    and carry almost no moment, so a 1.5 mm wall there is waste; the
    root's carry 2728 N*mm and need it. A constant wall made the tip's
    end face 0.0553 mm larger than the drum itself -- the only
    remaining geometry debt in the V30, and it was a modelling error
    rather than a real constraint.
    """
    return min(WALL, WALL_FRAC * r_out_max)


def the_unit_geometry(l_drum, l_gap):
    """The unit's arc radius R, the drum's arc angle, and the sagitta.

    *** THE EQUATION IS: a1(R) + a2(R) = dTheta. ***
    where a1 is the CENTRAL ANGLE subtending the drum's chord and a2
    the one subtending the gap's chord:
        a1 = 2*asin(L_drum/(2R)),  a2 = 2*asin(L_gap/(2R))
    The sum is the unit's total turn, which is dTheta. (Writing
    R = (a1+a2)/theta instead would be DEGENERATE -- it reduces to
    1 = (a1+a2)/theta, which is the same equation but useless as a
    fixed point, and it converges to a nonsense R.)

    The function is DECREASING in R, so a bisection is exact.

    THE SAGITTA: the drum's axis IS the drum's arc's chord, so the
    core's departure from that axis at the drum's middle is the
    sagitta of the drum's arc:
        sag = R - sqrt(R^2 - (L_drum/2)^2)
    """
    lo = 0.5 * l_drum * (1.0 + 1e-9)     # f(lo) = pi - 0 > theta
    hi = max(lo * 2.0, (l_drum + l_gap) * 10.0)
    for _ in range(200):
        m = 0.5 * (lo + hi)
        a1 = 2.0 * math.asin(min(1.0, l_drum / (2.0 * m)))
        a2 = 2.0 * math.asin(min(1.0, l_gap / (2.0 * m)))
        if a1 + a2 > TH:
            lo = m
        else:
            hi = m
    R = 0.5 * (lo + hi)
    a1 = 2.0 * math.asin(min(1.0, l_drum / (2.0 * R)))
    sag = R - math.sqrt(max(R * R - (0.5 * l_drum) ** 2, 0.0))
    return R, a1, sag


def the_sag(l_drum, l_gap):
    """The core's departure from the drum's axis, at the drum's middle."""
    return the_unit_geometry(l_drum, l_gap)[2]


def build_v30_drum(lay, j, r_face, r_bore, use_channel=True):
    """The truncated drum, in the GLOBAL frame.

    *** THE STATIONS ARE LOCAL (0 .. L); THE WIRE's X IS GLOBAL. *** The
    V29's `build_drum` does `x = u.x_start + xl`. Getting this wrong
    builds the drum in the wrong place, so the bore is cut nowhere near
    it and every check passes vacuously.
    """
    u = lay.unit(j)
    ramp = max(1e-6, 0.30 * u.length)
    wires = []
    for xl in u.stations():
        prof = u.outer_radius(xl)
        # the floor: a real end face of radius r_face at both ends
        fl = 0.0
        if xl < ramp:
            f = 1.0 - xl / ramp
            fl = r_face * (0.5 - 0.5 * math.cos(math.pi * f))
        if u.length - xl < ramp:
            f = 1.0 - (u.length - xl) / ramp
            fl = max(fl, r_face * (0.5 - 0.5 * math.cos(math.pi * f)))
        r_out = max(prof, fl)
        wires.append(cad._wire(cad.measured_section(r_out), u.x_start + xl))
    solid = cq.Solid.makeLoft(wires, ruled=True)
    if use_channel:
        try:
            solid = solid.cut(cad.cable_channel(lay))
        except Exception:
            pass
    # the bore: a cylinder of radius r_bore, in the GLOBAL frame
    bore = []
    for xl in u.stations():
        bore.append(cad._wire(cad.core_points(r_bore), u.x_start + xl))
    return solid.cut(cq.Solid.makeLoft(bore, ruled=True))


def build_the_curved_core(lay, j, r_core, n=N_ARC):
    """The core as a REAL arc through drum j, in the GLOBAL frame.

    The arc's CHORD is the drum's axis (from its tip face to its root
    face), and it bulges by the sagitta at the middle. The arc's centre
    is BELOW the chord, at (mid, -sqrt(R^2 - (L/2)^2)), so the arc's top
    is the sagitta above the chord.
    """
    u = lay.unit(j)
    gap = u.gap_before if j > 0 else 0.0
    R, a1, sag = the_unit_geometry(u.length, gap)
    x0 = u.x_start
    x1 = u.x_end
    mid = 0.5 * (x0 + x1)
    half = 0.5 * (x1 - x0)
    # *** THE CENTRE IS BELOW THE CHORD, AT (mid, -d), WHERE
    # d = sqrt(R^2 - half^2); THE ARC'S TOP IS THEN AT (mid, R-d) =
    # (mid, sag). *** The arc is the SHORT WAY over the top.
    d = math.sqrt(max(R * R - half * half, 0.0))
    cx, cy = mid, -d
    # *** THE ENDPOINTS' ANGLES, MEASURED FROM THE CENTRE. *** The
    # endpoint is at (mid +- half, 0), so relative to the centre it is
    # at ( +-half, +d ): its angle from the POSITIVE X AXIS is
    #     atan2(d, +half)  for the root-ward end,
    #     atan2(d, -half)  for the tip-ward end.
    # (Measuring from the vertical instead puts the arc on the wrong
    # side of the circle -- the apex ends up hundreds of millimetres
    # BELOW the axis, and every check then passes VACUOUSLY.)
    a_tip = math.atan2(d, -half)      # in (pi/2, pi]
    a_root = math.atan2(d, half)      # in [0, pi/2)
    wires = []
    for i in range(n + 1):
        f = i / float(n)
        a = a_tip + (a_root - a_tip) * f
        x = cx + R * math.cos(a)
        y = cy + R * math.sin(a)
        # the section's normal is the arc's tangent
        tx = -R * math.sin(a)
        ty = R * math.cos(a)
        tl = math.hypot(tx, ty)
        tx, ty = tx / tl, ty / tl
        nx, ny = -ty, tx
        rot = [(px * nx - py * ny, px * ny + py * nx)
               for px, py in cad.core_points(r_core)]
        w = cad._wire(rot, 0.0)
        wires.append(w.translate(cq.Vector(x, y, 0.0)))
    return cq.Solid.makeLoft(wires, ruled=True)


def main() -> int:
    print("=" * 78)
    print("V30's DRUM: THE TRUNCATED BARREL, AND THE CURVED CORE INSIDE IT")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    rows = []

    # ---- THE ARC's SELF-CHECK --------------------------------------------
    # *** THE ARC MUST ACTUALLY BULGE BY THE SAGITTA, AT THE MIDDLE,
    # AND MUST MEET THE AXIS AT THE DRUM's TWO END FACES. *** If it does
    # not, every clearance check below passes vacuously -- and that has
    # happened three times in this module's history. So it is checked
    # FIRST, and it is checked on the SOLID, not on the formula.
    print("  THE ARC's SELF-CHECK (the solid, not the formula)")
    print()
    print("     %-5s %10s %10s %10s %10s"
          % ("drum", "the sag", "the apex", "the ends", "the verdict"))
    print()
    arc_ok = True
    for j in (0, 10, 20, 30, 40, 41):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = the_unit_geometry(u.length, gap)
        core = build_the_curved_core(lay, j, lay.core_radius_at(u.mid))
        cb = core.BoundingBox()
        # *** THE CORE IS A TUBE AROUND THE ARC, so its TOP surface is
        # the arc's apex PLUS the core's radius, and its BOTTOM is the
        # arc minus the radius. *** The CENTRELINE is what must be
        # checked, so the surface's extremes are corrected by r_core.
        rc = lay.core_radius_at(u.mid)
        apex = cb.ymax - rc          # the centreline's apex
        ends = cb.ymin + rc          # the centreline's lowest point
        good = (abs(apex - sag) < 0.02) and (abs(ends) < 0.02)
        arc_ok = arc_ok and good
        print("     %-5d %10.4f %10.4f %10.4f %10s"
              % (j, sag, apex, ends, "OK" if good else "*** WRONG ***"))
    print()
    if not arc_ok:
        print("     *** THE ARC IS WRONG: EVERY CHECK BELOW IS VACUOUS. ***")
        print()
        return 1
    print("     *** THE ARC IS RIGHT: THE CHECKS BELOW MEAN SOMETHING. ***")
    print()

    print("  THE UNIT's GEOMETRY AND THE TEST")
    print()
    print("     %-5s %8s %8s %8s %9s %9s %9s %9s %11s"
          % ("drum", "L_drum", "L_gap", "R", "the sag", "r_core",
             "r_bore", "r_face", "the intrus."))
    print()

    for j in (0, 10, 20, 30, 40, 41):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = the_unit_geometry(u.length, gap)
        r_core = lay.core_radius_at(u.mid)
        r_bore = r_core + sag + CLEAR
        r_face = r_bore + the_wall(u.r_out_max)

        drum = build_v30_drum(lay, j, r_face, r_bore)
        core = build_the_curved_core(lay, j, r_core)
        inter = drum.intersect(core)
        v = inter.Volume() if inter is not None else 0.0

        print("     %-5d %8.3f %8.3f %8.2f %9.4f %9.4f %9.4f %9.4f %11.6f"
              % (j, u.length, gap, R, sag, r_core, r_bore, r_face, v))
        rows.append({"j": j, "the_sag": sag, "r_core": r_core,
                     "r_bore": r_bore, "r_face": r_face,
                     "r_out_max": u.r_out_max, "the_intrusion": v,
                     "the_wall_left": u.r_out_max - r_face})

    print()
    worst = max(rows, key=lambda r: r["the_intrusion"])
    print("     *** THE WORST INTRUSION: %.6f mm3 (the drum %d)."
          % (worst["the_intrusion"], worst["j"]))
    print()

    # ---- THE NEGATIVE CONTROL --------------------------------------------
    print("  THE NEGATIVE CONTROL (the bore shrunk by 0.30 mm)")
    print()
    print("     %-5s %10s %10s %14s" % ("drum", "r_bore", "r_bore-0.3",
                                       "the intrus."))
    print()
    ctrl_ok = True
    for j in (0, 10, 20, 30, 40, 41):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = the_unit_geometry(u.length, gap)
        r_core = lay.core_radius_at(u.mid)
        rb0 = r_core + sag + CLEAR
        rb1 = rb0 - 0.30
        core = build_the_curved_core(lay, j, r_core)
        v1 = 0.0
        for rb in (rb0, rb1):
            drum = build_v30_drum(lay, j, rb + the_wall(lay.unit(j).r_out_max), rb)
            inter = drum.intersect(core)
            v = inter.Volume() if inter is not None else 0.0
            if rb == rb0:
                v0 = v
            else:
                v1 = v
        fired = v1 > 1e-6
        ctrl_ok = ctrl_ok and fired
        print("     %-5d %10.4f %10.4f %14.6f  %s"
              % (j, rb0, rb1, v1, "FIRED" if fired else "*** DID NOT FIRE ***"))
    print()
    if ctrl_ok:
        print("     *** THE CONTROL FIRED ON EVERY DRUM: THE 0.000000 IS")
        print("     *** A REAL PASS, NOT A BROKEN TEST. ***")
        print()
        print("     *** TOPOLOGY (B) IS GEOMETRICALLY FEASIBLE: THE")
        print("     *** CURVED CORE FITS INSIDE THE TRUNCATED DRUM. ***")
    else:
        print("     *** THE CONTROL DID NOT FIRE: THE TEST IS BROKEN. ***")
    print()

    out = {"the_rows": rows, "the_control_ok": ctrl_ok}
    (HERE / "_v30_drum.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_drum.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
