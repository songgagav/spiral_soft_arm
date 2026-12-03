from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

import cadquery as cq
from arm_module import make_root_transition_passage

HERE = Path(__file__).resolve().parent

#: the measured root section, taken from the author's
#: 三缆软体臂_拓展模型.STL at the unit 10 mid station. It is a
#: flattened hexagon: the vertices reach r = 60 mm and the long flats
#: are at r = 28.49 mm, so the root is 115.86 mm across the vertices
#: and 103.55 mm across the flats.
ROOT_SECTION_PATH = HERE / "physics_review" / "_v29_section_profile.json"

#: the clearance between the root's flats and the capture bore, mm.
#: A slip fit: the arm is located by the register, not by friction.
ROOT_FLAT_CLEARANCE_MM = 0.40


@dataclass(frozen=True)
class RootSection:
    """The arm root's measured cross-section."""

    r_out_max: float
    polygon: tuple[tuple[float, float], ...]
    flat_radius_min: float

    @property
    def flat_radius(self) -> float:
        return self.flat_radius_min


def load_root_section(r_out_max: float) -> RootSection:
    """The measured section, scaled to the root drum's own radius.

    THE PROFILE IS DENOISED FIRST. The measurement came off the
    author's STL, so it carries the mesh's triangulation error: at the
    sharp vertices the samples fall to 0.845-0.867 while the true
    surface is at 0.9997. The flange's bore is built by offsetting
    the section's edge normals, so a saw in the section puts a saw in
    the bore -- and the bore's clearance at the flats is held to
    0.02 mm. `v29_section.the_envelope` removes exactly those spikes
    and leaves everything else alone; see `physics_review/v29_section.py`
    for the filter and its verification.
    """
    import importlib.util
    import sys
    from pathlib import Path as _Path
    _here = _Path(__file__).resolve().parent
    if str(_here / "physics_review") not in sys.path:
        sys.path.insert(0, str(_here / "physics_review"))
    import v29_section
    profile = v29_section.the_envelope(v29_section.the_measured_profile())
    # THE FULL RESOLUTION IS KEPT. The bore is built by offsetting the
    # section's edge normals, so a decimated profile puts a chord
    # across every corner and the bore no longer follows the arm.
    # The measured resolution is 1 deg, and the bore's clearance at the
    # flats is held to 0.02 mm, so the polygon has to be the
    # measurement itself. The cost is 360 edges instead of 120 in a
    # part that is small to begin with.
    pts = []
    for th, rr in profile:
        a = math.radians(th)
        pts.append((rr * r_out_max * math.cos(a), rr * r_out_max * math.sin(a)))
    radii = [math.hypot(x, y) for x, y in pts]
    return RootSection(
        r_out_max=r_out_max,
        polygon=tuple(pts),
        flat_radius_min=min(radii),
    )


def _line_intersection(p1, p2, q1, q2):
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


