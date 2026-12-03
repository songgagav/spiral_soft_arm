"""THE CABLE's CHANNEL, AS ONE CONTINUOUS SURFACE ALONG THE WHOLE ARM.

*** (2026-12-03) *** THE V30's CABLE's CHANNEL WAS IN TWO PIECES THAT
*** DISAGREE, AND THE MEASUREMENT WAS 31.2315 mm APART AT THE ROOT
*** JOINT, AGAINST A 1.0 mm ROPE. ***

*** THE TWO PIECES WERE: ***
***   (1) THE PER-DRUM CHANNEL: *** a STRAIGHT loft along the drum's
***       axis, at the constant offset `(r_c·cos a, r_c·sin a)` in the
***       drum's local cross-section. ***
***   (2) THE GAP's CHANNEL: *** an ARC, offset inward by `r_c·cos a` --
***       which is what `_v30_gap_channel.the_gap_axis` builds and what
***       `v30_cable_path` measures. ***

*** THEY AGREE ONLY WHERE THE SAG IS ZERO. *** And the sag is 4.2854 mm
*** at the tip and 27.2272 mm at the root, against a hole's radius of
*** 0.5094 and 1.4185. *** SEE
*** [[the-cable-channel-is-straight-in-the-drum-but-arc-in-the-gap]].

*** THIS MODULE BUILDS THE CHANNEL AS **ONE SURFACE**: *** the core's
*** arc, offset by `r_c·cos(a)`, evaluated over the WHOLE ARM -- through
*** the drums AND across the gaps, with no break. *** *** THE DRUM AND
*** THE GAP BECOME THE SAME SURFACE, *** because the core's arc is
*** continuous and the offset is a function of the arc length alone.

*** AND THE DRUM MUST BE CURVED FOR THAT TO BE TRUE. *** In a straight
*** drum the core's centreline leaves the drum's axis and comes back,
*** so there is no single arc to offset. *** With a curved drum -- the
*** core concentric with the drum -- there is. *** SEE
*** [[the-v30-drum-must-be-curved-and-the-authors-units-are]].

*** THE SURFACE, IN THE SPINE's FRAME: ***
***
***   * THE CORE's CENTRELINE over the span j is the arc
***     `P(t) = centre + R·(sin(t)·dir − cos(t)·left)` for
***     `t = 0 .. theta`, *** EXACTLY AS `v30_spine.the_arc_point` HAS
***     IT *** -- so the two share one law.
***   * THE CHANNEL's AXIS is that arc, offset INWARD by
***     `r_c(x)·cos(a)`, *** where `x` is the layout's axial position
***     reached so far.
***   * THE CHANNEL's SECTION is a circle of radius `r_h(x)`, in the
***     plane PERPENDICULAR TO THE ARC's TANGENT, *** so it is spanned by
***     the radial and Z.
***   * AND THE OFFSET IS **INWARD** FOR THE IN-PLANE AZIMUTHS AND
***     **OUTWARD** FOR THE OUT-OF-PLANE ONES: *** `cos(a)` is negative
***     for the azimuth 180, and the sign is carried by `cos(a)` itself.
***     *** SEE [[the-three-cable-moment-is-a-vector-sum]].
"""

import sys
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq
import v29_arm


def the_gap_channel(lay, spine, azimuth_deg, n_stations=17, n_pts=16):
    """The channel across the gap j, in the SPINE's frame.

    *** THE PATH IS THE CORE's ARC, *** offset inward by `r_c·cos(a)`.
    *** AND THE OFFSET IS EVALUATED AT EVERY STATION, *** because
    *** `r_c` grows along the arm -- *** so this is a SPIRAL-SURFACE
    *** offset of the arc, *** which is what `_v30_gap_channel` builds
    *** and what the drum's channel must continue.
    """
    j = 0
    sp = spine.spans[j]
    return the_channel_over(lay, spine, j, azimuth_deg, n_stations, n_pts)


