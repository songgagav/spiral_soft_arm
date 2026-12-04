"""V28 arm CAD: the reference SpiRobs mechanism, rebuilt for the 1 m version.

This replaces the V27 arm, which was a solid cone of revolution and
therefore could not bend at all.

THE MECHANISM, as decoded from the paper (Wang et al., Device 3 (2025)
100646) and from the author's own reference implementation
(`design-tool/DesignTool.py`), both read directly:

  1. The 2D log-spiral band is CUT into N discrete units, one per
     discretisation step dTheta (30 deg by default). Unit k is the
     quadrilateral between the spiral r = a*exp(b*theta) and the parallel
     line r = c*r_spiral with c = (1-p) + p*exp(2*pi*b).
  2. Each unit is REVOLVED about the arm axis. The unit's two inner
     vertices have y = 0, so the revolved drum PINCHES TO r = 0 AT BOTH
     JOINT PLANES. The cable is therefore deliberately exposed at every
     joint: there is no material there to route it through.
  3. The units are joined by a thin ELASTIC CORE on the axis. The
     reference builds it as a band whose upper edge is the ray
     y = m*(x + l_vtip) from the virtual tip, with
        m = tan(elastic_percent/100 * taper/2)
        l_vtip = c*a*sqrt(b^2+1)/b
     then splits it per unit. This core is the restoring element: the
     paper says it "provides the restoring force for the robot to uncurl
     when the cable is relaxed".
  4. A SPHERE at each joint, of radius equal to the core's radius there,
     plugs the wedge that opens in the core when the joint bends (the
     reference's `_build_joint_fillers`).
  5. ONE cable hole per unit on a straight generatrix at a constant
     azimuth (0/120/240 deg). The reference's `_build_frustum_solid`
     puts the hole axis at
        tip:  tip_hole_pos * tip_size/2   = 0.50 * tip_size/2
        root: base_hole_pos * base_size/2 = 0.90 * base_size/2
     with base_size = 2*max(radius of the root unit) and
     tip_size  = 2*max(radius of the tip unit).
  6. The outer surface is shaved towards an inscribed N-gon between the
     cable holes (the reference's `_build_cable3_cut_solid`), leaving a
     0.3 mm wall around each hole.
  7. The units rotate relative to each other by dTheta at each joint, so
     the cable kinks by dTheta at every joint and the total wrap is
     (N-1)*dTheta.

CRITICAL CONSEQUENCE: the arm is a chain of stiff drums on a soft axial
core, so the bending stiffness is set by the CORE, not by the arm
section. That is why the paper's M2006 drive suffices, and why the V27
solid-cone model (which demanded 2.5-34 N*m against 1 N*m available)
could never have worked.

Evidence class: CAD geometry. Mass, stiffness and drive numbers live in
v28_design.py / v28_solve.py. Simulation and print results are recorded in
separate files and must never be merged into the geometry report.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

import cadquery as cq

from reference_geometry import _build_polar_units, _build_unfold_polygons
from v28_design import Layout, build_cable_channel, _segment_intersection


# ==========================================================================
# 2D layout
# ==========================================================================
@dataclass(frozen=True)
class Unit2D:
    """One discrete unit in the reference's 2D layout (X = arm axis)."""

    index: int  # 0 = tip
    poly: tuple
    x_start: float
    x_end: float
    r_max: float


@dataclass(frozen=True)
class Arm2D:
    units: tuple  # Unit2D, TIP first
    core_poly: tuple  # (q0_left, upper_left, upper_right, q1_right)
    core_radius_tip_mm: float
    core_radius_root_mm: float
    robot_length_mm: float
    base_size_mm: float  # DIAMETER, as the reference computes it
    tip_size_mm: float  # DIAMETER
    taper_deg: float
    l_vtip_mm: float
    m: float
    c_factor: float


def build_arm_2d(
    *,
    a: float,
    b: float,
    dtheta_deg: int,
    p: float,
    elastic_percent: float,
    unit_count: int,
) -> Arm2D:
    """Reproduce the reference's 2D layout exactly.

    Mirrors DesignTool.py:1740-1830 and `_build_unfold_polygons`.

    IMPORTANT: the reference's unit count is not a free parameter. Its
    `_build_polar_units` keeps a unit only while the NEXT step still
    lies inside `rc_end = theta_end - 2*pi`, so for N units the layout
    must span theta_end = 2*pi + N*dTheta, i.e.
    turns = 1 + N*dTheta/360.
    """
    turns = 1.0 + unit_count * dtheta_deg / 360.0
    _, _, _, _, _, uc = _build_polar_units(a, b, dtheta_deg, turns, p)
    if uc != unit_count:
        raise ValueError(f"layout produced {uc} units, expected {unit_count}")
    primary, _ = _build_unfold_polygons(a, b, dtheta_deg, p, turns, uc)
    primary = [list(poly) for poly in primary]

    eb = math.exp(2.0 * math.pi * b)
    c_factor = (1.0 - p) + p * eb
    phi = 2.0 * math.atan(
        b * (eb - 1.0) / (math.sqrt(b * b + 1.0) * (eb + 1.0))
    )
    l_vtip = c_factor * a * math.sqrt(b * b + 1.0) / b
    # The reference keeps the taper angle in RADIANS here and does NOT
    # convert it again: elastic_angle = (percent/100) * (taper/2).
    # For the author's defaults that is 0.25 deg, giving
    # m = 0.004363 and a core radius of 2.276 mm at the root.
    elastic_angle = (elastic_percent / 100.0) * (phi * 0.5)
    m = math.tan(elastic_angle) if elastic_angle else 0.0

    units = []
    for k in range(uc):
        poly = primary[k]
        xs = [x for x, _y in poly]
        ys = [y for _x, y in poly]
        units.append(
            Unit2D(
                index=k,
                poly=tuple(poly),
                x_start=min(xs),
                x_end=max(xs),
                r_max=max(ys),
            )
        )

    # elastic band (DesignTool.py:1792-1822)
    #
    # NOTE the shape of the data: `primary[k]` is a polygon, i.e. a list
    # of POINTS. So left_edge = (primary[0][0], primary[0][3]) is a LINE
    # SEGMENT between two points, and left_edge[0] / left_edge[1] are
    # those points. The reference intersects the ray with that segment,
    # then builds the band as
    #     elastic_poly = [left_edge[1], upper_left, upper_right, right_edge[1]]
    # i.e. the two joint points plus the two ray hits. Its lower edge
    # therefore runs along the layout axis (y = 0) and its upper edge
    # follows the ray.
    left_edge = (primary[0][0], primary[0][3])
    right_edge = (primary[-1][1], primary[-1][2])
    max_poly_x = max(x for poly in primary for x, _y in poly)
    ray_len = max(10.0, max_poly_x + l_vtip + 10.0)
    ray_start = (-l_vtip, 0.0)
    ray_upper_end = (-l_vtip + ray_len, m * ray_len)
    upper_left = _segment_intersection(
        ray_start, ray_upper_end, left_edge[0], left_edge[1]
    )
    upper_right = _segment_intersection(
        ray_start, ray_upper_end, right_edge[0], right_edge[1]
    )
    if upper_left is None or upper_right is None:
        raise ValueError("elastic band rays do not intersect the unit edges")
    core_poly = (
        left_edge[1],
        upper_left,
        upper_right,
        right_edge[1],
    )

    base_size = 2.0 * max(y for _x, y in primary[-1])
    tip_size = 2.0 * max(y for _x, y in primary[0])

    return Arm2D(
        units=tuple(units),
        core_poly=core_poly,
        core_radius_tip_mm=upper_left[1],
        core_radius_root_mm=upper_right[1],
        robot_length_mm=max(x for poly in primary for x, _y in poly),
        base_size_mm=base_size,
        tip_size_mm=tip_size,
        taper_deg=math.degrees(phi),
        l_vtip_mm=l_vtip,
        m=m,
        c_factor=c_factor,
    )


