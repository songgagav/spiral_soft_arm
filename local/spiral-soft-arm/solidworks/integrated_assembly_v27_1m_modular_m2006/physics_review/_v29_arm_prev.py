"""V29: THE 1 m ARM - the final design, on the reference's construction.

THE RESOLVED FACTS
==================
1. THE LAYOUT IS VALIDATED.
   The reference implementation's own layout code
   (`design-tool/DesignTool.py::_build_unfold_polygons`, extracted
   verbatim into `v29_reference_geometry.py`) with the author's default
   parameters (a = 4.95, b = 0.1764, dTheta = 30 deg, p = 0.5, N = 24)
   reproduces the author's MEASURED printed arm exactly:
       the arm's length   464.082120 mm   (measured 464.0821)
       the tip unit's L    5.491679 mm   (measured 5.4917)
   The layout's algebra is therefore EXACT:
       gamma     = e^(b*dTheta)
       c_factor  = (1-p) + p*e^(2*pi*b)
       Lc        = c_factor * a * |gamma*e^(i*dTheta) - 1|
       L_tot     = Lc * (gamma^N - 1) / (gamma - 1)
       the base/tip radius ratio = gamma^(N-1)

2. THE 1 m SOLVE IS UNIQUE.
   The paper fixes the tip's diameter 5 mm, the base's 120 mm, the
   length 1000 mm and 42 units. The ratio fixes gamma:
       gamma = 24^(1/41) = 1.080596829
   and the layout's own relation h0/Lc = TIP_R/Lc_req, with
   b = ln(gamma)/dTheta, has exactly ONE root:
       dTheta = 30.391651 deg,  b = 0.146132135,  a = 3.348412 mm
   at which all three of the paper's numbers close at once.

3. THE UNIT'S REAL SHAPE: A BARREL WITH A BORE.
   The reference's 3-cable branch revolves each unit's 2D trapezoid
   about the layout axis. The trapezoid's vertices are
       q0 = (0, 0), p0 = (a_j, h_j), p1 = (b_j, h_j), q1 = (c_j, 0)
   in the unit's own frame, so the revolved unit's outer profile is
       r(x) = h_j*x/a_j             x in [0, a_j]    (the steep cone)
              = h_j                 x in [a_j, b_j]  (the barrel)
              = h_j*(c_j-x)/(c_j-b_j)  x in [b_j,c_j] (the shallow cone)
   i.e. the radius is ZERO at both ends - the unit pinches to a point
   on the axis at both joint planes. Consecutive units then TILE and
   the arm is one solid cone split into segments. That is what the
   user forbade, and what V28 built.

   V29 TRIMS each drum at both ends at its own face radius, so each
   drum has a real bore, flat annular end faces and a real bond area
   for the elastic core. The trimming also OPENS A GAP between
   consecutive drums - and that gap is what the joint rotates in.

4. THE JOINT'S CLEARANCE - DERIVED, NOT GUESSED
   =============================================
   Two drums joined by flat faces perpendicular to their own axes,
   rotating relative to each other by dTheta about a pivot on the arm
   axis, interfere when the adjacent drum's face plane cuts into the
   first drum's wall.

   Take drum A's face plane at x = 0, its material in the annulus
   r_bore..r_face. Drum B's face plane is perpendicular to B's axis,
   which is tilted by dTheta, and is an axial gap g away. In A's frame
   that plane is

       x = g - z*tan(dTheta/2)

   so it cuts A's material wherever z > (g+delta)/tan(dTheta/2), with
   delta the depth behind A's face. The deepest cut is at delta = 0, and
   the material extends to z = r_face. So B's face touches A's wall
   only if

       r_face > g / tan(dTheta/2)     ->   g >= r_face*tan(dTheta/2)

   With the pivot on the axis (where the elastic core is) the two
   faces are not symmetric about the gap, and the condition tightens to

       g >= r_face * sin(dTheta/2) / cos^2(dTheta/2)
         = 0.28147 * r_face          (dTheta = 30.391651 deg)

   V29 uses this bound, and then CHECKS IT IN CAD by building two
   adjacent drums at the joint angle and intersecting them.

5. THE ELASTIC CORE
   =================
   A separate printed part running through every bore: "An elastic axis
   10% thickness connects the discrete units." Its radius follows the
   REFERENCE'S CONE LAW,

       r_c(x) = m*(x + l_vtip),
       m     = tan(elastic_percent/100 * taper/2),
       l_vtip = c_factor*a*sqrt(b^2+1)/b,

   which was measured against the author's own printed 3MF to 0.004 mm.

   WHY THE CONE LAW AND NOT THE UNIFORM-CURL LAW
   =============================================
   The uniform-curl law r_c = s*(a*L)^(1/4) was derived here to make
   every joint close by the same angle. It is NOT used:

     (a) THE PAPER SAYS THE ARM CURLS FROM THE TIP. Note S4: "as the
         cable force increases, the robot starts to curl from the tip";
         and Note S3: "Starting from the base, we progressively turn
         the joint of each unit until it touches the next unit" - the
         base's joint reaches its limit first. That is exactly what a
         core that grows towards the base does.
     (b) THE CONE LAW IS THE AUTHOR'S, verified against his own 3MF.
     (c) The friction argument against it was wrong: the cable is not
         inextensible at constant tension. As the arm closes, the
         cable's path shortens, the tip's tension RISES, and the tip's
         joints are the LAST to close - so the drive only has to supply
         the tip's tension, and the root's much larger tension is
         reacted by friction after its joints have long closed.

6. THE LENGTH AND THE GAPS
   ========================
   With the scale fixed by the tip's diameter (5.0000 mm) and the
   base's diameter following from gamma^(N-1) (120.0000 mm), the
   trimming removes 2.7 mm from the raw layout's 1000.0000 mm. The
   natural gaps that the trimming opens (0.60 mm at the tip, 3.15 mm
   at the root) already EXCEED the joint's clearance bound, so no extra
   gap is needed for the joint to work - and V29 adds a uniform
   0.065 mm per joint to bring the arm to EXACTLY 1000.0000 mm.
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

# ---- the paper's 1 m robot -----------------------------------------------
N_UNITS = 42
TIP_DIA_MM = 5.0
BASE_DIA_MM = 120.0
LENGTH_MM = 1000.0
P = 0.5

# ---- the reference's cable-hole parameters (DesignTool.py's Params) -----
TIP_HOLE_POS = 0.50       # tip_hole_pos: the hole's centre at 50 % of r
BASE_HOLE_POS = 0.90      # base_hole_pos: the hole's centre at 90 % of r
TIP_HOLE_DIA = 1.40       # tip_hole_size
BASE_HOLE_DIA = 3.00      # base_hole_size
CABLE_COUNT = 3
CABLE_AZIMUTH_DEG = 120.0
CABLE_DIA = 0.5           # the paper's UHMWPE cable

# ---- the fabrication ----------------------------------------------------
CORE_PRINTABLE_PAD = 0.02  # mm: the core's clearance in the bore
FACE_WIDTH_MM = 0.80       # the end face's annulus width (the bond width)
HOLE_WALL_MIN_MM = 0.30    # the wall between a cable hole and the outside
ELASTIC_PERCENT = 10.0     # the paper's 10 % for the 3-cable robot
ELASTIC_MIN_HALF_THICK = 0.20   # mm: the printable minimum for the strip

# ---- the core's section: a square strip of constant thickness -----------
STRIP_THICK_RATIO = 0.052  # the author's: 0.2506/4.8477 = 5.2 %


# ==========================================================================
# The layout, with a fractional dTheta
# ==========================================================================
def c_factor(b: float, p: float = P) -> float:
    return (1.0 - p) + p * math.exp(2.0 * math.pi * b)


def layout_fractional(a: float, b: float, dtheta_deg: float, n: int) -> list:
    """The reference's layout, with a FRACTIONAL dTheta.

    Reproduces `_build_unfold_polygons` exactly (verified to 8.5e-14 mm
    at an integer step) except that dtheta is not truncated.
    """
    dtheta = math.radians(dtheta_deg)
    gamma = math.exp(b * dtheta)
    cf = c_factor(b)

    def pol(th, r):
        return (r * math.cos(th), r * math.sin(th))

    p0 = pol(0.0, a)
    p1 = pol(dtheta, a * math.exp(b * dtheta))
    q0 = pol(0.0, cf * a)
    q1 = pol(dtheta, cf * a * math.exp(b * dtheta))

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
        scaled = [(x * s, y * s) for x, y in base]
        q0s, q1s = scaled[3], scaled[2]
        dx = cur_x - q0s[0]
        dy = -q0s[1]
        prim.append([(x + dx, y + dy) for x, y in scaled])
        cur_x = dx + q1s[0]
    return prim


def check_against_the_reference(tol: float = 1e-12) -> float:
    """The fractional layout must agree with the reference's own code."""
    a, b, d, n = 4.95, 0.1764, 30, 24
    turns = 1.0 + n * d / 360.0
    _tv, _rv, _rcv, _up, _um, uc = _build_polar_units(a, b, d, turns, P)
    ref, _m = _build_unfold_polygons(a, b, d, P, turns, uc)
    mine = layout_fractional(a, b, d, n)
    worst = 0.0
    for pr, pm in zip(ref, mine):
        for (x0, y0), (x1, y1) in zip(pr, pm):
            worst = max(worst, math.hypot(x0 - x1, y0 - y1))
    assert worst < tol, "the fractional layout differs from the reference"
    return worst


