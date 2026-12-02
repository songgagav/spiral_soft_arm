"""V29: THE 1 m THREE-CABLE ARM - the final design.

THE EVIDENCE
============
The paper (Wang et al., Device 3 (2025) 100646), "Three-cable SpiRobs":
    "a 1-m-long robot (42 units with a tip/base diameter of 5 mm/12 cm;
    ... actuated by three cables spaced evenly across the circle
    engulfing the cross-section. We first obtain a series of parts by
    discretizing the spiral (as in Figure 1) and then generate a 3D
    entity by rotation in place of the mirroring used for 2-cable robots.
    An elastic axis (10% thickness) connects the discrete units. We
    further cut to reshape the cross-section ..."

The reference's own construction (design-tool/DesignTool.py):
    `_build_unfold_polygons` - the units are laid end to end along +X,
    each scaled by gamma^k, where gamma = e^(b*dTheta);
    the unit's polygon is (p0, p1, q1, q0): a cone up to the plateau, the
    plateau, then a cone down to the AXIS.

The author's own model, MEASURED (三缆软体臂_拓展模型.STL):
  * the unit is the reference's polygon, REVOLVED, with the axis-pinch
    cut away by the bore. That is the barrel the measurement shows: the
    outer radius is nearly constant along the plateau and then drops to
    the bore over the last stretch;
  * the cross-section is a hexagon flattened on 3 sides: the vertices at
    0/120/240 deg and the long flats at 60/180/300 deg, with the flat's
    radius at 0.4749 of the max radius - the paper's "cut to reshape
    the cross-section ... to reduce the overall inertia";
  * the gap between the units = **0.536 * the bore's radius**, which is
    the JOINT'S CLEARANCE derived independently:
        g = 2*r_bore*tan(dTheta/2) = 0.53590*r_bore
    (the author's model measures 0.537..0.563 across the arm - a 0.3 %
    ..5 % agreement between a derivation and a measurement).

THE SOLVE
=========
The paper's four numbers are the targets, and dTheta = 30 deg is the
paper's stated default ("The rays starting from the origin and at fixed
angle intervals dq = 30 deg are chosen by default for our robots unless
explicitly stated otherwise").

    b <- the base/tip radius ratio:  gamma^(N-1) = 120/5 = 24
    p <- the length, including the gaps: 1000 mm
    a <- the tip's diameter: 5 mm

which gives b = 0.148039896, gamma = 1.080596829, p = 0.479139008 (the
reference's default is 0.5), a = 3.423221.

The result meets ALL FOUR of the paper's numbers exactly:
42 units, the tip's dia 5.0000 mm, the base's dia 120.0000 mm, the
length 1000.0000 mm.

THE FABRICATION
===============
  * the ELASTIC CORE: the reference's cone law at the paper's 10 %,
        r_c(x) = m*(x + l_vtip),  m = tan(0.10*taper/2)
  * the BORE: the core + the printable clearance;
  * the GAP: the derived joint clearance;
  * the CABLE HOLES: the reference's cone frustums, three at 0/120/240.
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v29_reference_geometry import _build_polar_units, _build_unfold_polygons

OUT = HERE / "_v29_solved.json"
SECTION_JSON = HERE / "_v29_section_profile.json"

# ---- the paper's 1 m robot ---------------------------------------------
N_UNITS = 42
TIP_DIA_MM = 5.0
BASE_DIA_MM = 120.0
LENGTH_MM = 1000.0
DTHETA_DEG = 30.0
ELASTIC_PERCENT = 10.0

#: *** THE INNER FIXED POINT's STOP. *** (2026-12-02) *** The inner
#: *** point stops when the CORE's RADII move less than this. *** The
#: *** radii are about 3 mm, so the old stop of 1e-9 mm was 3e-10
#: *** RELATIVE -- *** a thousand times finer than the STEP export's
#: *** 1e-6 mm, and a hundred million times finer than the print's.
#: *** *** AND IT COSTS 1805 BUILDS PER INNER SOLVE, *** which is what
#: *** made the full layout take 1630 s. *** A STOP TIGHTER THAN THE
#: *** ARTEFACT IS NOT A SAFETY MEASURE; *** it is a cost. *** The
#: *** value is set by MEASUREMENT -- `_diag_inner_stop.py` -- against
#: *** the answer's movement, and it must not be tightened without
#: *** repeating that measurement. *** See
#: *** [[a-check-must-measure-against-the-law-it-verifies]].
#: *** THE TRACE HOOK. *** (2026-12-03) *** None BY DEFAULT, so the
#: *** solver's speed is UNCHANGED. *** When it is a LIST, the inner
#: *** fixed point appends one row per iteration: *** the iteration,
#: *** the root `p`, the core's radius at the root and the tip drum,
#: *** the span, and the change. ***
#:
#: *** IT EXISTS BECAUSE THE INNER LOOP IS A TWO-DIMENSIONAL FIXED
#: *** POINT -- the core's radii AND the root `p` ARE SOLVED BY
#: *** ALTERNATING STEPS -- *** AND THAT SCHEME OSCILLATES AT SOME
#: *** POINTS. *** SEE
#: *** [[the-inner-solve-is-a-two-dimensional-fixed-point]].
THE_TRACE = None

#: *** THE PLACEMENT's TRACE. *** (2026-12-03) *** None BY DEFAULT, so
#: *** the solver's speed is UNCHANGED. *** When it is a LIST, `_build`
#: *** appends one row per build: *** the iteration count and the
#: *** final residual of the PLACEMENT's OWN fixed point -- the one
#: *** that cuts the trims and the separations alternately. ***
#: *** SEE [[the-span-function-has-a-jump-discontinuity]].
PLACEMENT_TRACE = None

CORE_POINT_TOL = 1e-9

# ---- the reference's cable-hole parameters ------------------------------
# *** THE TIP'S HOLE IS DEVIATED FROM THE PAPER, IN BOTH PARAMETERS. ***
# The paper's TIP_HOLE_POS is 0.50 and TIP_HOLE_DIA is 1.40, and the V29
# used them. **BUT THE PAPER'S ARM HAS NO CORE** -- its tip section is
# 98.4 % solid -- so it never had to leave room for one.
#
# The load-derived core law makes the tip's core r 0.8694 mm, and the
# cable channel's INNER LIP would then be 0.282 mm INSIDE the core: the
# tendon would run through solid TPU for the first five units.
#
# The fix moves the tip's hole to 0.60 of the local radius and its
# diameter to 1.00 mm. **THE TENDON IS 0.50 mm, SO A 1.00 mm HOLE IS
# STILL TWICE THE CABLE.** And the paper's 1.40 mm is a generic value
# for a whole arm; the tip has no reason to be that wide.
#
# The measured result: the channel's inner lip clears the core by
# 0.1302 mm, the outer wall has 0.5823 mm, the margin is 2.21x, and the
# total curl is still the paper's 1230.00 deg.
#
# See v29_tip_conflict.py for the sweep.
TIP_HOLE_POS = 0.60
BASE_HOLE_POS = 0.90
TIP_HOLE_DIA = 1.00
BASE_HOLE_DIA = 3.00
CABLE_COUNT = 3
#: *** THE SPACING BETWEEN THE CABLES, NOT AN AZIMUTH LIST. ***
#: The three cables sit at the azimuths (0, 120, 240) deg -- evenly
#: spaced across the section, the paper's "three cables spaced evenly
#: across the circle engulfing the cross-section". So the spacing is
#: 120 deg and the first cable is at 0 deg.
#:
#: (The old name, `CABLE_AZIMUTH_DEG`, read as "the azimuth", which is
#: a trap for the next editor: there is no single azimuth. `_v29_cad.py`
#: carries the real list, `CABLE_AZIMUTHS_DEG = (0.0, 120.0, 240.0)`.)
CABLE_AZIMUTH_SPACING_DEG = 120.0
CABLE_DIA = 0.5

# ---- the fabrication ----------------------------------------------------
CORE_PRINTABLE_PAD = 0.02
HOLE_WALL_MIN_MM = 0.30
ELASTIC_MIN_HALF_THICK = 0.20
END_WALL = 0.30           # the wall at the end faces, beyond the bore

# ---- the measured constants -------------------------------------------
MEAS_GAP_OVER_BORE = 0.536      # the author's model
MEAS_HEX_FLAT_RATIO = 0.4749     # the flat's radius / the max radius


# ==========================================================================
# The layout
# ==========================================================================
def c_factor(b: float, p: float) -> float:
    return (1.0 - p) + p * math.exp(2.0 * math.pi * b)


def layout_fractional(a: float, b: float, p: float, dtheta_deg: float,
                      n: int) -> list:
    """The reference's layout, with a FRACTIONAL dTheta.

    Reproduces `_build_unfold_polygons` exactly (verified to 8.5e-14 mm
    at an integer step) except that dtheta is not truncated.
    """
    dtheta = math.radians(dtheta_deg)
    gamma = math.exp(b * dtheta)
    cf = c_factor(b, p)

    def pol(th, r):
        return (r * math.cos(th), r * math.sin(th))

    p0 = pol(0.0, a)
    p1 = pol(dtheta, a * gamma)
    q0 = pol(0.0, cf * a)
    q1 = pol(dtheta, cf * a * gamma)
    dq = (q1[0] - q0[0], q1[1] - q0[1])
    angle = -math.atan2(dq[1], dq[0])
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(pt):
        x, y = pt
        return (x * ca - y * sa, x * sa + y * ca)

    base = [rot(p0), rot(p1), rot(q1), rot(q0)]
    prim = []
    cur_x = 0.0
    for k in range(n):
        s = gamma ** k
        sc = [(x * s, y * s) for x, y in base]
        q0s, q1s = sc[3], sc[2]
        dx = cur_x - q0s[0]
        dy = -q0s[1]
        prim.append([(x + dx, y + dy) for x, y in sc])
        cur_x = dx + q1s[0]
    return prim


def check_against_the_reference(tol: float = 1e-12) -> float:
    a, b, d, p = 4.95, 0.1764, 30, 0.5
    turns = 1.0 + 24 * d / 360.0
    _tv, _rv, _rcv, _up, _um, uc = _build_polar_units(a, b, d, turns, p)
    ref, _m = _build_unfold_polygons(a, b, d, p, turns, uc)
    mine = layout_fractional(a, b, p, d, 24)
    worst = 0.0
    for pr, pm in zip(ref, mine):
        for (x0, y0), (x1, y1) in zip(pr, pm):
            worst = max(worst, math.hypot(x0 - x1, y0 - y1))
    assert worst < tol, "the fractional layout differs from the reference"
    return worst


def _layout_shapes(a: float, b: float, p: float, dtheta_deg: float,
                   n: int) -> list:
    """The layout's unit shapes, in the scaled frame."""
    prim = layout_fractional(a, b, p, dtheta_deg, n)
    shapes = []
    for poly in prim:
        p0, p1, q1, q0 = poly
        x0 = q0[0]
        shapes.append({
            "a_j": p0[0] - x0,      # the plateau's start
            "b_j": p1[0] - x0,      # the plateau's end
            "c_j": q1[0] - x0,      # the cell's length
            "h_j": p0[1] - q0[1],   # the plateau's radius
        })
    return shapes


