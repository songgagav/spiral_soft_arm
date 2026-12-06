"""V29: THE ROOT INTERFACE, ON THE MEASURED SECTION.

The V27 root interface (`root_quick_change.py`) captures the arm's
root in a CIRCLE: an annulus of 180 mm outer diameter with a
120 mm bore.

The V29 arm's root is NOT round. Its section is the author's measured
shape (`_v29_section_profile.json`, taken from the author's
三缆软体臂_拓展模型.STL at the unit 10 mid station): a flattened
hexagon whose vertices reach r = 60 mm and whose long flats are at
r = 28.9 mm. Across the vertices the section is 115.86 mm; across
the flats it is 103.55 mm.

A circular capture sleeve of 120 mm would therefore NOT touch the
root's flats: 8.2 mm of air at the flats, so the arm would be
captured only at three thin corner arcs and could rock in the
register -- and the register is what takes the whole cable load.

THIS MODULE keeps everything the V27 interface did -- the register,
the two asymmetric dowels, the six M5 fasteners on the 160 mm PCD,
the three keyed tendon terminals, the tool envelopes -- and changes
exactly ONE thing: the flange's bore follows the measured section
instead of a circle.

THE DESIGN DECISIONS
---------------------
* The bore is the root's section OFFSET OUTWARD by 0.40 mm. The
  offset is done along the edges' own normals (not radially), so
  the flats stay parallel to themselves and the clearance is the
  same 0.40 mm at all three of them.
* The flange's OUTER envelope stays a circle of 180 mm, because the
  base-side receiver, the fasteners' PCD and the dowels are all
  round and belong to the base, not to the arm. Only the bore
  follows the arm's shape.
* The dowels pass through the flange's web, not through the bore.
"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
SECTION_PATH = HERE / "_v29_section_profile.json"

#: the clearance between the root's flats and the capture bore, mm.
#: A slip fit: the arm must be able to be inserted, and it is located
#: by the register, not by friction.
FLAT_CLEARANCE_MM = 0.40

#: the number of points used for the section polygon.
POLYGON_POINTS = 120


@dataclass(frozen=True)
class RootSection:
    """The arm root's measured cross-section."""

    r_out_max: float
    r_bore: float
    span_across_the_vertices: float
    span_across_the_flats: float
    corner_angles_deg: tuple[float, ...]
    polygon: tuple[tuple[float, float], ...]
    flat_radius_min: float

    @property
    def flat_radius(self) -> float:
        """The radius at the long flats."""
        return self.flat_radius_min


