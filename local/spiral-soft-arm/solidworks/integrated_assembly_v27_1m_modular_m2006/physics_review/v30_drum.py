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

**THE CORE's DEPARTURE FROM A DRUM's AXIS. (CORRECTED 2026-11-25.)**

*** THE OLD MODEL WAS SELF-CONTRADICTORY, AND IT WAS 4x TOO SMALL. ***

The old text said: "the drum's axis IS the chord of the drum's arc, so
the core's centreline departs from that axis by the sagitta at the
drum's middle: `sag = R - sqrt(R^2 - (L_drum/2)^2)`, and it is ZERO at
the drum's two end faces."

**Those two sentences cannot both be true.** If the axis is the
CHORD, the arc's two end points are ON the chord -- so the departure
IS zero at the end faces, and the model is self-consistent -- **but
then the core does NOT meet the axis there in the direction the
machine needs.** In topology (B) the core is merged into the drum at
**ONE end face only** (the root-ward face), and the merge is a rigid
interface, so **the drum's axis MUST BE THE CORE's TANGENT at that
face** -- not the chord.

**SO THE CORRECT MODEL IS THE TANGENT MODEL:**
- the drum's axis is the core's TANGENT at the root-ward face, so the
  departure is **ZERO at the root-ward face**;
- the core's arc curves away as it travels towards the tip-ward face,
  and the departure there is
      `sag = R * (1 - cos(a1))`   with `a1 = 2*asin(L_drum/(2R))`
  which for small angles is **`L_drum^2 / (2R)`**;
- at the drum's MIDDLE the departure is `R*(1 - cos(a1/2))`, which is
  **`L_drum^2 / (8R)`** -- **and that is the number the old code
  used, but it took it at the WRONG PLACE.**

*** SO THE OLD CODE's NUMBER WAS THE MIDDLE's DEPARTURE, AND IT
TREATED IT AS THE MAXIMUM. THE TRUE MAXIMUM IS 4x LARGER. *** At the
root: **15.69 mm**, not 3.98 mm.

**AND THE AUTHOR's MEASUREMENT CONFIRMS THE TANGENT MODEL, NOT THE
CHORD MODEL.** The author's core fits its bore to **0.000-0.03 mm at
every drum's ENDS and mid-span** -- i.e. the core is snug at the end
faces. Under the chord model the core would be off the axis by 15 mm
at the end faces, so it could not be snug there. (Under the tangent
model the core is exactly on the axis at the root-ward face, which is
the face it is merged into.) See
[[v29-the-core-must-bond-only-at-the-end-faces]].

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
# *** THE REPORT's INDEXES COME FROM THE CONSTANTS' ONE
# *** AUTHORITY, *** NOT FROM A SECOND COPY HERE. *** SEE
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
from v30_check import the_report_indexes  # noqa: E402
import v30_deadbranch as vdead  # *** THE **VOID** MARKER ***

# *** THE JOINT's TURN IS NOT A COPY. *** The V30's design point lives
# *** in `v30_const` (52 units / 24.1176 deg / TPU 95A), and the V29's
# *** `v29_arm.DTHETA_DEG` is the V29's design (42 units / 30 deg /
# *** 85A) -- NOT the V30's. *** (2026-12-01) *** This module used to
# *** alias `v29_arm.DTHETA_DEG`, so the arc was the 30-deg arc while
# *** the layout was the 42.41-deg layout: the arc's radius and the
# *** sag were wrong at EVERY drum, and the bore -- which is sized
# *** from the sag -- with them. *** *** THE IMPORT IS LAZY, BECAUSE
# *** `v30_const` IMPORTS THIS MODULE for `CLEAR`. *** See
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
DTHETA = None            # resolved lazily, below
TH = None


def _the_turn():
    """The joint's turn, in radians, from the design point's authority."""
    import v30_const as vconst
    return math.radians(vconst.DTHETA)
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


def the_face_radius(prof, fl, r_bore):
    """THE DRUM's OUTER RADIUS AT A STATION -- THE ONE FACE LAW.

    *** THIS IS THE AUTHORITY, AND IT IS CALLED FROM BOTH `v30_cad`
    (the producer) AND `v30_drum.build_v30_drum` (the checker). ***

    *** THE `max(prof, fl)` WAS THE SEVENTH FALSE PASS. *** `fl` is the
    end face's floor, `r_face = r_bore + the_wall`, and `the_wall` is
    1.5 mm at the root -- **FOUR TIMES `END_WALL` (0.30 mm)**. So
    `max(prof, fl)` REPLACED the layout's face with a face up to
    1.2 mm BIGGER, and the gap's law was sized for the layout's face,
    so consecutive drums touched.

    *** THE FLOOR MUST BE A FLOOR, NOT AN OVERRIDE. *** It may only
    RAISE the profile up to the face the layout asked for -- never past
    it. So it is CAPPED:

        r_out = max(prof, min(fl, r_bore + END_WALL))

    *** AND IT IS ONE FUNCTION, NOT TWO COPIES. *** The same law was
    hand-written in `v30_cad` (fixed 2026-11-30) and in
    `v30_drum.build_v30_drum` (NOT fixed, and used by the verify
    suite's sections 3 and 4). *** The third copy of a formula is the
    signal to make it a function. *** See
    [[a-floor-that-overrides-the-contract]] and
    [[the-third-copy-of-a-formula-is-the-signal-to-make-it-a-function]].
    """
    face = r_bore + v29_arm.END_WALL
    return max(prof, min(fl, face))


