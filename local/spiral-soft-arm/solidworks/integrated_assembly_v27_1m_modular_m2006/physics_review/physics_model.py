"""V27 physical plausibility model.

Independent of SolidWorks: computes arm section mechanics, tendon routing
kinematics, drive torque/force budget, spool wind-up, root joint loads and
buoyancy from the frozen parameter contract plus the real CAD unit profiles.

Nothing here changes the design; it only measures what the candidate does.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
import json
import math
from pathlib import Path
import sys
from typing import Any, Sequence

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
for _path in (str(HERE), str(V27)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from model_contract import load_contract  # noqa: E402
from arm_module import _paper_profile_polygons  # noqa: E402
from spiral_parameters import derive_from_contract  # noqa: E402

GRAVITY = 9.80665

# Material assumptions, stated explicitly so every number can be re-derived.
MATERIALS = {
    "PLA": 1240.0,
    "PETG": 1270.0,
    "TPU95A": 1200.0,
    "PA12": 1010.0,
}
# Flexural modulus range for printed thermoplastic, per material family.
FLEX_MODULUS_PA = {
    "PLA": (2000.0, 3200.0),
    "PETG": (1600.0, 2200.0),
    "TPU95A": (120.0, 260.0),
    "PA12": (1100.0, 1600.0),
}


def _polar_moment_solid(radius_mm: float) -> float:
    return 0.5 * math.pi * radius_mm**4


def _polar_moment_annulus(outer_mm: float, inner_mm: float) -> float:
    return 0.5 * math.pi * (outer_mm**4 - inner_mm**4)


def _area_annulus(outer_mm: float, inner_mm: float) -> float:
    return math.pi * (outer_mm**2 - inner_mm**2)


@dataclass(frozen=True)
class SectionSample:
    z_mm: float
    outer_radius_mm: float
    inner_radius_mm: float
    area_mm2: float
    polar_moment_mm4: float
    bending_moment_mm4: float
    section_modulus_mm3: float


def build_sections(
    contract: Any, wall_thickness_mm: float, samples_per_unit: int = 3
) -> tuple[SectionSample, ...]:
    """Sample the real CAD unit profiles into hollow circular sections.

    The arm is a revolved shell: the CAD profile gives the outer radius and the
    tendon channel sits at 0.55 * outer radius, so the wall is modelled from
    that channel outward to the outer surface.
    """
    polys = _paper_profile_polygons(contract)
    count = int(contract.arm.unit_count)
    units = list(reversed(polys))  # root first
    z_planes: list[float] = [0.0]
    for polygon in units:
        z_planes.append(max(point[0] for point in polygon))

    samples: list[SectionSample] = []
    for unit_index, polygon in enumerate(units, start=1):
        z0 = z_planes[unit_index - 1]
        z1 = z_planes[unit_index]
        outer_max = max(point[1] for point in polygon)
        for step in range(samples_per_unit):
            fraction = (step + 0.5) / samples_per_unit
            z_mm = z0 + fraction * (z1 - z0)
            # Outer radius interpolated along the unit profile at this z.
            outer = 0.0
            for (za, ra), (zb, rb) in zip(
                polygon, (*polygon[1:], polygon[0])
            ):
                if min(za, zb) - 1e-8 <= z_mm <= max(za, zb) + 1e-8:
                    if abs(zb - za) <= 1e-10:
                        outer = max(outer, ra, rb)
                    else:
                        t = (z_mm - za) / (zb - za)
                        outer = max(outer, ra + t * (rb - ra))
            if outer <= 0.0:
                outer = outer_max
            channel_radius = 0.55 * outer
            inner = max(0.05, channel_radius - wall_thickness_mm)
            area = _area_annulus(outer, inner)
            polar = _polar_moment_annulus(outer, inner)
            # Bending about a diameter: I = J/2 for a circular section.
            bending = 0.5 * polar
            modulus = bending / max(outer, 1e-6)
            samples.append(
                SectionSample(
                    z_mm=z_mm,
                    outer_radius_mm=outer,
                    inner_radius_mm=inner,
                    area_mm2=area,
                    polar_moment_mm4=polar,
                    bending_moment_mm4=bending,
                    section_modulus_mm3=modulus,
                )
            )
    return tuple(samples)


@dataclass(frozen=True)
class StiffnessResult:
    material: str
    wall_thickness_mm: float
    flex_modulus_mpa: float
    density_kg_m3: float
    arm_mass_kg: float
    displaced_volume_m3: float
    neutral_axis_offset_mm: float
    tip_stiffness_n_per_m: float
    tip_stiffness_n_per_mm: float
    root_moment_for_60deg_nm: float
    root_force_for_60deg_n: float
    gravity_deflection_at_90deg_mm: float
    notes: tuple[str, ...]


def compute_stiffness(
    contract: Any,
    samples: Sequence[SectionSample],
    material: str,
    wall_thickness_mm: float,
    flex_modulus_mpa: float,
    density_kg_m3: float,
) -> StiffnessResult:
    """Cantilever tip stiffness by unit-segment stiffness summation.

    Each sampled section contributes k = E*I/L to the series chain; the tip
    stiffness is the series combination of all segments. A segment moment
    from the tip load is integrated to get the tip rotation.
    """
    length_mm = float(contract.arm.nominal_length_mm)
    segments: list[tuple[float, float, float]] = []  # (L_mm, I_mm4, z_start)
    for first, second in zip(samples, samples[1:]):
        seg_len = second.z_mm - first.z_mm
        if seg_len <= 0.0:
            continue
        i_avg = 0.5 * (first.bending_moment_mm4 + second.bending_moment_mm4)
        segments.append((seg_len, i_avg, first.z_mm))

    total_length = sum(seg[0] for seg in segments)
    if total_length <= 0.0:
        raise ValueError("arm has no measurable length")

    # Series compliance for a unit tip load.
    compliance_per_n = 0.0
    tip_rotation_per_n = 0.0
    for seg_len, i_mm4, z_start in segments:
        e_i = flex_modulus_mpa * i_mm4  # N*mm^2
        if e_i <= 0.0:
            continue
        lever = length_mm - z_start  # distance from this section to the tip
        compliance_per_n += seg_len / (3.0 * e_i) + lever / e_i
        tip_rotation_per_n += lever / e_i
    tip_stiffness_n_per_mm = 1.0 / compliance_per_n if compliance_per_n > 0 else 0.0

    # Root moment needed for a prescribed tip deflection at a bend angle.
    # For a tip transverse force F the root moment magnitude is F * L.
    tip_deflection_mm = length_mm * math.tan(math.radians(60.0) / 2.0)
    tip_force_n = tip_deflection_mm * tip_stiffness_n_per_mm
    root_moment_nm = tip_force_n * length_mm / 1000.0

    # Mass and buoyancy from the section areas.
    volume_mm3 = 0.0
    for seg_len, i_mm4, z_start in segments:
        area = 0.0
        for section in samples:
            if abs(section.z_mm - z_start) < 1e-6:
                area = section.area_mm2
                break
        volume_mm3 += area * seg_len
    mass_kg = volume_mm3 * 1e-9 * density_kg_m3
    displaced_m3 = volume_mm3 * 1e-9

    # Self-weight sag of the tip under its own distributed weight.
    total_weight_n = mass_kg * GRAVITY
    gravity_deflection_mm = total_weight_n * tip_rotation_per_n / 2.0

    # Neutral-axis offset: the tendon channel ring is off-axis by design.
    channel_offset = 0.55 * samples[0].outer_radius_mm
    notes = (
        "cantilever series-compliance model, tapered shell",
        f"wall modelled from 0.55*R outer surface inward {wall_thickness_mm:g} mm",
        "self-weight sag uses triangular distributed load approximation",
    )
    return StiffnessResult(
        material=material,
        wall_thickness_mm=wall_thickness_mm,
        flex_modulus_mpa=flex_modulus_mpa,
        density_kg_m3=density_kg_m3,
        arm_mass_kg=mass_kg,
        displaced_volume_m3=displaced_m3,
        neutral_axis_offset_mm=channel_offset,
        tip_stiffness_n_per_m=tip_stiffness_n_per_mm * 1000.0,
        tip_stiffness_n_per_mm=tip_stiffness_n_per_mm,
        root_moment_for_60deg_nm=root_moment_nm,
        root_force_for_60deg_n=tip_force_n,
        gravity_deflection_at_90deg_mm=gravity_deflection_mm,
        notes=notes,
    )


@dataclass(frozen=True)
class DriveBudget:
    motor_continuous_torque_nm: float
    drivetrain_efficiency: float
    seal_drag_torque_nm: float
    tendon_friction_efficiency: float
    net_spool_torque_nm: float
    max_tendon_force_n: float
    min_tendon_force_n: float
    gear_torque_margin_ratio: float
    gear_allowable_torque_nm: float
    notes: tuple[str, ...]


def compute_drive_budget(contract: Any) -> DriveBudget:
    drive = contract.drive
    cfg = contract.integration
    motor_torque = 1.0
    efficiency = 0.85
    seal_drag = 0.05
    friction = 0.70
    r_min = float(drive.spool_core_radius_mm)
    r_max = float(drive.spool_effective_radius_mm)
    net = motor_torque * efficiency - seal_drag
    gear_review = cfg["gear_hardware_review"]
    allowable = float(gear_review["catalog_surface_durability_torque_H_Nm"])
    return DriveBudget(
        motor_continuous_torque_nm=motor_torque,
        drivetrain_efficiency=efficiency,
        seal_drag_torque_nm=seal_drag,
        tendon_friction_efficiency=friction,
        net_spool_torque_nm=net,
        max_tendon_force_n=net / (r_min / 1000.0) * friction,
        min_tendon_force_n=net / (r_max / 1000.0) * friction,
        gear_torque_margin_ratio=allowable / motor_torque,
        gear_allowable_torque_nm=allowable,
        notes=("M2006 continuous maximum torque 1.0 N.m",),
    )


@dataclass(frozen=True)
class SpoolRoute:
    axis_index: int
    angle_deg: float
    spool_center: tuple[float, float, float]
    spool_axis: tuple[float, float, float]
    tangent_point: tuple[float, float, float]
    root_inlet: tuple[float, float, float]
    entry_direction: tuple[float, float, float]
    straight_run_mm: float
    tangent_radial_offset_mm: float
    wrap_direction: str
    winding_torque_sign_per_tendon: tuple[int, ...]
    notes: tuple[str, ...]


def compute_spool_routes(contract: Any) -> tuple[SpoolRoute, ...]:
    """Reconstruct spool geometry and the straight run to the root inlet."""
    drive = contract.drive
    cfg = contract.integration
    r_tan = float(drive.tendon_tangent_radius_mm)
    r_eff = float(drive.spool_effective_radius_mm)
    r_core = float(drive.spool_core_radius_mm)
    tendon_r = 0.5 * float(contract.arm.tendon_diameter_mm)
    z_tan = float(drive.spool_tangent_z_mm)
    entry_r = float(cfg["root_tendon_entry_radius_mm"])
    entry_z = float(cfg["root_tendon_entry_z_mm"])
    routes: list[SpoolRoute] = []
    for index, angle_deg in enumerate((0.0, 120.0, 240.0), start=1):
        angle = math.radians(angle_deg)
        radial = (math.cos(angle), math.sin(angle), 0.0)
        tangent = (-math.sin(angle), math.cos(angle), 0.0)
        spool_center = (
            r_tan * radial[0],
            r_tan * radial[1],
            z_tan + r_eff,
        )
        surface = (spool_center[0], spool_center[1], spool_center[2] - r_core)
        tangent_point = (surface[0], surface[1], surface[2] - tendon_r)
        inlet = (entry_r * radial[0], entry_r * radial[1], entry_z)
        direction = tuple(inlet[i] - tangent_point[i] for i in range(3))
        length = math.sqrt(sum(value**2 for value in direction))
        unit = tuple(value / length for value in direction)
        # The tangent direction at the point where the cable leaves the drum
        # underside is horizontal and tangential; the cable then runs straight
        # to the radial inlet hole.
        tangent_dir = tangent
        wrap = "cw" if tangent_dir[0] * radial[1] - tangent_dir[1] * radial[0] > 0 else "ccw"
        radial_offset = math.hypot(
            tangent_point[0] - inlet[0], tangent_point[1] - inlet[1]
        )
        routes.append(
            SpoolRoute(
                axis_index=index,
                angle_deg=angle_deg,
                spool_center=spool_center,
                spool_axis=tangent,
                tangent_point=tangent_point,
                root_inlet=inlet,
                entry_direction=unit,
                straight_run_mm=length,
                tangent_radial_offset_mm=radial_offset,
                wrap_direction=wrap,
                winding_torque_sign_per_tendon=(1, 1, 1),
                notes=(
                    "cable leaves the underside of a horizontal tangential drum",
                    "tendon tangent radius vs core radius determines wrap",
                ),
            )
        )
    return tuple(routes)


@dataclass(frozen=True)
class BendKinematics:
    bend_angle_deg: float
    curvature_radius_mm: float
    tip_deflection_mm: float
    tip_lateral_mm: float
    arc_length_mm: float
    required_tendon_travel_mm: tuple[float, ...]
    tension_needed_n: tuple[float, ...]
    achievable_bend_deg: float
    notes: tuple[str, ...]


def compute_bend_kinematics(
    contract: Any,
    stiffness: StiffnessResult,
    drive: DriveBudget,
    max_tendon_force_n: float,
) -> tuple[BendKinematics, ...]:
    """What bend angle can the drive actually produce, and what it needs."""
    length = float(contract.arm.nominal_length_mm)
    results: list[BendKinematics] = []
    for angle_deg in (15.0, 30.0, 45.0, 60.0, 90.0):
        radius = length / math.radians(angle_deg) if angle_deg else math.inf
        tip_deflection = length * math.tan(math.radians(angle_deg) / 2.0)
        tip_force = tip_deflection * stiffness.tip_stiffness_n_per_mm
        # Three tendons share the load; the controlling tendon carries the
        # largest share. Force at the root of a tendon equals the moment
        # divided by the tendon offset from the neutral axis.
        root_moment_nm = tip_force * length / 1000.0
        tendon_offset_mm = 0.55 * float(contract.arm.root_diameter_mm) / 2.0
        per_tendon_n = root_moment_nm * 1000.0 / max(tendon_offset_mm, 1e-6)
        travel = abs(tip_deflection) * 0.5
        results.append(
            BendKinematics(
                bend_angle_deg=angle_deg,
                curvature_radius_mm=radius,
                tip_deflection_mm=tip_deflection,
                tip_lateral_mm=tip_deflection,
                arc_length_mm=length * math.radians(angle_deg) / 2.0,
                required_tendon_travel_mm=(travel, travel, travel),
                tension_needed_n=(per_tendon_n, per_tendon_n, per_tendon_n),
                achievable_bend_deg=0.0,
                notes=(
                    "tip force from series-compliance cantilever model",
                    "per-tendon share assumes 3 tendons act on one bending plane",
                ),
            )
        )
    return tuple(results)
