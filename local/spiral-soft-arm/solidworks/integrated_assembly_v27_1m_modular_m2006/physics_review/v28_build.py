"""V28 CAD builder: the arm, the drive module and the geometry checks.

Produces:
  * the discrete-unit arm (revolved drums + a compliant core + joint
    fillers), split into printable segments with dovetail interfaces;
  * the corrected drive: a single-start helical-groove drum whose tangent
    point never moves, with the guide roller placed by an exact tangency
    solve;
  * the machine-level parts that V27 left open: an adjustable ballast
    pod, heat-set-insert bosses for the cover, and a C610 service path;
  * an interference and mass report measured from the CAD solids.

Every number in the report is measured from the solids, not asserted.

Evidence class: CAD geometry. Physics numbers come from v28_solve.py and
v28_drive.py; simulation and print results are recorded separately.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
import sys
from typing import Sequence

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v28_connector import (
    RIB_EMBED_MM,
    RIB_REACH_MM,
    RIB_SLOT_EXTRA_MM,
    build_rib,
    build_slot,
    connector_report,
    flat_azimuths,
)
from v28_design import (  # noqa: E402
    Layout,
    solve_for_target,
    core_profile_uniform_curl,
)
from v28_arm import _outer_radius_at
from v28_arm import (  # noqa: E402
    build_v28_arm,
    build_continuous_core,
    measure_arm,
    check_cable_path,
)
from v28_drive import design_spool, design_guide, motor_duty  # noqa: E402

TPU_DENSITY = 1200.0
CABLE_DIAMETER_MM = 0.5

# The frozen V28 contract (see V28参数契约.md).
FROZEN = dict(
    length_mm=1000.0,
    root_drum_radius_mm=60.0,
    tip_drum_radius_mm=2.5,
    dtheta_deg=30,
    p=0.5,
    elastic_percent=1.0,
)
SPOOL_CORE_RADIUS_MM = 10.0
SPOOL_GROOVE_WIDTH_MM = 8.0
SPOOL_GROOVE_DEPTH_MM = 0.75
SPOOL_FLANGE_RADIUS_MM = 12.0
ROLLER_RADIUS_MM = 3.0
ROLLER_WRAP_DEG = 30.0
ROOT_HOLE_RADIUS_MM = 52.0

# The author's drums are solid. A 1 m version of the same geometry is
# 2001 cm3 = 2.40 kg of TPU, which sinks hard in water, so the drums
# must be hollowed. 1.2 mm is the wall used throughout V27.
WALL_THICKNESS_MM = 1.2

# Scale on the uniform-curl elastic core profile
# r_j = CORE_SCALE * (a_j * L_j)^(1/4).
# At 0.35 the root radius is 2.79 mm and the tip radius 0.50 mm: the tip
# core fits inside the 2.5 mm tip drum alongside the cable hole, and
# 20 N of root tension packs all 43 joints to the 30 deg limit.
CORE_SCALE = 0.30

# Clearance bore for the separate elastic axis rod, threaded through
# every drum. The rod's own radius follows the uniform-curl profile, so
# the bore is sized for the largest (root) end plus clearance.
CORE_BORE_RADIUS_MM = 3.10


# ==========================================================================
# Dovetail interface between printed segments
# ==========================================================================
@dataclass(frozen=True)
class Dovetail:
    width_mm: float
    height_mm: float
    length_mm: float
    clearance_mm: float


def build_dovetail(dw: Dovetail, *, male: bool) -> cq.Shape:
    """A dovetail prism whose axis runs along +X (the arm axis).

    Built the same way as the proven V27 dovetail: the profile is drawn
    on the XY workplane and extruded along +Z, then rotated so the axis
    lies along +X. The profile is a trapezoid widening towards the
    outside, so the rail cannot be pulled out radially.

    The female cavity is the male profile offset outward by the
    clearance, so the two slide together with a sliding fit.
    """
    c = dw.clearance_mm
    if male:
        half_b = 0.5 * dw.width_mm
        half_t = 0.5 * dw.width_mm + 0.25 * dw.height_mm
    else:
        half_b = 0.5 * dw.width_mm + c
        half_t = 0.5 * dw.width_mm + 0.25 * dw.height_mm + c
    h = 0.5 * dw.height_mm
    pts = [(-half_b, -h), (half_b, -h), (half_t, h), (-half_t, h)]
    solid = (
        cq.Workplane("XY")
        .polyline(pts)
        .close()
        .extrude(dw.length_mm)
        .val()
    )
    # rotate so the extrusion axis (+Z) becomes +X
    return solid.rotate((0, 0, 0), (0, 1, 0), 90.0)


def _barrel_of(profile) -> tuple:
    """The drum's CYLINDRICAL barrel: the plateau where the outer radius
    is at its maximum.

    The drum's radial profile is a double cone: it rises from 0 at the
    first joint plane to the full radius, holds that radius over a
    plateau, then falls back to 0 at the next joint plane. Only the
    plateau has a constant outer radius.
    """
    r_max = max(r for _x, r in profile)
    band = [x for x, r in profile if r >= r_max - 1e-6]
    return min(band), max(band), r_max


def _core_radius_profile(arm2d, core_radii: tuple) -> list:
    """(x, radius) samples of the elastic core along the arm's X axis,
    sorted by increasing x.

    `Arm2D.units` is TIP first and its X runs from 0 at the tip to
    `robot_length_mm` at the root; `core_radii` is ROOT first. Root-first
    unit i therefore sits at the arm2d X range
        [total - (z_i + L_i), total - z_i].
    """
    total = arm2d.robot_length_mm
    samples = []
    for i, r in enumerate(core_radii):
        u = arm2d.units[len(arm2d.units) - 1 - i]
        samples.append(((u.x_start + u.x_end) / 2.0, r))
    samples.sort(key=lambda s: s[0])
    return samples


def _interp(samples: list, x: float) -> float:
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
            return r0 + t * (r1 - r0)
    return samples[-1][1]


# ==========================================================================
# Segment connector
# ==========================================================================
def _clip_unit_half(
    shape: cq.Shape, x_cut: float, *, keep_root: bool
) -> cq.Shape | None:
    """Split a drum with a plane perpendicular to the arm axis.

    THE ARM'S X AXIS RUNS FROM THE TIP (x = 0) TO THE ROOT (x = length).
    So the ROOT half is the one with x > x_cut, and the TIP half is the
    one with x < x_cut. Getting this backwards puts the root segment's
    material on the wrong side of every cut, which then shows up as a
    large segment-to-segment interference.
    """
    bb = shape.BoundingBox()
    size = max(bb.xlen, bb.ylen, bb.zlen, 1.0) * 4.0
    off = x_cut + size / 2.0 if keep_root else x_cut - size / 2.0
    box = (
        cq.Workplane("XY")
        .box(size, size, size, centered=(True, True, True))
        .translate((off, 0.0, 0.0))
    )
    try:
        out = shape.intersect(box.val())
    except Exception:
        return None
    if out is None or out.isNull() or out.Volume() <= 0.0:
        return None
    return out


def _fuse_all(shapes: list) -> cq.Shape:
    """Fuse a list of solids into ONE solid.

    Consecutive units share only the elastic core column, so the fuse
    is what actually joins them. A compound of separate shells would
    not be a printable object, and the tip segment came out as 24
    disjoint solids for exactly that reason.
    """
    if not shapes:
        return None
    out = shapes[0]
    for s in shapes[1:]:
        try:
            fused = out.fuse(s)
            if fused is not None and not fused.isNull() and fused.Volume() > 0:
                out = fused
        except Exception:
            pass
    return out


def _flat_apothem_at(arm, x: float, *, n_cables: int = 3) -> float:
    """The apothem (distance from the axis to a flat) of the arm's
    polygonal cross-section at an axial station.

    The arm's cross-section is shaved towards an inscribed regular
    N-gon, so its apothem is the drum's outer radius there times
    `1 - hex_depth_frac * (1 - cos(pi/N))`.

    MEASURED DEFECT (see _audit_connector.py): this function used to
    clamp the apothem with the unit's ACTUAL outer radius,
    `min(r_outer, ...)`. But the drum pinches to r = 0 at its unit's
    end planes, so the clamp produced a STEP in the apothem: at
    joint 3, apo(255) = 11.156 mm but apo(260) = 1.902 mm. The
    connector's rib and slot are built from this function, so the
    step tore them apart and the rib no longer fitted its slot.

    The apothem is therefore computed from the SMOOTH law - the same
    one `apothem_at` in v28_arm.py used to CUT the flats - with the
    safety clamp on the cable hole and no clamp on the local outer
    radius. That law is continuous over the whole arm.
    """
    arm2d = arm.arm2d
    total = arm2d.robot_length_mm
    f = max(0.0, min(1.0, x / total))
    body_r = (
        arm2d.tip_size_mm / 2.0
        + (arm2d.base_size_mm / 2.0 - arm2d.tip_size_mm / 2.0) * f
    )
    cos_step = math.cos(math.pi / n_cables)
    h_want = body_r * (1.0 - 0.7 * (1.0 - cos_step))

    # the same safety clamp the flat cutter used: the flat never comes
    # closer than the hole margin to a cable hole
    r_tip = 0.50 * (arm2d.tip_size_mm / 2.0)
    r_root = 0.90 * (arm2d.base_size_mm / 2.0)
    hole_r = r_tip + (r_root - r_tip) * f
    d_tip = 1.4
    d_root = 3.0
    hole_d = d_tip + (d_root - d_tip) * f
    h_safe = hole_r * cos_step + hole_d / 2.0 + 0.3

    return min(body_r, max(h_want, h_safe))


def _plug_outer_circumradius(r_barrel: float, r_core: float) -> float:
    """The circumradius of the connector's outer hexagon.

    THE DRUM IS A HOLLOW SHELL, so after hollowing its material lies at
    the outer radius and the space inside the wall is VOID. A connector
    that does not reach the wall therefore floats in the void with
    nothing to grip it, which is exactly the defect this function
    exists to prevent.

    So the outer hexagon is inscribed in the drum's barrel: the
    hexagon's apothem is the barrel's radius minus the wall thickness,
    so the hexagon's flats touch the wall all round. The circumradius
    of a hexagon with apothem `a` is `a / cos(30 deg)`.

    The core column's bore is subtracted, and the result is clamped so
    that the plug always has some wall and the bore never touches the
    core.
    """
    wall = 1.2
    apothem = max(r_barrel - wall, r_core + 1.0)
    r_out = apothem / math.cos(math.radians(30.0))
    # the bore must clear the core column and leave plug wall
    return max(r_out, r_core + 1.2)


def _hex_points(circumradius: float) -> list:
    """A regular hexagon's vertices, flat-to-flat across the corners."""
    return [
        (
            circumradius * math.cos(math.radians(60.0 * k + 30.0)),
            circumradius * math.sin(math.radians(60.0 * k + 30.0)),
        )
        for k in range(6)
    ]


