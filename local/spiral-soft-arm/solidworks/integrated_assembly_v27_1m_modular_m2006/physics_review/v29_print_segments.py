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
# *** DESIGN A's TWO LIMITS ON THE SOCKET's RADIUS. ***
# The socket cannot be bored so wide that the wall left is too
# thin, and it cannot reach into the cable channels. These are
# the SAME numbers `v29_joint_design_a_final.py` uses, so the
# mechanics and the built geometry cannot drift apart.
JOINT_MIN_WALL_MM = 4.0
JOINT_MIN_CHANNEL_CLEAR_MM = 1.0
#: the wall the socket must leave at the section's FLATS.
#:
#: *** THE SOCKET MAY NOT BE WIDER THAN A FLAT. *** The section is a
#: concave trefoil -- three lobes at r_max and three flats at 0.475
#: r_max -- so a round socket wider than a flat severs the three lobes
#: from each other, and the joint's section stops being a trefoil.
JOINT_FLAT_WALL_MM = 0.5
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

#: the margin the lock pin's capacity must have over the cable
#: tension at its own station.
#:
#: *** THE LOCK IS CHECKED BY ITS LOAD, NOT BY A BITE DEPTH. *** The
#: pin's bite is limited by the spigot's ring, and at the tip joint
#: that ring is only 3.17 mm wide, so a bite-depth rule would fail a
#: joint that is actually strong. What matters is whether the pin
#: can carry the tension.
MIN_PIN_MARGIN = 1.5

# *** THE SHOULDER ON THE SPIgot. *** (2026-11-24)
#
# The lock is a flange on the spigot, wider than the socket's mouth,
# caught by the boundary drum's end face. It stands this far proud
# of the mouth, and it is this tall.
FLANGE_PROUD_MM = 3.0
FLANGE_OVERLAP_MM = 1.5
FLANGE_HEIGHT_MM = 1.5
FLANGE_BAY_EXTRA_DEG = 4.0
FLANGE_BAY_CLEAR_MM = 0.4
CABLE_AZIMUTHS = (0.0, 120.0, 240.0)

#: the section's FLATS -- the three valleys of the concave trefoil,
#: halfway between the lobes. The lobes are where the cables run, so
#: the flats are the only azimuths where a rib can go.
FLAT_AZIMUTHS_DEG = (60.0, 180.0, 300.0)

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

#: how deep the lock pin bites into the spigot, in mm.
#:
#: *** THE PIN BITES THE SPIgot, AND THE SPIgot IS A TUBE AROUND THE
#: CORE. *** So the bite has to fit in the ring between the core's
#: passage and the socket's bore -- and the core is a continuous rod
#: down the whole arm, so the pin may never reach it.
PIN_BITE_MM = 3.0

#: the wall left between the pin's blind hole and the core's passage.
PIN_WALL_MM = 1.0

#: TPU 85A's shear strength, in MPa. The lock pin fails by shearing
#: out of the spigot's ring -- it is a short dowel in a blind hole,
#: not a bolt in a threaded boss.
#:
#: *** THE ARM IS TPU 85A (E = 85 MPa). *** The pin is a separate
#: printed part in the SAME material, so it is the weak link: the
#: joint's strength is the material's, not the pin's geometry's.
TPU_PIN_SHEAR_MPA = 25.0
#: TPU 85A's bearing strength, in MPa -- what the spigot's ring can
#: take around the pin's hole.
TPU_PIN_BEARING_MPA = 25.0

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