def load_section(r_out_max: float, r_bore: float) -> RootSection:
    """The measured section, scaled to the root drum's own radius."""
    data = json.loads(SECTION_PATH.read_text(encoding="utf-8"))
    profile = list(zip(data["theta_deg"], data["r_over_rmax"]))
    step = max(1, len(profile) // POLYGON_POINTS)
    pts = []
    for th, rr in profile[::step]:
        a = math.radians(th)
        pts.append((rr * r_out_max * math.cos(a), rr * r_out_max * math.sin(a)))

    ys = [p[1] for p in pts]
    zs = [p[0] for p in pts]
    radii = [math.hypot(x, y) for x, y in pts]
    return RootSection(
        r_out_max=r_out_max,
        r_bore=r_bore,
        span_across_the_vertices=max(ys) - min(ys),
        span_across_the_flats=max(zs) - min(zs),
        corner_angles_deg=(),
        polygon=tuple(pts),
        flat_radius_min=min(radii),
    )


def _line_intersection(p1: tuple[float, float], p2: tuple[float, float],
                       q1: tuple[float, float], q2: tuple[float, float]
                       ) -> tuple[float, float] | None:
    x1, y1 = p1
    x2, y2 = p2
    x3, y3 = q1
    x4, y4 = q2
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
    if abs(denom) < 1e-12:
        return None
    px = ((x1 * y2 - y1 * x2) * (x3 - x4)
          - (x1 - x2) * (x3 * y4 - y3 * x4)) / denom
    py = ((x1 * y2 - y1 * x2) * (y3 - y4)
          - (y1 - y2) * (x3 * y4 - y3 * x4)) / denom
    return (px, py)


def offset_polygon(polygon: tuple[tuple[float, float], ...],
                   clearance_mm: float) -> list[tuple[float, float]]:
    """The polygon, offset outward by a clearance.

    The standard construction: move each EDGE along its own outward
    normal by the clearance, then intersect the two offset edges that
    meet at each vertex. Offsetting along the normals (rather than
    radially) keeps the flats parallel to themselves, which a radial
    offset would not -- and the flats are what carries the fit.
    """
    pts = list(polygon)
    n = len(pts)
    cx = sum(p[0] for p in pts) / n
    cy = sum(p[1] for p in pts) / n

    normals: list[tuple[float, float] | None] = []
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length < 1e-12:
            normals.append(None)
            continue
        nx, ny = dy / length, -dx / length
        mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        if (mx - cx) * nx + (my - cy) * ny < 0.0:
            nx, ny = -nx, -ny
        normals.append((nx, ny))

    lines: list[tuple[float, float, float, float] | None] = []
    for i in range(n):
        if normals[i] is None:
            lines.append(None)
            continue
        nx, ny = normals[i]
        lines.append((pts[i][0] + clearance_mm * nx,
                      pts[i][1] + clearance_mm * ny,
                      pts[(i + 1) % n][0] + clearance_mm * nx,
                      pts[(i + 1) % n][1] + clearance_mm * ny))

    out = []
    for i in range(n):
        prev_line = lines[(i - 1) % n]
        next_line = lines[i]
        if prev_line is None or next_line is None:
            out.append(pts[i])
            continue
        point = _line_intersection(prev_line[:2], prev_line[2:],
                                   next_line[:2], next_line[2:])
        out.append(point if point is not None else pts[i])
    return out


def prism(polygon: list[tuple[float, float]], x0: float, x1: float) -> cq.Shape:
    """A prism with the given polygon, extruded along +X.

    THE AXIS MATTERS. The arm's drums are lofted along X
    (`_v29_cad.build_drum`), and the section polygon lives in the YZ
    plane. `Workplane("YZ")` has its normal along +X, so the polygon
    (u, v) maps to the point (0, u, v) and the extrusion runs along
    the arm's own axis. Everything in this module is therefore built
    on X, and the "height" parameters are X positions.
    """
    workplane = cq.Workplane("YZ").polyline(polygon).close()
    return workplane.extrude(x1 - x0).val()


def the_bore_shape(bore_polygon: list[tuple[float, float]],
                   x0: float, x1: float) -> cq.Shape:
    """The bore, extended past both faces so the cut is clean."""
    return prism(bore_polygon, x0 - 1.0, x1 + 1.0)


def build_hexagonal_flange(section: RootSection,
                           flange_radius: float,
                           x0: float,
                           x1: float,
                           clearance_mm: float = FLAT_CLEARANCE_MM
                           ) -> tuple[cq.Shape, list[tuple[float, float]]]:
    """The arm-side flange: a round disc with the measured section as
    its bore, on the arm's own axis (X). Returns the flange and the
    bore polygon."""
    bore = offset_polygon(section.polygon, clearance_mm)
    outer = cq.Solid.makeCylinder(flange_radius, x1 - x0,
                                  cq.Vector(x0, 0.0, 0.0),
                                  cq.Vector(1.0, 0.0, 0.0))
    flange = outer.cut(the_bore_shape(bore, x0, x1)).clean()
    return flange, bore


def the_ray_gap(polygon: list[tuple[float, float]], angle_deg: float) -> float:
    """The distance from the origin to the polygon's edge along the
    given direction."""
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    best = None
    n = len(polygon)
    for i in range(n):
        x0, y0 = polygon[i]
        x1, y1 = polygon[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        denom = ux * ey - uy * ex
        if abs(denom) < 1e-12:
            continue
        t = (x0 * ey - y0 * ex) / denom
        s = (x0 * uy - y0 * ux) / denom
        if t <= 0.0 or s < -1e-9 or s > 1.0 + 1e-9:
            continue
        if best is None or t < best:
            best = t
    return best


def the_clearance_at_the_flats(section: RootSection,
                               bore_polygon: list[tuple[float, float]]
                               ) -> float:
    """The radial gap at the long flats: the bore's edge along each
    flat's direction, minus the section's own flat radius.

    The flat directions are found from the section itself: they are
    the directions where the section's radius is at its minimum.
    """
    gaps = []
    for angle in the_flat_directions(section):
        t = the_ray_gap(bore_polygon, angle)
        if t is None:
            continue
        gaps.append(t - the_ray_gap(list(section.polygon), angle))
    return min(gaps) if gaps else float("nan")


def the_flat_directions(section: RootSection) -> list[float]:
    """The directions of the section's long flats: the local minima of
    the radius, three of them, 120 deg apart."""
    pts = list(section.polygon)
    n = len(pts)
    radii = [math.hypot(x, y) for x, y in pts]
    angles = [math.degrees(math.atan2(y, x)) % 360.0 for x, y in pts]
    minima = []
    for i, r in enumerate(radii):
        window = [radii[(i + k) % n] for k in range(-4, 5)]
        if r <= min(window) + 1e-9:
            minima.append(angles[i])
    # merge the neighbours and keep three, 120 deg apart
    merged: list[float] = []
    for a in sorted(minima):
        if not merged or a - merged[-1] > 5.0:
            merged.append(a)
    if not merged:
        return [60.0, 180.0, 300.0]
    # pick the three that are 120 deg apart
    best = None
    for start in merged:
        triple = [(start + 120.0 * k) % 360.0 for k in range(3)]
        score = 0.0
        for t in triple:
            nearest = min((abs(t - m), m) for m in merged)[1]
            score += min(abs(t - nearest), 360.0 - abs(t - nearest))
        if best is None or score < best[0]:
            best = (score, triple)
    return best[1] if best else [60.0, 180.0, 300.0]