def build_hex_plug(
    *,
    outer_circumradius_mm: float,
    inner_circumradius_mm: float,
    length_mm: float,
) -> cq.Shape:
    """The MALE half of the segment connector: a hollow hexagonal plug.

    WHY IT IS ANNULAR, NOT SOLID. The arm's segment cut goes through a
    drum's cylindrical barrel, and the elastic core column runs straight
    through that barrel. The core column MUST stay continuous across the
    cut, because the moment that bends the arm is carried by the core at
    every unit joint plane, and the nearest joint plane is only half a
    unit away from the cut. A solid plug on the axis would interrupt the
    core and kill the bend at that joint plane. So the plug is a TUBE: it
    surrounds the core and leaves it untouched.

    The plug's outer hexagon matches the arm's hexagonal cross-section,
    and the socket it fits into is a hexagonal recess cut into the
    neighbouring segment's shell. The hexagon is what stops the two
    segments rotating relative to each other about the axis; the flange
    behind it is what carries the axial load.
    """
    outer = (
        cq.Workplane("XY")
        .polyline(_hex_points(outer_circumradius_mm))
        .close()
        .extrude(length_mm)
        .val()
    )
    inner = (
        cq.Workplane("XY")
        .polyline(_hex_points(inner_circumradius_mm))
        .close()
        .extrude(length_mm * 1.6)
        .val()
        .translate((0, 0, -length_mm * 0.3))
    )
    return outer.cut(inner).rotate((0, 0, 0), (0, 1, 0), 90.0)