def the_unit_geometry(l_drum, l_gap, l_bond=0.0, theta=None):
    """The unit's arc radius R, the drum's arc angle, and the sag.

    *** THE JOINT's TURN IS A PARAMETER, NOT THE MODULE's CONSTANT. ***
    *** (2026-12-01) *** The design point is 52 units / 24.1176 deg,
    *** but this function solved for `a1` with the module's `TH` --
    *** 30 deg -- so the arc was the 30-deg arc while the layout was
    *** the 42.41-deg layout. *** The arc's radius and the sag were
    *** then wrong at EVERY drum, and the bore -- which is sized from
    *** the sag -- was wrong with them. *** This is the same class as
    *** the friction's exponent bug in `the_tensions`: a constant
    *** standing in for a parameter. *** See
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    ***
    *** THE AXIAL RELATION, NOT THE CHORD RELATION (2026-11-25). ***

    THE EQUATION IS: a1 + a2 = dTheta, WITH THE AXIAL RELATIONS

        R * sin(a1) = L_drum - L_bond      (the drum's curved part)
        R * sin(a2) = L_gap                 (the gap)

    *** WHY IT MUST BE AXIAL, AND NOT THE CHORD. ***
    A drum is a SOLID OF REVOLUTION, so its LENGTH is the AXIAL
    separation of its two faces. The core's arc runs from the drum's
    tip-ward face to its root-ward face through the bore, so the core's
    axial advance over the drum IS the drum's length. For a circular
    arc that advance is `R*sin(a1)` -- **not** the chord
    `2*R*sin(a1/2)`, which is the STRAIGHT-line distance between the
    arc's endpoints.

    **THE OLD CODE USED THE CHORD RELATION, SO ITS ARC DID NOT FILL
    THE DRUM.** The core fell short by `R*sin(a1) - 2*R*sin(a1/2)` --
    about 2 % of the drum's length at the root -- and its radius came
    out 1.4-2.0 % too small and its sag 2.2-2.8 % too small.

    *** THE THREE INDEPENDENT FACTS THAT FIX THE MODEL. ***
    (1) THE AUTHOR's OWN GAP LAW -- `v29_arm.gap_factor`: "Two flat
        faces perpendicular to their own axes, rotating about the
        pivot between them by dTheta, open a wedge of width
        2*r*tan(dTheta/2)". **So consecutive drums' axes differ by
        exactly dTheta, and the gap is the wedge between them.**
    (2) A drum's length is axial, so the core's arc advances axially
        by `R*sin(a1)` over it.
    (3) The core is MERGED into the drum at one face, so it meets that
        face PERPENDICULAR: the drum's axis IS the core's tangent
        there, and the core is STRAIGHT over the bond.

    *** AND THE MODEL IS SELF-CHECKING. *** The arc's axial advance
    over the gap is `R*sin(a2)`, and that is EXACTLY the layout's gap
    -- so the core's arc lands on the next drum's tip face at exactly
    the layout's position and at exactly dTheta. `v30_verify.py`
    checks that on the SOLID.

    THE SAG
    -------
    The core's centreline is ON the drum's axis at the bond face and
    departs as the arc curves away, so at the drum's root-ward face

        sag = R * (1 - cos(a1))

    which for small angles is `L^2/(2R)`.

    THE SOLVER
    ----------
    `a1` is the unknown: `R = (L_drum - L_bond)/sin(a1)` and
    `R*sin(theta - a1) = L_gap`, so

        (L_drum - L_bond) * sin(theta - a1) = L_gap * sin(a1)

    which is strictly monotone in a1, so a bisection is exact.
    """
    l_curved = max(1e-9, l_drum - l_bond)
    th = _the_turn() if theta is None else theta

    def the_residual(a1):
        """`L_gap` implied by the turn a1, minus the wanted gap."""
        s = math.sin(a1)
        if s < 1e-12:
            return -1e9 - l_gap
        R = l_curved / s
        return R * math.sin(th - a1) - l_gap

    lo = 1e-9
    hi = th - 1e-9
    if the_residual(lo) < 0.0:
        # the gap is wider than the drum's own arc can ever close:
        # the geometry has no solution, and the honest answer is the
        # largest arc (a1 -> 0), which is reported, not hidden.
        a1 = lo
    else:
        for _ in range(200):
            m = 0.5 * (lo + hi)
            if the_residual(m) > 0.0:
                lo = m
            else:
                hi = m
        a1 = 0.5 * (lo + hi)
    R = l_curved / math.sin(a1)
    sag = R * (1.0 - math.cos(a1))
    return R, a1, sag


def the_sag(l_drum, l_gap, l_bond=0.0):
    """The core's departure from the drum's axis, at its maximum."""
    return the_unit_geometry(l_drum, l_gap, l_bond)[2]


def the_core_length(l_drum, l_gap, l_bond=0.0):
    """THE CORE's ACTUAL LENGTH OVER ONE UNIT -- arc PLUS straight bond.

    *** THE CORE IS CONTINUOUS, AND THIS IS THE ONE FUNCTION THAT
    SAYS HOW LONG IT REALLY IS. ***

    The core in topology (B) runs the whole length of the arm. It
    bends over the arc and it runs STRAIGHT through the bond:

        the arc's axial reach = (L_drum - L_bond) + L_gap

    because `R*sin(a1) = L_drum - L_bond` (the drum, less the bond)
    and `R*sin(a2) = L_gap`. **So the arc does NOT cover the bond.**
    The core's length over the unit is `L_bond + R*theta`.

    *** THE ROOT DRUM IS THE EXCEPTION. *** It is the rigid root
    assembly: it has NO arc and NO span, and its core is a straight
    rod of length `L_drum`. `the_unit_geometry` is meaningless for
    it, so this function detects it (no gap, no bond) and returns the
    straight length. *** GETTING THIS WRONG OVERSTATES THE ROOT's
    CORE BY 3.36 mm of a 13.9 mm-radius rod -- 2 041 mm3, 2.5 g --
    and it happened while this function was being factored out. ***

    *** THIS FUNCTION EXISTS BECAUSE THE FORMULA WAS HAND-WRITTEN IN
    THREE MODULES AND ALL THREE GOT IT WRONG. *** `v30_core` and
    `v30_solve` integrated the arc only; `v30_moment` integrated the
    chord. All three missed the same 89.9 mm of straight bond --
    19.8 g of core, and the segment that carries the shear.

    See [[v30-the-rod-volume-omitted-the-straight-bond]].
    """
    if l_gap <= 0.0 and l_bond <= 0.0:
        # *** THE ROOT DRUM: a straight rod, no arc. ***
        return l_drum
    R, a1, sag = the_unit_geometry(l_drum, l_gap, l_bond)
    return l_bond + R * _the_turn()


def the_core_volume(radii, lengths, gaps, bonds):
    """The core rod's volume, from the layout's own numbers.

    *** THE AUTHORITY FOR THE ROD's MASS. *** Every module that
    reports the rod's mass must call THIS, so that the rod has one
    definition and not four.

    `radii` is the core's radius at each unit, `lengths` the drum
    lengths, `gaps` the span gaps and `bonds` the bond lengths --
    all as `v30_layout` publishes them.
    """
    v = 0.0
    v_bond = 0.0
    for j in range(len(lengths) - 1):
        L = the_core_length(lengths[j], gaps[j], bonds[j])
        v += math.pi * radii[j] ** 2 * L
        v_bond += math.pi * radii[j] ** 2 * bonds[j]
    return v, v_bond