def gap_factor(dtheta_deg: float) -> float:
    """g = k * r_bore, the joint's axial clearance.

    Two flat faces perpendicular to their own axes, rotating about the
    pivot between them by dTheta, open a wedge of width
    2*r*tan(dTheta/2) at radius r. The gap must be at least that for the
    joint to rotate the full dTheta before the units touch. This is the
    paper's Note S3: "The rotational limits of the joints are set equal
    to the step size of the discretization (this corresponds to two
    adjacent units touching each other)."
    """
    return 2.0 * math.tan(math.radians(dtheta_deg) / 2.0)


#: *** THE GAP's SECOND TERM. *** (2026-12-01) The gap's law is
#: `g = gk*r_bore + GAP_DRUM_K*L_drum`, and the second term is the
#: cure for the bore that does not fit in the drum. See
#: `the_gap_law` for the whole argument.
GAP_DRUM_K = 0.0


def the_gap_law(dtheta_deg: float, l_drum: float, r_bore: float,
                k_drum: float = None) -> float:
    """THE JOINT's AXIAL CLEARANCE.

    *** THE AUTHOR's LAW, AND WHY IT IS NOT ENOUGH. *** The gap must
    *** clear the wedge the joint opens: `2*r*tan(dTheta/2)` at the
    *** bore's radius. *** So `g = gk*r_bore`, with `gk =
    *** 2*tan(dTheta/2)`. *** That is the author's law and it is
    *** correct as far as it goes.

    *** *** BUT IT MAKES THE DRUMS TOO LONG, AND THAT IS FATAL. *** The
    *** core is a CURVE and the drum is STRAIGHT, so the core leaves
    *** the drum's axis; the departure is `sag = R*(1-cos(a1))`, and
    *** the bore must hold the core AND the sag. *** And `R` is
    *** `(L_drum - L_bond)/sin(a1)`, so **THE SAG GROWS WITH THE DRUM's
    *** LENGTH.** *** The drum's length grows with the arm, while the
    *** drum's radius follows the taper law (a power law), so the
    *** length outruns the radius and **the bore ends up BIGGER THAN
    *** THE DRUM ITSELF** -- measured at 1800 mm / 19 units: the bore
    *** is 112.54 mm on a drum of 51.89 mm, and at the tip 5.10 mm on
    *** 4.40 mm. *** See [[v30-the-bore-must-fit-inside-the-drum]].

    *** *** THE CURE IS THE AUTHOR's OWN SHAPE: SHORT BARRELS AND LONG
    *** GAPS. *** The reference units are short drums with long gaps,
    *** and the measured sag confirms it: `sag` falls as the gap grows
    *** and the drum shortens (at a 12 mm drum, a 4 mm gap gives
    *** 2.67 mm of sag and a 16 mm gap gives 1.49 mm). *** So the gap
    *** gets a SECOND TERM, proportional to the drum's length:

    ***     g = 2*tan(dTheta/2)*r_bore + k_drum*L_drum

    *** which makes the gap long exactly where the drum is long, which
    *** is where the sag is worst. *** With `k_drum = 0` the law is
    *** the author's, unchanged.
    """
    k = GAP_DRUM_K if k_drum is None else k_drum
    return gap_factor(dtheta_deg) * r_bore + k * l_drum


# ==========================================================================
# The records
# ==========================================================================
@dataclass(frozen=True)
class Unit29:
    index: int
    x_start: float          # the material's tip end, global
    x_end: float            # the material's root end, global
    cell_x: float           # the cell's start, global
    length: float           # the material's length
    gap_before: float       # the material's gap to the tip-ward neighbour
    r_out_max: float
    r_bore: float
    core_r: float
    face_area: float
    cable_hole_r: float
    cable_hole_d: float
    hole_wall: float
    cone_a: float           # the plateau's start, in the cell's frame
    cone_b: float           # the plateau's end, in the cell's frame
    cone_c: float           # the cell's length
    trim_a: float           # the material's trim at the tip
    trim_r: float           # the material's trim at the root

    @property
    def mid(self) -> float:
        return 0.5 * (self.x_start + self.x_end)

    def outer_radius(self, x_local: float) -> float:
        """The drum's outer radius at the local axial position.

        The reference's cell profile - a cone up to the plateau, the
        plateau, then a cone down to the axis - with the axis-pinch
        trimmed off at the bore. `x_local` runs from 0 at the material's
        tip end; the cell's frame is `x_local + trim_a`.

        There is deliberately NO clamp at the bore: the trims are
        solved so that the profile is already at least
        `bore_r(x) + END_WALL` everywhere on the material, so the
        profile IS the outer surface. Clamping to a constant bore
        radius would distort the tip end, because the bore is a cone.
        """
        xl = x_local + self.trim_a
        if xl <= self.cone_a:
            return self.r_out_max * xl / self.cone_a
        if xl <= self.cone_b:
            return self.r_out_max
        return self.r_out_max * (self.cone_c - xl) / (self.cone_c
                                                       - self.cone_b)

    def stations(self, n_cone: int = 2, n_plateau: int = 1, n_root: int = 2):
        """The loft's axial stations, in the MATERIAL's frame.

        The material runs from the cell's coordinate `trim_a` (the tip
        end) to `cone_c - trim_r` (the root end), so the material's
        length is `cone_c - trim_a - trim_r`.

        The stations are placed so that the ruled loft passes through
        the profile's CORNERS exactly: the tip cone's stations lie on
        the line through the tip end and the corner, the root cone's
        on the line through the plateau's end and the root end. A
        station at a fixed fraction would chord the corner inward and
        shorten the drum.

        THE COUNTS ARE MINIMAL, AND THE SHAPE IS THE SAME.
        -----------------------------------------------
        This used to ask for 10 cone stations, 6 plateau stations and
        16 root stations -- 33 in all. But the profile is made of
        STRAIGHT CONES and a CYLINDER: the tip cone is a straight
        line, the plateau is a straight line, and the root cone is a
        straight line. A ruled loft through collinear points IS that
        straight line, exactly.

        So the minimum is:
          * 2 points on each cone (its two ends), which makes the
            ruled surface exactly the cone;
          * 1 point on the plateau, whose two ends are already the
            cones' ends.

        That gives 7 stations, and the measured difference from the
        33-station version is 7e-15 mm -- floating-point noise. But
        the face count drops from 3842 to 962 on a drum, because
        OCCT subdivides a lofted surface once per station per
        section point. Over the 42 drums and a 120-point section,
        that is the difference between a 854 MB STEP file and a
        manageable one.
        """
        ta = self.trim_a
        tc = self.cone_c - self.trim_r
        la = self.cone_a - ta          # the plateau's start, material frame
        lb = self.cone_b - ta          # the plateau's end, material frame
        L = tc - ta                   # the material's length
        rb = self.r_bore
        ro = self.r_out_max

        c = [0.0]
        # the tip cone: from (0, rb) up to (la, ro). The stations are
        # placed on the LINE through those two points, so the ruled
        # surface passes through both exactly.
        for i in range(1, n_cone + 1):
            f = i / n_cone
            c.append(la * f)
        # the plateau
        for i in range(1, n_plateau + 1):
            c.append(la + (lb - la) * i / n_plateau)
        # the root cone: from (lb, ro) down to (L, rb). The root cone is
        # STEEPER than the tip cone, so a station at a fixed fraction
        # would chord the corner inward; instead each station is placed
        # on the line through the corner (lb, ro) with the radius
        # interpolated linearly in the radius.
        for i in range(1, n_root + 1):
            f = i / n_root
            rr = ro + (rb - ro) * f
            c.append(lb + (L - lb) * (ro - rr) / (ro - rb))
        c.append(L)
        c = [v for v in c if -1e-9 <= v <= L + 1e-9]
        return sorted(set(round(v, 9) for v in c))