def split_core_per_unit(arm: Arm2D) -> tuple:
    """Split the elastic band into per-unit quads.

    Port of DesignTool.py:`_elastic_unit_polys`.
    """
    a, b, c, d = arm.core_poly
    out = []
    for u in arm.units:
        x0 = max(u.x_start, a[0])
        x1 = min(u.x_end, d[0])
        if x1 - x0 < 1e-9:
            out.append(None)
            continue

        def interp(p, q, x):
            if abs(q[0] - p[0]) < 1e-12:
                return p[1]
            t = (x - p[0]) / (q[0] - p[0])
            return p[1] + t * (q[1] - p[1])

        out.append(
            (
                (x0, interp(a, d, x0)),
                (x1, interp(a, d, x1)),
                (x1, interp(b, c, x1)),
                (x0, interp(b, c, x0)),
            )
        )
    return tuple(out)


def build_cylindrical_core(
    *,
    length: float,
    radius: float,
    x_start: float = 0.0,
) -> cq.Shape:
    """The paper's 1 m robot: a CYLINDRIC central axis as the elastic layer.

    Evidence (see `V28参数契约.md` §2.3):
      * the paper's Figure 5B caption: "the length of the robot is 1 m ...
        with a CYLINDRIC CENTRAL AXIS serving as the elastic layer";
      * the author's own 3MF, whose elastic-axis part is a constant-
        thickness strip revolved about the arm axis;
      * the fabrication poster, step 3, which shows a long thin rod
        running through the whole chain.

    The reference code's CONE law (`m*(x+l_vtip)`) is right for the
    author's small 24-unit robot but wrong for the 1 m one: it makes the
    tip joints infinitely stiffer than the root joints, so the arm curls
    from the tip backwards instead of progressively from the base, which
    is the opposite of what the paper describes.

    The cylinder is split into per-unit segments at the joint planes so
    that each printable segment carries its own length of core, and the
    cores are joined by a spigot/socket splice so the chain cannot twist.
    """
    if radius <= 0.0 or length <= 0.0:
        return None
    return (
        cq.Workplane("XY")
        .circle(radius)
        .extrude(length)
        .val()
        .translate((x_start, 0.0, 0.0))
    )


def split_cylinder_per_unit(
    arm: Arm2D, *, radius: float
) -> tuple:
    """Split the cylindrical core into per-unit segments, TIP first.

    `Arm2D.units` is tip-first, so the returned tuple is tip-first to
    match `unit_bodies`.
    """
    out = []
    for u in arm.units:
        length = u.x_end - u.x_start
        if length <= 1e-9:
            out.append(None)
            continue
        out.append(
            build_cylindrical_core(length=length, radius=radius, x_start=u.x_start)
        )
    return tuple(out)


def build_tapered_core(
    *,
    length: float,
    radius_start: float,
    radius_end: float,
    x_start: float = 0.0,
    samples: int = 12,
) -> cq.Shape:
    """The elastic core as a smooth tapered rod along the arm axis.

    This is the profile that makes every joint close by the same angle:
    `r_j ∝ (a_j * L_j)**(1/4)` (see `v28_design.core_profile_uniform_curl`).

    It is built as a loft through circles of linearly interpolated radius,
    which gives a smooth cone frustum per unit. The reference's cone law
    (`m*(x+l_vtip)`) is the special case where the radius falls to zero
    at the tip; the paper's "cylindric central axis" is the special case
    where it is constant. This profile is between the two and is the one
    that lets the arm pack into the logarithmic spiral envelope.

    The loft is built along +Z (the natural direction for a workplane
    stack) and then rotated so that its axis lies along +X, which is the
    arm's axis.
    """
    if length <= 0.0:
        return None
    r0 = max(1e-4, radius_start)
    r1 = max(1e-4, radius_end)
    # A tapered rod is exactly the revolution of a trapezoid about the
    # axis, which is far more robust than a loft (a loft of many nearly
    # identical circles fails in OCCT with "Courbes non jointives").
    profile = [(0.0, 0.0), (length, 0.0), (length, r1), (0.0, r0)]
    solid = _revolve_about_x(profile)
    # the revolve is already about +X
    return solid.translate((x_start, 0.0, 0.0))


def _core_radius_samples(
    arm2d: Arm2D, radii_root_first: tuple
) -> list:
    """Sample the core radius along the arm's X axis.

    COORDINATE FRAMES, which are easy to mix up:
      * `Arm2D.units` is TIP first, and its X axis runs from x = 0 at
        the TIP to x = length at the ROOT;
      * `radii_root_first` is ROOT first.

    So root-first unit i sits at the arm2d X range
        [total - (z_i + L_i),  total - z_i]
    and its radius sample is `radii_root_first[i]`.

    Returns a list of (x, radius) samples sorted by increasing x, with
    the profile clamped flat outside the sampled range.
    """
    total = arm2d.robot_length_mm
    samples = []
    for i, r in enumerate(radii_root_first):
        u = arm2d.units[len(arm2d.units) - 1 - i]  # tip-first index
        samples.append(((u.x_start + u.x_end) / 2.0, r))
    samples.sort(key=lambda s: s[0])
    return samples


