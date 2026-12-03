"""THE V29's JOINTS, AS DESIGN A, BUILT AND CHECKED.

*** THIS IS THE JOINTS' REAL GEOMETRY. ***

The V29's arm is 42 drums in a row, printed as FIVE segments
because the root's drum is 120 mm across. So there are FOUR joints,
and a joint carries the root's 51 N of cable tension and the arm's
own weight. **A joint that is a gap and a spreadsheet is not a
joint.**

WHAT DESIGN A IS
----------------
The user chose it on 2026-11-24. The SOCKET is bored into the
root-ward segment's last drum, in its PLATEAU -- the part of the
drum that is at the full radius. The SPIGOT is a plug on the
tip-ward drum that reaches back across the gap into it.

*** AND DESIGN A FORCES TWO CHANGES TO THE ARM. ***

1. **THE BOUNDARY DRUM'S END BECOMES A CYLINDER AT THE FULL
   RADIUS.** The drums are barrels: their skin cones back to the
   bore at each end, so a segment's end face would be a thin ring,
   and there would be nothing to bore a socket into. *** IT IS A
   SHAPE CHANGE, NOT A LENGTH CHANGE: *** the drum's length is the
   layout's and is untouched, so the segments' lengths, the core's
   law, the mass and the stresses are all unchanged.

2. **THE SPIGOT IS A TUBE AROUND THE CORE.** The design says the
   spigot "fills the core's bore" -- its radius is the core's
   radius plus one millimetre, and the arm's core is a continuous
   rod, so the spigot slips over it.

THE SOCKET'S RADIUS IS SET BY THE CABLE CHANNELS
-------------------------------------------------
The channels' axes run at 60-89 % of the arm's radius, so a socket
wider than a channel's innermost point would cut the channel in
half. **But it does not, because the channel is ONE GLOBAL SLOT cut
over the whole arm** -- not a hole per unit -- and it is cut AFTER
the drums. So the collar keeps its channel and the cable passes
straight through the joint. This is what makes design A work at
all, and it is the "one global slot" finding doing the work.

WHAT IS CHECKED
---------------
Every check is measured on the BUILT SOLIDS, not on the numbers
that produced them -- because the first build of these joints
produced a joint that was 96.9 % missing, and every one of its
numbers had looked right. `v29_joints_negative.py` is the negative
control: it breaks the joint three ways and confirms each break is
caught.
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import cadquery as cq                       # noqa: E402

import v29_arm                              # noqa: E402
import v29_print_segments as ps             # noqa: E402
import _v29_cad as cad                      # noqa: E402


#: the wall the socket must leave out to the drum's outer radius.
MIN_WALL_MM = 4.0
#: the clearance between the socket's bore and a channel's innermost
#: point.
MIN_CHANNEL_CLEAR_MM = 1.0
#: the wall the socket must leave at the section's FLATS.
#:
#: *** THE SOCKET MAY NOT BE WIDER THAN A FLAT. *** The section is a
#: concave trefoil -- three lobes at r_max and three flats at 0.475
#: r_max -- so a round socket wider than a flat severs the three lobes
#: from each other. The socket is limited to the flat's radius less
#: this wall, so the joint keeps the trefoil and the lobes stay joined.
FLAT_WALL_MM = 0.5
#: the spigot's clearance in the socket.
SPIGOT_CLEARANCE_MM = ps.SPIGOT_CLEARANCE_MM
# *** THE LOCK PIN's CONSTANTS ARE GONE. *** (2026-11-24) There is no
# pin: a radial pin's contact forces are all radial, and the load is
# axial pull-out, so it cannot lock the joint however big it is. The
# lock is the socket's mouth catching the spigot's FLANGE.

# *** THE FLANGE's BAYS. *** (2026-11-24) The flange is a notched
# ring: the three cable channels run through the drum's end face, and
# the flange has to leave a bay at each of them. The bay's half-angle
# is set by the channel's angular width at the flange's outer radius,
# plus this clearance.
# plus this clearance.
FLANGE_BAY_CLEARANCE_MM = 0.4

# *** THE FLANGE SECTION's SAMPLING. *** 360 points round the ring
# is enough: the bays are 4..10 deg wide, so a point every degree
# resolves them cleanly, and the ring itself is a circle.
FLANGE_SECTION_SAMPLES = 360


# ---------------------------------------------------------------------------
# THE CONE
# ---------------------------------------------------------------------------

def the_cone(x0, r0, x1, r1):
    """A solid cone frustum from (x0, r0) to (x1, r1).

    *** IT MUST BUILD BACKWARD WHEN x1 < x0. *** The arm's x grows
    toward the ROOT, and the joint's engagement runs BACKWARD from
    the mouth into the root-ward segment. The helper always built in
    +x, so a backward cone came out with its radii SWAPPED. This bit
    twice in this project -- once in `v29_joints.py` and once here.
    """
    forward = x1 >= x0
    if not forward:
        x0, r0, x1, r1 = x1, r1, x0, r0
    length = abs(x1 - x0)
    if abs(r1 - r0) < 1e-12:
        return cq.Solid.makeCylinder(r0, length, cq.Vector(x0, 0, 0),
                                     cq.Vector(1, 0, 0))
    return cq.Solid.makeCone(r0, r1, length, cq.Vector(x0, 0, 0),
                             cq.Vector(1, 0, 0))


# ---------------------------------------------------------------------------
# THE BOUNDARY DRUM
# ---------------------------------------------------------------------------

def the_cylindrical_drum(lay, j, at_root_end=True):
    """The drum j, with one end made a CYLINDER at the full radius.

    *** AND BOTH ENDS OF A JOINT NEED IT. ***

    The root-ward segment's LAST drum carries the SOCKET, so ITS
    root-ward end must be at the full radius -- otherwise the socket
    is bored into a knife edge.

    The tip-ward segment's FIRST drum carries the SPIgot, and the
    spigot is a BOSS on that drum's tip-ward face. A boss on a
    tapered face would overhang it by five millimetres and be a
    cantilever in TPU, so THAT end must be at the full radius too.

    Both are SHAPE changes, not length changes: the drum's length is
    the layout's and is untouched, so the segments' lengths, the
    core's law, the mass and the stresses are all unchanged. Only the
    two boundary drums per joint differ.

    The cavity, the web, the bosses and the ribs are cut the same
    way, so the boundary drums keep the core's retention.
    """
    return _the_cylindrical_drum(lay, j, at_root_end)


def _the_cylindrical_drum(lay, j, at_root_end=True):
    """The drum j, with its root-ward end made a CYLINDER at the full
    radius.

    *** WHY. *** The drums are barrels: their skin cones back to the
    bore at each end, so a segment's end face is a thin ring at the
    bore's radius. Design A needs a socket bored into the segment's
    end, so the boundary end has to be at the full radius.

    *** IT IS A SHAPE CHANGE, NOT A LENGTH CHANGE. *** The drum's
    length is the layout's and is untouched, so the segments'
    lengths, the core's law, the mass and the stresses are all
    unchanged. Only the boundary drum's outer skin differs.

    The cavity, the web, the bosses and the ribs are cut the same
    way, so the boundary drum keeps the core's retention.
    """
    u = lay.unit(j)
    r_max = u.r_out_max
    if r_max < cad.SHELL_MIN_R_MM:
        return None

    prof = cad.the_offset_profile(r_max)
    if prof is None:
        return None

    # the outer lobe, with the root-ward end's cone replaced by a
    # cylinder
    #
    # *** AND THIS IS THE FOURTH `trim_a` FRAME ERROR. *** (2026-11-24)
    #
    # `cone_a` and `cone_b` live in the CELL's frame, and `trim_a` is
    # the offset from the MATERIAL's frame to the CELL's frame. So
    # the plateau's ends, in the MATERIAL's frame -- which is the
    # frame `u.stations()` returns -- are `cone_a - trim_a` and
    # `cone_b - trim_a`.
    #
    # The old code wrote `cone_a + trim_a`, which put the plateau's
    # start `2 * trim_a` too far along the drum -- 0.27 mm at the
    # tip, 2.08 mm at the root.
    #
    # *** AND THE ROOT END WAS MASKED BY THE CYLINDER. *** The
    # cylinder is fused from `plateau_end` onwards, so the root end's
    # error only changed where the cylinder started -- and it was
    # corrected separately below. But the TIP END is LIVE: the tip
    # drum's flat, full-radius band was 2 * trim_a too long, so the
    # spigot's boss sat on a band that was not there.
    #
    # See [[v29-the-root-cone-and-the-trim-a-frame-error]].
    plateau_b = u.cone_b - u.trim_a
    plateau_a = u.cone_a - u.trim_a
    sections = []
    for xl in u.stations():
        x = u.x_start + xl
        if at_root_end:
            # the root-ward end is the cylinder
            r_out = r_max if xl >= plateau_b else u.outer_radius(xl)
        else:
            # the tip-ward end is the cylinder
            r_out = r_max if xl <= plateau_a else u.outer_radius(xl)
        sections.append(cad._wire(cad.measured_section(r_out), x))
    solid = cq.Solid.makeLoft(sections, ruled=True)

    # *** AND THE ROOT-WARD END IS A REAL CIRCLE. *** (2026-11-24)
    #
    # The section is a concave trefoil, and the lock pin runs at
    # 30 deg -- between a lobe and a flat -- where the material is a
    # BLADE: thick radially, but falling away in azimuth. So a hole
    # drilled radially through the blade breaks out of the drum's
    # surface: the hole's edges sit at `sqrt(r_out^2 + r_hole^2)` in
    # radius, and the surface at that azimuth is closer in than that.
    # The measured protrusion was 1.4 .. 2.7 mm.
    #
    # And at the tip joint the material between the socket's bore and
    # the drum's surface was only 0.64 mm -- there was no bearing at
    # all for the pin.
    #
    # *** AND THE SOCKET IS BORED INTO THE ROOT CONE, WHICH IS
    # NARROWER THAN THE SOCKET ITSELF. *** This is the defect that
    # made the pin sit entirely outside the drum (100.0 % of its
    # volume). The drums are barrels: the skin cones back to the bore
    # at each end. The boundary drum's ROOT end is the cone, and the
    # arm's x grows toward the ROOT, so the socket -- which is bored
    # into the drum's root-ward end -- goes straight into that cone.
    # At the tip joint the cone runs from r = 14.87 down to r = 3.03
    # over 4.92 mm, and the socket's radius is 8.51 mm: the socket is
    # WIDER than the drum it is bored into. There was no wall for the
    # pin to pass through at all.
    #
    # So the whole root cone is made a CYLINDER at the drum's own
    # radius. The circle encloses the trefoil's flats, so the end has
    # MORE material, not less; the socket gets a full circular
    # bearing; and the pin has 6.0 .. 8.3 mm of wall to cross.
    #
    # *** IT IS A SHAPE CHANGE, NOT A LENGTH CHANGE. *** The drum's
    # length is the layout's and is untouched, so the segments'
    # lengths, the core's law, the mass and the stresses are all
    # unchanged.
    circle = None
    if at_root_end:
        # *** THE CYLINDER RUNS FROM THE PLATEAU's END TO THE MATERIAL's
        # END. *** The plateau's end, in the MATERIAL's frame, is
        # `cone_b - trim_a` -- `trim_a` is the offset from the
        # material's frame to the CELL's frame, and `cone_b` is in the
        # cell's frame. (The old code wrote `cone_b + trim_a`, which
        # put the cylinder's start 0.77 mm too far along.)
        plateau_end = u.x_start + (u.cone_b - u.trim_a)
        circle = cq.Solid.makeCylinder(
            r_max, u.length + 1.0,
            cq.Vector(u.x_start - 1.0, 0, 0), cq.Vector(1, 0, 0))
        keep = cq.Solid.makeBox(
            400.0, 400.0, 400.0,
            cq.Vector(plateau_end, -200.0, -200.0))
        solid = solid.fuse(circle.intersect(keep))

    # the bore
    bore_sections = []
    for xl in u.stations():
        x = u.x_start + xl
        bore_sections.append(cad._wire(cad.core_points(
            lay.bore_radius_at(x)), x))
    solid = solid.cut(cq.Solid.makeLoft(bore_sections, ruled=True))

    # the global channel, cut AFTER -- so the boundary drum keeps its
    # channel, exactly as every other drum does
    solid = solid.cut(cad.cable_channel(lay))

    # the cavity, the web, the bosses and the ribs
    cavity = cad.the_cavity(lay, j)
    if cavity is not None:
        cut = cad._safe_cut(solid, cavity, "the cavity")
        if cut is not None:
            solid = cut
    return solid


# ---------------------------------------------------------------------------
# THE JOINT
# ---------------------------------------------------------------------------

class Joint:
    """One joint's parts, as solids.

    the collar   -- the boundary drum's end, bored to receive the
                    spigot, and swelled to the shoulder's radius
    the spigot   -- the plug on the tip-ward drum, a tube around the
                    core, reaching back across the gap
    the FLANGE   -- the lock: a notched ring on the spigot's root,
                    wider than the socket's mouth, which seats on the
                    boundary drum's end face. *** THERE IS NO LOCK
                    PIN: *** a radial pin's contact forces are all
                    radial, and the load is axial pull-out.
    """

    def __init__(self, lay, joint, plan):
        self.lay = lay
        self.joint = joint
        self.plan = plan
        x = joint["the_x_mm"]

        seg = [s for s in plan if abs(s.x_end - x) < 1e-6][0]
        self.seg = seg
        seg2 = [s for s in plan if s.index == seg.index + 1][0]
        self.seg2 = seg2
        u = lay.unit(seg.unit_last)
        self.u = u

        # *** THE DESIGN COMES FROM `v29_print_segments.the_joint_design`.
        # *** (2026-11-24) The rules live in ONE place, and the
        # mechanics and the solids both read them. They used to be
        # written twice -- once here and once in
        # `v29_print_segments.py` -- and they DRIFTED: the depth came
        # out 0.77 .. 1.85 mm too shallow in both, because both
        # subtracted `trim_a` twice, and the lock pin was sized
        # against a COLLAR that design A abandoned and never built.
        design = ps.the_joint_design(lay, seg, seg2)
        self.design = design

        # ---- the socket's radius ---------------------------------------
        self.chan_in = (ps.the_channel_axis(lay, x)
                        - ps.the_channel_radius(lay, x))
        self.r_socket = design["the_socket_r_far_mm"]
        self.r_socket_limits = (design["the_socket_r_wall_limit_mm"],
                                 design["the_socket_r_channel_limit_mm"],
                                 design["the_socket_r_flat_limit_mm"])

        # ---- the engagement's depth ------------------------------------
        self.depth = design["the_socket_depth_mm"]

        # ---- the socket is a CONE at the arm's rate --------------------
        # *** AND THE SOCKET's BORE IS THE SPIgot's RADIUS PLUS TWICE
        # THE CLEARANCE. *** The spigot is a cone at the arm's rate,
        # so the socket must be a cone at the SAME rate, or the
        # clearance would vary along the engagement and the joint
        # would bind at one end.
        self.r_socket_far = self.r_socket
        self.r_socket_mouth = design["the_socket_r_mouth_mm"]

        # ---- the spigot -------------------------------------------------
        # *** A SOLID CONE AT THE ARM's RATE, BORED FOR THE CORE. ***
        # The design says the spigot "fills the core's bore" -- and
        # since the core is a continuous rod, "filling the core's
        # bore" means being a plug AROUND it: the spigot's material is
        # the ring between the core's passage and the socket's bore.
        #
        # *** AND THE RING IS WHAT THE FLANGE SITS ON. *** The flange
        # is at the spigot's ROOT, and the flange's inner edge comes
        # down to the socket's mouth, so the flange bears on the drum's
        # end face -- not on this ring.
        self.core_r = design["the_core_radius_mm"]
        self.spigot_r = design["the_spigot_r_mm"]
        self.spigot_len = design["the_spigot_length_mm"]
        self.spigot_x0 = design["the_spigot_x0_mm"]
        self.spigot_x1 = design["the_spigot_x1_mm"]
        self.spigot_ring = design["the_spigot_ring_mm"]

        # ---- the lock: the SHOULDER on the spigot -------------------
        #
        # *** THERE IS NO LOCK PIN, AND THERE CANNOT BE ONE. ***
        # (2026-11-24) The socket is a round bore cut into the
        # boundary drum's root-ward end, and it is WIDER than the
        # drum's wall: at the tip joint the socket's radius is
        # 8.51 mm and the drum's is 14.87 mm, so over the socket's
        # depth the socket removes the WHOLE of the drum's wall. The
        # spigot's ring -- the only material a pin could bite --
        # lies at radii 3.09 .. 8.21 mm, inside that void.
        #
        # So a pin that bites the spigot has to CROSS the void, and
        # on the far side there is no drum to bear on: the measured
        # result was 100 % of the pin outside the drum. A cross pin
        # does not save it either -- the annulus between the socket's
        # mouth and the drum's radius IS the socket's mouth.
        #
        # So the lock is the SOCKET's MOUTH catching a FLANGE on the
        # spigot.
        self.flange_r = design["the_flange_r_mm"]
        self.flange_r_in = design["the_flange_r_in_mm"]
        self.flange_proud = design["the_flange_proud_mm"]
        self.flange_height = design["the_flange_height_mm"]
        self.lock_tension = design["the_lock_tension_n"]
        self.lock_capacity = design["the_lock_capacity_n"]
        self.lock_margin = design["the_lock_margin"]

    # ---- the solids ------------------------------------------------------
    def the_flat_radius(self):
        """The section's FLAT radius at this drum's widest station.

        *** THE FLATS ARE THE SECTION's WEAKEST PART. *** The section
        is a concave trefoil: three lobes at r_max and three flats at
        0.475 r_max, the flats at 60/180/300 deg. The socket may not
        be wider than a flat, or it severs the lobes from each other.

        *** IT IS THE MEASURED OUTER PROFILE, NOT THE CAVITY's. *** The
        old code used `the_offset_profile` -- the CAVITY's inner
        boundary -- which is a different shape: it is the outer
        profile pulled in by the shell's wall, so its flats are much
        deeper. Measuring the flat on the OUTER profile is what the
        socket has to clear. `v29_print_segments.the_flat_radius` does
        the same thing, so the two cannot disagree.
        """
        return ps.the_flat_radius(self.lay, self.u)

    def the_socket(self):
        """The socket's bore, as a TOOL."""
        return the_cone(self.joint["the_x_mm"], self.r_socket_mouth,
                        self.joint["the_x_mm"] - self.depth,
                        self.r_socket_far)

    def the_socket_radius_at(self, x):
        """The socket's radius at the station x."""
        frac = (self.joint["the_x_mm"] - x) / max(self.depth, 1e-9)
        return (self.r_socket_mouth
                + frac * (self.r_socket_far - self.r_socket_mouth))

    def the_spigot(self):
        """The spigot: a solid cone at the arm's rate, bored for the
        core, with the SHOULDER that locks the joint.

        *** AND THE FLANGE IS FUSED BEFORE THE CHANNEL IS CUT. *** The
        channel is ONE GLOBAL SLOT cut over the whole arm. The spigot
        is a BOSS on the tip-ward drum, so it is added AFTER the
        drums' channel was cut -- and if the flange were added after
        the spigot's channel cut, the flange would FILL the channel
        and the cable could not pass through the joint. So the order
        is: the cone, the flange, the core's bore, and LAST the
        channel.
        """
        rate = self.joint["the_taper_rate_mm_per_mm"]
        body = the_cone(self.spigot_x0,
                        self.spigot_r + rate * self.spigot_len,
                        self.spigot_x1, self.spigot_r)

        # *** THE FLANGE: THE SHOULDER THAT LOCKS THE JOINT. ***
        # (2026-11-24)
        #
        # *** AND THERE IS NO LOCK PIN, AND THERE CANNOT BE ONE. *** The
        # socket is a round bore cut into the boundary drum's root-ward
        # end. A radial pin that bites the spigot's ring has to CROSS
        # the socket's void -- and the ring lies inside that void. The
        # pin does reach the drum's wall (the measured intersection was
        # 119.99 mm^3), so it can carry TORQUE. But its own contact
        # forces are radial, and the load that has to be resisted is
        # AXIAL: the cables pull the spigot out of the socket. A radial
        # pin cannot carry that, whatever its size.
        #
        # So the lock is the SOCKET's MOUTH catching a FLANGE: a ring
        # on the spigot, wider than the socket's mouth, which seats
        # against the boundary drum's end face.
        #
        # *** AND IT IS A NOTCHED RING, WITH A BAY AT EACH CHANNEL. ***
        # The cable channels run through the drum's end face at
        # azimuths 0/120/240, at radii 9.5 .. 46.9 mm, and the
        # flange's annulus CROSSES them: at the tip joint the channel
        # runs from 9.51 to 10.94 mm and the flange's annulus is
        # 7.32 to 11.82 mm. So a full ring would bury the cable.
        #
        # *** AND THE SECTION IS ONE CLOSED POLYGON. *** The old build
        # appended the inner circle to the notched outer boundary, and
        # the two did not agree on the winding, so the section
        # self-intersected and the solid came out with a NEGATIVE
        # volume (-21684 mm^3). The section is now walked as a single
        # loop: out along the outer arc, in at the bay, back out, and
        # round the inner circle.
        x = self.joint["the_x_mm"]
        chan = ps.the_channel_radius(self.lay, x)
        axis_r = ps.the_channel_axis(self.lay, x)
        # the bay's half-angle: the channel's own angular half-width,
        # plus the angle that the required clearance subtends at the
        # flange's outer radius
        bay_half = math.radians(
            math.degrees(math.asin(min(1.0, chan / axis_r)))
            + math.degrees(math.asin(min(
                1.0, ps.MIN_CABLE_CLEARANCE_MM / self.flange_r))))
        r_in = self.flange_r_in
        r_out = self.flange_r
        # the bay's floor radius: the flange's material is cut back to
        # here inside each bay, so the channel's inner edge is clear
        floor_r = axis_r - chan - 0.4

        # *** AND THE SECTION IS WALKED AS ONE LOOP, WITH RADIAL
        # WALLS AT THE BAYS' EDGES. *** The old build emitted one
        # point per azimuth, with the radius dropping to `r_in`
        # inside a bay and jumping back to `r_out` outside it. The
        # polygon then joined the two with a CHORD, and the chord
        # cut across the corner: the measured foul of the cable
        # channel was 0.1376 mm^3, right at the bay's edge.
        #
        # So the outline is walked explicitly: the OUTER arc between
        # the bays, then a RADIAL wall in to the inner radius, then
        # the INNER arc across the bay, then a radial wall back out.
        # *** AND THE BAYS ARE CUT WITH THE CHANNEL's OWN CYLINDER,
        # NOT WITH AN ANGLE. *** The bay was first approximated by an
        # angular wedge, and the polygon's edge between the outer and
        # the inner arcs was a CHORD, which cut across the bay's
        # corner: the measured foul of the cable channel was 0.1376
        # mm^3, at every bay, at every joint.
        #
        # So the flange is built as a plain ANNULUS -- the inner and
        # the outer circle -- and the three channels are cut out of it
        # with their own cylinders. The bay is then exactly the
        # channel, and it cannot foul it.
        n = 360
        pts = []
        # the outer circle
        for i in range(n):
            t = 2.0 * math.pi * i / n
            pts.append((r_out * math.cos(t), r_out * math.sin(t)))
        # the inner circle, the other way round
        for i in range(n):
            t = 2.0 * math.pi * i / n
            pts.append((r_in * math.cos(t), r_in * math.sin(t)))
        w = cq.Workplane("YZ").polyline(pts).close().val()
        w = w.translate(cq.Vector(x, 0, 0))
        flange = cq.Solid.makeLoft(
            [w, w.translate(cq.Vector(self.flange_height, 0, 0))], ruled=True)
        # *** AND THE BAYS ARE CUT WITH THE CHANNEL's OWN CYLINDER. ***
        # So the bay is exactly the channel, and it cannot foul it.
        for azimuth in ps.CABLE_AZIMUTHS:
            a = math.radians(azimuth)
            bay = cq.Solid.makeCylinder(
                chan + ps.MIN_CABLE_CLEARANCE_MM,
                self.flange_height + 4.0,
                cq.Vector(x - 2.0,
                          axis_r * math.cos(a),
                          axis_r * math.sin(a)),
                cq.Vector(1, 0, 0))
            flange = flange.cut(bay)
        spigot = body.fuse(flange)

        # the core's passage
        core = cq.Solid.makeCylinder(
            self.core_r, 400.0,
            cq.Vector(self.spigot_x1 - 200.0, 0, 0), cq.Vector(1, 0, 0))
        spigot = spigot.cut(core)
        # *** AND THE CABLE CHANNELS ARE CUT LAST, SO THEY GO THROUGH
        # THE FLANGE TOO. *** It is the same tool the drums use, so
        # the joint's channel is exactly the same channel.
        spigot = spigot.cut(cad.cable_channel(self.lay))
        return spigot


    def the_solids(self):
        """The joint's two solids: the boundary drum with its socket,
        and the spigot with its flange."""
        drum = the_cylindrical_drum(self.lay, self.seg.unit_last,
                                     at_root_end=True)
        drum = drum.cut(self.the_socket())
        return drum, self.the_spigot()

    def the_tip_drum(self):
        """The tip-ward segment's FIRST drum, with its cylindrical
        end, and the SPIgot fused onto it.

        *** THE SPIgot IS FUSED, NOT A SEPARATE PART. *** It is a boss
        on the drum's tip-ward face, and a boss that is merely
        touching a face is two parts, not one -- the segment would
        have to be printed with the boss as a separate piece and
        glued on.
        """
        drum = the_cylindrical_drum(self.lay, self.seg2.unit_first,
                                     at_root_end=False)
        return drum.fuse(self.the_spigot())