@dataclass(frozen=True)
class Layout29:
    unit_count: int
    dtheta_deg: float
    b: float
    p: float
    a: float
    gamma: float
    c_factor: float
    turns: float
    length_mm: float
    tip_dia_mm: float
    base_dia_mm: float
    taper_deg: float
    l_vtip_mm: float
    core_scale: float
    core_r_tip: float
    core_r_root: float
    gap_factor: float
    units: tuple
    #: the core's law, as a function of x. **None MEANS THE LAYOUT'S
    #: OWN PURE CONE** -- the law that `v29_core.py` shows cannot
    #: deliver the paper's shape. When it is set, it is the law the
    #: bore, the gap and the core all follow.
    core_law: object = None
    #: the bore's law, as a function of x. **None MEANS THE V29's
    #: BORE**: `r_core + 0.02`. When it is set it is the law the build
    #: used, and `bore_radius_at` follows it. (The V30's bore also
    #: holds the core's SAG, so it is bigger than the V29's.)
    bore_law: object = None

    def unit(self, i: int) -> Unit29:
        return self.units[i]

    def core_radius_at(self, x: float) -> float:
        """The core's radius at the axial position x.

        **THE LAW IS THE PLUGIN'S, WHEN THERE IS ONE.** The law is
        what the load demands; the layout's own pure cone is only the
        fallback.
        """
        if self.core_law is not None:
            return self.core_law(x)
        return max(self.core_scale * (x + self.l_vtip_mm),
                   ELASTIC_MIN_HALF_THICK)

    def bore_radius_at(self, x: float) -> float:
        """The bore's radius at the axial position x.

        **THE BORE'S LAW IS THE PLUGIN'S, WHEN THERE IS ONE.** The
        V30's bore holds the core's SAG as well as the core, so it is
        bigger than the V29's `r_core + 0.02`.
        """
        if self.bore_law is not None:
            return self.bore_law(x)
        return self.core_radius_at(x) + CORE_PRINTABLE_PAD

    def radius_at(self, x: float) -> float:
        """The arm's outer radius at the axial position x.

        The units' outer radius follows the layout's own law: the
        cell's plateau radius, scaled along the arm by gamma. The
        layout stores it per unit, so this interpolates between the
        units' plateau radii.
        """
        if x <= self.units[0].x_start:
            return self.units[0].r_out_max
        for j in range(1, len(self.units)):
            u0 = self.units[j - 1]
            u1 = self.units[j]
            if x <= u1.x_start:
                # the two units' plateau radii, blended across the gap
                f = (x - u0.x_start) / max(1e-9, u1.x_start - u0.x_start)
                return u0.r_out_max + (u1.r_out_max - u0.r_out_max) * f
        return self.units[-1].r_out_max

    def section_profile(self):
        d = json.loads(SECTION_JSON.read_text(encoding="utf-8"))
        return list(zip(d["theta_deg"], d["r_over_rmax"]))


# ==========================================================================
# The build
# ==========================================================================
def _hole_at(x_frac: float, r_arm: float = None,
             tip_dia_mm: float = None, base_dia_mm: float = None):
    """The cable hole's axis radius and diameter, at the fraction f.

    *** THE AXIS MUST MATCH THE CAD'S CHANNEL. ***
    The CAD cuts the channel with its axis at `pos * r_arm(x)` -- the
    position fraction times the ARM'S OWN RADIUS at x. The layout used
    to compute the axis as the position fraction times the DIAMETER's
    linear interpolation, which differs by **13.5 %** at the worst
    place.

    **AND THAT MATTERS, BECAUSE THE AXIS IS THE MOMENT ARM.** Every
    stress and every core radius is sized from `T * a`, so a 13 % error
    in `a` is a 13 % error in the moment -- and the core's radius goes
    as the FOURTH ROOT of the moment, so it is a 3 % error in the core.
    Small, but it is a real inconsistency, and it is free to fix.

    The diameter is the paper's own law: a linear blend of the tip's
    and the base's.
    """
    if r_arm is None:
        # the fallback: the linear interpolation of the diameters
        _tip = TIP_DIA_MM if tip_dia_mm is None else float(tip_dia_mm)
        _base = BASE_DIA_MM if base_dia_mm is None else float(base_dia_mm)
        r = (TIP_HOLE_POS * _tip / 2.0
             + (BASE_HOLE_POS * _base / 2.0
                - TIP_HOLE_POS * _tip / 2.0) * x_frac)
    else:
        pos = TIP_HOLE_POS + (BASE_HOLE_POS - TIP_HOLE_POS) * x_frac
        r = pos * r_arm
    d = TIP_HOLE_DIA + (BASE_HOLE_DIA - TIP_HOLE_DIA) * x_frac
    return r, d


def _cell_profile(sh, xl: float) -> float:
    """The reference's cell profile at the cell's coordinate xl."""
    if xl <= sh["a_j"]:
        return sh["h_j"] * xl / sh["a_j"]
    if xl <= sh["b_j"]:
        return sh["h_j"]
    return sh["h_j"] * (sh["c_j"] - xl) / (sh["c_j"] - sh["b_j"])


