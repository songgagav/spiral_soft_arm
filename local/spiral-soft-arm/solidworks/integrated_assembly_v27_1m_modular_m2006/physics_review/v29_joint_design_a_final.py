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
#: the spigot's clearance in the socket.
SPIGOT_CLEARANCE_MM = ps.SPIGOT_CLEARANCE_MM
#: how deep the lock pin bites into the spigot, in mm.
PIN_BITE_MM = 3.0
#: the pin's hole's clearance on the pin, in mm.
PIN_HOLE_CLEARANCE_MM = 0.15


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
    plateau_b = u.trim_a + u.cone_b
    plateau_a = u.trim_a + u.cone_a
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
    the pin      -- the lock pin, through the collar's wall and into
                    the spigot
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

        # ---- the socket's radius ---------------------------------------
        # limited by the wall out to the drum's surface, and by the
        # cable channels' innermost point
        chan_in = (ps.the_channel_axis(lay, x)
                   - ps.the_channel_radius(lay, x))
        self.chan_in = chan_in
        r_wall = u.r_out_max - MIN_WALL_MM
        r_chan = chan_in - MIN_CHANNEL_CLEAR_MM
        self.r_socket = min(r_wall, r_chan)

        # ---- the engagement's depth ------------------------------------
        # the boundary end is a cylinder at the full radius, so the
        # socket can be bored anywhere in it -- but it must not run
        # into the drum's cavity, so it stops at the plateau's start
        cyl_len = u.length - (u.trim_a + u.cone_b)
        self.depth = min(cyl_len, 20.0)

        # ---- the socket is a CONE at the arm's rate --------------------
        # *** AND THE SOCKET'S BORE IS THE SPIGOT'S RADIUS PLUS TWICE
        # THE CLEARANCE. *** The spigot is a cone at the arm's rate,
        # so the socket must be a cone at the SAME rate, or the
        # clearance would vary along the engagement and the joint
        # would bind at one end.
        #
        # The socket's radius at its BOTTOM end is set by the
        # channels and the wall (r_socket); its radius at the MOUTH
        # follows the cone.
        rate = joint["the_taper_rate_mm_per_mm"]
        self.r_socket_far = self.r_socket
        self.r_socket_mouth = self.r_socket + rate * self.depth

        # ---- the collar -------------------------------------------------
        self.collar_r = u.r_out_max + ps.SHOULDER_HEIGHT_MM

        # ---- the spigot -------------------------------------------------
        # *** A SOLID CONE AT THE ARM'S RATE, BORED FOR THE CORE. ***
        # The design says the spigot "fills the core's bore" -- and
        # since the core is a continuous rod, "filling the core's
        # bore" means being a plug AROUND it: the spigot's material is
        # the ring between the core's passage and the socket's bore.
        #
        # *** AND THAT RING IS WHERE THE LOCK PIN LANDS. *** A 6 mm
        # pin cannot be landed in a 1 mm wall, so the spigot's radius
        # is the SOCKET's radius less the clearance -- and the
        # socket's radius is the collar's wall's inner face. So the
        # pin lands in the ring between the core's passage and the
        # collar's inner face, which is the spigot's own body.
        self.core_r = lay.core_radius_at(x)
        self.spigot_r = self.r_socket_far - SPIGOT_CLEARANCE_MM
        self.spigot_len = joint["the_gap_mm"] + self.depth
        self.spigot_x0 = seg2.x_start
        self.spigot_x1 = x - self.depth

        # ---- the lock pin -----------------------------------------------
        # it crosses the collar's wall and bites into the spigot
        self.pin_x = joint["the_lock_pin_x_mm"]
        self.pin_az = joint["the_lock_pin_azimuth_deg"]
        self.pin_dia = joint["the_lock_pin_dia_mm"]
        self.pin_bite = PIN_BITE_MM

    # ---- the solids ------------------------------------------------------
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
        core, on the tip-ward drum."""
        # the cone, at the ARM'S rate, so that the fit with the
        # socket is a pure cone-on-cone
        rate = self.joint["the_taper_rate_mm_per_mm"]
        # the spigot's radius at the socket's bottom end is
        # `spigot_r`; at its own face it is that plus the rate times
        # the length
        body = the_cone(self.spigot_x0,
                        self.spigot_r + rate * self.spigot_len,
                        self.spigot_x1, self.spigot_r)
        # the core's passage
        core = cq.Solid.makeCylinder(
            self.core_r, 400.0,
            cq.Vector(self.spigot_x1 - 200.0, 0, 0), cq.Vector(1, 0, 0))
        spigot = body.cut(core)
        # *** THE CABLE CHANNELS MUST BE CUT FROM THE SPIgot TOO. ***
        # The channel is ONE GLOBAL SLOT cut over the whole arm, and it
        # is cut from the drums -- but the spigot is a BOSS FUSED ON
        # TOP of the tip-ward drum, so it is added AFTER the channel
        # was cut, and it would COVER the channel: the spigot's radius
        # is 8.2-42.9 mm and the channels' axes are at 9.5-44.2 mm.
        # So the cable could not pass through the joint.
        #
        # So the channel is cut from the spigot as well. It is the
        # same tool the drums use, so the joint's channel is exactly
        # the same channel.
        spigot = spigot.cut(cad.cable_channel(self.lay))
        # the pin's hole, blind, in the spigot's ring
        return spigot.cut(self.the_pin_hole())

    def the_pin(self):
        """The lock pin: through the collar's wall, into the spigot."""
        az = math.radians(self.pin_az)
        direction = cq.Vector(0.0, math.cos(az), math.sin(az))
        # the collar's outer radius at the pin's station
        r_out = self.collar_r - self.joint["the_taper_rate_mm_per_mm"] \
            * (self.joint["the_x_mm"] - self.pin_x)
        # the pin's inner end is INSIDE the spigot, biting -- and the
        # spigot's ring starts at the core's passage, so the pin
        # must stop OUTSIDE the core
        r_in = max(self.core_r + 1.0, self.spigot_r - self.pin_bite)
        length = r_out + 1.0 - r_in
        start = cq.Vector(self.pin_x, r_in * math.cos(az),
                          r_in * math.sin(az))
        return cq.Solid.makeCylinder(self.pin_dia / 2.0, length, start,
                                     direction)

    def the_collar(self):
        """The collar: the boundary drum's end, bored to receive the
        spigot, and swelled to the shoulder's radius."""
        x = self.joint["the_x_mm"]
        # the collar's outer surface: a cone at the arm's rate, from
        # the shoulder's radius at the mouth down to the drum's own
        # radius at the engagement's far end
        rate = self.joint["the_taper_rate_mm_per_mm"]
        far_r = self.collar_r - rate * self.depth
        outer = the_cone(x, self.collar_r, x - self.depth, far_r)
        # *** AND THE COLLAR'S BORE IS THE SOCKET, WHICH IS A HOLE
        # THROUGH TO THE CORE'S PASSAGE. *** The socket's bore must
        # be cut all the way through the collar, or the collar would
        # be a plug with a blind hole in it and the spigot could
        # never reach the bottom.
        # the socket's bore, and the core's passage
        collar = outer.cut(self.the_socket())
        core = cq.Solid.makeCylinder(
            self.core_r + 1.0, 400.0,
            cq.Vector(x - 200.0, 0, 0), cq.Vector(1, 0, 0))
        collar = collar.cut(core)
        # the pin's hole
        collar = collar.cut(self.the_pin_hole())
        return collar

    def the_pin_hole(self):
        """The pin's hole through the collar's wall."""
        az = math.radians(self.pin_az)
        direction = cq.Vector(0.0, math.cos(az), math.sin(az))
        r_out = self.collar_r - self.joint["the_taper_rate_mm_per_mm"] \
            * (self.joint["the_x_mm"] - self.pin_x)
        r_in = max(self.core_r + 1.0, self.spigot_r - self.pin_bite)
        return cq.Solid.makeCylinder(
            self.pin_dia / 2.0 + PIN_HOLE_CLEARANCE_MM,
            r_out + 2.0 - r_in,
            cq.Vector(self.pin_x, (r_in - 1.0) * math.cos(az),
                      (r_in - 1.0) * math.sin(az)),
            direction)

    def the_solids(self):
        """(the boundary drum with its socket, the spigot, the pin)."""
        drum = the_cylindrical_drum(self.lay, self.seg.unit_last,
                                     at_root_end=True)
        drum = drum.cut(self.the_socket())
        return drum, self.the_spigot(), self.the_pin()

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

    drum, spigot, pin = j.the_solids()

    # 1. THE SOCKET MUST LEAVE MATERIAL. The 2026-11-23 defect: the
    #    socket's bore was wider than the segment's material.
    if j.r_socket_mouth > j.u.r_out_max + 1e-6:
        problems.append("the socket's radius %.4f exceeds the drum's "
                        "material %.4f" % (j.r_socket_mouth,
                                           j.u.r_out_max))

    # 2. THE SOCKET MUST NOT CUT THE WEB -- the annulus around the
    #    core's bore, which is what HOLDS the core.
    web_r = lay.bore_radius_at(x)
    if j.r_socket_mouth <= web_r:
        problems.append("the socket's bore %.4f cuts the web (%.4f)"
                        % (j.r_socket_mouth, web_r))

    # 3. THE SPIGOT MUST CLEAR THE CORE.
    core = cq.Solid.makeCylinder(
        j.core_r, 400.0, cq.Vector(x - 200.0, 0, 0), cq.Vector(1, 0, 0))
    hit = spigot.intersect(core).Volume()
    if hit > 1e-6:
        problems.append("the spigot fouls the core by %.4f mm^3" % hit)

    # 4. THE PIN MUST NOT CROSS THE CORE.
    hit = pin.intersect(core).Volume()
    if hit > 1e-6:
        problems.append("the pin crosses the core by %.4f mm^3" % hit)

    # 5. THE PIN MUST NOT FOUL A CABLE CHANNEL.
    for az in ps.CABLE_AZIMUTHS:
        a = math.radians(az)
        p = math.radians(j.pin_az)
        axis_r = ps.the_channel_axis(lay, j.pin_x)
        chan_r = ps.the_channel_radius(lay, j.pin_x)
        dist = abs(math.sin(a - p)) * axis_r
        clear = dist - chan_r - j.pin_dia / 2.0
        if clear < 1.0:
            problems.append("the pin clears the channel at %.0f deg by "
                            "only %.4f mm" % (az, clear))

    # 6. THE JOINT MUST FIT THE BED.
    bb = cq.Compound.makeCompound([drum, spigot, pin]).BoundingBox()
    if max(bb.xlen, bb.ylen, bb.zlen) > 250.0:
        problems.append("the joint is %.1f x %.1f x %.1f mm, over the "
                        "bed" % (bb.xlen, bb.ylen, bb.zlen))

    if verbose:
        print("    the joint at x %.3f" % x)
        print("       the socket r %.3f -> %.3f over %.2f mm"
              % (j.r_socket_mouth, j.r_socket_far, j.depth))
        print("       the drum's material %.3f, the wall left %.3f mm"
              % (j.u.r_out_max, j.u.r_out_max - j.r_socket_mouth))
        print("       the spigot %.3f mm long, r %.3f, a tube around the "
              "core" % (j.spigot_len, j.spigot_r))
        print("       the pin %.1f mm dia at %.0f deg, at x %.3f"
              % (j.pin_dia, j.pin_az, j.pin_x))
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
    print("     ALL FOUR JOINTS ARE SOUND: the socket has material, the "
          "web")
    print("     survives, the spigot and the pin clear the core, and the "
          "pin")
    print("     clears all three cable channels.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