def _interp_core_radius(samples: list, x: float) -> float:
    if not samples:
        return 0.0
    if x <= samples[0][0]:
        return samples[0][1]
    if x >= samples[-1][0]:
        return samples[-1][1]
    for (x0, r0), (x1, r1) in zip(samples, samples[1:]):
        if x0 - 1e-9 <= x <= x1 + 1e-9:
            if abs(x1 - x0) < 1e-12:
                return max(r0, r1)
            t = (x - x0) / (x1 - x0)
            return r0 + (r1 - r0) * t
    return samples[-1][1]


def split_tapered_core_per_unit(
    arm2d: Arm2D, radii_root_first: tuple
) -> tuple:
    """Split the tapered core into per-unit segments, TIP first.

    `Arm2D.units` is tip-first, and the returned tuple matches it.
    """
    samples = _core_radius_samples(arm2d, radii_root_first)
    out = []
    for u in arm2d.units:
        r0 = _interp_core_radius(samples, u.x_start)
        r1 = _interp_core_radius(samples, u.x_end)
        out.append(
            build_tapered_core(
                length=u.x_end - u.x_start,
                radius_start=r0,
                radius_end=r1,
                x_start=u.x_start,
            )
        )
    return tuple(out)


def build_continuous_core(arm2d: Arm2D, radii_root_first: tuple) -> cq.Shape:
    """The elastic axis as ONE continuous rod running the whole arm.

    The fabrication poster shows exactly this: a single long thin rod
    threaded through the whole chain of units, carrying the elastic
    layer. It is a separate part rather than part of the printed body
    because (a) it is the part that sees all the fatigue, so it can be
    made of a better elastomer (silicone) than the printed TPU body, and
    (b) making it separate lets the printed segments be replaced without
    replacing the core.

    The rod is a single loft along the arm's X axis, with the radius
    interpolated between the per-unit radii.
    """
    samples = _core_radius_samples(arm2d, radii_root_first)
    total = arm2d.robot_length_mm
    n = max(8, int(total / 4.0))
    # The whole rod is a single smooth taper, so it is built as a stack
    # of conical frusta. A loft of many nearly identical circles fails
    # in OCCT ("Courbes non jointives"), so each frustum is revolved
    # instead and the frusta are fused.
    parts = []
    prev_x = 0.0
    prev_r = max(1e-4, _interp_core_radius(samples, 0.0))
    for i in range(1, n + 1):
        x = total * i / n
        r = max(1e-4, _interp_core_radius(samples, x))
        seg_len = x - prev_x
        profile = [(0.0, 0.0), (seg_len, 0.0), (seg_len, r), (0.0, prev_r)]
        parts.append(
            _revolve_about_x(profile).translate((prev_x, 0.0, 0.0))
        )
        prev_x = x
        prev_r = r
    solid = parts[0]
    for p in parts[1:]:
        solid = solid.fuse(p)
    return solid


# ==========================================================================
# 3D helpers
# ==========================================================================
def _revolve_about_x(poly: Sequence[tuple[float, float]]) -> cq.Shape:
    """Revolve a 2D (x, r) polygon about the X axis, exactly as the
    reference does:
        cq.Workplane("XY").polyline(poly).close().revolve(360,(0,0,0),(1,0,0))
    """
    return (
        cq.Workplane("XY")
        .polyline([(float(x), float(y)) for x, y in poly])
        .close()
        .revolve(360.0, (0, 0, 0), (1, 0, 0))
        .val()
    )


def build_elastic_column(
    *,
    x_start: float,
    x_end: float,
    radius_fn,
    samples: int = 16,
    overlap_mm: float = 0.4,
) -> cq.Shape:
    """The INTEGRAL elastic column of one printed unit.

    The printed unit is not a bare shell: it carries a solid axial column
    of the same elastomer, and that column is the "elastic layer" that
    joins it to the next unit. In the author's own printed parts this is
    visible as the continuous rod running through the chain (the
    fabrication poster, step 3), and in the reference code the elastic
    layer is a separate quad per unit that is printed TOGETHER with the
    unit and touches it along the whole overlap.

    So the column is FUSED into the unit: the unit and the column are one
    monolithic printed part, which is what makes the arm's stiffness a
    property of the print rather than of an assembly.

    The column spans the unit's full axial extent, so consecutive units'
    columns meet exactly at the joint plane and the column is continuous
    over the whole arm. Its radius follows `radius_fn(x)`.
    """
    if x_end - x_start <= 1e-9:
        return None
    # The column OVERLAPS its neighbours. Without this, two columns
    # meet at a plane, share no volume, and the fuse of the segment
    # yields a compound of separate solids rather than one printable
    # solid. The overlap lies where the drum's shell has pinched away
    # to r = 0, so it does not collide with the neighbouring shell.
    x_start -= overlap_mm
    x_end += overlap_mm
    n = max(4, samples)
    xs = [x_start + (x_end - x_start) * i / n for i in range(n + 1)]
    # the column's profile is revolved about the axis: (x, r) with the
    # radius sampled at each station
    poly = [(x - x_start, max(1e-4, radius_fn(x))) for x in xs]
    # build it as a stack of cone frusta (a loft of many near-identical
    # circles fails in OCCT with "Courbes non jointives")
    parts = []
    for (xa, ra), (xb, rb) in zip(poly, poly[1:]):
        seg = [(0.0, 0.0), (xb - xa, 0.0), (xb - xa, rb), (0.0, ra)]
        # the frustum is built at the ORIGIN (the revolve is about +X), so
        # it has to be shifted by the station's absolute X
        parts.append(
            _revolve_about_x(seg).translate((x_start + xa, 0.0, 0.0))
        )
    solid = parts[0]
    for p in parts[1:]:
        solid = solid.fuse(p)
    return solid


def _outer_radius_at(poly: Sequence[tuple[float, float]], x: float) -> float:
    """The drum's OUTER radius at an axial station.

    The polygon's points are NOT sorted by x (the unit's outline goes
    around the quadrilateral), so the radius at a given x is the MAXIMUM
    y among the edges that bracket that x - which is exactly how
    `_unit_radial_profile` samples the profile in v28_design.py.
    """
    best = 0.0
    for j in range(len(poly)):
        ax, ay = poly[j]
        bx, by = poly[(j + 1) % len(poly)]
        if abs(bx - ax) < 1e-12:
            if abs(x - ax) < 1e-9:
                best = max(best, ay, by)
            continue
        lo, hi = (ax, bx) if ax < bx else (bx, ax)
        if lo - 1e-9 <= x <= hi + 1e-9:
            t = (x - ax) / (bx - ax)
            best = max(best, ay + t * (by - ay))
    return best


