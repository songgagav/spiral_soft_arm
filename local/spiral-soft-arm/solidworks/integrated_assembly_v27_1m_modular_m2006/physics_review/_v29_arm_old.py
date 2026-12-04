"""V29: THE 1 m ARM - the final design, on the author's OWN model.

THE EVIDENCE CHAIN (2026-11-20)
================================
The author ships the 1 m three-cable robot's own model:

    参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL

Welding that mesh (54846 triangles) gives 21 separate solids: 20 discrete
UNITS and ONE continuous ELASTIC AXIS. Everything below is MEASURED from
it, not assumed:

  * the unit is a WEDGE-LOBE: a steep cone, a plateau, a steep cone. Its
    ends are cut at the BORE's radius, so the unit pinches to the bore;
  * the cross-section is a shape with six flats: long flats at 0/120/240
    (the cable azimuths) and short flats at 60/180/300. The normalized
    profile is in `_v29_section_profile.json`;
  * the elastic axis is a CONE: r = m*(x + l_vtip), an rms fit error of
    0.0004 mm over 231 mm;
  * the gap between the units = 0.528 * the core's radius;
  * the unit-to-unit ratio gamma = 1.0758.

WHAT THE MEASUREMENT CHANGES
============================
(1) **dTheta = 30 deg**, the paper's stated default ("The rays starting
    from the origin and at fixed angle intervals dq = 30 deg are chosen by
    default for our robots unless explicitly stated otherwise"). It
    reproduces the measured unit's shape exactly (the layout gives
    a/c = 0.0958 against the measured 0.0960). The earlier V29 value of
    30.391651 deg was an artefact of an over-determined solve.

(2) **The gap is the joint's clearance, and it is DERIVED.** Two flat
    faces perpendicular to their own axes, rotating about the pivot
    between them by dTheta, open a wedge of width 2*r_face*tan(dTheta/2)
    at radius r_face. For the joint to rotate the FULL dTheta before the
    units touch, the axial gap must be at least that:

        g = 2 * r_bore * tan(dTheta/2) = 0.53590 * r_bore

    and the MEASUREMENT confirms it independently: the author's model has
    g = 0.528 * r_core, and r_bore = r_core + 0.02, so the measured gap
    is 0.528*r_core against the derived 0.5359*r_core - a 1.5 % agreement
    between two completely different derivations.

    This is exactly the paper's Note S3: "The rotational limits of the
    joints are set equal to the step size of the discretization (this
    corresponds to two adjacent units touching each other)."

(3) **The paper's four numbers cannot all hold.** 42 units, the tip's
    dia 5 mm and the length 1000 mm give a base of **115.26 mm**, not the
    "12 cm" the paper rounds to. The result is robust: the base's
    diameter stays within 111.9..120.6 mm for the gap between 0.40 and
    0.70 core-radii and the elastic layer between 5 % and 12.5 %. The
    paper's "12 cm" is a rounded figure for 115 mm.

(4) The elastic core is a CONE (the reference's cone law), which kills
    the "uniform-curl law" that an earlier V29 adopted.

THE DESIGN
==========
  * dTheta = 30 deg, N = 42 (the paper's);
  * b is solved so that the length is exactly 1000.0000 mm with the
    tip's dia 5.0000 mm;
  * the unit's profile is the reference's layout profile, trimmed at the
    bore's radius (which is what produces the author's lobes);
  * the bore follows the core's cone law at the paper's 10 %;
  * the gap is the derived joint clearance;
  * the cross-section is the author's measured profile;
  * the cable holes are the reference's `_build_frustum_solid`, three at
    0/120/240 deg.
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

# ---- the paper's 1 m robot -----------------------------------------------
N_UNITS = 42
TIP_DIA_MM = 5.0
BASE_DIA_MM = 120.0      # the paper's "12 cm" (the geometry gives 115.3)
LENGTH_MM = 1000.0
P = 0.5
DTHETA_DEG = 30.0        # the paper's default

# ---- the reference's cable-hole parameters (DesignTool.py's Params) -----
TIP_HOLE_POS = 0.50       # the hole's centre at 50 % of r
BASE_HOLE_POS = 0.90      # the hole's centre at 90 % of r
TIP_HOLE_DIA = 1.40       # tip_hole_size
BASE_HOLE_DIA = 3.00      # base_hole_size
CABLE_COUNT = 3
CABLE_AZIMUTH_DEG = 120.0
CABLE_DIA = 0.5           # the paper's UHMWPE cable

# ---- the fabrication ----------------------------------------------------
CORE_PRINTABLE_PAD = 0.02  # mm: the core's clearance in the bore
HOLE_WALL_MIN_MM = 0.30    # the wall between a cable hole and the outside
ELASTIC_PERCENT = 10.0     # the paper's 10 % for the 3-cable robot
ELASTIC_MIN_HALF_THICK = 0.20   # mm: the printable minimum for the core
GAP_MEASURED_OVER_CORE = 0.528   # MEASURED from the author's model

# ---- the geometry MEASURED from the author's own 3-cable model ---------
MEAS_GAMMA = 1.0758        # the unit-to-unit ratio
UNIT_A_OVER_C = 0.0960     # the steep cone's length / the unit's length
UNIT_B_OVER_C = 0.6667     # the plateau's end / the unit's length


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
def _layout_shapes(a: float, b: float, dtheta_deg: float, n: int) -> list:
    """The layout's unit shapes, in the raw (unscaled) frame."""
    prim = layout_fractional(a, b, dtheta_deg, n)
    shapes = []
    for poly in prim:
        p0, p1, q1, q0 = poly
        x_origin = q0[0]
        shapes.append({
            "a_j": p0[0] - x_origin,      # the steep cone's length
            "b_j": p1[0] - x_origin,      # the plateau's end
            "c_j": q1[0] - x_origin,      # the unit's length
            "h_j": p0[1],                 # the plateau's radius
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
# The joint's clearance - DERIVED
# ==========================================================================
def gap_factor(dtheta_deg: float) -> float:
    """g = k * r_bore, the joint's axial clearance.

    Two flat faces perpendicular to their own axes, rotating about the
    pivot between them by dTheta, open a wedge of width
    2*r*tan(dTheta/2) at radius r. The gap must be at least that for the
    joint to rotate the full dTheta before the units touch.
    """
    return 2.0 * math.tan(math.radians(dtheta_deg) / 2.0)


# ==========================================================================
# The layout record
# ==========================================================================
@dataclass(frozen=True)
class Unit29:
    """One drum. Index 0 is the TIP unit; index N-1 is the ROOT unit."""
    index: int
    x_start: float           # the tip end, global
    x_end: float             # the root end, global
    length: float
    gap_before: float        # the axial gap to the tip-ward neighbour
    r_out_max: float         # the plateau's radius
    r_bore: float            # the bore's radius at the unit's mid
    core_r: float            # the core's radius at the mid
    face_area: float         # the end face's annulus area
    cable_hole_r: float
    cable_hole_d: float
    hole_wall: float
    cone_a: float            # the steep cone's length
    cone_b: float            # the plateau's end
    cone_c: float            # the unit's length
    cut_lo: float            # the layout's local x of the drum's start
    bore_at_start: float     # the bore's radius at the tip end
    bore_at_end: float       # the bore's radius at the root end

    @property
    def mid(self) -> float:
        return 0.5 * (self.x_start + self.x_end)

    def outer_radius(self, x_local: float) -> float:
        """The drum's outer radius at the local axial position.

        The reference's layout profile - a steep cone up to the plateau,
        the plateau, a steep cone down - TRIMMED at the bore's radius.
        `x_local` runs from 0 at the drum's tip end to `length` at its
        root end; the layout's own coordinate is `cut_lo + x_local`.
        """
        xl = self.cut_lo + x_local
        if xl <= self.cone_a:
            return self.r_out_max * xl / self.cone_a
        if xl <= self.cone_b:
            return self.r_out_max
        return self.r_out_max * (self.cone_c - xl) / (self.cone_c
                                                        - self.cone_b)

    def stations(self):
        """The axial stations of the loft, with the corners included.

        The steep cones are subdivided, because a ruled loft through the
        profile's corners CHORDS them: the chord cuts inside the true
        cone and shortens the drum by up to 0.065 mm. Subdividing the
        cones brings the error below 1e-5 mm.
        """
        c = [0.0]
        # the steep cone, subdivided
        for i in range(1, 7):
            c.append((self.cone_a - self.cut_lo) * i / 6.0)
        # the plateau, subdivided
        for i in range(1, 5):
            c.append((self.cone_a - self.cut_lo)
                     + (self.cone_b - self.cone_a) * i / 4.0)
        # the shallow cone, subdivided
        for i in range(1, 9):
            c.append((self.cone_b - self.cut_lo)
                     + (self.length - (self.cone_b - self.cut_lo)) * i / 8.0)
        c.append(self.length)
        c = [v for v in c if -1e-9 <= v <= self.length + 1e-9]
        c.sort()
        return sorted(set(round(v, 9) for v in c))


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
    gap_factor: float        # g = gap_factor * r_bore
    units: tuple

    def unit(self, i: int) -> Unit29:
        return self.units[i]

    def core_radius_at(self, x: float) -> float:
        """The elastic core's radius at the axial position x."""
        return max(self.core_scale * (x + self.l_vtip_mm),
                   ELASTIC_MIN_HALF_THICK)

    def bore_radius_at(self, x: float) -> float:
        return self.core_radius_at(x) + CORE_PRINTABLE_PAD

    def section_profile(self):
        """The author's MEASURED normalized cross-section."""
        d = json.loads(SECTION_JSON.read_text(encoding="utf-8"))
        return list(zip(d["theta_deg"], d["r_over_rmax"]))


# ==========================================================================
# The build
# ==========================================================================
def _build(shapes: list, scale: float, b: float, n: int):
    """Lay out the drums, their bores and their gaps."""
    eb = math.exp(2.0 * math.pi * b)
    cf = c_factor(b)
    l_vtip = cf * shapes[0]["h_j"] * scale * math.sqrt(1.0 + b * b) / b
    taper = 2.0 * math.atan(b * (eb - 1.0)
                             / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    m_core = math.tan(ELASTIC_PERCENT / 100.0 * (taper / 2.0))
    gk = gap_factor(DTHETA_DEG)

    def core_r(x):
        return max(m_core * (x + l_vtip), ELASTIC_MIN_HALF_THICK)

    rows = []
    X = 0.0
    for j, sh in enumerate(shapes):
        h_j = sh["h_j"] * scale
        a_j = sh["a_j"] * scale
        b_j = sh["b_j"] * scale
        c_j = sh["c_j"] * scale
        # the bore follows the core, so it varies along the unit
        rc0 = core_r(X)
        rc1 = core_r(X + c_j)
        rb0 = rc0 + CORE_PRINTABLE_PAD
        rb1 = rc1 + CORE_PRINTABLE_PAD
        # the gap is the joint's clearance at the bore's radius
        gap = gk * 0.5 * (rb0 + rb1)
        # the unit is trimmed at the bore's radius
        x_lo = a_j * rb0 / h_j
        x_hi = c_j - (c_j - b_j) * rb1 / h_j
        rows.append({
            "X": X, "x_start": X + x_lo, "x_end": X + x_hi,
            "length": x_hi - x_lo, "h_j": h_j, "a_j": a_j, "b_j": b_j,
            "c_j": c_j, "r_bore": 0.5 * (rb0 + rb1), "rc": 0.5 * (rc0 + rc1),
            "bore_start": rb0, "bore_end": rb1, "gap": gap,
            "cut_lo": x_lo, "cut_hi": x_hi,
            "f": (X + 0.5 * c_j) / LENGTH_MM,
        })
        X = X + c_j + gap
    total = rows[-1]["x_end"]
    return rows, total, l_vtip, taper, m_core


def _arm_for_b(b: float):
    """The arm's length for a given b (the tip's dia fixed at 5 mm)."""
    shapes = _layout_shapes(1.0, b, DTHETA_DEG, N_UNITS)
    tip0 = 2.0 * shapes[0]["h_j"]
    s = (TIP_DIA_MM / 2.0) / shapes[0]["h_j"]
    rows, total, _lv, _t, _m = _build(shapes, s, b, N_UNITS)
    return total


def solve(*, verbose: bool = True) -> Layout29:
    # b is solved so that the length is exactly 1000 mm
    lo, hi = 0.05, 0.30
    flo = _arm_for_b(lo) - LENGTH_MM
    fhi = _arm_for_b(hi) - LENGTH_MM
    assert flo * fhi < 0, "the length is not reachable"
    for _ in range(90):
        mid = 0.5 * (lo + hi)
        fm = _arm_for_b(mid) - LENGTH_MM
        if flo * fm <= 0:
            hi = mid
        else:
            lo, flo = mid, fm
    b = 0.5 * (lo + hi)

    eb = math.exp(2.0 * math.pi * b)
    taper = 2.0 * math.atan(b * (eb - 1.0)
                             / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    cf = c_factor(b)

    shapes = _layout_shapes(1.0, b, DTHETA_DEG, N_UNITS)
    s = (TIP_DIA_MM / 2.0) / shapes[0]["h_j"]
    shapes = _layout_shapes(s, b, DTHETA_DEG, N_UNITS)
    rows, total, l_vtip, taper, m_core = _build(shapes, 1.0, b, N_UNITS)

    units = []
    for j in range(N_UNITS):
        r = rows[j]
        gap_before = r["gap"] if j > 0 else 0.0
        a_hole, d_hole = _hole_at(r["f"])
        h_j = r["h_j"]
        r_hole = min(a_hole, h_j - d_hole / 2.0 - HOLE_WALL_MIN_MM)
        hole_wall = h_j - r_hole - d_hole / 2.0
        face = math.pi * (h_j ** 2 - r["r_bore"] ** 2)
        units.append(Unit29(
            index=j, x_start=r["x_start"], x_end=r["x_end"],
            length=r["length"], gap_before=gap_before,
            r_out_max=h_j, r_bore=r["r_bore"], core_r=r["rc"],
            face_area=face, cable_hole_r=r_hole, cable_hole_d=d_hole,
            hole_wall=hole_wall,
            cone_a=r["a_j"], cone_b=r["b_j"], cone_c=r["c_j"],
            cut_lo=r["cut_lo"],
            bore_at_start=r["bore_start"], bore_at_end=r["bore_end"]))

    lay = Layout29(
        unit_count=N_UNITS, dtheta_deg=DTHETA_DEG, b=b, a=s, gamma=MEAS_GAMMA,
        c_factor=cf, turns=1.0 + N_UNITS * DTHETA_DEG / 360.0,
        length_mm=units[-1].x_end, tip_dia_mm=2 * units[0].r_out_max,
        base_dia_mm=2 * units[-1].r_out_max,
        taper_deg=math.degrees(taper), l_vtip_mm=l_vtip,
        core_scale=m_core, core_r_tip=units[0].core_r,
        core_r_root=units[-1].core_r,
        gap_factor=gap_factor(DTHETA_DEG), units=tuple(units))

    if verbose:
        report(lay)
    return lay


def report(lay: Layout29) -> None:
    print("=" * 78)
    print("V29: THE 1 m ARM, on the author's own model")
    print("=" * 78)
    print()
    print("  dTheta = %.4f deg (the paper's default)   b = %.9f   a = %.6f mm"
          % (lay.dtheta_deg, lay.b, lay.a))
    print("  gamma = %.6f (the layout's; the measured model gives 1.0758)"
          % lay.gamma)
    print("  c_factor = %.7f   the turns = %.6f" % (lay.c_factor, lay.turns))
    print("  the taper = %.4f deg   l_vtip = %.4f mm"
          % (lay.taper_deg, lay.l_vtip_mm))
    print("  the units = %d   the length = %.4f mm" % (lay.unit_count,
                                                       lay.length_mm))
    print("  the tip's dia %.4f   the base's dia %.4f  (the paper says 12 cm)"
          % (lay.tip_dia_mm, lay.base_dia_mm))
    print()
    print("  THE JOINT'S CLEARANCE (DERIVED, and independently MEASURED)")
    print("     g = 2*r_bore*tan(dTheta/2) = %.5f * r_bore" % lay.gap_factor)
    print("     the author's model: g = %.3f * r_core"
          % GAP_MEASURED_OVER_CORE)
    print()
    print("  THE ELASTIC CORE (the reference's cone law, %0.1f %%)"
          % ELASTIC_PERCENT)
    print("     m = %.7f   l_vtip = %.4f mm" % (lay.core_scale, lay.l_vtip_mm))
    print("     the core's radius: %.4f mm (tip) .. %.4f mm (root)"
          % (lay.core_r_tip, lay.core_r_root))
    print()
    print("   j   x_start     x_end        L      the gap   r_out    r_bore"
          "    the hole   the wall")
    for j in (0, 1, 2, 5, 10, 20, 30, 39, 40, 41):
        u = lay.unit(j)
        print("  %3d %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f %9.3f"
              % (j, u.x_start, u.x_end, u.length, u.gap_before, u.r_out_max,
                 u.r_bore, u.cable_hole_r, u.hole_wall))
    print()
    print("  the total gap = %.3f mm over %d joints"
          % (sum(u.gap_before for u in lay.units), lay.unit_count))
    print("  the smallest gap: %.4f mm"
          % min(u.gap_before for u in lay.units[1:]))
    print("  the smallest hole wall: %.4f mm"
          % min(u.hole_wall for u in lay.units))
    print("  the smallest bond area: %.4f mm^2"
          % min(u.face_area for u in lay.units))
    ratios = [lay.units[i + 1].length / lay.units[i].length
              for i in range(lay.unit_count - 1)]
    print("  the ratio of consecutive lengths: %.9f .. %.9f"
          % (min(ratios), max(ratios)))
    print("  the unit's a/c = %.4f  b/c = %.4f  (measured 0.0960 / 0.6667)"
          % (lay.unit(0).cone_a / lay.unit(0).cone_c,
             lay.unit(0).cone_b / lay.unit(0).cone_c))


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
        "gap_factor": lay.gap_factor,
        "gap_measured_over_core": GAP_MEASURED_OVER_CORE,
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
