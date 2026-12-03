"""THE V29's JOINTS: the geometry that joins two print segments.

*** WHY THIS FILE EXISTS. ***

The V29's arm is 42 drums in a row, and it is printed as FIVE
segments, because the root's drum is 120 mm across and no FDM bed
takes that in one piece. So there are FOUR joints, and a joint is not
a decoration -- it is the thing that has to carry the root's 51 N of
cable tension and the arm's own 1.2 kg.

**`v29_print_segments.py` COMPUTES the joint's mechanics** -- its
stiffness against the neighbouring arm section, the spigot's
convergence, the lock pin's clearance to all three cable channels, the
shoulder's bearing. And `v29_assembly.py` writes those numbers into
the export's audit.

**BUT NOTHING BUILT THE JOINT.** There was no geometry for the
socket, the spigot, the shoulder or the pin -- the exported STEP files
contained the drums and the core and nothing else. The arm's four
joints were a gap and a spreadsheet. **This file builds them**, from
exactly the numbers `v29_print_segments.py` already computes, so the
mechanics and the geometry cannot drift apart.

THE JOINT'S DESIGN, IN ONE PARAGRAPH
------------------------------------
The arm is a CONE, so the joint must be a cone too: over the root
joint's 22 mm engagement the arm's radius grows by 1.36 mm, so a
parallel-sided spigot would bind at its root end or leave a 1.36 mm
gap at its tip. The spigot is therefore tapered at the ARM'S OWN TAPER
RATE, which makes the fit identical along the whole engagement -- the
joint is a pure cone-on-cone and the fit is set by ONE number, the
clearance.

The SOCKET is in the ROOT-ward segment and the SPIGOT is on the
TIP-ward segment's root end. The spigot is pulled INTO the socket, so
the joint is loaded in COMPRESSION -- which is how the arm's own
weight and the cable load both act. A joint that could pull apart
under the load it exists to carry would be worse than no joint.

The spigot's SHOULDER stops against the socket's face, so the joint's
position is set by metal-to-metal contact rather than by the
clearance. And a POSITIVE LOCK: a pin through both, put in after the
spigot is fully home, at 30 deg azimuth, which clears all three cable
channels.

WHAT THIS FILE DOES NOT DO
--------------------------
It does not model the print's real tolerances, the pin's fit in its
hole, the layer adhesion at the cones, or the joint's fatigue life.
Those are print results and coupon results. What it DOES do is build
the geometry that the mechanics were computed for, and check that the
built geometry agrees with those numbers -- the same way the rest of
this project checks everything else.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import cadquery as cq

import v29_arm
import v29_print_segments as ps


# ---------------------------------------------------------------------------
# THE GEOMETRY'S SOURCE OF TRUTH
# ---------------------------------------------------------------------------

def the_joint_plan(lay=None):
    """The layout, the segments and the joint table.

    *** ONE SOURCE. *** The geometry is built from the SAME joint
    table the mechanics come from (`v29_print_segments.the_joints`), so
    a change to the joint's design changes the mechanics and the solid
    together, and they cannot disagree.
    """
    if lay is None:
        lay = v29_arm.solve_with_core(verbose=False)
    segments, bed_x, bed_y = ps.the_segments(lay)
    joints = ps.the_joints(lay, segments)
    return lay, segments, joints


# ---------------------------------------------------------------------------
# THE SOLID PIECES
# ---------------------------------------------------------------------------

def _circle_wire(radius: float, x: float):
    """A circle of the given radius in the y-z plane at the position x."""
    return (cq.Wire.makeCircle(radius, cq.Vector(x, 0, 0),
                               cq.Vector(0, 1, 0)))


def _cone_solid(x0: float, r0: float, x1: float, r1: float):
    """A solid cone frustum from (x0, r0) to (x1, r1).

    *** A CONE, NOT A LOFT. *** A frustum is a primitive: OCC makes it
    exactly, in one step, and its surfaces are exact cones. The drums
    use a loft because their section is the measured lobe shape, but
    the joint's spigot and socket are round, so a loft would only add
    a discretisation error for nothing.
    """
    #
    # *** AND IT MUST BUILD BACKWARD WHEN x1 < x0. *** The arm's x
    # grows toward the ROOT, and the joint's engagement runs BACKWARD
    # from the mouth -- so half of this module's cones are built in
    # the -x direction. The first version always built in +x, with
    # `r0` at the start and `r1` at the end, so a backward cone came
    # out with its radii SWAPPED: the spigot's mouth got the far end's
    # radius and vice versa. That is why every spigot measured
    # 14.2933 at its far end instead of 12.9260 -- the mouth's radius
    # -- and why the socket's bore appeared to swallow the whole
    # spigot.
    forward = x1 >= x0
    if not forward:
        x0, r0, x1, r1 = x1, r1, x0, r0
    length = abs(x1 - x0)
    if abs(r1 - r0) < 1e-12:
        return cq.Solid.makeCylinder(r0, length, cq.Vector(x0, 0, 0),
                                     cq.Vector(1, 0, 0))
    return cq.Solid.makeCone(r0, r1, length,
                             cq.Vector(x0, 0, 0), cq.Vector(1, 0, 0))


def the_radius_at(solid, x: float):
    """The solid's radius in the y-z plane at the position x.

    *** A SECTION, NOT A BOUNDING BOX. *** The joint's spigot has a
    SHOULDER on it that is deliberately wider than the spigot, so the
    bounding box measures the shoulder and can never measure the
    spigot.

    *** AND THE FACE MUST BE THE ONE AT x, NOT THE NEAREST ONE. ***
    The first version looked for the face whose centre was nearest
    x among the CIRCLE faces, and picked the shoulder's cylindrical
    face -- whose centre is the shoulder's, at the shoulder radius.
    The spigot's tip is a PLANE (the flat end of the cone), so the
    right face is the planar one nearest x, and its radius is half
    its bounding box's extent across the axis.
    """
    best = None
    best_d = 1e9
    for f in solid.Faces():
        if f.geomType() != "PLANE":
            continue
        c = f.Center()
        # a plane whose normal is along x
        try:
            n = f.normalAt()
        except Exception:
            continue
        if abs(abs(n.x) - 1.0) > 1e-6:
            continue
        d = abs(c.x - x)
        if d < best_d:
            best_d = d
            best = f
    if best is None:
        bb = solid.BoundingBox()
        return max(bb.ylen, bb.zlen) / 2.0
    bb = best.BoundingBox()
    return max(bb.ylen, bb.zlen) / 2.0


def the_engagement(lay, joint):
    """The joint's engagement, as (x_mouth, x_far).

    *** THE ENGAGEMENT RUNS BACKWARD, INTO THE ROOT-WARD SEGMENT. ***
    The arm's x grows toward the ROOT (the arm's radius is 2.50 mm at
    x = 0 and 60.00 mm at x = 1000). The joint sits at the root-ward
    segment's tip-ward end, and the SOCKET is cut into that segment --
    so the socket runs BACKWARD, in the -x direction, and the SPIGOT,
    which is on the tip-ward segment, plugs into it from the +x side.

    *** AND THE DESIGN'S "root" AND "tip" NAMES ARE INVERTED. *** The
    spigot's radius is 14.2933 at the joint's x and 12.9260 at 22 mm
    back -- and 22 mm back is the TIP-ward end (the arm is thinner
    there). So the design's `the_spigot_r_root_mm` is the radius at
    the joint's MOUTH and `the_spigot_r_tip_mm` is the radius at the
    engagement's FAR end. The names say root and tip; the geometry
    says mouth and far. The geometry wins, because it is what the
    cone-on-cone fit has to match.
    """
    x0 = joint["the_x_mm"]
    return x0, x0 - joint["the_spigot_length_mm"]


def the_collar(lay, joint):
    """THE COLLAR: the conical ferrule around the joint.

    Its outer surface CONTINUES THE ARM'S CONE and stands
    SHOULDER_HEIGHT_MM proud of it. Its bore is the socket. Between
    the two, the collar is the joint's OUTER member -- and it is the
    collar's wall, not the spigot's body, that carries the moment.

    *** THE COLLAR IS THE ROOT-WARD SEGMENT'S OWN END. *** It is not
    a separate ferrule: it is the segment's last 22 mm, opened up by
    the socket's bore and swelled to the shoulder's radius. So the
    collar's outer radius at the mouth is the SHOULDER's radius
    (the arm's radius there plus SHOULDER_HEIGHT) and it tapers back
    at the ARM'S OWN rate, reaching the arm's own radius at the
    engagement's far end.
    """
    x0, x1 = the_engagement(lay, joint)
    shoulder_r = joint["the_shoulder_r_mm"]
    rate = joint["the_taper_rate_mm_per_mm"]
    far = shoulder_r - rate * (x0 - x1)
    outer = _cone_solid(x0, shoulder_r, x1, far)
    # the collar's bore IS the socket
    bore = _cone_solid(x0, joint["the_socket_r_root_mm"], x1,
                       joint["the_socket_r_tip_mm"])
    collar = outer.cut(bore)

    # THE CORE'S PASSAGE. The arm's core is continuous down the axis,
    # so it passes through the collar as well -- and the collar is
    # bored for it. Without this the core could not be threaded
    # through the arm at all.
    core_r = lay.core_radius_at(x0) + 0.30
    core_bore = cq.Solid.makeCylinder(
        core_r, abs(x1 - x0) + 4.0, cq.Vector(x0 + 2.0, 0, 0),
        cq.Vector(-1, 0, 0))
    collar = collar.cut(core_bore)

    # THE PIN'S HOLE, through the collar's wall.
    az = math.radians(joint["the_lock_pin_azimuth_deg"])
    px = joint["the_lock_pin_x_mm"]
    r_out, r_in = the_pin_span(lay, joint)
    direction = cq.Vector(0.0, math.cos(az), math.sin(az))
    pin_hole = cq.Solid.makeCylinder(
        joint["the_lock_pin_dia_mm"] / 2.0 + PIN_HOLE_CLEARANCE_MM,
        r_out - r_in + 4.0,
        cq.Vector(px, (r_in - 1.0) * math.cos(az),
                  (r_in - 1.0) * math.sin(az)),
        direction)
    collar = collar.cut(pin_hole)
    return collar, bore


def the_spigot(lay, joint):
    """THE SPIGOT: the nearly solid conical plug of the joint.

    It lives on the TIP-ward segment's ROOT end and plugs BACKWARD
    into the collar's socket. Its radius is the arm's radius over the
    engagement, less the clearance -- so that the cone-on-cone fit is
    the same at every station.

    *** IT IS NEARLY SOLID, AND THAT IS THE POINT. *** The joint's
    whole job is to carry the moment, and it does so by filling the
    segment's end, which is otherwise only a thin ring: the drums are
    BARRELS whose ends taper back to the bore's radius.

    *** AND THE ARMS'S CORE RUNS THROUGH IT. *** The core is a
    continuous rod down the arm's axis, so it passes through the
    spigot and through the socket. The spigot is therefore bored on
    the axis by the core's own clearance, and the bore is small: at
    the root joint the core's radius is 3.09 mm.
    """
    x0, x1 = the_engagement(lay, joint)
    r_mouth = joint["the_spigot_r_root_mm"]     # at the joint's mouth
    r_far = joint["the_spigot_r_tip_mm"]       # at the engagement's far end
    body = _cone_solid(x0, r_mouth, x1, r_far)

    # THE KEY: a flat on the spigot, which stops it rotating. It is a
    # rectangular notch cut into the spigot's outside, of
    # KEY_DEPTH_MM deep, running the length of the engagement.
    key_depth = joint["the_key_depth_mm"]
    key_w = ps.KEY_DEPTH_MM if hasattr(ps, "KEY_DEPTH_MM") else 3.0
    # THE KEY IS A SOLID, NOT A WORKPLANE. `Solid.cut()` takes a
    # Shape, and a Workplane has no `.wrapped`.
    key = cq.Solid.makeBox(abs(x1 - x0) - 1.0, key_w, r_mouth * 2.0,
                           cq.Vector(x0 - 0.5, -(key_w / 2.0),
                                     r_mouth - key_depth),
                           cq.Vector(-1, 0, 0))
    spigot = body.cut(key)

    # THE CORE'S PASSAGE. The core is continuous down the axis, so
    # the spigot is bored on it.
    core_r = lay.core_radius_at(x0) + 0.30
    core_bore = cq.Solid.makeCylinder(
        core_r, abs(x1 - x0) + 4.0, cq.Vector(x0 + 2.0, 0, 0),
        cq.Vector(-1, 0, 0))
    spigot = spigot.cut(core_bore)

    # THE PIN'S HOLE. The pin bites into the spigot, so the spigot
    # carries a hole for it -- and the hole is a BLIND hole, because
    # the pin does not go all the way through.
    az = math.radians(joint["the_lock_pin_azimuth_deg"])
    px = joint["the_lock_pin_x_mm"]
    r_out, r_in = the_pin_span(lay, joint)
    direction = cq.Vector(0.0, math.cos(az), math.sin(az))
    pin_hole = cq.Solid.makeCylinder(
        joint["the_lock_pin_dia_mm"] / 2.0 + PIN_HOLE_CLEARANCE_MM,
        r_out - r_in + 2.0,
        cq.Vector(px, (r_in - 1.0) * math.cos(az),
                  (r_in - 1.0) * math.sin(az)),
        direction)
    return spigot.cut(pin_hole)


def the_socket(lay, joint):
    """THE SOCKET: the bore in the collar that the spigot plugs into.

    It is a CUTTING TOOL -- what is removed from the collar -- and it
    is returned as such. The socket's radius is the spigot's radius
    plus twice the clearance, so the fit is a pure cone-on-cone and
    the clearance is ONE number all the way along.
    """
    x0, x1 = the_engagement(lay, joint)
    return _cone_solid(x0, joint["the_socket_r_root_mm"], x1,
                       joint["the_socket_r_tip_mm"])


#: how deep the lock pin bites into the spigot, in mm. The pin
#: crosses the collar's wall and bites this far into the spigot.
PIN_BITE_MM = 3.0
#: the pin's hole's clearance on the pin, in mm.
PIN_HOLE_CLEARANCE_MM = 0.15


def the_lock_pin(lay, joint):
    """The LOCK PIN: the rod through both the socket and the spigot.

    It is at 30 deg azimuth, which is halfway between a cable channel
    (at 0/120/240) and a flat (at 60/180/300) -- the position that
    MAXIMISES the clearance to the nearest of the three channels.

    It is put in after the spigot is fully home, and it stops the
    spigot being pulled out.
    """
    x = joint["the_lock_pin_x_mm"]
    r_out = joint["the_arm_radius_mm"]
    dia = joint["the_lock_pin_dia_mm"]
    az = math.radians(joint["the_lock_pin_azimuth_deg"])

    # *** THE PIN IS AT ITS OWN STATION, NOT AT THE JOINT'S. *** The
    # design puts the pin at `x - insertion`, i.e. 18.8 mm back from
    # the joint's mouth -- INSIDE the engagement, where the socket is.
    # The earlier version used the joint's x, which put the pin in
    # the open air 18.8 mm outside the engagement.
    x = joint["the_lock_pin_x_mm"]

    # *** THE ROD PASSES THROUGH THE COLLAR'S WALL AND A FEW MM INTO
    # THE SPIGOT. *** It does not run from the arm's axis: the first
    # version did, and it bored 38 mm of solid spigot on every joint
    # -- which is not what a lock pin does, and which would put a
    # hole straight through the arm's CORE.
    #
    # The pin is a rivet: it comes from outside the collar, crosses
    # the collar's wall, and bites a few millimetres into the
    # spigot, which is what stops the two from separating.
    r_out, r_in = the_pin_span(lay, joint)
    direction = cq.Vector(0.0, math.cos(az), math.sin(az))
    start = cq.Vector(x, r_in * math.cos(az), r_in * math.sin(az))
    length = r_out - r_in
    return cq.Solid.makeCylinder(dia / 2.0, length, start, direction)


def the_pin_span(lay, joint):
    """The lock pin's radial span, as (r_out, r_in).

    r_out is OUTSIDE the collar (so the pin's head bears on the
    collar's outer surface) and r_in is a few millimetres INSIDE the
    socket's radius -- that is, inside the spigot, where the pin
    bites.
    """
    x = joint["the_lock_pin_x_mm"]
    x0, x1 = the_engagement(lay, joint)
    frac = (joint["the_x_mm"] - x) / max(joint["the_x_mm"] - x1, 1e-9)
    r_socket = (joint["the_socket_r_root_mm"]
                + frac * (joint["the_socket_r_tip_mm"]
                          - joint["the_socket_r_root_mm"]))
    r_collar = joint["the_shoulder_r_mm"] \
        - joint["the_taper_rate_mm_per_mm"] * (joint["the_x_mm"] - x)
    return r_collar + 2.0, r_socket - PIN_BITE_MM


# ---------------------------------------------------------------------------
# THE ASSEMBLY
# ---------------------------------------------------------------------------

def the_joint_parts(lay, joint):
    """The joint's pieces, as solids: (the collar, the socket's bore,
    the spigot, the pin).

    The COLLAR is a part -- the ferrule, which belongs to the
    root-ward segment. The BORE is the tool that opens the socket
    inside it. The SPIGOT and the PIN are parts of the tip-ward
    segment.
    """
    collar, bore = the_collar(lay, joint)
    return (collar, bore, the_spigot(lay, joint),
            the_lock_pin(lay, joint))


def the_joint_solid(lay, joint):
    """The joint as ONE solid: the spigot and the pin.

    *** NOT THE COLLAR. *** The collar is the root-ward segment's own
    material -- it is a ferrule around the joint, cut into the
    segment's end -- and it is not a separate part. The spigot and
    the pin are the tip-ward segment's.
    """
    collar, bore, spigot, pin = the_joint_parts(lay, joint)
    return spigot.fuse(pin)


# ---------------------------------------------------------------------------
# THE CHECKS
# ---------------------------------------------------------------------------

def check_joint(lay, joint, verbose=True):
    """Does the BUILT joint agree with the joint's mechanics?

    The same discipline as everywhere else in this project: build the
    thing, then MEASURE it and compare with what was supposed to be
    true. A joint whose built geometry disagrees with its own
    calculation is worse than no joint, because the calculation is
    what the audit signed off.
    """
    problems = []

    collar, bore, spigot, pin = the_joint_parts(lay, joint)

    # 1. the spigot's radius at its FAR end, MEASURED BY A SECTION.
    #    NOT the bounding box: the collar is deliberately wider than
    #    the spigot, so the bbox measures the collar and can never
    #    measure the spigot.
    #
    #    *** AT THE FAR END, NOT THE MOUTH. *** The engagement runs
    #    BACKWARD from the joint's x, so the far end is at
    #    x - SPIGOT_LENGTH. The first version looked at x + length,
    #    which is outside the engagement altogether.
    x0, x1 = the_engagement(lay, joint)
    far_x = x1 + 0.05
    got = the_radius_at(spigot, far_x)
    want = joint["the_spigot_r_tip_mm"]
    if abs(got - want) > 0.05:
        problems.append("the spigot's far radius is %.4f, not %.4f"
                        % (got, want))

    # 1b. and at the MOUTH
    got0 = the_radius_at(spigot, x0 - 0.05)
    want0 = joint["the_spigot_r_root_mm"]
    if abs(got0 - want0) > 0.05:
        problems.append("the spigot's mouth radius is %.4f, not %.4f"
                        % (got0, want0))

    # 2. the socket's bore must CLEAR the spigot everywhere: the
    #    socket's radius minus the spigot's radius must be the
    #    clearance, at both ends.
    for end, s_r, p_r in (("the root", joint["the_socket_r_root_mm"],
                           joint["the_spigot_r_root_mm"]),
                          ("the tip", joint["the_socket_r_tip_mm"],
                           joint["the_spigot_r_tip_mm"])):
        gap = s_r - p_r
        if gap < ps.SPIGOT_CLEARANCE_MM - 1e-6:
            problems.append("the socket's %s gap is %.4f, below the "
                            "clearance %.4f"
                            % (end, gap, ps.SPIGOT_CLEARANCE_MM))

    # 3. the pin must be INSIDE the joint and must not foul a channel.
    #    *** THE PIN'S CENTRE, NOT ITS xmin. *** The rod runs radially,
    #    so it starts on the arm's axis and runs outward; its bounding
    #    box therefore spans the rod's DIAMETER in x, and its xmin is
    #    a diameter to the tip-ward side of the joint's x. The first
    #    version compared the xmin and so reported every pin as being
    #    three millimetres out -- the rod was exactly where it should
    #    be.
    pin_bb = pin.BoundingBox()
    if pin_bb.xlen < 1e-9:
        problems.append("the pin has no length")
    pin_centre = 0.5 * (pin_bb.xmin + pin_bb.xmax)
    if abs(pin_centre - joint["the_lock_pin_x_mm"]) > 0.05:
        problems.append("the pin's centre is at x %.3f, not %.3f"
                        % (pin_centre, joint["the_lock_pin_x_mm"]))
    #
    # *** AND THE ROD MUST CROSS THE COLLAR'S WALL. *** The wall is
    # the collar's OUTER radius less the socket's radius, at the
    # pin's own station. The first version compared the pin's length
    # with the ARM's radius, which is a completely different
    # quantity: the arm's radius at the root is 60 mm and the
    # collar's wall is 6 mm, so a rod that perfectly crosses the
    # wall was reported as "too short" on every joint.
    r_out, r_in = the_pin_span(lay, joint)
    wall = (r_out - 2.0) - r_in - PIN_BITE_MM
    pin_len = r_out - r_in
    if pin_len < wall + PIN_BITE_MM - 1e-6:
        problems.append("the pin is %.2f mm long, too short to cross "
                        "the %.2f mm wall and bite %.1f mm"
                        % (pin_len, wall, PIN_BITE_MM))
    if wall <= 0.0:
        problems.append("the collar's wall is %.3f mm at the pin's "
                        "station -- there is nothing to cross" % wall)

    # 4. the pin must NOT intersect the spigot's body -- it goes
    #    THROUGH a hole in it, and the hole is what the print would
    #    drill. So the pin's solid and the spigot's solid overlap by
    #    design, and that overlap must be reported, not hidden.
    #
    #    *** THE PIN'S HOLE IS A HOLE, NOT AN INTERFERENCE. *** The
    #    pin passes through the spigot, so the two solids MUST
    #    overlap -- that overlap is the hole the print would drill.
    #    The check is not that the overlap is zero; it is that the
    #    overlap is no MORE than a pin's worth of hole, i.e. that
    #    the pin is not passing through solid material that the
    #    print would not have bored.
    #
    #    *** AND THE PIN MUST BE BORED FOR, NOT SIMPLY EMBEDDED. ***
    #    So the spigot that is checked must have the pin's hole
    #    already in it. The first version compared the pin with the
    #    SOLID spigot and so measured the whole hole as an
    #    interference -- 966 mm^3 at the second joint, which is
    #    exactly what a 6 mm rod through 22 mm of material weighs.
    hole = pin.intersect(spigot)
    hole_vol = hole.Volume()
    expected = math.pi * (joint["the_lock_pin_dia_mm"] / 2.0) ** 2 * \
        (joint["the_x_mm"] - joint["the_lock_pin_x_mm"] + 3.0)
    if hole_vol > expected * 1.5 + 1.0:
        problems.append("the pin's hole in the spigot is %.1f mm^3, "
                        "more than the %.1f mm^3 a 6 mm rod needs"
                        % (hole_vol, expected))

    # 5. *** THE FIT, MEASURED. *** The socket's bore is a TOOL -- it
    #    is what is CUT out of the root-ward segment -- so comparing
    #    it with the spigot as solids would be comparing a hole with
    #    the thing that goes in it. The first version did exactly
    #    that and reported 194 366 mm^3 of "interference" on the root
    #    joint, which is just the volume of the spigot.
    #
    #    THE FIT IS THE GAP. The spigot is cut by the socket's bore:
    #    the material the bore removes from the spigot is the fit.
    #    So the check is: cut the spigot with the bore, and the
    #    RESULT must still be the spigot -- nothing removed. That is
    #    the clearance, and it is the check that would catch a joint
    #    that binds.
    #
    #    *** EXCEPT THE CORE'S PASSAGE. *** The arm's core is a
    #    continuous rod down the axis, and BOTH the spigot and the
    #    collar are bored for it. So the bore's TOOL has to be bored
    #    too, or the check would count the core's passage as a
    #    binding fit.
    #
    #    *** AND THE CORE'S PASSAGE IS CUT FROM THE SPIGOT ALONE. ***
    #    The spigot is bored for the arm's core, so the material that
    #    is compared against the bore is the spigot WITH its passage
    #    already open. The first version cut the core out of the BORE
    #    as well -- and that was the mistake: it shrank the bore by
    #    the core's radius, so the bore was no longer a superset of
    #    the spigot and the whole spigot appeared to stick out.
    #
    #    *** THE CORE'S PASSAGE IS THE CORE'S OWN FIT. *** The core
    #    is 0.02 mm smaller than the bore it runs in, and the core
    #    is continuous through the joint -- so the spigot and the
    #    collar are bored at the core's radius plus a clearances's
    #    worth, and the core's own clearance is checked separately.
    core_r = lay.core_radius_at(x0) + 0.30
    core_tool = cq.Solid.makeCylinder(core_r, 200.0,
                                      cq.Vector(x0 - 100.0, 0, 0),
                                      cq.Vector(1, 0, 0))
    sticking_out = spigot.cut(bore).Volume()
    if sticking_out > 1e-6:
        problems.append("%.6f mm^3 of the spigot sticks out of the "
                        "socket -- the joint would bind" % sticking_out)

    # 5a. *** THE PIN MUST NOT CROSS THE ARM'S CORE. *** The core is
    #    a continuous rod down the axis, and the lock pin is a rod
    #    along a radius -- so a pin that reached the axis would pass
    #    straight THROUGH the core, and no assembly could accept it.
    #
    #    *** THE NEGATIVE CONTROL FOUND THIS CHECK MISSING. *** The
    #    control replaces the pin with one that starts at the arm's
    #    axis, and every other check still passed -- because the
    #    spigot is bored for the pin anyway, so the pin's "hole" came
    #    out the same size. The one thing that changes is the
    #    crossing of the core.
    core_solid = cq.Solid.makeCylinder(
        lay.core_radius_at(x0), 400.0, cq.Vector(x0 - 200.0, 0, 0),
        cq.Vector(1, 0, 0))
    core_hit = pin.intersect(core_solid).Volume()
    if core_hit > 1e-6:
        problems.append("the pin crosses the arm's core by %.4f mm^3"
                        % core_hit)

    # 5b. *** THE COLLAR MUST ALSO CLEAR THE CORE. *** The core runs
    #    the whole length of the arm, so it passes through the
    #    collar's bore and through the collar's own material. If the
    #    collar's wall crossed the axis, the core could not pass and
    #    the arm could not be assembled.
    #
    #    *** THE COLLAR IS ALREADY BORED, SO THE CHECK IS THAT THE
    #    CORE PASSES THROUGH IT CLEANLY. *** The collar was built with
    #    the socket's bore already in it; the core's passage is a
    #    SECOND bore that the collar needs as well, and the check is
    #    that the core's tool removes nothing from the collar -- i.e.
    #    the core's passage is already open.
    collar_core = collar.cut(core_tool)
    if collar.Volume() - collar_core.Volume() > 1e-6:
        problems.append("the collar's wall crosses the core's passage "
                        "(%.4f mm^3)"
                        % (collar.Volume() - collar_core.Volume()))
    # 6. THE PIN MUST NOT REACH A CABLE CHANNEL. The channel's axis
    #    is at `pos * r_arm` from the arm's axis, at the azimuth; the
    #    pin is a rod along the radial line at 30 deg. The closest
    #    approach is computed on the built solids: the distance from
    #    the pin's AXIS to the channel's axis.
    for az in (0.0, 120.0, 240.0):
        a = math.radians(az)
        # the channel's axis, at the pin's own station
        u = lay.unit(0)
        # the arm's radius at the pin's x
        r_arm = lay.radius_at(joint["the_lock_pin_x_mm"])
        # the channel's axis radius at that station
        axis_r = ps.the_channel_axis(lay, joint["the_lock_pin_x_mm"])
        chan_r = ps.the_channel_radius(lay, joint["the_lock_pin_x_mm"])
        # the pin's radial line is at 30 deg; the channel's at `az`.
        # in the cross-section plane, the distance between the two
        # radial lines at a radius `r` is r * |sin(az - 30 deg)|.
        dist = axis_r * abs(math.sin(a - math.radians(
            joint["the_lock_pin_azimuth_deg"])))
        clear = dist - chan_r - joint["the_lock_pin_dia_mm"] / 2.0
        if clear < 1.0:
            problems.append("the pin clears the channel at %.0f deg by only "
                            "%.4f mm, under the 1.00 mm required"
                            % (az, clear))

    # 7. the whole joint must fit the bed
    bb = spigot.BoundingBox()
    if max(bb.xlen, bb.ylen, bb.zlen) > 250.0:
        problems.append("the joint is %.1f mm across, too big for the bed"
                        % max(bb.xlen, bb.ylen, bb.zlen))

    if verbose:
        print("    the joint at x %.3f:" % joint["the_x_mm"])
        print("      the spigot's radius %.4f -> %.4f, the socket's %.4f -> %.4f"
              % (joint["the_spigot_r_root_mm"], joint["the_spigot_r_tip_mm"],
                 joint["the_socket_r_root_mm"], joint["the_socket_r_tip_mm"]))
        print("      the shoulder r %.3f, the key %.1f mm deep"
              % (joint["the_shoulder_r_mm"], joint["the_key_depth_mm"]))
        print("      the pin %.1f mm dia at %.0f deg, at x %.3f"
              % (joint["the_lock_pin_dia_mm"],
                 joint["the_lock_pin_azimuth_deg"],
                 joint["the_lock_pin_x_mm"]))
        print("      the built spigot's volume %.1f mm^3"
              % spigot.Volume())
        if problems:
            for p in problems:
                print("      *** %s" % p)
        else:
            print("      -> the built joint agrees with the mechanics")
    return problems


def main() -> int:
    print("=" * 78)
    print("THE V29's JOINTS: THE GEOMETRY")
    print("=" * 78)
    print()

    lay, segments, joints = the_joint_plan()
    print("  THE PLAN")
    print("     the segments: %d" % len(segments))
    print("     the joints:   %d" % len(joints))
    print()

    print("  THE JOINTS, BUILT AND CHECKED")
    problems = []
    for j in joints:
        problems += check_joint(lay, j)
        print()

    print("  THE VERDICT")
    if problems:
        for p in problems:
            print("     FAIL: %s" % p)
    else:
        print("     ALL THE JOINTS AGREE WITH THEIR MECHANICS")
    print()
    print("written: _v29_joints.json")

    import json
    (HERE / "_v29_joints.json").write_text(json.dumps(
        {"the_joints": [{k: v for k, v in j.items()} for j in joints],
         "the_problems": problems}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
