from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
from typing import Any

import cadquery as cq


#: *** (2026-12-06) *** **THE **BED **IS **THE **PRINTER's **FACT**, *** *** *** *** *** AND
#: *** **IT **IS **NOT **TYPED **HERE** *** *** *** *** *** -- *** AND **IT **IS **IMPORTED
#: *** **FROM **THE **MODULE **THAT **THE **ARM's **OWN **PRINT **SEGMENTATION
#: *** **ALREADY **USES**, *** *** **AND **SO **THE **ARM **AND **THE **COVER **CANNOT
#: *** **DISAGREE **ABOUT **THE **BED** *** *** *** *** ***. *** *** AND **THIS **IS **THE
#: *** **THIRD **COPY **OF **A **FACT**, *** *** **AND **THE **SIGNAL **TO **MAKE **IT
#: *** **AN **IMPORT** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
#: *** (2026-12-06) *** AND **THE **IMPORT **IS **DONE **LIKE `root_quick_change.py`
#: *** **DOES **IT** -- *** *** **BY **PUTTING **`physics_review`** **ON **`sys.path`**
#: *** **AND **THEN **IMPORTING **THE **MODULE **BY **NAME** *** *** *** *** *** -- *** AND
#: *** **NOT **BY **A **PACKAGE-RELATIVE **IMPORT**, *** *** **BECAUSE **`physics_review`
#: *** **IS **NOT **A **PACKAGE** *** *** *** *** ***.
_HERE = Path(__file__).resolve().parent
if str(_HERE / "physics_review") not in sys.path:
    sys.path.insert(0, str(_HERE / "physics_review"))
import v30_x1c_segmentation as _x1c  # noqa: E402


#: *** (2026-12-06) *** **THE **PRINTER's **BED**, mm *** *** *** *** ***. *** *** AND **IT
#: *** **IS **A **FACT **ABOUT **THE **PRINTER**, *** *** **NOT **ABOUT **THE
#: *** **COVER** *** *** *** *** *** -- *** AND **SO **IT **LIVES **HERE**, *** *** **AND
#: *** **THE **COVER's **PRINTABILITY **IS **DERIVED **FROM **IT** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** *** *** *** *** AND
#: *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]].
#: *** (2026-12-06) *** AND **THE **BED **IS **THE **Bambu **X1C's**, *** *** **AND **THE
#: *** **v30_x1c_segmentation.py** *** *** **ALREADY **USES **THE **SAME **NUMBER**
#: *** *** *** *** *** -- *** AND **THIS **IS **THE **THIRD **COPY **OF **A
#: *** **FACT**, *** *** **AND *** **THE **SIGNAL **TO **MAKE **IT **AN **IMPORT**
#: *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_PRINTER_BED_MM = tuple(float(side) for side in _x1c.THE_PRINTER_BED_MM)

#: *** (2026-12-06) *** **THE **BED's **USABLE **INSET**, mm *** *** *** *** *** -- *** AND
#: *** **IT **IS **THE **SAFETY **MARGIN **THE **BED's **OWN **EDGE **NEEDS** *** *** *** *** *** (*** THE
#: *** **SQUIRTER **AND **THE **BRIM **AND **THE **PRINT HEAD's **HOME **POSITION**
#: *** *** *** *** *** ALL **LIVE **INSIDE **IT ***) *** *** *** *** ***. *** *** AND **THE
#: *** **COVER's **PANEL **SIZING **IS **DERIVED **FROM **THIS**, *** *** **NOT **FROM
#: *** **THE **RAW **BED** *** *** *** *** *** -- *** **SO **A **CHANGE **OF **BED**
#: *** *** *** *** *** **PROPAGATES**, *** *** *** *** *** AND **THE **SAFETY
#: *** **MARGIN **IS **NOT **RE-typed **AT **EVERY **USE**.
#: *** (2026-12-06) *** AND **THE **INSET **IS **A **FRACTION **OF **THE **BED**, *** *** *** *** *** SO
#: *** **IT **SCALES **WITH **THE **BED** *** *** *** *** *** -- *** AND **IT **IS **NOT
#: *** **A **LITERAL **IN **MILLIMETRES** *** *** *** *** ***.
THE_BED_INSET_FRACTION = 1.0 / 32.0

#: *** (2026-12-06) *** **THE **BED's **USABLE **ENVELOPE**, mm *** *** *** *** *** -- *** AND
#: *** **THIS **IS **THE **LAW **THE **COVER's **PANEL **SIZING **IS **CHECKED
#: *** **AGAINST** *** *** *** *** ***. *** *** AND **IT **IS **DERIVED**, *** *** **NOT
#: *** **TYPED** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]].
THE_USABLE_BED_MM = tuple(
    side - 2.0 * THE_BED_INSET_FRACTION * side for side in THE_PRINTER_BED_MM
)


#: *** (2026-12-06) *** **THE **COVER's **SIX **FACE **NORMALS**, deg *** *** *** *** *** -- *** AND
#: *** **THEY **ARE **THE **COVER's **OWN **LAYOUT**, *** *** **AND **THEY **ARE **READ
#: *** **FROM **HERE** *** *** *** *** *** -- *** AND **NOT **RE-TYPED **AT **EVERY
#: *** **USE**, *** *** **BECAUSE **THE **THIRD **COPY **OF **A **CONSTANT **IS **THE
#: *** **SIGNAL **TO **MAKE **IT **AN **IMPORT** *** *** *** *** ***. *** *** *** *** *** SEE
#: *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
THE_FACE_NORMALS_DEG = (30.0, 90.0, 150.0, 210.0, 270.0, 330.0)