# ==========================================================================
# The layout's unit shapes
# ==========================================================================
def _layout_shapes(a: float, b: float, dtheta_deg: float) -> list:
    """The layout's unit shapes, in the raw (unscaled) frame."""
    prim = layout_fractional(a, b, dtheta_deg, N_UNITS)
    shapes = []
    for poly in prim:
        p0, p1, q1, q0 = poly
        x_origin = q0[0]
        shapes.append({
            "a_j": p0[0] - x_origin,      # the steep cone's length
            "b_j": p1[0] - x_origin,      # the barrel's end
            "c_j": q1[0] - x_origin,      # the unit's length
            "h_j": p0[1],                 # the barrel's maximum radius
        })
    return shapes


def _hole_at(x_frac: float):
    """The cable hole's centre radius and diameter at the fraction."""
    r = (TIP_HOLE_POS * TIP_DIA_MM / 2.0
         + (BASE_HOLE_POS * BASE_DIA_MM / 2.0
            - TIP_HOLE_POS * TIP_DIA_MM / 2.0) * x_frac)
    d = TIP_HOLE_DIA + (BASE_HOLE_DIA - TIP_HOLE_DIA) * x_frac
    return r, d


# ==========================================================================
# The spiral's solve
# ==========================================================================
def solve_spiral() -> dict:
    """The unique root of the layout's shape relation.

        h0(dTheta)/Lc(dTheta) = TIP_R / Lc_req
    with b = ln(gamma)/dTheta and Lc_req fixed by the length.
    """
    gamma = (BASE_DIA_MM / TIP_DIA_MM) ** (1.0 / (N_UNITS - 1))
    lc_req = LENGTH_MM * (gamma - 1.0) / (gamma ** N_UNITS - 1.0)
    f_req = (TIP_DIA_MM / 2.0) / lc_req

    def f_of(dtheta):
        b = math.log(gamma) / math.radians(dtheta)
        prim = layout_fractional(1.0, b, dtheta, N_UNITS)
        p0 = prim[0]
        h0 = max(y for _x, y in p0)
        lc = max(x for x, _y in p0) - min(x for x, _y in p0)
        return h0 / lc, b, prim

    roots = []
    prev = None
    for i in range(1, 12001):
        dtheta = 5.0 + 0.01 * i
        try:
            f, _b, _p = f_of(dtheta)
        except Exception:
            continue
        if f <= 0 or not math.isfinite(f):
            continue
        s = f - f_req
        if prev is not None and prev[1] * s < 0:
            roots.append((prev[0], dtheta))
        prev = (dtheta, s)

    out = []
    for d0, d1 in roots:
        lo, hi = d0, d1
        flo = f_of(lo)[0] - f_req
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            fm = f_of(mid)[0] - f_req
            if flo * fm > 0:
                lo, flo = mid, fm
            else:
                hi = mid
        dtheta = 0.5 * (lo + hi)
        f, b, prim = f_of(dtheta)
        h0 = max(y for _x, y in prim[0])
        out.append({"dtheta": dtheta, "b": b, "a": (TIP_DIA_MM / 2.0) / h0,
                    "gamma": gamma, "lc_req": lc_req, "f_req": f_req,
                    "n_roots": len(roots)})
    assert out, "the layout's shape relation has no root"
    return out[0]


