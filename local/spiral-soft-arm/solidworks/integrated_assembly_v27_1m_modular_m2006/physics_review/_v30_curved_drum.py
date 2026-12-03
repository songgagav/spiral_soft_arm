"""THE CURVED DRUM -- THE DRUM AS AN ARC, CONCENTRIC WITH THE CORE's ARC.

*** (2026-12-03) *** THE V30's DRUM IS A **STRAIGHT BARREL**, AND THAT
*** IS WHY THE CABLE's CHANNEL FALLS OUT OF THE ARM. *** *** SEE
*** [[the-v30-drum-must-be-curved-and-the-authors-units-are]] ***

*** THE MEASURED DEFECT. *** The cable's channel is at `r_c` from the
*** **core's centreline** -- because `r_c` IS the moment arm, and every
*** core radius and every stress in the design is sized from it. *** In a
*** straight drum the core's centreline is **OFF AXIS BY THE SAG**,
*** `R·(1 − cos a1)`, which is **4.2854 mm at the tip and 27.2272 mm at
*** the root**, against a hole's radius of **0.5094 and 1.4185 mm**. ***

*** SO THE STRAIGHT DRUM PUTS THE CHANNEL **OUTSIDE THE SECTION** AT 29
*** OF 30 DRUMS *** -- the cable is not held by the drum at all, it falls
*** out. *** AND THE BORE COLLIDES WITH THE CHANNEL AT 29 OF 30. ***

*** THIS MODULE BUILDS THE DRUM THE WAY THE AUTHOR'S OWN CODE BUILDS
*** IT. *** `design-tool/DesignTool.py::_build_polar_units` builds each
*** unit as a quadrilateral in **(theta, r)** coordinates spanning
*** `[t0, t1]` with `t1 - t0 = dtheta` -- *** so the author's unit IS A
*** POLAR SECTOR SPANNING THE WHOLE TURN. *** *** THE V29 AND THE V30
*** FLATTENED IT INTO A STRAIGHT BARREL, *** AND THAT FLATTENING IS WHAT
*** CREATED THE SAG. ***

*** THE GEOMETRY, IN THE DRUM's OWN FRAME. ***
***
***   * THE ARC's CENTRE IS AT LOCAL `(0, +R)`. *** The spine turns
***     towards +Y (the left), so the arc's centre is to the LEFT of the
***     tangent, and the local +Y is the spine's left. *** So the core's
***     centreline is the arc, and the drum's BORE IS CONCENTRIC WITH IT.
***   * THE CORE's CENTRELINE AT THE ARC's PARAMETER `t`: ***
***         P(t) = (R·sin(t), R·(1 − cos(t)))
***     which starts ON the axis at `t = 0` (the bond's end), advances
***     axially by `R·sin(t)` (the axial relation, which is what makes
***     the drum's length the right length), and its departure from the
***     axis is `R·(1 − cos(t))`.
***   * SO THE CORE IS ON THE ARC, *** AND THE **SAG IS ZERO**: *** the
***     departure is measured FROM THE ARC, not from the drum's axis.
***     The bore is `r_core + CLEAR`, not `r_core + sag + CLEAR`.
***
*** AND THE CHANNEL IS THE SAME ARC, OFFSET INWARD BY `r_c·cos(a)`:
***     C(t) = P(t) − r_c·cos(a)·(the radial at t)
*** so the three channels are at `R − r_c`, `R + r_c/2` and `R + r_c/2`
*** from the arc's centre -- *** WHICH IS EXACTLY WHAT
*** `v30_cable_path.the_cable_path` MEASURES. *** So the CAD and the
*** check share ONE law.

*** *** AND THE CORE's STRESS LAW IS UNCHANGED. *** It depends on `R` and
*** `L_free`, not on the drum's shape, so the design point's four
*** constraints still hold. *** THE CHANGE IS PURELY THAT THE PRINTED
*** PART FINALLY MATCHES THE LAW.
"""

import sys
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq
import _v29_cad as cad
import v29_arm
import v30_drum as vd


def the_arc_frame(R, a1):
    """The arc's geometry, in the drum's own frame.

    *** THE ARC's CENTRE IS AT LOCAL `(0, +R)`. *** So the arc's start
    (at the bond's end, `t = 0`) is at the local origin, and the core
    advances towards +X and departs towards +Y as `t` grows.

    *** AND `a1` IS THE ARC's TOTAL TURN OVER THE DRUM. *** With the
    drum's length being the **axial** separation of its faces, the
    axial advance over the drum is `R·sin(a1)`, which is exactly the
    drum's length (minus the bond). *** So the arc's turn over the drum
    is `a1`, and `a1` IS THE DRUM's OWN ANGLE.

    *** AND THE WHOLE TURN `dtheta` IS SPLIT: *** `a1` over the drum
    and `a2 = dtheta − a1` over the gap. *** THE AUTHOR's UNIT SPANS THE
    WHOLE TURN, *** so the AUTHOR's drum IS `a1 = dtheta`. *** THE V30's
    SPLIT IS THE V30's OWN IDEA, *** and it is what makes the drum
    shorter than the turn.
    """
    return {"R": R, "a1": a1}


def the_core_point(R, t):
    """A point on the core's centreline, at the arc's parameter `t`.

    *** P(t) = (R·sin(t), R·(1 − cos(t))) *** -- on the axis at t = 0,
    advancing axially by `R·sin(t)`, and departing towards +Y by
    `R·(1 − cos(t))`.
    """
    return (R * math.sin(t), R * (1.0 - math.cos(t)))