def the_print_bed_mm(contract: Any) -> tuple[float, float, float]:
    """THE **BED **THE **COVER **MUST **FIT**, mm *** *** *** *** ***.

    *** AND **IT **IS **READ **FROM **THE **CONTRACT **WHEN **THE **CONTRACT
    *** **CARRIES **IT** *** *** *** *** *** -- *** AND **THE **OVERLAY
    *** **CARRIES **IT**, *** *** **AND **SO **THE **M3508's **CANDIDATE
    *** **RECORDS **ITS **OWN **BED** *** *** *** *** ***. *** *** AND **THE
    *** **FALLBACK **IS **THIS **MODULE's **CONSTANT**, *** *** **AND **THE
    *** **FALLBACK **IS **THE **PRINTER** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    cfg = contract.integration["root_cover"]
    for source in (cfg, contract.integration):
        value = source.get("print_bed_mm")
        if value is None:
            continue
        bed = tuple(float(item) for item in value)
        if len(bed) != 3 or not all(math.isfinite(item) and item > 0.0 for item in bed):
            raise ValueError("the print bed must be three finite positive sides")
        return bed
    return THE_PRINTER_BED_MM


def the_usable_bed_mm(bed_mm: tuple[float, float, float]) -> tuple[float, float, float]:
    """THE **BED's **USABLE **ENVELOPE**, mm *** *** *** *** *** -- *** AND **IT
    *** **IS **THE **BED **MINUS **THE **EDGE **INSET** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    """
    return tuple(
        side - 2.0 * THE_BED_INSET_FRACTION * side for side in bed_mm
    )


def the_panel_own_extents_mm(
    shape: cq.Shape, normal_deg: float
) -> tuple[float, float, float]:
    """THE **PANEL's **OWN **EXTENTS**, mm, IN **THE **PANEL's **OWN **FRAME**.

    *** AND **THE **FRAME **IS **THE **PANEL's **OWN**: *** *** **THE **TANGENT
    *** **IS **ALONG **THE **HEXAGON's **SIDE**, *** *** **THE **RADIAL **IS
    *** **THROUGH **THE **FACE**, *** *** **AND **THE **AXIAL **IS **ALONG
    *** **Z** *** *** *** *** ***. *** *** AND **THIS **IS **THE **MEASUREMENT
    *** **THE **Slicer **SEES**, *** *** **AND **IT **IS **THE **MEASUREMENT
    *** **THE **BED's **LAW **MUST **BE **APPLIED **TO** *** *** *** *** *** -- *** AND
    *** **IT **IS **NOT **THE **COMPOUND's **ENVELOPE**, *** *** **BECAUSE **THE
    *** **COMPOUND **IS **NEVER **PRINTED** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
    """
    angle = math.radians(normal_deg)
    radial = (math.cos(angle), math.sin(angle))
    tangent = (-math.sin(angle), math.cos(angle))
    radial_values: list[float] = []
    tangent_values: list[float] = []
    axial_values: list[float] = []
    for vertex in shape.Vertices():
        center = vertex.Center()
        radial_values.append(center.x * radial[0] + center.y * radial[1])
        tangent_values.append(center.x * tangent[0] + center.y * tangent[1])
        axial_values.append(center.z)
    return (
        max(tangent_values) - min(tangent_values),
        max(radial_values) - min(radial_values),
        max(axial_values) - min(axial_values),
    )


def the_panel_print_envelope_mm(
    shape: cq.Shape,
    normal_deg: float,
    bed_mm: tuple[float, float, float],
) -> dict[str, Any]:
    """THE **PANEL's **PRINT **ENVELOPE**, mm, AND **WHETHER **IT **FITS**.

    *** AND **THE **ENVELOPE **IS **THE **PANEL's **OWN **EXTENTS **IN **THE
    *** **ORDER **THAT **FITS **THE **BED** *** *** *** *** *** -- *** AND **THE
    *** **SEARCH **IS **OVER **THE **SIX **AXIS **PERMUTATIONS**, *** *** **AND
    *** **SO **IT **IS **A **LAW **AND **NOT **A **GUESS** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    *** *** AND **THE **RECOMMENDED **PRINT **POSTURE **IS **THE **ONE **THE
    *** **DESIGN **ALREADY **USES**: *** *** **THE **PANEL **LAID **FLAT**, *** ***
    *** **SO **ITS **FOOTPRINT **IS **THE **TANGENTIAL **BY **THE **AXIAL
    *** **EXTENT** *** *** *** *** ***.
    """
    import itertools

    tangential, radial, axial = the_panel_own_extents_mm(shape, normal_deg)
    own = (tangential, radial, axial)
    usable = the_usable_bed_mm(bed_mm)
    best: tuple[float, float, float] | None = None
    best_permutation: tuple[int, int, int] | None = None
    for permutation in itertools.permutations(range(3)):
        candidate = (own[permutation[0]], own[permutation[1]], own[permutation[2]])
        if (
            candidate[0] <= usable[0]
            and candidate[1] <= usable[1]
            and candidate[2] <= usable[2]
        ):
            best = candidate
            best_permutation = permutation
            break
    flat = (tangential, axial, radial)
    flat_fits = (
        flat[0] <= usable[0] and flat[1] <= usable[1] and flat[2] <= usable[2]
    )
    return {
        "the_own_extents_mm": own,
        "the_tangential_mm": tangential,
        "the_radial_mm": radial,
        "the_axial_mm": axial,
        "the_bed_mm": tuple(bed_mm),
        "the_usable_bed_mm": usable,
        "the_flat_on_bed_envelope_mm": flat,
        "the_flat_on_bed_fits": flat_fits,
        "the_fits": best is not None,
        "the_fitting_envelope_mm": best,
        "the_fitting_permutation": best_permutation,
    }


@dataclass(frozen=True)
class RootCoverResult:
    components: dict[str, cq.Shape]
    panel_names: tuple[str, ...]
    lower_panel_names: tuple[str, ...]
    upper_panel_names: tuple[str, ...]
    top_plate_attachment_panel_names: tuple[str, ...]
    motor_window_panels: tuple[str, ...]
    observation_window_panels: tuple[str, ...]
    type_c_service_panel: str
    raised_rib_centers_mm: tuple[float, ...]
    fastener_row_centers_mm: tuple[float, ...]
    inner_support_pad_count: int
    # *** (2026-12-07) *** AND **THE **INSERT **BOSS** *** -- *** AND **THESE **ARE **REPORTED,
    # *** **NOT **GUESSED** *** *** *** *** ***.
    insert_boss_count: int
    insert_boss_outer_diameter_mm: float
    insert_boss_depths_mm: tuple[float, ...]
    insert_counterbore_floor_mm: float
    nut_across_flats_mm: float
    nut_thickness_mm: float
    nut_bore_mm: float
    nut_pocket_across_flats_mm: float
    nut_shoulder_thickness_mm: float
    nut_through_diameter_mm: float
    nut_bosses: list
    #: *** (2026-12-09) *** **AND **THE **FASTENERS **THAT **THE **CHAMBER **WALL
    #: *** **CARRIES** *** **-- **THEIR **AXES**, *** **SO **THE **WALL-SIDE **NUT **BOSS
    #: *** **CAN **BE **BUILT **WITHOUT **RE-DERIVING **THE **POSITION**.
    wall_fastener_axes: list
    root_guard_name: str
    nominal_profile_circumdiameter_mm: float
    actual_panel_max_radial_diameter_mm: float
    actual_panel_assembly_bounds_mm: tuple[float, float, float]
    panel_height_mm: float
    nominal_profile_envelope_mm: tuple[float, float, float]
    profile_stations_mm: tuple[tuple[float, float], ...]
    # *** (2026-12-06) *** AND **THE **PRINT **ENVELOPE **OF **EVERY **PRINTED
    # *** **PIECE**, *** *** **MEASURED **ON **THE **BUILT **SOLID** *** *** *** *** *** -- *** AND
    # *** **THE **BED **IT **IS **MEASURED **AGAINST** *** *** *** *** ***.
    print_bed_mm: tuple[float, float, float]
    usable_bed_mm: tuple[float, float, float]
    panel_print_envelopes: dict[str, dict[str, Any]]
    root_guard_print_envelope: dict[str, Any]


def _unit(angle_deg: float) -> tuple[float, float, float]:
    angle = math.radians(angle_deg)
    return math.cos(angle), math.sin(angle), 0.0


def _hex_prism(circumradius_mm: float, z0_mm: float, height_mm: float) -> cq.Shape:
    points = [
        (
            circumradius_mm * math.cos(math.radians(index * 60.0)),
            circumradius_mm * math.sin(math.radians(index * 60.0)),
        )
        for index in range(6)
    ]
    return (
        cq.Workplane("XY")
        .workplane(offset=z0_mm)
        .polyline(points)
        .close()
        .extrude(height_mm)
        .val()
    )


def _hex_wire(circumradius_mm: float, z_mm: float) -> cq.Wire:
    points = [
        cq.Vector(
            circumradius_mm * math.cos(math.radians(index * 60.0)),
            circumradius_mm * math.sin(math.radians(index * 60.0)),
            z_mm,
        )
        for index in range(6)
    ]
    return cq.Wire.makePolygon(points + [points[0]])


def _hex_radial_boundary(circumradius_mm: float, angle_deg: float) -> float:
    face_normals = tuple(30.0 + 60.0 * index for index in range(6))
    delta_deg = min(
        abs((float(angle_deg) - normal_deg + 180.0) % 360.0 - 180.0)
        for normal_deg in face_normals
    )
    return circumradius_mm * math.cos(math.radians(30.0)) / math.cos(
        math.radians(delta_deg)
    )


def _face_box(
    normal_deg: float,
    normal_mm: float,
    tangent_mm: float,
    z_mm: float,
    width_mm: float,
    depth_mm: float,
    height_mm: float,
) -> cq.Shape:
    angle = normal_deg - 90.0
    return (
        cq.Workplane("XY")
        .box(width_mm, depth_mm, height_mm)
        .val()
        .rotate((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), angle)
        .translate(
            (
                normal_mm * math.cos(math.radians(normal_deg))
                + tangent_mm * math.cos(math.radians(normal_deg + 90.0)),
                normal_mm * math.sin(math.radians(normal_deg))
                + tangent_mm * math.sin(math.radians(normal_deg + 90.0)),
                z_mm,
            )
        )
    )


def _face_hole(
    normal_deg: float,
    normal_mm: float,
    tangent_mm: float,
    z_mm: float,
    radius_mm: float,
    length_mm: float,
    inward: bool = True,
) -> cq.Shape:
    normal = _unit(normal_deg)
    tangent = _unit(normal_deg + 90.0)
    sign = -1.0 if inward else 1.0
    start_normal = normal_mm if inward else normal_mm - length_mm
    start = cq.Vector(
        start_normal * normal[0] + tangent_mm * tangent[0],
        start_normal * normal[1] + tangent_mm * tangent[1],
        z_mm,
    )
    direction = cq.Vector(sign * normal[0], sign * normal[1], 0.0)
    return cq.Solid.makeCylinder(radius_mm, length_mm, start, direction)


def _profile_face_slope(
    profile_stations_mm: tuple[tuple[float, float], ...], z_mm: float
) -> float:
    for (za, ra), (zb, rb) in zip(
        profile_stations_mm, profile_stations_mm[1:]
    ):
        if za - 1e-8 <= z_mm <= zb + 1e-8:
            return math.cos(math.radians(30.0)) * (rb - ra) / (zb - za)
    raise ValueError(f"cover profile does not define z={z_mm:g} mm")


def _surface_outward_normal(normal_deg: float, face_slope: float) -> cq.Vector:
    radial = _unit(normal_deg)
    return cq.Vector(radial[0], radial[1], -face_slope).normalized()


def _oriented_face_hole(
    normal_deg: float,
    normal_mm: float,
    tangent_mm: float,
    z_mm: float,
    radius_mm: float,
    length_mm: float,
    outward_normal: cq.Vector,
    start_outside_mm: float = 0.1,
) -> cq.Shape:
    radial = _unit(normal_deg)
    tangent = _unit(normal_deg + 90.0)
    face_point = cq.Vector(
        normal_mm * radial[0] + tangent_mm * tangent[0],
        normal_mm * radial[1] + tangent_mm * tangent[1],
        z_mm,
    )
    start = face_point + outward_normal * start_outside_mm
    return cq.Solid.makeCylinder(radius_mm, length_mm, start, -outward_normal)


def _profile_frame(
    inner_radii_mm: tuple[float, float],
    outer_radii_mm: tuple[float, float],
    z_bounds_mm: tuple[float, float],
    bolt_radius_mm: float,
    bolt_offsets_mm: tuple[float, ...],
    bolt_z_values_mm: tuple[float, ...],
    tool_access_diameter_mm: float,
    tool_access_recess_depth_mm: float,
) -> cq.Shape:
    z0, z1 = z_bounds_mm
    outer = cq.Solid.makeLoft(
        [
            _hex_wire(outer_radii_mm[0], z0),
            _hex_wire(outer_radii_mm[1], z1),
        ],
        ruled=True,
    )
    inner = cq.Solid.makeLoft(
        [
            _hex_wire(inner_radii_mm[0], z0),
            _hex_wire(inner_radii_mm[1], z1),
        ],
        ruled=True,
    )
    frame = outer.cut(inner)
    face_slope = math.cos(math.radians(30.0)) * (
        inner_radii_mm[1] - inner_radii_mm[0]
    ) / (z1 - z0)
    for bolt_z in bolt_z_values_mm:
        fraction = (bolt_z - z0) / (z1 - z0)
        panel_radius = inner_radii_mm[0] + fraction * (
            inner_radii_mm[1] - inner_radii_mm[0]
        )
        outer_frame_radius = outer_radii_mm[0] + fraction * (
            outer_radii_mm[1] - outer_radii_mm[0]
        )
        panel_apothem = panel_radius * math.cos(math.radians(30.0))
        normal_offset = (
            (outer_frame_radius - panel_radius) * math.cos(math.radians(30.0))
            / math.sqrt(1.0 + face_slope * face_slope)
        )
        for normal_deg in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
            outward_normal = _surface_outward_normal(normal_deg, face_slope)
            for offset in bolt_offsets_mm:
                frame = frame.cut(
                    _oriented_face_hole(
                        normal_deg,
                        panel_apothem,
                        offset,
                        bolt_z,
                        bolt_radius_mm,
                        18.0,
                        outward_normal,
                        normal_offset + 0.1,
                    )
                )
                frame = frame.cut(
                    _oriented_face_hole(
                        normal_deg,
                        panel_apothem,
                        offset,
                        bolt_z,
                        tool_access_diameter_mm / 2.0,
                        tool_access_recess_depth_mm + 0.1,
                        outward_normal,
                        normal_offset + 0.1,
                    )
                )
    return frame.clean()


def _face_band_segment(
    normal_deg: float,
    inner_radii_mm: tuple[float, float],
    z_bounds_mm: tuple[float, float],
    radial_thickness_mm: float,
    panel_overlap_mm: float,
    edge_gap_mm: float,
    corner_gap_mm: float = 0.0,
) -> cq.Shape:
    """Create one flat-face rib that overlaps and fuses into its service panel."""
    normal = _unit(normal_deg)
    tangent = _unit(normal_deg + 90.0)
    z0, z1 = z_bounds_mm
    wires = []
    for radius, z_mm in zip(inner_radii_mm, (z0, z1)):
        panel_apothem = radius * math.cos(math.radians(30.0))
        outer_radius = radius + radial_thickness_mm
        outer_apothem = outer_radius * math.cos(math.radians(30.0))
        inner_half_width = radius / 2.0 - edge_gap_mm / 2.0
        outer_half_width = outer_radius / 2.0 - corner_gap_mm
        if inner_half_width <= 0.0 or outer_half_width <= 0.0:
            raise ValueError("armor rib width must remain positive")
        corners = (
            (panel_apothem - panel_overlap_mm, -inner_half_width),
            (outer_apothem, -outer_half_width),
            (outer_apothem, outer_half_width),
            (panel_apothem - panel_overlap_mm, inner_half_width),
        )
        points = [
            cq.Vector(
                normal_mm * normal[0] + tangent_mm * tangent[0],
                normal_mm * normal[1] + tangent_mm * tangent[1],
                z_mm,
            )
            for normal_mm, tangent_mm in corners
        ]
        wires.append(cq.Wire.makePolygon(points + [points[0]]))
    rib = cq.Solid.makeLoft(wires, ruled=True)
    if not rib.isValid() or len(rib.Solids()) != 1:
        raise ValueError("armor face rib must be one valid solid")
    return rib


def _face_inner_support_pad(
    normal_deg: float,
    outer_face_apothem_mm: float,
    panel_thickness_mm: float,
    z_mm: float,
    tangent_offset_mm: float,
    face_slope: float,
    tangent_width_mm: float,
    vertical_height_mm: float,
    inward_thickness_mm: float,
    panel_overlap_mm: float = 0.6,
) -> cq.Shape:
    """Make one local inner fastener pad, leaving the outside panel face flush."""
    dimensions = (
        panel_thickness_mm,
        tangent_width_mm,
        vertical_height_mm,
        inward_thickness_mm,
        panel_overlap_mm,
    )
    if any(not math.isfinite(value) or value <= 0.0 for value in dimensions):
        raise ValueError("inner support-pad dimensions must be finite and positive")

    radial = _unit(normal_deg)
    tangent_tuple = _unit(normal_deg + 90.0)
    tangent = cq.Vector(*tangent_tuple)
    outward_normal = _surface_outward_normal(normal_deg, face_slope)
    inner_apothem = outer_face_apothem_mm - panel_thickness_mm
    origin = cq.Vector(
        inner_apothem * radial[0] + tangent_offset_mm * tangent_tuple[0],
        inner_apothem * radial[1] + tangent_offset_mm * tangent_tuple[1],
        z_mm,
    )
    pad_plane = cq.Plane(
        origin=origin + outward_normal * panel_overlap_mm,
        xDir=tangent,
        normal=-outward_normal,
    )
    pad_surface_height = vertical_height_mm * math.sqrt(1.0 + face_slope**2)
    pad = (
        cq.Workplane(pad_plane)
        .rect(tangent_width_mm, pad_surface_height)
        .extrude(inward_thickness_mm + panel_overlap_mm)
        .val()
    )
    if not pad.isValid() or len(pad.Solids()) != 1:
        raise ValueError("inner fastener support pad must be one valid solid")
    return pad


def _the_material_end(panel, axis_point, axis_direction,
                      radius_mm: float, reach_mm: float = 24.0):
    """*** (2026-12-07) *** **WHERE **THE **PANEL's **MATERIAL **ENDS **ALONG **THE
    *** **HOLE's **AXIS** *** *** *** *** *** -- *** **AND **IT **IS **MEASURED** *** *** *** *** ***.

    # *** *** *** *** *** *** **AND **THE **PANEL **IS **NOT **A **UNIFORM **SLAB** *** *** *** *** *** --
    # *** *** *** *** *** *** **THE **RIB **ROWS **HAVE **A **RAISED **RIB **ON **THE **OUTSIDE**, *** **AND
    # *** *** *** *** *** *** **THE **PAD **ROWS **HAVE **AN **INNER **SUPPORT **PAD**, *** **AND
    # *** *** *** *** *** *** **THE **TWO **PUT **THE **MATERIAL's **END **AT **DIFFERENT **DEPTHS**
    # *** *** *** *** *** *** -- *** **3.6 mm **ON **THE **z=+60 **ROW **AND **6.5 mm **ON **THE
    # *** *** *** *** *** *** **PAD **ROWS** *** *** *** *** ***. *** **AND **THE **BOSS **MUST **START
    # *** *** *** *** *** *** **WHERE **THE **MATERIAL **ENDS**, *** **NOT **WHERE **A **FORMULA
    # *** *** *** *** *** *** **SAYS **IT **ENDS** *** *** *** *** ***. *** **SEE
    # *** *** *** *** *** [[the-panel-cannot-carry-the-thread-so-the-boss-carries-it]] *** *** *** *** ***.
    """

    # *** *** *** *** *** *** **AND **IT **IS **ONE **BOOLEAN** *** *** *** *** *** -- *** **A **CYLINDER
    # *** *** *** *** *** *** **ALONG **THE **AXIS **INTERSECTED **WITH **THE **PANEL** *** *** *** *** ***.
    probe = cq.Solid.makeCylinder(
        radius_mm, reach_mm,
        cq.Vector(*axis_point), cq.Vector(*axis_direction),
    )
    hit = panel.intersect(probe)
    if hit is None or hit.Volume() <= 1.0e-6:
        return None
    depths = []
    for vertex in hit.Vertices():
        depths.append((vertex.X - axis_point[0]) * axis_direction[0]
                      + (vertex.Y - axis_point[1]) * axis_direction[1]
                      + (vertex.Z - axis_point[2]) * axis_direction[2])
    return max(depths)


def _the_fastener_axis(
    normal_deg: float,
    base_face_apothem_mm: float,
    tangent_offset_mm: float,
    z_mm: float,
    face_slope: float,
    rib_surface_offset_mm: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """THE **FASTENER's **AXIS** *** **AND **ITS **OUTWARD **NORMAL** *** **-- **THE **ONE
    **PLACE **THAT **KNOWS **WHERE **A **COVER **FASTENER **IS**.

    *** *** *** *** *** AND **THIS **IS **A **FUNCTION **BECAUSE **THE **POSITION **IS **NOW
    # *** *** *** *** *** **NEEDED **IN **TWO **PLACES**: *** **THE **PANEL-SIDE **NUT **TRAP**
    # *** *** *** *** *** **AND **THE **WALL-SIDE **NUT **BOSS** *** **-- **AND **TWO **COPIES
    # *** *** *** *** *** **OF **A **GEOMETRIC **POSITION **IS **THE **SIGNAL **TO **MAKE **IT
    # *** *** *** *** *** **AN **IMPORT**. *** *** *** *** *** **SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    radial = _unit(normal_deg)
    tangent_tuple = _unit(normal_deg + 90.0)
    outward_normal = _surface_outward_normal(normal_deg, face_slope)
    face_point = (
        base_face_apothem_mm * radial[0] + tangent_offset_mm * tangent_tuple[0],
        base_face_apothem_mm * radial[1] + tangent_offset_mm * tangent_tuple[1],
        z_mm,
    )
    start = rib_surface_offset_mm + 0.1
    axis_point = (face_point[0] + outward_normal.x * start,
                  face_point[1] + outward_normal.y * start,
                  face_point[2] + outward_normal.z * start)
    return axis_point, (outward_normal.x, outward_normal.y, outward_normal.z)