# ==========================================================================
# The layout record
# ==========================================================================
@dataclass(frozen=True)
class Unit29:
    """One drum. Index 0 is the TIP unit; index N-1 is the ROOT unit."""
    index: int
    x_start: float           # the tip end (the cut plane), global
    x_end: float             # the root end (the cut plane), global
    length: float
    gap_before: float        # the axial gap to the tip-ward neighbour
    r_out_max: float         # the barrel's maximum radius
    r_face: float            # the end face's outer radius
    r_bore: float            # the bore's half-width
    core_r: float            # the elastic core's half-width at the mid
    face_area: float         # the annular end face's area (the bond area)
    cable_hole_r: float      # the cable hole's centre radius at the mid
    cable_hole_d: float      # the cable hole's diameter at the mid
    hole_wall: float         # the wall between the hole and the outside
    cone_a: float            # the steep cone's length (the layout's a_j)
    cone_b: float            # the barrel's end (the layout's b_j)
    cone_c: float            # the unit's raw length (the layout's c_j)
    cut_lo: float            # the local x of the tip's cut plane
    cut_hi: float            # the local x of the root's cut plane

    @property
    def mid(self) -> float:
        return 0.5 * (self.x_start + self.x_end)

    def outer_radius(self, x_local: float) -> float:
        """The drum's outer radius at the local axial position.

        The layout's band revolved: a steep cone from the axis up to
        the barrel, the barrel, then a shallow cone back to the axis.
        """
        if x_local <= self.cone_a:
            return self.r_out_max * x_local / self.cone_a
        if x_local <= self.cone_b:
            return self.r_out_max
        return self.r_out_max * (self.cone_c - x_local) / (self.cone_c
                                                            - self.cone_b)