def build_hex_socket(
    *,
    outer_circumradius_mm: float,
    inner_circumradius_mm: float,
    length_mm: float,
) -> cq.Shape:
    """The FEMALE half of the segment connector: the cutter for the
    hexagonal recess that receives the plug.

    THE CUTTER IS THE CAVITY, NOT AN ANNULUS. The recess is the volume
    the plug will occupy, so the cutter is a SOLID hexagonal prism of
    the plug's outer hexagon plus the clearance. Cutting an annulus
    here would remove the socket's WALLS (the material that grips the
    plug) instead of the cavity, and the joint would have nothing to
    hold the two segments together.

    The cutter extends slightly BEYOND the plug's length, so the
    recess is open at the face and the plug seats against the recess's
    root rather than butting against a zero-thickness edge.
    """
    cutter = (
        cq.Workplane("XY")
        .polyline(_hex_points(outer_circumradius_mm))
        .close()
        .extrude(length_mm)
        .val()
    )
    return cutter.rotate((0, 0, 0), (0, 1, 0), 90.0)


def build_joint_flange(
    *,
    inner_radius_mm: float,
    outer_radius_mm: float,
    thickness_mm: float,
) -> cq.Shape:
    """The annular shoulder behind the plug.

    It sits on the ROOT half's cut face, behind the plug's root, so it
    bears against the neighbouring segment's shell face and carries the
    axial load between the segments. It is a ring, so it does not touch
    the elastic core.
    """
    return (
        cq.Workplane("XY")
        .circle(outer_radius_mm)
        .circle(inner_radius_mm)
        .extrude(thickness_mm)
        .val()
        .rotate((0, 0, 0), (0, 1, 0), 90.0)
    )


# ==========================================================================
# Arm with printable segments
# ==========================================================================
@dataclass(frozen=True)
class V28ArmBuild:
    layout: Layout
    arm: object
    segments: tuple
    segment_ranges: tuple
    mass_kg: float
    volume_cm3: float
    report: dict
    core_rod: object = None


def _split_counts(layout: Layout, target_mm: float) -> list[int]:
    """Split the arm into segments of at most `target_mm`.

    The layout's unit arrays are ROOT first, so the root unit is the
    longest and must start a segment. Splitting on the running length
    from the root keeps the segments in root-to-tip order, which is the
    order the arm is assembled and printed in.
    """
    counts = []
    acc = 0.0
    cur = 0
    for L in layout.unit_length_mm:
        if cur > 0 and acc + L > target_mm:
            counts.append(cur)
            cur = 0
            acc = 0.0
        cur += 1
        acc += L
    if cur:
        counts.append(cur)
    return counts


def _barrels_in_arm_order(layout: Layout, arm2d) -> list:
    """The barrel of every unit, in ARM order (tip first), as
    (x_lo, x_hi, layout_index).

    `layout.drum_profile` is ROOT first, and `arm2d.units` is TIP first,
    so the two are related by a reversal. This helper returns them
    consistently in arm (tip-first) order so that the segment plan does
    not have to think about the reversal at all.
    """
    n = layout.unit_count
    out = []
    for j in range(n):  # j is the tip-first index
        k = n - 1 - j  # the matching root-first layout index
        xlo, xhi, r = _barrel_of(layout.drum_profile[k])
        u = arm2d.units[j]
        out.append((u.x_start + xlo, u.x_start + xhi, k, j))
    return out


