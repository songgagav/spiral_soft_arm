"""The reference's pure geometry, extracted verbatim from DesignTool.py.

SOURCE: E:\Spiral_Robots\.worktrees\spiral-soft-arm-v27\design-tool\DesignTool.py
EXTRACTED: 2026-11-20

This module is a MECHANICAL EXTRACTION, not a re-implementation. The
functions below are the author's own code, copied out of
`design-tool/DesignTool.py` by parsing it with `ast` and writing only
the function definitions. The reference cannot be imported here
because it imports PySide6 at module level, which this environment
does not have.

Everything in the reference that matters for the arm's geometry is
here, so the V29 arm is built from the AUTHOR'S construction rather
than from a paraphrase of it. That matters: an earlier version of this
project paraphrased the construction, got the wrong unit shape (a
wedge pinching to a point on the axis instead of a bored drum), and
the error was invisible until it was measured against the author's own
3MF.

If the reference changes, re-run _extract_reference.py.
"""

import math
from typing import List, Tuple

Point2D = Tuple[float, float]




def _polar_to_cart(theta: float, r: float) -> Point2D:
    return (r * math.cos(theta), r * math.sin(theta))


def _cart_to_polar(x: float, y: float) -> Point2D:
    r = math.hypot(x, y)
    theta = math.atan2(y, x)
    if theta < 0:
        theta += 2.0 * math.pi
    return (theta, r)


def _reflect_point_across_line(p: Point2D, a: Point2D, b: Point2D) -> Point2D:
    px, py = p
    ax, ay = a
    bx, by = b
    vx = bx - ax
    vy = by - ay
    denom = vx * vx + vy * vy
    if denom < 1e-12:
        return p
    t = ((px - ax) * vx + (py - ay) * vy) / denom
    projx = ax + t * vx
    projy = ay + t * vy
    return (2.0 * projx - px, 2.0 * projy - py)


def _line_segment_intersection(
    a0: Point2D, a1: Point2D, b0: Point2D, b1: Point2D
) -> Point2D | None:
    ax, ay = a0
    bx, by = a1
    cx, cy = b0
    dx, dy = b1
    r_x = bx - ax
    r_y = by - ay
    s_x = dx - cx
    s_y = dy - cy
    denom = r_x * s_y - r_y * s_x
    if abs(denom) < 1e-12:
        return None
    t = ((cx - ax) * s_y - (cy - ay) * s_x) / denom
    u = ((cx - ax) * r_y - (cy - ay) * r_x) / denom
    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return (ax + t * r_x, ay + t * r_y)
    return None


def _build_polar_units(
    a: float,
    b: float,
    dtheta_deg: int,
    turns: float,
    p: float,
) -> Tuple[
    List[float],
    List[float],
    List[float],
    List[Tuple[List[float], List[float]]],
    List[Tuple[List[float], List[float]]],
    int,
]:
    theta_end = 2.0 * math.pi * turns
    rc_end = max(0.0, theta_end - 2.0 * math.pi)
    dtheta = math.radians(max(1, int(dtheta_deg)))

    theta_vals: List[float] = []
    r_vals: List[float] = []
    rc_vals: List[float] = []
    units_primary: List[Tuple[List[float], List[float]]] = []
    units_mirror: List[Tuple[List[float], List[float]]] = []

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
        # Mirror trapezoid across the central-spiral edge (q0-q1)
        p0 = _polar_to_cart(t0, r0)
        p1 = _polar_to_cart(t1, r1)
        q0 = _polar_to_cart(t0, rc0)
        q1 = _polar_to_cart(t1, rc1)
        p0m = _reflect_point_across_line(p0, q0, q1)
        p1m = _reflect_point_across_line(p1, q0, q1)
        t0m, r0m = _cart_to_polar(*p0m)
        t1m, r1m = _cart_to_polar(*p1m)
        units_mirror.append(([t0, t1, t1m, t0m], [rc0, rc1, r1m, r0m]))
        unit_count += 1

    return theta_vals, r_vals, rc_vals, units_primary, units_mirror, unit_count


def _build_unfold_polygons(
    a: float,
    b: float,
    dtheta_deg: int,
    p: float,
    turns: float,
    unit_count: int,
) -> Tuple[List[List[Point2D]], List[List[Point2D]]]:
    dtheta = math.radians(max(1, int(dtheta_deg)))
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
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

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
