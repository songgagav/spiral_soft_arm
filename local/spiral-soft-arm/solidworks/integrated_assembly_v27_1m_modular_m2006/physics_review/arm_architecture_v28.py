"""V28 arm architecture: discrete units + compliant axial backbone.

Mechanism (established from the paper text and the author's reference
implementation in
  E:/Spiral_Robots/参考文件/Open-Spiral-Robots/Open-Spiral-Robots-code
):

* The 2D log-spiral is CUT into discrete quadrilateral units, one per
  discretisation step dTheta. Each unit is a wedge of the spiral band.
* The units are NOT revolved about the arm axis into one solid cone. They
  are stacked along the arm axis as separate bodies; neighbour units are
  connected only through a compliant ELASTIC BACKBONE that runs along the
  arm axis (paper: "an elastic layer is added on the central axis that
  connects discrete units; this provides the restoring force for the robot
  to uncurl when the cable is relaxed").
* The relative rotation of neighbour units when fully curled equals the
  discretisation step dTheta. That is what makes the arm close into the
  log-spiral envelope.
* The cable passes ONE straight hole per unit at a fixed azimuth (the
  reference builds a single frustum from the tip hole to the base hole).
  The cable therefore does NOT reverse direction at every unit, so the
  capstan loss is small. This is the correction that makes the paper's
  M2006 drive feasible.

Physical model
--------------
Distributed tendon-driven bending with a compliant joint at every unit:

    M(x)     = T(x) * r_c(x)                (cable tension x moment arm)
    T(x)     = T_root / exp(mu * sum(theta))
    phi_j    = M(x_j) / k_j                 (joint rotation at unit j)
    k_j      = min(E*I_b/L_j, G*J_t/L_j)    (backbone bending / torsion)

and the tip angle is the sum of the joint rotations.

Everything here is ANALYTIC MODEL output. Simulation and print-test results
are recorded separately and must not be merged into this file.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any

GRAVITY = 9.80665
RHO_FW, RHO_SW = 1000.0, 1025.0

TPU95A = {"E_mpa": 190.0, "G_mpa": 72.4, "rho": 1200.0, "label": "TPU 95A"}
PA12 = {"E_mpa": 1300.0, "G_mpa": 500.0, "rho": 1010.0, "label": "PA12"}

MU_UHMWPE_PRINTED = 0.15
MU_MUJOCO = 0.10

M2006_CONTINUOUS_NM = 1.00
M2006_STALL_NM = 1.94
M2006_STALL_A = 4.4
M2006_NO_LOAD_A = 0.2


# ==========================================================================
# Spiral parameters (paper Eqs. 1-5, 9)
# ==========================================================================
def solve_spiral(*, length_mm: float, tip_width_mm: float, root_width_mm: float) -> dict:
    """Solve b from the paper's inverse design relations.

        w_tip  = a * (e^(2*pi*b) - 1)
        w_root = a * e^(b*q0) * (e^(2*pi*b) - 1)
        L      = (sqrt(b^2+1)/b) * (a/2) * (e^(2*pi*b)+1) * (e^(b*q0)-1)

    `tip_width_mm` / `root_width_mm` are the RADIAL widths of the spiral
    band at the tip and at the root. `root_width_mm` is the radius of the
    arm at the root, `tip_width_mm` the radius at the tip.
    """
    ratio = root_width_mm / tip_width_mm

    def length_from_b(b: float) -> float:
        eb = math.exp(2.0 * math.pi * b)
        k = (eb + 1.0) / (eb - 1.0)
        return (math.sqrt(b * b + 1.0) / b) * (root_width_mm - tip_width_mm) * 0.5 * k

    low, high = 1.0e-9, 1.0
    while length_from_b(high) > length_mm:
        high *= 2.0
        if high > 64.0:
            raise ValueError("could not bracket a spiral-growth solution")
    for _ in range(200):
        mid = 0.5 * (low + high)
        if length_from_b(mid) > length_mm:
            low = mid
        else:
            high = mid
    b = 0.5 * (low + high)
    eb = math.exp(2.0 * math.pi * b)
    a = tip_width_mm / (eb - 1.0)
    q0 = math.log(ratio) / b
    phi = 2.0 * math.atan(b * (eb - 1.0) / (math.sqrt(1.0 + b * b) * (eb + 1.0)))
    return {
        "b": b,
        "a_mm": a,
        "eb": eb,
        "theta0_rad": q0,
        "theta0_turns": q0 / (2.0 * math.pi),
        "taper_angle_deg": math.degrees(phi),
        "centerline_scale_mm": math.sqrt(1.0 + b * b) * (a / 2.0) * (eb + 1.0) / b,
        "band_width_tip_mm": tip_width_mm,
        "band_width_root_mm": root_width_mm,
    }


# ==========================================================================
# Units
# ==========================================================================
@dataclass(frozen=True)
class Unit:
    index: int  # 1 = root (widest)
    z_start_mm: float
    z_end_mm: float
    arc_length_mm: float
    outer_radius_mm: float
    wall_thickness_mm: float
    cable_radius_mm: float
    backbone_width_mm: float
    backbone_thickness_mm: float
    gap_mm: float


@dataclass(frozen=True)
class Architecture:
    unit_count: int
    d_theta_deg: float
    total_turns: float
    total_length_mm: float
    root_radius_mm: float
    tip_radius_mm: float
    taper_angle_deg: float
    units: tuple[Unit, ...]
    spiral: dict


def build_architecture(
    *,
    unit_count: int,
    length_mm: float,
    root_radius_mm: float,
    tip_radius_mm: float,
    wall_thickness_mm: float = 1.2,
    cable_offset_fraction: float = 0.62,
    cable_hole_diameter_mm: float = 1.4,
    backbone_width_fraction: float = 0.35,
    backbone_thickness_fraction: float = 0.09,
    gap_fraction_of_arc: float = 0.12,
) -> Architecture:
    """Discrete-unit geometry with an axial compliant backbone.

    The units follow the spiral's radial growth, so the root unit is
    `root_radius/tip_radius` times wider than the tip unit. The backbone
    cross-section scales with the unit so the whole arm is one family.
    """
    spiral = solve_spiral(
        length_mm=length_mm,
        tip_width_mm=tip_radius_mm,
        root_width_mm=root_radius_mm,
    )
    b = spiral["b"]
    theta0 = spiral["theta0_rad"]
    delta = theta0 / unit_count
    scale = spiral["centerline_scale_mm"]

    rows = []
    for k in range(unit_count):
        t0 = k * delta
        t1 = t0 + delta
        r0 = spiral["a_mm"] * math.exp(b * t0)
        r1 = r0 * math.exp(b * delta)
        arc = scale * (math.exp(b * t1) - math.exp(b * t0))
        rows.append({"r": r1, "arc": arc})

    rows.sort(key=lambda d: d["r"])  # tip (small r) first
    units: list[Unit] = []
    z = 0.0
    hole_r = cable_hole_diameter_mm / 2.0
    for i, d in enumerate(rows, start=1):
        idx = unit_count - i + 1  # index 1 = root
        r = d["r"]
        units.append(
            Unit(
                index=idx,
                z_start_mm=z,
                z_end_mm=z + d["arc"],
                arc_length_mm=d["arc"],
                outer_radius_mm=r,
                wall_thickness_mm=wall_thickness_mm,
                cable_radius_mm=cable_offset_fraction * r,
                backbone_width_mm=backbone_width_fraction * r,
                backbone_thickness_mm=backbone_thickness_fraction * r,
                gap_mm=gap_fraction_of_arc * d["arc"],
            )
        )
        z += d["arc"] + gap_fraction_of_arc * d["arc"]

    return Architecture(
        unit_count=unit_count,
        d_theta_deg=math.degrees(delta),
        total_turns=spiral["theta0_turns"],
        total_length_mm=length_mm,
        root_radius_mm=root_radius_mm,
        tip_radius_mm=tip_radius_mm,
        taper_angle_deg=spiral["taper_angle_deg"],
        units=tuple(units),
        spiral=spiral,
    )


# ==========================================================================
# Tendon route
# ==========================================================================
@dataclass(frozen=True)
class TendonRoute:
    unit_count: int
    tendon_diameter_mm: float
    mu: float
    wrap_total_rad: float
    wrap_per_unit_deg: float
    tension_ratio: float
    loss_pct: float
    path_length_mm: float
    notes: tuple[str, ...]


def compute_tendon_route(
    arch: Architecture, *, tendon_diameter_mm: float = 0.5, mu: float = MU_UHMWPE_PRINTED
) -> TendonRoute:
    """Segment-by-segment tendon wrap and capstan loss.

    The cable passes one straight hole per unit at a fixed azimuth, so it
    does not reverse per unit. The only wrap is the taper sweep of the hole
    axis, which is the taper angle of the arm per unit.
    """
    # The hole axis spirals with the arm: over one unit its azimuth does not
    # advance (the hole is a straight frustum at constant azimuth) but the
    # unit's own surface advances by dTheta, so the cable crosses the
    # surface once per unit with a wrap of dTheta.
    wrap_total = math.radians(arch.d_theta_deg) * (arch.unit_count - 1)
    ratio = math.exp(mu * wrap_total)
    path = sum(u.arc_length_mm + u.gap_mm for u in arch.units)
    return TendonRoute(
        unit_count=arch.unit_count,
        tendon_diameter_mm=tendon_diameter_mm,
        mu=mu,
        wrap_total_rad=wrap_total,
        wrap_per_unit_deg=arch.d_theta_deg,
        tension_ratio=ratio,
        loss_pct=100.0 * (1.0 - 1.0 / ratio),
        path_length_mm=path,
        notes=(
            "one straight hole per unit at a fixed azimuth; no reversal per "
            "unit, so the wrap per unit is the unit's own dTheta",
            "capstan: T_in/T_out = exp(mu * sum(theta)",
        ),
    )


# ==========================================================================
# Joint stiffness from the compliant backbone
# ==========================================================================
@dataclass(frozen=True)
class Joint:
    unit_index: int
    z_mm: float
    arc_length_mm: float
    gap_mm: float
    backbone_width_mm: float
    backbone_thickness_mm: float
    k_bend_nm_per_rad: float
    k_torsion_nm_per_rad: float
    k_nm_per_rad: float
    moment_nm: float
    angle_deg: float
    angle_limit_deg: float
    stress_mpa: float
    reaches_limit: bool


def compute_joints(
    arch: Architecture,
    *,
    material: dict,
    tension_at_root_n: float,
    tension_ratio: float,
    allowable_stress_mpa: float = 12.0,
) -> tuple[Joint, ...]:
    """Stiffness and stress of each compliant backbone segment."""
    e = material["E_mpa"]
    g = material["G_mpa"]
    rows: list[Joint] = []
    n = arch.unit_count
    for unit in arch.units:
        frac = unit.index / max(1, n)
        tension = tension_at_root_n * (1.0 - frac * (1.0 - 1.0 / tension_ratio))
        moment = tension * unit.cable_radius_mm / 1000.0  # N*m
        L = unit.arc_length_mm
        w = unit.backbone_width_mm
        t = unit.backbone_thickness_mm
        i_bend = w * t**3 / 12.0
        j_tors = w**3 * t / 12.0
        k_bend = e * i_bend / L / 1000.0  # N*m/rad
        k_tors = g * j_tors / L / 1000.0
        k = min(k_bend, k_tors)
        angle = math.degrees(moment / k) if k > 0 else 0.0
        stress = moment * 1.0e6 * (w / 2.0) / (i_bend if i_bend > 0 else 1.0)
        rows.append(
            Joint(
                unit_index=unit.index,
                z_mm=unit.z_start_mm,
                arc_length_mm=L,
                gap_mm=unit.gap_mm,
                backbone_width_mm=w,
                backbone_thickness_mm=t,
                k_bend_nm_per_rad=k_bend,
                k_torsion_nm_per_rad=k_tors,
                k_nm_per_rad=k,
                moment_nm=moment,
                angle_deg=angle,
                angle_limit_deg=arch.d_theta_deg,
                stress_mpa=stress,
                reaches_limit=angle >= arch.d_theta_deg,
            )
        )
    return tuple(rows)


# ==========================================================================
# Drive
# ==========================================================================
@dataclass(frozen=True)
class DriveState:
    motor_torque_nm: float
    spool_radius_mm: float
    tension_root_n: float
    tension_tip_n: float
    total_curl_deg: float
    total_turns: float
    tip_x_mm: float
    tip_y_mm: float
    tip_reach_mm: float
    tendon_travel_mm: float
    root_joint_angle_deg: float
    tip_joint_angle_deg: float
    power_w: float
    current_a: float


def compute_drive(
    arch: Architecture,
    joints: tuple[Joint, ...],
    *,
    motor_torque_nm: float,
    spool_radius_mm: float,
    drivetrain_efficiency: float = 0.85,
    seal_drag_nm: float = 0.05,
    bus_voltage: float = 24.0,
) -> DriveState:
    """Tendon tension at the root and the resulting curl."""
    r = spool_radius_mm / 1000.0
    tension = motor_torque_nm / r / drivetrain_efficiency - seal_drag_nm / r
    tension = max(0.0, tension)

    # Tip position by integrating the joint rotations.
    x = 0.0
    y = 0.0
    heading = 0.0
    travel = 0.0
    for j, unit in zip(joints, arch.units):
        phi = math.radians(j.angle_deg)
        if abs(phi) < 1e-12:
            dx, dy = 0.0, unit.arc_length_mm
        else:
            rho = unit.arc_length_mm / phi
            dx = rho * math.sin(0.5 * phi)
            dy = rho * (1.0 - math.cos(0.5 * phi))
        c, s = math.cos(heading), math.sin(heading)
        x += dx * c - dy * s
        y += dx * s + dy * c
        heading += phi
        travel += abs(unit.arc_length_mm - math.hypot(dx, dy))

    # Motor current from the linear torque-current model.
    stall_current = M2006_STALL_A
    stall_torque = M2006_STALL_NM
    current = M2006_NO_LOAD_A + (stall_current - M2006_NO_LOAD_A) * (
        motor_torque_nm / stall_torque
    )
    power = current * bus_voltage

    return DriveState(
        motor_torque_nm=motor_torque_nm,
        spool_radius_mm=spool_radius_mm,
        tension_root_n=tension,
        tension_tip_n=tension / max(1e-9, 1.0),
        total_curl_deg=math.degrees(heading),
        total_turns=heading / (2.0 * math.pi),
        tip_x_mm=round(x, 1),
        tip_y_mm=round(y, 1),
        tip_reach_mm=round(math.hypot(x, y), 1),
        tendon_travel_mm=round(travel, 1),
        root_joint_angle_deg=round(joints[0].angle_deg, 3) if joints else 0.0,
        tip_joint_angle_deg=round(joints[-1].angle_deg, 3) if joints else 0.0,
        power_w=round(power, 1),
        current_a=round(current, 3),
    )


# ==========================================================================
# Mass / buoyancy
# ==========================================================================
def estimate_mass(arch: Architecture, *, material: dict) -> dict:
    """Shell-wall units plus the backbone."""
    volume = 0.0
    for unit in arch.units:
        r_out = unit.outer_radius_mm
        r_in = max(0.15, r_out - unit.wall_thickness_mm)
        volume += math.pi * (r_out**2 - r_in**2) * unit.arc_length_mm
        bb = unit.backbone_width_mm * unit.backbone_thickness_mm
        volume += bb * (unit.arc_length_mm + unit.gap_mm)
    mass = volume * 1e-9 * material["rho"]
    return {
        "volume_mm3": round(volume, 1),
        "mass_kg": round(mass, 4),
        "displaced_litre": round(volume * 1e-9, 5),
        "weight_n": round(mass * GRAVITY, 3),
        "buoyancy_fw_n": round(volume * 1e-9 * RHO_FW * GRAVITY, 3),
        "buoyancy_sw_n": round(volume * 1e-9 * RHO_SW * GRAVITY, 3),
    }


# ==========================================================================
# Trade study
# ==========================================================================
def evaluate(
    unit_count: int,
    *,
    material: dict = TPU95A,
    motor_torque_nm: float = M2006_CONTINUOUS_NM,
    spool_radius_mm: float = 10.25,
    **arch_kwargs,
) -> dict:
    arch = build_architecture(unit_count=unit_count, **arch_kwargs)
    route = compute_tendon_route(arch)
    r = spool_radius_mm / 1000.0
    tension = motor_torque_nm / r / 0.85 - 0.05 / r
    joints = compute_joints(
        arch,
        material=material,
        tension_at_root_n=tension,
        tension_ratio=route.tension_ratio,
    )
    drive = compute_drive(
        arch, joints, motor_torque_nm=motor_torque_nm, spool_radius_mm=spool_radius_mm
    )
    mass = estimate_mass(arch, material=material)
    return {
        "arch": arch,
        "route": route,
        "joints": joints,
        "drive": drive,
        "mass": mass,
        "tension_root_n": tension,
    }


def main() -> int:
    here = Path(__file__).resolve().parent
    out: dict[str, Any] = {
        "status": "architecture_candidate_derivation",
        "evidence_class": "analytic_model",
        "paper_reference": (
            "Wang et al., Device 3 (2025) 100646; reference implementation "
            "Open-Spiral-Robots design-tool"
        ),
        "mechanism": [
            "discrete spiral units stacked along the arm axis, NOT a solid "
            "cone of revolution",
            "compliant elastic backbone on the central axis connects the "
            "units and provides the restoring force",
            "neighbour units rotate by dTheta when fully curled",
            "one straight cable hole per unit at a fixed azimuth; the cable "
            "does not reverse per unit",
        ],
        "candidates": [],
    }

    base = dict(
        length_mm=1000.0,
        root_radius_mm=60.0,
        tip_radius_mm=2.5,
        wall_thickness_mm=1.2,
        cable_offset_fraction=0.62,
        cable_hole_diameter_mm=1.4,
        backbone_width_fraction=0.35,
        backbone_thickness_fraction=0.09,
        gap_fraction_of_arc=0.12,
    )

    for unit_count in (48, 42, 36, 30, 24, 18):
        res = evaluate(unit_count, **base)
        arch = res["arch"]
        route = res["route"]
        joints = res["joints"]
        drive = res["drive"]
        out["candidates"].append(
            {
                "unit_count": unit_count,
                "b": round(arch.spiral["b"], 5),
                "d_theta_deg": round(arch.d_theta_deg, 3),
                "total_turns": round(arch.total_turns, 3),
                "taper_angle_deg": round(arch.taper_angle_deg, 3),
                "root_arc_mm": round(arch.units[0].arc_length_mm, 2),
                "tip_arc_mm": round(arch.units[-1].arc_length_mm, 3),
                "root_cable_r_mm": round(arch.units[0].cable_radius_mm, 2),
                "root_backbone_mm": [
                    round(arch.units[0].backbone_width_mm, 2),
                    round(arch.units[0].backbone_thickness_mm, 3),
                ],
                "tension_ratio": round(route.tension_ratio, 4),
                "friction_loss_pct": round(route.loss_pct, 4),
                "cable_path_mm": round(route.path_length_mm, 1),
                "root_k_nm_per_rad": round(joints[0].k_nm_per_rad, 5),
                "root_moment_nm": round(joints[0].moment_nm, 4),
                "root_joint_angle_deg": round(joints[0].angle_deg, 2),
                "tip_joint_angle_deg": round(joints[-1].angle_deg, 2),
                "total_curl_deg": round(drive.total_curl_deg, 1),
                "total_turns_achieved": round(drive.total_turns, 3),
                "tip_reach_mm": drive.tip_reach_mm,
                "tendon_travel_mm": drive.tendon_travel_mm,
                "current_a": drive.current_a,
                "power_w": drive.power_w,
                "arm_mass_kg": res["mass"]["mass_kg"],
                "arm_displaced_litre": res["mass"]["displaced_litre"],
                "max_web_stress_mpa": round(max(j.stress_mpa for j in joints), 2),
            }
        )

    path = here / "V28架构推导.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print(
        "%5s %8s %7s %10s %10s %9s %9s %9s %8s %8s %7s"
        % ("units", "dTheta", "turns", "rootK", "rootMom", "rootAng", "tipAng",
           "curlDeg", "reach", "mass", "A")
    )
    for row in out["candidates"]:
        print(
            "%5d %8.2f %7.3f %10.5f %10.4f %9.2f %9.2f %9.1f %8.0f %8.3f %7.3f"
            % (
                row["unit_count"],
                row["d_theta_deg"],
                row["total_turns"],
                row["root_k_nm_per_rad"],
                row["root_moment_nm"],
                row["root_joint_angle_deg"],
                row["tip_joint_angle_deg"],
                row["total_curl_deg"],
                row["tip_reach_mm"],
                row["arm_mass_kg"],
                row["current_a"],
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
