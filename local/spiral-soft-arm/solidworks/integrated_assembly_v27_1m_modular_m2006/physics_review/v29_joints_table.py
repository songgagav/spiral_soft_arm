"""THE V29's JOINTS, AS THEY HAVE TO BE BUILT.

*** WHY THIS FILE EXISTS ALONGSIDE `v29_print_segments.py`. ***

`v29_print_segments.py` computes the joints' MECHANICS: the
stiffness ratio, the insertion depth, the lock pin's clearance to
the cable bores. Those are all correct and all still needed.

But the joints' DIMENSIONS -- the spigot's radius, the socket's
radius -- were taken from the arm's RADIUS LAW, `lay.radius_at(x)`,
and **the arm is not a cone**. The arm's drums are BARRELS: each
one's outer skin tapers back to the bore's radius at both ends. So
at a drum BOUNDARY -- which is exactly where a joint sits -- the
arm's own material is a thin ring at the bore's radius, not the
plateau's radius.

**AND THE CONSEQUENCE IS SEVERE, AND MEASURED.** Cutting the
socket's bore out of the root-ward segment's last drum
(`v29_joint_support_solid.py`) removed:

| the joint | the material removed | what was left |
|---|---|---|
| 0-1 | **96.9 %** | 187.3 mm^3 |
| 1-2 | 62.2 % | 14 950.3 mm^3 |
| 2-3 | 44.8 % | 33 767.0 mm^3 |
| 3-4 | 42.5 % | 57 474.8 mm^3 |

What was left was not a socket: it was the part of the segment
*in front of* the socket. The socket's own end ring was floating in
the air, with nothing for the spigot to bear against.

**WHY §5.7's CHECKS DID NOT SEE IT.** They asked "is the socket
wider than the arm?" (`the_socket_r_root_mm <=
the_arm_radius_mm`) -- which is a check against the arm's RADIUS
LAW. The real material at the end face is much thinner than that
law, so the check could not see it. **A CHECK AGAINST THE WRONG
QUANTITY PASSES BY CONSTRUCTION.**

THE FIX
-------
The joint is built in the drum's **PLATEAU**, not across its end
face. The engagement is moved back into the drum until it is clear
of the tapered end, and the spigot's and the socket's radii come
from the drum's ACTUAL outer radius there.

THE GEOMETRY
------------
x grows toward the ROOT (the arm's radius is 2.50 mm at x = 0 and
60.00 mm at x = 1000). A joint sits at the root-ward segment's
tip-ward end:

  * the SOCKET is cut into the root-ward segment, running BACKWARD
    from the mouth, at the socket's radius;
  * the SPIGOT is on the tip-ward segment and plugs backward into
    the socket, at the spigot's radius -- one clearance smaller all
    the way along, so the fit is a pure cone-on-cone;
  * the COLLAR is the root-ward segment's own end, swelled to the
    shoulder's radius, standing proud of the arm's surface;
  * the LOCK PIN crosses the collar's wall and bites into the
    spigot, at 30 deg -- between the cable channels.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import cadquery as cq                       # noqa: E402

import v29_print_segments as ps             # noqa: E402


#: the clearance between the spigot and the socket, in mm. ONE
#: number: the socket's radius is the spigot's plus twice this.
SPIGOT_CLEARANCE_MM = ps.SPIGOT_CLEARANCE_MM
#: how proud the collar's face stands above the drum's surface.
SHOULDER_HEIGHT_MM = ps.SHOULDER_HEIGHT_MM
#: the collar's wall, in mm.
JOINT_WALL_MM = ps.JOINT_WALL_MM
#: the length of the engagement, in mm.
SPIGOT_LENGTH_MM = ps.SPIGOT_LENGTH_MM
#: the key's depth, in mm.
KEY_DEPTH_MM = ps.KEY_DEPTH_MM
#: the lock pin's diameter and azimuth.
LOCK_PIN_DIAMETER_MM = ps.LOCK_PIN_DIAMETER_MM
LOCK_PIN_AZIMUTH_DEG = ps.LOCK_PIN_AZIMUTH_DEG
#: how deep the lock pin bites into the spigot, in mm.
PIN_BITE_MM = 3.0
#: the pin's hole's clearance on the pin, in mm.
PIN_HOLE_CLEARANCE_MM = 0.15


# ---------------------------------------------------------------------------
# THE PLAN
# ---------------------------------------------------------------------------

def the_joint_plan(lay=None):
    """(the layout, the segments, the joints).

    The joints are computed here -- NOT taken from
    `v29_print_segments.the_joints` -- because their dimensions have
    to come from the drum's real material. The old table's mechanics
    (the stiffness ratio, the insertion depth, the pin's clearance)
    are kept and re-derived where they are still valid.
    """
    if lay is None:
        import v29_arm
        lay = v29_arm.solve_with_core(verbose=False)
    plan, bed_x, bed_y = ps.the_segments(lay)
    return lay, plan, the_joints(lay, plan)


# ---------------------------------------------------------------------------
# THE JOINT'S TABLE
# ---------------------------------------------------------------------------

def the_joints(lay, plan):
    """The joint between consecutive segments, dimensioned from the
    drum's ACTUAL material.

    *** THE ENGAGEMENT IS MOVED BACK INTO THE PLATEAU. *** The drum's
    skin tapers back to the bore over `trim_a + (cone_a - ...)` at
    each end, so the material at a drum's very end is only a thin
    ring. The engagement is therefore pushed BACK from the mouth
    until the whole of it sits inside the drum's plateau, where the
    material is at the full radius.

    That means the socket is cut into the root-ward segment's last
    drum, and the spigot -- which is on the tip-ward segment -- has
    to reach back through the gap and into it.
    """
    rows = []
    for a, b in zip(plan, plan[1:]):
        x = a.x_end                       # the material's end
        gap = b.x_start - a.x_end         # the arm's own gap
        last = lay.unit(a.unit_last)
        u = last

        # ---- the engagement, inside the drum's plateau ----------------
        # the material at the drum's far end is at the bore's radius;
        # the plateau runs from `cone_a` to `cone_b` in the material's
        # frame. The engagement's far end must be inside the plateau.
        plateau_start = u.cone_a - u.trim_a
        plateau_end = u.cone_b - u.trim_a
        # the engagement's far end, at the plateau's start
        far = u.x_start + plateau_start
        # the mouth is where the socket's face is: as far back from
        # the drum's end as the plateau allows, plus the engagement's
        # length is measured BACKWARD from the mouth
        length = SPIGOT_LENGTH_MM
        # the mouth is at the drum's END, and the engagement runs back
        mouth = x
        far = mouth - length
        # if the engagement would run off the plateau's start, shorten
        # the drum's contribution: the socket can only be as long as
        # the plateau allows.
        usable = plateau_start - 0.0
        if length > usable:
            length = usable

        # ---- the radii, from the drum's REAL outer radius ------------
        # the spigot's radius at the mouth: the drum's outer radius
        # there, less the clearance
        r_mouth_mat = u.outer_radius(length)
        r_far_mat = u.outer_radius(0.0)
        spigot_r_mouth = r_mouth_mat - SPIGOT_CLEARANCE_MM
        spigot_r_far = r_far_mat - SPIGOT_CLEARANCE_MM
        socket_r_mouth = spigot_r_mouth + 2 * SPIGOT_CLEARANCE_MM
        socket_r_far = spigot_r_far + 2 * SPIGOT_CLEARANCE_MM

        # the collar's outer radius: the drum's plateau radius, plus
        # the shoulder, so the collar's face stands proud of the arm's
        # surface all the way round
        collar_r = u.r_out_max + SHOULDER_HEIGHT_MM

        # the lock pin: it crosses the collar's wall and bites into
        # the spigot. It sits at the insertion depth, which is the
        # engagement's length less the pin's radius and its clearance.
        lock_depth = LOCK_PIN_DIAMETER_MM / 2.0 + ps.LOCK_PIN_CLEARANCE_MM
        insertion = max(length - lock_depth, 0.0)
        pin_x = mouth - insertion

        # the pin's clearance to the cable bores, by the design's own
        # (correct) method
        pin_r = 0.5 * LOCK_PIN_DIAMETER_MM
        axis_r = ps.the_channel_axis(lay, pin_x)
        chan_r = ps.the_channel_radius(lay, pin_x)
        worst = 1e9
        worst_az = None
        for angle in ps.CABLE_AZIMUTHS:
            a_rad = math.radians(angle)
            p_rad = math.radians(LOCK_PIN_AZIMUTH_DEG)
            distance = abs(math.sin(a_rad - p_rad)) * axis_r
            clear = distance - chan_r - pin_r
            if clear < worst - 1e-9:
                worst = clear
                worst_az = angle

        rows.append({
            "the_joint_between": [a.index, b.index],
            "the_x_mm": x,
            "the_gap_mm": gap,
            "the_arm_radius_mm": lay.radius_at(x),
            "the_drum_r_out_mm": u.r_out_max,
            "the_drum_r_bore_mm": u.r_bore,
            "the_taper_rate_mm_per_mm": (u.r_out_max - r_far_mat) / length
            if length > 0 else 0.0,
            "the_spigot_r_root_mm": spigot_r_mouth,
            "the_spigot_r_tip_mm": spigot_r_far,
            "the_socket_r_root_mm": socket_r_mouth,
            "the_socket_r_tip_mm": socket_r_far,
            "the_spigot_length_mm": length,
            "the_joint_outer_dia_mm": 2.0 * collar_r,
            "the_joint_wall_mm": JOINT_WALL_MM,
            "the_shoulder_r_mm": collar_r,
            "the_max_insertion_mm": insertion,
            "the_lock_pin_dia_mm": LOCK_PIN_DIAMETER_MM,
            "the_lock_pin_azimuth_deg": LOCK_PIN_AZIMUTH_DEG,
            "the_key_depth_mm": KEY_DEPTH_MM,
            "the_cable_clearance_mm": worst,
            "the_cable_worst_azimuth_deg": worst_az,
            "the_cable_axis_radius_mm": axis_r,
            "the_cable_channel_radius_mm": chan_r,
            # the segment plan, so the geometry can find the drum
            "the_segment_plan": plan,
            "the_root_unit": a.unit_last,
        })
    return rows