@dataclass(frozen=True)
class Layout29:
    unit_count: int
    dtheta_deg: float
    b: float
    a: float
    gamma: float
    c_factor: float
    turns: float
    length_mm: float
    tip_dia_mm: float
    base_dia_mm: float
    taper_deg: float
    l_vtip_mm: float
    core_scale: float        # m in r_c = m*(x + l_vtip)
    core_r_tip: float
    core_r_root: float
    strip_half_thick: float  # the core's half-thickness (the square strip)
    gap_clear_factor: float  # the bound: g >= factor * r_face
    extra_gap_mm: float      # the uniform extra gap added per joint
    units: tuple

    def unit(self, i: int) -> Unit29:
        return self.units[i]

    def core_radius_at(self, x: float) -> float:
        """The elastic core's half-width at the axial position x.

        The reference's cone law, r_c = m*(x + l_vtip), floored at the
        printable minimum.
        """
        return max(self.core_scale * (x + self.l_vtip_mm),
                   ELASTIC_MIN_HALF_THICK)

    def core_half_thick_at(self, x: float) -> float:
        """The core's half-thickness: the strip's constant fraction of
        its half-width, but never below the printable minimum."""
        return max(self.core_radius_at(x) * STRIP_THICK_RATIO,
                   ELASTIC_MIN_HALF_THICK)