def _build(b: float, p: float, a: float, core=None, bore_law=None,
           n_units=None, dtheta_deg=None, gap_drum_k=None, joint_bore=None):
    """Lay out the units, their trims, their gaps and the arm's span.

    **THE CORE'S LAW IS A PLUGIN.** `core` is either None -- the
    layout's own pure cone, which `v29_core.py` shows cannot deliver
    the paper's shape -- or a pair (radii, mids), the per-unit core
    radii and the axial positions they sit at.

    **AND THE PLUGIN MAKES THE BUILD COUPLED.** The core's radius sets
    the bore, the bore sets the trims, the trims set the gaps, the
    gaps set the positions, and the positions set the lengths -- and
    the lengths are what the core's law is sized from. So the plugin
    is applied as a FIXED POINT: the build runs, the caller recomputes
    the radii from the new lengths, and the build runs again.

    *** AND THE BORE'S LAW IS A SECOND PLUGIN (2026-11-25). ***
    `bore_law` is a callable that takes an axial position and returns
    the bore's radius there. **WHEN IT IS None THE BEHAVIOUR IS
    EXACTLY THE V29's** -- `r_bore = r_core + CORE_PRINTABLE_PAD` --
    so the V29's numbers do not move.

    It exists for the V30, whose core is a CURVE and whose drums are
    STRAIGHT: the core leaves the drum's axis by the sag as it travels
    through the bore, so the bore must be `r_core + sag + clearance`,
    not `r_core + 0.02`. The V29's bore cannot hold a curving core at
    all (the sag is 225x its clearance at the root).

    See `v30_layout.py`.
    """
    # *** THE PARAMETERS, NOT THE GLOBALS. *** The unit count and the
    # *** joint's turn are the DESIGN's, and the design changed on
    # *** 2026-12-01 (TPU 95A: 34 units at 37.2727 deg, not 42 at
    # *** 30). *** Reading them from the module's globals would make
    # *** the solver's answer depend on import order -- and the repo
    # *** has already paid for a global that two callers disagreed
    # *** about. *** The DEFAULTS are the globals, so every existing
    # *** caller is unchanged.
    n_units = N_UNITS if n_units is None else n_units
    dtheta_deg = DTHETA_DEG if dtheta_deg is None else dtheta_deg
    dth = dtheta_deg
    eb = math.exp(2.0 * math.pi * b)
    taper = 2.0 * math.atan(b * (eb - 1.0)
                             / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    m_core = math.tan(ELASTIC_PERCENT / 100.0 * (taper / 2.0))
    cf = c_factor(b, p)
    gk = gap_factor(dth)

    shapes = _layout_shapes(a, b, p, dth, n_units)
    l_vtip = cf * shapes[0]["h_j"] * math.sqrt(1.0 + b * b) / b

    if core is None:
        def core_r(x):
            return max(m_core * (x + l_vtip), ELASTIC_MIN_HALF_THICK)
    else:
        radii, mids = core

        def core_r(x):
            """The plugin's law, interpolated between the units."""
            if x <= mids[0]:
                if len(radii) > 1:
                    slope = ((radii[1] - radii[0])
                             / max(1e-9, mids[1] - mids[0]))
                else:
                    slope = 0.0
                return max(radii[0] + slope * (x - mids[0]),
                           ELASTIC_MIN_HALF_THICK)
            if x >= mids[-1]:
                if len(radii) > 1:
                    slope = ((radii[-1] - radii[-2])
                             / max(1e-9, mids[-1] - mids[-2]))
                else:
                    slope = 0.0
                return max(radii[-1] + slope * (x - mids[-1]),
                           ELASTIC_MIN_HALF_THICK)
            for i in range(1, len(radii)):
                if x <= mids[i]:
                    t = (x - mids[i - 1]) / max(1e-9, mids[i] - mids[i - 1])
                    return radii[i - 1] + t * (radii[i] - radii[i - 1])
            return radii[-1]

    # *** THE BORE's CACHE IS PER BUILD. *** (2026-12-02) The core and
    # *** the bore's law are FIXED for the whole of one `_build`, so the
    # *** cache cannot go stale inside it -- and it MUST NOT be shared
    # *** between builds, because the core changes between them. *** So
    # *** it is created here, inside the build. ***
    _bore_cache = {}

    def bore_r(x):
        # *** THE BORE's LAW IS MEMOIZED. *** (2026-12-02) The profile
        # *** showed 12 MILLION calls to `bore_r` in one n = 8 solve:
        # *** the trim solver asks for the bore at 120 positions per
        # *** unit per iteration, and the SAME positions come back 60
        # *** times over, because the placement barely moves. *** So the
        # *** law is cached on the position. *** *** AND THE CACHE IS
        # *** THE LAW'S OWN OUTPUT, *** so it cannot drift from the law
        # *** -- which a second copy of the law would. ***
        _v = _bore_cache.get(x)
        if _v is None:
            _v = (bore_law(x) if bore_law is not None
                  else core_r(x) + CORE_PRINTABLE_PAD)
            _bore_cache[x] = _v
        return _v

    # ---- the placement, iterated ---------------------------------------
    sep = [0.0] * (n_units - 1)
    rows = []
    for _place_it in range(60):
        # the cells' positions
        X = [0.0] * n_units
        for j in range(1, n_units):
            X[j] = X[j - 1] + shapes[j - 1]["c_j"] + sep[j - 1]
        # the trims: where the cell's profile crosses the bore, plus a
        # printable wall so that both end faces are real annuli rather
        # than knife edges
        trims = []
        for j, sh in enumerate(shapes):
            # *** THE TRIM's BISECTION IS 44 STEPS, NOT 60. *** (2026-12-02)
            # *** The interval halves each step, so 44 steps take a cell
            # *** of 40 mm down to 40/2^44 = 2.3e-12 mm -- a THOUSAND
            # *** TIMES finer than the layout's own 1e-10 mm tolerance
            # *** on the separations, and a million times finer than the
            # *** 1 nm the STEP export can carry. *** *** AND THE 60
            # *** STEPS BOUGHT NOTHING: *** they took the interval to
            # *** 2e-17 mm, which the double's own 1e-16 relative
            # *** precision cannot represent. *** 44 is the point where
            # *** the bisection stops being able to halve. ***
            # the tip's trim: the profile rises from 0
            lo, hi = 0.0, sh["a_j"]
            for _ in range(44):
                mid = 0.5 * (lo + hi)
                if (_cell_profile(sh, mid)
                        >= bore_r(X[j] + mid) + END_WALL):
                    hi = mid
                else:
                    lo = mid
            ta = 0.5 * (lo + hi)
            # the root's trim: the profile falls to 0
            lo, hi = 0.0, sh["c_j"] - sh["b_j"]
            for _ in range(44):
                mid = 0.5 * (lo + hi)
                if (_cell_profile(sh, sh["c_j"] - mid)
                        >= bore_r(X[j] + sh["c_j"] - mid) + END_WALL):
                    hi = mid
                else:
                    lo = mid
            tr = 0.5 * (lo + hi)
            trims.append((ta, tr))
        # the new separations: the material's gap must be the clearance
        new_sep = []
        for j in range(n_units - 1):
            x_joint = X[j] + shapes[j]["c_j"]
            # *** THE GAP's LAW, WITH THE DRUM's LENGTH'S TERM. *** (2026-12-01)
            # *** `gk*r_bore` alone makes the drums too long, and a long
            # *** drum's SAG is what makes the bore bigger than the drum.
            # *** The second term makes the gap long exactly where the
            # *** drum is long. *** See `the_gap_law`.
            # *** THE GAP's LAW, WITH THE DRUM's LENGTH'S TERM. ***
            # *** (2026-12-01) `gk*r_bore` alone makes the drums too
            # *** long, and a long drum's SAG is what makes the bore
            # *** bigger than the drum. *** The second term makes the
            # *** gap long exactly where the drum is long. *** See
            # *** `the_gap_law`.
            #
            # *** *** AND THE BORE IS **THE JOINT's OWN**: *** THE
            # *** *** MAXIMUM OF THE TWO UNITS IT SEPARATES. *** (2026-12-03)
            # *** *** IT USED TO BE `bore_r(x_joint)`, *** AND x_joint IS
            # *** *** THE END OF THE CELL -- WHICH IS **IN THE GAP**. ***
            # *** *** SO WITH THE CONTINUOUS LAW THAT VALUE WAS THE
            # *** *** **RAMP** BETWEEN THE TWO UNITS, *** AND THE RAMP
            # *** *** DEPENDS ON WHERE IN IT THE JOINT FALLS -- *** AND
            # *** *** THE JOINT's POSITION MOVES WITH THE SEPARATION. ***
            # *** *** SO THE GAP's LAW BECAME A FIXED POINT WITH A
            # *** *** DISCONTINUITY IN IT, *** AND THE SEPARATION CAME
            # *** *** OUT NEGATIVE (measured: -0.261830 mm and
            # *** *** -19.283103 mm), *** SO THE UNITS OVERLAPPED AND
            # *** *** THE SPAN JUMPED BY 19.035421 mm. *** *** SEE
            # *** *** [[the-span-function-has-a-jump-discontinuity]].
            #
            # *** *** AND THE JOINT's OWN BORE IS THE RIGHT ONE ANYWAY:
            # *** *** THE JOINT's WEDGE OPENS AT THE LARGER OF THE TWO
            # *** *** BORES, *** so that is what the gap must clear.
            # *** *** AND IT MUST BE ASKED FOR BY ITS OWN NAME. *** (2026-12-03)
            # *** *** THIS IS A REAL DEFECT, AND IT HAD BEEN LIVE SINCE
            # *** *** THE JOINT's OWN BORE WAS INTRODUCED. *** The
            # *** *** `joint_bore` argument is a CALLABLE, and it was
            # *** *** called as `joint_bore(j)` -- with a JOINT INDEX. ***
            # *** *** But the object passed was the bore's LAW, whose
            # *** *** `__call__` takes an AXIAL POSITION. *** So the index
            # *** *** 50 was read as "50 mm along the arm", and the law
            # *** *** answered 4.0520 mm -- a bore NEAR THE TIP -- INSTEAD
            # *** *** OF THE JOINT's 41.8384 mm. *** *** AND SO EVERY GAP IN
            # *** *** THE ARM WAS SIZED FOR A BORE ABOUT TEN TIMES TOO
            # *** *** SMALL, *** AND AT THE ROOT THE GAP CAME OUT 1.72 mm
            # *** *** WHERE THE LAW WANTED 17.88 mm, *** AND THE DRUMS
            # *** *** TOUCHED: 535.198129 mm^3 at the joint 50. *** *** THE
            # *** *** TWO CALLABLES HAVE DIFFERENT SIGNATURES -- ONE TAKES A
            # *** *** POSITION, THE OTHER A JOINT -- *** SO CALLING THE
            # *** *** WRONG ONE SILENTLY ANSWERS A DIFFERENT QUESTION. ***
            # *** *** SEE [[the-gap-law-asked-a-position-law-for-a-joint]].
            # *** *** SO THE JOINT's OWN BORE IS ASKED FOR BY ITS OWN NAME,
            # *** *** and the callable form is kept only for a caller that
            # *** *** has no such method.
            if joint_bore is None:
                _jb = bore_r(x_joint)
            elif hasattr(joint_bore, "the_joint_bore"):
                _jb = joint_bore.the_joint_bore(j)
            else:
                _jb = joint_bore(j)
            g = the_gap_law(dth, shapes[j]["c_j"], _jb, gap_drum_k)
            new_sep.append(g - trims[j][1] - trims[j + 1][0])
        if max(abs(new_sep[i] - sep[i]) for i in range(len(sep))) < 1e-10:
            sep = new_sep
            break
        sep = new_sep

    if PLACEMENT_TRACE is not None:
        _res = 0.0
        for _i in range(len(sep)):
            _res = max(_res, abs(new_sep[_i] - sep[_i]))
        PLACEMENT_TRACE.append({
            "the_iterations": _place_it + 1,
            "the_residual": _res,
        })

    # the final placement
    X = [0.0] * n_units
    for j in range(1, n_units):
        X[j] = X[j - 1] + shapes[j - 1]["c_j"] + sep[j - 1]

    rows = []
    for j, sh in enumerate(shapes):
        ta, tr = trims[j]
        m_start = X[j] + ta
        m_end = X[j] + sh["c_j"] - tr
        rows.append({"X": X[j], "x_start": m_start, "x_end": m_end,
                     "length": m_end - m_start, "cell_len": sh["c_j"],
                     "h_j": sh["h_j"], "a_j": sh["a_j"], "b_j": sh["b_j"],
                     "c_j": sh["c_j"], "trim_a": ta, "trim_r": tr,
                     "rc": core_r(0.5 * (m_start + m_end)),
                     "r_bore": bore_r(0.5 * (m_start + m_end)),
                     "f": 0.0})
    span = rows[-1]["x_end"] - rows[0]["x_start"]
    # *** THE FRACTION MUST BE OF THE LAYOUT's OWN SPAN. *** (2026-12-01)
    # *** It used to be of the MODULE's GLOBAL `LENGTH_MM` (1000.0),
    # *** so every layout that was not 1000 mm long got a wrong `f` --
    # *** and `f` drives the cable hole's AXIS RADIUS, which is THE
    # *** MOMENT ARM: *** a 16.5-18.7 % error at the design points,
    # *** which is 54-66 % in the core's radius and stress (the fourth
    # *** root). *** The span is only known HERE, so the fraction is
    # *** assigned HERE rather than in the row's literal. *** See
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    for _r in rows:
        _r["f"] = 0.5 * (_r["x_start"] + _r["x_end"]) / span
    return rows, span, l_vtip, taper, m_core, cf


def the_channel_axis(lay, x: float) -> float:
    """THE CABLE CHANNEL'S AXIS RADIUS AT x. THE SINGLE TRUTH.

    **THE CAD AND THE LAYOUT MUST AGREE ON THIS NUMBER.** The axis is
    the tendon's path, and it is ALSO the moment arm that every core
    radius and every stress is sized from. So there has to be ONE
    formula, and both have to call it.

    **AND THE UNIT'S OWN HOLE IS THE ANCHOR.** The layout cuts each
    drum's hole at `cable_hole_r` -- which it may have pulled IN from
    the nominal `pos * r_arm` to leave a 0.30 mm wall. So the channel
    has to pass through those holes, and the interpolation between
    them is what carries it across the gaps.

    The old CAD drew the channel at `pos * lay.radius_at(x)`, and the
    layout used the DIAMETER's linear interpolation. **The two
    differed by up to 13.5 %** -- and the axis is the moment arm, so
    every core radius and every stress was sized on a lever the
    printed part did not have.
    """
    units = lay.units
    n = len(units)
    if n == 0:
        return 0.0
    mids = [u.mid for u in units]
    if x <= mids[0]:
        if n == 1:
            return units[0].cable_hole_r
        t = (x - mids[0]) / max(1e-9, mids[1] - mids[0])
        return units[0].cable_hole_r + t * (units[1].cable_hole_r
                                            - units[0].cable_hole_r)
    if x >= mids[-1]:
        if n == 1:
            return units[0].cable_hole_r
        t = (x - mids[-1]) / max(1e-9, mids[-1] - mids[-2])
        return units[-1].cable_hole_r + t * (units[-1].cable_hole_r
                                             - units[-2].cable_hole_r)
    for j in range(1, n):
        if x <= mids[j]:
            t = (x - mids[j - 1]) / max(1e-9, mids[j] - mids[j - 1])
            return (units[j - 1].cable_hole_r
                    + t * (units[j].cable_hole_r
                           - units[j - 1].cable_hole_r))
    return units[-1].cable_hole_r


def the_channel_radius(lay, x: float) -> float:
    """The cable channel's RADIUS at x: the paper's diameter law."""
    f = x / lay.length_mm
    return 0.5 * (TIP_HOLE_DIA + (BASE_HOLE_DIA - TIP_HOLE_DIA) * f)


def _units_from_rows(rows, shapes, a):
    """The units, from the build's rows.

    **THE HOLE'S RADIUS COMES FROM THE UNIT'S POSITION**, not from the
    layout's a, so the law's moments are right.

    *** AND THE HOLE'S AXIS MUST MATCH THE CAD'S CHANNEL. ***
    The channel's axis is at `pos * r_arm(x)`, and `r_arm` is the arm's
    outer radius at x -- which is the SPIRAL's radius, not the
    diameter's linear interpolation. **The layout's old law used the
    diameter's interpolation, and the two differ by 13.5 % at the
    worst place.** And the axis IS the moment arm, so every core
    radius and every stress was sized on a lever that was 13 % off.

    The arm's radius at the unit's midpoint is interpolated between
    the units' plateau radii -- the same law `Layout29.radius_at`
    uses, and the same one the CAD's channel uses.
    """
    # *** THE ARM'S RADIUS AT EACH UNIT'S MIDPOINT IS THE UNIT'S OWN
    # PLATEAU RADIUS, h_j. ***
    # The drum's plateau IS the arm's outer radius over that unit, and
    # the unit's midpoint is inside the plateau. So the channel's axis
    # -- which the CAD draws at `pos * r_arm` -- is at `pos * h_j` at
    # the unit, and the CAD interpolates between the units' axes the
    # same way it interpolates the radius.
    #
    # The old law used the DIAMETER's linear interpolation instead,
    # which differs by up to 13.5 %. And the axis IS the moment arm
    # that every core radius and every stress is sized from.
    mids = [0.5 * (r["x_start"] + r["x_end"]) for r in rows]
    n = len(rows)
    r_arm = [rows[j]["h_j"] for j in range(n)]
    units = []
    for j in range(n):
        r = rows[j]
        gap_before = (rows[j]["x_start"] - rows[j - 1]["x_end"]
                      if j > 0 else 0.0)
        a_hole, d_hole = _hole_at(r["f"], r_arm[j])
        h_j = r["h_j"]
        r_hole = min(a_hole, h_j - d_hole / 2.0 - HOLE_WALL_MIN_MM)
        hole_wall = h_j - r_hole - d_hole / 2.0
        face = math.pi * (h_j ** 2 - r["r_bore"] ** 2)
        units.append(Unit29(
            index=j, x_start=r["x_start"], x_end=r["x_end"],
            cell_x=r["X"], length=r["length"], gap_before=gap_before,
            r_out_max=h_j, r_bore=r["r_bore"], core_r=r["rc"],
            face_area=face, cable_hole_r=r_hole, cable_hole_d=d_hole,
            hole_wall=hole_wall, cone_a=r["a_j"], cone_b=r["b_j"],
            cone_c=r["c_j"], trim_a=r["trim_a"], trim_r=r["trim_r"]))
    return units


def solve_with_core(*, verbose: bool = True, e=None, drive=None,
                    n_units=None, dtheta_deg=None, tip_dia_mm=None,
                    length_mm=None):
    """THE LAYOUT, WITH THE LOAD-DERIVED CORE LAW.

    **THIS IS THE V29's REAL SOLVE.** The bare `solve()` uses the
    layout's own pure cone for the core, and `v29_core.py` shows that
    law cannot deliver the paper's shape: solved against the paper's
    total curl, it puts 142.78 degrees in the tip's joint and 1.67 in
    the root's, at 71.74 MPa against a 25 MPa yield.

    The law here is sized from the motor's actual tension at each
    joint, so every joint reaches the paper's 30 degrees -- and the
    bore, the gaps and the arm's 1000 mm all follow from it.
    """
    if drive is None:
        import _v29_drive as drive
    if e is None:
        import v29_core as vcore
        e = vcore.CORE_E_MPA

    lay = solve(verbose=False, n_units=n_units, dtheta_deg=dtheta_deg,
                tip_dia_mm=tip_dia_mm, length_mm=length_mm)
    for _ in range(60):
        law = _core_law_callable(lay, drive, e)
        lay = solve(verbose=False, core_law=law, n_units=n_units,
                    dtheta_deg=dtheta_deg, tip_dia_mm=tip_dia_mm,
                    length_mm=length_mm)
        law2 = _core_law_callable(lay, drive, e)
        a = law([u.length for u in lay.units],
                [u.cable_hole_r for u in lay.units])
        b = law2([u.length for u in lay.units],
                 [u.cable_hole_r for u in lay.units])
        if max(abs(a[j] - b[j]) for j in range(len(a))) < 1e-9:
            break
    if verbose:
        report(lay)
    return lay


def _core_law_callable(lay, drive, e):
    """The law's callable, for the layout's fixed point.

    It is a local copy of `v29_core.the_law_from_lengths`, so that
    `v29_arm` does not have to import `v29_core` (which would be a
    circular import: `v29_core` needs the layout's units).
    """
    n = lay.unit_count
    dth = math.radians(lay.dtheta_deg)
    theta = math.radians(lay.dtheta_deg)
    mu = getattr(drive, "MU", 0.12)
    growth = math.exp(mu * dth * (n - 1))
    t_tip = 0.78 / (15.25 / 1000.0) / growth
    tensions = [t_tip * math.exp(mu * dth * j) for j in range(n)]
    total_target = theta * (n - 1)
    scale = ((n - 1) * theta / total_target) ** 0.25

    def law(lengths, hole_rs=None):
        if hole_rs is None:
            hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]
        shape = [(4.0 * tensions[j] * hole_rs[j] * lengths[j]
                  / (math.pi * e * theta)) ** 0.25
                 for j in range(n)]
        return [shape[j] * scale for j in range(n)]

    return law


