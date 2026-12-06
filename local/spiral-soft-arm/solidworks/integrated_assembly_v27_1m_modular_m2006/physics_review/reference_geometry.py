"""Reference SpiRobs geometry, ported faithfully from the author's tool.

Source: E:/Spiral_Robots/参考文件/Open-Spiral-Robots/Open-Spiral-Robots-code
        design-tool/DesignTool.py
        design-tool/spiral_robot/viz.py

Ported functions
----------------
_polar_to_cart / _cart_to_polar   (DesignTool.py)
_build_polar_units                 (DesignTool.py:266)
_build_unfold_polygons             (DesignTool.py:210)
_reflect_point_across_line         (spiral_robot/viz.py)

These reproduce, for the reference's own default parameters, the exact unit
quadrilaterals and the elastic-layer band that the author prints. Running
this module against the reference STL parts is the verification that the
port is faithful.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Tuple

Point2D = Tuple[float, float]


def _polar_to_cart(theta: float, r: float) -> Point2D:
    return (r * math.cos(theta), r * math.sin(theta))


def _cart_to_polar(x: float, y: float) -> Tuple[float, float]:
    return (math.atan2(y, x), math.hypot(x, y))


def _reflect_point_across_line(p: Point2D, a: Point2D, b: Point2D) -> Point2D:
    px, py = p
    ax, ay = a
    bx, by = b
    vx, vy = bx - ax, by - ay
    if abs(vx) < 1e-12 and abs(vy) < 1e-12:
        return p
    t = ((px - ax) * vx + (py - ay) * vy) / (vx * vx + vy * vy)
    projx = ax + t * vx
    projy = ay + t * vy
    return (2.0 * projx - px, 2.0 * projy - py)


def _build_polar_units(
    a: float, b: float, dtheta_deg: int, turns: float, p: float
):
    """Port of DesignTool.py:_build_polar_units."""
    theta_end = 2.0 * math.pi * turns
    rc_end = max(0.0, theta_end - 2.0 * math.pi)
    dtheta = math.radians(max(1, int(dtheta_deg)))

    theta_vals: List[float] = []
    r_vals: List[float] = []
    rc_vals: List[float] = []
    units_primary = []
    units_mirror = []

    eb = math.exp(2.0 * math.pi * b)
    c_factor = (1.0 - p) + p * eb

    theta = 0.0
    while theta <= theta_end + 1e-12:
        r = a * math.exp(b * theta)
        rc = c_factor * r
        theta_vals.append(theta)
        r_vals.append(r)
        rc_vals.append(rc)
        theta += dtheta

    unit_count = 0
    for i in range(len(theta_vals) - 1):
        t0 = theta_vals[i]
        t1 = theta_vals[i + 1]
        if t1 > rc_end + 1e-12:
            break
        r0 = r_vals[i]
        r1 = r_vals[i + 1]
        rc0 = rc_vals[i]
        rc1 = rc_vals[i + 1]
        units_primary.append(([t0, t1, t1, t0], [r0, r1, rc1, rc0]))

        p0 = _polar_to_cart(t0, r0)
        p1 = _polar_to_cart(t1, r1)
        q0 = _polar_to_cart(t0, rc0)
        q1 = _polar_to_cart(t1, rc1)
        p0m = _reflect_point_across_line(p0, q0, q1)
        p1m = _reflect_point_across_line(p1, q0, q1)
        t0m, r0m = _cart_to_polar(*p0m)
        t1m, r1m = _cart_to_polar(*p1m)
        t0q, r0q = _cart_to_polar(*q0)
        t1q, r1q = _cart_to_polar(*q1)
        units_mirror.append(([t0q, t1q, t1m, t0m], [r0q, r1q, r1m, r0m]))
        unit_count += 1

    return theta_vals, r_vals, rc_vals, units_primary, units_mirror, unit_count


def _build_unfold_polygons(
    a: float, b: float, dtheta_deg: float, p: float, turns: float, unit_count: int
):
    """Port of DesignTool.py:_build_unfold_polygons (also spiral_robot/viz.py).

    `dtheta_deg` may be CONTINUOUS. The reference rounds it to an
    integer (`int(dtheta_deg)`), which is fine for its own defaults
    (30 deg) but silently quantises any other value: a 29.53 deg step
    became 29 deg, and the resulting layout had the right length but
    the WRONG UNIT GEOMETRY - the units were 30 deg wide while b
    implied 29.53. Matching the paper's published 1 m robot needs a
    continuous step (29.531841 deg for N = 42), so the rounding is
    removed here.

    The reference's `max(1, int(...))` guard is kept as a lower bound
    on the step, so a degenerate input still cannot produce a
    zero-width unit.
    """
    dtheta = math.radians(max(1.0, float(dtheta_deg)))
    gamma = math.exp(b * dtheta)

    eb = math.exp(2.0 * math.pi * b)
    c_factor = (1.0 - p) + p * eb

    r0 = a
    r1 = a * math.exp(b * dtheta)
    rc0 = c_factor * r0
    rc1 = c_factor * r1

    p0 = _polar_to_cart(0.0, r0)
    p1 = _polar_to_cart(dtheta, r1)
    q0 = _polar_to_cart(0.0, rc0)
    q1 = _polar_to_cart(dtheta, rc1)

    dq = (q1[0] - q0[0], q1[1] - q0[1])
    angle = -math.atan2(dq[1], dq[0])
    cos_a, sin_a = math.cos(angle), math.sin(angle)

    def rot(pt: Point2D) -> Point2D:
        x, y = pt
        return (x * cos_a - y * sin_a, x * sin_a + y * cos_a)

    base = [rot(p0), rot(p1), rot(q1), rot(q0)]

    unit_count = max(1, unit_count)
    primary_polys: List[List[Point2D]] = []
    mirror_polys: List[List[Point2D]] = []

    current_x = 0.0
    for k in range(unit_count):
        scale = gamma**k
        scaled = [(x * scale, y * scale) for x, y in base]
        q0_scaled = scaled[3]
        q1_scaled = scaled[2]
        dx = current_x - q0_scaled[0]
        dy = -q0_scaled[1]
        placed = [(x + dx, y + dy) for x, y in scaled]
        placed_mirror = [(x, -y) for x, y in placed]
        primary_polys.append(placed)
        mirror_polys.append(placed_mirror)
        current_x = dx + q1_scaled[0]

    return primary_polys, mirror_polys


@dataclass(frozen=True)
class ReferenceGeometry:
    a: float
    b: float
    dtheta_deg: int
    turns: float
    p: float
    elastic_percent: float
    unit_count: int
    primary: tuple
    mirror: tuple
    robot_length_mm: float
    base_size_mm: float
    tip_size_mm: float
    c_factor: float
    taper_angle_deg: float
    unit_widths_mm: tuple
    unit_lengths_mm: tuple
    gaps_mm: tuple


def build_reference_geometry(
    *,
    a: float = 4.95,
    b: float = 0.1764,
    dtheta_deg: int = 30,
    turns: float = 3.0,
    p: float = 0.5,
    elastic_percent: float = 5.0,
) -> ReferenceGeometry:
    """Build the reference's 2D layout and measure it.

    The layout is the author���s: the primary and mirror polygons are laid
    out along +X, the unit's own length is the X extent, and the gap
    between consecutive units is the discontinuity at the joint plane.
    """
    _, _, _, up, um, unit_count = _build_polar_units(a, b, dtheta_deg, turns, p)
    primary, mirror = _build_unfold_polygons(a, b, dtheta_deg, p, turns, unit_count)

    eb = math.exp(2.0 * math.pi * b)
    c_factor = (1.0 - p) + p * eb

    # Taper angle (paper Eq. for the spiral band)
    phi = 2.0 * math.atan(b * (eb - 1.0) / (math.sqrt(1.0 + b * b) * (eb + 1.0)))

    # The robot length is the X extent of the whole layout.
    all_x = [x for poly in primary for x, _y in poly]
    robot_length = max(all_x) - min(all_x)

    base_size = 2.0 * max(y for poly in primary[-1] for _x, y in poly)
    tip_size = 2.0 * max(y for poly in primary[0] for _x, y in poly)

    widths = []
    lengths = []
    gaps = []
    for k in range(unit_count):
        poly = primary[k]
        xs = [x for x, _y in poly]
        widths.append(max(xs) - min(xs))
        lengths.append(max(xs) - min(xs))
        if k + 1 < unit_count:
            nxt = primary[k + 1]
            # joint plane is the right edge of unit k (index 2) and the left
            # edge of unit k+1 (index 3)
            gap = nxt[3][0] - poly[2][0]
            gaps.append(gap)

    return ReferenceGeometry(
        a=a,
        b=b,
        dtheta_deg=dtheta_deg,
        turns=turns,
        p=p,
        elastic_percent=elastic_percent,
        unit_count=unit_count,
        primary=tuple(tuple(p) for p in primary),
        mirror=tuple(tuple(p) for p in mirror),
        robot_length_mm=robot_length,
        base_size_mm=base_size,
        tip_size_mm=tip_size,
        c_factor=c_factor,
        taper_angle_deg=math.degrees(phi),
        unit_widths_mm=tuple(widths),
        unit_lengths_mm=tuple(lengths),
        gaps_mm=tuple(gaps),
    )