def the_channel_over(lay, spine, j, azimuth_deg, n_stations=17, n_pts=16):
    """The channel over span j, from `t = a1` (the drum's curved part's
    end) to `t = theta` (the next drum's tip face).

    *** THE OFFSET IS EVALUATED AT THE ARC LENGTH REACHED SO FAR, *** in
    *** the layout's axial coordinate `x`, *** because `r_c` is the
    *** moment arm and it grows along the arm.
    """
    sp = spine.spans[j]
    th = spine.TH
    a1 = sp["a1"]
    a = math.radians(azimuth_deg)
    x_tip = lay.unit(j).x_start + lay.unit(j).length
    x_root = lay.unit(j + 1).x_start
    cx, cy = sp["the_centre"]
    R = sp["R"]
    th0 = sp["the_heading0"]
    dx_, dy_ = math.cos(th0), math.sin(th0)
    lx, ly = -math.sin(th0), math.cos(th0)

    secs = []
    for k in range(n_stations):
        f = k / float(n_stations - 1)
        t = a1 + (th - a1) * f
        x = x_tip + f * (x_root - x_tip)
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        # the arc's radial, from the centre outward
        rx = math.sin(t) * dx_ - math.cos(t) * lx
        ry = math.sin(t) * dy_ - math.cos(t) * ly
        # the channel's axis: the arc, offset INWARD by r_c*cos(a)
        ax = cx + (R - r_c * math.cos(a)) * rx
        ay = cy + (R - r_c * math.cos(a)) * ry
        # *** AND THE OFFSET OUT OF THE PLANE BY `r_c·sin(a)`. ***
        az = r_c * math.sin(a)
        # *** THE CIRCLE IS PERPENDICULAR TO THE ARC's TANGENT, *** so it
        # *** is spanned by the RADIAL and Z. ***
        pts = []
        for m in range(n_pts):
            th2 = 2.0 * math.pi * m / n_pts
            pts.append(cq.Vector(ax + r_h * math.cos(th2) * rx,
                                 ay + r_h * math.cos(th2) * ry,
                                 az + r_h * math.sin(th2)))
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_drum_channel(lay, spine, j, azimuth_deg, n_stations=17, n_pts=16):
    """The channel through the drum j, in the SPINE's frame.

    *** IT IS THE SAME SURFACE AS THE GAP's, *** continued: the arc from
    *** `t = 0` (the bond's end) to `t = a1` (the drum's curved part's
    *** end). *** *** AND THAT IS THE POINT: *** with a curved drum,
    *** the drum's channel and the gap's channel ARE ONE SURFACE, *** so
    *** the rope's path is continuous by construction. *** *** SEE
    *** [[the-v30-has-no-cable-path-across-the-joint]].
    """
    sp = spine.spans[j]
    th = spine.TH
    a1 = sp["a1"]
    a = math.radians(azimuth_deg)
    x_root = lay.unit(j).x_start + lay.unit(j).length
    x_tip = lay.unit(j).x_start
    cx, cy = sp["the_centre"]
    R = sp["R"]
    th0 = sp["the_heading0"]
    dx_, dy_ = math.cos(th0), math.sin(th0)
    lx, ly = -math.sin(th0), math.cos(th0)

    secs = []
    for k in range(n_stations):
        f = k / float(n_stations - 1)
        t = a1 * f
        x = x_tip + f * (x_root - x_tip)
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        rx = math.sin(t) * dx_ - math.cos(t) * lx
        ry = math.sin(t) * dy_ - math.cos(t) * ly
        ax = cx + (R - r_c * math.cos(a)) * rx
        ay = cy + (R - r_c * math.cos(a)) * ry
        az = r_c * math.sin(a)
        pts = []
        for m in range(n_pts):
            th2 = 2.0 * math.pi * m / n_pts
            pts.append(cq.Vector(ax + r_h * math.cos(th2) * rx,
                                 ay + r_h * math.cos(th2) * ry,
                                 az + r_h * math.sin(th2)))
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)
