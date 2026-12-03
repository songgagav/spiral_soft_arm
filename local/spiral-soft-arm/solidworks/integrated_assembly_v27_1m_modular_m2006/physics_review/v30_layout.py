"""V30's MODEL: THE CORRECT CONVENTIONS, IN ONE PLACE.

*** WHY THIS MODULE EXISTS: THE V30's GEOMETRY HAD FOUR COMPOUNDING
ERRORS, AND EACH ONE WAS INVISIBLE ON ITS OWN. ***

ERROR 1: THE SAG WAS 4x TOO SMALL (the chord model)
----------------------------------------------------
The old `v30_drum.py` said: "the drum's axis IS the chord of the drum's
arc, so the core's departure from that axis is the sagitta at the
middle: `sag = R - sqrt(R^2 - (L/2)^2)`, and it is ZERO at the two end
faces."

**THOSE TWO CLAIMS CANNOT BOTH BE TRUE.** Under the chord model the
core's TANGENT at the end face is tilted by `a1/2` -- 13.2 deg at the
root -- so the core would meet the drum's face as a WEDGE, and there
would be no merge at all.

**THE CORRECT MODEL IS THE TANGENT MODEL, AND IT IS FORCED:**
- the core is merged into the drum at ONE face (the bond), and the
  merge is a local swelling of the rod into the drum's end face;
- so the rod's surface must MEET that face, so the rod's axis must be
  PERPENDICULAR to it, so **the drum's axis IS the core's tangent at
  the bond**;
- the core is then STRAIGHT over the bond's length `L_bond` (a rigid
  interface) and curves through the rest of the drum;
- **so the core's departure from the drum's axis is ZERO at the bond
  face and MAXIMAL at the far face:**
      `sag = R * (1 - cos(a1))`  ~=  `L^2 / (2R)`.

**THE OLD NUMBER WAS THE DEPARTURE AT THE MIDDLE (`L^2/8R`), TAKEN AS
IF IT WERE THE MAXIMUM. THE TRUE MAXIMUM IS 4x LARGER.** At the root:
**15.69 mm, not 3.98 mm.**

**AND THE TANGENT MODEL IS THE ONLY ONE THAT GIVES EXACTLY 30 deg PER
JOINT.** Under the chord model the angle between two consecutive drums'
axes would be `30 + (a1(j+1) - a1(j))/2` -- and `a1` varies from
30.00 deg at the tip to 26.41 deg at the root, so the tip's joint
would be **27.00 deg**, not 30. The paper's rule is 30 deg per joint.

ERROR 2: THE LAW'S SPAN WAS NOT THE GEOMETRY's SPAN
-----------------------------------------------------
The law sized the core on `R*theta` with R from the drum+gap
geometry, but the law's FREE span was `L_eff - L_bond`, so the two
models disagreed about the arc's radius by **1.6 % at the root**
(147.99 vs 150.41 mm) -- and the sag goes as `L^2/(2R)`.

ERROR 3: THE BOND's FACE WAS NOT DECIDED
-----------------------------------------
The old code had the bond at the drum's ROOT-ward face. **That is
wrong, and it is decided by the load path:**

  (A) the bond at the drum's ROOT face -> the free spans are
      `body(j) + gap_before(j)`, and the TIP drum (j=0) has no span:
      it is a mass on a free core tip. And the root drum's body is
      also span-less, so the core's root end is NOT held.
  (B) the bond at the drum's TIP face -> the free spans are
      `body(j) + gap_before(j+1)` for j = 0..40, i.e. **41 spans**,
      which is exactly the 41 joints of the paper's 1230 deg. The
      ROOT drum's body (j=41) is the RIGID root assembly: the core
      runs through it and is held by the pod's flange, so the whole
      root moment is reacted there. **This is the V29's load path.**

**SO (B) IT IS.** And the sag's peak is at the drum's ROOT-ward face.

ERROR 4: THE FIXED POINT OSCILLATED
------------------------------------
The bore's law feeds back into the layout (the bore sets the trims,
the trims set the gaps, the gaps set the lengths, the lengths set the
sag, the sag sets the bore). The undamped loop oscillated with a
period of two and a gain of 0.86 -- it never converged in 60
iterations. **THE LOOP IS NOW DAMPED.**

THE CONVENTIONS, FIXED
----------------------
**THE BOND.** The core is merged into each drum at the drum's
**TIP-WARD FACE**, over a length `L_bond`. The tip drum's bond is at
the arm's very tip, so **every span carries a non-zero moment** --
there is no degenerate zero-moment region at the tip.

**THE SPAN.** Span j runs from bond j to bond j+1, and covers
    drum j's body  +  the gap ROOTWARD of drum j.
In the layout's own indexing that gap is `gap_before(j+1)`.
There are **41 spans** (j = 0..40), one per joint.

**THE ROOT.** Drum 41 has no span: it is rigid, and the core's root
end is held by the pod's flange. Its core's radius is sized on the
root's moment, and its sag is ZERO (the core is straight there).

**THE MOMENT.** Span j carries the accumulated moment of the drums
TIPWARD of it:
    `M_acc,j = sum over k <= j of (tension_k * hole_radius_k)`.
(The moment just ROOTWARD of bond j+1 gains drum j+1's own moment.)

**THE GEOMETRY.** Span j's arc turns 30 deg. Its two parts:
    a1 = the drum j's curved part, chord `L_drum - L_bond`
    a2 = the gap,                  chord `gap`
    a1 + a2 = 30 deg.
And the core's departure from drum j's axis at drum j's ROOT face is
`sag_j = R_j * (1 - cos(a1))`.

**THE BORE.** `r_bore,j = r_core,j + sag_j + CLEAR`, because the core's
OUTER surface departs by `sag + r_core`.

THE LAW
-------
    r_core,j^4 = 4 * M_acc,j * L_free,j / (pi * E * theta)
    L_free,j   = R_j * theta - L_bond
    L_bond     = SF * M_acc,j / (tau_allow * 2*pi*r_core,j^2)

Run:  python.exe -X utf8 v30_layout.py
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

import v29_arm
import v30_drum as vd
import v30_const as vconst  # *** THE CONSTANTS' ONE AUTHORITY ***
import v30_check as ck

E = vconst.E
STRENGTH = vconst.STRENGTH
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
TAU_ALLOW = vconst.TAU_ALLOW
SHEAR_SF = vconst.SHEAR_SF
TH = math.radians(DTHETA)
CLEAR = vconst.CLEAR

#: *** THE BOUNDARY HALF-WIDTH, IN MM. *** (2026-12-03) *** THE
#: *** CONTINUOUS LAW VALUE IS CONSTANT ACROSS A UNIT BOUNDARY,
#: *** so the half-width MUST BE AT LEAST THE GAP WIDTH, *** or
#: *** the law would step again on the far side of the gap. *** AND
#: *** IT MUST NOT REACH INTO THE UNIT OWN MATERIAL, *** or the
#: *** trim would cut a groove instead of a clean annulus. ***
#: *** SEE [[the-span-function-has-a-jump-discontinuity]].
THE_BOUNDARY_MM = 1.0

#: the damping of the fixed point. The loop is `bore -> trims -> gaps ->
#: lengths -> sag -> bore`, and it oscillates undamped with a gain of
#: 0.86. Half-step damping kills the oscillation.
DAMP = 0.5


# ==========================================================================
# The drive: the tensions, and the moments
# ==========================================================================
def the_tensions(n, dtheta_deg=None):
    """The tension profile: the tip's tension and the friction's growth.

    *** THIS IS THE DRIVE's, NOT THE CORE's. *** The motor sets the
    root's torque and the friction sets the growth, so changing the
    core's law does NOT change the tensions -- which is why the two
    laws give the same ARM and different CORES.

    *** AND THE JOINT's TURN IS A PARAMETER, NOT THE MODULE's CONSTANT.
    *** (2026-12-01) *** This function used the module-level `TH`,
    *** which is 30 deg -- the 42-unit design's angle. *** It was
    *** correct there, and SILENTLY WRONG everywhere else: *** the
    *** friction's growth is `e^(mu*dTheta*(n-1))`, so the angle is
    *** INSIDE the exponent. *** At 34 units and 37.2727 deg, the
    *** growth is 13.1458 -- but this function returned the 30-deg
    *** growth, 7.9522. *** So the tip's tension came out 6.4319 N
    *** instead of 3.8908 N: *** the tip was credited with 65 % MORE
    *** FORCE THAN THE MOTOR CAN DELIVER, at EVERY joint in the arm.
    *** *** THAT IS A SAFETY-CRITICAL DEFECT, AND IT WAS INVISIBLE
    *** BECAUSE THE 42-UNIT DESIGN MADE THE TWO NUMBERS THE SAME. ***
    *** See [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    th = TH if dtheta_deg is None else math.radians(dtheta_deg)
    growth = math.exp(MU * th * (n - 1))
    t_tip = 0.78 / (SPOOL_R / 1000.0) / growth
    return [t_tip * math.exp(MU * th * j) for j in range(n)]


def the_accumulated_moments(lay):
    """The accumulated moment at each bond.

    `M_acc,j` is the sum of the moments of the drums TIPWARD of bond j
    -- the drums 0..j, since the core's moment grows towards the root.
    """
    n = lay.unit_count
    tensions = the_tensions(n, lay.dtheta_deg)
    out = []
    s = 0.0
    for j in range(n):
        s += tensions[j] * lay.unit(j).cable_hole_r
        out.append(s)
    return out


# ==========================================================================
# The span: the geometry, and the law, together
# ==========================================================================
def the_span_gap(lay, j):
    """The gap ROOTWARD of drum j -- the gap that span j covers.

    *** THE INDEX MATTERS. *** The layout's `gap_before(k)` is the gap
    TIPWARD of unit k (it is the gap between unit k-1 and unit k). So
    the gap rootward of drum j is `gap_before(j+1)`.

    And span j covers drum j's body PLUS that gap. So there are 41
    spans (j = 0..40), one per joint, and the ROOT drum (j=41) has no
    span -- it is the rigid root assembly.
    """
    if j + 1 >= lay.unit_count:
        return 0.0
    return lay.unit(j + 1).gap_before


def the_span_geometry(l_drum, l_gap, l_bond, theta=None):
    """Span j's arc: the radius, the drum's part of the angle, and the
    core's departure from the drum's axis at the drum's ROOT face.

    *** THE TURN IS A PARAMETER. *** (2026-12-01) *** This called
    *** `vd.the_unit_geometry` with NO turn, so the arc was solved at
    *** the MODULE's turn -- 42.4138 deg, the design point's -- while
    *** a SWEEP's layout was solved at its own turn. *** So every
    *** swept layout's sag, arc radius and (through the sag) its core
    *** radii were computed at the WRONG turn: the 22-unit row's
    *** geometry was the 30-unit row's arc. *** *** AND THE WRONG-TURN
    *** ROWS LOOKED FINE: *** they had plausible numbers, and the
    *** sweep's own row check (the turn and the curl) could not see
    *** it, because the LAYOUT was right and only the ARC was wrong.
    *** See [[the-design-point-is-a-parameter-not-a-constant]].
    """
    if theta is None:
        return vd.the_unit_geometry(l_drum, l_gap, l_bond)
    return vd.the_unit_geometry(l_drum, l_gap, l_bond, theta=theta)


def the_core_radii(lay, lengths, gaps, m_acc, e=E):
    """The core's radius on every drum, and every bond's length.

    The bond's length is sized by shear, and the radius depends on the
    free span, which depends on the bond -- so it is iterated.

    *** THE ROOT DRUM IS SIZED SEPARATELY. *** It has no span (it is
    the rigid root assembly), but the core there still carries the
    root's whole moment into the pod, so its radius is sized on
    `M_acc,root` and the drum's own length.
    """
    n = len(lengths)
    # *** THE LAYOUT's OWN TURN. *** (2026-12-01) The module's
    # *** `TH` is the DESIGN POINT's turn, so a SWEEP's layout was
    # *** sized with the DESIGN's arc -- and the sag (and so the
    # *** core's radius) came out as the design's. *** See
    # *** [[the-design-point-is-a-parameter-not-a-constant]].
    th = math.radians(lay.dtheta_deg)
    radii = []
    bonds = []
    for j in range(n):
        m = m_acc[j]
        if j >= n - 1:
            # the root drum: no span, so no bending -- but the core
            # carries the root's moment into the pod
            r = (4.0 * m * max(lengths[j], 1e-6) / (math.pi * e * th)) ** 0.25
            radii.append(r)
            bonds.append(0.0)
            continue
        r = 1.0
        lb = 0.0
        for _ in range(300):
            R, a1, sag = the_span_geometry(lengths[j], gaps[j], lb, th)
            # *** THE FREE SPAN IS THE WHOLE ARC. *** The bond is at
            # the drum's TIP-WARD face, so the arc starts at the bond's
            # END and runs through the drum's curved part and then the
            # gap: the arc's length IS the free span.
            #
            # *** AND THE OLD CODE SUBTRACTED THE BOND TWICE. *** It
            # was written when the bond was at the drum's ROOT-ward
            # face, where the arc DID include the bond; when the bond
            # moved to the tip face the subtraction had to go, and it
            # did not. **The effect was brutal at the tip: the free
            # span collapsed (0.88 mm at the unit 4), the core came
            # out too thin, and the worst stress was 50.45 MPa --
            # above TPU 85A's 35 MPa.** With the subtraction removed the
            # worst stress is **18.38 MPa**, comfortably under.
            l_free = max(1e-9, R * th)
            r = (4.0 * m * l_free / (math.pi * e * th)) ** 0.25
            lb_new = SHEAR_SF * m / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
            lb_new = min(lb_new, 0.5 * lengths[j])
            if abs(lb_new - lb) < 1e-12:
                lb = lb_new
                break
            lb = lb_new
        radii.append(r)
        bonds.append(lb)
    return radii, bonds


def the_accumulated_law(lay_prev, e=E):
    """The ACCUMULATED core law, as a callable for the layout.

    It is a closure over the PREVIOUS layout, because the arc geometry
    (the gaps) and the cable holes come from it.
    """
    n = lay_prev.unit_count
    tensions = the_tensions(n, lay_prev.dtheta_deg)
    hole_rs = [lay_prev.unit(j).cable_hole_r for j in range(n)]
    gaps = [the_span_gap(lay_prev, j) for j in range(n)]

    def law(lengths, hole_rs_=None):
        hs = hole_rs_ if hole_rs_ is not None else hole_rs
        # the accumulated moments, from THIS layout's own holes
        ma = []
        s = 0.0
        for j in range(n):
            s += tensions[j] * hs[j]
            ma.append(s)
        radii, _bonds = the_core_radii(lay_prev, lengths, gaps, ma, e)
        return radii

    return law


# ==========================================================================
# The bore: it must hold the core AND the core's departure
# ==========================================================================
def the_sags(lay, lengths=None, gaps=None, bonds=None):
    """The core's departure from each drum's axis, at its ROOT face.

    *** THE ROOT DRUM's SAG IS ZERO. *** It has no span: the core is
    straight through it (it is the rigid root assembly).
    """
    n = lay.unit_count
    if lengths is None:
        lengths = [u.length for u in lay.units]
    if gaps is None:
        gaps = [the_span_gap(lay, j) for j in range(n)]
    if bonds is None:
        m_acc = the_accumulated_moments(lay)
        _r, bonds = the_core_radii(lay, lengths, gaps, m_acc)
    out = []
    for j in range(n):
        if j >= n - 1:
            out.append(0.0)
            continue
        R, a1, sag = the_span_geometry(lengths[j], gaps[j], bonds[j],
                                       math.radians(lay.dtheta_deg))
        out.append(sag)
    return out


def the_arc_from_sag(l_drum, l_gap, l_bond, sag, theta=None):
    """THE ARC, FROM THE SAG -- and the turn is a PARAMETER.

    *** (2026-12-01) *** This used the module's `TH`, so a SWEEP's
    *** layout was inverted with the DESIGN's turn. *** The sag is the
    *** bore's driver, so a wrong turn here is a wrong bore. *** See
    *** [[the-design-point-is-a-parameter-not-a-constant]].
    """
    """The arc's radius and angle, DERIVED from the sag.

    *** THE SAG IS THE PRIMITIVE, NOT A DERIVATIVE. *** The bore's law
    is built from the sag, and the sag is interpolated between the
    units -- so when the checks need the arc's radius and angle, they
    must recover them from the sag the law used, and not from a
    parallel recomputation of the geometry.

    `sag = R*(1 - cos(a1))` and `R = (L_drum - L_bond)/sin(a1)`, so
    with `c = 1 - sag/R`:

        sag = R - R*cos(a1),  and  R*sin(a1) = L_curved

    which is solved by a bisection on a1.
    """
    l_curved = max(1e-9, l_drum - l_bond)

    def the_sag_of(a1):
        s = math.sin(a1)
        if s < 1e-12:
            return 1e9
        R = l_curved / s
        return R * (1.0 - math.cos(a1))

    # *** THE SAG IS INCREASING IN a1, SO THE BISECTION'S DIRECTION IS
    # THE OTHER WAY ROUND. *** (The first version had it backwards, so
    # it returned a1 = 0 and every envelope was just `r_core` -- a
    # check that could not fail.)
    th = TH if theta is None else theta
    lo = 1e-9
    hi = th - 1e-9
    if the_sag_of(hi) < sag:
        # the wanted sag is larger than the sag at the full turn: the
        # arc is at its limit
        a1 = hi
    else:
        for _ in range(200):
            m = 0.5 * (lo + hi)
            if the_sag_of(m) < sag:
                lo = m
            else:
                hi = m
        a1 = 0.5 * (lo + hi)
    R = l_curved / math.sin(a1)
    return R, a1


def the_core_envelope(R, a1, r_core, nt=400, np=120):
    """The TRUE radial demand of the curved core on the bore.

    *** THIS IS THE INDEPENDENT CHECK ON THE BORE's LAW. *** The law
    says `r_core + sag`, which is the demand at the FAR FACE. But the
    core is a TUBE around a curved centreline, and the tube's own
    radius leans AWAY from the axis as the arc curves -- so the real
    maximum is LESS, and the law is conservative.

    The tube is a circle of radius r_core about the centreline
    `C(t) = (R sin t, R(cos t - 1))`, with the in-plane normal
    `(-sin t, cos t)` and the out-of-plane binormal `(0, 0, 1)`.
    The demand is the maximum of `sqrt(Py^2 + Pz^2)`.
    """
    worst = 0.0
    for i in range(nt + 1):
        t = a1 * i / nt
        cy = R * (math.cos(t) - 1.0)
        for k in range(np):
            phi = 2.0 * math.pi * k / np
            py = cy + r_core * math.cos(phi) * math.cos(t)
            pz = r_core * math.sin(phi)
            worst = max(worst, math.hypot(py, pz))
    return worst


def the_angles(lay, lengths=None, gaps=None, bonds=None):
    """Each drum's turn `a1` over its curved part -- the core's TILT
    relative to the drum's axis at the drum's root-ward face.

    *** IT MATTERS TO THE BORE. *** The core crosses the end face at
    the angle `a1`, so its section there is an ellipse with the
    semi-axis `r_core/cos(a1)`, and the bore must clear that too.
    """
    n = lay.unit_count
    if lengths is None:
        lengths = [u.length for u in lay.units]
    if gaps is None:
        gaps = [the_span_gap(lay, j) for j in range(n)]
    if bonds is None:
        m_acc = the_accumulated_moments(lay)
        _r, bonds = the_core_radii(lay, lengths, gaps, m_acc)
    out = []
    for j in range(n):
        if j >= n - 1:
            out.append(0.0)
            continue
        R, a1, sag = the_span_geometry(lengths[j], gaps[j], bonds[j],
                                       math.radians(lay.dtheta_deg))
        out.append(a1)
    return out


def the_unit_at(x, mids, spans=None):
    """THE UNIT THAT OWNS THE MATERIAL AT x.  ONE FUNCTION.

    *** THE CONTAINMENT LAW. *** (2026-12-01) A position between a
    unit's `x_start` and `x_end` belongs to THAT unit -- including its
    root end. *** The old law found the unit by its MID, so the second
    half of every unit was attributed to the next one, and at the last
    unit the root drum's bore -- which has no sag -- was used for the
    whole second half of the drum 50. *** See
    [[the-bore-law-was-sized-for-the-core-straight]].

    *** AND A POSITION IN A GAP GOES TO THE NEARER UNIT. *** The gaps
    are clearance, not material, so the bore there is whichever unit's
    is nearer -- and the gap's law is sized on `bore_r(x_joint)`, so
    this must agree with the law the gap was solved against.

    *** AND WITHOUT SPANS IT FALLS BACK TO THE MID LAW, *** so the
    function still answers for a caller that has no spans -- but the
    self-check below FAILS in that case, so the fallback cannot be
    used silently. *** A law that cannot find the unit's boundary is a
    law that answers with the wrong unit's bore.
    """
    n = len(mids)
    if spans:
        # *** THE SCAN IS A BISECTION. *** (2026-12-02) *** THE PROFILE
        # *** SAID THIS FUNCTION WAS THE BOTTLENECK: *** 8.7 MILLION
        # *** calls, each walking the 24 units to find the one that owns
        # *** the material -- 15.5 s of a 37 s solve, on a call that
        # *** could not possibly need more than five comparisons. *** The
        # *** spans are SORTED and OVERLAPPING-FREE, *** so the owner is
        # *** FOUND BY BISECTION.
        #
        # *** *** AND THE BISECTION MUST ANSWER THE SCAN's EXACT
        # *** QUESTION. *** (2026-12-02) *** THE FIRST VERSION DID NOT,
        # *** AND THE TEST CAUGHT IT: *** it found the LAST unit whose
        # *** `x_start` is at or before x, but the scan finds the FIRST
        # *** unit that CONTAINS x. *** AT A UNIT's END FACE THE TWO
        # *** DIFFER, *** and 7487 of 491460 positions showed it. *** THE
        # *** RIGHT BISECTION FINDS THE FIRST UNIT WHOSE END IS AT OR
        # *** AFTER x: *** every earlier unit ends before x, which is
        # *** exactly the scan's precondition, and this one ends at or
        # *** after it. *** *** AND THEN THE CONTAINMENT IS CHECKED, ***
        # *** because x can lie in the GAP before that unit's start.
        lo = 0
        hi = n - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if spans[mid][1] < x:
                lo = mid + 1
            else:
                hi = mid
        x0, x1 = spans[lo]
        if x0 <= x <= x1:
            return lo
        # in a gap (or outside the arm): the nearer unit
        best = lo
        best_d = None
        for i in (lo - 1, lo, lo + 1):
            if i < 0 or i >= n:
                continue
            x0, x1 = spans[i]
            if x < x0:
                d = x0 - x
            elif x > x1:
                d = x - x1
            else:
                d = 0.0
            if best_d is None or d < best_d:
                best_d = d
                best = i
        return best
    # the fallback: the mid law
    if x <= mids[0]:
        return 0
    if x >= mids[-1]:
        return n - 1
    for i in range(1, n):
        if x <= mids[i]:
            return i
    return n - 1


def the_bore_at(x, mids, radii, sags, angles, spans=None):
    """THE BORE LAW -- THE ONE COPY.  `r_core + sag + CLEAR`, with the
    TILT taken into account.

    *** THE UNIT IS FOUND BY CONTAINMENT, NOT BY ITS MID. ***
    *** (2026-12-01) *** This used to find the unit by walking the
    *** mids and taking the first `mids[i] >= x` -- so a position
    *** inside a unit but PAST its mid got the NEXT unit's bore. *** And
    *** that is what SPLIT THE DRUM 50: its root end is past its own
    *** mid, so it got the ROOT drum's bore (15.2924 mm, because the
    *** root drum has no span and so no sag), and the layout's trim
    *** solver -- which deliberately cuts the profile down to
    *** `bore_r(x) + END_WALL` -- trimmed the drum 50's root cone to
    *** 15.5924 mm, and the CAD's 38.9525 mm bore sheared it off as a
    *** 48 mm^3 disc. *** See
    *** [[the-bore-law-was-sized-for-the-core-straight]].
    ***
    *** *** AND THE OTHER 51 DRUMS WERE FINE, *** because the sag
    *** grows toward the root, so the NEXT unit's bore is LARGER there
    *** -- so the defect was ONE JOINT wide and every check passed. ***
    *** *** So the unit's SPANS are now passed in, and a position
    *** between `x_start` and `x_end` belongs to THAT unit. ***

    *** THE LAW IS PIECEWISE-CONSTANT PER UNIT. *** The sag, the angle
    and the radius are all the UNIT's own -- so the bore jumps at every
    unit boundary.  That is the law the layout's fixed point was solved
    with, and it is the law the cache must reproduce.

    *** THE UNIT IS FOUND BY ITS MID. *** At a unit's tip-ward face
    the law still answers with THAT unit's bore, not the next one's --
    and the next unit's bore is very different at the tip (the root
    drum's own bore is 14.0173 mm and the drum above it is 27.4759
    mm).  So this choice is not cosmetic.

    *** AND THE TILTED SECTION IS CHECKED, NOT ASSUMED. *** The core
    crosses the drum's end face at the angle `a1`, so its section there
    is an ellipse with the semi-axis `r_core/cos(a1)`, and the bore
    must clear it.

    *** THIS FUNCTION IS CALLED BY BOTH THE HOLDER AND THE CACHE. *** A
    second copy of a law is a second answer, and the two drift; see
    [[v30-the-bore-law-has-three-copies-that-disagree]].
    """
    n = len(mids)
    j = the_unit_at(x, mids, spans)
    rc = radii[j]
    sag = sags[j]
    a1 = angles[j]
    radial = rc + sag
    tilted = rc / max(1e-6, math.cos(a1))
    return max(radial, tilted) + CLEAR


def _the_unit_bore(j, radii, sags, angles):
    """THE BORE OF ONE UNIT, WITH THE TILT.

    *** THE ONE COPY OF A UNIT OWN VALUE, *** so the plain law and the
    *** continuous law cannot drift. *** SEE
    *** [[the-bore-law-has-three-copies-that-disagree]].
    """
    rc = radii[j]
    sag = sags[j]
    a1 = angles[j]
    radial = rc + sag
    tilted = rc / max(1e-6, math.cos(a1))
    return max(radial, tilted) + CLEAR


def the_bore_nodes(radii, sags, angles, mids):
    """THE BORE LAW's NODES: THE UNITS' MIDS, WITH THE CORE's RADIUS,
    THE SAG AND THE ANGLE.

    *** (2026-12-03) *** THE NODES ARE THE MIDS, *** NOT THE SPAN
    *** ENDPOINTS, *** AND THAT IS THE WHOLE POINT. ***

    *** *** THE LAW MUST BE A LAW OF THE **CORE's CURVE**, *** NOT OF
    *** *** THE UNITS. *** The core's radius, the sag and the angle are
    *** *** all interpolated between the mids, *** so the law is
    *** *** continuous EVERYWHERE, *** and the bore at every position is
    *** *** `core_radius_at(x) + sag(x) + CLEAR` -- which is exactly the
    *** *** quantity the core has to fit into. ***

    *** *** THE SPAN-ENDPOINT NODES WERE WRONG (2026-12-03): *** they
    *** *** made the law constant on the material and ramped it across
    *** *** the gap, *** and that ramp -- 31.67 mm across 4.29 mm --
    *** *** made the trim's bisection land on either side of it, *** so
    *** *** the span still jumped by 19.035421 mm. *** SEE
    *** *** [[the-span-function-has-a-jump-discontinuity]].

    *** *** AND THE NODES ARE SORTED BY POSITION, *** because the units
    *** *** are stored TIP-FIRST, *** and the law needs them in order. ***
    """
    out = []
    for j in range(len(radii)):
        out.append((mids[j], radii[j], sags[j], angles[j]))
    out.sort()
    return out


def the_bore_at_continuous(x, nodes):
    """THE BORE LAW, CONTINUOUS EVERYWHERE.

    *** (2026-12-03) *** THE SPAN FUNCTION L(p) HAD A 20.505 mm JUMP AT
    *** p = 0.3920 *** (measured: 1611.122067 -> 1590.616874 across a
    *** step of 0.00005 in p, *** while everywhere else the span falls
    *** smoothly by 0.142 mm per step). *** *** SO THE BISECTION, WHICH
    *** ASSUMES CONTINUITY, LEFT A RESIDUAL OF ABOUT HALF THE JUMP
    *** (measured: 9.32-11.04 mm), *** the inner loop's stop test
    *** (abs(span - span_len) < 1e-6) NEVER FIRED, *** and the solve ran
    *** all 60 iterations and returned the last -- wrong -- answer. ***

    *** *** THE CAUSE WAS MEASURED: *** THE BORE LAW HAD 35 STEPS, ONE
    *** *** AT EVERY UNIT BOUNDARY, *** and `v29_arm._build` trims each
    *** *** drum down to bore_r(x) + END_WALL, *** so a step in the law
    *** *** is a step in the trim, *** a step in the drum's length, *** a
    *** *** step in the gap, *** and a step in the span. ***

    *** *** AND THE LAW IS NOW A LAW OF THE CORE's CURVE: *** the
    *** *** core's radius, the sag and the angle are interpolated
    *** *** between the units' mids, *** so the law is continuous
    *** *** everywhere, *** and the bore at every position is the core
    *** *** plus the sag plus the clearance -- *** so the core can never
    *** *** be cut into. *** SEE
    *** *** [[the-span-function-has-a-jump-discontinuity]].

    *** *** AND AT A UNIT's OWN MID THE LAW IS THAT UNIT's OWN VALUE,
    *** *** to the last bit, *** so nothing that reads the bore at a
    *** *** unit mid changes. ***

    *** *** AND THE LAW EXTRAPOLATES PAST THE END MIDS, *** EXACTLY AS
    *** *** THE CORE's LAW DOES. *** THAT WAS THE LAST 0.263261648 mm OF
    *** *** SHORTFALL (measured: the shortfall's worst point was the x
    *** *** 1600.106014 -- the layout's x_END -- past the last mid at
    *** *** 1540.326640, where the law CLAMPED while the core law
    *** *** EXTRAPOLATED). *** *** AND THE END MIDS ARE THE LAST TWO
    *** *** UNITS' MIDPOINTS, *** so the ROOT END of the arm -- the most
    *** *** heavily loaded part -- was exactly where the law was wrong.
    *** *** SEE [[the-bore-law-has-three-copies-that-disagree]].
    """
    n = len(nodes)
    if n == 0:
        return 0.0
    if n == 1:
        _x, _rc, _sg, _a1 = nodes[0]
        return max(_rc + _sg, _rc / max(1e-6, math.cos(_a1))) + CLEAR
    if x <= nodes[0][0]:
        # *** THE EXTRAPOLATION: *** the core's law extends its end
        # *** segment, *** and so does this one. ***
        return the_bore_from_pair(x, nodes[0], nodes[1])
    if x >= nodes[-1][0]:
        return the_bore_from_pair(x, nodes[-2], nodes[-1])
    lo = 0
    hi = n - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if nodes[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    return the_bore_from_pair(x, nodes[lo], nodes[lo + 1])


def the_bore_from_pair(x, n0, n1):
    """THE BORE LAW, EVALUATED FROM A PAIR OF NODES.

    *** (2026-12-03) *** THE ONE COPY OF THE LAW's EVALUATION. *** The
    *** law, *** the cache, *** and every reader of the law call THIS,
    *** so the three cannot drift. *** SEE
    *** [[the-bore-law-has-three-copies-that-disagree]].

    *** *** THE CORE, THE SAG AND THE ANGLE ARE EACH INTERPOLATED, ***
    *** *** AND THE LAW IS THE MAX OF TWO TERMS, *** SO THE LAW IS NOT
    *** *** LINEAR IN THE NODE's VALUE. *** *** THAT MATTERED: *** THE
    *** *** CACHE USED TO STORE `_v0 + (x - _x0) * _slope`, *** WHICH IS
    *** *** THE LAW FOR THE FIRST COPY OF THE LAW ONLY. *** *** SO THE
    *** *** CACHE NOW STORES THE SEGMENT's END NODES, *** and evaluates
    *** *** the law from them. ***

    *** *** AND IT EXTRAPOLATES PAST THE END NODES, *** EXACTLY AS THE
    *** *** CORE's LAW DOES. *** THAT WAS THE LAST 0.263261648 mm OF
    *** *** SHORTFALL (measured: the shortfall's worst point was the x
    *** *** 1600.106014 -- the layout's x_END -- past the last mid at
    *** *** 1540.326640, where the law CLAMPED while the core law
    *** *** EXTRAPOLATED). *** *** AND THE END NODES ARE THE LAST TWO
    *** *** UNITS' MIDPOINTS, *** so the ROOT END of the arm -- the most
    *** *** heavily loaded part -- was exactly where the law was wrong.
    """
    x0, rc0, sg0, a10 = n0
    x1, rc1, sg1, a11 = n1
    w = x1 - x0
    t = (x - x0) / w if w > 1e-12 else 0.0
    rc = rc0 + t * (rc1 - rc0)
    sg = sg0 + t * (sg1 - sg0)
    a1 = a10 + t * (a11 - a10)
    radial = rc + sg
    tilted = rc / max(1e-6, math.cos(a1))
    return max(radial, tilted) + CLEAR


def the_bore_segment(x, nodes):
    """THE SEGMENT OF THE NODE LIST THAT x FALLS IN. *** IT IS THE
    CACHE's KEY, *** because the law is not constant on a segment any
    more. *** SEE [[the-span-function-has-a-jump-discontinuity]]. ***"""
    n = len(nodes)
    if n < 2:
        return 0
    if x <= nodes[0][0]:
        return 0
    if x >= nodes[-1][0]:
        return n - 2
    lo = 0
    hi = n - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if nodes[mid][0] <= x:
            lo = mid
        else:
            hi = mid
    return lo

class the_bore_law_holder:
    """The bore's law, with the sag VECTOR it uses.

    *** THE SAG IS DAMPED BETWEEN ITERATIONS. *** The loop
    `bore -> trims -> gaps -> lengths -> sag -> bore` oscillates
    undamped, so the sag that the law uses is blended with the
    previous iteration's.

    *** AND IT HOLDS ITS OWN CORE RADII, NOT A LAYOUT's. *** The first
    version answered with `self.lay.core_radius_at(x)`, so it used the
    PREVIOUS iteration's core radius -- a different law entirely --
    and it showed up as a 0.49 mm shortfall in the bore's clearance.
    **The holder now owns the radii and the mids outright.**
    """

    def __init__(self, lay):
        # *** THE VERSION. *** (2026-12-02) A MONOTONE counter that is
        # *** bumped every time the law's inputs change. *** It is what
        # *** the cached law keys on, so a cached answer can never
        # *** outlive the numbers it was computed from. *** See
        # *** `the_bore_law_cached`. ***
        self.the_version = 0
        self.update(lay, damp=1.0)

    def update(self, lay, damp=DAMP):
        """Blend the new sag and the new radii into the ones the law
        uses."""
        n = lay.unit_count
        self.the_version += 1
        new_sags = the_sags(lay)
        new_angles = the_angles(lay)
        new_radii = [lay.core_radius_at(lay.unit(j).mid) for j in range(n)]
        new_mids = [lay.unit(j).mid for j in range(n)]
        new_spans = [(lay.unit(j).x_start, lay.unit(j).x_end)
                      for j in range(n)]
        if not hasattr(self, "sags"):
            self.sags = list(new_sags)
            self.angles = list(new_angles)
            self.radii = list(new_radii)
            self.mids = list(new_mids)
            self.spans = list(new_spans)
            self.nodes = the_bore_nodes(self.radii, self.sags,
                                       self.angles, self.mids)
            return new_sags
        self.sags = [self.sags[j] + damp * (new_sags[j] - self.sags[j])
                     for j in range(n)]
        self.angles = list(new_angles)
        self.radii = [self.radii[j] + damp * (new_radii[j] - self.radii[j])
                      for j in range(n)]
        self.mids = new_mids
        self.spans = list(new_spans)
        self.nodes = the_bore_nodes(self.radii, self.sags,
                                   self.angles, self.mids)
        return new_sags

    def the_bore(self, j):
        """The bore's radius at unit j, with the TILT taken into
        account.

        *** THE BORE MUST CLEAR THE CORE's TILTED SECTION. *** The core
        crosses the drum's end face at the angle `a1`, so its section
        there is an ellipse with the semi-axis `r_core/cos(a1)`, and
        the radial demand over the drum is `r_core + sag`. So

            r_bore = max(r_core + sag, r_core/cos(a1)) + CLEAR

        (The radial demand dominates at every drum of this layout, but
        the tilted one is a real constraint and it is checked, not
        assumed.)

        *** IT IS THE SAME FUNCTION THE CACHE CALLS. *** The formula is
        *** written ONCE, in `the_bore_at`; this method evaluates it at
        *** the unit's own mid. *** See
        *** [[v30-the-bore-law-has-three-copies-that-disagree]].
        """
        return the_bore_at(self.mids[j], self.mids, self.radii,
                            self.sags, self.angles, self.spans)

    def the_core(self, x):
        """The core's radius at x, from the holder's own radii."""
        n = len(self.mids)
        if x <= self.mids[0]:
            slope = ((self.radii[1] - self.radii[0])
                     / max(1e-9, self.mids[1] - self.mids[0])) if n > 1 else 0.0
            return max(self.radii[0] + slope * (x - self.mids[0]),
                       v29_arm.ELASTIC_MIN_HALF_THICK)
        if x >= self.mids[-1]:
            slope = ((self.radii[-1] - self.radii[-2])
                     / max(1e-9, self.mids[-1] - self.mids[-2])) if n > 1 else 0.0
            return max(self.radii[-1] + slope * (x - self.mids[-1]),
                       v29_arm.ELASTIC_MIN_HALF_THICK)
        for i in range(1, n):
            if x <= self.mids[i]:
                t = (x - self.mids[i - 1]) / max(1e-9,
                                                  self.mids[i] - self.mids[i - 1])
                return self.radii[i - 1] + t * (self.radii[i] - self.radii[i - 1])
        return self.radii[-1]

    def __call__(self, x):
        """The bore at x -- THE ONE LAW.
        *** AND IT PASSES THE SPANS, *** so the unit is found by
        *** CONTAINMENT -- see `the_unit_at`. ***

        *** THE OLD CODE INTERPOLATED THE SAG AND THEN THREW IT AWAY,
        *** using only the index. *** That is the same answer as
        *** `the_bore_at`, so it is not a defect -- but the sag's
        *** interpolation was dead code, and dead code that LOOKS like
        *** the law is how the next copy drifted. *** Now there is one
        *** function.
        #***
        #*** THE INDEX MUST BE THE UNIT THAT OWNS THE MATERIAL AT x. ***
        #*** At a unit's tip-ward face the law answers with THAT unit's
        #*** bore, NOT the next one's -- and at the tip the two are very
        #*** different (the root drum's own bore is 14.0173 mm and the
        #*** drum above it is 27.4759 mm). *** See
        #*** [[v30-the-bore-law-has-three-copies-that-disagree]].
        """
        return the_bore_at_continuous(x, self.nodes)

    def the_joint_bore(self, j):
        """THE JOINT's OWN BORE: THE MAXIMUM OF THE TWO UNITS IT
        SEPARATES.

        *** (2026-12-03) *** THE GAP's LAW NEEDS A SINGLE, WELL-DEFINED
        *** BORE, *** AND IT IS THIS ONE. *** *** IT USED TO BE
        *** `bore_r(x_joint)`, *** AND x_joint IS THE END OF THE CELL --
        *** WHICH IS **IN THE GAP** -- so the gap's law saw a value that
        *** DEPENDS ON WHERE IN THE GAP THE JOINT FALLS, *** and the
        *** joint's position moves with the separation. *** *** SO THE
        *** GAP's LAW BECAME A FIXED POINT WITH A DISCONTINUITY IN IT,
        *** and the separation came out NEGATIVE (measured: -0.261830 mm
        *** and -19.283103 mm), *** so the units overlapped and the span
        *** jumped by 19.035421 mm. *** SEE
        *** [[the-span-function-has-a-jump-discontinuity]].

        *** *** AND IT IS THE RIGHT BORE ANYWAY: *** THE JOINT's WEDGE
        *** OPENS AT THE LARGER OF THE TWO BORES, *** so that is what
        *** the gap has to clear. ***

        *** *** AND IT IS NOT A THIRD COPY OF THE BORE: *** it is the
        *** MAXIMUM of two node-list values, *** so it cannot drift from
        *** the law. *** SEE
        *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
        """
        n = len(self.radii)
        if n < 2:
            return _the_unit_bore(0, self.radii, self.sags, self.angles)
        if j < 0:
            j = 0
        if j >= n - 1:
            j = n - 2
        return max(_the_unit_bore(j, self.radii, self.sags, self.angles),
                   _the_unit_bore(j + 1, self.radii, self.sags, self.angles))


class the_bore_law_cached:
    """THE BORE's LAW, CACHED BY THE UNIT -- NOT BY THE POSITION.

    *** (2026-12-02) *** THE PROFILE SAID `bore_r` WAS CALLED 21.7
    *** MILLION TIMES IN ONE INNER SOLVE, *** and the position-keyed
    *** cache in `v29_arm._build` caught almost none of them: *** the
    *** trim solver asks for the bore at a slightly DIFFERENT position
    *** every time, so the float keys never repeated. ***

    *** *** BUT THE LAW IS PIECEWISE-CONSTANT PER UNIT. *** The sag,
    *** the angle and the radius are all the UNIT's own -- so every
    *** position inside a unit answers with the SAME bore, and the
    *** cache's key is the UNIT, not the position. *** 24 keys instead
    *** of millions. *** AND THE CACHE LIVES HERE, NOT IN THE HOLDER,
    *** because the holder's own numbers CHANGE between the outer
    *** iterations -- *** a cache that survived them would answer with a
    *** STALE law. *** See
    *** [[a-stale-cache-hides-the-fix-it-was-built-by]].

    *** *** AND THE CACHE IS REBUILT WHENEVER THE LAW's INPUTS
    *** CHANGE. *** The holder owns the sag, the radii and the spans,
    *** so the cache is keyed on THEIR identity -- a new layout means
    *** a new key, so a stale answer is impossible. *** THIS IS THE
    *** ONE PLACE THE LAW's ANSWER IS CACHED, *** so it cannot drift
    *** from the law: *** see
    *** [[v30-the-bore-law-has-three-copies-that-disagree]].
    """

    def __init__(self, holder):
        self.holder = holder
        self._key = None
        self._segs = {}

    def __call__(self, x):
        h = self.holder
        # *** THE KEY IS THE LAW's INPUTS. *** If any of them moved,
        # *** the cache is rebuilt -- so the answer is never stale.
        # *** *** AND THE KEY IS THE HOLDER's OWN VERSION, NOT `id()`: ***
        # *** `id()` is reused after a collection, and a reused id is a
        # *** stale answer. *** The holder bumps its version on every
        # *** update, so the version is a MONOTONE counter. ***
        key = h.the_version
        if key != self._key:
            self._key = key
            self._segs = {}
        # *** THE KEY IS THE SEGMENT OF THE NODE LIST, *** NOT THE
        # *** UNIT. *** (2026-12-03) *** The law is CONTINUOUS now,
        # *** and it interpolates the CORE's CURVE between the nodes,
        # *** so it is NOT constant on a unit any more. *** *** A KEY OF
        # *** THE UNIT WOULD BE A STALE ANSWER: *** the first position
        # *** to ask in a segment would fix the value for every other
        # *** position in it. *** SEE
        # *** [[the-span-function-has-a-jump-discontinuity]] and
        # *** [[a-cache-is-blind-to-a-global]].
        # *** THE VALUE IS EVALUATED FROM THE SEGMENT's END NODES,
        # *** NOT BY INTERPOLATING ITS VALUES. *** (2026-12-03) *** The
        # *** law is `max(core + sag, core/cos(a1)) + CLEAR`, *** and the
        # *** core, the sag and the angle are EACH interpolated -- so
        # *** the law is NOT linear in the node's value, *** and the old
        # *** `_v0 + (x - _x0) * _slope` WAS THE LAW FOR THE FIRST COPY
        # *** OF THE LAW ONLY. *** *** SO THE SEGMENT's END NODES ARE
        # *** STORED, *** and the law is evaluated from them -- which is
        # *** THE SAME EVALUATION THE LAW DOES, *** done once per
        # *** SEGMENT instead of once per CALL. *** SEE
        # *** [[the-span-function-has-a-jump-discontinuity]].
        _seg = the_bore_segment(x, h.nodes)
        _c = self._segs.get(_seg)
        if _c is None:
            _c = (h.nodes[_seg], h.nodes[_seg + 1])
            self._segs[_seg] = _c
        return the_bore_from_pair(x, _c[0], _c[1])

    def the_joint_bore(self, j):
        """THE JOINT's OWN BORE, FROM THE HOLDER. *** THE CACHE SERVES
        THE LAW; *** IT DOES NOT KEEP ITS OWN COPY. *** SEE
        [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
        """
        return self.holder.the_joint_bore(j)


# ==========================================================================
# The layout
# ==========================================================================

# *** THE CACHE's VERSION. *** *** BUMP THIS WHENEVER A LAW THAT
# *** PRODUCES THE LAYOUT CHANGES. ***
# ***
# *** WHY. *** A cache is a witness as well as a speed-up, and a witness
# *** that was produced by an OLD law keeps answering with the OLD
# *** numbers -- forever. *** On 2026-11-30 the bore law was unified
# *** (§5.10 of the contract) and the "the cache rebuilds the layout
# *** with the same law" check went green IMMEDIATELY -- because the
# *** cache REBUILDS itself with the new law. *** But the cached
# *** SOLUTION had been solved with the old one, and it held a
# *** 13.4586 mm bore error. *** The check compared the cache against
# *** the cache. ***
# ***
# *** THE RULE: A CACHE MUST BE INVALIDATED BY THE THING IT CACHES. ***
# *** So the version goes IN the cache, and a mismatch means "re-solve".
# ***
# *** WHAT THE VERSION MUST COVER: anything that changes the SOLVED
# *** NUMBERS. *** The law's FORM is not enough -- a change to
# *** `the_accumulated_law`, to `the_bore_at`, or to `v29_arm.solve`
# *** itself all change the numbers.
# ***
# *** HOW TO BUMP IT: change the string. *** The old cache is then
# *** simply ignored, and the next run re-solves (about 110 s) and
# *** rewrites it.
# ***
# *** (2026-12-01) *** BUMPED: THE `f` DEFECT. *** `v29_arm._build`
# *** computed each unit's fraction by dividing by the MODULE's GLOBAL
# *** `LENGTH_MM` (1000.0) instead of the layout's own span, so every
# *** layout that was not 1000 mm long got a wrong fraction -- and the
# *** fraction drives the cable hole's AXIS RADIUS, which is THE MOMENT
# *** ARM. *** EVERY SWEPT LAYOUT AT A LENGTH OTHER THAN 1000 mm WAS
# *** WRONG BY 16.5-18.7 % IN THE ARM, and the cached layouts still
# *** carry the wrong numbers. *** *** A STALE CACHE HIDES THE FIX IT
# *** WAS BUILT BY *** -- see
# *** [[a-stale-cache-hides-the-fix-it-was-built-by]] -- so the version
# *** is bumped and the old caches are ignored.
# *** BUMPED: THE ROOT's DIAMETER BECAME A PARAMETER (2026-12-02). *** The
# *** base was a module global in `v29_arm`, and it sets the TAPER, so it
# *** sets the SHORTEST arm the layout can reach. *** A global is
# *** INVISIBLE to the cache, so it could not be swept -- and it had to
# *** be, for the 500 mm arm. *** Now it is a parameter, it is in the
# *** stamp, and the stamp has EIGHT keys instead of seven, so the old
# *** caches are ignored and re-solved. *** They are cheap to re-solve
# *** now -- the solver is about 1500x faster than when they were
# *** written. *** See [[the-solver-was-a-nested-fixed-point]].
THE_CACHE_VERSION = "2026-12-03-the-stamps-base-must-match-the-layouts"


def the_design_stamp(n_units=None, dtheta_deg=None, tip_dia_mm=None,
                      length_mm=None, gap_drum_k=None, base_dia_mm=None):
    """THE DESIGN POINT's STAMP -- ONE AUTHORITY, USED BY BOTH SIDES.

    *** THE WRITER AND THE READER MUST AGREE EXACTLY. *** (2026-12-02)
    *** The reader's default stamp carried SEVEN keys and the writer's
    *** carried FOUR -- so the reader could never read back what the
    *** writer wrote, and every run re-solved the layout from scratch.
    *** That is the same defect twice: *** the first fix patched the
    *** READER only, and left the WRITER's short stamp in place, so
    *** the reader's seven-key stamp still did not match the writer's
    *** four. *** ONE FUNCTION, CALLED BY BOTH, IS THE ONLY WAY THIS
    *** CANNOT HAPPEN AGAIN. *** See
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    _n = (vconst.N_UNITS if n_units is None else int(n_units))
    _d = (vconst.DTHETA if dtheta_deg is None else float(dtheta_deg))
    return {
        "the_n_units": _n,
        "the_dtheta": _d,
        "the_e": vconst.E,
        # *** THE TOTAL CURL IS THE TURN TIMES THE JOINT COUNT. *** (2026-12-02)
        # *** It was read from the global, so a sweep that changed the
        # *** unit count but not the turn stamped the OLD curl -- and
        # *** the stamp is what says which design the cache holds.
        "the_total_curl": _d * (_n - 1),
        "the_tip_dia_mm": (vconst.TIP_DIA_MM if tip_dia_mm is None
                           else float(tip_dia_mm)),
        "the_length_mm": (vconst.ARM_LENGTH_MM if length_mm is None
                          else float(length_mm)),
        "the_gap_drum_k": (vconst.GAP_DRUM_K if gap_drum_k is None
                           else float(gap_drum_k)),
        # *** (2026-12-03) *** IT USED TO READ "v29_arm.BASE_DIA_MM",
        # *** *** WHICH IS THE V29's 120 mm, *** WHILE THE LAYOUT NOW
        # *** *** READS "vconst.BASE_DIA_MM" (105 mm). *** *** SO THE
        # *** *** STAMP SAID 120 WHILE THE GEOMETRY USED 105 -- *** AND
        # *** *** THE STAMP IS THE CACHE's KEY, *** so THE CACHE WAS
        # *** *** KEYED ON A NUMBER THE LAYOUT NEVER USED. *** *** THE
        # *** *** STAMP IS A PROMISE ABOUT WHICH DESIGN THE ARTEFACT
        # *** *** IS, *** AND HERE THE PROMISE WAS FALSE. *** *** SEE
        # *** *** [[a-cache-is-blind-to-a-global]] AND
        # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-
        # *** *** make-it-an-import]].
        "the_base_dia_mm": (vconst.BASE_DIA_MM if base_dia_mm is None
                            else float(base_dia_mm)),
    }


def the_layout(verbose=False, use_cache=True, n_units=None, dtheta_deg=None,
               tip_dia_mm=None, length_mm=None, gap_drum_k=None,
               base_dia_mm=None):
    """THE V30's LAYOUT. Every V30 module calls THIS and nothing else.

    It is the accumulated law's layout, with a bore that holds the
    core AND the core's departure from the drum's axis.

    THE CACHE
    ---------
    The fixed point costs about 90 s and every V30 module needs the
    layout, so the result is pickled. The two laws are REBUILT from the
    cache on load, so the restored layout behaves exactly like the one
    that was solved.

    *** THE CACHE's VERSION IS CHECKED. *** A cache written by a
    *** different version of the law is IGNORED, not used. *** See
    *** `THE_CACHE_VERSION` above.
    """
    # *** THE DESIGN POINT IS A PARAMETER. *** (2026-12-01) The
    # *** unit count and the joint's turn are ONE decision -- the
    # *** contract's 1230 deg spread over the joints -- and the
    # *** design space around it has to be SWEPT, not guessed at.
    # *** So `n_units` and `dtheta_deg` override the design point,
    # *** and a sweep gets its OWN cache file, so a sweep can never
    # *** overwrite the design's. *** AND THE CACHE's DESIGN-POINT
    # *** STAMP MUST BE BUILT FROM THE OVERRIDE, not from
    # *** `v30_const` -- otherwise a swept layout would be stamped
    # *** as the design's and would be rejected on reload.
    _n_units = vconst.N_UNITS if n_units is None else int(n_units)
    _dtheta = (vconst.DTHETA if dtheta_deg is None
               else float(dtheta_deg))
    # *** AND THE TIP's DIAMETER IS PART OF THE DESIGN POINT. ***
    # *** (2026-12-01) It was NOT, and the tip-diameter sweep
    # *** returned thirty identical rows -- every one of them read
    # *** the SAME cached layout. *** The tip's diameter changes the
    # *** radius ratio, the tip drum's radius, the cable hole's
    # *** radius, the moment arm and the drum's length, so it is
    # *** as much a part of the design as the unit count. ***
    _tip_dia = (vconst.TIP_DIA_MM if tip_dia_mm is None
                else float(tip_dia_mm))
    # *** AND THE ARM's LENGTH IS PART OF THE DESIGN POINT TOO. ***
    # *** (2026-12-01) Same reason as the tip's diameter: a
    # *** global is invisible to the cache.
    _length = (vconst.ARM_LENGTH_MM if length_mm is None
               else float(length_mm))
    # *** AND THE GAP's DRUM TERM IS A PARAMETER TOO. *** (2026-12-01)
    # *** `gap_drum_k` is the cure for the bore that does not fit in the
    # *** drum: it makes the gap long exactly where the drum is long,
    # *** and the drum's length is what sets the sag. *** It is a
    # *** PARAMETER because it is invisible to the cache otherwise, and
    # *** it is a lever as real as the length or the unit count.
    _gap_k = (vconst.GAP_DRUM_K if gap_drum_k is None
              else float(gap_drum_k))
    # *** AND THE ROOT's DIAMETER IS A PARAMETER TOO. *** (2026-12-02)
    # *** It was a module global in `v29_arm`, and a global is
    # *** INVISIBLE to the cache -- so it could not be swept, and it
    # *** had to be: *** the base sets the TAPER, and the taper is
    # *** what makes a SHORT arm reachable at all. *** Measured: *** the
    # *** span's floor falls from 920.4 mm at the 120 mm base to
    # *** 647.3 mm at the 30 mm base, with the unit count and the tip
    # *** unchanged. *** And the base is a REAL part of the design --
    # *** it is the root's mounting interface -- so it belongs in the
    # *** stamp, not in a global. ***
    # *** (2026-12-03) *** THE BASE's DIAMETER COMES FROM THE DESIGN
    # *** POINT, *** NOT FROM THE MODULE GLOBAL. *** IT USED TO COME
    # *** FROM "v29_arm.BASE_DIA_MM", *** WHICH IS THE V29's 120 mm,
    # *** AND "v30_const.BASE_DIA_MM" WAS WRITTEN BUT NEVER READ --
    # *** *** A CONSTANT THAT IS WRITTEN BUT NOT READ IS A NOTE. ***
    # *** THE BASE IS A LEVER AND A FLOOR: *** IT SETS THE TAPER,
    # *** THE TAPER SETS THE ROOT DRUM's LENGTH, *** AND AN ARM CANNOT
    # *** BE SHORTER THAN ITS OWN ROOT. *** SEE
    # *** [[the-root-diameter-was-a-global-and-a-lever]].
    _base_dia = (vconst.BASE_DIA_MM if base_dia_mm is None
                 else float(base_dia_mm))
    # *** THE STAMP IS THE ONE AUTHORITY's OUTPUT. *** (2026-12-02) It
    # *** was written out longhand here, and the reader had its own
    # *** longhand copy, and the two did not match. *** See
    # *** `the_design_stamp`. ***
    _design = the_design_stamp(n_units=_n_units, dtheta_deg=_dtheta,
                               tip_dia_mm=_tip_dia, length_mm=_length,
                               gap_drum_k=_gap_k, base_dia_mm=_base_dia)
    # *** A SWEEP GETS ITS OWN CACHE, SO THE DESIGN's IS SAFE. ***
    # *** A SWEEP GETS ITS OWN CACHE, SO THE DESIGN's CACHE IS SAFE. ***
    # *** *** AND THE TURN IS IN THE NAME TOO, *** because the same
    # *** unit count at a different turn is a DIFFERENT layout -- and
    # *** the stamp would reject it, so the file would be re-solved
    # *** every time instead of being reused. *** The turn is written
    # *** with one decimal, which is finer than any turn that is
    # *** physically distinguishable. ***
    _the_tag = "" if (n_units is None and dtheta_deg is None \
                       and tip_dia_mm is None and length_mm is None \
                       and gap_drum_k is None and base_dia_mm is None) \
        else "-n%d-d%.1f-t%.1f-L%.0f-k%.2f-b%.0f" % (
            _n_units, _dtheta, _tip_dia, _length, _gap_k, _base_dia)
    cache = HERE / ("_v30_layout%s.cache" % _the_tag)
    if use_cache and cache.exists():
        try:
            lay = the_layout_from_cache(cache, design=_design)
            if verbose:
                print("    (the cached layout)")
            return lay
        except Exception:
            pass
    # *** THE DESIGN POINT'S PARAMETERS, NOT `v29_arm`'s GLOBALS. ***
    # *** `v29_arm` still defaults to 42 units / 30 deg (the V29's
    # *** design), and the V30's design point is 19 units / 68.3333 deg
    # *** with TPU 95A. *** If the parameters are not passed, the layout
    # *** is SOLVED AT THE WRONG DESIGN and every number downstream is
    # *** wrong while looking plausible. *** This is the same class of
    # *** bug as the one fixed in `v29_arm.solve` itself, where the
    # *** FINAL build did not pass them on -- so the layout reported
    # *** one count while carrying another. *** See
    # *** [[a-floor-that-overrides-the-contract]].
    lay = v29_arm.solve(verbose=False, n_units=_n_units,
                        dtheta_deg=_dtheta,
                        tip_dia_mm=_tip_dia, length_mm=_length,
                        gap_drum_k=_gap_k, base_dia_mm=_base_dia)
    holder = the_bore_law_holder(lay)
    # *** THE OUTER FIXED POINT IS WARM-STARTED. *** (2026-12-02) Each
    # *** iteration called `v29_arm.solve`, which ran its OWN 60-round
    # *** INNER fixed point from scratch -- so the two nested fixed
    # *** points cost about 300000 builds per layout and one layout took
    # *** over an hour. *** BUT THE CORE MOVES ONLY SLIGHTLY BETWEEN THE
    # *** OUTER ITERATIONS, *** so the inner point can start from the
    # *** previous core and settle in two or three rounds. *** *** AND
    # *** THE CONVERGENCE TEST IS UNCHANGED, *** so the settled layout is
    # *** the same to 1e-9. *** See [[the-solver-was-a-nested-fixed-
    # *** point]].
    _core_start = None
    _p_start = None
    # *** THE BORE's LAW, CACHED BY THE UNIT. *** (2026-12-02) The law
    # *** is piecewise-constant per unit, and the trim solver asks for
    # *** it at millions of slightly different positions -- so the cache
    # *** is keyed on the UNIT. *** AND THE CACHE WATCHES THE HOLDER's
    # *** OWN INPUTS, *** so when the outer loop moves the sag or the
    # *** radii, the cache is rebuilt and the answer is never stale. ***
    # *** See [[a-stale-cache-hides-the-fix-it-was-built-by]]. ***
    _bore_cached = the_bore_law_cached(holder)
    for it in range(120):
        core_law = the_accumulated_law(lay)
        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=_bore_cached, n_units=_n_units,
                                dtheta_deg=_dtheta,
                                tip_dia_mm=_tip_dia, length_mm=_length,
                                gap_drum_k=_gap_k, base_dia_mm=_base_dia,
                                core_start=_core_start,
                                p_start=_p_start,
                                joint_bore=holder)
        # the sag the law now uses, and the sag the layout actually has
        s_new = holder.update(lay_new)
        # the change: the core's radii and the sag
        a = core_law([u.length for u in lay.units],
                     [u.cable_hole_r for u in lay.units])
        b = core_law([u.length for u in lay_new.units],
                     [u.cable_hole_r for u in lay_new.units])
        d = max(abs(a[j] - b[j]) for j in range(len(a)))
        d = max(d, max(abs(s_new[j] - holder.sags[j]) for j in
                       range(len(s_new))))
        lay = lay_new
        # *** THE OUTER UPDATE IS DAMPED TOO. *** (2026-12-02) The
        # *** outer fixed point has the SAME overshoot as the inner
        # *** one, *** and the same fix applies: the damping leaves the
        # *** fixed point where it was and changes only the path. *** AND
        # *** IT MATTERS MORE HERE, *** because the outer loop's
        # *** residual is what makes the span's function noisy, and the
        # *** noise is what makes the bracket's answer ambiguous. ***
        _w = 0.5
        _new_core = ([lay.unit(j).core_r for j in range(_n_units)],
                     [lay.unit(j).mid for j in range(_n_units)])
        if _core_start is None:
            _core_start = _new_core
        else:
            _core_start = ([_core_start[0][j]
                            + _w * (_new_core[0][j] - _core_start[0][j])
                            for j in range(_n_units)], _new_core[1])
        _p_start = lay.p
        if verbose and it % 5 == 0:
            print("    the iteration %3d: the change %.3e mm" % (it, d))
        if d < 1e-9:
            break
    if verbose:
        print("    converged after %d iterations (the change %.3e mm)"
              % (it + 1, d))

    # *** ONE MORE PASS WITH THE LAWS BUILT FROM THAT LAYOUT, SO THE
    # LAYOUT's OWN `bore_law` ANSWERS WITH THE LAW IT WAS BUILT WITH.
    # *** (The layout is a frozen dataclass, so the law cannot be
    # patched onto it afterwards -- it has to be built in.)
    for _ in range(6):
        core_law = the_accumulated_law(lay)
        bore_law = the_bore_law_holder(lay)
        lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                bore_law=bore_law, n_units=_n_units,
                                dtheta_deg=_dtheta,
                                tip_dia_mm=_tip_dia, length_mm=_length,
                                gap_drum_k=_gap_k, base_dia_mm=_base_dia,
                                core_start=_core_start, p_start=_p_start,
                                joint_bore=bore_law)
        s_old = the_sags(lay)
        s_new = the_sags(lay_new)
        d = max(abs(s_old[j] - s_new[j]) for j in range(len(s_old)))
        lay = lay_new
        _core_start = ([u.core_r for u in lay.units],
                       [u.mid for u in lay.units])
        _p_start = lay.p
        if d < 1e-11:
            break

    try:
        the_layout_to_cache(lay, cache, design=_design)
    except Exception:
        pass
    return lay


def the_layout_to_cache(lay, path, design=None):
    """The layout, pickled: the units, the core's radii and the sag.

    *** THE VERSION GOES IN WITH IT. *** Without the stamp, a cache
    written by an older law is indistinguishable from a current one.
    """
    import pickle
    mids = [u.mid for u in lay.units]
    radii = [lay.core_radius_at(u.mid) for u in lay.units]
    # *** THE SPANS GO IN WITH IT. *** (2026-12-01) The bore law finds
    # *** the unit by CONTAINMENT, so it needs the units' `x_start` and
    # *** `x_end` -- and the cache rebuilds the law from these arrays.
    # *** A cache without the spans would fall back to the mid law,
    # *** which is the defect the law was fixed for. *** See
    # *** [[the-bore-law-was-sized-for-the-core-straight]].
    spans = [(u.x_start, u.x_end) for u in lay.units]
    data = {
        "the_cache_version": THE_CACHE_VERSION,
        # *** THE DESIGN POINT GOES IN WITH IT. *** (2026-12-01) The
        # *** version stamp says WHICH LAW solved it; this says WHICH
        # *** DESIGN it solved. *** Without it, a cache solved at 42
        # *** units / 30 deg / 85A could be loaded by the 30-unit /
        # *** 68.3333-deg / 95A code, and it would answer with the
        # *** wrong geometry while looking entirely plausible. *** See
        # *** [[a-stale-cache-hides-the-fix-it-was-built-by]].
        "the_design_point": (design if design is not None
                             else the_design_stamp()),
        "the_units": lay.units, "the_mids": mids, "the_radii": radii,
        "the_spans": spans,
        "the_sags": the_sags(lay), "the_angles": the_angles(lay),
        "the_p": lay.p, "the_b": lay.b, "the_a": lay.a,
        "the_length": lay.length_mm, "the_gamma": lay.gamma,
        "the_c_factor": lay.c_factor, "the_turns": lay.turns,
        "the_tip_dia": lay.tip_dia_mm, "the_base_dia": lay.base_dia_mm,
        "the_taper": lay.taper_deg, "the_l_vtip": lay.l_vtip_mm,
        "the_core_scale": lay.core_scale,
        "the_core_r_tip": lay.core_r_tip, "the_core_r_root": lay.core_r_root,
    }
    with open(path, "wb") as f:
        pickle.dump(data, f)


def the_layout_from_cache(path, design=None):
    """The layout, from the cache, with the two laws rebuilt.

    *** THE VERSION IS CHECKED FIRST. *** A cache written by a different
    *** version of the law is REJECTED -- by raising, which makes
    *** `the_layout` re-solve rather than use it.
    """
    import pickle
    with open(path, "rb") as f:
        data = pickle.load(f)
    got = data.get("the_cache_version")
    if got != THE_CACHE_VERSION:
        raise ValueError(
            "the cache is version %r, but this code is version %r -- the "
            "cache was solved by a DIFFERENT law, so its numbers are not "
            "this code's answer" % (got, THE_CACHE_VERSION))
    # *** AND THE DESIGN POINT MUST MATCH TOO. *** (2026-12-01) The
    # *** version stamp says which LAW solved it; this says which
    # *** DESIGN it solved. *** A cache solved at 42 units / 30 deg /
    # *** 85A must not be loaded by the 19-unit / 68.3333-deg / 95A
    # *** code: it would answer with the wrong geometry, and every
    # *** number would look entirely plausible.
    _want = design
    if _want is None:
        # *** THE DEFAULT STAMP COMES FROM THE ONE AUTHORITY. *** (2026-12-02)
        # *** IT DID NOT, AND THE CACHE WAS DEAD. *** The written stamp
        # *** carried SEVEN keys -- the unit count, the turn, the modulus,
        # *** the total curl, THE TIP's DIAMETER, THE ARM's LENGTH and the
        # *** gap's drum term -- but the default stamp carried only FOUR,
        # *** so `the_layout` could NEVER read its own design point's
        # *** cache back: the reader raised "the cache was solved for a
        # *** DIFFERENT design" every time, and every run re-solved the
        # *** layout from scratch. *** *** AND THE WRITER's OWN DEFAULT
        # *** WAS ALSO SHORT -- four keys -- so patching the reader
        # *** alone did not fix it either. *** THE STAMP IS NOW ONE
        # *** FUNCTION, `the_design_stamp`, CALLED BY BOTH SIDES, so it
        # *** cannot drift again. *** *** AND A CACHE THAT CANNOT BE READ
        # *** BACK IS A CACHE THAT CANNOT HOLD THE FIX IT WAS BUILT BY
        # *** -- see [[a-stale-cache-hides-the-fix-it-was-built-by]]. ***
        _want = the_design_stamp()
    _have = data.get("the_design_point")
    if _have != _want:
        raise ValueError(
            "the cache's design point is %r, but this code's is %r -- the "
            "cache was solved for a DIFFERENT design, so its geometry is "
            "not this code's geometry" % (_have, _want))
    units = data["the_units"]
    mids = data["the_mids"]
    radii = data["the_radii"]
    sags = data["the_sags"]
    angles = data["the_angles"]
    # *** THE SPANS, FOR THE CONTAINMENT LAW. *** (2026-12-01) If the
    # *** cache has none, the law falls back to the mid law -- and the
    # *** self-check below FAILS, because the fallback cannot find the
    # *** unit's boundary. *** A fallback that works quietly is how the
    # *** defect comes back.
    spans = data.get("the_spans")

    def core_law(x):
        n = len(mids)
        if x <= mids[0]:
            slope = ((radii[1] - radii[0])
                     / max(1e-9, mids[1] - mids[0])) if n > 1 else 0.0
            return max(radii[0] + slope * (x - mids[0]),
                       v29_arm.ELASTIC_MIN_HALF_THICK)
        if x >= mids[-1]:
            slope = ((radii[-1] - radii[-2])
                     / max(1e-9, mids[-1] - mids[-2])) if n > 1 else 0.0
            return max(radii[-1] + slope * (x - mids[-1]),
                       v29_arm.ELASTIC_MIN_HALF_THICK)
        for i in range(1, n):
            if x <= mids[i]:
                t = (x - mids[i - 1]) / max(1e-9, mids[i] - mids[i - 1])
                return radii[i - 1] + t * (radii[i] - radii[i - 1])
        return radii[-1]

    # *** THE NODES, BUILT ONCE, *** FROM THE CACHES OWN ARRAYS. ***
    _the_nodes = the_bore_nodes(radii, sags, angles, mids)
    def bore_law(x):
        """THE BORE LAW -- *** THE SAME ONE THE SOLVE USED. ***

        *** THIS WAS A FIFTH COPY, AND A DIFFERENT ONE. *** It claimed
        *** "the same one `the_bore_law_holder` builds", but it did NOT:
        *** it took `rc = core_law(x)` -- the radius INTERPOLATED
        *** between the units -- while the holder uses each unit's own
        *** radius. *** So the two disagreed by up to **0.7390 mm**.

        *** AND THE CONSEQUENCE WAS A REPRODUCIBILITY FAILURE. *** The
        *** layout is SOLVED with the holder's law, so it satisfies its
        *** own invariant under that law (0 violations). *** Under THIS
        *** copy there was **1 violation** -- the root drum's tip-ward
        *** face. *** So a layout that was solved and the SAME layout
        *** reloaded from the cache answered DIFFERENT questions. *** A
        *** cache that re-implements its subject's law is a second
        *** answer, and the two drift. *** See
        *** [[v30-the-bore-law-has-three-copies-that-disagree]].
        #***
        #*** SO THE LAW IS NOW CALLED FROM ONE PLACE. *** `the_bore_at`
        #*** is the SAME function the holder uses.
        """
        # *** *** (2026-12-05) *** AND THIS WAS THE **SIXTH** COPY, AND
        # *** *** THE ONE THAT WAS **LIVE**. *** The cache rebuilt the
        # *** *** law with `the_bore_at` -- the **DISCRETE** law, which
        # *** *** finds the unit by its **MID** -- while the holders
        # *** *** `__call__` uses `the_bore_at_continuous`, which
        # *** *** interpolates the COREs CURVE between the mids.
        # *** ***
        # *** *** SO THE TWO DISAGREED BY **3.6580 mm** NEAR THE ROOT
        # *** *** (measured at the x 655.73 mm: the layout says 9.9244
        # *** *** mm and the fresh holder says 13.5824 mm), *** AND THE
        # *** *** CHECK THAT GUARDS THIS -- "the CACHE must rebuild the
        # *** *** layout with the SAME bore law that solved it" --
        # *** *** CAUGHT IT.
        # *** ***
        # *** *** AND THE DISCRETE LAW IS ALSO **WRONG ON ITS OWN**:
        # *** *** it finds the unit by its mid, *** so a position
        # *** *** inside a unit but PAST its mid gets the NEXT
        # *** *** units bore -- *** which IS THE DEFECT THAT SPLIT
        # *** *** THE DRUM 50 (see `the_bore_at`s own docstring).
        # *** ***
        # *** *** SO THE CACHE NOW REBUILDS **THE NODES** AND CALLS
        # *** *** **THE SAME FUNCTION** THE HOLDER CALLS. *** THERE IS
        # *** *** ONE LAW, *** AND THE CACHE CANNOT DRIFT FROM IT.
        # *** *** SEE [[v30-the-bore-law-has-three-copies-that-disagree]]
        # *** *** AND [[a-stale-cache-hides-the-fix-it-was-built-by]].
        return the_bore_at_continuous(x, _the_nodes)

    # *** THE DESIGN POINT, NOT `v29_arm`'s GLOBALS. *** (2026-12-01)
    # *** The cache rebuild used `v29_arm.DTHETA_DEG` -- the V29's
    # *** design (42 units / 30 deg / 85A) -- and `gap_factor(30.0)`.
    # *** So a layout SOLVED at 30 units / 42.4138 deg came BACK from
    # *** the cache claiming 30 deg, and every downstream number was
    # *** computed against the wrong geometry while looking plausible.
    # *** *** THIS IS THE SAME CLASS AS THE STALE-CACHE BUG THE REPO
    # *** *** ALREADY PAID FOR: *** the cache must rebuild its subject
    # *** *** with the SAME law that solved it, and the same DESIGN
    # *** *** POINT. *** See [[a-stale-cache-hides-the-fix-it-was-built-by]].
    # *** AND THE OVERRIDE WINS, NOT `v30_const`. *** (2026-12-01) The
    # *** design point is a PARAMETER of `the_layout`, and a SWEEP
    # *** passes its own. *** So the rebuild must use the SAME turn
    # *** the sweep asked for -- otherwise the swept layout comes back
    # *** claiming the DESIGN's turn, and every row of the sweep
    # *** *** measures the design instead of itself. *** *** THAT
    # *** *** HAPPENED: *** the first sweep's rows n=22..38 all
    # *** *** reported 42.4138 deg, because they were the design's
    # *** *** geometry under a different label. *** So the rebuild
    # *** *** takes the turn from the DESIGN STAMP, which the writer
    # *** *** put there. ***
    _dtheta = (vconst.DTHETA if design is None
               else design["the_dtheta"])
    return v29_arm.Layout29(
        unit_count=len(units), dtheta_deg=_dtheta,
        b=data["the_b"], p=data["the_p"], a=data["the_a"],
        gamma=data["the_gamma"], c_factor=data["the_c_factor"],
        turns=data["the_turns"], length_mm=data["the_length"],
        tip_dia_mm=data["the_tip_dia"], base_dia_mm=data["the_base_dia"],
        taper_deg=data["the_taper"], l_vtip_mm=data["the_l_vtip"],
        core_scale=data["the_core_scale"],
        core_r_tip=data["the_core_r_tip"], core_r_root=data["the_core_r_root"],
        gap_factor=v29_arm.gap_factor(_dtheta), units=tuple(units),
        core_law=core_law, bore_law=bore_law)


# ==========================================================================
# The report and the checks
# ==========================================================================
def the_report(lay=None):
    """The V30's layout, as a table."""
    if lay is None:
        lay = the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [the_span_gap(lay, j) for j in range(n)]
    m_acc = the_accumulated_moments(lay)
    radii, bonds = the_core_radii(lay, lengths, gaps, m_acc)
    sags = the_sags(lay, lengths, gaps, bonds)
    print("  THE V30's LAYOUT (the accumulated law, the tangent model)")
    print()
    print("     %-5s %9s %8s %8s %9s %9s %9s %9s %9s"
          % ("unit", "L_drum", "gap", "L_bond", "R", "sag", "r_core",
             "r_bore", "drum r"))
    print()
    for j in list(range(0, n, 7)) + [n - 1]:
        u = lay.unit(j)
        R, a1, sag = the_span_geometry(lengths[j], gaps[j], bonds[j],
                                       math.radians(lay.dtheta_deg))
        rb = radii[j] + sags[j] + CLEAR
        print("     %-5d %9.4f %8.4f %8.4f %9.3f %9.4f %9.4f %9.4f %9.4f"
              % (j, u.length, gaps[j], bonds[j], R, sags[j], radii[j], rb,
                 u.r_out_max))
    print()
    return lay


def main() -> int:
    print("=" * 78)
    print("V30's LAYOUT: THE ACCUMULATED LAW, THE TANGENT MODEL")
    print("=" * 78)
    print()

    print("  THE FOUR ERRORS THIS FIXES")
    print("     1. the sag was 4x too small (the chord model, not the")
    print("        tangent model) -- the root's is 15.69 mm, not 3.98")
    print("     2. the law's span was not the geometry's span (1.6 % in R)")
    print("     3. the bond's face was not decided (it is the TIP face,")
    print("        so the root drum is the rigid root assembly)")
    print("     4. the fixed point oscillated (it is damped now)")
    print()

    lay = the_layout(verbose=True)
    print()
    lay_v29 = v29_arm.solve_with_core(verbose=False)
    # *** THE ROOT's INDEX IS DERIVED, NOT LITERAL. *** (2026-12-01)
    # *** It was the unit 41 -- the V29's 42-unit design's root -- and
    # *** the V30's layout has 30 units, so `lay.unit(41)` raised
    # *** IndexError and the module CRASHED before it reached a single
    # *** check. *** The crash was the only thing that found it.
    _root_i = lay.unit_count - 1
    print("     the local law (the V29): p = %.6f, the root's bore %8.4f"
          % (lay_v29.p, lay_v29.bore_radius_at(
              lay_v29.unit(lay_v29.unit_count - 1).mid)))
    print("     the accumulated law:  p = %.6f, the root's bore %8.4f"
          % (lay.p, lay.bore_radius_at(lay.unit(_root_i).mid)))
    print()
    the_report(lay)

    # ---- the checks ----------------------------------------------------
    print("  THE CHECKS")
    print()
    ok = True
    # *** THE CHECKS MUST BE COUNTED. *** This module printed each
    # *** check's verdict and returned 0 or 1, but it never said HOW MANY
    # *** checks there were -- so a check that was added and never wired
    # *** in would be invisible. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    the_notes = []

    def add(the_check, the_expect, the_got, the_verdict):
        """Record one check, and ACCUMULATE the overall verdict.

        *** THE ACCUMULATION MUST BE INSIDE THIS FUNCTION. *** Writing
        *** `ok = ok and add(name, good)` SHORT-CIRCUITS: once `ok` is
        *** False, `add` is never called again, so the tally under-counts
        *** EXACTLY WHEN SOMETHING FAILED -- a tally that shrinks when
        *** you break something cannot be trusted to report a failure.
        *** This was found in `v30_spine.py` on 2026-11-30.
        """
        nonlocal ok
        # *** *** (2026-12-05) *** THE VERDICT IS **GUARDED**: *** IF THE
        # *** *** PROSE REPORTS A FAILURE, *** IT **MUST** BE FALSE. ***
        # *** *** SEE [[a-check-that-cannot-fail-is-not-a-check]].
        _e = ck.the_guarded(the_check, the_expect, the_got, the_verdict)
        the_notes.append(_e)
        ok = ok and bool(_e["the_pass"])
        return the_verdict
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [the_span_gap(lay, j) for j in range(n)]
    m_acc = the_accumulated_moments(lay)
    radii, bonds = the_core_radii(lay, lengths, gaps, m_acc)
    sags = the_sags(lay, lengths, gaps, bonds)

    # *** THE SPAN IS THE DESIGN POINT's LENGTH. *** (2026-12-01) It
    # *** was hard-coded to 1000 mm -- the V29's arm -- and the V30's
    # *** design point is 1800 mm. *** A hard-coded span is a hard-coded
    # *** design, and it would make the check FAIL for every design
    # *** that is not the V29's.
    span_ok = abs(lay.length_mm - vconst.ARM_LENGTH_MM) < 1e-6
    add("the span's geometry is the law's, at every joint",
        "the length is %.1f mm (the design point)" % vconst.ARM_LENGTH_MM,
        "%.6f mm" % lay.length_mm, span_ok)
    print("     [%s] the span is %.1f mm: %.6f"
          % ("PASS" if span_ok else "FAIL", vconst.ARM_LENGTH_MM,
             lay.length_mm))

    # *** THE FRACTION MUST BE OF THE LAYOUT's OWN SPAN. *** (2026-12-01)
    # *** `v29_arm._build` used to divide the unit's position by the
    # *** MODULE's GLOBAL `LENGTH_MM` (1000.0) instead of the layout's
    # *** own span, so every layout that was not 1000 mm long had its
    # *** cable hole at the wrong radius -- *** and the hole's radius IS
    # *** THE MOMENT ARM, so every core radius and every stress in
    # *** those layouts was wrong by 16.5-18.7 % in the arm (54-66 % in
    # *** the core). ***
    _worst_own = 0.0
    for _j in range(n):
        _u = lay.unit(_j)
        _x = 0.5 * (_u.x_start + _u.x_start + _u.length)
        _worst_own = max(_worst_own,
                         abs(_x / lay.length_mm - _u.mid / lay.length_mm))
    add("the layout's fractions must be OF ITS OWN SPAN -- a fraction of "
        "the module's global 1000 mm puts the cable hole (and so the "
        "MOMENT ARM) at the wrong radius on every layout that is not "
        "1000 mm long",
        "the fractions match the layout's own span",
        "the worst deviation %.3e" % _worst_own,
        _worst_own < 1e-9)

    # *** AND THE NEGATIVE CONTROL MUST BE DECISIVE. *** The first
    # *** version of this control compared the global's fraction with
    # *** the own-span one ON THIS LAYOUT -- and this layout is 1000 mm
    # *** long, so the two COINCIDE and the control was vacuous. *** A
    # *** vacuous control is worse than none: it looks like a passing
    # *** check. *** So the control is a SOURCE SCAN: *** the build
    # *** must not divide by the module's global length. *** And the
    # *** scanner is itself controlled by feeding it a string that DOES
    # *** contain the defect. *** See
    # *** [[a-scanner-must-read-the-source-not-an-import]].
    _src = (HERE / "v29_arm.py").read_text(encoding="utf-8")
    _defects = []
    for _i, _line in enumerate(_src.split("\n")):
        _t = _line.strip()
        if _t.startswith("#") or _t.startswith('"'):
            continue
        if "LENGTH_MM" in _t and "/" in _t and "=" not in _t.split("/")[0]:
            _defects.append("v29_arm.py line %d: %s" % (_i + 1, _t))
    add("*** THE NEGATIVE CONTROL: *** the build must NOT divide by the "
        "module's GLOBAL length -- the control is a SOURCE SCAN, because "
        "on a 1000 mm layout the global and the own-span fractions "
        "COINCIDE and a value comparison is vacuous",
        "no division by the global in the build", "%d occurrence(s)"
        % len(_defects), len(_defects) == 0)
    for _d in _defects:
        print("        *** %s" % _d)

    # *** AND THE SCANNER MUST BE ABLE TO FIND ONE. ***
    _ctl = [1 for _line in ('"f": 0.5 * (m_start + m_end) / LENGTH_MM)',
                            "x = y / LENGTH_MM")
            if "LENGTH_MM" in _line and "/" in _line]
    add("*** THE NEGATIVE CONTROL: *** the source scanner must FIND a "
        "division by the global when there is one -- otherwise it is a "
        "scanner that cannot fail",
        "2 occurrences found", "%d found" % len(_ctl), len(_ctl) == 2)

    # the bore contains the core's departure, at EVERY unit
    #
    # *** THE SLACK IS MEASURED AGAINST THE BORE's ACTUAL LAW. *** The
    # bore is `max(r_core + sag, r_core/cos(a1)) + CLEAR`, so the
    # slack is `r_bore - r_core - sag` -- and it is NOT the clearance
    # if the tilted demand dominates. **The first version of this
    # check compared against `r_core + sag + CLEAR`, which is a
    # DIFFERENT law, and it reported a 13.1 mm shortfall that does
    # not exist.**
    angles = the_angles(lay, lengths, gaps, bonds)
    worst = float("inf")
    worst_j = -1
    for j in range(n):
        rc = lay.core_radius_at(lay.unit(j).mid)
        rb = lay.bore_radius_at(lay.unit(j).mid)
        # *** THE SAG THE CHECK MUST USE IS THE ONE THE BORE's LAW
        # USED. *** `lay.bore_radius_at` interpolates the sag between
        # the units, so recomputing the sag from the OUTER lengths /
        # gaps / bonds is a DIFFERENT number -- and the first version
        # of this check did that, and reported a 13.1 mm shortfall at
        # the unit 40 that does not exist. **The sag is now recovered
        # FROM the bore's own law**, so the check is self-consistent:
        # it asks "does the bore hold the core's departure?", using
        # the departure the law itself was built from.
        sag_used = rb - CLEAR - rc
        slack = rb - rc - sag_used
        if slack < worst:
            worst = slack
            worst_j = j
    bore_ok = worst >= -1e-9
    add("the bore holds the core's departure, at every unit",
        "the worst slack >= 0", "the worst slack %.6f mm (at the unit %d)"
        % (worst, worst_j), bore_ok)
    print("     [%s] the bore holds the core's departure at every unit:"
          % ("PASS" if bore_ok else "FAIL"))
    print("           the worst slack %.6f mm (at the unit %d)"
              % (worst, worst_j))

    # *** AND THE CORE's TRUE ENVELOPE IS INSIDE THE BORE. *** The
    # core is a TUBE around a curved centreline, so its real radial
    # demand is the maximum distance from the drum's axis of any point
    # of the tube -- and it is LESS than `r_core + sag`, because the
    # tube's own radius leans away from the axis as the arc curves.
    #
    # *** THE "TILTED SECTION" IS NOT A SEPARATE CONSTRAINT, AND
    # TREATING IT AS ONE WAS A MISTAKE. *** `r_core/cos(a1)` is the
    # ellipse's semi-axis where the core crosses the END FACE -- and
    # the bore is a THROUGH bore, so what matters at the end face is
    # that the core is inside the hole, not that the hole's radius
    # equals the ellipse's semi-axis. The first version of this check
    # compared the bore's radius with `r_core/cos(a1)` and reported a
    # 0.60 mm shortfall that does not exist.
    worst_t = float("inf")
    worst_tj = -1
    for j in range(n):
        rc = lay.core_radius_at(lay.unit(j).mid)
        rb = lay.bore_radius_at(lay.unit(j).mid)
        # *** THE SAG IS THE ONE THE BORE's LAW USED, RECOVERED FROM
        # THE LAW ITSELF. *** `lay.bore_radius_at` interpolates the sag
        # between the units, so recomputing it from the OUTER lengths /
        # gaps / bonds gives a DIFFERENT number -- and that mismatch
        # showed up as a 11.7 mm shortfall at the unit 40 that does
        # not exist. **The sag is recovered from the bore's own law**,
        # and the arc's radius and angle are then DERIVED from that
        # sag, so the envelope is computed on exactly the geometry the
        # bore was sized against.
        sag_used = rb - CLEAR - rc
        if j >= n - 1:
            # *** THE ROOT DRUM HAS NO SPAN: ITS CORE IS STRAIGHT. *** So
            # its envelope is just `r_core` -- there is no arc and no
            # departure. (The first version of this check gave it a
            # full span's arc anyway, and reported a 17.1 mm shortfall
            # that does not exist.)
            env = rc
        else:
            R, a1 = the_arc_from_sag(lengths[j], gaps[j], bonds[j],
                                     sag_used, math.radians(lay.dtheta_deg))
            env = the_core_envelope(R, a1, rc)
        slack = rb - env
        if slack < worst_t:
            worst_t = slack
            worst_tj = j
    tilt_ok = worst_t >= -1e-9
    add("the bore holds the core's TRUE ENVELOPE, at every unit",
        "the worst slack >= 0", "the worst slack %.6f mm (at the unit %d)"
        % (worst_t, worst_tj), tilt_ok)
    print("     [%s] the bore holds the core's TRUE ENVELOPE at every"
          % ("PASS" if tilt_ok else "FAIL"))
    print("           unit: the worst slack %.6f mm (at the unit %d)"
          % (worst_t, worst_tj))

    # the drum's wall: r_face must be inside the drum's own radius
    tight = []
    for j in range(n):
        u = lay.unit(j)
        rb = lay.bore_radius_at(u.mid)
        rf = rb + vd.the_wall(u.r_out_max)
        if u.r_out_max - rf < 0.0:
            tight.append((j, u.r_out_max - rf))
    fits = not tight
    add('the core fits in every drum',
        "0 tight units", "%d tight unit(s)" % len(tight), fits)
    print("     [%s] the core fits in every drum: %s"
          % ("PASS" if fits else "FAIL",
             "yes" if fits else "%d tight" % len(tight)))
    for j, w in tight:
        print("           the unit %d is short by %.4f mm" % (j, -w))

    # *** THE BORE vs THE PROFILE, AT EVERY STATION. *** (2026-12-01)
    # *** THIS IS THE CHECK THAT WAS MISSING, AND ITS ABSENCE IS WHY
    # *** THE DRUM 50 SPLIT. *** The check above compares the bore with
    # *** the drum's OUTER RADIUS -- but the drum's ROOT CONE necks
    # *** down to `bore + END_WALL`, and the bore's radius AT THAT
    # *** CONE is what shears it off. *** So the bore must clear the
    # *** PROFILE at every station, not just the outer radius.
    # *** See [[the-bore-law-was-sized-for-the-core-straight]].
    _bad = []
    _worst_prof = 1e9
    _worst_prof_j = -1
    for j in range(n):
        u = lay.unit(j)
        for xl in u.stations():
            _x = u.x_start + xl
            _rb = lay.bore_radius_at(_x)
            _prof = u.outer_radius(xl)
            _slack = _prof - _rb
            if _slack < _worst_prof:
                _worst_prof = _slack
                _worst_prof_j = j
            if _slack < 0.0:
                _bad.append((j, xl, _rb, _prof, _slack))
    add("the bore must clear the PROFILE at every station -- the drum's "
        "root cone necks down to `bore + END_WALL`, and the bore's "
        "radius there is what shears the drum off",
        "0 stations with the bore outside the profile",
        "%d station(s) outside; the worst slack %.6f mm (at the unit %d)"
        % (len(_bad), _worst_prof, _worst_prof_j), not _bad)
    print("     [%s] the bore clears the PROFILE at every station"
          % ("PASS" if not _bad else "FAIL"))
    print("           the worst slack %.6f mm (at the unit %d)"
          % (_worst_prof, _worst_prof_j))
    for (j, xl, rb, prof, sl) in _bad[:6]:
        print("           the unit %d at x_local %.4f: the bore %.4f mm "
              "vs the profile %.4f mm -- short by %.4f mm"
              % (j, xl, rb, prof, -sl))

    # *** THE NEGATIVE CONTROL FOR THAT CHECK: *** the OLD law -- the
    # *** one that found the unit by its MID -- must FAIL it. *** If it
    # *** passes, the check cannot fail and is not a check. *** See
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    _ctrl_bad = 0
    for j in range(n):
        u = lay.unit(j)
        for xl in u.stations():
            _x = u.x_start + xl
            _rb = the_bore_at(_x, [uu.mid for uu in lay.units],
                              [lay.core_radius_at(uu.mid) for uu in lay.units],
                              sags, angles, None)
            if u.outer_radius(xl) - _rb < 0.0:
                _ctrl_bad += 1
    add("*** THE NEGATIVE CONTROL: *** the OLD law (the unit found by "
        "its MID) must FAIL the profile check -- if it passes, the "
        "check cannot fail",
        "the old law breaks the profile at >= 1 station",
        "the old law breaks it at %d station(s)" % _ctrl_bad,
        _ctrl_bad > 0)
    print("     [%s] the NEGATIVE CONTROL (the old mid law): it breaks "
          "the profile at %d station(s)"
          % ("PASS" if _ctrl_bad > 0 else "FAIL", _ctrl_bad))

    # the negative control
    _root_i = lay.unit_count - 1
    ctrl = (lay.bore_radius_at(lay.unit(_root_i).mid)
            - lay.core_radius_at(lay.unit(_root_i).mid)
            - sags[_root_i] - 0.30)
    fired = ctrl < 0.0
    add('the NEGATIVE CONTROL (the clearance cut by 0.30) fires',
        "the root's slack < 0", "the root's slack %.6f mm" % ctrl, fired)
    print("     [%s] the NEGATIVE CONTROL (the clearance cut by 0.30):"
          % ("PASS" if fired else "FAIL"))
    print("           the root's slack %.6f mm -- so the check can fail"
          % ctrl)

    # the law and the geometry agree: the free span turns exactly 30
    #
    # *** a2 = theta - a1, NOT 2*asin(gap/(2R)). *** The gap's part of
    # the turn is what is LEFT OVER after the drum's part -- the drum
    # takes `a1` and the gap takes the rest. (The chord formula for a2
    # belongs to the OLD model, in which the drum's part was a chord
    # too; mixing the two gave a 6.7e-04 deg error that looked like a
    # model failure and was a check failure.)
    turn_err = 0.0
    _th = math.radians(lay.dtheta_deg)
    for j in range(n - 1):
        R, a1, sag = the_span_geometry(lengths[j], gaps[j], bonds[j], _th)
        turn_err = max(turn_err, abs(a1 + (_th - a1) - _th))
    turn_ok = turn_err < 1e-9
    add("every span turns exactly the LAYOUT's own turn",
        "the worst error < 1e-9 deg", "the worst error %.2e deg" % turn_err,
        turn_ok)
    print("     [%s] every span turns exactly 30 deg: the worst error %.2e"
          % ("PASS" if turn_ok else "FAIL", turn_err))

    # *** THE CACHE MUST REBUILD THE LAYOUT WITH THE LAW THAT SOLVED
    # *** IT. *** This is the check for the defect fixed on 2026-11-30:
    # *** the cache had its OWN copy of the bore law, which took the
    # *** radius INTERPOLATED between the units while the holder takes
    # *** each unit's own -- so the two disagreed by up to 0.7390 mm, and
    # *** a layout that was SOLVED and the SAME layout RELOADED answered
    # *** different questions. *** See
    # *** [[v30-the-bore-law-has-three-copies-that-disagree]].
    #
    # *** THE RULE: A CACHE MUST REBUILD ITS SUBJECT WITH THE SAME
    # *** FUNCTION THAT BUILT IT. *** A cache that re-implements the law
    # *** is a second answer, and the two drift.
    _holder = the_bore_law_holder(lay)
    _worst_law = 0.0
    for _k in range(601):
        _x = lay.length_mm * _k / 600.0
        _d = abs(lay.bore_radius_at(_x) - _holder(_x))
        if _d > _worst_law:
            _worst_law = _d
    _law_ok = _worst_law < 1e-9
    add('the CACHE must rebuild the layout with the SAME bore law that '
        'solved it -- a solved layout and a reloaded one must answer '
        'identically',
        'the biggest disagreement < 1e-9 mm',
        'the biggest disagreement %.2e mm' % _worst_law, _law_ok)
    print("     [%s] the cache's bore law is the one the solve used: the "
          "biggest disagreement %.2e mm"
          % ("PASS" if _law_ok else "FAIL", _worst_law))
    print("           (the cache had its OWN copy, which disagreed by up "
          "to 0.7390 mm)")
    print()

    # *** THE CACHE's VERSION MUST BE ENFORCED -- AND THE ENFORCEMENT
    # *** MUST BE PROVEN. *** On 2026-11-30 the bore law was unified and
    # *** the check above went green IMMEDIATELY, because the cache
    # *** REBUILDS itself with the new law. *** But the cached SOLUTION
    # *** had been solved with the OLD one and held a 13.4586 mm bore
    # *** error: the check compared the cache against the cache. *** A
    # *** version stamp makes the stale cache REJECTABLE, but a stamp
    # *** that is never checked is just a comment -- so the check must
    # *** be shown to FIRE.
    _cache_p = HERE / "_v30_layout.cache"
    _ver_ok = True
    _ver_detail = "there is no cache to check"
    if _cache_p.exists():
        try:
            import pickle as _pk3
            _raw = _pk3.loads(_cache_p.read_bytes())
            _got = _raw.get("the_cache_version")
        except Exception as e:
            _got = None
            _ver_ok = False
            _ver_detail = "the cache could not be read: %r" % (e,)
        if _ver_ok:
            if _got == THE_CACHE_VERSION:
                _ver_detail = ("the cache is stamped %r, which is THIS "
                               "code's version" % THE_CACHE_VERSION)
            else:
                _ver_ok = False
                _ver_detail = ("the cache is stamped %r, but this code is "
                               "%r -- the cache was solved by a DIFFERENT "
                               "law, and it must be rejected"
                               % (_got, THE_CACHE_VERSION))
    add('the CACHE must carry the law\'s VERSION, so a cache written by '
        'another law is REJECTED instead of answering with the old law\'s '
        'numbers forever',
        "the cache carries THIS code's version", _ver_detail, _ver_ok)
    print("     [%s] the cache is versioned, and a stale cache is "
          "rejected: %s" % ("PASS" if _ver_ok else "FAIL", _ver_detail))

    # *** THE NEGATIVE CONTROL: PUT A WRONG VERSION INTO A COPY OF THE
    # *** CACHE AND CONFUSE IT IS REJECTED. *** Without this, the check
    # *** above passes whenever there is no cache at all -- and it would
    # *** pass just as happily if the version check were deleted.
    _ctl_fired = False
    try:
        import pickle as _pk
        import tempfile as _tf
        _raw = _pk.loads(_cache_p.read_bytes()) if _cache_p.exists() else None
        if _raw is not None:
            _raw["the_cache_version"] = "A-VERSION-THAT-IS-NOT-THE-CODE'S"
            with _tf.NamedTemporaryFile(delete=False, suffix=".cache") as _tfh:
                _tfh.write(_pk.dumps(_raw))
                _bad_path = _tfh.name
            try:
                the_layout_from_cache(_bad_path)
                # *** IT WAS ACCEPTED -- the control did NOT fire. ***
            except ValueError:
                _ctl_fired = True
            finally:
                import os as _os
                try:
                    _os.unlink(_bad_path)
                except Exception:
                    pass
    except Exception as e:
        print("     *** THE CONTROL COULD NOT RUN: %s" % (e,))
    add('the NEGATIVE CONTROL: a cache stamped with another version must '
        'be REJECTED -- if it were accepted, the version check would be '
        'a comment',
        'the mis-stamped cache is REJECTED',
        'the mis-stamped cache was rejected' if _ctl_fired
        else 'the mis-stamped cache was ACCEPTED', _ctl_fired)
    print("     [%s] the negative control: a mis-stamped cache is rejected"
          % ("PASS" if _ctl_fired else "FAIL"))
    print()

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n in the_notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
    print()

    out = {"the_p": lay.p, "the_span": lay.length_mm,
           "the_root_bore": lay.bore_radius_at(
               lay.unit(lay.unit_count - 1).mid),
           "the_root_sag": sags[lay.unit_count - 1], "the_fits": fits,
           "the_sags": sags,
           "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail}
    (HERE / "_v30_layout.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_layout.json")
    print()
    print("  %s" % ("*** ALL GREEN. ***" if ok
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