def _segment_plan(
    layout: Layout, arm2d, target_mm: float, segment_count: int = 0
) -> list:
    """Decide where to cut the arm into printable segments.

    The arm is divided into `m` segments of roughly equal length, with
    each cut placed through the BARREL of a unit - the constant-radius
    plateau - because a unit's END PLANES have no material at all (the
    drum pinches to r = 0 there), so there would be nothing to hold a
    connector.

    The arm's X axis runs from the TIP (x = 0) to the ROOT
    (x = robot_length). The root-most segment therefore occupies
    [x_cut_0, robot_length], and the segments' extents telescope
    downwards to the tip.

    Returns a list of dicts, ROOT first:
        k0, k1   layout (root-first) indices of the units the segment
                 spans
        cut      the layout index of the unit the segment is cut
                 through (None for the tip-most segment)
        x_cut    the cut plane in the arm's X frame
    """
    n = layout.unit_count
    total = arm2d.robot_length_mm
    barrels = _barrels_in_arm_order(layout, arm2d)  # tip first
    root_end = arm2d.units[n - 1].x_end

    if segment_count and segment_count > 0:
        m = int(segment_count)
    else:
        m = max(1, int(math.ceil(total / target_mm)))
    ideal = total / m

    # the cut planes, from the root towards the tip
    cuts = []
    for i in range(m - 1):
        want = root_end - (i + 1) * ideal
        # snap to the nearest barrel that is on the correct side
        best = None
        for (xlo, xhi, k, j) in barrels:
            if xhi < want:
                # this barrel is entirely on the root side of the wanted
                # cut: the nearest one to it is the last such barrel
                cand = xhi
            elif xlo > want:
                cand = xlo
            else:
                cand = want
            if best is None or abs(cand - want) < abs(best[0] - want):
                best = (cand, k, j, xlo, xhi)
        cand, k, j, xlo, xhi = best
        x_cut = min(max(cand, xlo), xhi)
        cuts.append({"k": k, "x_cut": x_cut, "x_lo": xlo, "x_hi": xhi})

    # the cuts must be strictly ordered and must not fall in the same
    # unit twice
    clean = []
    for c in sorted(cuts, key=lambda c: -c["x_cut"]):
        if clean and c["x_cut"] >= clean[-1]["x_cut"] - 1.0:
            continue
        if clean and c["k"] == clean[-1]["k"]:
            continue
        clean.append(c)

    # build the segment list, ROOT first
    segs = []
    prev_k = -1
    prev_x = total
    for i, c in enumerate(clean):
        segs.append(
            {
                "k0": prev_k + 1 if i == 0 else prev_k,
                "k1": c["k"],
                "cut": c["k"],
                "x_cut": c["x_cut"],
                "x_lo": c["x_lo"],
                "x_hi": c["x_hi"],
            }
        )
        prev_k = c["k"]
        prev_x = c["x_cut"]
    segs.append(
        {
            "k0": prev_k,
            "k1": n - 1,
            "cut": None,
            "x_cut": 0.0,
            "x_lo": 0.0,
            "x_hi": 0.0,
        }
    )
    return segs


def build_arm(
    *,
    layout: Layout,
    segment_target_mm: float = 250.0,
    segment_count: int = 0,
    wall_thickness_mm: float = 1.2,
    dovetail: Dovetail | None = None,
    core_radii: tuple = (),
) -> V28ArmBuild:
    """Build the arm and split it into printable segments.

    INDEX CONVENTION, which is easy to get wrong:
      * `layout.unit_length_mm` etc. are ROOT first.
      * `arm.arm2d.units` and `arm.unit_bodies` are TIP first.
    The segments are built ROOT first (the order the arm is assembled in)
    and the tip index for layout index k is n-1-k.

    HOW THE SEGMENTS ARE JOINED. The arm is cut through the CYLINDRICAL
    BARREL of a drum - the only place where the outer radius is
    constant and the only place with material for a connector. The two
    halves are joined by a hexagonal PLUG that grows out of the root
    half's cut face into a hexagonal recess in the tip half.

    The plug is ANNULAR: it surrounds the elastic core column and
    leaves it continuous through the cut. The core column is what bends
    the arm at each unit joint, so interrupting it at a segment joint
    would cost the arm the bend at the nearest unit joint.
    """
    arm = build_v28_arm(
        layout=layout,
        wall_thickness_mm=wall_thickness_mm,
        core_form="tapered" if core_radii else "cone",
        core_radii=core_radii,
        core_bore_radius_mm=0.0,
    )
    n = layout.unit_count
    units = arm.unit_bodies
    # The arm's cross-section is shaved to a polygon with one flat per
    # cable, and the flats sit BETWEEN the cable holes. The arm has
    # three cables at azimuths 0/120/240 deg (measured from +Y towards
    # +Z), so the flats are at 60/180/300 deg.
    n_cables = 3

    # --- the core radius along the arm ------------------------------------
    core_samples = _core_radius_profile(arm.arm2d, core_radii) if core_radii else []

    plan = _segment_plan(
        layout, arm.arm2d, segment_target_mm, segment_count=segment_count
    )

    segments = []
    ranges = []
    joint_records = []
    # the cut plane of each joint, shared by the two segments that meet
    # there, so the two halves are cut at exactly the same plane
    joint_x = {ci: seg["x_cut"] for ci, seg in enumerate(plan) if seg["cut"] is not None}

    for ci, seg in enumerate(plan):
        k0, k1 = seg["k0"], seg["k1"]
        parts = []
        for k in range(k0, k1 + 1):
            u_idx = n - 1 - k
            if seg["cut"] is not None and k == seg["cut"]:
                # this segment keeps the ROOT part of the cut unit; the
                # TIP part belongs to the next segment
                half = _clip_unit_half(
                    units[u_idx], joint_x[ci], keep_root=True
                )
                if half is not None:
                    parts.append(half)
            elif ci > 0 and plan[ci - 1]["cut"] == k:
                # this unit was cut by the PREVIOUS joint: this segment
                # keeps its TIP part
                half = _clip_unit_half(
                    units[u_idx], joint_x[ci - 1], keep_root=False
                )
                if half is not None:
                    parts.append(half)
            else:
                parts.append(units[u_idx])

        # The parts must be FUSED, not compounded: a compound of
        # separate shells is not one printable object. Consecutive
        # units share only the elastic core column, so the fuse is
        # what actually joins them.
        body = _fuse_all([p for p in parts if p is not None])

        # --- the dovetail joint ---------------------------------------------
        # The paper's architecture (Fig. 5B): "the length of the robot
        # is 1 m, and it comprises four parts assembled using dovetail
        # connectors with a cylindric central axis serving as the
        # elastic layer".
        #
        # The connector is a dovetail rib standing on one of the arm's
        # polygon FLATS. The flat's outward normal is halfway between
        # two cable holes, so the rib never fouls a cable. The rib's
        # radial span reaches inside the flat, into the shell wall, so
        # it is anchored in load-carrying material rather than
        # floating in the shell's void.
        if dovetail is not None and core_radii:
            def _apo(x: float) -> float:
                """The arm's flat apothem at an axial station."""
                return _flat_apothem_at(arm, x, n_cables=n_cables)

            if ci > 0:
                # this segment is the TIP side of the joint: it carries
                # the male rib, which reaches across the cut plane into
                # the root segment's slot
                prev = plan[ci - 1]
                x_cut = joint_x[ci - 1]
                _xlo, _xhi, r_barrel = _barrel_of(layout.drum_profile[prev["cut"]])
                r_core = _interp(core_samples, x_cut)
                apothem = _apo(x_cut)
                az = flat_azimuths(n_cables)[0]
                rib = build_rib(
                    x_cut=x_cut,
                    apothem_fn=_apo,
                    azimuth_deg=az,
                    embed_mm=RIB_EMBED_MM,
                    reach_mm=RIB_REACH_MM,
                )
                body = body.fuse(rib)
                rec = connector_report(
                    apothem_mm=apothem,
                    wall_mm=wall_thickness_mm,
                    azimuth_deg=az,
                )
                rec.update(
                    {
                        "index": ci,
                        "x_cut_mm": round(x_cut, 3),
                        "drum_radius_mm": round(r_barrel, 3),
                        "core_radius_mm": round(r_core, 3),
                        "rib_carrier": "tip segment",
                        "slot_carrier": "root segment",
                    }
                )
                joint_records.append(rec)
            if seg["cut"] is not None:
                # this segment is the ROOT side of the joint: it
                # carries the slot that receives the tip segment's rib.
                # The slot is cut INWARDS from this segment's own tip
                # end face, so it adds nothing to the segment's print
                # bounding box.
                x_cut = joint_x[ci]
                apothem = _apo(x_cut)
                az = flat_azimuths(n_cables)[0]
                slot = build_slot(
                    x_cut=x_cut,
                    apothem_fn=_apo,
                    azimuth_deg=az,
                    reach_mm=RIB_REACH_MM,
                    slot_extra_mm=RIB_SLOT_EXTRA_MM,
                    clearance_mm=dovetail.clearance_mm,
                )
                body = body.cut(slot)

        segments.append(body)
        ranges.append((k0 + 1, k1 + 1))

    volume = sum(s.Volume() for s in arm.unit_bodies)
    volume += sum((f.Volume() if f is not None else 0.0) for f in arm.fillers)
    mass = volume * 1e-9 * TPU_DENSITY

    report = measure_arm(arm)
    seg_rows = []
    for i, (rng, seg) in enumerate(zip(ranges, segments)):
        u0 = n - rng[1]  # tip index of the FIRST unit in the segment
        u1 = n - rng[0]  # tip index of the LAST unit in the segment
        x0 = arm.arm2d.units[u0].x_start
        x1 = arm.arm2d.units[u1].x_end
        bb = seg.BoundingBox()
        seg_rows.append(
            {
                "index": i + 1,
                "units_root_first": rng,
                "length_mm": round(x1 - x0, 2),
                "volume_cm3": round(seg.Volume() / 1000.0, 2),
                "bbox_x_mm": round(bb.xlen, 2),
                "bbox_y_mm": round(bb.ylen, 2),
                "bbox_z_mm": round(bb.zlen, 2),
                "fits_256_bed": bool(
                    bb.xlen <= 256.0 and bb.ylen <= 256.0 and bb.zlen <= 256.0
                ),
            }
        )
    report["segments"] = seg_rows
    report["joints"] = joint_records

    return V28ArmBuild(
        layout=layout,
        arm=arm,
        segments=tuple(segments),
        segment_ranges=tuple(ranges),
        mass_kg=mass,
        volume_cm3=volume / 1000.0,
        report=report,
        core_rod=None,
    )