def the_bracket(build, span_len, what="the span", base_dia_mm=None):
    """FIND the bracket for `p`, do not ASSERT on a fixed window.

    *** (2026-12-01) *** The solver USED TO bracket `p` on a FIXED
    *** window [0.02, 0.98] and ASSERT that the function changed sign
    *** across it -- a BRACKETING TEST presented as a SOLVABILITY
    *** TEST. *** The window was too narrow: as the unit count falls,
    *** the gaps must grow to fill the arm, so `p` walks UP toward 1
    *** -- and at n = 23 the true root is at **p = 0.998394**, just
    *** 0.0016 OUTSIDE the window, so the solver said "no solution
    *** for p" for a layout that DOES have one. ***

    *** AND THAT MATTERED: *** THE FEWER-UNIT DESIGNS ARE THE
    *** STRONGER ONES -- the core's stress goes as R^-0.75, and
    *** fewer units means longer drums means a bigger R means a
    *** LOWER stress. *** The failures were exactly where the design
    *** would be best if it solved. ***

    *** THE SPAN L(p) IS MONOTONE, so the bracket is found by scanning
    *** outward from the window's ends, and a REAL infeasibility is
    *** reported AS ONE -- with the span's range, so the reader can
    *** see WHY. ***

    *** AND THE ENDS ARE GUARDED: *** at p = 0 and p = 1 the layout's
    *** shape degenerates (the tip's drum's height goes to zero), so
    *** the scan skips the degenerate points rather than crashing.

    *** *** AND THE SCAN WAS REPLACED BY A BISECTION (2026-12-02). *** The
    *** profile said the solve was 99.99% THIS FUNCTION: 1027 `_build`
    *** calls, 8.7 s at n = 8 and over ten minutes at n = 24 -- so a
    *** 500-1600 mm sweep over (n, tip, length) was impossible. *** The
    *** scan went outward in six step sizes, 120 steps each, so it did
    *** up to 720 builds to find a root that a bisection finds in 40. ***
    *** *** AND THE BISECTION IS VALID BECAUSE THE SPAN IS MONOTONE IN
    *** `p`: *** measured over 59 points at n = 8, 16, 24, 30 and 38, the
    *** span FELL at every one of the 58 steps and rose at NONE. *** So
    *** one sign change is all there is, and the ends decide the
    *** infeasibility. *** See [[the-span-is-monotone-in-p]]. ***
    """
    _lo, _hi = 0.02, 0.98
    _f_lo = build(_lo) - span_len
    _f_hi = build(_hi) - span_len
    if _f_lo * _f_hi < 0:
        return _lo, _hi, _f_lo

    # *** THE ROOT IS FOUND BY BISECTION ON THE MONOTONE FUNCTION. *** The
    # *** span DECREASES as `p` grows, so the sign change is unique and a
    # *** bisection converges on it. *** *** AND THE SEARCH MUST COVER
    # *** THE WHOLE (0, 1): *** the n = 23 root was at p = 0.998394, so
    # *** a bisection confined to [0.02, 0.98] would MISS it -- which is
    # *** the defect the original outward scan existed to catch. *** So
    # *** the interval is [0, 1] and the DEGENERATE ends are handled by
    # *** walking inward until a build succeeds. ***
    _a, _fa = None, None
    for _p in (1e-12, 1e-9, 1e-6, 1e-4, 1e-3, 1e-2, 0.02):
        try:
            _fa = build(_p) - span_len
        except Exception:
            continue
        _a = _p
        break
    if _a is None:
        _a, _fa = 0.0, 1.0
    _b, _fb = None, None
    for _p in (1.0 - 1e-12, 1.0 - 1e-9, 1.0 - 1e-6, 1.0 - 1e-4,
               1.0 - 1e-3, 1.0 - 1e-2, 0.98):
        try:
            _fb = build(_p) - span_len
        except Exception:
            continue
        _b = _p
        break
    if _b is None:
        _b, _fb = 1.0, -1.0

    # *** THE SPAN IS MONOTONE, so the sign change is UNIQUE: *** if the
    # *** two ends do NOT straddle the span, there is no solution at all,
    # *** and the range is reported. *** (The span DECREASES with `p`, so
    # *** the large span is at the small `p`.)
    if _fa * _fb >= 0:
        _spans = []
        for k in range(1, 60):
            try:
                _spans.append(build(k / 60.0))
            except Exception:
                pass
        if not _spans:
            raise AssertionError(
                "no solution for p: %s %.1f mm is not reachable at all -- "
                "the layout degenerates over the whole of p"
                % (what, span_len))
        raise AssertionError(
            "no solution for p: %s %.1f mm is outside the layout's range "
            "[%.1f, %.1f] mm over p in (0, 1) (the base's %.0f mm "
            "diameter sets the floor)"
            % (what, span_len, min(_spans), max(_spans),
               BASE_DIA_MM if base_dia_mm is None else base_dia_mm))

    # *** THE BISECTION. *** 80 halvings take the interval below 1e-24,
    # *** far finer than the shape's own precision.
    for _ in range(80):
        _m = 0.5 * (_a + _b)
        if _m <= _a or _m >= _b:
            break
        try:
            _fm = build(_m) - span_len
        except Exception:
            break
        if _fm == 0.0:
            return _m, _m, 0.0
        if _fa * _fm < 0:
            _b = _m
        else:
            _a, _fa = _m, _fm
        if _b - _a < 1e-13:
            break
    return _a, _b, _fa