def _the_nut_boss(
    panel: cq.Shape,
    normal_deg: float,
    base_face_apothem_mm: float,
    tangent_offset_mm: float,
    z_mm: float,
    face_slope: float,
    rib_surface_offset_mm: float,
    counterbore_recess_depth_mm: float,
    panel_thickness_mm: float,
    boss_outer_diameter_mm: float,
    boss_depth_mm: float,
    hex_across_flats_mm: float,
    shoulder_thickness_mm: float,
    through_diameter_mm: float,
    gusset_thickness_mm: float,
    gusset_length_mm: float,
):
    """*** (2026-12-07) *** **THE **NUT **TRAP **THAT **HOLDS **THE **M3 **NYLON **LOCK **NUT** *** *** *** *** ***.

    *** *** *** *** *** AND **IT **IS **A **TUBE **STANDING **ON **THE **PANEL's **INNER **FACE**,
    # *** *** *** *** *** *** **WITH **A **HEXAGONAL **BORE **AND **A **SHOULDER **AT **ITS **OUTER
    # *** *** *** *** *** *** **END** *** *** *** *** ***.

    # *** *** *** *** *** AND **THE **WHOLE **DESIGN **FALLS **OUT **OF **FOUR **FACTS **THAT **WERE
    # *** *** *** *** *** *** **MEASURED, **NOT **ASSUMED** *** *** *** *** ***:
    # *** *** *** *** *** *** **1. **A **M3 **NUT **HAS **A **THREADED **THROUGH **HOLE **OF **2.9 mm**,
    # *** *** *** *** *** *** **AND **AN **M3 **SCREW **IS **3.0 mm**, *** **SO **THE **SCREW **CANNOT
    # *** *** *** *** *** *** **PASS **THROUGH **THE **NUT** *** *** *** *** *** -- *** **IT **MUST
    # *** *** *** *** *** *** **ENTER **THE **NUT's **MOUTH** *** *** *** *** ***.
    # *** *** *** *** *** *** **2. **THE **NUT **IS **5.5 mm **ACROSS **FLATS **AND **6.35 mm **ACROSS
    # *** *** *** *** *** *** **CORNERS**, *** **SO **IT **CANNOT **PASS **THROUGH **THE **PANEL's
    # *** *** *** *** *** *** **OWN **Ø3.4 **HOLE** *** *** *** *** *** -- *** **IT **MUST **BE **PUT
    # *** *** *** *** *** *** **IN **FROM **INSIDE **THE **MACHINE** *** *** *** *** ***.
    # *** *** *** *** *** *** **3. **THE **SCREW **COMES **FROM **OUTSIDE**, *** **SO **THE **NUT's
    # *** *** *** *** *** *** **MOUTH **MUST **FACE **OUT** *** *** *** *** ***.
    # *** *** *** *** *** *** **4. **THE **PANEL's **OWN **Ø3.4 **HOLE **IS **ALREADY **THE **ONLY
    # *** *** *** *** *** *** **CHANNEL **FROM **OUTSIDE **TO **THE **NUT** *** *** *** *** ***.

    # *** *** *** *** *** AND **THE **SECTION **THROUGH **THE **AXIS**, *** **OUTSIDE **AT **THE **LEFT** *** *** *** *** ***:
    # *** *** *** *** *** *** *** *** *** **OUTSIDE** *** **THE **MACHINE** *** **INSIDE** *** *** *** *** *** ***:
    # *** *** *** *** *** *** *** *** +--------+---------+----------------------------------+---------+--------+
    # *** *** *** *** *** *** *** *** |  head  | the hole |          the nut, 2.4 mm       |  hex bore, 5.6 |
    # *** *** *** *** *** *** *** *** +--------+---------+----------------------------------+---------+--------+
    # *** *** *** *** *** *** *** ***                    |<--------- the boss, 5.0 mm ----->|
    # *** *** *** *** *** *** *** ***  the panel   |<-- the shoulder, 1.5 mm -->|            the open end
    # *** *** *** *** *** *** *** ***  0.3 mm of      the screw goes through the                (the nut is
    # *** *** *** *** *** *** *** ***  panel left      shoulder's Ø3.4 hole                     pushed in
    # *** *** *** *** *** *** *** ***  behind the      and into the nut's mouth                 from here)
    # *** *** *** *** *** *** *** ***  counterbore
    # *** *** *** *** *** *** *** ***                            the nut cannot come out: the shoulder is
    # *** *** *** *** *** *** *** ***                            Ø4.2, which is smaller than the nut's
    # *** *** *** *** *** *** *** ***                            6.35 mm across corners
    # *** *** *** *** *** *** *** *** +--------------------------------+  and the hex bore is 6.46 mm across
    # *** *** *** *** *** *** *** *** |         THE PANEL               |  corners, so the nut cannot turn

    # *** *** *** *** *** AND **THE **SHOULDER **IS **WHAT **HOLDS **THE **NUT**, *** **AND **THE **SCREW
    # *** *** *** *** *** *** **CLAMPS **THE **NUT **AGAINST **IT** *** *** *** *** *** -- *** **A **LOOSE
    # *** *** *** *** *** *** **NUT **INSIDE **A **SEALED **MACHINE **IS **A **MISSING **NUT** *** *** *** *** ***.

    # *** *** *** *** *** AND **THE **ORDER **OF **THE **BOOLEANS **IS **LOAD-BEARING** *** *** *** *** *** --
    # *** *** *** *** *** **THE **HEX **BORE **MUST **BE **CUT **OUT **OF **THE **FINISHED **PANEL**, ***
    # *** *** *** *** *** **AFTER **THE **BOSS **IS **FUSED **INTO **IT** *** *** *** *** ***. *** **SEE
    # *** *** *** *** *** [[the-order-of-the-booleans-is-part-of-the-design]] *** *** *** *** ***.
    """
    radial = _unit(normal_deg)
    tangent_tuple = _unit(normal_deg + 90.0)
    outward_normal = _surface_outward_normal(normal_deg, face_slope)
    inward = (-outward_normal.x, -outward_normal.y, -outward_normal.z)
    # *** AND **THE **HOLE's **AXIS **IS **THE **ONE **THE **SOURCE **DRILLED** *** *** *** *** ***,
    # *** **AND **IT **STARTS **0.1 mm **OUTSIDE **THE **SURFACE** *** *** *** *** ***.
    axis_point, _outward = _the_fastener_axis(
        normal_deg,
        base_face_apothem_mm,
        tangent_offset_mm,
        z_mm,
        face_slope,
        rib_surface_offset_mm,
    )
    # *** AND **THE **PANEL's **INNER **FACE **IS **MEASURED **ON **THE **BUILT **PANEL** *** *** *** *** ***.
    inner_face_t = _the_material_end(panel, axis_point, inward, 2.75)
    if inner_face_t is None:
        raise ValueError("no material was found behind a cover fastener hole")
    if inner_face_t <= counterbore_recess_depth_mm:
        raise ValueError(
            "the panel's inner face is at %.3f mm, which is not behind the "
            "counterbore floor at %.3f mm"
            % (inner_face_t, counterbore_recess_depth_mm))
    # *** AND **THE **BOSS **OVERLAPS **THE **PANEL **BY **0.6 mm**, *** **SO **IT **HAS **A **REAL
    # *** *** *** *** *** *** **BOND **AND **NOT **JUST **A **COPLANAR **TOUCH** *** *** *** *** *** -- *** **A
    # *** *** *** *** *** *** **CYLINDER **END **FLUSH **WITH **A **PLANE **HAS **ZERO **OVERLAP
    # *** *** *** *** *** *** **VOLUME** *** *** *** *** ***.
    overlap = 0.6
    boss_root_t = inner_face_t - overlap
    boss_origin = (axis_point[0] + inward[0] * boss_root_t,
                   axis_point[1] + inward[1] * boss_root_t,
                   axis_point[2] + inward[2] * boss_root_t)
    boss_plane = cq.Plane(
        origin=cq.Vector(*boss_origin),
        xDir=cq.Vector(*tangent_tuple),
        normal=cq.Vector(*inward),
    )
    boss = (
        cq.Workplane(boss_plane)
        .circle(boss_outer_diameter_mm / 2.0)
        .extrude(boss_depth_mm + overlap)
        .val()
    )
    # *** AND **THE **GUSSET **FINS **STAND **IN **THE **PLANES **THAT **CONTAIN **THE **AXIS **AND
    # *** *** *** *** *** *** **THE **TANGENTIAL **DIRECTION**, *** **SO **THEY **STAND **ON **THE
    # *** *** *** *** *** *** **BOSS's **SIDE **AND **NEVER **CROSS **THE **BORE** *** *** *** *** ***.
    for sign in (-1.0, 1.0):
        fin_plane = cq.Plane(
            origin=cq.Vector(*boss_origin),
            xDir=cq.Vector(*inward),
            normal=cq.Vector(*tangent_tuple),
        )
        fin = (
            cq.Workplane(fin_plane)
            .center(0.0, sign * (boss_outer_diameter_mm / 2.0
                                + gusset_length_mm / 2.0 - 0.5))
            .rect(boss_depth_mm + overlap, gusset_length_mm)
            .extrude(gusset_thickness_mm)
            .val()
        )
        boss = boss.fuse(fin).clean()
    # *** AND **THE **HEX **BORE **IS **CUT **FROM **THE **BOSS's **INNER **END **INWARD**, *** **AND
    # *** *** *** *** *** *** **IT **STOPS **AT **THE **SHOULDER** *** *** *** *** *** -- *** **THE
    # *** *** *** *** *** *** **HEXAGON **IS **BUILT **FROM **ITS **CIRCUMRADIUS**, *** **SO **THE
    # *** *** *** *** *** *** **ACROSS **FLATS **IS **2 * R * cos(30)** *** *** *** *** *** -- *** **AND
    # *** *** *** *** *** *** **THE **FIRST **VERSION **PASSED **THE **ACROSS **FLATS **STRAIGHT **INTO
    # *** *** *** *** *** *** **`polygon(diameter=)`, **WHICH **WANTS **THE **ACROSS **CORNERS**, ***
    # *** *** *** *** *** *** **AND **THE **POCKET **CAME **OUT **0.76 mm **TOO **NARROW** *** *** *** *** ***.
    hex_circumradius = hex_across_flats_mm / 2.0 / math.cos(math.radians(30.0))
    shoulder_t = inner_face_t + shoulder_thickness_mm
    shoulder_origin = (axis_point[0] + inward[0] * shoulder_t,
                       axis_point[1] + inward[1] * shoulder_t,
                       axis_point[2] + inward[2] * shoulder_t)
    shoulder_plane = cq.Plane(
        origin=cq.Vector(*shoulder_origin),
        xDir=cq.Vector(*tangent_tuple),
        normal=cq.Vector(*inward),
    )
    bore_depth = boss_depth_mm + overlap - shoulder_thickness_mm
    hex_bore = (
        cq.Workplane(shoulder_plane)
        .polygon(6, diameter=hex_circumradius * 2.0)
        .extrude(bore_depth)
        .val()
    )
    # *** AND **THE **SHOULDER's **HOLE **RUNS **FROM **THE **SHOULDER **ALL **THE **WAY **OUT**,
    # *** *** *** *** *** *** **SO **THE **SCREW **REACHES **THE **NUT's **MOUTH** *** *** *** *** ***.
    # *** AND **THE **CUTTER **STARTS **AT **THE **BOSS's **ROOT**, *** **NOT **AT **THE **SHOULDER's
    # *** *** *** *** *** **PLANE** *** *** *** *** *** -- *** **THE **SHOULDER **IS **THE **BOSS's
    # *** *** *** *** *** *** **MATERIAL **BETWEEN **THE **ROOT **AND **THE **SHOULDER's **PLANE**,
    # *** *** *** *** *** *** **AND **IT **IS **THE **PART **THAT **CARRIES **THE **SCREW** *** *** *** *** ***.
    # *** *** *** *** *** *** **THE **FIRST **VERSION **STARTED **THE **CUTTER **AT **THE **SHOULDER's
    # *** *** *** *** *** *** **PLANE, *** **WHICH **IS **ALREADY **VOID**, *** **SO **THE **HOLE **NEVER
    # *** *** *** *** *** *** **WENT **THROUGH **THE **SHOULDER **AT **ALL** *** *** *** *** ***.
    through = cq.Solid.makeCylinder(
        through_diameter_mm / 2.0, shoulder_thickness_mm + overlap + 0.1,
        cq.Vector(*boss_origin), cq.Vector(*inward),
    )
    cutter = hex_bore.fuse(through).clean()
    if not boss.isValid() or len(boss.Solids()) != 1:
        raise ValueError("the nut boss must be one valid solid")
    # *** AND **THE **BOSS **REPORTS **ITS **OWN **AXIAL **GEOMETRY**, *** **ALL **OF **IT **IN **THE
    # *** *** *** *** *** **SOURCE **FRAME** *** *** *** *** *** -- *** **THAT **IS**, *** **MEASURED **FROM
    # *** *** *** *** *** **THE **ORIGIN **THE **SOURCE **HOLE **WAS **DRILLED **FROM** *** *** *** *** ***.
    # *** *** *** *** *** **AND **THE **CHECK **COMPARES **THE **PRODUCT's **OWN **AXIAL **DISTANCES
    # *** *** *** *** *** **AGAINST **THESE** *** *** *** *** *** -- *** **THE **DISTANCES **ARE
    # *** *** *** *** *** **ORIGIN-FREE**, *** **SO **THE **OCC **FACE's **ARBITRARY **AXIS **ORIGIN**
    # *** *** *** *** *** **CANNOT **AFFECT **THE **COMPARISON** *** *** *** *** ***. *** **SEE
    # *** *** *** *** *** [[consistency-is-not-correctness]] *** *** *** *** ***.
    geometry = {
        "the_axis_point": tuple(round(value, 5) for value in axis_point),
        "the_axis_outward": tuple(round(value, 5) for value in outward_normal),
        "the_rib_surface_offset_mm": round(rib_surface_offset_mm, 4),
        "the_inner_face_t_mm": round(inner_face_t, 4),
        "the_shoulder_t_mm": round(shoulder_t, 4),
        "the_boss_root_t_mm": round(boss_root_t, 4),
        "the_boss_tip_t_mm": round(boss_root_t + boss_depth_mm + overlap, 4),
        "the_counterbore_floor_t_mm": round(
            rib_surface_offset_mm + 0.1 + counterbore_recess_depth_mm, 4),
        "the_boss_depth_mm": round(boss_depth_mm, 4),
        # *** AND **THE **TWO **SIZES **THE **NEGATIVE **CONTROL **NEEDS **TO **BREAK **THE
        # *** *** *** *** *** **GEOMETRY** *** *** *** *** *** -- *** **A **TEST **MUST **BREAK **THE
        # *** *** *** *** *** **PRODUCT, *** **NOT **A **REPORTED **NUMBER** *** *** *** *** ***.
        "the_hex_across_flats_mm": round(hex_across_flats_mm, 4),
        "the_boss_outer_diameter_mm": round(boss_outer_diameter_mm, 4),
        "the_through_diameter_mm": round(through_diameter_mm, 4),
        "the_shoulder_thickness_mm": round(shoulder_thickness_mm, 4),
        "the_bore_depth_mm": round(bore_depth, 4),
    }
    return boss, cutter, geometry