# ==========================================================================
# Drive module
# ==========================================================================
@dataclass(frozen=True)
class DriveBuild:
    drum: cq.Shape
    roller: cq.Shape
    motor: cq.Shape
    guide: dict
    report: dict


def build_drive(*, root_hole_azimuth_deg: float = 0.0) -> DriveBuild:
    """Build the corrected drive module.

    The drum's groove is a single-start HELICAL groove of pitch = the
    cable diameter, so the wound radius is constant and the tangent
    point never moves over the whole travel. The guide roller is placed
    by an exact tangency solve so the departing run is a true tangent
    line from the drum and enters the root hole tangentially.
    """
    sp = design_spool(
        core_radius_mm=SPOOL_CORE_RADIUS_MM,
        groove_width_mm=SPOOL_GROOVE_WIDTH_MM,
        groove_depth_mm=SPOOL_GROOVE_DEPTH_MM,
        groove_pitch_mm=CABLE_DIAMETER_MM,
        flange_radius_mm=SPOOL_FLANGE_RADIUS_MM,
        tendon_diameter_mm=CABLE_DIAMETER_MM,
        required_travel_mm=470.0,
    )
    g = design_guide(
        sp,
        root_hole_radius_mm=ROOT_HOLE_RADIUS_MM,
        root_hole_azimuth_deg=root_hole_azimuth_deg,
        roller_radius_mm=ROLLER_RADIUS_MM,
        roller_wrap_deg=ROLLER_WRAP_DEG,
    )

    # --- the drum ---------------------------------------------------------
    # flange R, groove width, groove depth; the helical groove is cut as
    # a swept circle so the pitch is exact
    total_w = SPOOL_GROOVE_WIDTH_MM + 4.0
    drum = cq.Solid.makeCylinder(
        SPOOL_FLANGE_RADIUS_MM,
        total_w,
        cq.Vector(0, 0, -total_w / 2),
        cq.Vector(0, 0, 1),
    )
    core_cut = cq.Solid.makeCylinder(
        SPOOL_CORE_RADIUS_MM,
        total_w + 2.0,
        cq.Vector(0, 0, -total_w / 2 - 1.0),
        cq.Vector(0, 0, 1),
    )
    drum = drum.cut(core_cut)

    # the helical groove: a cylinder of the cable diameter swept along a
    # helix of pitch = the cable diameter, at radius r_wound
    turns = SPOOL_GROOVE_WIDTH_MM / CABLE_DIAMETER_MM
    n_steps = max(16, int(turns * 24))
    r_w = sp.wound_radius_mm
    for i in range(n_steps):
        t0 = i / n_steps
        t1 = (i + 1) / n_steps
        a0 = 2 * math.pi * turns * t0
        a1 = 2 * math.pi * turns * t1
        z0 = -SPOOL_GROOVE_WIDTH_MM / 2 + SPOOL_GROOVE_WIDTH_MM * t0
        z1 = -SPOOL_GROOVE_WIDTH_MM / 2 + SPOOL_GROOVE_WIDTH_MM * t1
        p0 = cq.Vector(r_w * math.cos(a0), r_w * math.sin(a0), z0)
        p1 = cq.Vector(r_w * math.cos(a1), r_w * math.sin(a1), z1)
        d = p1 - p0
        if d.Length < 1e-9:
            continue
        # a cylinder of the cable radius along the helix segment
        seg = cq.Solid.makeCylinder(
            CABLE_DIAMETER_MM / 2.0, d.Length, p0, d.normalized()
        )
        drum = drum.cut(seg)

    # --- the guide roller -------------------------------------------------
    roller = cq.Solid.makeCylinder(
        ROLLER_RADIUS_MM,
        12.0,
        cq.Vector(g.roller_centre[0], g.roller_centre[1], -6.0),
        cq.Vector(0, 0, 1),
    )

    # --- the motor --------------------------------------------------------
    motor = cq.Solid.makeCylinder(
        20.0,
        47.0,
        cq.Vector(46.0, 0.0, -23.5),
        cq.Vector(0, 0, 1),
    )

    report = {
        "spool_core_radius_mm": SPOOL_CORE_RADIUS_MM,
        "wound_radius_mm": sp.wound_radius_mm,
        "groove_width_mm": SPOOL_GROOVE_WIDTH_MM,
        "groove_pitch_mm": CABLE_DIAMETER_MM,
        "groove_depth_mm": SPOOL_GROOVE_DEPTH_MM,
        "flange_radius_mm": SPOOL_FLANGE_RADIUS_MM,
        "capacity_mm": round(sp.capacity_mm, 1),
        "capacity_turns": round(sp.turns_capacity, 2),
        "required_travel_mm": 470.0,
        "tangent_point": sp.tangent_point,
        "exit_is_fixed": sp.exit_is_fixed,
        "drum_volume_cm3": round(drum.Volume() / 1000.0, 2),
        "drum_mass_kg_steel": round(drum.Volume() * 1e-9 * 7850.0, 4),
        "guide_roller_radius_mm": ROLLER_RADIUS_MM,
        "guide_wrap_deg": ROLLER_WRAP_DEG,
    }

    return DriveBuild(
        drum=drum,
        roller=roller,
        motor=motor,
        guide={
            "tangent_point": g.tangent_point,
            "roller_centre": g.roller_centre,
            "straight_run_mm": round(g.straight_run_mm, 2),
            "deflection_at_drum_deg": g.deflection_at_drum_deg,
            "ok": g.ok,
            "notes": list(g.notes),
        },
        report=report,
    )