def _hollow_about_x(
    solid: cq.Shape,
    poly: Sequence[tuple[float, float]],
    wall_mm: float,
    core_radius_fn=None,
    core_overlap_mm: float = 0.4,
    apothem_fn=None,
    n_sides: int = 3,
) -> cq.Shape:
    """Hollow a revolved drum by cutting an inner surface of revolution.

    The inner surface is the outer surface shrunk by `wall_mm` in the
    radial direction, never below the axis.

    WHY THIS IS NEEDED AND THE REFERENCE DOES NOT DO IT:
    the author's own drums are solid (the reference arm measures 454 cm3,
    which matches the 168 cm3 of its root drum alone). A 1 m version of
    the same geometry is 2000 cm3 = 2.4 kg of TPU, which sinks in water
    and makes the arm unusable. The 1 m version therefore needs hollow
    drums. This is a deliberate departure from the reference, driven by
    the buoyancy requirement, and it is recorded as such.

    WHEN `core_radius_fn` IS GIVEN, the material inside that radius is
    KEPT. That material is the ELASTIC CORE COLUMN: the axial rod that
    joins the discrete units and carries the restoring moment. Without
    this, hollowing the drums would delete the elastic layer and leave
    the units joined by nothing.

    Only the annulus between the core column and the outer wall is
    removed, and only over the axial range where the outer wall is
    actually thick enough to leave a wall behind (r_outer - wall must
    exceed the core radius). Near the joint planes the drum pinches to
    r = 0, so the shell vanishes there anyway and the core column is
    left as the only material there: the core column and the shell are
    joined in the narrow band where they overlap, which makes the whole
    unit one monolithic printed solid.
    """
    if core_radius_fn is None:
        inner = [(x, max(0.0, r - wall_mm)) for x, r in poly]
        cutter = _revolve_about_x(inner)
        if cutter.isNull():
            return solid
        # A unit whose radius is not much larger than the wall cannot be
        # hollowed reliably: the inner surface degenerates and OCCT can
        # return a null or inverted shape. Keep those units solid.
        r_max = max(r for _x, r in poly)
        if r_max < 2.0 * wall_mm + 0.6:
            return solid
        try:
            out = solid.cut(cutter)
        except Exception:
            return solid
        if out is None or out.isNull():
            return solid
        vol = out.Volume()
        if vol <= 0.0:
            return solid
        return out

    # --- core-aware hollowing ------------------------------------------------
    eps = 0.08
    # The polygon's points are in boundary order, NOT sorted by x, so the
    # unit's extent has to be taken from the min and max, not from the
    # first and last point. (Taking poly[0] and poly[-1] silently built
    # the cutter over the wrong axial range, which is why the drums came
    # out nearly solid.)
    x0 = min(x for x, _r in poly)
    x1 = max(x for x, _r in poly)
    steps = max(8, len(poly))
    xs = [x0 + (x1 - x0) * i / steps for i in range(steps + 1)]
    valid = [
        x
        for x in xs
        if _outer_radius_at(poly, x) - wall_mm >= core_radius_fn(x) + eps
    ]
    if len(valid) < 2:
        # no room for a wall: keep the unit solid
        return solid
    xa, xb = valid[0], valid[-1]
    inner_xs = [x for x in xs if xa - 1e-9 <= x <= xb + 1e-9]
    if len(inner_xs) < 2:
        inner_xs = [xa, xb]
    # The cutter's inner surface goes slightly INSIDE the core column, so
    # the column and the shell overlap over a thin band. Without that
    # overlap the hollowed unit would be TWO DISJOINT SOLIDS (a column
    # floating inside a shell), which is not printable. The union is
    # still solid out to the core radius, so the bending stiffness is
    # unchanged.
    poly_pts = [
        (x, max(0.0, core_radius_fn(x) - core_overlap_mm)) for x in inner_xs
    ]
    poly_pts += [
        (x, _outer_radius_at(poly, x) - wall_mm) for x in reversed(inner_xs)
    ]
    try:
        cutter = _revolve_about_x(poly_pts)
    except Exception:
        return solid
    if cutter is None or cutter.isNull():
        return solid

    # --- make the void POLYGON-AWARE -------------------------------------
    # The outer boundary of the void must follow the polygon's flats,
    # not a circle. If it does not, the flat cutter (applied later, at
    # the full apothem) removes the wall in the flat sectors entirely
    # and the drum is left as three slivers at the corners.
    #
    # Cutting the void with the flats at (apothem - wall) leaves a wall
    # of thickness `wall` everywhere: between apothem-wall and apothem
    # at the flats, and between outer-wall and outer at the corners.
    if apothem_fn is not None:
        xa_v = min(x for x, _r in poly)
        xb_v = max(x for x, _r in poly)
        try:
            flat_cut = build_local_hex_flat(
                x0=xa_v,
                x1=xb_v,
                r0=max(0.0, _outer_radius_at(poly, xa_v) - wall_mm),
                r1=max(0.0, _outer_radius_at(poly, xb_v) - wall_mm),
                apothem0=apothem_fn(xa_v) - wall_mm,
                apothem1=apothem_fn(xb_v) - wall_mm,
                n_sides=n_sides,
                azimuth_deg=0.0,
            )
            if flat_cut is not None and not flat_cut.isNull():
                cutter = cutter.cut(flat_cut)
        except Exception:
            pass

    try:
        out = solid.cut(cutter)
    except Exception:
        return solid
    if out is None or out.isNull() or out.Volume() <= 0.0:
        return solid
    return out


def build_frustum(
    *,
    length: float,
    r0: float,
    r1: float,
    d0: float,
    d1: float,
    azimuth_deg: float,
) -> cq.Shape:
    """The reference's `_build_frustum_solid`: a straight cone whose axis
    runs from (x=0, y=r0) to (x=length, y=r1). `azimuth_deg` rotates it
    about the arm axis."""
    if length <= 1e-9:
        raise ValueError("degenerate frustum")
    p0 = cq.Vector(0.0, r0, 0.0)
    p1 = cq.Vector(length, r1, 0.0)
    direction = p1 - p0
    cone = cq.Solid.makeCone(
        d1 / 2.0, d0 / 2.0, direction.Length, p0, direction.normalized()
    )
    if abs(azimuth_deg) > 1e-9:
        cone = cone.rotate((0, 0, 0), (1, 0, 0), azimuth_deg)
    return cone