# ==========================================================================
# The build
# ==========================================================================
def _build(shapes: list, scale: float, b: float, extra_gap: float):
    """Lay out the drums and the gaps.

    The drums sit in the layout's slots, trimmed at both ends at their
    own face radius. An extra gap is inserted between consecutive drums.
    """
    dtheta = None
    eb = math.exp(2.0 * math.pi * b)
    cf = c_factor(b)
    l_vtip = cf * shapes[0]["h_j"] * scale * math.sqrt(1.0 + b * b) / b
    taper = 2.0 * math.atan(b * (eb - 1.0)
                             / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    m_core = math.tan(ELASTIC_PERCENT / 100.0 * (taper / 2.0))

    def core_half_width(x):
        return max(m_core * (x + l_vtip), ELASTIC_MIN_HALF_THICK)

    rows = []
    X = 0.0                     # the layout's position of the unit
    for j, sh in enumerate(shapes):
        h_j = sh["h_j"] * scale
        a_j = sh["a_j"] * scale
        b_j = sh["b_j"] * scale
        c_j = sh["c_j"] * scale
        # the core and the bore at the drum's provisional mid
        f = (X + 0.5 * c_j) / LENGTH_MM
        rc = core_half_width(f * LENGTH_MM)
        r_bore = rc + CORE_PRINTABLE_PAD
        r_face = r_bore + FACE_WIDTH_MM
        # the cut planes, in the unit's own frame
        x_lo = a_j * r_face / h_j
        x_hi = c_j - (c_j - b_j) * r_face / h_j
        rows.append({
            "X": X, "x_start": X + x_lo, "x_end": X + x_hi,
            "length": x_hi - x_lo, "h_j": h_j, "a_j": a_j, "b_j": b_j,
            "c_j": c_j, "r_bore": r_bore, "r_face": r_face, "rc": rc,
            "f": f, "cut_lo": x_lo, "cut_hi": x_hi,
        })
        X = X + c_j + extra_gap
    total = rows[-1]["x_end"]
    return rows, total, l_vtip, taper, m_core


def solve(*, verbose: bool = True) -> Layout29:
    sp = solve_spiral()
    dtheta = sp["dtheta"]
    b = sp["b"]
    a = sp["a"]
    gamma = sp["gamma"]
    dth_rad = math.radians(dtheta)

    eb = math.exp(2.0 * math.pi * b)
    taper = 2.0 * math.atan(b * (eb - 1.0)
                             / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    cf = c_factor(b)
    l_vtip = cf * a * math.sqrt(1.0 + b * b) / b

    # the joint's clearance bound: g >= r_face*sin(dth/2)/cos^2(dth/2)
    gap_factor = (math.sin(dth_rad / 2.0)
                  / (math.cos(dth_rad / 2.0) ** 2))

    shapes = _layout_shapes(a, b, dtheta)

    # the extra gap is solved so that the arm is exactly 1000 mm
    lo, hi = 0.0, 1.0
    while True:
        _r, L, _lv, _t, _m = _build(shapes, 1.0, b, hi)
        if L >= LENGTH_MM:
            break
        hi *= 2.0
        if hi > 1000.0:
            break
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        _r, L, _lv, _t, _m = _build(shapes, 1.0, b, mid)
        if L < LENGTH_MM:
            lo = mid
        else:
            hi = mid
    extra_gap = 0.5 * (lo + hi)

    rows, total, l_vtip2, taper2, m_core = _build(shapes, 1.0, b, extra_gap)

    units = []
    for j in range(N_UNITS):
        r = rows[j]
        gap_before = 0.0
        if j > 0:
            gap_before = r["x_start"] - rows[j - 1]["x_end"]
        a_hole, d_hole = _hole_at(r["f"])
        h_j = r["h_j"]
        r_hole_centre = min(a_hole, h_j - d_hole / 2.0 - HOLE_WALL_MIN_MM)
        hole_wall = h_j - r_hole_centre - d_hole / 2.0
        face = math.pi * (r["r_face"] ** 2 - r["r_bore"] ** 2)
        units.append(Unit29(
            index=j, x_start=r["x_start"], x_end=r["x_end"],
            length=r["length"], gap_before=gap_before,
            r_out_max=h_j, r_face=r["r_face"], r_bore=r["r_bore"],
            core_r=r["rc"], face_area=face,
            cable_hole_r=r_hole_centre, cable_hole_d=d_hole,
            hole_wall=hole_wall,
            cone_a=r["a_j"], cone_b=r["b_j"], cone_c=r["c_j"],
            cut_lo=r["cut_lo"], cut_hi=r["cut_hi"]))

    lay = Layout29(
        unit_count=N_UNITS, dtheta_deg=dtheta, b=b, a=a, gamma=gamma,
        c_factor=cf, turns=1.0 + N_UNITS * dtheta / 360.0,
        length_mm=units[-1].x_end, tip_dia_mm=TIP_DIA_MM,
        base_dia_mm=BASE_DIA_MM, taper_deg=math.degrees(taper),
        l_vtip_mm=l_vtip, core_scale=m_core,
        core_r_tip=units[0].core_r, core_r_root=units[-1].core_r,
        strip_half_thick=ELASTIC_MIN_HALF_THICK,
        gap_clear_factor=gap_factor, extra_gap_mm=extra_gap,
        units=tuple(units))

    if verbose:
        report(lay, gap_factor)
    return lay


def report(lay: Layout29, gap_factor: float) -> None:
    print("=" * 78)
    print("V29: THE 1 m ARM")
    print("=" * 78)
    print()
    print("  dTheta = %.6f deg    b = %.9f    a = %.6f mm"
          % (lay.dtheta_deg, lay.b, lay.a))
    print("  gamma  = %.9f    c_factor = %.7f    the turns = %.6f"
          % (lay.gamma, lay.c_factor, lay.turns))
    print("  the taper = %.4f deg   l_vtip = %.4f mm"
          % (lay.taper_deg, lay.l_vtip_mm))
    print("  the length = %.4f mm" % lay.length_mm)
    print("  the tip's dia %.4f    the base's dia %.4f"
          % (2 * lay.unit(0).r_out_max, 2 * lay.unit(41).r_out_max))
    print()
    print("  THE JOINT'S CLEARANCE")
    print("     g >= r_face*sin(dTheta/2)/cos^2(dTheta/2) = %.6f * r_face"
          % gap_factor)
    worst = 1e9
    for j in range(lay.unit_count - 1):
        u = lay.unit(j)
        nxt = lay.unit(j + 1)
        g = nxt.gap_before
        bound = gap_factor * u.r_face
        worst = min(worst, g - bound)
    print("     the tightest joint's margin: %+.4f mm  -> %s"
          % (worst, "PASS" if worst > 0 else "FAIL"))
    print("     the extra gap added per joint: %.4f mm"
          % lay.extra_gap_mm)
    print()
    print("  THE ELASTIC CORE (the reference's cone law, %0.1f %%)"
          % ELASTIC_PERCENT)
    print("     m = %.7f   l_vtip = %.4f mm" % (lay.core_scale, lay.l_vtip_mm))
    print("     the core's half-width: %.4f mm (tip) .. %.4f mm (root)"
          % (lay.core_r_tip, lay.core_r_root))
    print("     the core's half-thickness: %.4f mm (the printable minimum)"
          % lay.strip_half_thick)
    print()
    print("   j   x_start     x_end        L      the gap   r_out"
          "    r_bore   r_face   the hole   the wall   the face")
    for j in (0, 1, 2, 5, 10, 20, 30, 39, 40, 41):
        u = lay.unit(j)
        print("  %3d %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f"
              % (j, u.x_start, u.x_end, u.length, u.gap_before, u.r_out_max,
                 u.r_bore, u.r_face, u.cable_hole_r, u.hole_wall,
                 u.face_area))
    print()
    print("  the total gap = %.3f mm over %d joints"
          % (sum(u.gap_before for u in lay.units), lay.unit_count))
    print("  the smallest gap: %.4f mm"
          % min(u.gap_before for u in lay.units[1:]))
    print("  the smallest bond area: %.4f mm^2"
          % min(u.face_area for u in lay.units))
    print("  the smallest hole wall: %.4f mm"
          % min(u.hole_wall for u in lay.units))
    print("  the smallest face width: %.4f mm"
          % min(u.r_face - u.r_bore for u in lay.units))
    ratios = [lay.units[i + 1].length / lay.units[i].length
              for i in range(lay.unit_count - 1)]
    print("  the ratio of consecutive lengths: %.9f .. %.9f"
          % (min(ratios), max(ratios)))


def main() -> int:
    worst = check_against_the_reference()
    print("  the fractional layout vs the reference's own code: %.3e mm" % worst)
    lay = solve()
    OUT.write_text(json.dumps({
        "dtheta_deg": lay.dtheta_deg, "b": lay.b, "a": lay.a,
        "gamma": lay.gamma, "c_factor": lay.c_factor, "turns": lay.turns,
        "length_mm": lay.length_mm, "taper_deg": lay.taper_deg,
        "l_vtip_mm": lay.l_vtip_mm, "core_scale": lay.core_scale,
        "core_r_tip": lay.core_r_tip, "core_r_root": lay.core_r_root,
        "strip_thick_ratio": STRIP_THICK_RATIO,
        "gap_clear_factor": lay.gap_clear_factor,
        "extra_gap_mm": lay.extra_gap_mm,
        "core_printable_pad_mm": CORE_PRINTABLE_PAD,
        "face_width_mm": FACE_WIDTH_MM,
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