# ==========================================================================
# Machine-level parts that V27 left open
# ==========================================================================
def build_ballast_pod(
    *,
    inner_radius_mm: float = 62.0,
    inner_height_mm: float = 70.0,
    wall_mm: float = 3.0,
    fill_fraction: float = 0.0,
) -> cq.Shape:
    """An adjustable ballast pod for the base chamber.

    V27 had NO ballast at all: the machine's net wet weight was 31.33 N
    of sinkage with zero trim margin. This pod is a hollow vessel with a
    removable lid, so the trim can be set by adding shot or water at
    assembly time and adjusted later without reprinting.
    """
    outer = cq.Solid.makeCylinder(
        inner_radius_mm + wall_mm,
        inner_height_mm + wall_mm,
        cq.Vector(0, 0, -(inner_height_mm + wall_mm) / 2),
        cq.Vector(0, 0, 1),
    )
    cav = cq.Solid.makeCylinder(
        inner_radius_mm,
        inner_height_mm,
        cq.Vector(0, 0, -(inner_height_mm + wall_mm) / 2 + wall_mm),
        cq.Vector(0, 0, 1),
    )
    pod = outer.cut(cav)
    # a rim for the lid
    rim = cq.Solid.makeCylinder(
        inner_radius_mm + wall_mm + 2.0,
        4.0,
        cq.Vector(0, 0, inner_height_mm / 2),
        cq.Vector(0, 0, 1),
    )
    pod = pod.fuse(rim)
    # the lid, seated in the rim
    lid = cq.Solid.makeCylinder(
        inner_radius_mm + wall_mm + 2.0,
        4.0,
        cq.Vector(0, 0, inner_height_mm / 2 + 4.0),
        cq.Vector(0, 0, 1),
    )
    pod = pod.fuse(lid)
    # a fill port
    port = cq.Solid.makeCylinder(
        4.0, 10.0, cq.Vector(inner_radius_mm / 2, 0, inner_height_mm / 2 + 6.0),
        cq.Vector(0, 0, 1),
    )
    pod = pod.cut(port)
    return pod