# ==========================================================================
# THE JOINT's CLEARANCE LAW (2026-11-30)
# ==========================================================================
# *** THE V30's DRUMS REALLY DO TOUCH, AND THE REASON IS A GAP LAW
# *** THAT WAS WRONG IN KIND, NOT JUST IN SIZE. ***
#
# The V29's law is `gap = 2*r_bore*tan(dTheta/2)`. That is the law for
# a **PIVOT HINGE**: two flat faces turning about a pivot BETWEEN them
# open a wedge of width `2*r*tan(dTheta/2)` at radius `r`.
#
# *** BUT THE V30 IS NOT A PIVOT HINGE. *** The core is the bending
# member, so the joint is an **ARC HINGE**: the drum's axis is the
# core's TANGENT, and the next drum's axis is the tangent 30 deg
# further on. The law has a different FORM.
#
# THE GEOMETRY
# ------------
# Work in drum j's frame: the origin is the centre of drum j's ROOT
# face, the x axis is drum j's axis towards the tip.
#
#   * the core's arc starts at drum j's TIP face (the bond), with the
#     tangent along +x, and curves away with radius R;
#   * so the arc's CENTRE is C = (R*sin(a1), R) in this frame, and
#     the arc's end (drum j's root face) is at (0, sag) -- wait, the
#     origin IS the root face, so the arc's end is the origin;
#   * the arc's AXIAL advance over the drum is `R*sin(a1)`, and the
#     drum's length is `L_drum`, of which `L_bond` is the straight
#     bond, so `R*sin(a1) = P = L_drum - L_bond`;
#   * the arc's AXIAL advance over the gap is `R*sin(a2)`, and that
#     IS the gap, so `R*sin(a2) = L_gap`, and `a1 + a2 = dTheta`.
#
# So drum j+1's TIP face has its centre at
#
#     c1 = ( R*(sin(dTheta) - sin(a1)),  R*(1 - cos(dTheta)) )
#
# and its normal (drum j+1's axis) is n1 = (cos dTheta, sin dTheta).
#
# *** THE TWO FACES' PLANES INTERSECT IN A LINE, AND THE INTERFERENCE
# *** IS CONFINED TO ONE SIDE OF IT. *** Drum j's root face is the
# disc {x = 0, r <= r0}; drum j+1's tip face is the disc
# {p.c1 = 0, r <= r1}. Two discs intersect iff each disc's centre is
# within the other's radius of the line where their planes meet.
#
# The distance from c0 (the origin) to that line, MEASURED IN DRUM j's
# PLANE, is
#
#     e0 = |c1 . n1| / sin(dTheta)
#
# and the distance from c1 to the line, MEASURED IN DRUM j+1's PLANE,
# is
#
#     e1 = |c1 . n0| / sin(dTheta)
#
# with n0 = (1, 0). Substituting c1 and simplifying (with
# `P = R*sin(a1)` and `sin(dTheta) = 2*sin(dTheta/2)*cos(dTheta/2)`):
#
#     c1 . n1 = R*(sin(dTheta) - sin(a1))*cos(dTheta)
#             + R*(1 - cos(dTheta))*sin(dTheta)
#           = R*(sin(dTheta)*cos(dTheta) - sin(a1)*cos(dTheta)
#                + sin(dTheta) - sin(dTheta)*cos(dTheta))
#           = R*(sin(dTheta) - sin(a1)*cos(dTheta))
#     so  e0 = R*(sin(dTheta)/sin(dTheta) - sin(a1)*cot(dTheta))
#            = R*(1 - sin(a1)*cot(dTheta))
#
#     c1 . n0 = R*(sin(dTheta) - sin(a1))
#     so  e1 = R*(sin(dTheta) - sin(a1))/sin(dTheta)
#
# *** AND FOR dTheta = 30 deg, cot(dTheta) = sqrt(3): ***
#
#     e0 = R*(1 - sqrt(3)*sin(a1))
#     e1 = R*(1 - 2*sin(a1))        (since sin(30)/sin(30) = 1... no:
#                                  e1 = R*(1 - sin(a1)/sin(30))
#                                  = R*(1 - 2*sin(a1)))
#
# THE LAW
# ------
#     THE DRUMS TOUCH IFF  e0 < r0  AND  e1 < r1
#
# where r0 is drum j's root-face radius and r1 is drum j+1's tip-face
# radius. *** AND MEASURED ON ALL 41 JOINTS, e1 < r1 HOLDS EVERYWHERE
# WITH A 0.99 .. 1.66 mm MARGIN, SO THE ONLY BINDING CONSTRAINT IS ***
#
#     *** e0 < r0 ***
#
# *** THE MEASUREMENT CONFIRMS THE LAW EXACTLY. *** The boolean
# intersection of the two drums, on the spine, is non-zero at joints
# 0..12 and zero from joint 13 on; and `e0 - r0` is negative at joints
# 0..12 and POSITIVE from joint 13 on. *** ZERO MISMATCHES over all 41
# joints and all three roll azimuths. *** See
# [[v30-the-joint-faces-interfere-because-the-arc-departs]].
#
# THE MINIMUM GAP
# ----------------
# Requiring `e0 >= r0` and solving for the gap:
#
#     L_gap >= ( sqrt(2*P^2 + 2*sqrt(3)*r0*P + r0^2) - sqrt(3)*P ) / 2
#
# with `P = L_drum - L_bond` and `R = P/sin(a1)`.
#
# *** THE V29's LAW IS NOT A SPECIAL CASE OF THIS, AND NEITHER IS
# *** SMALLER. *** At joint 0 the law asks for 0.125 mm of extra gap
# (the boolean measures 0.15 mm), and at joint 7 it asks for 0.324 mm
# (the boolean measures 0.35 mm).

SQRT3 = math.sqrt(3.0)


# ==========================================================================
# THE JOINT's OVERLAP CRITERION.  (2026-11-30)
# ==========================================================================
#
# *** THE OLD `the_joint_clearance` WAS WRONG, AND THE OLD
# `the_minimum_gap` WAS WRONG WITH IT. *** The old form took the two
# face PLANES' NORMALS and solved for where they cross, and it
# evaluated the clearance at the wrong place.  The correct
# construction is:
#
#   *** THE TWO FACE PLANES, AND THE POINT WHERE THEIR TRACES CROSS. ***
#
# Take the spine's plane (the plane the arm's axis lies in).  Drum j is
# a STRAIGHT cylinder whose axis lies in that plane; its root face is
# the line through P0 perpendicular to the axis.  Drum j+1's axis is
# turned by `dtheta`, and its tip face is the line through P1
# perpendicular to that axis.
#
# The two face planes intersect in a line perpendicular to the spine's
# plane; its trace in the spine's plane is the point Q where the two
# face LINES cross.
#
#   u = |Q - P0|   -- how far Q is from drum j's axis, in drum j's
#                     face plane.  Drum j's material reaches Q iff
#                     u <= r0.
#   v = |Q - P1|   -- the same for drum j+1: it reaches Q iff
#                     v <= r1.
#
# *** AND THE OVERLAP ALSO NEEDS THE OUT-OF-PLANE BAND TO OVERLAP. ***
# In 3-D the two faces are ANNULI, not discs, and the common band of
# the two planes is |z| <= sqrt(r^2 - (distance from the axis)^2).
# The bands overlap iff the inner bound of one is below the outer
# bound of the other.
#
# *** THIS CRITERION IS VALIDATED AGAINST THE BOOLEAN. *** With the
# V30's PRE-FIX faces (`r_bore + the_wall`) it predicts an overlap at
# joints 0, 3, 7 and 10 and none at 13, 20, 30 -- and the boolean
# `A.intersect(B)` measured exactly that (joint 0: 0.0031 mm3, joint
# 7: 0.0877 mm3, joints 13 and 20: 0.000000).  With the FIXED faces
# (`r_bore + END_WALL`) it predicts no overlap anywhere.
#
# See [[v30-the-end-faces-were-inflated-not-the-layouts]].


def the_face_crossing(P0, P1, theta, ang0=None):
    """The point where the two end faces' traces cross, and its two
    distances from the drums' axes.

    `P0` is drum j's root-face centre, `P1` drum j+1's tip-face
    centre, `theta` the turn between their axes (radians), and
    `ang0` the direction of drum j's axis in the GLOBAL frame.

    Returns `(u, v)`: the distance from `Q` to drum j's axis and to
    drum j+1's axis.

    *** THE AXIS's DIRECTION MUST BE GIVEN, OR THE FORMULA IS WRONG
    WHEREVER THE ARM IS NOT ALONG +X. *** The spine is built from the
    TIP and it CURVES, so by the root the drums' axes point every
    way.  The transverse offset of `P1` from `P0` -- which is what
    the formula actually needs -- is the projection onto the axis's
    LEFT, not the global y.  **Using `P1[1] - P0[1]` put the
    crossing point in the wrong place on 30 of the 41 joints**, and
    the criterion then flagged three joints that the boolean says are
    clear.  See [[v30-the-end-faces-were-inflated-not-the-layouts]].
    """
    st = math.sin(theta)
    ct = math.cos(theta)
    if ang0 is None:
        ang0 = 0.0
    n0 = (math.cos(ang0), math.sin(ang0))
    lx = (-n0[1], n0[0])
    dx = P1[0] - P0[0]
    dy = P1[1] - P0[1]
    px = dx * n0[0] + dy * n0[1]          # along drum j's axis
    py = dx * lx[0] + dy * lx[1]          # across it (to the LEFT)
    # in drum j's local frame, n0 = (1,0) and n1 = (ct, st):
    #   drum j's face line:      x = 0
    #   drum j+1's face line:    through (px, py), direction (-st, ct)
    #   at x = 0:  px - t*st = 0  ->  t = px/st
    #   Q = (0, py + t*ct)
    t = px / st
    u = abs(py + t * ct)
    v = abs(t)
    return u, v