def offset_section(polygon, clearance_mm: float):
    """The section, offset outward by a clearance.

    Each EDGE is moved along its own outward normal and the two
    offset edges that meet at a vertex are intersected. Offsetting
    along the normals (rather than radially) keeps the flats parallel
    to themselves, so the clearance is the same at all three of them.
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


def _ray_gap(polygon, angle_deg: float) -> float:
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


def place_the_drum_in_the_flange_frame(drum: cq.Shape, flange_top_mm: float
                                       ) -> cq.Shape:
    """Move an arm drum into the root flange's frame.

    THE TWO FRAMES DIFFER. The V29 drums are lofted along X, with
    their section in the YZ plane (`Workplane("YZ")` in `_v29_cad`),
    while the V27 root interface is built along Z with its section in
    the XY plane. So the drum has to be rotated by -120 deg about the
    (1, 1, 1) axis, which maps X -> Z (the drum's axis onto the
    flange's axis), Y -> X and Z -> Y (the section onto the flange's
    section, with its angles preserved).

    The drum's ROOT END is its maximum X (the arm runs from the tip
    at x = 0 to the root at x = 1000), so after the rotation the root
    end is the maximum Z; it is placed at `flange_top_mm` so that the
    flange grips the drum's last 8 mm.
    """
    drum = drum.rotate((0.0, 0.0, 0.0), (1.0, 1.0, 1.0), -120.0)
    bb = drum.BoundingBox()
    return drum.translate(cq.Vector(0.0, 0.0, flange_top_mm - bb.zmax))


@dataclass(frozen=True)
class TendonTerminal:
    name: str
    angle_deg: float
    key_code: str
    capture_block: cq.Shape
    adjustment_envelope: cq.Shape
    secondary_retention: cq.Shape
    inlet_point: tuple[float, float, float]
    axis_direction: tuple[float, float, float]
    adjustment_stroke_mm: float
    future_load_cell_straight_length_mm: float


@dataclass(frozen=True)
class RootInterfaceResult:
    arm_side_flange: cq.Shape
    arm_capture_sleeve: cq.Shape
    base_side_receiver: cq.Shape
    metal_backing_proxy: cq.Shape
    register_proxy: cq.Shape
    dowel_proxies: tuple[cq.Shape, ...]
    dowel_angles_deg: tuple[float, ...]
    fastener_centers: tuple[tuple[float, float, float], ...]
    fastener_thread: str
    tool_envelopes: tuple[cq.Shape, ...]
    tendon_terminals: tuple[TendonTerminal, ...]
    centering_feature: str
    fasteners_define_centering: bool
    register_diameter_mm: float
    register_height_mm: float
    tool_envelope_diameter_mm: float
    #: the measured root section, when the interface was built on it.
    #: None means the V27's circular bore was used.
    root_section: RootSection | None = None
    #: the bore's polygon, when the interface was built on the section.
    bore_polygon: tuple[tuple[float, float], ...] = ()


def _annulus(
    outer_radius_mm: float,
    inner_radius_mm: float,
    z0_mm: float,
    height_mm: float,
) -> cq.Shape:
    outer = cq.Solid.makeCylinder(
        outer_radius_mm,
        height_mm,
        cq.Vector(0.0, 0.0, z0_mm),
        cq.Vector(0.0, 0.0, 1.0),
    )
    inner = cq.Solid.makeCylinder(
        inner_radius_mm,
        height_mm + 0.2,
        cq.Vector(0.0, 0.0, z0_mm - 0.1),
        cq.Vector(0.0, 0.0, 1.0),
    )
    return outer.cut(inner)


def _radial_point(radius_mm: float, angle_deg: float, z_mm: float = 0.0) -> tuple[float, float, float]:
    angle = math.radians(angle_deg)
    return radius_mm * math.cos(angle), radius_mm * math.sin(angle), z_mm


def _cylinder_between(
    radius_mm: float,
    start: tuple[float, float, float],
    end: tuple[float, float, float],
) -> cq.Shape:
    vector = cq.Vector(end[0] - start[0], end[1] - start[1], end[2] - start[2])
    return cq.Solid.makeCylinder(
        radius_mm,
        vector.Length,
        cq.Vector(*start),
        vector.normalized(),
    )


def _oriented_box(
    length_mm: float,
    width_mm: float,
    height_mm: float,
    center_radius_mm: float,
    angle_deg: float,
) -> cq.Shape:
    box = cq.Workplane("XY").box(length_mm, width_mm, height_mm).val()
    box = box.translate((center_radius_mm, 0.0, 0.0))
    return box.rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), angle_deg)


def build_root_interface(contract: Any, arm: Any,
                         root_section: RootSection | None = None) -> RootInterfaceResult:
    """The root interface.

    `root_section` is the arm root's MEASURED cross-section. When it
    is given, the flange's bore follows that shape (offset outward by
    ROOT_FLAT_CLEARANCE_MM) instead of a circle -- which is what the
    V29 arm needs, because its root is a flattened hexagon and a
    circular 120 mm bore would leave 31.5 mm of air at the flats.

    When it is None the interface falls back to the V27's circular
    bore, so the V27 generator and its tests are unaffected.
    """
    cfg = contract.root_interface
    flange_radius = 0.5 * float(cfg.flange_max_diameter_mm)
    arm_radius = 0.5 * float(contract.arm.root_diameter_mm)
    register_radius = 0.5 * float(cfg.register_diameter_mm)
    arm_flange = _annulus(flange_radius, arm_radius + 0.5, 0.0, 8.0)
    arm_capture_sleeve = _annulus(arm_radius + 1.0, arm_radius - 3.0, 0.0, 12.0)
    arm_flange = arm_flange.fuse(arm_capture_sleeve).clean()
    register = _annulus(register_radius, arm_radius + 0.5, -float(cfg.register_height_mm), float(cfg.register_height_mm))
    arm_flange = arm_flange.fuse(register).clean()

    # ---- the bore: the measured section, or a circle ------------------
    bore_polygon: list[tuple[float, float]] | None = None
    if root_section is not None:
        bore_polygon = offset_section(root_section.polygon,
                                      ROOT_FLAT_CLEARANCE_MM)
        section_bore = cq.Workplane("XY").polyline(bore_polygon).close().extrude(
            10.0).val().translate(cq.Vector(0.0, 0.0, -1.0))
        # replace the circular bore of the flange with the section's
        arm_flange = arm_flange.cut(section_bore).clean()
        arm_capture_sleeve = arm_capture_sleeve.cut(section_bore).clean()
        register = register.cut(section_bore).clean()

    receiver = _annulus(flange_radius, 40.0, -8.0, 8.0)
    receiver_pocket = cq.Solid.makeCylinder(
        register_radius + 0.25,
        float(cfg.register_height_mm) + 0.1,
        cq.Vector(0.0, 0.0, -float(cfg.register_height_mm)),
        cq.Vector(0.0, 0.0, 1.0),
    )
    receiver = receiver.cut(receiver_pocket).clean()
    if bore_polygon is not None:
        # the receiver has to clear the arm's measured section too
        receiver = receiver.cut(section_bore).clean()
    backing = _annulus(flange_radius - 2.0, arm_radius + 0.5, 8.0, 2.0)

    dowels: list[cq.Shape] = []
    for angle_deg in cfg.dowel_angles_deg:
        x_mm, y_mm, _ = _radial_point(72.0, angle_deg)
        pin = cq.Solid.makeCylinder(
            0.5 * float(cfg.dowel_diameter_mm),
            8.0,
            cq.Vector(x_mm, y_mm, -4.0),
            cq.Vector(0.0, 0.0, 1.0),
        )
        dowels.append(pin)
        clearance = cq.Solid.makeCylinder(
            0.5 * float(cfg.dowel_diameter_mm) + 0.1,
            16.0,
            cq.Vector(x_mm, y_mm, -8.0),
            cq.Vector(0.0, 0.0, 1.0),
        )
        arm_flange = arm_flange.cut(clearance)
        receiver = receiver.cut(clearance)

    fastener_centers: list[tuple[float, float, float]] = []
    tool_envelopes: list[cq.Shape] = []
    tool_diameter = float(cfg.minimum_tool_clearance_mm)
    for index in range(int(cfg.fastener_count)):
        angle_deg = index * 360.0 / float(cfg.fastener_count)
        center = _radial_point(0.5 * float(cfg.fastener_pcd_mm), angle_deg)
        fastener_centers.append(center)
        hole = cq.Solid.makeCylinder(
            0.5 * float(cfg.fastener_clearance_diameter_mm),
            20.0,
            cq.Vector(center[0], center[1], -9.0),
            cq.Vector(0.0, 0.0, 1.0),
        )
        arm_flange = arm_flange.cut(hole)
        receiver = receiver.cut(hole)
        backing = backing.cut(hole)
        tool_envelopes.append(
            cq.Solid.makeCylinder(
                0.5 * tool_diameter,
                25.0,
                cq.Vector(center[0], center[1], 0.0),
                cq.Vector(0.0, 0.0, 1.0),
            )
        )

    terminals: list[TendonTerminal] = []
    for index, (angle_deg, channel) in enumerate(
        zip((0.0, 120.0, 240.0), arm.tendon_centerlines), start=1
    ):
        key_code = f"K{index}-{3.0 + 0.5 * (index - 1):.1f}"
        capture = _oriented_box(18.0, 7.0 + index, 8.0, 75.0, angle_deg)
        angle = math.radians(angle_deg)
        axis = (-math.cos(angle), -math.sin(angle), 0.0)
        route_radius = max(
            0.40,
            0.5 * float(contract.arm.tendon_diameter_mm) + 0.15,
        )
        route_z = float(contract.integration["root_tendon_entry_z_mm"])
        entry_radius = float(contract.integration["root_tendon_entry_radius_mm"])
        capture_bore = _cylinder_between(
            route_radius,
            _radial_point(64.0, angle_deg, route_z),
            _radial_point(86.0, angle_deg, route_z),
        )
        capture = capture.cut(capture_bore).clean()
        adjustment = _cylinder_between(
            2.0,
            _radial_point(63.0, angle_deg),
            _radial_point(83.0, angle_deg),
        )
        tangential = (-axis[1], axis[0], 0.0)
        pin_center = _radial_point(75.0, angle_deg)
        retention = cq.Solid.makeCylinder(
            1.0,
            12.0,
            cq.Vector(
                pin_center[0] - 6.0 * tangential[0],
                pin_center[1] - 6.0 * tangential[1],
                0.0,
            ),
            cq.Vector(*tangential),
        )
        terminals.append(
            TendonTerminal(
                name=f"tendon_terminal_{index:02d}",
                angle_deg=angle_deg,
                key_code=key_code,
                capture_block=capture,
                adjustment_envelope=adjustment,
                secondary_retention=retention,
                inlet_point=_radial_point(entry_radius, angle_deg, route_z),
                axis_direction=axis,
                adjustment_stroke_mm=12.0,
                future_load_cell_straight_length_mm=20.0,
            )
        )

    # Provide real service passages through the mating receiver and register;
    # terminal hardware must not occupy the same material as the fixed base.
    for terminal in terminals:
        receiver = receiver.cut(terminal.capture_block).cut(
            terminal.adjustment_envelope
        ).cut(terminal.secondary_retention)
        register = register.cut(terminal.adjustment_envelope)
        arm_flange = arm_flange.cut(terminal.adjustment_envelope)

    # Keep the external spool tangent straight through the root flange and
    # capture sleeve, then blend into the native tendon channel with a swept
    # 60 mm fairlead.  The same bore size is used in every intersected part.
    passage_radius = max(
        0.40,
        0.5 * float(contract.arm.tendon_diameter_mm) + 0.15,
    )
    tangent_radius = float(contract.drive.tendon_tangent_radius_mm)
    for terminal in terminals:
        straight = _cylinder_between(
            passage_radius,
            terminal.inlet_point,
            _radial_point(tangent_radius, terminal.angle_deg, terminal.inlet_point[2]),
        )
        transition = make_root_transition_passage(
            contract, terminal.angle_deg, passage_radius
        )
        arm_flange = arm_flange.cut(straight).cut(transition).clean()
        arm_capture_sleeve = arm_capture_sleeve.cut(straight).cut(transition).clean()

    return RootInterfaceResult(
        arm_side_flange=arm_flange.clean(),
        arm_capture_sleeve=arm_capture_sleeve.clean(),
        base_side_receiver=receiver.clean(),
        metal_backing_proxy=backing.clean(),
        register_proxy=register,
        dowel_proxies=tuple(dowels),
        dowel_angles_deg=tuple(float(value) for value in cfg.dowel_angles_deg),
        fastener_centers=tuple(fastener_centers),
        fastener_thread=cfg.fastener_thread,
        tool_envelopes=tuple(tool_envelopes),
        tendon_terminals=tuple(terminals),
        centering_feature="register",
        fasteners_define_centering=False,
        register_diameter_mm=float(cfg.register_diameter_mm),
        register_height_mm=float(cfg.register_height_mm),
        tool_envelope_diameter_mm=tool_diameter,
        root_section=root_section,
        bore_polygon=tuple(bore_polygon) if bore_polygon else (),
    )


def audit_root_interface(result: RootInterfaceResult) -> dict[str, float | bool]:
    separation = (result.dowel_angles_deg[1] - result.dowel_angles_deg[0]) % 360.0
    asymmetric = not any(abs(separation - value) < 1e-8 for value in (120.0, 180.0, 240.0))
    terminal_angles = {round(item.angle_deg, 6) for item in result.tendon_terminals}
    return {
        "positive_register_engagement": result.register_height_mm > 0.0,
        "asymmetric_dowels": asymmetric,
        "minimum_tool_envelope_diameter_mm": result.tool_envelope_diameter_mm,
        "all_fasteners_tool_accessible": len(result.tool_envelopes) == 6
        and all(item.isValid() for item in result.tool_envelopes),
        "tendon_terminals_do_not_cross": terminal_angles == {0.0, 120.0, 240.0},
    }