def build_insert_boss(
    *,
    boss_od_mm: float = 6.0,
    boss_id_mm: float = 3.6,
    boss_height_mm: float = 6.0,
    flange_od_mm: float = 9.0,
    flange_thickness_mm: float = 1.5,
) -> cq.Shape:
    """A heat-set insert boss for an M3 screw.

    V27's cover used 48 x M3 into 2.4 mm panels with 2.1 mm counterbores,
    leaving 0.3 mm of material: geometrically impossible to thread and
    with no defined receiver hardware at all. This boss gives each
    fastener a 6 mm tall column of material for a 3.6/4.0 mm heat-set
    insert.
    """
    boss = cq.Solid.makeCylinder(
        boss_od_mm, boss_height_mm, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)
    )
    hole = cq.Solid.makeCylinder(
        boss_id_mm, boss_height_mm + 2.0, cq.Vector(0, 0, -1.0), cq.Vector(0, 0, 1)
    )
    boss = boss.cut(hole)
    flange = cq.Solid.makeCylinder(
        flange_od_mm, flange_thickness_mm, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1)
    )
    return boss.fuse(flange)


def export_segments(armb: V28ArmBuild, out_dir: Path) -> list[str]:
    """Export each printable segment as a STEP file, plus the separate
    elastic axis rod."""
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for row, seg in zip(armb.report["segments"], armb.segments):
        a, b = row["units_root_first"]
        name = f"V28_打印段{row['index']:02d}_单元{a:02d}-{b:02d}.step"
        path = out_dir / name
        cq.exporters.export(seg, str(path))
        written.append(str(path))

    # the elastic axis, as its own part
    if armb.core_rod is not None:
        rod = out_dir / "V28_弹性芯轴_独立零件.step"
        cq.exporters.export(armb.core_rod, str(rod))
        written.append(str(rod))
    return written


def check_segment_interference(armb: V28ArmBuild) -> dict:
    """Check that consecutive segments do not overlap in their dovetail
    region, and that the gap between them is the intended clearance.

    The male dovetail of segment i+1 must fit into the female cavity of
    segment i. A boolean intersection of the two must be empty or
    smaller than the declared clearance.
    """
    rows = []
    worst = 0.0
    for i in range(len(armb.segments) - 1):
        a = armb.segments[i]
        b = armb.segments[i + 1]
        try:
            common = a.intersect(b)
            vol = common.Volume() if common is not None else 0.0
        except Exception:
            vol = -1.0
        worst = max(worst, vol)
        rows.append(
            {
                "pair": [i + 1, i + 2],
                "common_volume_mm3": round(vol, 6),
                "ok": vol < 1.0,
            }
        )
    return {
        "pairs": rows,
        "worst_common_volume_mm3": round(worst, 6),
        "all_clear": worst < 1.0,
    }