def _the_validate_the_nut_trap(
    boss_od: float,
    boss_depths: tuple,
    boss_gusset: tuple,
    nut_across_flats: float,
    nut_thickness: float,
    nut_bore: float,
    hex_across_flats: float,
    shoulder_thickness: float,
    through_diameter: float,
):
    """THE **NUT **TRAP's **OWN **RULES**, *** **AND **THEY **ARE **ENFORCED **BEFORE **ANYTHING
    *** **IS **CUT** *** *** *** *** ***.

    *** *** *** *** *** AND **THEY **ARE **THE **FIRST **LINE **OF **DEFENCE**, *** **AND **THE
    *** *** *** *** *** **NEGATIVE **CONTROL **IS **ALLOWED **TO **STEP **OVER **THEM**, *** **BECAUSE
    *** *** *** *** *** **ITS **WHOLE **PURPOSE **IS **TO **BUILD **A **COVER **THAT **SHOULD **NOT
    *** *** *** *** *** **EXIST** *** *** *** *** ***.
    """
    # *** AND **THE **SHOULDER **MUST **BE **THICK **ENOUGH **TO **CARRY **THE **SCREW** *** *** *** *** ***.
    if shoulder_thickness < 1.0:
        raise ValueError(
            "the shoulder of %.2f mm is too thin to carry the screw's load"
            % shoulder_thickness)
    # *** AND **THE **BOSS **MUST **BE **DEEP **ENOUGH **TO **HOLD **THE **NUT** *** *** *** *** ***.
    for depth in boss_depths:
        if depth < shoulder_thickness + nut_thickness + 1.0:
            raise ValueError(
                "a boss of %.2f mm cannot hold a %.2f mm nut behind a %.2f mm shoulder"
                % (depth, nut_thickness, shoulder_thickness))
    # *** AND **EVERY **SIZE **MUST **BE **FINITE **AND **POSITIVE** *** *** *** *** ***.
    if not all(
        math.isfinite(value) and value > 0.0
        for value in (
            boss_od,
            nut_across_flats,
            nut_thickness,
            nut_bore,
            hex_across_flats,
            shoulder_thickness,
            through_diameter,
            boss_gusset[0],
            boss_gusset[1],
        )
    ):
        raise ValueError("the insert boss dimensions must be finite and positive")
    # *** AND **THE **POCKET **MUST **CLEAR **THE **NUT's **CORNERS** *** *** *** *** ***.
    if hex_across_flats * 2.0 / (3.0 ** 0.5) <= nut_across_flats * 2.0 / (3.0 ** 0.5):
        raise ValueError("the hex pocket must clear the nut's corners")
    # *** AND **THE **THROUGH **HOLE **MUST **CLEAR **THE **NUT's **BORE** *** *** *** *** ***.
    if through_diameter < nut_bore:
        raise ValueError("the through hole must clear the nut's bore")