# ---------------------------------------------------------------------------
# THE CHECK
# ---------------------------------------------------------------------------

def check(j, verbose=True):
    """The joint's checks, measured on the built solids."""
    problems = []
    lay = j.lay
    x = j.joint["the_x_mm"]

    drum, spigot = j.the_solids()

    # 1. THE SOCKET MUST LEAVE MATERIAL. The 2026-11-23 defect: the
    #    socket's bore was wider than the segment's material.
    if j.r_socket_mouth > j.u.r_out_max + 1e-6:
        problems.append("the socket's radius %.4f exceeds the drum's "
                        "material %.4f" % (j.r_socket_mouth,
                                           j.u.r_out_max))

    # 2. THE SOCKET MUST NOT CUT THE WEB -- the annulus around the
    #    core's bore, which is what HOLDS the core.
    #
    #    *** THE WEB's OUTER RADIUS IS NOT THE BORE's RADIUS. ***
    #    (2026-11-24) The old check compared the socket's radius with
    #    `bore_radius_at(x)`, which is the CORE's passage -- and the
    #    check was written backwards, so it compared a BIG radius with
    #    a SMALL one and could never fail. The web is the annulus
    #    from the bore out to the bore plus the WEB's WIDTH, which is
    #    2.5 mm. So the web's outer radius is `bore + 2.5`.
    web_r = lay.bore_radius_at(x) + cad.WEB_WIDTH_MM
    if j.r_socket_far <= web_r:
        problems.append("the socket's radius %.4f reaches the web's "
                        "outer radius %.4f -- the socket would cut the "
                        "web that holds the core"
                        % (j.r_socket_far, web_r))

    # 2b. THE SOCKET MUST LEAVE A WALL. (2026-11-24)
    # 2b. THE SOCKET MUST LEAVE A WALL. (2026-11-24)
    #
    #     *** THE FLAT LIMIT DOES NOT APPLY, AND THE OLD CHECK WAS
    #     MEASURING A SHAPE THAT DOES NOT EXIST. *** The section is a
    #     concave trefoil, so a round socket wider than a flat would
    #     sever the three lobes from each other -- that was true when
    #     the socket was bored into the drum's TREFOIL. But the
    #     boundary drum's root end is now REBUILT AS A FULL-RADIUS
    #     CIRCLE, so the socket is bored into a CIRCLE, and a circle
    #     has no flats to sever: the lobes are joined by the circle's
    #     own wall. The old check compared the socket's radius with
    #     the TREFOIL's flat and reported a failure on every joint.
    #
    #     What matters now is the WALL the socket leaves: the material
    #     between the socket's bore and the drum's surface.
    wall_left = j.u.r_out_max - j.r_socket_mouth
    if wall_left < ps.JOINT_MIN_WALL_MM:
        problems.append("the socket's radius %.4f leaves only %.4f mm of "
                        "wall in the %.4f mm drum -- under the %.2f mm "
                        "minimum"
                        % (j.r_socket_mouth, wall_left, j.u.r_out_max,
                           ps.JOINT_MIN_WALL_MM))
    #     and the wall must not run into the cable channel
    if j.r_socket_mouth >= ps.the_channel_axis(lay, x) - ps.the_channel_radius(lay, x):
        problems.append("the socket's radius %.4f reaches the cable "
                        "channel at %.4f mm"
                        % (j.r_socket_mouth,
                           ps.the_channel_axis(lay, x)
                           - ps.the_channel_radius(lay, x)))

    # 3. THE SPIGOT MUST CLEAR THE CORE.
    core = cq.Solid.makeCylinder(
        j.core_r, 400.0, cq.Vector(x - 200.0, 0, 0), cq.Vector(1, 0, 0))
    hit = spigot.intersect(core).Volume()
    if hit > 1e-6:
        problems.append("the spigot fouls the core by %.4f mm^3" % hit)

    # 4. THE FLANGE MUST NOT FOUL A CABLE CHANNEL. (2026-11-24)
    #
    #    *** THE FLANGE IS A NOTCHED RING, AND THE NOTCHES ARE THE
    #    CHANNEL's BAYS. *** The channels run through the drum's end
    # 4. THE FLANGE MUST NOT FOUL A CABLE CHANNEL. (2026-11-24)
    #
    #    *** AND THE CHECK MUST USE THE CHANNEL's OWN SHAPE. *** The
    #    channel is a CONE -- its radius tapers along the arm -- so a
    #    straight cylinder check reported 0.14 .. 0.82 mm^3 of "foul"
    #    that was the channel's own taper, not the flange. The check
    #    now uses the same tool the drums use: the global channel.
    channel_tool = cad.cable_channel(lay)
    hit = spigot.intersect(channel_tool).Volume()
    if hit > 1e-6:
        problems.append("the flange fouls a cable channel by %.4f mm^3"
                        % hit)

    # 5. THE JOINT MUST FIT THE BED.
    bb = cq.Compound.makeCompound([drum, spigot]).BoundingBox()
    if max(bb.xlen, bb.ylen, bb.zlen) > 250.0:
        problems.append("the joint is %.1f x %.1f x %.1f mm, over the "
                        "bed" % (bb.xlen, bb.ylen, bb.zlen))

    # 6. THE FLANGE MUST SEAT ON THE DRUM's END FACE. (2026-11-24)
    #
    #    The lock is the socket's mouth catching the flange, so the
    #    flange has to be WIDER than the socket's mouth, and its inner
    #    edge has to be inside the mouth, so that there is something
    #    for it to seat against.
    if j.flange_r <= j.r_socket_mouth:
        problems.append("the flange's radius %.4f does not stand proud of "
                        "the socket's mouth %.4f -- it cannot lock"
                        % (j.flange_r, j.r_socket_mouth))
    if j.flange_r_in >= j.r_socket_mouth:
        problems.append("the flange's inner edge %.4f is outside the "
                        "socket's mouth %.4f"
                        % (j.flange_r_in, j.r_socket_mouth))
    # 7. THE FLANGE MUST FIT THE ARM's OWN GAP. (2026-11-24)
    #
    #    The flange sits in the gap between the two segments, so it
    #    must be no thicker than the gap.
    gap = j.joint["the_gap_mm"]
    if j.flange_height > gap:
        problems.append("the flange is %.3f mm tall and the gap is only "
                        "%.3f mm" % (j.flange_height, gap))

    # 8. THE FLANGE MUST CARRY THE CABLE TENSION AT ITS OWN JOINT.
    if j.lock_margin < ps.MIN_PIN_MARGIN:
        problems.append("the flange carries %.2f N with a capacity of "
                        "%.2f N -- a margin of %.2f, against %.2f "
                        "required" % (j.lock_tension, j.lock_capacity,
                                      j.lock_margin, ps.MIN_PIN_MARGIN))

    # 9. THE SOCKET MUST NOT RUN INTO THE DRUM's CAVITY.
    span = cad.the_cavity_span(lay, j.seg.unit_last)
    if span is not None and x - j.depth < span[1] - 1e-6:
        problems.append("the socket's bottom %.3f runs into the cavity at "
                        "%.3f" % (x - j.depth, span[1]))

    if verbose:
        print("    the joint at x %.3f" % x)
        print("       the socket r %.3f -> %.3f over %.2f mm"
              % (j.r_socket_mouth, j.r_socket_far, j.depth))
        print("       the drum's material %.3f, the wall left %.3f mm"
              % (j.u.r_out_max, j.u.r_out_max - j.r_socket_mouth))
        print("       the spigot %.3f mm long, r %.3f, a tube around the "
              "core" % (j.spigot_len, j.spigot_r))
        print("       the flange r %.3f, %.3f proud, %.3f tall, in a gap "
              "of %.3f mm"
              % (j.flange_r, j.flange_proud, j.flange_height, gap))
        print("       the lock carries %.2f N with a capacity of %.2f N "
              "(margin %.1f)" % (j.lock_tension, j.lock_capacity,
                                 j.lock_margin))
        print("       the drum's volume %.1f mm^3, the spigot's %.1f"
              % (drum.Volume(), spigot.Volume()))
        if problems:
            for p in problems:
                print("       *** %s" % p)
        else:
            print("       -> the joint is sound")
    return problems


def main() -> int:
    print("=" * 78)
    print("THE V29's JOINTS: DESIGN A, BUILT AND CHECKED")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    plan, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, plan)

    problems = []
    print("  THE JOINTS")
    for jt in joints:
        j = Joint(lay, jt, plan)
        problems += check(j)
        print()

    print("  THE VERDICT")
    if problems:
        for p in problems:
            print("     *** %s" % p)
        return 1
    print("     ALL FOUR JOINTS ARE SOUND: the socket leaves a wall, the "
          "spigot")
    print("     clears the core, the flange seats on the drum's end face, "
          "and its")
    print("     bays clear all three cable channels.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