def build_cable3_flats(
    *,
    length: float,
    tip_radius: float,
    base_radius: float,
    n_cables: int = 3,
    cut_pos: float = 0.0,
    cut_size: float = 14.0,
    rho_tip: float,
    rho_root: float,
    hole_r_tip: float,
    hole_r_root: float,
    hole_margin: float = 0.3,
) -> cq.Shape:
    """The reference's `_build_cable3_cut_solid`.

    Shaves the outer surface towards an inscribed regular N-gon, with
    flats between adjacent cable holes. The apothem is clamped so the
    flats never come closer than `hole_margin` to a cable hole.
    """
    cos_step = math.cos(math.pi / n_cables)
    depth_frac = cut_size / 20.0  # 0..1 -> none .. inscribed N-gon
    a1 = max(0.0, min(0.50, cut_pos))
    x_start = 2.0 * a1 * length
    if x_start >= length - 1e-6:
        return None

    def body_r(x: float) -> float:
        return tip_radius + (base_radius - tip_radius) * (x / length)

    def apothem(x: float) -> float:
        h_want = body_r(x) * (1.0 - depth_frac * (1.0 - cos_step))
        h_safe = (
            (rho_tip + (rho_root - rho_tip) * (x / length)) * cos_step
            + (hole_r_tip + (hole_r_root - hole_r_tip) * (x / length))
            + hole_margin
        )
        return min(body_r(x), max(h_want, h_safe))

    h0 = apothem(x_start)
    h1 = apothem(length)
    slope = (h1 - h0) / (length - x_start)
    nx, ny = -slope, 1.0
    norm = math.hypot(nx, ny)
    nx, ny = nx / norm, ny / norm
    extent = max(length, base_radius, tip_radius) * 10.0

    plane_box = cq.Workplane("XY").box(
        extent, extent, extent, centered=(True, True, True)
    )
    gamma = math.degrees(math.atan2(-nx, ny))
    plane_box = plane_box.rotate((0, 0, 0), (0, 0, 1), gamma)
    plane_box = plane_box.translate(
        (x_start + nx * (extent / 2.0), h0 + ny * (extent / 2.0), 0.0)
    )
    x_len = (length * 1.1) - x_start
    slab = cq.Workplane("XY").box(
        x_len, extent, extent, centered=(True, True, True)
    )
    slab = slab.translate((x_start + x_len / 2.0, 0.0, 0.0))
    cutter0 = plane_box.intersect(slab)

    shapes = []
    for k in range(n_cables):
        phi = (k + 0.5) * 360.0 / n_cables
        shapes.append(cutter0.rotate((0, 0, 0), (1, 0, 0), phi).val())
    return cq.Compound.makeCompound(shapes)


def build_local_cable_hole(
    *,
    x0: float,
    x1: float,
    r_hole0: float,
    r_hole1: float,
    d_hole0: float,
    d_hole1: float,
    azimuth_deg: float,
) -> cq.Shape:
    """The cable hole cutter for ONE unit, built locally.

    The hole is a cone whose axis runs along the arm, from (x0, r_hole0)
    to (x1, r_hole1). Only the part inside this unit is built, so the
    cutter is a short cone rather than a full-length frustum.

    BUILDING THE CUTTER PER UNIT, rather than cutting the whole arm
    with one full-length cutter, is not just faster: a full-length
    frustum that starts at the TIP and runs to the ROOT has a radius
    that goes to zero at the tip, and OCCT's boolean operations on such
    a degenerate shape are what made the whole-arm build run for
    minutes and then die with a segmentation fault.
    """
    length = x1 - x0
    if length <= 1e-9:
        return None
    p0 = cq.Vector(x0, r_hole0, 0.0)
    p1 = cq.Vector(x1, r_hole1, 0.0)
    d = p1 - p0
    cone = cq.Solid.makeCone(
        d_hole1 / 2.0, d_hole0 / 2.0, d.Length, p0, d.normalized()
    )
    if abs(azimuth_deg) > 1e-9:
        cone = cone.rotate((0, 0, 0), (1, 0, 0), azimuth_deg)
    return cone


def build_local_hex_flat(
    *,
    x0: float,
    x1: float,
    r0: float,
    r1: float,
    apothem0: float,
    apothem1: float,
    n_sides: int,
    azimuth_deg: float,
    margin_mm: float = 0.4,
) -> cq.Shape:
    """The hexagonal flat cutter for ONE unit.

    The outer surface is shaved towards an inscribed regular N-gon: each
    flat is a plane tangent to the inscribed polygon, and the cutter is
    the half-space beyond that plane. The apothem is interpolated along
    the unit, so the flats follow the taper.

    `margin_mm` keeps the cutter clear of the unit's own ends, so the
    cutter's edges never coincide with the unit's end faces (a
    coincident-face boolean is the classic way to make OCCT produce a
    null or invalid shape).
    """
    length = x1 - x0
    if length <= 1e-9:
        return None
    slope = (apothem1 - apothem0) / length
    nx, ny = -slope, 1.0
    norm = math.hypot(nx, ny)
    nx, ny = nx / norm, ny / norm
    extent = max(length, r0, r1) * 10.0

    plane_box = cq.Workplane("XY").box(
        extent, extent, extent, centered=(True, True, True)
    )
    gamma = math.degrees(math.atan2(-nx, ny))
    plane_box = plane_box.rotate((0, 0, 0), (0, 0, 1), gamma)
    plane_box = plane_box.translate(
        (x0 + nx * (extent / 2.0), apothem0 + ny * (extent / 2.0), 0.0)
    )
    slab = cq.Workplane("XY").box(
        length, extent, extent, centered=(True, True, True)
    ).translate(((x0 + x1) / 2.0, 0.0, 0.0))
    cutter0 = plane_box.intersect(slab)
    if cutter0 is None or cutter0.val().isNull():
        return None
    shapes = []
    for k in range(n_sides):
        phi = (k + 0.5) * 360.0 / n_sides
        shapes.append(cutter0.rotate((0, 0, 0), (1, 0, 0), phi).val())
    return cq.Compound.makeCompound(shapes)


def build_dovetail_solid(
    *,
    half_base_mm: float,
    half_top_mm: float,
    height_mm: float,
    length_mm: float,
) -> cq.Shape:
    """A dovetail rail whose axis runs along +X (the arm axis).

    The cross-section is a trapezoid in the (radial Z, tangential Y)
    plane, widening towards the outside, so the rail cannot be pulled
    out radially. Built on the YZ workplane so that extruding goes
    along +X.
    """
    h = 0.5 * height_mm
    pts = [
        (-half_base_mm, -h),
        (half_base_mm, -h),
        (half_top_mm, h),
        (-half_top_mm, h),
    ]
    return (
        cq.Workplane("YZ")
        .polyline(pts)
        .close()
        .extrude(length_mm)
        .val()
    )