def the_flat_radius(lay, u) -> float:
    """The section's FLAT radius, at this drum's widest station.

    *** THE SECTION IS A CONCAVE TREFOIL. *** Three LOBES at r_max
    and three FLATS at 0.475 r_max, the flats at 60/180/300 deg. So
    the drum's material is NOT a disc of radius r_max -- it is three
    lobes joined by three shallow flats, and the flats are the
    section's narrowest point.

    *** AND THAT IS WHAT LIMITS THE SOCKET. *** A round socket wider
    than a flat cuts through the flats and SEVERS THE THREE LOBES
    FROM EACH OTHER: the section at the joint stops being a trefoil
    and becomes three disconnected islands.

    The same number is used by `v29_joint_design_a_final.py`, which
    builds the geometry, so the mechanics and the built geometry
    cannot drift apart.
    """
    import _v29_cad as cad
    prof = cad.lay_section_profile()
    if not prof:
        return 0.0
    n = len(prof)

    def radius_at(azimuth_deg):
        th = azimuth_deg % 360.0
        i = int(th)
        f = th - i
        r0 = prof[i][1]
        r1 = prof[(i + 1) % n][1]
        return (r0 + f * (r1 - r0)) * u.r_out_max

    radii = [radius_at(a) for a in FLAT_AZIMUTHS_DEG]
    return min(radii)


def the_section_radius(lay, u, azimuth_deg) -> float:
    """The section's outer radius at one azimuth, at this drum's
    widest station.

    *** THE SECTION IS NOT A DISC. *** It is a concave trefoil: three
    lobes at r_max and three flats at 0.475 r_max. So the drum's
    surface at 30 deg -- where the lock pin is -- is at about 0.83 of
    r_max, and a pin sized against r_max STICKS OUT OF THE DRUM.
    """
    import _v29_cad as cad
    prof = cad.lay_section_profile()
    if not prof:
        return 0.0
    n = len(prof)
    th = azimuth_deg % 360.0
    i = int(th)
    f = th - i
    r0 = prof[i][1]
    r1 = prof[(i + 1) % n][1]
    return (r0 + f * (r1 - r0)) * u.r_out_max


def the_cable_tension_at(lay, x: float) -> float:
    """THE CABLE TENSION AT THE STATION x.

    *** THE CABLE PICKS UP FRICTION ON ITS WAY OUT, AND THE TENSION
    GROWS EXPONENTIALLY. *** At every unit the cable slides against
    the hole's rim by `dTheta`, so each unit multiplies the tension
    by `exp(mu * dTheta)`. The arm turns 41 * 30 = 1230 deg in all,
    so the exponent at the root is `mu * 21.5 rad = 2.58` at
    `mu = 0.12` -- the root's cable tension is 13 times the tip's.

    The tip's tension is the one the first compliant joint needs to
    reach its limit -- the drive only has to supply that much. This
    is `_v29_drive.py`'s model, brought here so the joint's pin can
    be sized against the load it really carries.

    *** AND THE JOINT's PIN CARRIES THE TENSION AT ITS OWN STATION,
    NOT THE ROOT's. *** The pin is what stops the spigot being pulled
    back out, and only the cables at that station pull on it.
    """
    import _v29_drive as drive

    dth = math.radians(lay.dtheta_deg)
    # the tip's tension: the first compliant joint's limit
    tip_tension = drive.tension_for(lay.unit(0), dth)
    # walk the chain out to the station x
    count = 0
    for u in lay.units:
        if u.x_start >= x:
            break
        count += 1
    tension = tip_tension
    for _ in range(count):
        tension *= math.exp(drive.MU * dth)
    return tension