def the_radial(t):
    """The unit radial (from the arc's centre outward) at `t`."""
    return (math.sin(t), -math.cos(t))


def the_stations(u_length, R, a1, n_stations=9):
    """The drum's stations, as (the axial advance, the arc's parameter).

    *** THE AXIAL ADVANCE IS `R·sin(t)`, *** and the drum's length is
    the axial separation of its faces, so the stations run from `t = 0`
    (the bond's end, on the axis) to `t = a1` (the root-ward face).
    """
    out = []
    for k in range(n_stations):
        f = k / float(n_stations - 1)
        # *** THE PARAMETER IS UNIFORM IN THE ARC, *** so the stations
        # *** ARE EVENLY SPACED ALONG THE ARC. ***
        t = a1 * f
        out.append((R * math.sin(t), t))
    return out


def the_drum(lay, j, R, a1, r_core, r_out_max, use_cache=True):
    """The drum j, as an ARC, in its own frame.

    *** THE SECTION's CENTRE IS ON THE CORE's CENTRELINE, *** so the
    *** drum's own axis is the ARC's axis, *** and the bore is
    *** concentric with the arc. *** THE SAG IS ZERO.

    *** THE PROFILE COMES FROM THE LAYOUT'S OWN LAW, *** at the axial
    *** position -- so the section's radius still follows the taper.
    """
    u = lay.unit(j)
    stations = the_stations(u.length, R, a1, 9)
    wires = []
    for (x, t) in stations:
        prof = u.outer_radius(x)
        # the section's centre, on the arc
        cy = R * (1.0 - math.cos(t))
        wires.append(cad._wire(vd.the_hub_section(prof, prof), x)
                     .translate(cq.Vector(0.0, cy, 0.0)))
    solid = cq.Solid.makeLoft(wires, ruled=True)
    # *** THE BORE: CONCENTRIC WITH THE ARC. *** The bore's centre is on
    # *** the core's centreline at every station, *** so the core has NO
    # *** SAG and the bore is `r_core + CLEAR`.
    bore = []
    for (x, t) in stations:
        cy = R * (1.0 - math.cos(t))
        bore.append(cad._wire(cad.core_points(r_core + vd.CLEAR), x)
                    .translate(cq.Vector(0.0, cy, 0.0)))
    solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))
    return solid


def the_channel(lay, j, R, a1, azimuth_deg, n_stations=9):
    """The cable's channel, as an arc concentric with the core's arc.

    *** THE CHANNEL's AXIS IS THE ARC, OFFSET INWARD BY `r_c·cos(a)`. ***
    *** AND `r_c` IS THE MOMENT ARM, *** so it is the layout's own law:
    *** `v29_arm.the_channel_axis`.

    *** AND THE OFFSET IS EVALUATED AT EVERY STATION, *** because `r_c`
    *** grows along the arm. *** So the channel is a SPIRAL-SURFACE
    *** offset of the arc -- *** exactly what `_v30_gap_channel` builds
    *** across a gap, *** and so the drum's channel and the gap's channel
    *** ARE THE SAME SURFACE. *** *** SEE
    *** [[the-v30-has-no-cable-path-across-the-joint]].
    """
    u = lay.unit(j)
    a = math.radians(azimuth_deg)
    secs = []
    for (x, t) in the_stations(u.length, R, a1, n_stations):
        x_layout = u.x_start + x
        r_c = v29_arm.the_channel_axis(lay, x_layout)
        r_h = v29_arm.the_channel_radius(lay, x_layout)
        # the radial, from the arc's centre outward
        rx, ry = the_radial(t)
        # the channel's axis: the arc, offset INWARD by r_c*cos(a)
        cx = R * math.sin(t) - r_c * math.cos(a) * rx
        cy = R * (1.0 - math.cos(t)) - r_c * math.cos(a) * ry
        # *** AND THE CHANNEL IS OUT OF THE PLANE BY `r_c·sin(a)`. ***
        cz = r_c * math.sin(a)
        # *** THE CIRCLE IS IN THE PLANE PERPENDICULAR TO THE ARC's
        # *** TANGENT, *** so it is spanned by the tangent and the
        # *** radial.
        tx, ty = math.cos(t), math.sin(t)
        pts = []
        for m in range(16):
            th = 2.0 * math.pi * m / 16.0
            uu = r_h * math.cos(th)      # along the RADIAL
            vv = r_h * math.sin(th)      # along Z, OUT OF THE PLANE
            pts.append(cq.Vector(cx + uu * rx,
                                 cy + uu * ry,
                                 cz + vv))
        # *** THE WIRE IS BUILT IN THREE DIMENSIONS. *** `_v29_cad._wire`
        # *** BUILDS ON THE "YZ" WORKPLANE, *** so IT CANNOT EXPRESS A
        # *** CIRCLE THAT SPANS THE RADIAL AND Z. *** *** AND THE FIRST
        # *** VERSION SPANNED THE CIRCLE BY THE **TANGENT** AND THE
        # *** RADIAL -- *** WHICH PUTS THE TANGENT **IN** THE CIRCLE's
        # *** OWN PLANE, *** so the circle was NOT PERPENDICULAR TO THE
        # *** ARC, and the loft came out with a volume of **0.000000
        # *** mm3**. *** SEE
        # *** [[the-section-collapsed-because-two-of-its-spanning-vectors-were-parallel]].
        # ***
        # *** AND THE POLYGON's POINTS MUST BE IN ORDER AROUND THE
        # *** CIRCLE, *** or "makePolygon" builds a self-intersecting
        # *** figure.
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)