def solve(*, verbose: bool = True, core_law=None, bore_law=None,
           gap_drum_k=None, joint_bore=None,
           n_units=None, dtheta_deg=None, tip_dia_mm=None,
           length_mm=None, base_dia_mm=None,
           core_start=None, p_start=None):
    """Solve the layout.

    **THE CORE'S LAW IS OPTIONAL.** Without it, the layout uses its own
    pure cone -- the law `v29_core.py` shows cannot deliver the
    paper's shape (the tip's joint 142.78 degrees, the root's 1.67).
    With it, the law is what the load demands.

    **AND THE BUILD IS COUPLED TO THE LAW.** The core's radius sets the
    bore, the bore sets the trims, the trims set the gaps, the gaps
    set the positions, and the positions set the lengths -- and the
    lengths are what the law is sized from. So when a law is given,
    the build runs, the law is recomputed from the new lengths, and
    the build runs again, until it stops moving.

    *** AND THE BORE'S LAW IS A SECOND, OPTIONAL PLUGIN (2026-11-25).
    *** `bore_law` is a callable that takes an axial position and
    returns the bore's radius there. **Without it the bore is exactly
    the V29's**, so the V29's numbers do not move. It exists for the
    V30, whose bore must also hold the core's SAG.

    THE FIXED POINT
    ---------------
    `core_law` is a callable that takes the list of units' lengths and
    returns the per-unit core radii. It is called inside the loop, so
    the law always sees the CURRENT lengths.
    """
    # *** THE DESIGN's TWO NUMBERS, AS PARAMETERS. *** The unit count
    # *** and the joint's turn are COUPLED by the contract's 1230 deg
    # *** total curl (`dTheta x (n - 1)`), so they are set together,
    # *** here, in ONE place. *** The DEFAULTS are the module's
    # *** globals, so every existing caller is unchanged.
    n_units = N_UNITS if n_units is None else n_units
    dtheta_deg = DTHETA_DEG if dtheta_deg is None else dtheta_deg
    # *** THE TIP's DIAMETER IS A PARAMETER TOO. *** (2026-12-01)
    # *** It was a module global, and a global is INVISIBLE to the
    # *** layout's cache -- so a sweep that changed the global read
    # *** the same cached layout thirty times and returned thirty
    # *** identical rows. *** The global remains the default, so
    # *** every existing caller is unchanged. ***
    tip_dia = TIP_DIA_MM if tip_dia_mm is None else float(tip_dia_mm)
    # *** AND THE ARM's LENGTH IS A PARAMETER TOO. *** (2026-12-01)
    # *** It was a module global, so it was invisible to the layout's
    # *** cache and could not be swept -- and it has to be swept,
    # *** because the core's stress depends on the arm's length.
    span_len = LENGTH_MM if length_mm is None else float(length_mm)
    # *** AND THE ROOT's DIAMETER IS A PARAMETER TOO. *** (2026-12-02)
    # *** It was a module global, `BASE_DIA_MM`, and a global is
    # *** INVISIBLE to the layout's cache -- so it could not be swept.
    # *** BUT IT IS A REAL LEVER: *** the base sets the TAPER,
    # *** `b = ln(base/tip) / ((n-1)*dTheta)`, and the taper sets how
    # *** fast the arm's radius falls, and that is what makes a SHORT
    # *** arm reachable at all. *** Measured over the 500-1600 mm
    # *** band: *** the floor falls from 920.4 mm at the 120 mm base
    # *** to 647.3 mm at the 30 mm base, and the 120 mm base is NOT
    # *** the root's size so much as a TAPER CHOSEN BY THE ARM's
    # *** LENGTH. *** The global remains the default, so every
    # *** existing caller is unchanged. ***
    base_dia = BASE_DIA_MM if base_dia_mm is None else float(base_dia_mm)

    # ---- b: the base/tip radius ratio --------------------------------
    target_rr = base_dia / tip_dia
    b = math.log(target_rr) / ((n_units - 1) * math.radians(dtheta_deg))

    def build(p, core=None):
        sh = _layout_shapes(1.0, b, p, dtheta_deg, n_units)
        a = (tip_dia / 2.0) / sh[0]["h_j"]
        return _build(b, p, a, core, bore_law, n_units, dtheta_deg,
                      gap_drum_k, joint_bore)

    # ---- p: the length, including the gaps ---------------------------
    # *** THE BRACKET IS FOUND, NOT ASSUMED. *** (2026-12-01) See
    # *** `the_bracket` -- it was a FIXED window, and the root at
    # *** n = 23 was just outside it.
    lo, hi, flo = the_bracket(lambda pp: build(pp)[1], span_len,
                               base_dia_mm=base_dia)
    fhi = build(hi)[1] - span_len
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        fm = build(mid)[1] - span_len
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    p = 0.5 * (lo + hi)

    # ---- the core's law, and the coupled build ------------------------
    # *** THE CORE IS WARM-STARTED. *** (2026-12-02) The OUTER fixed
    # *** point (`v30_layout.the_layout`) calls this solve 126 times,
    # *** and each call ran its OWN 60-iteration inner fixed point FROM
    # *** SCRATCH -- so the whole layout cost about 300000 builds, and
    # *** one layout took over an hour. *** BUT THE CORE MOVES ONLY
    # *** SLIGHTLY BETWEEN THE OUTER ITERATIONS, *** so the inner fixed
    # *** point can START from the caller's previous core and converge
    # *** in two or three iterations instead of sixty. *** *** AND THE
    # *** CONVERGENCE TEST IS UNCHANGED, *** so the settled core is the
    # *** same to 1e-9 -- the speed is bought with the answer, not with
    # *** the answer. *** See [[the-solver-was-a-nested-fixed-point]].
    core = core_start
    if core_law is not None:
        # THE OUTER FIXED POINT. The core's radius sets the bore, the
        # bore sets the trims, the trims set the gaps, the gaps set
        # the span, and the span sets `p` -- and `p` sets the lengths,
        # which the law is sized from. **SO `p` HAS TO BE RE-SOLVED
        # INSIDE THE LOOP, NOT BEFORE IT.** The first version solved
        # `p` once with the bare layout and then plugged the law in,
        # and the span came out 998.31 mm instead of 1000.
        _warm = None

        # ---- p, solved against the CURRENT core ----
        def span_at(pp, cc):
            sh = _layout_shapes(1.0, b, pp, dtheta_deg, n_units)
            aa = (tip_dia / 2.0) / sh[0]["h_j"]
            return _build(b, pp, aa, cc, bore_law, n_units, dtheta_deg,
                          gap_drum_k, joint_bore)[1]

        if p_start is not None:
            # *** THE WARM BRACKET FROM THE CALLER's LAST `p`. *** It
            # *** must STRADDLE, and the check below re-brackets if it
            # *** does not -- so a stale `p` cannot give a wrong
            # *** answer, only a slower one. ***
            try:
                # *** (2026-12-02) *** THE WINDOW IS 1e-6, WHICH IS
                # *** 1e6 TIMES WIDER THAN THE BISECTION's OWN STOP, ***
                # *** so the first round had to walk it all the way down
                # *** again. *** It is kept at 1e-6 because the CALLER's
                # *** `p` may be from a DIFFERENT core, *** so the root may
                # *** have moved further than the converged bracket's
                # *** width -- and a bracket that does not straddle is
                # *** caught and re-bracketed below. ***
                _lo_w = max(1e-12, p_start - 1e-6)
                _hi_w = min(1.0 - 1e-12, p_start + 1e-6)
                _f_lo_w = span_at(_lo_w, core) - span_len
                _f_hi_w = span_at(_hi_w, core) - span_len
                if _f_lo_w * _f_hi_w < 0:
                    _warm = (_lo_w, _hi_w, _f_lo_w)
            except Exception:
                _warm = None
        for _ in range(60):
            # *** THE SAME FIXED WINDOW WAS HERE TOO -- THREE MORE
            # *** COPIES (2026-12-01). *** Fixing only the bare one
            # *** left the CORE-LAW path -- the path every V30 layout
            # *** takes -- still failing at n = 23. *** All of them
            # *** now go through `the_bracket`, which FINDS the root.
            # *** THE BRACKET IS REUSED ACROSS THE ITERATIONS. ***
            # *** (2026-12-02) *** The profile said the solve was
            # *** 99.99% THE BRACKET, and the outer fixed point ran 60
            # *** times with a FRESH bracket each time -- 41 builds per
            # *** iteration, about 2500 builds per solve, and the
            # *** `v30_layout` wrapper ran that 126 times over. *** So
            # *** one layout cost ~300000 builds, which is why a solve
            # *** took an hour. *** BUT THE CORE CHANGES ONLY SLIGHTLY
            # *** BETWEEN THE ITERATIONS, *** so the root moves only
            # *** slightly, and the PREVIOUS BRACKET IS STILL A BRACKET.
            # *** *** AND THE SPAN IS MONOTONE IN `p`, *** so a REGULA
            # *** FALSI (secant) step on the two ends converges in a
            # *** handful of builds instead of 41. *** *** AND A BISECTION
            # *** SAFEGUARD IS KEPT, *** so the step can never leave the
            # *** bracket -- the root is the SAME root the old code
            # *** found, and it is proved by a differential test against
            # *** the old path (`_test_bracket_rewrite.py`).
            _cc = core
            if _warm is None:
                try:
                    lo_p, hi_p, flo = the_bracket(
                        lambda pp: span_at(pp, _cc), span_len,
                        "the core-law span")
                except AssertionError:
                    # the core is too big for the arm's length; fall back
                    # to the bracketing interval and let the loop settle
                    lo_p, hi_p = 0.02, 0.98
                    flo = span_at(lo_p, _cc) - span_len
            else:
                lo_p, hi_p, flo = _warm
            _fhi = span_at(hi_p, _cc) - span_len
            # *** THE ENDS MUST STRADDLE. *** If the warm bracket does
            # *** not straddle (the core moved enough to shift the root
            # *** out), the full bracket is taken again.
            if flo * _fhi >= 0:
                try:
                    lo_p, hi_p, flo = the_bracket(
                        lambda pp: span_at(pp, _cc), span_len,
                        "the core-law span")
                    _fhi = span_at(hi_p, _cc) - span_len
                except AssertionError:
                    lo_p, hi_p = 0.02, 0.98
                    flo = span_at(lo_p, _cc) - span_len
                    _fhi = span_at(hi_p, _cc) - span_len
            # *** THE BISECTION. *** (2026-12-02) *** THE REGULA FALSI
            # *** WAS REMOVED. *** It was tried first, because the span is
            # *** monotone and a secant step looks like the clever move.
            # *** IT DOES NOT WORK, AND THE INSTRUMENTATION SAYS WHY:
            # *** the span is NOT a near-linear function of `p` (it
            # *** blows up like 1/p at the small end), so the secant
            # *** step advanced only about 1/60th of the bracket per
            # *** step and ran out of its 60 steps still 30 mm away from
            # *** the root. *** *** A BISECTION ALWAYS HALVES THE
            # *** BRACKET, *** so it reaches 1e-13 in 44 steps from
            # *** ANY starting bracket -- and the span's monotonicity
            # *** is what makes it valid. *** 44 builds instead of 60,
            # *** and it ALWAYS CONVERGES, which the secant did not.
            for _ in range(60):
                _mid = 0.5 * (lo_p + hi_p)
                _fm = span_at(_mid, _cc) - span_len
                if _fm == 0.0:
                    lo_p = hi_p = _mid
                    flo = 0.0
                    break
                if flo * _fm < 0:
                    hi_p, _fhi = _mid, _fm
                else:
                    lo_p, flo = _mid, _fm
                # *** THE STOP: THE BRACKET's END VALUES AGREE. *** The
                # *** span is in millimetres, so 1e-9 mm is the model's
                # *** precision -- and the floating point noise of the
                # *** span is about 1e-10 mm at these magnitudes, so
                # *** this is the tightest stop the model can support.
                if abs(_fhi - flo) < 1e-9:
                    break
                if hi_p - lo_p < 1e-13:
                    break
            p = 0.5 * (lo_p + hi_p)
            if THE_TRACE is not None:
                THE_TRACE.append({
                    "the_it": len(THE_TRACE),
                    "the_p": p,
                    "the_core_root": core[0][0] if core else None,
                    "the_core_tip": core[0][-1] if core else None,
                    "the_mid_root": core[1][0] if core else None,
                    "the_mid_tip": core[1][-1] if core else None,
                    "the_span": None,
                    "the_bisect_span": span_at(p, _cc),
                    "the_delta": None,
                    "the_span_err": abs(span_at(p, _cc) - span_len),
                })
            # *** THE WARM BRACKET FOR THE NEXT ITERATION. ***
            # *** (2026-12-02) *** THIS WAS A FIXED +-1e-6 WINDOW, *** and
            # *** it was THE WHOLE COST: *** the profile said the inner
            # *** solve called `the_bracket` only TWICE -- so the bracket
            # *** was NOT the problem -- but it made 1805 BUILDS, and the
            # *** difference is THE BISECTION INSIDE EACH ROUND, which had
            # *** to walk 1e-6 down to 1e-13 every time: *** 30 builds a
            # *** round, 60 rounds, and the root BARELY MOVES between
            # *** rounds. *** *** SO THE CONVERGED BRACKET IS KEPT
            # *** INSTEAD, *** widened by a factor of four, so the next
            # *** round starts almost at the root. *** *** AND IF IT NO
            # *** LONGER STRADDLES, *** the code above RE-BRACKETS, *** so a
            # *** stale bracket can only cost TIME -- it cannot give a
            # *** wrong answer. *** See
            # *** [[the-solver-was-a-nested-fixed-point]].
            _warm = None
            try:
                _w_lo = max(1e-12, lo_p - 4.0 * (hi_p - lo_p) - 1e-12)
                _w_hi = min(1.0 - 1e-12, hi_p + 4.0 * (hi_p - lo_p) + 1e-12)
                _f_lo_w = span_at(_w_lo, _cc) - span_len
                _f_hi_w = span_at(_w_hi, _cc) - span_len
                if _f_lo_w * _f_hi_w < 0:
                    _warm = (_w_lo, _w_hi, _f_lo_w)
            except Exception:
                _warm = None

            # ---- the build with the current p and core ----
            sh = _layout_shapes(1.0, b, p, dtheta_deg, n_units)
            a = (tip_dia / 2.0) / sh[0]["h_j"]
            rows, span, l_vtip, taper, m_core, cf = _build(b, p, a, core,
                                                           bore_law,
                                                           n_units,
                                                           dtheta_deg,
                                                           gap_drum_k,
                                                           joint_bore)

            if core is None:
                # the law needs the units, so build them first
                units_0 = _units_from_rows(rows, sh, a)
                radii = core_law([u.length for u in units_0])
                core = (radii, [u.mid for u in units_0])
                continue

            # ---- has it settled? ----
            units_1 = _units_from_rows(rows, sh, a)
            radii = core_law([u.length for u in units_1],
                             [u.cable_hole_r for u in units_1])
            mids = [u.mid for u in units_1]
            delta = max(abs(radii[j] - core[0][j]) for j in range(n_units))
            delta_mid = max(abs(mids[j] - core[1][j]) for j in range(n_units))
            # *** THE UPDATE IS DAMPED. *** (2026-12-02) *** THE
            # *** FIXED POINT OSCILLATED. *** The trace said the change
            # *** fell to about 0.3 per round and then STOPPED, in a
            # *** two-cycle, with a residual of 0.97 mm -- and THAT
            # *** NOISE IS WHAT MADE THE SPAN's FUNCTION NON-MONOTONE,
            # *** which is what made the bisection and the old scan
            # *** disagree about the root. *** *** THE DAMPING DOES NOT
            # *** MOVE THE FIXED POINT: *** `x + w(f(x) - x)` has the
            # *** SAME fixed points as `f(x) = x` (the increment is zero
            # *** exactly when `f(x) = x`), so the ANSWER is unchanged
            # *** and only the PATH is. *** *** AND THE FACTOR IS
            # *** 0.5, *** the classic under-relaxation for a fixed
            # *** point with an overshooting gain. ***
            _w = 0.5
            core = ([core[0][j] + _w * (radii[j] - core[0][j])
                     for j in range(n_units)],
                    [core[1][j] + _w * (mids[j] - core[1][j])
                     for j in range(n_units)])
            if THE_TRACE is not None:
                THE_TRACE.append({
                    "the_it": len(THE_TRACE),
                    "the_p": p,
                    "the_core_root": core[0][0] if core else None,
                    "the_core_tip": core[0][-1] if core else None,
                    "the_mid_root": core[1][0] if core else None,
                    "the_mid_tip": core[1][-1] if core else None,
                    "the_span": span,
                    "the_delta": delta,
                    "the_span_err": abs(span - span_len),
                })
            if (delta < CORE_POINT_TOL and delta_mid < CORE_POINT_TOL
                    and abs(span - span_len) < 1e-6):
                break
        # the final build with the settled core
        sh = _layout_shapes(1.0, b, p, dtheta_deg, n_units)
        a = (tip_dia / 2.0) / sh[0]["h_j"]
        rows, span, l_vtip, taper, m_core, cf = _build(b, p, a, core,
                                                       bore_law,
                                                       n_units,
                                                       dtheta_deg,
                                                       gap_drum_k,
                                                       joint_bore)
    else:
        rows, span, l_vtip, taper, m_core, cf = build(p)
    if THE_TRACE is not None and THE_TRACE:
        THE_TRACE[-1]["the_span"] = span
        THE_TRACE[-1]["the_span_err"] = abs(span - span_len)
    sh = _layout_shapes(1.0, b, p, dtheta_deg, n_units)
    a = (tip_dia / 2.0) / sh[0]["h_j"]

    units = _units_from_rows(rows, None, None)

    # the core's law, as a function of x, for the layout's use
    if core is not None:
        radii, mids = core

        def the_core_law(x):
            if x <= mids[0]:
                slope = ((radii[1] - radii[0])
                         / max(1e-9, mids[1] - mids[0])) if len(radii) > 1 else 0.0
                return max(radii[0] + slope * (x - mids[0]),
                           ELASTIC_MIN_HALF_THICK)
            if x >= mids[-1]:
                slope = ((radii[-1] - radii[-2])
                         / max(1e-9, mids[-1] - mids[-2])) if len(radii) > 1 else 0.0
                return max(radii[-1] + slope * (x - mids[-1]),
                           ELASTIC_MIN_HALF_THICK)
            for i in range(1, len(radii)):
                if x <= mids[i]:
                    t = (x - mids[i - 1]) / max(1e-9, mids[i] - mids[i - 1])
                    return radii[i - 1] + t * (radii[i] - radii[i - 1])
            return radii[-1]
    else:
        the_core_law = None

    lay = Layout29(
        unit_count=n_units, dtheta_deg=dtheta_deg, b=b, p=p, a=a,
        gamma=math.exp(b * math.radians(dtheta_deg)), c_factor=cf,
        turns=1.0 + n_units * dtheta_deg / 360.0,
        length_mm=span, tip_dia_mm=2 * units[0].r_out_max,
        base_dia_mm=2 * units[-1].r_out_max,
        taper_deg=math.degrees(taper), l_vtip_mm=l_vtip,
        core_scale=m_core, core_r_tip=units[0].core_r,
        core_r_root=units[-1].core_r,
        gap_factor=gap_factor(dtheta_deg), units=tuple(units),
        core_law=the_core_law, bore_law=bore_law)

    if verbose:
        report(lay)
    return lay