def build_core_splice(
    *,
    spigot_diameter_mm: float = 2.0,
    spigot_length_mm: float = 6.0,
    socket_clearance_mm: float = 0.25,
    key_depth_mm: float = 1.0,
) -> tuple[cq.Shape, cq.Shape]:
    """Build the male and female halves of a core splice.

    The arm's elastic core is the only thing joining the printed
    segments, so the segments are spliced ON THE CORE. The male half is
    a reduced-diameter spigot with a radial key; the female half is a
    socket with a keyway. The key stops the two segments twisting
    relative to each other, which would shear the core.

    The core's radius at the splice must be at least the spigot radius,
    so the splice is only placed at segment boundaries where the core is
    thick enough; this is checked by the caller.
    """
    r = spigot_diameter_mm / 2.0
    male = cq.Solid.makeCylinder(
        r, spigot_length_mm, cq.Vector(0, 0, 0), cq.Vector(1, 0, 0)
    )
    # the radial key
    key = cq.Solid.makeBox(
        key_depth_mm, 2.0 * r, 2.0 * r,
        cq.Vector(0, -r, -r),
    )
    male = male.fuse(key)

    female = cq.Solid.makeCylinder(
        r + socket_clearance_mm,
        spigot_length_mm + socket_clearance_mm,
        cq.Vector(0, 0, 0),
        cq.Vector(1, 0, 0),
    )
    return male, female


def build_hex_section_cut(
    *,
    length: float,
    tip_radius: float,
    base_radius: float,
    n_sides: int = 6,
    depth_frac: float = 0.7,
    rho_tip: float,
    rho_root: float,
    hole_r_tip: float,
    hole_r_root: float,
    hole_margin: float = 0.3,
) -> cq.Shape:
    """Shave the drum's outer surface towards an inscribed regular
    N-gon, with the flats BETWEEN the cable holes.

    This is the paper's own design decision for the 3-cable robot:
    "We further cut to reshape the cross-section for two purposes: 1) to
    reduce the overall inertia and 2) to increase the contact area when
    the robot grasps the object."

    The apothem is clamped so the flats never come closer than
    `hole_margin` to a cable hole, so the holes stay enclosed.
    """
    cos_step = math.cos(math.pi / n_sides)
    a1 = max(0.0, min(0.50, 0.0))  # the cut starts at the tip
    x_start = 2.0 * a1 * length
    if x_start >= length - 1e-6:
        return None

    def body_r(x: float) -> float:
        return tip_radius + (base_radius - tip_radius) * (x / length)

    def apothem(x: float) -> float:
        h_want = body_r(x) * (1.0 - depth_frac * (1.0 - cos_step))
        h_safe = (
            (rho_tip + (rho_root - rho_tip) * (x / length)) * cos_step
            + (hole_r_tip + (hole_r_root - hole_r_tip) * (x / length))
            + hole_margin
        )
        return min(body_r(x), max(h_want, h_safe))

    h0 = apothem(x_start)
    h1 = apothem(length)
    slope = (h1 - h0) / (length - x_start)
    nx, ny = -slope, 1.0
    norm = math.hypot(nx, ny)
    nx, ny = nx / norm, ny / norm
    extent = max(length, base_radius, tip_radius) * 10.0

    plane_box = cq.Workplane("XY").box(
        extent, extent, extent, centered=(True, True, True)
    )
    gamma = math.degrees(math.atan2(-nx, ny))
    plane_box = plane_box.rotate((0, 0, 0), (0, 0, 1), gamma)
    plane_box = plane_box.translate(
        (x_start + nx * (extent / 2.0), h0 + ny * (extent / 2.0), 0.0)
    )
    x_len = (length * 1.1) - x_start
    slab = cq.Workplane("XY").box(
        x_len, extent, extent, centered=(True, True, True)
    )
    slab = slab.translate((x_start + x_len / 2.0, 0.0, 0.0))
    cutter0 = plane_box.intersect(slab)

    shapes = []
    for k in range(n_sides):
        phi = (k + 0.5) * 360.0 / n_sides
        shapes.append(cutter0.rotate((0, 0, 0), (1, 0, 0), phi).val())
    return cq.Compound.makeCompound(shapes)


# ==========================================================================
@dataclass(frozen=True)
class V28Arm:
    arm2d: Arm2D
    layout: Layout
    unit_solids: tuple  # revolved drums, TIP first
    unit_bodies: tuple  # drums with holes and flats cut
    core_solids: tuple  # per-unit core segments
    fillers: tuple  # joint-filler spheres
    body: cq.Shape
    channel: object


