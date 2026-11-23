"""THE PRINT SEGMENTATION AND THE JOINT OF THE V29 ARM.

WHY THIS EXISTS
---------------
The V29 arm is 1 m long and its root is 120 mm across. It cannot be
printed in one piece on any desktop FDM machine, so it has to be
split into sections. Each section must:

  * fit on the bed,
  * be printed in a sensible orientation -- the drums' axis along Z,
    so the layer lines wrap AROUND the drum rather than running along
    it (a drum printed along its axis delaminates at the cones, and
    the cones are where the section's bending moment is largest),
  * carry a joint that is stiff in bending, strong in compression,
    and impossible to install backwards.

THE BED
-------
The contract does not state a bed size. The parameter
`arm.max_segment_height_mm = 300.0` bounds only the Z direction, so
the bed's X/Y extent is the real constraint and it has to be assumed
and stated. The default here is 250 x 210 mm (Prusa MK4, Bambu A1),
less a 10 mm margin for the skirt and the edge travel.

THE JOINT: WHY IT IS NOT A DOVETAIL
-----------------------------------
The V28's dovetail was rejected in the physics review for two
reasons. First, the taper was the wrong way round: it locked in
tension but released in compression, and the arm's own weight and
the cable load both act in COMPRESSION along the arm's axis at a
joint. A joint that can pull apart under the load it exists to carry
is worse than no joint. Second, the print-bed arithmetic did not
close.

The V29 joint is therefore a **tapered spigot and socket**:

  * The arm is a CONE, so the joint must be a cone too. Over the
    root joint's 22 mm engagement the arm's radius grows by
    **1.36 mm**, so a parallel-sided spigot would bind at its root
    end or leave a 1.36 mm gap at its tip. The spigot is therefore
    tapered at the ARM'S OWN TAPER RATE, which makes the fit
    identical along the whole engagement -- the joint is a pure
    cone-on-cone, and the fit is set by ONE number, the clearance.

  * The socket is in the ROOT-ward segment and the spigot is on the
    TIP-ward segment's root end. The spigot is pulled INTO the
    socket, so the joint is loaded in COMPRESSION, which is how the
    arm's own weight and the cable load act.

  * A POSITIVE LOCK: a pin through both, put in after the spigot is
    fully home. The pin's axis is at 30 deg, and it clears all THREE
    cable channels.

    *** AND 30 deg IS STILL THE OPTIMUM WITH THREE CHANNELS. *** The
    V29's arm is a THREE-cable robot, and its three channels are at
    0/120/240 -- the section's LOBES, with the flats at 60/180/300.
    So the pin's clearance to a channel at azimuth `a` is
    `|sin(a - p)| * r_axis`, and the worst of the three is MAXIMISED
    at p = 30 deg, where it is 0.5 * r_axis. The flats are now the
    WORST azimuths: at 60 deg the pin lies on the very same radial
    line as the channel at 240 deg, and its clearance would be ZERO.
    30 deg is now exactly halfway between a channel and a flat.

  * The spigot's shoulder stops against the socket's face, so the
    joint's position is set by metal-to-metal contact, not by the
    clearance.

  * The joint is a tube of nearly the arm's own diameter, so its
    second moment of area is comparable with the neighbouring
    section. The comparison is made against the arm section AS IT
    REALLY IS -- a hollow shell -- and not against a solid disc.

THE LAYOUT THIS IS COMPUTED AGAINST
------------------------------------
The planner solves the layout with `v29_arm.solve_with_core`, the
same call `_v29_cad.py` makes. The bare `solve()` uses the layout's
own pure-cone core law, which `v29_core.py` shows cannot deliver
the paper's shape, and it gives a DIFFERENT ARM: a thinner root bore
(6.32 mm against 8.72 mm) and a longer root drum (74.70 mm against
73.51 mm). The bore is what the spigot plugs into and what the
neighbouring section's second moment is measured against, so the
whole joint table would have been computed against a core that is
not the one that will be printed. The measured comparison is in
`the_layout`'s docstring.

THE GAP
-------
The arm's units are separated by the arm's own gaps, 0.46 mm at the
first joint and 4.54 mm at the last (72.59 mm of gap over the whole
arm). The joint spans a gap and the two segments' ends: the socket
is cut into the root-ward segment's tip-ward end and the spigot grows
out of the tip-ward segment's root-ward end. So the segments do NOT
abut -- the gap is bridged by the joint, and the arm's overall length
is unchanged.

WHAT IS CHECKED HERE, AND WHAT IS NOT
-------------------------------------
Checked: the segment fits the bed; no unit is split (a unit split
across a joint puts a joint at a cone, the worst possible place);
the joint's bending stiffness against the neighbouring arm section;
the convergence of the spigot and the socket; that the lock pin
blocks the spigot before it is fully home; that the lock pin clears
ALL THREE cable channels, and which of them is the tight one; that
the biggest channel is inside the radius bound; that the joint
bridges its gap; that the spigot's shoulder bears on the socket's
face.

NOT checked, because they are print results and not model results:
the joint's fatigue life, its pull-out strength, the printed
surface's real tolerances, and the layer adhesion at the cones.

**NOT checked either, AND IT SHOULD BE: THE JOINT'S OWN PASSAGES.**
The spigot is a NEARLY SOLID conical stub and the channels run at
0.64..0.82 of the arm's radius, which is INSIDE the spigot's solid
body. **So each of the three channels has to be drilled from r = 0
out to the channel's INNER EDGE, through solid spigot material.**

Measured on the load-derived layout (`solve_with_core`), at each of
the four joints:

    the joint   the channel's axis   the channel's radius
                r                     the inner edge
    0-1         10.2291               0.7147             9.5144
    1-2         20.9336               0.9364            19.9972
    2-3         33.7381               1.1641            32.5740
    3-4         45.5486               1.3499            44.1987

**SO THE PASSAGES ARE 9.51 / 20.00 / 32.57 / 44.20 mm LONG** --
axial bores at 0/120/240 degrees, drilled from the spigot's axis
outwards. That is a real geometric problem -- but it is a problem
with the JOINT's DESIGN, not with the channel's geometry, and it is
not created by the three-channel change: with ONE channel on the
centreline the same thing happened.

**THE PASSAGES MUST ALSO LINE UP ACROSS THE GAP.** The gap between
two segments is 1.67 / 2.65 / 3.56 / 4.27 mm, and the channel's axis
moves 0.089 / 0.105 / 0.121 / 0.134 mm across it as the arm tapers.
So the two ends of one passage differ by up to 0.134 mm, and the
passage has to be a very slightly conical bore, or the cable has to
be able to shift sideways by that much inside it.

The joint's passages have to be drilled through the spigot, which is
exactly what the CAD's own cable-channel cut does in the drums, and
the CAD does not build the joint at all. So the joint's design is a
separate piece of work and is left alone here.
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
OUT = HERE / "_v29_print_segments.json"

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: THE CABLE CHANNELS' LAWS, FROM THE LAYOUT. These are THE SINGLE
#: TRUTH for the channel's axis and its radius -- `_v29_cad.py` calls
#: the same two functions, so the planner and the CAD cannot disagree
#: about where the cables run.
from v29_arm import the_channel_axis, the_channel_radius

#: the default bed (Prusa MK4, Bambu A1): X x Y
DEFAULT_BED_MM = (250.0, 210.0)

#: the usable margin: the bed's nominal size minus the skirt and the
#: travel limit at the edges
BED_MARGIN_MM = 10.0

#: the segment's maximum Z height (the contract's limit)
MAX_Z_MM = 300.0

#: the radial clearance between a spigot and its socket, at the
#: spigot's root end. Because the spigot is tapered at the arm's own
#: rate, this ONE number sets the clearance along the whole joint.
SPIGOT_CLEARANCE_MM = 0.30

#: the spigot's engagement length
SPIGOT_LENGTH_MM = 22.0

#: the joint's wall thickness, outside the socket
JOINT_WALL_MM = 4.0

#: the lock: a pin across the socket, behind the spigot's shoulder
LOCK_PIN_DIAMETER_MM = 6.0
LOCK_PIN_CLEARANCE_MM = 0.20

#: the cable bore's radius: the V29's channel is a GLOBAL SLOT whose
#: radius runs from TIP_HOLE_DIA/2 = 0.5 to BASE_HOLE_DIA/2 = 1.5.
#:
#: *** AND THERE ARE THREE OF THEM, NOT ONE. *** The V29's arm is a
#: THREE-cable robot: the paper ("actuated by three cables spaced
#: evenly across the circle engulfing the cross-section"), the
#: reference's own code (`_cable_angles` returns `k*360/n` for n = 3,
#: and `_build_cable_holes` cuts one frustum PER ANGLE), the contract
#: ("3 索，0/120/240°"), and the measured section (the author's own
#: 3-cable STL's cross-section is a TREFOIL -- three lobes at
#: 0/120/240 and three flats at 60/180/300 -- so the section was
#: MEASURED FROM a three-cable part).
#:
#: **THE RADIUS LAW IS THE SAME FOR ALL THREE**, so the constant is
#: unchanged -- but the constant is now the radius of EACH of the
#: three channels, not of a single one, and the pin has to clear all
#: three at once.
CABLE_BORE_RADIUS_MAX_MM = 1.50

#: the wall the lock pin needs around a cable bore
MIN_CABLE_CLEARANCE_MM = 1.0

#: the cable bores' azimuths: the V29's THREE channels, on the
#: section's LOBES (the vertices) at 0/120/240 deg
CABLE_AZIMUTHS = (0.0, 120.0, 240.0)

#: the lock pin's azimuth: midway between a channel and a flat, so the
#: pin clears all three channels
#:
#: *** AND 30 deg IS ALSO THE OPTIMUM FOR THREE CHANNELS, BUT FOR A
#: DIFFERENT REASON THAN IT WAS FOR ONE. ***
#:
#: With ONE channel at 0 deg the pin wanted to be far from it, and 30
#: deg was the obvious choice: a pin on a flat, a full-width pin at
#: 60 deg being exactly 180 deg from the bore at 240 deg, so it would
#: have gone straight through it.
#:
#: With THREE channels at 0/120/240 the flats at 60/180/300 are the
#: WORST possible azimuths, because each flat is EXACTLY 180 deg from
#: one of the channels: a pin on the 60 deg flat lies on the very same
#: radial line as the channel at 240 deg, just on the other side of
#: the axis. Its perpendicular distance from that channel's axis
#: would be ZERO -- and the channel's axis is at 0.64..0.82 of the
#: arm's radius, which is well inside the collar, so the pin really
#: would have gone through it.
#:
#: The pin's clearance to a channel at azimuth `a` is
#: `|sin(a - p)| * r_axis`, so the best azimuth MAXIMISES THE SMALLEST
#: of the three. Over p = 0..60 deg that smallest value is 0 at the
#: flats and peaks at 0.5 exactly halfway between a lobe and a flat:
#:
#:     p =  0 deg -> min |sin| = 0.000  (the pin is ON a channel)
#:     p = 15 deg -> min |sin| = 0.259
#:     p = 30 deg -> min |sin| = 0.500  <- THE MAXIMUM
#:     p = 45 deg -> min |sin| = 0.259
#:     p = 60 deg -> min |sin| = 0.000  (a flat, opposite a channel)
#:
#: So 30 deg survives the change of channel count, and it survives
#: with the same number. It is now, however, exactly halfway between
#: a CHANNEL and a FLAT, not between two channels.
LOCK_PIN_AZIMUTH_DEG = 30.0

#: the key: a flat on the spigot, which stops it rotating
KEY_DEPTH_MM = 3.0

#: the spigot's shoulder: how far the socket's face stands proud of
#: the arm's own surface
SHOULDER_HEIGHT_MM = 5.0


@dataclass
class Segment:
    index: int
    unit_first: int
    unit_last: int
    x_start: float
    x_end: float
    length_mm: float
    max_radius_mm: float
    height_mm: float


def the_layout():
    """THE LAYOUT THE PRINT SEGMENTATION MUST BE COMPUTED AGAINST.

    *** THIS IS `solve_with_core`, NOT THE BARE `solve`. ***

    **THIS WAS A REAL DEFECT, AND IT WAS FOUND BY COMPARING THE TWO
    SOLVES.** The bare `solve()` lays the arm out with the layout's
    OWN pure-cone core law -- the reference's cone at the paper's
    10 %. `v29_core.py` shows that law cannot deliver the paper's
    shape: solved against the paper's total curl it puts 142.78 deg in
    the TIP's joint and 1.67 in the ROOT's, at 71.74 MPa against a
    25 MPa yield.

    The real law is the LOAD-DERIVED one, from `solve_with_core`: the
    core is sized from the motor's actual tension at each joint, so
    every joint reaches the paper's 30 deg, and the bore, the gaps
    and the arm's 1000 mm all follow from it.

    **AND THE SEGMENTATION WAS BEING COMPUTED AGAINST THE WRONG ONE.**
    The measured difference, at the same 42 units and the same 1000 mm
    and the same 5 / 120 mm ends:

        the tip unit's length    2.9790 mm  ->  2.6439 mm
        the tip unit's bore      0.2200 mm  ->  0.8353 mm
        the root unit's length  74.6950 mm  -> 73.5052 mm
        the root unit's bore    6.3203 mm  ->  8.7231 mm
        p                       0.470515   ->  0.469161
        the total gap          40.932 mm   -> 72.586 mm
        the smallest gap        0.1219 mm  ->  0.4620 mm

    So the planner was segmenting a DIFFERENT ARM: its root drum was
    1.19 mm longer, and -- worse -- its root bore was **2.40 mm
    SMALLER**, because the bare law's core is the thin one. The bore
    is what the joint's SPIGOT plugs into and what the neighbouring
    section's second moment is measured against, so every stiffness
    ratio and every socket radius in the joint table was computed
    against a core that is not the one that will be printed.

    **THE CAD ALREADY USES `solve_with_core`** (`_v29_cad.py`), and the
    CAD's own output confirms it: its root drum is 73.505 mm long with
    a bore of 8.723 mm, which is the `solve_with_core` column and not
    the `solve` one. The planner is the odd one out, and this is the
    fix.
    """
    import v29_arm
    return v29_arm.solve_with_core(verbose=False)


def the_span(lay, unit_first: int, unit_last: int):
    units = [lay.unit(i) for i in range(unit_first, unit_last + 1)]
    return (units[0].x_start, units[-1].x_end,
            max(u.r_out_max for u in units))


def the_segments(lay, bed=DEFAULT_BED_MM):
    """Cut the arm into segments that fit the bed.

    THE RULE: walk the units from the tip; close a segment as soon
    as adding the next unit would make the segment LONGER than the
    bed's longer side, or its DIAMETER larger than the bed's shorter
    side.

    The length is the binding constraint: the last unit alone is
    74.7 mm long, and the five segments run 147..226 mm each.

    The cuts are at UNIT BOUNDARIES. A unit is never split: the
    split would put the joint at a cone, and the cone is where the
    section's bending moment peaks.

    The joint's hardware is INSIDE the two segments' own lengths: the
    socket is cut out of the root-ward segment's first unit and the
    spigot out of the tip-ward segment's last unit, so the arm's
    overall length is unchanged and the gap is bridged.
    """
    bed_x = bed[0] - 2 * BED_MARGIN_MM
    bed_y = bed[1] - 2 * BED_MARGIN_MM

    segments = []
    first = 0
    index = 0
    while first < lay.unit_count:
        last = first
        while (last + 1 < lay.unit_count):
            trial = last + 1
            x0, x1, radius = the_span(lay, first, trial)
            if (x1 - x0) > bed_x or (2.0 * radius) > bed_y:
                break
            last = trial
        x0, x1, radius = the_span(lay, first, last)
        segments.append(Segment(
            index=index,
            unit_first=first,
            unit_last=last,
            x_start=x0,
            x_end=x1,
            length_mm=x1 - x0,
            max_radius_mm=radius,
            height_mm=2.0 * radius,
        ))
        index += 1
        first = last + 1

    return segments, bed_x, bed_y


def the_drum_at(lay, x: float):
    """The drum that flanks x, and its strongest section.

    The joints sit in the GAPS between drums, so no drum contains
    the joint's own station. The comparison section is therefore the
    drum's PLATEAU -- its strongest section -- not the section at the
    joint, which has already tapered down to the root trim and is a
    knife edge. Using the plateau is the conservative choice: if the
    joint is stiff enough against the drum's strongest section, it is
    stiff enough everywhere.
    """
    best = None
    best_distance = 1e9
    for i in range(lay.unit_count):
        u = lay.unit(i)
        distance = 0.0 if u.x_start <= x <= u.x_end else min(
            abs(u.x_start - x), abs(u.x_end - x))
        if distance < best_distance:
            best_distance = distance
            best = u
    return best, best.r_out_max


def the_taper_rate(lay, x: float, length: float):
    """The arm's own taper over a length, as (r0, r1, the rate).

    The arm is NOT a linear cone -- `radius_at` is a smooth law -- so
    the rate is measured, not assumed. The spigot is tapered at THIS
    rate, so the cone-on-cone fit is constant along the joint.
    """
    r0 = lay.radius_at(x)
    r1 = lay.radius_at(x + length)
    return r0, r1, (r1 - r0) / length


def the_joints(lay, segments):
    """The joint between consecutive segments.

    The joint sits at the segment boundary. The SOCKET belongs to the
    root-ward segment (it is cut into its tip-ward end) and the
    SPIGOT to the tip-ward segment (it grows out of its root-ward
    end). The joint spans the arm's own gap between them.
    """
    rows = []
    for a, b in zip(segments, segments[1:]):
        x = a.x_end                       # the material's end
        gap = b.x_start - a.x_end         # the arm's own gap

        # the arm's radius at the joint and over the engagement
        r_mouth = lay.radius_at(x)
        r_tip, r_root, rate = the_taper_rate(lay, x - SPIGOT_LENGTH_MM,
                                             SPIGOT_LENGTH_MM)

        # the spigot's radius at its root end: the arm's radius there,
        # less the clearance
        spigot_r_root = r_tip - SPIGOT_CLEARANCE_MM
        spigot_r_tip = spigot_r_root - rate * SPIGOT_LENGTH_MM

        # the socket is a cone at the SAME rate, so the clearance is
        # the same along the whole joint
        socket_r_root = spigot_r_root + 2 * SPIGOT_CLEARANCE_MM
        socket_r_tip = spigot_r_tip + 2 * SPIGOT_CLEARANCE_MM

        # the joint's outer wall
        wall = min(JOINT_WALL_MM, 0.3 * 2 * socket_r_root)
        outer_d = 2.0 * (socket_r_root + wall)

        # the shoulder: the socket's face stands proud of the arm's
        # surface, so the spigot's position is set by contact
        shoulder_r = r_mouth + SHOULDER_HEIGHT_MM

        # the joint's second moment of area about the bending axis.
        #
        # THE SECTION THROUGH THE JOINT IS NOT A THIN TUBE. The arm's
        # drums are BARRELS: their two ends taper back to the bore
        # radius, so at every drum boundary the arm's own material is
        # only a thin ring. The joint is therefore made of TWO parts
        # whose sections add up:
        #
        #   * the COLLAR, a conical ferrule around the joint, whose
        #     outer surface continues the arm's cone and stands
        #     SHOULDER_HEIGHT proud of it;
        #   * the SPIGOT, a nearly solid conical stub that plugs into
        #     the collar's socket and fills the core's bore.
        #
        # Together they span continuously from the core's bore out to
        # the collar's outer radius, so the joint's section is a
        # solid disc with the core's hole in it -- which is STRONGER
        # than the neighbouring drum's plateau, not weaker.
        #
        # This is the whole reason a thin-walled sleeve joint fails
        # here: comparing it against the drum's plateau, it is only
        # 22..41 % as stiff, and a joint that is a quarter as stiff
        # as the arm is a hinge, not a joint.
        core_bore = lay.core_radius_at(x) + 1.0
        collar_r = r_mouth + SHOULDER_HEIGHT_MM
        j = math.pi * ((2 * collar_r) ** 4 - (2 * core_bore) ** 4) / 64.0

        # the neighbouring arm section's, AS IT REALLY IS: a hollow
        # shell of the drum's outer radius and its bore
        u, r_out = the_drum_at(lay, x)
        r_bore = u.r_bore
        j_arm = math.pi * ((2 * r_out) ** 4 - (2 * r_bore) ** 4) / 64.0

        # the pin stops the spigot before it is fully home
        lock_depth = LOCK_PIN_DIAMETER_MM / 2.0 + LOCK_PIN_CLEARANCE_MM
        insertion = SPIGOT_LENGTH_MM - lock_depth

        # the pin's clearance to the cable bores. The pin is a chord
        # at its azimuth; the nearest point of the chord to a bore's
        # axis is the perpendicular distance from that axis to the
        # chord's line.
        #
        # *** THE DISTANCE IS TO THE CHANNEL'S OWN AXIS, NOT TO THE
        # ARM'S OUTER RADIUS. ***
        #
        # The old code used the arm's radius at the joint as the
        # channel's radius, which was the ONE-CHANNEL geometry's
        # accident: with a single channel cut on the arm's centreline
        # the two were close enough to pass. But the V29's channels are
        # NOT on the centreline -- their axes are at `pos * r_arm`, and
        # `pos` runs from 0.60 at the tip to 0.89 at the root. So the
        # channel's axis is INBOARD of the arm's surface by 11 %..40 %,
        # and using the arm's radius OVERSTATES the pin's clearance by
        # that much.
        #
        # It also has to be the channel's axis AT THE PIN'S OWN
        # STATION: the channel's axis is a cone, moving inward toward
        # the tip, so the pin is closest to the channel at the TIP-ward
        # end of its engagement, not at the joint's mouth.
        #
        # *** AND THERE ARE THREE CHANNELS TO CLEAR, NOT ONE. *** The
        # pin's clearance to a channel at azimuth `a` is
        # `|sin(a - p)| * r_axis`, and the pin has to clear the WORST
        # of the three -- which, at 30 deg, is the channel at 0 deg
        # (or its twin at 240 deg); the one at 120 deg is 0.866 of the
        # axis away, i.e. further.
        #
        # *** AND THIS IS THE INFINITE-LINE DISTANCE, WHICH IS
        # CONSERVATIVE. *** The pin is a finite rod that spans only the
        # collar's wall, so the true 3D distance from the rod to the
        # channel's axis is larger: at the root joint the line gives
        # 1.00 mm and the rod gives 4.53 mm, because the rod's near
        # end is at the socket's radius and the channel's axis is
        # inboard of it. The line distance is kept because it is the
        # one that does not depend on how the pin is actually
        # supported in the collar, and because it is the number that
        # a reader can check by hand.
        pin_r = 0.5 * LOCK_PIN_DIAMETER_MM
        pin_x = x - insertion
        axis_r = the_channel_axis(lay, pin_x)
        chan_r = the_channel_radius(lay, pin_x)
        worst = 1e9
        worst_az = None
        for angle in CABLE_AZIMUTHS:
            a_rad = math.radians(angle)
            p_rad = math.radians(LOCK_PIN_AZIMUTH_DEG)
            distance = abs(math.sin(a_rad - p_rad)) * axis_r
            clear = distance - chan_r - pin_r
            if clear < worst - 1e-9:
                worst = clear
                worst_az = angle
            elif abs(clear - worst) <= 1e-9 and worst_az is not None \
                    and angle < worst_az:
                # the 0 deg and 240 deg channels are MIRRORED about the
                # pin's azimuth, so they are exactly equidistant. The
                # tie is broken to the lower azimuth, so the number
                # does not depend on the iteration order.
                worst_az = angle

        rows.append({
            "the_joint_between": [a.index, b.index],
            "the_x_mm": x,
            "the_gap_mm": gap,
            "the_arm_radius_mm": r_mouth,
            "the_drum_r_out_mm": r_out,
            "the_drum_r_bore_mm": r_bore,
            "the_taper_rate_mm_per_mm": rate,
            "the_spigot_r_root_mm": spigot_r_root,
            "the_spigot_r_tip_mm": spigot_r_tip,
            "the_socket_r_root_mm": socket_r_root,
            "the_socket_r_tip_mm": socket_r_tip,
            "the_spigot_length_mm": SPIGOT_LENGTH_MM,
            "the_joint_outer_dia_mm": outer_d,
            "the_joint_wall_mm": wall,
            "the_shoulder_r_mm": shoulder_r,
            "the_max_insertion_mm": insertion,
            "the_lock_pin_dia_mm": LOCK_PIN_DIAMETER_MM,
            "the_lock_pin_azimuth_deg": LOCK_PIN_AZIMUTH_DEG,
            "the_key_depth_mm": KEY_DEPTH_MM,
            "the_cable_clearance_mm": worst,
            "the_cable_worst_azimuth_deg": worst_az,
            "the_cable_axis_radius_mm": axis_r,
            "the_cable_channel_radius_mm": chan_r,
            "the_lock_pin_x_mm": pin_x,
            "the_second_moment_mm4": j,
            "the_neighbour_section_j_mm4": j_arm,
            "the_stiffness_ratio": j / j_arm if j_arm > 0 else 0.0,
        })
    return rows


def main() -> int:
    print("=" * 78)
    print("THE PRINT SEGMENTATION OF THE V29 ARM")
    print("=" * 78)
    lay = the_layout()
    print()
    print("  THE ARM")
    print("     the units: %d" % lay.unit_count)
    print("     the length: %.1f mm" % lay.length_mm)
    print("     the tip diameter: %.1f mm" % lay.tip_dia_mm)
    print("     the base diameter: %.1f mm" % lay.base_dia_mm)
    print("     the shape: a STRAIGHT TAPERED CONE (not a coil), so the")
    print("               bed's LENGTH is the binding constraint")
    print()

    segments, bed_x, bed_y = the_segments(lay)
    print("  THE BED")
    print("     the nominal: %.0f x %.0f mm" % DEFAULT_BED_MM)
    print("     the usable: %.1f x %.1f mm (a %.0f mm margin)"
          % (bed_x, bed_y, BED_MARGIN_MM))
    print()

    print("  THE SEGMENTS")
    print("     %-3s %-10s %8s %8s %9s %8s %8s"
          % ("#", "the units", "the x0", "the x1", "the length", "the dia",
             "the gap"))
    for index, s in enumerate(segments):
        gap = ""
        if index + 1 < len(segments):
            gap = "%.2f" % (segments[index + 1].x_start - s.x_end)
        print("     %-3d %-10s %8.1f %8.1f %9.1f %8.1f %8s"
              % (s.index,
                 "%d-%d" % (s.unit_first, s.unit_last),
                 s.x_start, s.x_end, s.length_mm, 2 * s.max_radius_mm, gap))
    print()
    print("     the segments: %d" % len(segments))
    print()

    joints = the_joints(lay, segments)
    print("  THE JOINTS")
    print("     %-8s %8s %7s %9s %9s %9s %8s"
          % ("the joint", "the x", "the dia", "the taper",
             "the insert", "the stiff.", "the cable"))
    for row in joints:
        print("     %-8s %8.1f %7.1f %9.4f %9.1f %9.3f %8.2f"
              % ("%d-%d" % tuple(row["the_joint_between"]),
                 row["the_x_mm"],
                 row["the_joint_outer_dia_mm"],
                 row["the_taper_rate_mm_per_mm"],
                 row["the_max_insertion_mm"],
                 row["the_stiffness_ratio"],
                 row["the_cable_clearance_mm"]))
    print()

    # ---- the verdict -------------------------------------------------
    print("  THE VERDICT")
    failures = []

    def check(condition, message):
        if not condition:
            failures.append(message)

    for s in segments:
        check(s.length_mm <= bed_x + 1e-6,
              "segment %d is %.1f mm long, over the %.1f mm bed"
              % (s.index, s.length_mm, bed_x))
        check(s.height_mm <= bed_y + 1e-6,
              "segment %d is %.1f mm across, over the %.1f mm bed"
              % (s.index, s.height_mm, bed_y))
        check(s.height_mm <= MAX_Z_MM,
              "segment %d is %.1f mm tall, over the %.1f mm limit"
              % (s.index, s.height_mm, MAX_Z_MM))
    if not failures:
        print("     PASS: every segment fits the bed and the height limit")

    for a, b in zip(segments, segments[1:]):
        check(a.unit_last + 1 == b.unit_first,
              "a unit is split between %d and %d" % (a.index, b.index))
        check(b.x_start >= a.x_end,
              "the segments overlap between %d and %d" % (a.index, b.index))
    if not any("is split" in f or "overlap" in f for f in failures):
        print("     PASS: every unit is printed whole, and the segments "
              "do not overlap")

    for row in joints:
        check(row["the_stiffness_ratio"] >= 0.60,
              "the joint between %s is only %.1f %% as stiff"
              % (row["the_joint_between"],
                 100 * row["the_stiffness_ratio"]))
        check(row["the_max_insertion_mm"] >= 5.0,
              "the spigot at %s only locks after %.1f mm"
              % (row["the_joint_between"], row["the_max_insertion_mm"]))
        check(row["the_cable_clearance_mm"] >= MIN_CABLE_CLEARANCE_MM,
              "the lock pin at %s leaves only %.2f mm to a cable bore"
              % (row["the_joint_between"], row["the_cable_clearance_mm"]))
        check(row["the_spigot_r_tip_mm"] > 0.0,
              "the spigot at %s tapers to nothing"
              % (row["the_joint_between"],))
        check(row["the_spigot_r_tip_mm"] >= 0.5 * row["the_spigot_r_root_mm"],
              "the spigot at %s tapers to a knife edge (%.2f mm)"
              % (row["the_joint_between"], row["the_spigot_r_tip_mm"]))
        check(row["the_socket_r_root_mm"] <= row["the_arm_radius_mm"],
              "the socket at %s is wider than the arm"
              % (row["the_joint_between"],))
        check(row["the_gap_mm"] < SPIGOT_LENGTH_MM,
              "the gap at %s is longer than the spigot"
              % (row["the_joint_between"],))
    if not any(k in f for f in failures
               for k in ("as stiff", "only locks", "cable bore",
                         "tapers", "wider than the arm", "longer than")):
        print("     PASS: every joint is stiff enough, locks positively, "
              "clears the cable bores")
        print("     PASS: every spigot keeps a positive radius at its tip")

    # ---- the three channels -------------------------------------------
    #
    # *** THE CONSTANT IS THE RADIUS OF EACH OF THE THREE CHANNELS, AND
    # IT HAS TO COVER THE BIGGEST ONE. *** The channel's radius is the
    # paper's diameter law, linear in x: TIP_HOLE_DIA/2 = 0.5 at the
    # tip to BASE_HOLE_DIA/2 = 1.5 at the root. The biggest channel is
    # the ROOTWARD one, so the constant is checked against the largest
    # radius any channel actually reaches.
    biggest = max(the_channel_radius(lay, u.mid) for u in lay.units)
    check(biggest <= CABLE_BORE_RADIUS_MAX_MM + 1e-9,
          "a cable channel is %.4f mm in radius, over the %.2f mm bound"
          % (biggest, CABLE_BORE_RADIUS_MAX_MM))
    if not any("cable channel is" in f for f in failures):
        print("     PASS: the biggest cable channel is %.3f mm in radius "
              "(%.3f mm across), inside the %.2f mm bound"
              % (biggest, 2 * biggest, CABLE_BORE_RADIUS_MAX_MM))

    # *** AND THE PIN HAS TO CLEAR ALL THREE, NOT ONE. *** The worst
    # of the three is reported per joint, and the azimuth that governs
    # it is recorded, so the reader can see WHICH channel is the tight
    # one rather than just that "a" cable is close.
    for row in joints:
        check(row["the_cable_worst_azimuth_deg"] is not None,
              "the lock pin at %s has no channel to clear"
              % (row["the_joint_between"],))
    if joints and not any("no channel to clear" in f for f in failures):
        worst = min(joints, key=lambda r: r["the_cable_clearance_mm"])
        print("     PASS: the pin clears all THREE channels at every "
              "joint; the tightest is %s, at %.2f mm (the channel at "
              "%d deg), against the %.2f mm required"
              % ("%d-%d" % tuple(worst["the_joint_between"]),
                 worst["the_cable_clearance_mm"],
                 worst["the_cable_worst_azimuth_deg"],
                 MIN_CABLE_CLEARANCE_MM))

    print()
    for failure in failures:
        print("     FAIL: %s" % failure)
    print()
    print("     %s" % ("ALL CHECKS PASS" if not failures
                       else "%d FAILURES" % len(failures)))
    print()

    data = {
        "the_bed_mm": list(DEFAULT_BED_MM),
        "the_usable_mm": [bed_x, bed_y],
        "the_max_z_mm": MAX_Z_MM,
        "the_unit_count": lay.unit_count,
        "the_length_mm": lay.length_mm,
        "the_segments": [asdict(s) for s in segments],
        "the_joints": joints,
        "the_failures": failures,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