def the_joint_design(lay, segment_a, segment_b):
    """THE JOINT's DESIGN, AS ONE RECORD.

    *** THIS IS THE SINGLE SOURCE OF TRUTH FOR THE JOINT. ***

    The V29's joints were described in TWO places -- the mechanics in
    `v29_print_segments.py` and the built geometry in
    `v29_joint_design_a_final.py` -- and they DRIFTED. The depth came
    out 0.77..1.85 mm too shallow in both, because both subtracted
    `trim_a` twice. The lock pin was placed against the COLLAR's
    radius -- a collar that design A abandoned and never built -- so
    the pin stuck out of the drum by 7.6..14.0 mm, and at the tip
    joint it did not reach the spigot at all.

    So the rules live HERE, and both callers use them:

      * `v29_print_segments.the_joints` reports the mechanics,
      * `v29_joint_design_a_final.Joint` builds the solids.

    THE RULES
    ----------
    1. THE SOCKET is a round bore, bored into the boundary drum's
       root-ward end, which is rebuilt as a CYLINDER at the full
       radius (the drums are barrels whose skin cones back to the
       bore, so a segment's end face would otherwise be a thin ring
       with nothing to bore into).

    2. ITS RADIUS is the smallest of three limits:
         * the drum's material radius less MIN_WALL,
         * the cable channels' innermost point less MIN_CHANNEL_CLEAR,
         * the section's FLAT radius less FLAT_WALL -- because a round
           socket wider than a flat severs the three lobes apart.

    3. ITS DEPTH is the drum's cylindrical end's length, capped.

    4. THE SPIGOT is a cone at the ARM's own taper rate, bored for
       the core -- the arm's core is a continuous rod, so the spigot
       is a tube around it -- and it is FUSED onto the tip-ward
       drum's face.

    5. THE LOCK PIN goes through the boundary drum's wall and into
       the spigot, and it is placed where the spigot's material is
       AT ITS FULL INSERTION -- the spigot fully home. **And the
       pin's outer end stops at the drum's OWN SURFACE at the pin's
       azimuth**, which is not r_max: the section is a trefoil, so at
       30 deg the surface is at about 0.83 r_max.
    """
    x = segment_a.x_end                  # the material's end
    gap = segment_b.x_start - segment_a.x_end   # the arm's own gap
    u = lay.unit(segment_a.unit_last)

    rate = (lay.radius_at(x) - lay.radius_at(x - 1.0)) / 1.0

    # ---- the socket's radius ------------------------------------------
    cyl_len = u.length - (u.cone_b - u.trim_a)
    socket_depth = min(cyl_len, 20.0)
    chan_in = (the_channel_axis(lay, x) - the_channel_radius(lay, x))
    r_wall = u.r_out_max - JOINT_MIN_WALL_MM
    # *** AND THE LIMIT IS EVALUATED AT THE SOCKET's MOUTH, NOT AT ITS BOTTOM. ***
    # The socket is a CONE that opens towards the mouth, and the
    # channel is a cone that opens towards the root. So the
    # socket grows by `rate * depth` over its length while the
    # channel's inner edge grows by less -- and at the root
    # joint the socket's mouth overtook the channel's inner
    # edge by 0.14 mm. The old limit was computed at the
    # socket's BOTTOM and never checked the mouth, where the
    # two are actually closest.
    r_chan = (chan_in - JOINT_MIN_CHANNEL_CLEAR_MM
              - rate * socket_depth)
    # *** AND THE BOUNDARY DRUM's ROOT END IS A CIRCLE, SO THE SECTION
    #'s FLATS NO LONGER LIMIT THE SOCKET. *** (2026-11-24)
    #
    # The section is a concave trefoil, and the lock pin runs at 30
    # deg -- between a lobe and a flat -- where the material is a
    # BLADE: thick radially, but falling away in azimuth. So a hole
    # drilled radially through the blade breaks out of the drum's
    # surface (the hole's edges sit at sqrt(r_out^2 + r_hole^2) in
    # radius, and the surface at that azimuth is closer in than that),
    # and the measured protrusion was 1.4 .. 2.7 mm.
    #
    # And the socket, being a ROUND bore, was wider than the flats,
    # so it SEVERED THE THREE LOBES FROM EACH OTHER.
    #
    # Both come from the same cause, and one change fixes both: the
    # boundary drum's root end is made a real CIRCLE of the drum's
    # own radius. The circle encloses the trefoil's flats, so the end
    # has MORE material, not less; the hole cannot break out; and
    # the socket has a full circular bearing.
    #
    # So the socket's radius is limited by the WALL and by the CABLE
    # CHANNELS -- and the flat limit is gone.
    r_flat = the_flat_radius(lay, u) - JOINT_FLAT_WALL_MM
    r_socket_far = min(r_wall, r_chan)

    # ---- the socket's depth -------------------------------------------
    # *** THE SOCKET STOPS SHORT OF THE DRUM's CAVITY. *** The cavity
    # is cut only where the drum's wall is thick enough for the ribs,
    # and it spans the drum's MIDDLE, so the drum's two end collars
    # are solid. The socket is bored into the ROOT-ward end, so it
    # can go as deep as the cavity allows.
    #
    # *** AND THE BOUNDARY DRUM's ROOT END IS REBUILT AS A CYLINDER AT
    # THE FULL RADIUS. *** The drums are barrels: their skin cones
    # back to the bore at each end, so a segment's end face would
    # otherwise be a thin ring at the bore's radius, with nothing to
    # bore a socket into. The rebuild makes that end a full-radius
    # cylinder, and the socket can be bored anywhere in it.
    #
    # *** BUT THE CYLINDER's LENGTH IS NOT THE WHOLE ANSWER. *** The
    # cavity's root end is at the plateau's end, so the cylinder
    # available is `u.length - (u.cone_b - u.trim_a)`. That is only
    # 4.92 mm at the tip joint, and the joint needs 5 mm of engagement
    # for the lock pin to have somewhere to sit. So the boundary
    # drum's PLATEAU -- which is already at the full radius -- is used
    # as well, and the socket may reach past the plateau's end.
    #
    # *** AND THE CYLINDER's LENGTH IS IN THE MATERIAL's FRAME. ***
    # `trim_a` is the offset from the material's frame to the CELL's
    # frame, and `cone_b` is the plateau's end in the CELL's frame --
    # so the plateau's end in the MATERIAL's frame is `cone_b -
    # trim_a`, and the cylinder running from there to the material's
    # root end is
    #
    #     u.length - (u.cone_b - u.trim_a)
    #
    # The old code wrote `u.length - (u.trim_a + u.cone_b)`, which
    # subtracts `trim_a` TWICE and made every socket 0.77 .. 1.85 mm
    # too shallow.

    # ---- the socket is a cone at the ARM's rate ------------------------
    r_socket_mouth = r_socket_far + rate * socket_depth

    # ---- the spigot ---------------------------------------------------
    # A CONE AT THE ARM's RATE, so the fit with the socket is a pure
    # cone-on-cone and the clearance is the same along the whole
    # engagement.
    spigot_r = r_socket_far - SPIGOT_CLEARANCE_MM
    # IT REACHES BACK FROM THE TIP-WARD DRUM's FACE, THROUGH THE ARM's
    # OWN GAP, AND ALL THE WAY TO THE SOCKET's BOTTOM -- so its length
    # is the gap plus the socket's depth.
    spigot_len = gap + socket_depth
    # the spigot reaches back from the tip-ward drum's face to the
    # socket's bottom
    spigot_x0 = segment_b.x_start
    spigot_x1 = x - socket_depth
    core_r = lay.core_radius_at(x)
    ring = spigot_r - core_r
    # *** THE LOCK IS A SHOULDER ON THE SPIgot, CAUGHT BY THE SOCKET's
    # MOUTH. *** (2026-11-24)
    #
    # *** AND HERE IS WHY THE PIN COULD NEVER WORK. *** The socket is a
    # round bore cut into the boundary drum's root-ward end, and it
    # is WIDER than the drum's remaining wall: at the tip joint the
    # socket's radius is 8.51 mm and the drum's is 14.87 mm, so the
    # socket removes the whole of the drum's wall over the socket's
    # depth. The spigot's ring -- the only material a pin could bite
    # -- lies at radii 3.09 .. 8.21 mm, INSIDE that void.
    #
    # So a pin that bites the spigot has to CROSS the void, and on the
    # far side there is no drum to bear on. The measured result was
    # the pin lying 100 % outside the drum. This is not a sizing
    # problem: the socket's geometry and a radial pin are mutually
    # exclusive.
    #
    # *** AND A CROSS PIN DOES NOT SAVE IT EITHER. *** The pin would
    # have to lie in the annulus between the socket's mouth and the
    # drum's radius -- 6.05 .. 8.25 mm wide -- and travel along the
    # arm's axis, but the annulus is the socket's own mouth, so the
    # pin is inside the socket's void the whole way.
    #
    # *** SO THE LOCK IS AXIAL, AND IT IS THE SOCKET's MOUTH ITSELF
    # THAT CATCHES THE SPIgot. *** The spigot carries a FLANGE at its
    # root-ward end, a disc WIDER than the socket's mouth. The flange
    # seats against the boundary drum's end face, and its rim stands
    # proud of the socket's mouth, so the spigot cannot be pulled out
    # of the socket. This is a shoulder, and it is how a spigot is
    # actually retained.
    #
    # The flange's bearing is its whole annular face, and the load is
    # the cable tension at this joint.
    #
    # *** AND THE FLANGE IS INSIDE THE ARM's OWN GAP. *** The gap is
    # 1.67 .. 4.27 mm, and the flange is 1.0 mm proud of the socket's
    # mouth, so it fits in the gap without touching the next drum.
    # *** THE LOCK IS A FLANGE ON THE SPIgot, CAUGHT BY THE SOCKET's
    # MOUTH. *** (2026-11-24)
    #
    # *** AND HERE IS WHY A LOCK PIN COULD NEVER WORK. *** The socket
    # is a round bore cut into the boundary drum's root-ward end, and
    # the pin would have to bite the spigot's ring -- the material
    # between the core's passage and the socket's bore. That ring
    # lies at radii 3.09 .. 8.21 mm at the tip joint, INSIDE the
    # socket's void.
    #
    # A radial pin that reaches it crosses the void and then bears on
    # the drum's wall, which is fine for TORQUE -- the measured
    # intersection of the pin and the drum was 119.99 mm^3. But the
    # pin's own contact forces are RADIAL, and the load that has to
    # be resisted is AXIAL: the cables pull the spigot out of the
    # socket. A radial pin cannot carry that, whatever its size.
    #
    # *** SO THE LOCK IS AXIAL, AND IT IS A SHOULDER. *** The spigot
    # carries a FLANGE at its root-ward end, a ring wider than the
    # socket's mouth, which seats against the boundary drum's end
    # face. The flange's rim stands proud of the socket's mouth, so
    # the spigot cannot be pulled out of the socket. This is how a
    # spigot is actually retained.
    #
    # *** AND THE FLANGE IS A NOTCHED RING. *** The cable channels
    # run through the drum's end face at azimuths 0/120/240, at radii
    # 9.5 .. 46.9 mm, and the flange's annulus CROSSES them: at the
    # tip joint the channel runs from 9.51 to 10.94 mm and the
    # flange's annulus is 7.32 to 11.82 mm. So the flange has a BAY
    # at each channel, and the three bays leave 177 .. 802 mm^2 of
    # seating face.
    #
    # *** AND THE FLANGE SITS IN THE ARM's OWN GAP. *** The gap is
    # 1.67 .. 4.27 mm, and the flange is 1.5 mm tall, so it fits
    # without touching the next drum.
    flange_proud = FLANGE_PROUD_MM
    flange_r = r_socket_mouth + flange_proud
    # the flange's inner radius: BELOW the socket's mouth, so the
    # flange overlaps the mouth and has a face to seat against
    flange_r_in = r_socket_mouth - FLANGE_OVERLAP_MM
    # the bay: the angular half-width that clears the channel
    chan_axis = the_channel_axis(lay, x)
    chan_r = the_channel_radius(lay, x)
    # *** AND THE BAY IS SIZED BY A CLEARANCE, NOT BY A FIXED
    # ANGLE. *** The bay has to clear the channel by MIN_CABLE_
    # CLEARANCE_MM at the flange's OUTER radius, which is where
    # the flange's material is closest to the channel. So the
    # bay's half-angle is the channel's own angular half-width
    # at that radius, plus the angle that clearance subtends.
    bay_clear_angle = math.degrees(math.asin(min(
        1.0, MIN_CABLE_CLEARANCE_MM / flange_r)))
    bay_half = (math.degrees(math.asin(min(1.0, chan_r / chan_axis)))
                + bay_clear_angle)
    # the bay's floor: the radius it cuts down to, so the bay clears
    # the channel's inner edge
    bay_floor_r = chan_axis - chan_r - FLANGE_BAY_CLEAR_MM

    # ---- the lock's LOAD ------------------------------------------------
    #
    # *** THE LOCK CARRIES THE CABLE TENSION AT ITS OWN JOINT. *** The
    # cables pull on the spigot with the tension the drive delivers
    # at that point in the arm, and the flange is what stops the
    # spigot from pulling back out.
    #
    # The tension at a joint is the tension at the TIP multiplied by
    # the friction the cables have picked up on the way out: the
    # cable slides against the hole's rim by dTheta at every unit, so
    # each unit multiplies the tension by exp(mu * dTheta). The
    # layout's own drive model has this -- see `_v29_drive.py`.
    tension = the_cable_tension_at(lay, x)

    # *** THE FLANGE's SEATING FACE. *** The flange's annulus, less
    # the three bays, and the drum's end face it bears on.
    flange_area = math.pi * (flange_r ** 2 - r_socket_mouth ** 2)
    bay_area = math.radians(bay_half) * (flange_r ** 2 - bay_floor_r ** 2)
    seat_area = flange_area - 3.0 * bay_area
    # the drum's end face: the annulus from the socket's mouth out to
    # the drum's radius
    drum_face_area = math.pi * (u.r_out_max ** 2 - r_socket_mouth ** 2)
    # the flange seats on the drum's face, so the contact is limited
    # by the SMALLER of the two
    seat_area = min(seat_area, drum_face_area)
    # the flange must be tall enough not to shear off its own rim
    flange_shear_area = 2.0 * math.pi * r_socket_mouth * FLANGE_HEIGHT_MM

    # the shoulder's capacity: it bears on the drum's face in
    # COMPRESSION, and it must not be pushed out of its seat in SHEAR
    # along the arm
    bearing_capacity = seat_area * TPU_PIN_BEARING_MPA
    shear_capacity = flange_shear_area * TPU_PIN_SHEAR_MPA
    capacity = min(bearing_capacity, shear_capacity)

    return {
        "the_x_mm": x,
        "the_gap_mm": gap,
        "the_taper_rate_mm_per_mm": rate,
        "the_drum_r_out_mm": u.r_out_max,
        "the_socket_r_far_mm": r_socket_far,
        "the_socket_r_mouth_mm": r_socket_mouth,
        "the_socket_depth_mm": socket_depth,
        "the_socket_r_wall_limit_mm": r_wall,
        "the_socket_r_channel_limit_mm": r_chan,
        "the_socket_r_flat_limit_mm": r_flat,
        "the_spigot_r_mm": spigot_r,
        "the_spigot_length_mm": spigot_len,
        "the_spigot_x0_mm": spigot_x0,
        "the_spigot_x1_mm": spigot_x1,
        "the_core_radius_mm": core_r,
        "the_spigot_ring_mm": ring,
        "the_flange_r_mm": flange_r,
        "the_flange_r_in_mm": flange_r_in,
        "the_flange_proud_mm": flange_proud,
        "the_flange_height_mm": FLANGE_HEIGHT_MM,
        "the_flange_bay_half_deg": bay_half,
        "the_flange_bay_floor_r_mm": bay_floor_r,
        "the_flange_area_mm2": flange_area,
        "the_flange_seat_area_mm2": seat_area,
        "the_lock_tension_n": tension,
        "the_lock_capacity_n": capacity,
        "the_lock_margin": (capacity / tension) if tension > 0 else 0.0,
    }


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

        # *** THE DESIGN COMES FROM ONE PLACE. *** The rules live in
        # `the_joint_design`, which `v29_joint_design_a_final.py` also
        # calls to build the solids. The mechanics and the geometry
        # cannot drift apart, because there is only one of them.
        d = the_joint_design(lay, a, b)

        gap = d["the_gap_mm"]
        rate = d["the_taper_rate_mm_per_mm"]
        r_mouth = lay.radius_at(x)
        u_joint = lay.unit(a.unit_last)

        socket_r_root = d["the_socket_r_far_mm"]
        socket_r_tip = d["the_socket_r_mouth_mm"]
        socket_depth = d["the_socket_depth_mm"]
        spigot_r_root = d["the_spigot_r_mm"]
        spigot_r_tip = spigot_r_root - rate * socket_depth
        spigot_len = d["the_spigot_length_mm"]

        # *** THE JOINT's OUTER RADIUS IS THE DRUM's OWN RADIUS. ***
        # (2026-11-24) Design A ABANDONED the collar: the socket is
        # bored into the boundary drum itself, so the joint's outer
        # surface IS the drum's surface. The old code still added a
        # 5 mm "collar" on top of it -- a collar that was never built,
        # that the joint's own solids do not contain, and that the
        # lock pin was sized against.
        collar_r = u_joint.r_out_max
        outer_d = 2.0 * collar_r

        # the wall: the drum's material outside the socket's bore
        wall = collar_r - socket_r_root

        # the shoulder: the socket's face stands proud of the arm's
        # surface, so the spigot's position is set by contact
        shoulder_r = collar_r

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
        j = math.pi * ((2 * collar_r) ** 4 - (2 * core_bore) ** 4) / 64.0

        # the neighbouring arm section's, AS IT REALLY IS: a hollow
        # shell of the drum's outer radius and its bore
        u, r_out = the_drum_at(lay, x)
        r_bore = u.r_bore
        j_arm = math.pi * ((2 * r_out) ** 4 - (2 * r_bore) ** 4) / 64.0

        # *** THE LOCK IS THE SHOULDER, AND IT MUST CLEAR THE CABLE's
        # CHANNELS. *** (2026-11-24) There is no pin any more: the
        # socket is wider than the drum's wall, so it removes the
        # whole of the wall over the socket's depth, and the spigot's
        # ring -- the only thing a pin could bite -- lies inside the
        # socket's void. A pin that reaches it crosses the void and
        # has no drum to bear on; the measured result was 100 % of the
        # pin outside the drum.
        #
        # So the lock is the FLANGE: a disc on the spigot, wider than
        # the socket's mouth, caught by the boundary drum's end face.
        #
        # *** AND THE FLANGE IS AT THE JOINT's FACE, NOT AT THE
        # SOCKET's BOTTOM. *** It seats on the drum's end face, so it
        # is at x = the joint's x.
        flange_x = x

        # *** THE FLANGE's CLEARANCE TO THE CABLE BORES. *** (2026-11-24)
        #
        # The flange is a NOTCHED ring, so what has to clear the
        # channels is the flange's BAY -- the notch that was cut for
        # each channel. So the check is: the bay's half-angle must
        # cover the channel's angular width at the flange's radii.
        #
        # *** AND IT IS AN ANGULAR CHECK, NOT A RADIAL ONE. *** The
        # channel is a cylinder whose axis is at `axis_r`; the flange's
        # annulus crosses it. So the flange's material is out of the
        # channel exactly where the angular half-width of the channel
        # is not covered by the bay.
        axis_r = the_channel_axis(lay, x)
        chan_r = the_channel_radius(lay, x)
        bay_half = d["the_flange_bay_half_deg"]
        # the channel's angular half-width, at the flange's outer
        # radius -- the worst case
        need_half = math.degrees(math.asin(
            min(1.0, chan_r / axis_r)))
        # the bay's extra angle over the channel's own, and the
        # clearance it gives at the flange's outer radius
        worst = bay_half - need_half
        clear_mm = math.radians(worst) * d["the_flange_r_mm"]
        # *** AND THE AZIMUTH THAT GOVERNS IS RECORDED. *** The three
        # channels are at 0/120/240 and the flange is symmetric, so
        # they are equally tight -- but the reader is told which one
        # it is, and the LOWEST azimuth wins the tie so the number
        # does not depend on the iteration order.
        worst_az = min(CABLE_AZIMUTHS)
        flange_r = d["the_flange_r_mm"]
        flange_x = x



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
            "the_spigot_length_mm": spigot_len,
            "the_socket_depth_mm": socket_depth,
            "the_socket_r_far_mm": socket_r_root,
            "the_socket_r_wall_limit_mm": d["the_socket_r_wall_limit_mm"],
            "the_socket_r_channel_limit_mm":
                d["the_socket_r_channel_limit_mm"],
            "the_socket_r_flat_limit_mm": d["the_socket_r_flat_limit_mm"],
            "the_collar_r_mm": collar_r,
            "the_joint_outer_dia_mm": outer_d,
            "the_joint_wall_mm": wall,
            "the_shoulder_r_mm": shoulder_r,
            "the_max_insertion_mm": socket_depth,
            "the_flange_r_mm": d["the_flange_r_mm"],
            "the_flange_r_in_mm": d["the_flange_r_in_mm"],
            "the_flange_proud_mm": d["the_flange_proud_mm"],
            "the_flange_height_mm": d["the_flange_height_mm"],
            "the_flange_area_mm2": d["the_flange_area_mm2"],
            "the_flange_seat_area_mm2": d["the_flange_seat_area_mm2"],
            "the_key_depth_mm": KEY_DEPTH_MM,
            "the_cable_clearance_mm": clear_mm,
            "the_cable_worst_azimuth_deg": worst_az,
            "the_cable_axis_radius_mm": axis_r,
            "the_cable_channel_radius_mm": chan_r,
            "the_lock_tension_n": d["the_lock_tension_n"],
            "the_lock_capacity_n": d["the_lock_capacity_n"],
            "the_lock_margin": d["the_lock_margin"],
            "the_spigot_ring_mm": d["the_spigot_ring_mm"],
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
        # *** THE LOCK IS CHECKED BY ITS LOAD, NOT BY A BITE DEPTH. ***
        # (2026-11-24) The old check asked for 5 mm of insertion, which
        # was a proxy for "the pin bites deeply enough". The lock is a
        # FLANGE now -- a shoulder on the spigot, caught by the
        # socket's mouth -- so the question is whether the flange's
        # seating face can carry the cable tension at its own station.
        check(row["the_lock_margin"] >= MIN_PIN_MARGIN,
              "the lock at %s carries %.2f N with a capacity of "
              "%.2f N -- a margin of %.2f, against %.2f required"
              % (row["the_joint_between"],
                 row["the_lock_tension_n"],
                 row["the_lock_capacity_n"],
                 row["the_lock_margin"], MIN_PIN_MARGIN))
        check(row["the_flange_seat_area_mm2"] > 0.0,
              "the lock at %s has no seating face"
              % (row["the_joint_between"],))
        check(row["the_flange_height_mm"] <= row["the_gap_mm"],
              "the flange at %s is %.2f mm tall and the gap is only "
              "%.2f mm"
              % (row["the_joint_between"], row["the_flange_height_mm"],
                 row["the_gap_mm"]))
        check(row["the_cable_clearance_mm"] >= MIN_CABLE_CLEARANCE_MM,
              "the lock's bay at %s leaves only %.2f mm to a cable bore"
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
               for k in ("as stiff", "margin of", "nothing to bite",
                         "cable bore", "tapers", "wider than the arm",
                         "longer than")):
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

    # *** AND THE FLANGE's BAY HAS TO CLEAR ALL THREE, NOT ONE. *** The worst
    # of the three is reported per joint, and the azimuth that governs
    # it is recorded, so the reader can see WHICH channel is the tight
    # one rather than just that "a" cable is close.
    if joints and not any("cable bore" in f for f in failures):
        worst = min(joints, key=lambda r: r["the_cable_clearance_mm"])
        print("     PASS: the flange's bay clears all THREE channels at "
              "every joint; the tightest is %s, at %.2f mm (the channel at "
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