def build_root_cover(contract: Any, with_boss: bool = True,
                     geometry_override: dict[str, Any] | None = None) -> RootCoverResult:
    """THE **COVER**, *** **AND **`with_boss=False` **BUILDS **THE **PANELS **WITHOUT **ANY **BOSS** *** *** *** *** ***.

    *** *** *** *** *** AND **THAT **IS **THE **BASELINE **THE **CLASH **CHECK **COMPARES **AGAINST** *** *** *** *** *** --
    # *** *** *** *** *** *** **THE **OLD **PANELS **ALREADY **CLASH **WITH **THE **MOTOR **CHAMBER**,
    # *** *** *** *** *** *** **AND **A **CHECK **THAT **REPORTS **THE **ABSOLUTE **VOLUME **CANNOT
    # *** *** *** *** *** *** **TELL **THE **NEW **CLASH **FROM **THE **OLD **ONE** *** *** *** *** ***.
    # *** *** *** *** *** *** **SEE [[the-cover-panels-bolt-to-nothing]] *** *** *** *** ***.

    *** *** *** *** *** AND **`geometry_override` **REPLACES **THE **NUT **TRAP's **SIZES**, *** **SO **THE
    # *** *** *** *** *** *** **NEGATIVE **CONTROL **CAN **BREAK **THE **GEOMETRY** *** *** *** *** *** -- *** **A
    # *** *** *** *** *** *** **TEST **THAT **PATCHES **A **REPORTED **NUMBER **TESTS **NOTHING** *** *** *** *** ***.
    """
    cfg = contract.integration["root_cover"]
    outer_radius = float(cfg["outer_circumradius_mm"])
    panel_thickness = float(cfg["panel_thickness_mm"])
    z0, z1 = (float(value) for value in cfg["panel_z_bounds_mm"])
    height = z1 - z0
    split_z = float(cfg["panel_split_z_mm"])
    edge_gap = float(cfg["panel_edge_gap_mm"])
    frame_height = float(cfg["frame_height_mm"])
    frame_radial_thickness = float(cfg["frame_radial_thickness_mm"])
    if not math.isfinite(frame_radial_thickness) or frame_radial_thickness <= 0.0:
        raise ValueError("cover frame radial thickness must be finite and positive")
    surround_width = float(cfg["window_surround_width_mm"])
    surround_proud = float(cfg["window_surround_proud_mm"])
    surround_corner_clip = float(cfg["window_surround_corner_clip_mm"])
    surround_reveal = float(cfg["window_surround_reveal_mm"])
    if not all(
        math.isfinite(value) and value > 0.0
        for value in (
            surround_width,
            surround_proud,
            surround_corner_clip,
            surround_reveal,
        )
    ):
        raise ValueError("cover window surrounds require finite positive dimensions")
    fastener_row_centers = tuple(
        float(value) for value in cfg["fastener_row_z_centers_mm"]
    )
    raised_rib_centers = tuple(
        float(value) for value in cfg["raised_rib_z_centers_mm"]
    )
    if len(fastener_row_centers) != 4 or len(raised_rib_centers) != 2:
        raise ValueError("cover requires four fastener rows and two raised ribs")
    if any(center not in fastener_row_centers for center in raised_rib_centers):
        raise ValueError("each raised armor rib must align with a fastener row")
    # *** (2026-12-07) *** **THE **NUT **BOSS** *** -- *** AND **THE **PARAMETERS **ARE
    # *** **READ **WITH **DEFAULTS**, *** **SO **THE **v27's **CONTRACT **FILE **IS **NEVER
    # *** **EDITED** *** *** *** *** ***. *** **THE **REASON **THE **BOSS **EXISTS **IS **THAT
    # *** **THE **PANEL's **OWN **MATERIAL **BEHIND **THE **COUNTERBORE **IS **ONLY **1.50 mm
    # *** **ON **THE **z=+60 **ROW** *** *** *** *** ***, *** **SO **THE **PANEL **CANNOT **CARRY
    # *** **THE **THREAD** *** *** *** *** *** -- *** **THE **METAL **NUT **CARRIES **IT** *** *** *** *** ***.
    boss_od = float(cfg.get("insert_boss_outer_diameter_mm", 8.0))
    if not with_boss:
        boss_od = 0.0
    # *** AND **THE **BOSS **DEPTH **IS **NOT **THE **SAME **ON **EVERY **ROW** *** *** *** *** *** --
    # *** *** *** *** *** **MEASURED **ON **THE **v27**: *** **THE **z=-84 **AND **z=-76 **ROWS **HAVE
    # *** *** *** *** *** **THE **MOTOR **CHAMBER's **WALL **13.0 mm **BEHIND **THE **HOLE**, *** **AND
    # *** *** *** *** *** **THE **z=-232 **AND **z=+60 **ROWS **HAVE **NOTHING **AT **ALL **BEHIND
    # *** *** *** *** *** **THEM** *** *** *** *** ***. *** **SO **THE **TWO **ROWS **THAT **FACE **THE
    # *** *** *** *** *** **MOTOR **CHAMBER **GET **A **SHALLOWER **BOSS** *** *** *** *** ***. *** **SEE
    # *** *** *** *** *** [[the-cover-panels-bolt-to-nothing]] *** *** *** *** ***.
    boss_depths = tuple(
        float(value)
        for value in cfg.get("insert_boss_depth_mm", (6.5, 5.0, 5.0, 6.5))
    )
    if len(boss_depths) != len(fastener_row_centers):
        raise ValueError("the insert boss depth list must have one entry per fastener row")
    # *** (2026-12-09) *** **AND **SCHEME B: *** **THE **ROWS **THAT **THE **CHAMBER **WALL
    # *** *** *** *** *** **CARRIES** *** **-- **THE **NUT **IS **ON **THE **WALL's **INNER
    # *** *** *** *** *** **FACE**, *** **AND **NOT **ON **THE **PANEL** *** *** *** *** ***. *** *** *** *** ***
    # *** *** *** *** *** **AND **SO **THOSE **ROWS **MUST **NOT **ALSO **GET **A **PANEL-SIDE
    # *** *** *** *** *** **NUT **TRAP** *** **-- **ONE **SCREW, **TWO **NUTS, **IS **NOT **A
    # *** *** *** *** *** **JOINT** *** **AND **IT **IS **NOT **WHAT **THE **DRAWING **SAYS**.
    # *** *** *** *** *** **THE **PANEL **SIDE **OF **THOSE **ROWS **IS **A **PLAIN **CLEARANCE
    # *** *** *** *** *** **HOLE**, *** **AND **THE **SCREW **RUNS **THROUGH **THE **PANEL,
    # *** *** *** *** *** **THROUGH **THE **WALL, **AND **INTO **THE **WALL-SIDE **NUT**.
    # *** *** *** *** *** **THE **ROWS **ARE **READ **FROM **THE **CONFIG**, *** **NOT **HARD-
    # *** *** *** *** *** **CODED**, *** **SO **THE **v27 **AND **THE **v30 **CAN **DIFFER**.
    # *** *** *** *** *** **SEE **[[the-middle-row-fastener-needs-no-offset-change]] **AND
    # *** *** *** *** *** **SEE `physics_review/v30_machine_nut_boss.py`.
    wall_carried_rows = tuple(
        float(value)
        for value in cfg.get("wall_fastener_row_z_centers_mm", ())
    )
    unknown_wall_rows = [
        value for value in wall_carried_rows
        if value not in fastener_row_centers
    ]
    if unknown_wall_rows:
        raise ValueError(
            "the wall-carried fastener rows %s are not cover fastener rows"
            % (unknown_wall_rows,))
    boss_gusset = (
        float(cfg.get("insert_boss_gusset_thickness_mm", 2.0)),
        float(cfg.get("insert_boss_gusset_length_mm", 5.0)),
    )
    # *** AND **THE **RECEIVER **IS **AN **M3 **NYLON **LOCK **NUT** *** *** *** *** *** -- *** **THE
    # *** *** *** *** *** **USER's **OWN **DECISION **ON **2026-12-07**, *** **BECAUSE **A **BRASS
    # *** *** *** *** *** **HEAT-SET **INSERT **NEEDS **A **HOT **SOLDER **IRON **AND **A **CONTROLLED
    # *** *** *** *** *** **PLATE**, *** **AND **THE **LAB **HAS **NO **SUCH **PROCESS** *** *** *** *** ***.
    nut_across_flats = float(cfg.get("nut_across_flats_mm", 5.5))
    nut_thickness = float(cfg.get("nut_thickness_mm", 2.4))
    nut_bore = float(cfg.get("nut_bore_mm", 2.9))
    # *** AND **THE **HEX **POCKET **MUST **CLEAR **THE **NUT's **CORNERS** *** *** *** *** *** -- *** **AN
    # *** *** *** *** *** **M3 **NUT **IS **5.5 mm **ACROSS **FLATS **AND **6.35 mm **ACROSS
    # *** *** *** *** *** **CORNERS**, *** **SO **THE **POCKET **IS **CUT **AT **5.7 mm **ACROSS
    # *** *** *** *** *** **FLATS, *** **WHICH **IS **6.58 mm **ACROSS **CORNERS** *** *** *** *** ***.
    hex_across_flats = float(cfg.get("nut_pocket_across_flats_mm", 5.6))
    # *** AND **THE **SHOULDER **IS **THE **PART **THAT **HOLDS **THE **NUT** *** *** *** *** *** -- *** **IT
    # *** *** *** *** *** **IS **A **DISC **AT **THE **OUTER **END **OF **THE **BOSS**, *** **WITH **A
    # *** *** *** *** *** **Ø3.4 **HOLE **IN **IT**, *** **AND **THE **NUT's **MOUTH **RIM **BEARS
    # *** *** *** *** *** **AGAINST **IT** *** *** *** *** ***. *** **IT **MUST **BE **THICK **ENOUGH
    # *** *** *** *** *** **TO **CARRY **THE **SCREW's **CLAMPING **LOAD** *** *** *** *** ***.
    shoulder_thickness = float(cfg.get("nut_shoulder_thickness_mm", 1.5))
    # *** AND **THE **THROUGH **HOLE **IS **THE **PANEL's **OWN **Ø3.4 **CLEARANCE **HOLE**, *** **AND **IT
    # *** *** *** *** *** **RUNS **ALL **THE **WAY **OUT **OF **THE **MACHINE** *** *** *** *** *** -- *** **SO
    # *** *** *** *** *** **THE **SCREW **CAN **PASS **THROUGH **THE **NUT** *** *** *** *** ***.
    through_diameter = float(cfg.get("nut_through_diameter_mm", 3.4))

    # *** AND **THE **NEGATIVE **CONTROL's **BREAKS **GO **HERE** *** *** *** *** *** -- *** **THEY **CHANGE
    # *** *** *** *** *** **THE **GEOMETRY **THAT **IS **ACTUALLY **BUILT**, *** **NOT **A **NUMBER **THAT
    # *** *** *** *** *** **IS **ONLY **REPORTED** *** *** *** *** ***.
    if geometry_override:
        boss_od = float(geometry_override.get("insert_boss_outer_diameter_mm", boss_od))
        boss_depths = tuple(
            float(value)
            for value in geometry_override.get("insert_boss_depth_mm", boss_depths)
        )
        hex_across_flats = float(
            geometry_override.get("nut_pocket_across_flats_mm", hex_across_flats))
        shoulder_thickness = float(
            geometry_override.get("nut_shoulder_thickness_mm", shoulder_thickness))
        through_diameter = float(
            geometry_override.get("nut_through_diameter_mm", through_diameter))

    # *** AND **THE **NEGATIVE **CONTROL **MUST **BE **ABLE **TO **BUILD **A **BROKEN **COVER**,
    # *** *** *** *** *** **SO **IT **CAN **REACH **THE **CHECK **AND **PROVE **THAT **THE **CHECK
    # *** *** *** *** *** **CAN **FIRE** *** *** *** *** *** -- *** **AND **THAT **MEANS **THE
    # *** *** *** *** *** **VALIDATIONS **BELOW **MUST **BE **SKIPPED **WHEN **A **BREAK **IS **ASKED
    # *** *** *** *** *** **FOR** *** *** *** *** ***. *** **THE **VALIDATIONS **ARE **STILL **THE
    # *** *** *** *** *** **FIRST **LINE **OF **DEFENCE **IN **THE **REAL **BUILD** *** *** *** *** ***.
    if with_boss and not (geometry_override
                          and geometry_override.get("the_skip_the_validations")):
        _the_validate_the_nut_trap(
            boss_od, boss_depths, boss_gusset, nut_across_flats, nut_thickness,
            nut_bore, hex_across_flats, shoulder_thickness, through_diameter,
        )
    profile_stations = tuple(
        (float(z_mm), float(radius_mm))
        for z_mm, radius_mm in cfg["panel_profile_stations_mm"]
    )
    if len(profile_stations) < 2:
        raise ValueError("cover panel profile requires at least two stations")
    if any(
        not math.isfinite(z_mm) or not math.isfinite(radius_mm)
        for z_mm, radius_mm in profile_stations
    ):
        raise ValueError("cover panel profile stations and radii must be finite")

    if any(
        first[0] >= second[0]
        for first, second in zip(profile_stations, profile_stations[1:])
    ):
        raise ValueError("cover panel profile stations must increase in Z")
    if any(radius <= 0.0 for _, radius in profile_stations):
        raise ValueError("cover panel profile radii must be positive")
    if (
        abs(profile_stations[0][0] - z0) > 1e-6
        or abs(profile_stations[-1][0] - z1) > 1e-6
        or not any(abs(z_mm - split_z) <= 1e-6 for z_mm, _ in profile_stations)
    ):
        raise ValueError("cover profile must include panel bounds and the split plane")
    if abs(
        next(radius for z_mm, radius in profile_stations if abs(z_mm - split_z) <= 1e-6)
        - outer_radius
    ) > 1e-6:
        raise ValueError("cover split radius must match outer_circumradius_mm")
    bolt_radius = float(cfg["panel_fastener_diameter_mm"]) / 2.0
    bolt_offsets = tuple(float(value) for value in cfg["panel_fastener_tangent_offsets_mm"])
    fastener_pad_width = float(cfg["panel_fastener_pad_tangent_width_mm"])
    counterbore_recess_depth = float(cfg["panel_fastener_recess_depth_mm"])
    normals = THE_FACE_NORMALS_DEG

    def radius_at(z_mm: float) -> float:
        for (za, ra), (zb, rb) in zip(profile_stations, profile_stations[1:]):
            if za - 1e-8 <= z_mm <= zb + 1e-8:
                fraction = (z_mm - za) / (zb - za)
                return ra + fraction * (rb - ra)
        raise ValueError(f"cover profile does not define z={z_mm:g} mm")

    def panel_solid(normal_deg: float, za: float, zb: float) -> cq.Shape:
        normal = _unit(normal_deg)
        tangent = _unit(normal_deg + 90.0)

        def section(z_mm: float) -> cq.Wire:
            apothem = radius_at(z_mm) * math.cos(math.radians(30.0))
            half_width = radius_at(z_mm) / 2.0 - edge_gap / 2.0
            corners = []
            for normal_offset, tangent_offset in (
                (apothem, -half_width),
                (apothem, half_width),
                (apothem - panel_thickness, half_width),
                (apothem - panel_thickness, -half_width),
            ):
                corners.append(
                    cq.Vector(
                        normal_offset * normal[0] + tangent_offset * tangent[0],
                        normal_offset * normal[1] + tangent_offset * tangent[1],
                        z_mm,
                    )
                )
            return cq.Wire.makePolygon(corners + [corners[0]])

        z_stations = [za]
        z_stations.extend(
            z_mm for z_mm, _ in profile_stations if za + 1e-8 < z_mm < zb - 1e-8
        )
        z_stations.append(zb)
        return cq.Solid.makeLoft([section(z_mm) for z_mm in z_stations], ruled=True)

    def cut_window(
        panel: cq.Shape,
        normal_deg: float,
        z_mm: float,
        window: tuple[float, float],
        panel_z_bounds: tuple[float, float],
    ) -> cq.Shape:
        width_mm, height_mm = (float(value) for value in window)
        window_z0 = z_mm - height_mm / 2.0
        window_z1 = z_mm + height_mm / 2.0
        panel_z0, panel_z1 = panel_z_bounds
        if window_z0 < panel_z0 - 1e-6 or window_z1 > panel_z1 + 1e-6:
            raise ValueError("cover service window must fit within its assigned panel Z bounds")
        face_center = radius_at(z_mm) * math.cos(math.radians(30.0)) - panel_thickness / 2.0
        window_stations = [window_z0, window_z1]
        window_stations.extend(
            station_z
            for station_z, _ in profile_stations
            if window_z0 < station_z < window_z1
        )
        maximum_profile_offset = max(
            abs(
                radius_at(station_z) * math.cos(math.radians(30.0))
                - panel_thickness / 2.0
                - face_center
            )
            for station_z in window_stations
        )
        cutter_depth = panel_thickness + 2.0 + 2.0 * maximum_profile_offset
        return panel.cut(
            _face_box(
                normal_deg,
                face_center,
                0.0,
                z_mm,
                width_mm,
                cutter_depth,
                height_mm,
            )
        )

    def add_window_surround(
        panel: cq.Shape,
        normal_deg: float,
        z_mm: float,
        window: tuple[float, float],
    ) -> cq.Shape:
        width_mm, height_mm = (float(value) for value in window)
        segment = next(
            (first, second)
            for first, second in zip(profile_stations, profile_stations[1:])
            if first[0] - 1e-8 <= z_mm <= second[0] + 1e-8
        )
        (za, ra), (zb, rb) = segment
        face_slope = math.cos(math.radians(30.0)) * (rb - ra) / (zb - za)
        normal_angle = math.radians(normal_deg)
        normal_scale = math.sqrt(1.0 + face_slope * face_slope)
        face_normal = cq.Vector(
            math.cos(normal_angle) / normal_scale,
            math.sin(normal_angle) / normal_scale,
            -face_slope / normal_scale,
        )
        tangent = cq.Vector(
            math.cos(math.radians(normal_deg + 90.0)),
            math.sin(math.radians(normal_deg + 90.0)),
            0.0,
        )
        face_apothem = radius_at(z_mm) * math.cos(math.radians(30.0))
        face_center = cq.Vector(
            face_apothem * math.cos(normal_angle),
            face_apothem * math.sin(normal_angle),
            z_mm,
        )
        projected_height = height_mm * normal_scale
        outer_width = width_mm + 2.0 * (surround_width + surround_reveal)
        outer_height = projected_height + 2.0 * (surround_width + surround_reveal)
        clip = min(surround_corner_clip, outer_width / 2.0, outer_height / 2.0)
        outline = [
            (-outer_width / 2.0 + clip, -outer_height / 2.0),
            (outer_width / 2.0 - clip, -outer_height / 2.0),
            (outer_width / 2.0, -outer_height / 2.0 + clip),
            (outer_width / 2.0, outer_height / 2.0 - clip),
            (outer_width / 2.0 - clip, outer_height / 2.0),
            (-outer_width / 2.0 + clip, outer_height / 2.0),
            (-outer_width / 2.0, outer_height / 2.0 - clip),
            (-outer_width / 2.0, -outer_height / 2.0 + clip),
        ]
        surround_plane = cq.Plane(
            origin=face_center - face_normal * 0.2,
            xDir=tangent,
            normal=face_normal,
        )
        surround = (
            cq.Workplane(surround_plane)
            .polyline(outline)
            .close()
            .extrude(surround_proud + 0.2)
            .val()
        )
        opening_plane = cq.Plane(
            origin=face_center - face_normal * 0.3,
            xDir=tangent,
            normal=face_normal,
        )
        opening = (
            cq.Workplane(opening_plane)
            .rect(
                width_mm + 2.0 * surround_reveal,
                projected_height + 2.0 * surround_reveal,
            )
            .extrude(surround_proud + 0.6)
            .val()
        )
        return panel.fuse(surround.cut(opening)).clean()

    components: dict[str, cq.Shape] = {}
    panel_names: list[str] = []
    lower_panel_names: list[str] = []
    upper_panel_names: list[str] = []
    motor_window_panels: list[str] = []
    observation_window_panels: list[str] = []
    clip_radius = max(radius for _, radius in profile_stations) + surround_proud + 10.0
    region_specs = (
        ("lower", z0, split_z, fastener_row_centers[:2]),
        ("upper", split_z, z1, fastener_row_centers[2:]),
    )
    normal_to_index = {normal: index for index, normal in enumerate(normals, start=1)}
    motor_normals = {90.0, 210.0, 330.0}
    observation_normals = {
        float(value) for value in cfg["observation_window_normals_deg"]
    }
    motor_z = float(cfg["motor_window_center_z_mm"])
    observation_z = float(cfg["observation_window_center_z_mm"])
    service_z = float(cfg["m12_service_window_center_z_mm"])
    type_c_service_panel = ""

    for normal_deg in normals:
        index = normal_to_index[normal_deg]
        for region, panel_z0, panel_z1, _region_row_centers in region_specs:
            panel_name = f"fixed_cover_{region}_panel_{index:02d}"
            panel = panel_solid(normal_deg, panel_z0, panel_z1)
            if region == "upper" and normal_deg in motor_normals:
                panel = cut_window(
                    panel,
                    normal_deg,
                    motor_z,
                    tuple(cfg["motor_window_mm"]),
                    (panel_z0, panel_z1),
                )
                panel = add_window_surround(
                    panel,
                    normal_deg,
                    motor_z,
                    tuple(cfg["motor_window_mm"]),
                )
                motor_window_panels.append(panel_name)
            if region == "lower" and normal_deg in observation_normals:
                panel = cut_window(
                    panel,
                    normal_deg,
                    observation_z,
                    tuple(cfg["observation_window_mm"]),
                    (panel_z0, panel_z1),
                )
                panel = add_window_surround(
                    panel,
                    normal_deg,
                    observation_z,
                    tuple(cfg["observation_window_mm"]),
                )
                observation_window_panels.append(panel_name)
            if region == "lower" and normal_deg == 270.0:
                panel = cut_window(
                    panel,
                    normal_deg,
                    service_z,
                    tuple(cfg["m12_service_window_mm"]),
                    (panel_z0, panel_z1),
                )
                panel = add_window_surround(
                    panel,
                    normal_deg,
                    service_z,
                    tuple(cfg["m12_service_window_mm"]),
                )
                type_c_service_panel = panel_name
                # The M12 bezel reaches the bottom armor band. Trim only its
                # proud outer lip across that 8 mm band height, leaving the
                # panel wall and the complete ring fastener seats intact.
                access_z = fastener_row_centers[0]
                access_slope = _profile_face_slope(tuple(profile_stations), access_z)
                access_normal = _surface_outward_normal(normal_deg, access_slope)
                access_apothem = radius_at(access_z) * math.cos(
                    math.radians(30.0)
                )
                angle = math.radians(normal_deg)
                tangent = _unit(normal_deg + 90.0)
                face_point = cq.Vector(
                    access_apothem * math.cos(angle),
                    access_apothem * math.sin(angle),
                    access_z,
                )
                service_outer_width = (
                    float(cfg["m12_service_window_mm"][0])
                    + 2.0 * (surround_width + surround_reveal)
                    + 1.0
                )
                bezel_band_trim = (
                    cq.Workplane(
                        cq.Plane(
                            origin=face_point,
                            xDir=tangent,
                            normal=access_normal,
                        )
                    )
                    .rect(service_outer_width, frame_height + 0.2)
                    .extrude(surround_proud + 0.1)
                    .val()
                )
                panel = panel.cut(bezel_band_trim).clean()
                # The lower screw row overlaps the proud M12 service-window
                # surround at the two M3 axes. Retain the screw-seat annuli in
                # both the panel and the bottom ring.
                access_radius = float(
                    cfg["panel_tool_access_relief_diameter_mm"]
                ) / 2.0
                for offset in bolt_offsets:
                    access_relief = _oriented_face_hole(
                        normal_deg,
                        access_apothem,
                        offset,
                        access_z,
                        access_radius,
                        surround_proud + 0.1,
                        access_normal,
                        start_outside_mm=surround_proud + 0.1,
                    )
                    panel = panel.cut(access_relief)
            panel_height_clip = cq.Solid.makeBox(
                2.0 * clip_radius,
                2.0 * clip_radius,
                panel_z1 - panel_z0,
                cq.Vector(-clip_radius, -clip_radius, panel_z0),
            )
            # Sloped-face bezels can extend slightly beyond the segment end
            # planes; keep each printable piece within its nominal Z bounds.
            panel = panel.intersect(panel_height_clip).clean()
            components[panel_name] = panel
            panel_names.append(panel_name)
            (lower_panel_names if region == "lower" else upper_panel_names).append(
                panel_name
            )

    fastener_specs = tuple(
        (
            row_z,
            row_z - frame_height / 2.0,
            row_z + frame_height / 2.0,
        )
        for row_z in fastener_row_centers
    )
    central_seam_z = float(cfg["central_band_seam_z_mm"])
    central_seam_height = float(cfg["central_band_seam_height_mm"])
    central_seam_recess = float(cfg["central_band_seam_radial_recess_mm"])
    if central_seam_height <= 0.0 or central_seam_recess <= 0.0:
        raise ValueError("central armor seam dimensions must be positive")
    seam_apothem = radius_at(central_seam_z) * math.cos(math.radians(30.0))
    inner_support_pad_count = 0
    insert_boss_count = 0
    # *** AND **THE **MEASURED **GEOMETRY **OF **EVERY **BOSS**, *** **KEYED **BY **THE **PANEL **AND
    # *** *** *** *** *** **THE **ROW** *** *** *** *** *** -- *** **SO **THE **CHECK **CAN **CROSS-CHECK
    # *** *** *** *** *** **ITS **OWN **PROFILE **AGAINST **THE **CONSTRUCTION** *** *** *** *** ***.
    nut_bosses = []
    #: *** (2026-12-09) *** **AND **THE **WALL-CARRIED **FASTENER's **AXES** *** **-- **THE
    #: *** **SINGLE **SOURCE **OF **THE **POSITION** *** **FOR **THE **WALL-SIDE **NUT **BOSS**.
    wall_fastener_axes = []
    wall_carried_fastener_count = 0
    for index, (row_z, band_z0, band_z1) in enumerate(fastener_specs, start=1):
        frame_inner_radii = (radius_at(band_z0), radius_at(band_z1))
        region = "lower" if index <= 2 else "upper"
        for normal_deg in normals:
            panel_name = f"fixed_cover_{region}_panel_{normal_to_index[normal_deg]:02d}"
            panel = components[panel_name]
            has_raised_rib = row_z in raised_rib_centers
            if has_raised_rib:
                rib = _face_band_segment(
                    normal_deg,
                    frame_inner_radii,
                    (band_z0, band_z1),
                    frame_radial_thickness,
                    panel_overlap_mm=0.6,
                    edge_gap_mm=edge_gap,
                )
                panel = panel.fuse(rib).clean()
            else:
                face_slope = _profile_face_slope(tuple(profile_stations), row_z)
                center_radius = radius_at(row_z)
                base_face_apothem = center_radius * math.cos(math.radians(30.0))
                for offset in bolt_offsets:
                    pad = _face_inner_support_pad(
                        normal_deg,
                        base_face_apothem,
                        panel_thickness,
                        row_z,
                        offset,
                        face_slope,
                        fastener_pad_width,
                        frame_height,
                        frame_radial_thickness,
                    )
                    panel = panel.fuse(pad).clean()
                    inner_support_pad_count += 1

            if not panel.isValid() or len(panel.Solids()) != 1:
                raise ValueError(f"integrated armor support is not one solid: {panel_name}")

            if index in (2, 3):
                # Recess the outer 1.2 mm at the split seam. The middle
                # fastener support pads remain on the inside of the panel.
                seam_groove = _face_box(
                    normal_deg,
                    seam_apothem - central_seam_recess / 2.0 + 0.1,
                    0.0,
                    central_seam_z,
                    2.0 * clip_radius,
                    central_seam_recess + 0.2,
                    central_seam_height,
                )
                panel = panel.cut(seam_groove).clean()

            center_radius = radius_at(row_z)
            base_face_apothem = center_radius * math.cos(math.radians(30.0))
            face_slope = _profile_face_slope(tuple(profile_stations), row_z)
            outward_normal = _surface_outward_normal(normal_deg, face_slope)
            rib_surface_offset = 0.0
            if has_raised_rib:
                outer_face_apothem = (
                    center_radius + frame_radial_thickness
                ) * math.cos(math.radians(30.0))
                rib_surface_offset = (
                    outer_face_apothem - base_face_apothem
                ) / math.sqrt(1.0 + face_slope * face_slope)
            for offset in bolt_offsets:
                panel = panel.cut(
                    _oriented_face_hole(
                        normal_deg,
                        base_face_apothem,
                        offset,
                        row_z,
                        bolt_radius,
                        20.0,
                        outward_normal,
                        start_outside_mm=rib_surface_offset + 0.1,
                    )
                )
                panel = panel.cut(
                    _oriented_face_hole(
                        normal_deg,
                        base_face_apothem,
                        offset,
                        row_z,
                        4.0,
                        counterbore_recess_depth,
                        outward_normal,
                        start_outside_mm=rib_surface_offset + 0.1,
                    )
                )
                # *** (2026-12-07) *** **AND **THE **BOSS **GOES **ON **EVERY **HOLE** *** *** *** *** *** --
                # *** *** *** *** *** **THE **REPO **ALREADY **SPECIFIED **THIS **SCHEME **IN **`装配与检修工艺.md`**
                # *** *** *** *** *** **AND **MEASURED **IT **IN **`m01_m04.py`**, *** **BUT **NEITHER **FILE **EVER
                # *** *** *** *** *** **PUT **IT **INTO **THE **GEOMETRY** *** *** *** *** *** -- *** **THE **DELIVERED
                # *** *** *** *** *** **PANELS **HAD **NO **BOSS, **SO **THE **z=+60 **ROW **COULD **NOT **TAKE **A
                # *** *** *** *** *** **FASTENER **AT **ALL** *** *** *** *** ***. *** **SEE
                # *** *** *** *** *** [[the-boss-was-measured-but-never-built]] *** *** *** *** ***.
                # *** AND **A **ZERO **OUTER **DIAMETER **MEANS **NO **BOSS**, *** **WHICH **IS **HOW
                # *** *** *** *** *** **THE **CLASH **CHECK **BUILDS **THE **BASELINE **IT **COMPARES
                # *** *** *** *** *** **AGAINST** *** *** *** *** *** -- *** **SEE
                # *** *** *** *** *** [[the-cover-panels-bolt-to-nothing]] *** *** *** *** ***.
                # *** (2026-12-09) *** **AND **THE **WALL-CARRIED **ROWS **ARE **RECORDED
                # *** *** *** *** *** **HERE**, *** **EVEN **THOUGH **THEY **GET **NO **PANEL-SIDE
                # *** *** *** *** *** **BOSS** *** **-- **THE **WALL-SIDE **NUT **BOSS **NEEDS
                # *** *** *** *** *** **THE **AXIS**, *** **AND **THIS **IS **THE **ONLY **PLACE
                # *** *** *** *** *** **THAT **KNOWS **IT**. *** *** *** *** *** **THE **POSITION
                # *** *** *** *** *** **IS **NOT **RE-DERIVED **IN **`drive_and_base.py`**, *** **BECAUSE
                # *** *** *** *** *** **TWO **COPIES **OF **A **POSITION **IS **THE **SIGNAL **TO
                # *** *** *** *** *** **MAKE **IT **AN **IMPORT**.
                if row_z in wall_carried_rows:
                    _wall_axis_point, _wall_outward = _the_fastener_axis(
                        normal_deg,
                        base_face_apothem,
                        offset,
                        row_z,
                        face_slope,
                        rib_surface_offset,
                    )
                    wall_fastener_axes.append({
                        "the_axis_point": tuple(
                            round(value, 5) for value in _wall_axis_point),
                        "the_axis_outward": tuple(
                            round(value, 5) for value in _wall_outward),
                        "the_panel": panel_name,
                        "the_row_z_mm": round(row_z, 3),
                        "the_tangent_offset_mm": offset,
                        "the_normal_deg": normal_deg,
                    })
                    wall_carried_fastener_count += 1
                if boss_od > 0.0 and row_z not in wall_carried_rows:
                    boss, bore_cutter, boss_geometry = _the_nut_boss(
                        panel,
                        normal_deg,
                        base_face_apothem,
                        offset,
                        row_z,
                        face_slope,
                        rib_surface_offset,
                        counterbore_recess_depth,
                        panel_thickness,
                        boss_od,
                        boss_depths[index - 1],
                        hex_across_flats,
                        shoulder_thickness,
                        through_diameter,
                        boss_gusset[0],
                        boss_gusset[1],
                    )
                    panel = panel.fuse(boss).clean()
                    panel = panel.cut(bore_cutter).clean()
                    insert_boss_count += 1
                    boss_geometry["the_panel"] = panel_name
                    boss_geometry["the_row_z_mm"] = round(row_z, 3)
                    nut_bosses.append(boss_geometry)
                # *** AND **THE **BORE **IS **CUT **HERE**, *** **AFTER **THE **FUSE** *** *** *** *** *** --
                # *** *** *** *** *** **THE **PANEL's **INNER **SUPPORT **PAD **SITS **RIGHT **UNDER
                # *** *** *** *** *** *** **THE **HOLE**, *** **AND **IF **THE **BORE **IS **CUT
                # *** *** *** *** *** *** **BEFORE **THE **FUSE**, *** **THE **PAD **FILLS **IT
                # *** *** *** *** *** *** **AGAIN** *** *** *** *** ***. *** **SEE
                # *** *** *** *** *** [[the-order-of-the-booleans-is-part-of-the-design]] *** *** *** *** ***.
            panel_z0, panel_z1 = (z0, split_z) if region == "lower" else (split_z, z1)
            final_height_clip = cq.Solid.makeBox(
                2.0 * clip_radius,
                2.0 * clip_radius,
                panel_z1 - panel_z0,
                cq.Vector(-clip_radius, -clip_radius, panel_z0),
            )
            panel = panel.intersect(final_height_clip).clean()
            if not panel.isValid() or len(panel.Solids()) != 1:
                raise ValueError(f"final cover panel is not one valid solid: {panel_name}")
            components[panel_name] = panel

    attachment_normals = tuple(
        float(value) for value in cfg["top_plate_attachment_normals_deg"]
    )
    attachment_inner_radius = float(cfg["top_plate_attachment_inner_radius_mm"])
    attachment_tangent_width = float(cfg["top_plate_attachment_tangent_width_mm"])
    attachment_z0, attachment_z1 = (
        float(value) for value in cfg["top_plate_attachment_z_bounds_mm"]
    )
    attachment_hole_diameter = float(cfg["top_plate_attachment_hole_diameter_mm"])
    attachment_hole_radius = float(cfg["top_plate_attachment_hole_radius_mm"])
    attachment_overlap = float(cfg["top_plate_attachment_panel_overlap_mm"])
    if (
        len(attachment_normals) != 3
        or len(set(attachment_normals)) != 3
        or any(normal not in normals or normal in motor_normals for normal in attachment_normals)
    ):
        raise ValueError("top-plate cover ears must use three distinct non-motor face normals")
    if any(
        not math.isfinite(value) or value <= 0.0
        for value in (
            attachment_inner_radius,
            attachment_tangent_width,
            attachment_hole_diameter,
            attachment_hole_radius,
            attachment_overlap,
        )
    ):
        raise ValueError("top-plate cover-ear dimensions must be finite and positive")
    if not math.isfinite(attachment_z0) or not math.isfinite(attachment_z1) or attachment_z1 <= attachment_z0:
        raise ValueError("top-plate cover-ear Z bounds must be finite and increasing")
    attachment_wall_inner_apothem = (
        radius_at(attachment_z0) * math.cos(math.radians(30.0)) - panel_thickness
    )
    if not (
        attachment_inner_radius < attachment_hole_radius
        and attachment_hole_radius + attachment_hole_diameter / 2.0
        < attachment_wall_inner_apothem
    ):
        raise ValueError("top-plate attachment hole must lie within the radial ear shelf")
    attachment_panel_names: list[str] = []
    attachment_center_z = 0.5 * (attachment_z0 + attachment_z1)
    attachment_normal_width = (
        attachment_wall_inner_apothem + attachment_overlap - attachment_inner_radius
    )
    attachment_center_normal = (
        attachment_wall_inner_apothem + attachment_overlap + attachment_inner_radius
    ) / 2.0
    for normal_deg in attachment_normals:
        panel_name = f"fixed_cover_upper_panel_{normal_to_index[normal_deg]:02d}"
        panel = components[panel_name]
        ear = _face_box(
            normal_deg,
            attachment_center_normal,
            0.0,
            attachment_center_z,
            attachment_tangent_width,
            attachment_normal_width,
            attachment_z1 - attachment_z0,
        )
        panel = panel.fuse(ear).clean()
        radial = _unit(normal_deg)
        attachment_hole = cq.Solid.makeCylinder(
            attachment_hole_diameter / 2.0,
            attachment_z1 - attachment_z0 + 0.2,
            cq.Vector(
                attachment_hole_radius * radial[0],
                attachment_hole_radius * radial[1],
                attachment_z0 - 0.1,
            ),
            cq.Vector(0.0, 0.0, 1.0),
        )
        panel = panel.cut(attachment_hole).clean()
        if not panel.isValid() or len(panel.Solids()) != 1:
            raise ValueError(f"top-plate attachment ear is not fused to one panel: {panel_name}")
        components[panel_name] = panel
        attachment_panel_names.append(panel_name)

    guard_outer = float(cfg["root_guard_outer_circumradius_mm"])
    guard_inner = float(cfg["root_guard_inner_circumradius_mm"])
    guard_z0, guard_z1 = (float(value) for value in cfg["root_guard_z_bounds_mm"])
    guard = _hex_prism(guard_outer, guard_z0, guard_z1 - guard_z0).cut(
        _hex_prism(guard_inner, guard_z0 - 0.1, guard_z1 - guard_z0 + 0.2)
    )
    guard_window_width, guard_window_height = (
        float(value) for value in cfg["root_guard_window_mm"]
    )
    guard_apothem = 0.5 * (guard_outer + guard_inner) * math.cos(math.radians(30.0))
    for normal_deg in (90.0, 210.0, 330.0):
        guard = guard.cut(
            _face_box(
                normal_deg,
                guard_apothem,
                0.0,
                0.5 * (guard_z0 + guard_z1),
                guard_window_width,
                6.0,
                guard_window_height,
            )
        )
    fastener_radius = float(cfg["root_guard_fastener_center_radius_mm"])
    fastener_clearance_radius = 0.5 * float(
        cfg["root_guard_fastener_clearance_diameter_mm"]
    )
    arm_radial_width = float(cfg["root_guard_fastener_arm_radial_width_mm"])
    arm_tangent_width = float(cfg["root_guard_fastener_arm_tangent_width_mm"])
    leg_radial_width = float(cfg["root_guard_fastener_leg_radial_width_mm"])
    for angle_deg in cfg["root_guard_fastener_angles_deg"]:
        arm_start_radius = _hex_radial_boundary(guard_outer, float(angle_deg)) - 1.0
        arm_center_radius = arm_start_radius + 0.5 * arm_radial_width
        guard = guard.fuse(
            _face_box(
                float(angle_deg),
                arm_center_radius,
                0.0,
                0.5 * (guard_z0 + guard_z1),
                arm_tangent_width,
                arm_radial_width,
                guard_z1 - guard_z0,
            )
        ).fuse(
            _face_box(
                float(angle_deg),
                fastener_radius,
                0.0,
                0.5 * guard_z1,
                arm_tangent_width,
                leg_radial_width,
                guard_z1,
            )
        )
        radial = _unit(float(angle_deg))
        guard = guard.cut(
            cq.Solid.makeCylinder(
                fastener_clearance_radius,
                guard_z1 + 0.2,
                cq.Vector(
                    fastener_radius * radial[0],
                    fastener_radius * radial[1],
                    -0.1,
                ),
                cq.Vector(0.0, 0.0, 1.0),
            )
        )

    tab_radius = float(cfg["root_guard_alignment_tab_center_radius_mm"])
    tab_radial_width = float(cfg["root_guard_alignment_tab_radial_width_mm"])
    tab_tangent_width = float(cfg["root_guard_alignment_tab_tangent_width_mm"])
    tab_z0, tab_z1 = (
        float(value) for value in cfg["root_guard_alignment_tab_z_bounds_mm"]
    )
    for angle_deg in cfg["root_guard_alignment_tab_angles_deg"]:
        tab_arm_start_radius = _hex_radial_boundary(guard_outer, float(angle_deg)) - 1.0
        tab_arm_radial_width = (
            tab_radius - 0.5 * tab_radial_width - tab_arm_start_radius + 1.0
        )
        tab_arm_center_radius = tab_arm_start_radius + 0.5 * tab_arm_radial_width
        guard = guard.fuse(
            _face_box(
                float(angle_deg),
                tab_arm_center_radius,
                0.0,
                0.5 * (guard_z0 + guard_z1),
                tab_tangent_width,
                tab_arm_radial_width,
                guard_z1 - guard_z0,
            )
        ).fuse(
            _face_box(
                float(angle_deg),
                tab_radius,
                0.0,
                0.5 * (tab_z0 + tab_z1),
                tab_tangent_width,
                tab_radial_width,
                tab_z1 - tab_z0,
            )
        )
    root_guard_name = "fixed_root_guard_hex"
    components[root_guard_name] = guard.clean()

    max_outer_radius = max(radius for _, radius in profile_stations)
    nominal_profile_envelope = (
        2.0 * max_outer_radius,
        math.sqrt(3.0) * max_outer_radius,
        height,
    )
    panel_compound = cq.Compound.makeCompound(
        [components[name] for name in panel_names]
    )
    panel_bounds = panel_compound.BoundingBox()
    actual_panel_max_radius = max(
        math.hypot(vertex.Center().x, vertex.Center().y)
        for name in panel_names
        for vertex in components[name].Vertices()
    )
    # *** (2026-12-06) *** AND **THE **PRINT **ENVELOPE **OF **EVERY **PRINTED
    # *** **PIECE **IS **MEASURED **HERE**, *** *** **AND **NOT **LEFT **TO **A
    # *** **READER** *** *** *** *** *** -- *** *** **BECAUSE **THE **AUDIT's
    # *** **`actual_panel_assembly_bounds_mm`** *** *** *** **IS **THE **COMPOUND
    # *** **OF **TWELVE **PANELS**, *** *** **AND **THE **COMPOUND **IS **NEVER
    # *** **PRINTED** *** *** *** *** ***. *** *** AND **THE **PANEL **IS **WHAT
    # *** **GOES **ON **THE **BED**, *** *** **SO **THE **BED's **LAW **IS
    # *** **APPLIED **TO **THE **PANEL** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
    bed_mm = the_print_bed_mm(contract)
    usable_bed_mm = the_usable_bed_mm(bed_mm)
    print_envelopes: dict[str, dict[str, Any]] = {}
    for name in panel_names:
        index = int(name.rsplit("_", 1)[1])
        normal_deg = THE_FACE_NORMALS_DEG[index - 1]
        print_envelopes[name] = the_panel_print_envelope_mm(
            components[name], normal_deg, bed_mm
        )
    guard_box = components[root_guard_name].BoundingBox()
    guard_envelope = {
        "the_name": root_guard_name,
        "the_assembly_bbox_mm": (
            guard_box.xlen, guard_box.ylen, guard_box.zlen,
        ),
        "the_bed_mm": bed_mm,
        "the_usable_bed_mm": usable_bed_mm,
        "the_fits": bool(
            guard_box.xlen <= usable_bed_mm[0]
            and guard_box.ylen <= usable_bed_mm[1]
            and guard_box.zlen <= usable_bed_mm[2]
        ),
    }
    return RootCoverResult(
        components=components,
        panel_names=tuple(panel_names),
        lower_panel_names=tuple(lower_panel_names),
        upper_panel_names=tuple(upper_panel_names),
        top_plate_attachment_panel_names=tuple(attachment_panel_names),
        motor_window_panels=tuple(motor_window_panels),
        observation_window_panels=tuple(observation_window_panels),
        type_c_service_panel=type_c_service_panel,
        raised_rib_centers_mm=tuple(raised_rib_centers),
        fastener_row_centers_mm=tuple(fastener_row_centers),
        inner_support_pad_count=inner_support_pad_count,
        insert_boss_count=insert_boss_count,
        insert_boss_outer_diameter_mm=boss_od,
        insert_boss_depths_mm=tuple(boss_depths),
        insert_counterbore_floor_mm=counterbore_recess_depth,
        nut_across_flats_mm=nut_across_flats,
        nut_thickness_mm=nut_thickness,
        nut_bore_mm=nut_bore,
        nut_pocket_across_flats_mm=hex_across_flats,
        nut_shoulder_thickness_mm=shoulder_thickness,
        nut_through_diameter_mm=through_diameter,
        nut_bosses=nut_bosses,
        wall_fastener_axes=wall_fastener_axes,
        root_guard_name=root_guard_name,
        nominal_profile_circumdiameter_mm=2.0 * max_outer_radius,
        actual_panel_max_radial_diameter_mm=2.0 * actual_panel_max_radius,
        actual_panel_assembly_bounds_mm=(
            panel_bounds.xlen,
            panel_bounds.ylen,
            panel_bounds.zlen,
        ),
        panel_height_mm=height,
        nominal_profile_envelope_mm=nominal_profile_envelope,
        print_bed_mm=bed_mm,
        usable_bed_mm=usable_bed_mm,
        panel_print_envelopes=print_envelopes,
        root_guard_print_envelope=guard_envelope,
        profile_stations_mm=profile_stations,
    )