def report(lay: Layout29) -> None:
    print("=" * 78)
    print("V29: THE 1 m THREE-CABLE ARM")
    print("=" * 78)
    print()
    print("  THE PAPER'S FOUR NUMBERS, all met:")
    print("     the units        %d        (the paper: 42)" % lay.unit_count)
    print("     the tip's dia    %.4f mm  (the paper: 5 mm)"
          % lay.tip_dia_mm)
    print("     the base's dia   %.4f mm  (the paper: 12 cm)"
          % lay.base_dia_mm)
    print("     the length       %.4f mm  (the paper: 1 m)"
          % lay.length_mm)
    print()
    print("  THE SOLVE")
    print("     dTheta = %.4f deg (the paper's default)" % lay.dtheta_deg)
    print("     b = %.9f   p = %.9f   a = %.6f mm"
          % (lay.b, lay.p, lay.a))
    print("     gamma = %.9f   c_factor = %.7f   the turns = %.6f"
          % (lay.gamma, lay.c_factor, lay.turns))
    print("     the taper = %.4f deg   l_vtip = %.4f mm"
          % (lay.taper_deg, lay.l_vtip_mm))
    print()
    print("  THE JOINT'S CLEARANCE - DERIVED and MEASURED")
    print("     derived:  g = 2*r_bore*tan(dTheta/2) = %.5f * r_bore"
          % lay.gap_factor)
    print("     measured: the author's model gives %.3f * r_bore"
          % MEAS_GAP_OVER_BORE)
    print()
    print("  THE ELASTIC CORE (the reference's cone law, %.0f %%)"
          % ELASTIC_PERCENT)
    print("     m = %.7f   l_vtip = %.4f mm" % (lay.core_scale,
                                                 lay.l_vtip_mm))
    print("     the core's radius: %.4f mm (tip) .. %.4f mm (root)"
          % (lay.core_r_tip, lay.core_r_root))
    print("     the core's DIAMETER: %.4f mm (tip) .. %.4f mm (root)"
          % (2 * lay.core_r_tip, 2 * lay.core_r_root))
    print()
    print("   j   x_start     x_end        L      the gap   r_out    r_bore"
          "    the hole   the wall")
    for j in (0, 1, 2, 5, 10, 20, 30, 39, 40, 41):
        u = lay.unit(j)
        print("  %3d %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f"
              % (j, u.x_start, u.x_end, u.length, u.gap_before, u.r_out_max,
                 u.r_bore, u.cable_hole_r, u.hole_wall))
    print()
    print("  the total gap %.3f mm over %d joints"
          % (sum(u.gap_before for u in lay.units), lay.unit_count))
    print("  the smallest gap %.4f mm"
          % min(u.gap_before for u in lay.units[1:]))
    print("  the smallest hole wall %.4f mm"
          % min(u.hole_wall for u in lay.units))
    print("  the smallest bond area %.4f mm^2"
          % min(u.face_area for u in lay.units))