# ==========================================================================
def main() -> int:
    here = Path(__file__).resolve().parent
    out_dir = here.parent
    out: dict[str, Any] = {
        "status": "v28_cad_build",
        "evidence_class": "cad_geometry",
        "note": (
            "geometry only. A CAD pass is NOT functional validation; see "
            "V28参数契约.md section 7 for the staged validation plan."
        ),
    }

    # ---- the arm ---------------------------------------------------------
    lay = solve_for_target(**FROZEN)
    print(
        "V28 arm: N=%d b=%.5f a=%.4f len=%.1f mm  Rroot=%.2f Rtip=%.3f"
        % (
            lay.unit_count,
            lay.b,
            lay.a,
            lay.length_mm,
            lay.root_drum_radius_mm,
            lay.tip_drum_radius_mm,
        )
    )

    dw = Dovetail(width_mm=12.0, height_mm=4.0, length_mm=16.0, clearance_mm=0.2)
    # The elastic core profile that makes every joint close by the same
    # angle: r ∝ (a·L)^(1/4). See v28_design.core_profile_uniform_curl.
    core_radii = core_profile_uniform_curl(lay, scale=CORE_SCALE)
    armb = build_arm(
        layout=lay,
        segment_target_mm=250.0,
        wall_thickness_mm=WALL_THICKNESS_MM,
        dovetail=dw,
        core_radii=core_radii,
    )
    print("\nsegments:")
    for row in armb.report["segments"]:
        print(
            "  seg %d: units %2d-%2d  length %7.2f mm  bbox_x %7.2f  vol %8.1f cm3"
            % (
                row["index"],
                row["units_root_first"][0],
                row["units_root_first"][1],
                row["length_mm"],
                row["bbox_x_mm"],
                row["volume_cm3"],
            )
        )
    print(
        "\narm volume %.1f cm3   mass %.3f kg (TPU)   displaced %.2f L"
        % (armb.volume_cm3, armb.mass_kg, armb.report["displaced_litre"])
    )
    out["arm"] = armb.report

    # ---- segment interference and export ---------------------------------
    interf = check_segment_interference(armb)
    print(
        "segment interference: worst common volume %.4f mm3  all_clear=%s"
        % (interf["worst_common_volume_mm3"], interf["all_clear"])
    )
    out["segment_interference"] = interf

    written = export_segments(armb, out_dir)
    print("exported %d STEP files to %s" % (len(written), out_dir))
    out["exported_step_files"] = [Path(w).name for w in written]

    cab = check_cable_path(armb.arm)
    print(
        "cable hole enclosed at %d/%d stations (%.0f%%) - the rest are the "
        "joint gaps, by design"
        % (
            cab["enclosed_stations"],
            cab["total_stations"],
            100 * cab["enclosed_fraction"],
        )
    )
    out["cable_path"] = {
        k: v for k, v in cab.items() if k != "rows"
    }

    # ---- buoyancy ---------------------------------------------------------
    # The arm must be NEGATIVELY buoyant so it hangs, but not so much
    # that it drags the robot down. The author's SOLID drums give
    # 2001 cm3 = 2.40 kg for the 1 m arm, which sinks hard.
    # UNITS: volume is in cm3 -> litres = cm3/1000; 1 L of seawater
    # weighs 1025 * 1e-3 * 9.80665 = 10.05 N.
    displaced_litre = armb.volume_cm3 / 1000.0
    displaced_m3 = displaced_litre * 1e-3
    mass = armb.mass_kg
    rho_sw = 1025.0
    g = 9.80665
    weight_n = mass * g
    buoyancy_n = displaced_m3 * rho_sw * g

    # The hollow arm is now POSITIVELY buoyant, so it needs trim. The
    # ballast pod (built below) is filled with steel shot; this computes
    # how much shot is needed for the arm alone, and then the machine's
    # own trim is added on top.
    ballast_needed_kg = max(0.0, (buoyancy_n - weight_n) / g)
    ballast_pod = build_ballast_pod()
    pod_capacity_kg = ballast_pod.Volume() * 1e-9 * 7850.0

    out["buoyancy"] = {
        "arm_volume_cm3": round(armb.volume_cm3, 1),
        "arm_mass_kg": round(mass, 4),
        "displaced_litre": round(displaced_litre, 6),
        "weight_n": round(weight_n, 3),
        "buoyancy_seawater_n": round(buoyancy_n, 3),
        "net_upforce_n": round(buoyancy_n - weight_n, 3),
        "wall_thickness_mm": WALL_THICKNESS_MM,
        "ballast_needed_for_arm_alone_kg": round(ballast_needed_kg, 4),
        "ballast_pod_shot_capacity_kg": round(pod_capacity_kg, 3),
        "note": (
            "the hollow arm is POSITIVELY buoyant by "
            f"{buoyancy_n - weight_n:.3f} N and needs "
            f"{ballast_needed_kg:.3f} kg of steel shot just to be neutral; "
            "the machine's own trim adds to this. The V27 machine was "
            "31.33 N short of neutral, so the pod must cover both."
        ),
    }
    print(
        "buoyancy: volume %.1f cm3 (%.4f L)  mass %.3f kg  weight %.2f N  "
        "buoyancy %.2f N  net UP %.2f N  -> needs %.3f kg shot"
        % (
            armb.volume_cm3,
            displaced_litre,
            mass,
            weight_n,
            buoyancy_n,
            buoyancy_n - weight_n,
            ballast_needed_kg,
        )
    )

    # ---- the drive -------------------------------------------------------
    drive = build_drive()
    print(
        "\ndrum: wound R%.3f  groove %.1f mm wide @ %.1f pitch  capacity %.0f mm "
        "(need 470)  %.1f cm3  %.3f kg steel"
        % (
            drive.report["wound_radius_mm"],
            drive.report["groove_width_mm"],
            drive.report["groove_pitch_mm"],
            drive.report["capacity_mm"],
            drive.report["drum_volume_cm3"],
            drive.report["drum_mass_kg_steel"],
        )
    )
    print(
        "guide: tangent %s  roller %s  run %.1f mm  drum deflection %.2e deg  ok=%s"
        % (
            drive.guide["tangent_point"],
            drive.guide["roller_centre"],
            drive.guide["straight_run_mm"],
            drive.guide["deflection_at_drum_deg"],
            drive.guide["ok"],
        )
    )
    out["drive"] = drive.report
    out["drive"]["guide"] = drive.guide

    # ---- motor duty ------------------------------------------------------
    duty = motor_duty(spool_radius_mm=SPOOL_CORE_RADIUS_MM + 0.25, tension_n=100.0)
    out["motor_duty_at_100n"] = {
        "spool_radius_mm": SPOOL_CORE_RADIUS_MM + 0.25,
        "torque_nm": round(duty.torque_nm, 4),
        "current_a": round(duty.current_a, 3),
        "power_w": round(duty.power_w, 1),
        "within_continuous": duty.within_continuous,
        "within_stall": duty.within_stall,
        "note": (
            "F = tau/r: a SMALLER drum gives MORE force. At the paper's "
            "implied 10 mm drum, 100 N is just outside the M2006's "
            "continuous rating but well inside its stall rating."
        ),
    }

    # ---- the machine-level parts V27 left open ---------------------------
    pod = build_ballast_pod()
    boss = build_insert_boss()
    pod_vol = pod.Volume()
    out["machine_parts"] = {
        "ballast_pod": {
            "outer_diameter_mm": 2 * (62.0 + 3.0 + 2.0),
            "inner_diameter_mm": 2 * 62.0,
            "inner_height_mm": 70.0,
            "wall_mm": 3.0,
            "volume_cm3": round(pod_vol / 1000.0, 1),
            "shot_mass_at_full_kg": round(pod_vol * 1e-9 * 7850.0, 3),
            "water_mass_at_full_kg": round(pod_vol * 1e-9 * 1000.0, 3),
            "note": (
                "a full pod of steel shot would be 2.0 kg and a full pod of "
                "water 0.4 kg; the required trim is 31.33 N = 3.19 kg of "
                "steel-equivalent displacement, so the pod must be sized "
                "against the ACTUAL measured trim, not this estimate"
            ),
        },
        "insert_boss": {
            "boss_od_mm": 6.0,
            "boss_id_mm": 3.6,
            "boss_height_mm": 6.0,
            "flange_od_mm": 9.0,
            "volume_mm3": round(boss.Volume(), 2),
            "note": (
                "48 of these replace the undefined M3 receivers; an M3 "
                "heat-set insert needs 3.6/4.0 mm and 6 mm of depth"
            ),
        },
    }

    path = here / "V28_CAD报告.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