def build_v28_arm(
    *,
    layout: Layout,
    cable_azimuths_deg: Sequence[float] = (0.0, 120.0, 240.0),
    cable_diameter_mm: float = 0.5,
    tip_hole_pos: float = 0.50,
    root_hole_pos: float = 0.90,
    tip_hole_diameter_mm: float = 1.4,
    root_hole_diameter_mm: float = 3.0,
    wall_thickness_mm: float = 0.0,
    flats: bool = True,
    hex_depth_frac: float = 0.7,
    core_form: str = "tapered",
    core_radius_mm: float = 1.2,
    core_radii: tuple = (),
    core_bore_radius_mm: float = 0.0,
    with_fillers: bool = True,
) -> V28Arm:
    """Build the whole arm: drums, cable holes, flats, core, joint fillers.

    `wall_thickness_mm` = 0 gives the author's solid drums. A non-zero
    value hollows them, which the 1 m version needs for buoyancy.
    """
    arm2d = build_arm_2d(
        a=layout.a,
        b=layout.b,
        dtheta_deg=layout.dtheta_deg,
        p=layout.p,
        elastic_percent=layout.elastic_percent,
        unit_count=layout.unit_count,
    )
    total = arm2d.robot_length_mm

    r_tip = tip_hole_pos * (arm2d.tip_size_mm / 2.0)
    r_root = root_hole_pos * (arm2d.base_size_mm / 2.0)
    n_cables = len(cable_azimuths_deg)
    cos_step = math.cos(math.pi / n_cables)

    def hole_centre_at(x: float) -> float:
        """The cable hole's centre radius at an axial station.

        THE ARM'S X AXIS RUNS FROM THE TIP (x = 0) TO THE ROOT
        (x = total). The hole sits at `tip_hole_pos` of the local drum
        radius at the tip and at `root_hole_pos` of it at the root, so
        the radius GROWS with x.

        This was previously interpolated in the opposite sense, which
        put the hole at 54 mm radius in the tip units - where the drum
        is only 2.5 mm - so the tip half of the cable ran in free air
        with nothing to restrain it, and the hole ran down the middle
        of the root drum, slicing through the elastic core column.
        Measured and fixed; see _diag2.py.
        """
        f = max(0.0, min(1.0, x / total))
        return r_tip + (r_root - r_tip) * f

    def hole_diameter_at(x: float) -> float:
        """The cable hole's diameter: small at the tip, large at the root."""
        f = max(0.0, min(1.0, x / total))
        return tip_hole_diameter_mm + (
            root_hole_diameter_mm - tip_hole_diameter_mm
        ) * f


    # --- drums ------------------------------------------------------------
    # The elastic core column must survive hollowing: it is the material
    # that joins the units and carries the restoring moment. So when a
    # core profile is known, the hollowing cutter stops at the core's
    # radius instead of at the axis, and the core column is left as part
    # of the printed unit.
    core_samples_for_hollow = (
        _core_radius_samples(arm2d, core_radii) if core_radii else []
    )

    def core_radius_at_x(x: float) -> float:
        if core_form == "cylinder":
            return core_radius_mm
        if not core_samples_for_hollow:
            return 0.0
        return _interp_core_radius(core_samples_for_hollow, x)

    def apothem_at(x: float) -> float:
        """The hexagonal flat's apothem, clamped so the flat never comes
        closer than the hole margin to a cable hole."""
        f = max(0.0, min(1.0, x / total))
        body_r = (
            arm2d.tip_size_mm / 2.0
            + (arm2d.base_size_mm / 2.0 - arm2d.tip_size_mm / 2.0) * f
        )
        h_want = body_r * (1.0 - hex_depth_frac * (1.0 - cos_step))
        h_safe = (
            hole_centre_at(x) * cos_step
            + hole_diameter_at(x) / 2.0
            + 0.3
        )
        return min(body_r, max(h_want, h_safe))

    if wall_thickness_mm > 0:
        unit_solids = [
            _hollow_about_x(
                _revolve_about_x(u.poly),
                u.poly,
                wall_thickness_mm,
                core_radius_fn=core_radius_at_x,
                apothem_fn=apothem_at,
                n_sides=n_cables,
            )
            for u in arm2d.units
        ]
    else:
        unit_solids = [_revolve_about_x(u.poly) for u in arm2d.units]

    # --- cable holes and flats, cut LOCALLY per unit ----------------------
    #
    # The paper's own cross-section reshaping for the 3-cable robot:
    # "We further cut to reshape the cross-section for two purposes:
    # 1) to reduce the overall inertia and 2) to increase the contact
    # area when the robot grasps the object."
    #
    # The cutters are built per unit rather than once for the whole arm.
    # A full-length frustum that starts at the tip has a radius of zero
    # there, and OCCT's booleans on such a degenerate shape are what
    # made the whole-arm build take minutes and then die with a
    # segmentation fault. A local cone per unit is well conditioned,
    # and it is also what the geometry actually is: the hole is a
    # straight generatrix, so it is a cone whose axis is the arm's axis.
    unit_bodies = []
    rod_bore = None
    if core_form in ("tapered", "cylinder") and core_bore_radius_mm > 0.0:
        rod_bore = (
            cq.Workplane("XY")
            .circle(core_bore_radius_mm)
            .extrude(total * 1.2)
            .val()
            .rotate((0, 0, 0), (0, 1, 0), 90.0)
            .translate((total * 0.1, 0.0, 0.0))
        )

    for u, solid in zip(arm2d.units, unit_solids):
        body = solid
        # the cable holes
        for az in cable_azimuths_deg:
            cutter = build_local_cable_hole(
                x0=u.x_start,
                x1=u.x_end,
                r_hole0=hole_centre_at(u.x_start),
                r_hole1=hole_centre_at(u.x_end),
                d_hole0=hole_diameter_at(u.x_start),
                d_hole1=hole_diameter_at(u.x_end),
                azimuth_deg=az,
            )
            if cutter is None:
                continue
            try:
                out = body.cut(cutter)
            except Exception:
                out = None
            if out is not None and not out.isNull():
                body = out
        # the outer flats
        if flats:
            flat = build_local_hex_flat(
                x0=u.x_start,
                x1=u.x_end,
                r0=_outer_radius_at(u.poly, u.x_start),
                r1=_outer_radius_at(u.poly, u.x_end),
                apothem0=apothem_at(u.x_start),
                apothem1=apothem_at(u.x_end),
                n_sides=n_cables,
                azimuth_deg=0.0,
            )
            if flat is not None:
                try:
                    out = body.cut(flat)
                except Exception:
                    out = None
                if out is not None and not out.isNull():
                    body = out
        if rod_bore is not None:
            try:
                out = body.cut(rod_bore)
            except Exception:
                out = None
            if out is not None and not out.isNull():
                body = out
        unit_bodies.append(body)

    # --- the integral elastic column --------------------------------------
    # Each printed unit carries a solid axial column of elastic material
    # that is FUSED into it. Consecutive units' columns meet exactly at
    # the joint plane, so the column is continuous along the whole arm:
    # that column IS the elastic layer, and it is what carries the
    # restoring moment and makes the arm curl back when the cable is
    # released.
    #
    # The column is fused in AFTER the holes and flats are cut, so the
    # column's own surface is not shaved by the flat cutter and the
    # column is not interrupted by the cable hole near the axis.
    for i, (u, body) in enumerate(zip(arm2d.units, unit_bodies)):
        col = build_elastic_column(
            x_start=u.x_start,
            x_end=u.x_end,
            radius_fn=core_radius_at_x,
        )
        if col is None:
            continue
        try:
            fused = body.fuse(col)
            if fused is not None and not fused.isNull() and fused.Volume() > 0:
                unit_bodies[i] = fused
        except Exception:
            pass

    # --- elastic core -----------------------------------------------------
    # The 1 m robot uses a CYLINDRIC central axis (paper Fig.5B), not the
    # reference's cone. The cone is kept available for comparison, and
    # for the small robot the reference was actually tuned for.
    core_quads = split_core_per_unit(arm2d)
    # The elastic layer is INTEGRAL with the printed unit (it is fused
    # into `unit_bodies` below), so there is no separate per-unit core
    # solid to report; the column is already counted in the unit volume.
    core_solids = [None] * len(arm2d.units)

    # --- joint fillers ----------------------------------------------------
    # A sphere at each joint plane, with the radius of the elastic core
    # there. When the joint rotates, the two core segments' end faces
    # open a wedge; the sphere plugs it. For the cylindrical core the
    # filler radius is simply the core radius.
    fillers = []
    core_samples = (
        _core_radius_samples(arm2d, core_radii)
        if core_form == "tapered"
        else []
    )
    for j in range(len(arm2d.units) - 1):
        if core_form == "cylinder":
            r = core_radius_mm
        elif core_form == "tapered":
            # the filler plugs the wedge that opens when the joint
            # rotates; its radius is the core radius at that plane
            r = _interp_core_radius(core_samples, arm2d.units[j].x_end)
        else:
            quad = core_quads[j]
            r = max(abs(y) for _x, y in quad) if quad is not None else 0.0
        if r < 1e-9:
            fillers.append(None)
            continue
        x_e = arm2d.units[j].x_end
        fillers.append(
            cq.Workplane("XY").sphere(r).translate((x_e, 0.0, 0.0)).val()
        )

    channel = build_cable_channel(
        layout,
        cable_diameter_mm=cable_diameter_mm,
        tip_fraction=tip_hole_pos,
        root_fraction=root_hole_pos,
        tip_hole_diameter_mm=tip_hole_diameter_mm,
        root_hole_diameter_mm=root_hole_diameter_mm,
    )

    parts = list(unit_bodies)
    parts += [c for c in core_solids if c is not None]
    if with_fillers:
        parts += [f for f in fillers if f is not None]
    body = cq.Compound.makeCompound(parts)

    return V28Arm(
        arm2d=arm2d,
        layout=layout,
        unit_solids=tuple(unit_solids),
        unit_bodies=tuple(unit_bodies),
        core_solids=tuple(core_solids),
        fillers=tuple(fillers),
        body=body,
        channel=channel,
    )