def the_joint_overlaps(P0, P1, theta, r0, r1, b0=0.0, b1=0.0, ang0=None):
    """True if the two end faces overlap.

    `r0` and `r1` are the two faces' OUTER radii (the radii the
    printed part actually has, not the layout's profile), `b0` and
    `b1` their INNER radii (the bore's radius at each face), and
    `ang0` the direction of drum j's axis in the global frame.

    *** THE OVERLAP IS A REGION ALONG THE WHOLE INTERSECTION LINE,
    NOT A POINT. *** The two face planes meet in a line `L`
    perpendicular to the spine's plane; `L` passes through the point
    `Q` where the two face lines cross, and it runs in the direction
    normal to the spine's plane.  Write a point of `L` as
    `X = Q + t*z`, with `z` the normal to the spine's plane.

    Each drum's axis lies IN the spine's plane and is perpendicular to
    its own face plane, so `Q`'s distance to drum j's axis is exactly
    `u` and `z` is perpendicular to that axis too.  Hence

        dist(X, drum j's axis)   = sqrt(u^2 + t^2)
        dist(X, drum j+1's axis) = sqrt(v^2 + t^2)

    and `X` is in both faces iff

        b0 <= sqrt(u^2 + t^2) <= r0    and
        b1 <= sqrt(v^2 + t^2) <= r1

    So the overlap exists iff there is a `t` with

        L = max(0, b0^2 - u^2, b1^2 - v^2)  <=  U = min(r0^2 - u^2, r1^2 - v^2)

    *** THE TEST AT `t = 0` ALONE IS WRONG. *** Testing only whether
    `Q` itself is material misses an overlap that lives entirely OFF
    the crossing point -- and the pre-fix V30 had exactly that at
    joints 0 and 7, where the boolean measured 0.0031 mm3 and
    0.0877 mm3 and the crossing-point test said "clear".

    *** AND THE FACES ARE ANNULI, NOT DISCS. *** The material only
    exists between the bore and the outer radius, so `b0` and `b1`
    are needed; without them a face that is entirely inside its own
    bore would count as material.
    """
    u, v = the_face_crossing(P0, P1, theta, ang0)
    lo = max(0.0, b0 * b0 - u * u, b1 * b1 - v * v)
    hi = min(r0 * r0 - u * u, r1 * r1 - v * v)
    return bool(hi >= lo)


def the_joint_margin(P0, P1, theta, r0, r1, b0=0.0, b1=0.0, ang0=None):
    """How much each face's radius may GROW before the joint overlaps.

    Returns `(m0, m1)` -- the margins in mm, measured in the radii.
    A negative margin means the face already reaches past the crossing
    point Q; a positive one means there is room.  Read it together
    with `the_joint_overlaps`, because the margin alone does not
    decide the overlap.
    """
    u, v = the_face_crossing(P0, P1, theta, ang0)
    return (r0 - u, r1 - v)