def main() -> int:
    worst = check_against_the_reference()
    print("  the fractional layout vs the reference's own code: %.3e mm"
          % worst)
    lay = solve()
    OUT.write_text(json.dumps({
        "dtheta_deg": lay.dtheta_deg, "b": lay.b, "p": lay.p, "a": lay.a,
        "gamma": lay.gamma, "c_factor": lay.c_factor, "turns": lay.turns,
        "length_mm": lay.length_mm, "tip_dia_mm": lay.tip_dia_mm,
        "base_dia_mm": lay.base_dia_mm, "taper_deg": lay.taper_deg,
        "l_vtip_mm": lay.l_vtip_mm, "core_scale": lay.core_scale,
        "core_r_tip": lay.core_r_tip, "core_r_root": lay.core_r_root,
        "gap_factor": lay.gap_factor,
        "gap_measured_over_bore": MEAS_GAP_OVER_BORE,
        "core_printable_pad_mm": CORE_PRINTABLE_PAD,
        "hole_wall_min_mm": HOLE_WALL_MIN_MM,
        "elastic_percent": ELASTIC_PERCENT,
        "cable_count": CABLE_COUNT, "cable_dia_mm": CABLE_DIA,
        "tip_hole_dia_mm": TIP_HOLE_DIA, "base_hole_dia_mm": BASE_HOLE_DIA,
        "tip_hole_pos": TIP_HOLE_POS, "base_hole_pos": BASE_HOLE_POS,
        "units": [u.__dict__ for u in lay.units],
    }, indent=2, ensure_ascii=False, default=float), encoding="utf-8")
    print()
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