# ==========================================================================
def check_cable_path(arm: V28Arm, *, samples_per_unit: int = 8) -> dict:
    """Report how the cable hole relates to the drum material.

    Because the drum pinches to r = 0 at each joint plane, the hole is
    necessarily OPEN (no surrounding material) near the joints and
    enclosed only in the middle of the unit. This function measures
    exactly where the hole is enclosed and where it is open, which is
    the number that decides how the cable is guided.
    """
    arm2d = arm.arm2d
    total = arm2d.robot_length_mm
    r_tip = 0.50 * (arm2d.tip_size_mm / 2.0)
    r_root = 0.90 * (arm2d.base_size_mm / 2.0)
    d_tip, d_root = 1.4, 3.0

    enclosed = 0
    open_st = 0
    total_st = 0
    rows = []
    for u in arm2d.units:
        poly = sorted(u.poly, key=lambda p: p[0])
        for i in range(samples_per_unit + 1):
            x = u.x_start + (u.x_end - u.x_start) * i / samples_per_unit
            f = min(1.0, max(0.0, x / total))
            r_hole = r_tip + (r_root - r_tip) * f
            d = d_tip + (d_root - d_tip) * f
            best = 0.0
            for j in range(len(poly)):
                ax, ay = poly[j]
                bx, by = poly[(j + 1) % len(poly)]
                if abs(bx - ax) < 1e-12:
                    continue
                lo, hi = (ax, bx) if ax < bx else (bx, ax)
                if lo - 1e-9 <= x <= hi + 1e-9:
                    t = (x - ax) / (bx - ax)
                    best = max(best, ay + t * (by - ay))
            total_st += 1
            covered = (r_hole - d / 2.0 >= 0.0) and (r_hole + d / 2.0 <= best + 1e-9)
            if covered:
                enclosed += 1
            else:
                open_st += 1
            rows.append(
                {
                    "unit": u.index,
                    "x_mm": round(x, 2),
                    "r_unit": round(best, 3),
                    "r_hole": round(r_hole, 3),
                    "enclosed": covered,
                }
            )
    return {
        "total_stations": total_st,
        "enclosed_stations": enclosed,
        "open_stations": open_st,
        "enclosed_fraction": round(enclosed / total_st, 3) if total_st else None,
        "note": (
            "the drum pinches to r=0 at each joint plane, so the hole is "
            "open there by design; the cable passes through the joint "
            "gaps and is only guided inside the units"
        ),
        "rows": rows,
    }


def measure_arm(arm: V28Arm) -> dict:
    """Measure the built solids: volumes, radii, and the joint gaps."""
    arm2d = arm.arm2d
    units = arm2d.units
    volumes = [u.Volume() for u in arm.unit_bodies]
    core_volumes = [
        (c.Volume() if c is not None else 0.0) for c in arm.core_solids
    ]
    filler_volumes = [
        (f.Volume() if f is not None else 0.0) for f in arm.fillers
    ]
    total_volume = sum(volumes) + sum(core_volumes) + sum(filler_volumes)

    gaps = []
    for j in range(len(units) - 1):
        gaps.append(units[j + 1].x_start - units[j].x_end)

    return {
        "unit_count": len(units),
        "robot_length_mm": round(arm2d.robot_length_mm, 3),
        "base_size_mm_diameter": round(arm2d.base_size_mm, 4),
        "tip_size_mm_diameter": round(arm2d.tip_size_mm, 4),
        "root_drum_radius_mm": round(arm2d.base_size_mm / 2.0, 4),
        "tip_drum_radius_mm": round(arm2d.tip_size_mm / 2.0, 4),
        "core_radius_tip_mm": round(arm2d.core_radius_tip_mm, 4),
        "core_radius_root_mm": round(arm2d.core_radius_root_mm, 4),
        "taper_deg": round(arm2d.taper_deg, 4),
        "unit_volume_mm3": [round(v, 2) for v in volumes],
        "core_volume_mm3": [round(v, 3) for v in core_volumes],
        "filler_volume_mm3": [round(v, 3) for v in filler_volumes],
        "total_volume_mm3": round(total_volume, 1),
        "mass_kg_tpu": round(total_volume * 1e-9 * 1200.0, 4),
        "displaced_litre": round(total_volume * 1e-9, 5),
        "joint_gap_mm": {
            "min": round(min(gaps), 5) if gaps else None,
            "max": round(max(gaps), 5) if gaps else None,
        },
        "unit_length_mm": {
            "root": round(units[-1].x_end - units[-1].x_start, 4),
            "tip": round(units[0].x_end - units[0].x_start, 4),
        },
    }