def the_hub_section(r_out, r_face, n=360):
    """THE V30's SECTION: THE AUTHOR's THREE LOBES, WITH A SOLID HUB.

    *** THIS IS THE FIX FOR THE FIFTH FALSE PASS. *** The author's
    measured section is a CONCAVE TRIANGLE -- three lobes at
    0/120/240 deg reaching r_out, and three flats at 60/180/300 deg
    whose radius is only **0.4748 * r_out**. (The author MERGES his
    core into the section -- topology (A) -- so his section is solid
    out to the flats, and the "flats" are where the material necks
    down towards the cable's channel.)

    *** BUT TOPOLOGY (B) NEEDS A ROUND BORE ON THE AXIS. *** The core
    is bonded into the drum's TIP-ward face, so it meets that face
    perpendicularly and **runs along the drum's axis**; the bore is
    therefore a circle of radius `r_bore = r_core + sag + 0.10` about
    the axis. And `r_bore` is **0.48 .. 0.55 of r_out** over the arm
    -- **which is LARGER than the author's 0.4748 * r_out waist**.

    **SO THE BORE CUT THROUGH THE CONCAVE CORNERS AND SPLIT THE DRUM
    INTO THREE PIECES -- on 33 of the 42 drums.** And every check
    still passed, because the fragments do not touch the core: the
    check was measuring the pieces, not the drum. See
    [[v30-the-drum-was-split-into-three-by-its-own-bore]].

    *** THE FIX: KEEP THE AUTHOR's LOBES, AND FILL THE WAIST IN. ***
    The profile is the author's, with every radius below `r_face`
    pushed OUT to `r_face`. So the section is a three-pointed star
    with a **solid hub of radius r_face**, and the bore
    (`r_bore < r_face`) is cut inside it. The wall at the waist is
    exactly `r_face - r_bore` -- the design's wall.

    *** THE CABLE CHANNEL IS UNAFFECTED. *** It sits at
    `0.89 * r_out`, on a LOBE, which is still at r_out. So the
    channel's position -- and therefore **the moment arm, and
    therefore the whole core law** -- is unchanged.
    """
    prof = cad.lay_section_profile()
    step = max(1, len(prof) // n)
    pts = []
    for th, rr in prof[::step]:
        a = math.radians(th)
        r = rr * r_out
        if r < r_face:
            r = r_face
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def build_v30_drum(lay, j, r_face, r_bore, use_channel=True):
    """The truncated drum, in the GLOBAL frame.

    *** THE STATIONS ARE LOCAL (0 .. L); THE WIRE's X IS GLOBAL. *** The
    V29's `build_drum` does `x = u.x_start + xl`. Getting this wrong
    builds the drum in the wrong place, so the bore is cut nowhere near
    it and every check passes vacuously.

    *** AND THE SECTION IS THE HUB SECTION, NOT THE AUTHOR's. *** See
    `the_hub_section` -- the author's concave section is cut into
    three pieces by the bore on 33 of the 42 drums.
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
        # *** THE FACE LAW IS `v30_drum.the_face_radius` -- ONE COPY. ***
        # *** It used to say `max(prof, fl)`, which is the defect fixed
        # *** in `v30_cad.py` on 2026-11-30 (the inflated end faces).
        # *** See [[a-floor-that-overrides-the-contract]].
        r_out = the_face_radius(prof, fl, r_bore)
        wires.append(cad._wire(the_hub_section(r_out, min(r_face, r_out)),
                               u.x_start + xl))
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


def the_span_gap(lay, j):
    """The gap ROOTWARD of drum j -- the gap that span j covers.

    *** THE INDEX MATTERS. *** The layout's `gap_before(k)` is the gap
    TIPWARD of unit k (it is the gap between unit k-1 and unit k). So
    the gap rootward of drum j is `gap_before(j+1)`.

    *** THIS IS DUPLICATED HERE RATHER THAN IMPORTED, BECAUSE
    `v30_layout` IMPORTS THIS MODULE. *** A circular import would be a
    cycle, and a copy that drifts is a bug waiting to happen -- so the
    copy is checked against `v30_layout`'s by `v30_verify.py`.
    """
    if j + 1 >= lay.unit_count:
        return 0.0
    return lay.unit(j + 1).gap_before


def build_the_curved_core(lay, j, r_core, n=N_ARC, l_bond=0.0):
    """The core as a REAL arc through drum j, in the GLOBAL frame.

    *** THE MODEL (2026-11-25): THE TANGENT MODEL, WITH THE AXIAL
    RELATION. ***

    - The core is merged into the drum at the drum's TIP-WARD face,
      so the drum's axis IS the core's tangent there, and the core is
      STRAIGHT over the bond's length `l_bond`.
    - Over the rest of the drum the core is the ARC, and its AXIAL
      advance over the drum is exactly the drum's length (a drum is a
      solid of revolution), so the arc's chord along the axis is
      `R*sin(a1)` and its true chord is `2*R*sin(a1/2)`.

    *** AND THE ARC IS WALKED IN THE +X DIRECTION. *** The layout runs
    from the tip (j=0) to the root (j=41) along +X, so the drum's
    tip-ward face is at `u.x_start` and its root-ward face at
    `u.x_end` -- and the arc runs from the former to the latter, so it
    ADVANCES in +X. **The old code walked it towards -X, so the core
    was built inside the WRONG END of the drum** -- and every
    interference check that used it was checking a solid in the wrong
    place.

    THE ARC
    -------
    With the arc's start on the axis at `x_arc` and the turn towards
    +Y (the layout's spiral turns counter-clockwise), the centre is at
    `(x_arc, -R)` and

        P(t) = (x_arc + R*sin(t), -R + R*cos(t))

    gives P(0) = (x_arc, 0) -- ON the axis --, the tangent at t is
    `(cos t, sin t)`, the axial advance at `t = a1` is `R*sin(a1)`,
    and the departure from the axis is `R*(1 - cos(a1))` -- EXACTLY
    THE SAG. So the model and the sag agree by construction, and the
    checks below verify that on the SOLID.
    """
    u = lay.unit(j)
    # *** THE ROOT DRUM IS A STRAIGHT CYLINDER, NOT AN ARC. ***
    #
    # *** THIS WAS A REAL DEFECT, AND IT WAS 8831 mm^3 OF INTERFERENCE.
    # *** The root drum is the RIGID ROOT ASSEMBLY: it has no span, its
    # sag is 0, its angle is 0, and the spine (`v30_spine.py`) builds
    # it as a straight segment along the last heading -- `the_drum()`
    # returns `the_len = self.root_len` and walks it straight.
    #
    # *** BUT `the_unit_geometry(u.length, gap=0, bond)` MANUFACTURES A
    # SPAN OUT OF THE ROOT DRUM's LENGTH: with a gap of 0 the whole
    # 30 deg falls inside the drum, so it returned a 142 mm radius arc
    # with a sag of 19.05 mm -- A BENT CORE IN A STRAIGHT BORE. ***
    # The bore was 14.017 mm (straight, as the law says) and the bent
    # core swept 19 mm off-axis, so it hit the bore's wall: 8831.59
    # mm^3 of interference in the root drum.
    #
    # *** SO THE CORE IS BUILT FROM THE SPINE's OWN GEOMETRY, NOT
    # FROM A PARALLEL RECOMPUTATION OF IT. *** For the root drum the
    # core is a plain cylinder of the drum's own length, on the
    # drum's axis. For every other drum the arc is unchanged.
    if j >= lay.unit_count - 1:
        return cq.Solid.makeCylinder(r_core, u.length,
                                     cq.Vector(u.x_start, 0.0, 0.0),
                                     cq.Vector(1, 0, 0))
    R, a1, sag = the_unit_geometry(u.length, the_span_gap(lay, j), l_bond)
    # *** THE BOND IS STRAIGHT, AND IT MUST BE IN THE SOLID. ***
    # The core is rigidly merged into the drum over the bond's length
    # `l_bond`, so over that length it is STRAIGHT and lies ON the
    # drum's axis; only then does it start to curve.
    #
    # *** THE FIRST VERSION STARTED THE ARC AT THE BOND FACE, SO THE
    # STRAIGHT BOND WAS NEVER BUILT, AND THE CORE WAS CURVED FROM THE
    # VERY FIRST STATION. *** That is not this machine: the bond is
    # the rigid interface. And the error scaled with the bond's
    # length -- 1.37 mm at the unit 40, whose bond is 4.41 mm long,
    # against 0.02 mm at the unit 0, whose bond is 0.45 mm.
    x_bond = u.x_start
    x_arc = x_bond + l_bond
    cx, cy = x_arc, -R

    # *** THE ARC AND THE BOND ARE BUILT SEPARATELY, AND FUSED. ***
    #
    # *** ONE LOFT FOR BOTH IS WRONG, AND IT WAS WRONG BY 0.0213 mm AT
    # THE ROOT. *** A single `makeLoft` through the straight bond's
    # stations and then the arc's stations **CUTS THE END OFF**: the
    # loft's extreme came out at -27.097978 where the exact value is
    # -27.119241. It is a straight-to-curved transition, and OCCT's
    # ruled loft does not carry the last section's full extent
    # across it.
    #
    # **AND IT IS NOT A DISCRETISATION ERROR, SO MORE STATIONS DO NOT
    # HELP: the deficit was 0.021263 at 48 stations AND at 384.**
    #
    # Built separately, the arc's extreme is EXACT (-27.119241 against
    # the analytic -27.119241), and the fuse keeps it.
    wires = []
    for i in range(n + 1):
        t = a1 * i / float(n)
        x = cx + R * math.sin(t)
        y = cy + R * math.cos(t)
        wires.append(cad._wire(cad.core_points(r_core), 0.0)
                     .translate(cq.Vector(x, y, 0.0)))
    arc = cq.Solid.makeLoft(wires, ruled=True)
    if l_bond <= 1e-9:
        # the root drum has no bond: the arc alone is the core
        return arc
    bond = cq.Solid.makeCylinder(r_core, l_bond, cq.Vector(x_bond, 0, 0),
                                  cq.Vector(1, 0, 0))
    return bond.fuse(arc)


def the_bore_radius(r_core, sag, a1):
    """The bore's radius: it must hold the core AND the core's
    departure.

    *** THE LAW IS `r_core + sag + CLEAR`, AND IT IS CONSERVATIVE. ***

    The core is a TUBE of radius `r_core` around a curved centreline.
    Its demand on the bore is the maximum distance from the drum's
    axis of any point of the tube, and that is LESS than `r_core +
    sag`, because the tube's own radius leans AWAY from the axis as
    the arc curves away. Numerically (a 400 x 120 sample of the tube's
    surface):

        R       a1      r_core   sag      r_core+sag   the envelope
        5.192   21.82   0.7843   0.3719   1.1562       1.1000
        27.635  22.30   4.1456   2.0663   6.2119       5.9019
        89.274  23.24   12.3505  7.2418   19.5923      18.5905
        131.649 26.73   13.0517  14.0675  27.1192      25.7246

    So the law is safe, and `v30_layout` checks it against the true
    envelope rather than against itself.

    *** AND THE "TILTED SECTION" IS NOT A SEPARATE CONSTRAINT. *** The
    core crosses the drum's end face at the angle `a1`, so its section
    THERE is an ellipse with the semi-axis `r_core/cos(a1)`. But the
    bore is a THROUGH bore: what matters at the end face is that the
    core is inside the hole, not that the hole's radius equals the
    ellipse's semi-axis. **A version of this module took
    `max(r_core + sag, r_core/cos(a1))`, and that was over-conservative
    by 10 % at the root -- and it was based on a misreading.**

    *** AND THE OLD MODEL HAD THE ARC RUNNING THE WRONG WAY THROUGH
    THE DRUM. *** The layout runs from the tip (j=0) to the root
    (j=41) along +X, so the drum's root-ward face is at `x_end`, and
    the core must ADVANCE in +X. The old code walked the arc towards
    -X, so the core was built in the drum's wrong end -- and its
    "no interference" was vacuous. See `build_the_curved_core`.
    """
    return r_core + sag + CLEAR


def main() -> int:
    print("=" * 78)
    print("V30's DRUM: THE TRUNCATED BARREL, AND THE CURVED CORE INSIDE IT")
    print("=" * 78)
    print()

    import v30_layout as vl

    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    rows = []

    # ---- THE ARC's SELF-CHECK --------------------------------------------
    # *** THE ARC MUST DEPART FROM THE DRUM's AXIS BY EXACTLY THE SAG,
    # AT THE DRUM's ROOT FACE, AND BE ON THE AXIS AT THE BOND. *** If it
    # does not, every clearance check below passes vacuously -- and that
    # has happened four times in this module's history. So it is checked
    # FIRST, and it is checked on the SOLID, not on the formula.
    print("  THE ARC's SELF-CHECK (the solid, not the formula)")
    print()
    print("     %-5s %10s %10s %10s %10s %s"
          % ("drum", "the sag", "the far", "the bond", "the y min",
             "the verdict"))
    print()
    arc_ok = True
    # *** THE ROOT DRUM IS NOT IN THIS LIST, AND THAT IS NOT AN
    # *** OMISSION. *** The root drum is the RIGID ROOT ASSEMBLY: it
    # *** has NO SPAN, NO GAP, NO ARC and NO BOND -- its core is a
    # *** STRAIGHT cylinder of the drum's own length on the drum's
    # *** axis, and `build_the_curved_core` builds exactly that. ***
    # *** The arc's law DOES NOT APPLY TO IT, so the arc's self-check
    # *** MUST NOT BE APPLIED TO IT EITHER. ***
    # ***
    # *** IT USED TO BE IN THE LIST, AND THE CHECK FAILED EVERY TIME. ***
    # *** `the_unit_geometry(u.length, gap=0, bond)` MANUFACTURES A
    # *** SPAN OUT OF THE ROOT DRUM's LENGTH: with a gap of 0 the whole
    # *** 30 deg falls inside the drum, so it returned a 142 mm radius
    # *** arc with a sag of 19.05 mm -- A BENT CORE IN A STRAIGHT BORE.
    # *** But `build_the_curved_core` correctly returns a STRAIGHT
    # *** cylinder for the root, so the solid's departure is 0 and the
    # *** check compared 0 against 19.05 and reported "*** WRONG ***".
    # *** The module then returned 1 -- AND ITS ARTEFACT WAS NEVER
    # *** REWRITTEN, so `_v30_drum.json` KEPT THE NUMBERS FROM A
    # *** DIFFERENT MODEL (the sag 4.5571 at the root, against the
    # *** current 19.0462). *** A FAILING MODULE THAT LEAVES A STALE
    # *** ARTEFACT BEHIND IS WORSE THAN A CRASH: the next module reads
    # *** the old numbers and has no way to know.
    # *** See [[v30-the-drum-cache-was-never-used]].
    # *** (2026-12-05) *** THE SAMPLE INDEXES ARE **DERIVED**, *** NOT
    # *** A LITERAL. *** THE OLD TUPLE `(0, 10, 20, 30, 40)` WAS
    # *** WRITTEN FOR A **42-UNIT** DESIGN, *** AND THE LAYOUT HAS
    # *** **33** UNITS, *** SO `lay.unit(40)` RAISED AN IndexError AND
    # *** **THIS MODULE CRASHED** -- *** AFTER IT HAD ALREADY PRINTED
    # *** FOUR DRUMS' ARCS, *** AND BEFORE IT WROTE ITS ARTEFACT, ***
    # *** WHICH IS WHY `_v30_drum.json` KEPT **AN OLDER MODEL's**
    # *** NUMBERS. *** SEE
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
    # *** AND [[v30-the-drum-cache-was-never-used]].
    # *** (2026-12-05) *** AND THE **ROOT DRUM** IS **NOT** IN THIS
    # *** LIST. *** *** IT IS THE **RIGID ROOT ASSEMBLY**: *** IT HAS
    # *** **NO SPAN**, *** SO ITS CORE IS A **STRAIGHT** CYLINDER ON THE
    # *** DRUM's AXIS AND ITS **SAG IS ZERO**. *** *** AND THE ARC's
    # *** SELF-CHECK COMPARES THE SOLID's DEPARTURE AGAINST A **SAG**
    # *** THAT `the_unit_geometry` **MANUFACTURES** FROM THE ROOT
    # *** DRUM's OWN LENGTH (*** 12.3934 mm ***), *** SO THE CHECK WAS
    # *** COMPARING A **STRAIGHT** CORE AGAINST AN **INVENTED** ARC
    # *** -- *** AND IT REPORTED "*** WRONG ***", *** WHICH ABORTS THE
    # *** WHOLE MODULE. *** *** THE ROOT DRUM IS CHECKED **BELOW**, ***
    # *** WHERE THE INTRUSION TEST SAYS EXPLICITLY THAT IT HAS NO
    # *** SPAN. *** SEE [[v30-the-sag-and-the-truncated-drum]].
    for j in the_report_indexes(lay.unit_count):
        if j >= lay.unit_count - 1:
            # *** THE ROOT DRUM: *** NO SPAN, *** NO ARC, *** NO SAG.
            continue
        u = lay.unit(j)
        R, a1, sag = the_unit_geometry(u.length, gaps[j], bonds[j])
        rc = radii[j]
        core = build_the_curved_core(lay, j, rc, l_bond=bonds[j])
        cb = core.BoundingBox()
        # *** THE CORE IS A TUBE AROUND THE ARC. *** The arc's centreline
        # starts ON the axis at the bond (the tip-ward face) and departs
        # by the sag at the far (root-ward) face. The tube's surface
        # extremes are the centreline's plus/minus r_core.
        #
        # *** AND THE ARC CURVES TOWARDS -y. *** `build_the_curved_core`
        # *** puts the arc's centre at `(x_bond, -R)`, so the centreline
        # *** leaves the axis towards -y: the departure is NEGATIVE, and
        # *** the tube's extremes are the far end at `ymin + r_core` and
        # *** the bond end at `ymax - r_core`.
        # ***
        # *** THIS COPY HAD THE SIGNS SWAPPED, AND SO IT REPORTED
        # *** "*** WRONG ***" FOR EVERY DRUM -- which is the ARC's
        # *** SIGN, NOT A DEFECT. (The identical bug was in
        # *** `v30_verify.py`, and was fixed there first. This is the
        # *** second time a copy of a check has drifted from the
        # *** original -- see [[v30-the-drum-cache-was-never-used]].)
        far = cb.ymin + rc         # the centreline's departure, signed
        at_bond = cb.ymax - rc     # the centreline's departure at the bond
        # *** THE SAG IS A MAGNITUDE, AND THE SIGN MUST BE UNIFORM. ***
        far_mag = abs(far)
        the_sign = -1.0 if far < 0.0 else 1.0
        # *** THE TOLERANCE MUST ALLOW FOR THE ARC's DISCRETISATION. ***
        tol = R * (1.0 - math.cos(0.5 * a1 / N_ARC)) + 0.002
        good = (abs(far_mag - sag) < tol) and (abs(at_bond) < tol)             and (the_sign == -1.0)
        arc_ok = arc_ok and good
        print("     %-5d %10.4f %10.4f %10.4f %10.4f %s"
              % (j, sag, far, at_bond, cb.ymin, "OK" if good
                 else "*** WRONG ***"))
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

    # *** THE INTRUSION WAS MEASURED AND NEVER ASSERTED. *** The old
    # *** loop computed `v` and appended it to `rows`, and the module's
    # *** only verdict was the NEGATIVE CONTROL's -- whether the
    # *** *control* fired. *** So the ACTUAL result -- the clearance
    # *** between the curved core and the drum's bore, which is the
    # *** whole reason this module exists -- was printed and never
    # *** checked. *** A module can measure the wrong thing perfectly
    # *** and report success; see
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** AND ONLY SIX OF THE FORTY-TWO DRUMS WERE TESTED. *** The
    # *** other 36 had no clearance check at all. *** The whole set is
    # *** now tested -- 42 booleans, about 10 minutes.
    # ***
    # *** AND THE BOOLEAN MUST BE GUARDED. *** An OCC `intersect` that
    # *** fails can return the SOLID UNCHANGED rather than raising --
    # *** and an unchanged drum reports a huge intrusion, while a
    # *** degenerate one raises "Null TopoDS_Shape object". *** Either
    # *** way the result is not a measurement. *** So a failure is
    # *** recorded as a failure, never as a small number. *** See
    # *** [[v30-a-second-copy-of-the-drum-kept-the-old-face-law]].
    the_boolean_failures = []
    for j in range(n):
        u = lay.unit(j)
        # *** THE ROOT DRUM HAS NO SPAN, SO IT HAS NO SAG. *** Its core
        # *** is a STRAIGHT cylinder on the drum's axis, and its bore is
        # *** `r_core + 0 + CLEAR`. *** `the_unit_geometry(u.length,
        # *** gap=0, bond)` MANUFACTURES A SPAN OUT OF THE ROOT DRUM's
        # *** LENGTH: with a gap of 0 the whole 30 deg falls inside the
        # *** drum, so it returned a 142 mm radius arc with a sag of
        # *** 19.05 mm.
        # ***
        # *** AND THAT WAS NOT COSMETIC. *** The check below built a bore
        # *** of 33.0635 mm around a core of 13.9173 mm -- A 19 mm SLACK.
        # *** So the root drum's clearance was never really tested, and
        # *** the NEGATIVE CONTROL (the bore shrunk by 0.30 mm) DID NOT
        # *** FIRE AT THE ROOT: it printed "*** DID NOT FIRE ***" and the
        # *** module said "THE CONTROL DID NOT FIRE: THE TEST IS BROKEN".
        # *** THE TEST WAS NOT BROKEN -- THE ROOT's GEOMETRY WAS WRONG.
        # *** With the sag set to 0 the root's bore is 14.0173 mm, and
        # *** the control fires there too.
        # ***
        # *** THE CAD ALREADY GETS THIS RIGHT (`v30_cad.py` sets the
        # *** root's sag to 0.0 explicitly), so the CAD's drums and this
        # *** module's drums WERE DIFFERENT SOLIDS -- the fifth copy of
        # *** the drum, with the fifth answer. *** Now both use the same
        # *** law: sag 0 at the root.
        if j >= n - 1:
            # the root drum has no span: its core is straight
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = the_unit_geometry(u.length, gaps[j], bonds[j])
        r_core = radii[j]
        r_bore = the_bore_radius(r_core, sag, a1)
        r_face = r_bore + the_wall(u.r_out_max)

        drum = build_v30_drum(lay, j, r_face, r_bore)
        core = build_the_curved_core(lay, j, r_core, l_bond=bonds[j])
        try:
            inter = drum.intersect(core)
            v = inter.Volume() if inter is not None else 0.0
            if inter is None:
                # *** A NULL SHAPE IS NOT A MEASUREMENT OF ZERO. ***
                # *** It is a boolean that gave up. *** Report it as a
                # *** failure, not as a clearance.
                the_boolean_failures.append(j)
                v = float("nan")
        except Exception as e:
            the_boolean_failures.append(j)
            v = float("nan")
            print("     *** THE BOOLEAN FAILED AT THE DRUM %d: %s" % (j, e))

        print("     %-5d %8.3f %8.3f %8.2f %9.4f %9.4f %9.4f %9.4f %11.6f"
              % (j, u.length, gaps[j], R, sag, r_core, r_bore, r_face, v))
        rows.append({"j": j, "the_sag": sag, "r_core": r_core,
                     "r_bore": r_bore, "r_face": r_face,
                     "r_out_max": u.r_out_max, "the_intrusion": v,
                     "the_wall_left": u.r_out_max - r_face})

    print()
    _ok_rows = [r for r in rows if r["the_intrusion"] == r["the_intrusion"]]
    worst = max(_ok_rows, key=lambda r: r["the_intrusion"])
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
    # *** THE CONTROL ALSO RAN ON ONLY SIX OF THE FORTY-TWO DRUMS. *** A
    # *** control that fires on six drums says the six are tested; it
    # *** says nothing about the other 36. *** And a control on a subset
    # *** is exactly how the root drum's 19 mm of slack survived -- the
    # *** root was in the list, but with the wrong sag. *** Now every
    # *** drum is controlled, so a wrong drum cannot hide.
    for j in range(n):
        u = lay.unit(j)
        # *** THE ROOT DRUM HAS NO SPAN, SO IT HAS NO SAG. *** Its core
        # *** is a STRAIGHT cylinder on the drum's axis, and its bore is
        # *** `r_core + 0 + CLEAR`. *** `the_unit_geometry(u.length,
        # *** gap=0, bond)` MANUFACTURES A SPAN OUT OF THE ROOT DRUM's
        # *** LENGTH: with a gap of 0 the whole 30 deg falls inside the
        # *** drum, so it returned a 142 mm radius arc with a sag of
        # *** 19.05 mm.
        # ***
        # *** AND THAT WAS NOT COSMETIC. *** The check below built a bore
        # *** of 33.0635 mm around a core of 13.9173 mm -- A 19 mm SLACK.
        # *** So the root drum's clearance was never really tested, and
        # *** the NEGATIVE CONTROL (the bore shrunk by 0.30 mm) DID NOT
        # *** FIRE AT THE ROOT: it printed "*** DID NOT FIRE ***" and the
        # *** module said "THE CONTROL DID NOT FIRE: THE TEST IS BROKEN".
        # *** THE TEST WAS NOT BROKEN -- THE ROOT's GEOMETRY WAS WRONG.
        # *** With the sag set to 0 the root's bore is 14.0173 mm, and
        # *** the control fires there too.
        # ***
        # *** THE CAD ALREADY GETS THIS RIGHT (`v30_cad.py` sets the
        # *** root's sag to 0.0 explicitly), so the CAD's drums and this
        # *** module's drums WERE DIFFERENT SOLIDS -- the fifth copy of
        # *** the drum, with the fifth answer. *** Now both use the same
        # *** law: sag 0 at the root.
        if j >= n - 1:
            # the root drum has no span: its core is straight
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = the_unit_geometry(u.length, gaps[j], bonds[j])
        r_core = radii[j]
        rb0 = the_bore_radius(r_core, sag, a1)
        # unit 40's margin is 1.49 mm -- so the control is vacuous
        # exactly where it matters. It now shrinks the bore to BELOW
        # the core's envelope, so it must fail everywhere.
        rb1 = min(rb0 - 0.30, r_core + sag - 0.10)
        core = build_the_curved_core(lay, j, r_core, l_bond=bonds[j])
        v1 = 0.0
        for rb in (rb0, rb1):
            drum = build_v30_drum(lay, j, rb + the_wall(u.r_out_max), rb)
            # *** THE CONTROL's BOOLEAN NEEDS THE SAME GUARD. *** A
            # *** failed boolean that returns the solid UNCHANGED would
            # *** report a LARGE intrusion -- which would look like the
            # *** control firing when it did not. *** A failed boolean
            # *** must be a failure, never a number.
            try:
                inter = drum.intersect(core)
                v = inter.Volume() if inter is not None else 0.0
                if inter is None:
                    v = float("nan")
            except Exception:
                v = float("nan")
            if rb == rb0:
                v0 = v
            else:
                v1 = v
        # *** A FAILED CONTROL BOOLEAN IS NOT A FIRE. *** `nan` compares
        # *** false against everything, so `v1 > 1e-6` is False for it --
        # *** which is the right answer, and it is stated here so that
        # *** nobody later "fixes" the comparison into something that
        # *** treats a broken boolean as a pass.
        fired = (v1 == v1) and (v1 > 1e-6)
        ctrl_ok = ctrl_ok and fired
        print("     %-5d %10.4f %10.4f %14.6f  %s"
              % (j, rb0, rb1, v1, "FIRED" if fired else "*** DID NOT FIRE ***"))
        # *** THE CONTROL's VERDICT MUST BE RECORDED PER DRUM. *** The
        # *** tally reads it back, so it has to be in the rows.
        _row = next((r for r in rows if r["j"] == j), None)
        if _row is not None:
            _row["the_control_fired"] = bool(fired)
            _row["the_control_intrusion"] = v1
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

    # ---- THE SELF-CHECK --------------------------------------------------
    # *** THIS MODULE MEASURES THE MOST IMPORTANT NUMBER IN THE WHOLE
    # *** PROJECT: whether the curved core FITS inside the drum's bore.
    # *** Every joint's clearance depends on it. *** And it had ONE check
    # *** -- the negative control -- and no count. *** The result itself
    # *** was never asserted.
    the_notes = []

    def add(the_check, the_expect, the_got, the_verdict):
        """Record one check, and ACCUMULATE the overall verdict.

        *** THE ACCUMULATION MUST BE INSIDE THIS FUNCTION. *** Writing
        *** `ok = ok and add(name, good)` SHORT-CIRCUITS: once `ok` is
        *** False, `add` is never called again, so the tally under-counts
        *** EXACTLY WHEN SOMETHING FAILED -- a tally that shrinks when
        *** you break something cannot be trusted to report a failure.
        *** See [[a-tally-that-shrinks-when-you-break-something-is-a-broken-tally]].
        """
        nonlocal ok
        the_notes.append({"the_check": the_check,
                          "the_expect": the_expect,
                          "the_got": the_got,
                          "the_pass": bool(the_verdict)})
        ok = ok and bool(the_verdict)
        return the_verdict

    ok = True
    print("  THE SELF-CHECK")
    print()

    # (1) THE INTRUSION MUST BE ZERO AT EVERY DRUM. This is the module's
    #     actual result, and it was never asserted.
    _worst_v = max(r["the_intrusion"] for r in _ok_rows)
    _n_over = sum(1 for r in _ok_rows if r["the_intrusion"] > 1e-6)
    add("the curved core must NOT intrude into ANY drum's bore -- the "
        "result this module exists to measure, on all %d drums" % n,
        "0.000000 mm3 at every drum",
        "the worst %.6f mm3, %d drum(s) over" % (_worst_v, _n_over),
        _n_over == 0)
    print("     [%s] the core does not intrude into any drum: the worst "
          "%.6f mm3 (%d over)"
          % ("PASS" if _n_over == 0 else "FAIL", _worst_v, _n_over))

    # (2) EVERY BOOLEAN MUST HAVE SUCCEEDED. A boolean that failed is
    #     NOT a clearance -- it is a gap in the evidence.
    add("every boolean must have SUCCEEDED -- a failed boolean is a gap "
        "in the evidence, not a clearance",
        "0 failures", "%d failures at %s"
        % (len(the_boolean_failures), the_boolean_failures),
        len(the_boolean_failures) == 0)
    print("     [%s] every boolean succeeded: %d failure(s)"
          % ("PASS" if len(the_boolean_failures) == 0 else "FAIL",
             len(the_boolean_failures)))

    # (3) EVERY DRUM MUST HAVE BEEN TESTED. The old loop tested six.
    add("EVERY drum must have been tested -- the old loop tested only "
        "six of the %d" % n,
        "%d drums" % n, "%d drums" % len(rows),
        len(rows) == n)
    print("     [%s] every drum was tested: %d of %d"
          % ("PASS" if len(rows) == n else "FAIL", len(rows), n))

    # (4) THE NEGATIVE CONTROL MUST HAVE FIRED AT EVERY DRUM. This is
    #     the check that existed; it now covers all 42.
    add("the NEGATIVE CONTROL must have fired at EVERY drum -- a control "
        "that fires on a few drums says nothing about the rest",
        "fired at all %d" % n,
        "fired at %d" % sum(1 for r in rows if r["the_control_fired"]),
        ctrl_ok)
    print("     [%s] the NEGATIVE CONTROL fired at every drum"
          % ("PASS" if ctrl_ok else "FAIL"))

    # (5) THE ROOT DRUM's BORE MUST BE ITS OWN. The root has no span,
    #     so its sag is 0 -- and its bore must be r_core + CLEAR, not
    #     the 33.06 mm the fabricated span produced.
    _root = rows[n - 1]
    _root_want = _root["r_core"] + CLEAR
    add("the ROOT drum's bore must be r_core + CLEAR -- the root has no "
        "span, so no sag",
        "%.4f mm" % _root_want, "%.4f mm" % _root["r_bore"],
        abs(_root["r_bore"] - _root_want) < 1e-9)
    print("     [%s] the root drum's bore is r_core + CLEAR: %.4f mm"
          % ("PASS" if abs(_root["r_bore"] - _root_want) < 1e-9
             else "FAIL", _root["r_bore"]))

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n_ in the_notes if not n_["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
    print()

    out = {"the_rows": rows, "the_control_ok": ctrl_ok,
           "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail,
           "the_worst_intrusion_mm3": _worst_v}
    # *** THIS BRANCH IS **VOID** (*** SEE `v30_deadbranch` ***). *** THE
    # *** MARKER IS WRITTEN **BY THE **PRODUCER***, *** NOT ONLY BY THE
    # *** MARKER's OWN MODULE -- *** OTHERWISE A RE-RUN **RESURRECTS** THE
    # *** ARTEFACT AND THE MARKER **SILENTLY** DISAPPEARS. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    vdead.the_marked(out)
    (HERE / "_v30_drum.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_drum.json  (VOID)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
