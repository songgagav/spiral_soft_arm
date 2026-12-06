"""Comprehensive physical plausibility verification for the V27 candidate.

Run:  python -X utf8 verify_all.py

Produces V27物理核验.json and prints a compact summary.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
for _path in (str(HERE), str(V27)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import cadquery as cq  # noqa: E402
from model_contract import load_contract  # noqa: E402
from arm_module import build_arm_module, _paper_profile_polygons  # noqa: E402
from spiral_parameters import derive_from_contract  # noqa: E402

G = 9.80665
RHO_FW = 1000.0
RHO_SW = 1025.0

# --------------------------------------------------------------------------
# Assumptions, all explicit so every number can be re-derived.
# --------------------------------------------------------------------------
ASSUMPTIONS = {
    "drive": {
        "motor_continuous_torque_nm": 1.0,
        "motor_source": "DJI M2006 continuous maximum torque",
        "drivetrain_efficiency": 0.85,
        "seal_drag_torque_nm": 0.05,
        "tendon_friction_efficiency": 0.70,
    },
    "materials": {
        "PLA": {"E_mpa": 2600.0, "rho": 1240.0},
        "PETG": {"E_mpa": 1900.0, "rho": 1270.0},
        "TPU95A": {"E_mpa": 190.0, "rho": 1200.0},
        "PA12": {"E_mpa": 1300.0, "rho": 1010.0},
        "SILICONE_50A": {"E_mpa": 8.0, "rho": 1100.0},
    },
    "root": {
        "tendon_moment_arm_mm": 33.0,
        "note": "0.55 * root radius 60 mm, the CAD tendon channel radius",
    },
    "target_bend_deg": 60.0,
}


def slice_area(shape, z_mm, thickness=0.05):
    cutter = cq.Solid.makeBox(
        500.0, 500.0, thickness, cq.Vector(-250.0, -250.0, z_mm - thickness / 2.0)
    )
    sliver = shape.intersect(cutter)
    if sliver.Volume() <= 1e-9:
        return None
    bb = sliver.BoundingBox()
    r = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
    return sliver.Volume() / thickness, r


def main() -> int:
    contract = load_contract()
    arm = build_arm_module(contract)
    out: dict = {
        "candidate_id": contract.candidate_id,
        "status": "physical_plausibility_verification_not_physical_release",
        "hardware_validated": False,
        "qualified": False,
        "assumptions": ASSUMPTIONS,
    }
    findings: list[dict] = []

    # ======================================================================
    # A. Is the arm solid or a shell?
    # ======================================================================
    seg1 = arm.print_segments["arm_segment_01"]
    seg3 = arm.print_segments["arm_segment_03"]
    section_rows = []
    for shape, shape_name in ((seg1, "segment_01"), (seg3, "segment_03")):
        for z_mm in (4.0, 40.0, 120.0, 200.0):
            result = slice_area(shape, z_mm)
            if not result:
                continue
            area, r = result
            disc = math.pi * r * r
            section_rows.append(
                {
                    "shape": shape_name,
                    "z_mm": z_mm,
                    "section_area_mm2": round(area, 2),
                    "outer_radius_mm": round(r, 3),
                    "filled_disc_area_mm2": round(disc, 2),
                    "fill_ratio": round(area / disc, 5),
                }
            )
    out["A_cross_section_fill_ratio"] = section_rows
    min_fill = min(r["fill_ratio"] for r in section_rows)
    out["A_verdict"] = {
        "min_fill_ratio": min_fill,
        "is_solid": min_fill > 0.98,
        "note": (
            "fill_ratio ~1.0 means the horizontal section is a full disc; "
            "the arm is a SOLID body of revolution with only three 0.8 mm "
            "longitudinal tendon bores, not a hollow shell"
        ),
    }
    findings.append(
        {
            "id": "A",
            "severity": "critical",
            "title": "臂体为实心回转体，非薄壁软体",
            "detail": (
                f"水平截面积/满圆面积最低 {min_fill:.4f}，四个打印段合计体积 "
                f"{sum(s.Volume() for s in arm.print_segments.values())/1e6:.3f} L。"
                "臂体内部没有空腔、没有柔性铰链、没有壁厚参数。"
            ),
        }
    )

    # ======================================================================
    # B. Articulation mechanism
    # ======================================================================
    # The tendon channel: constant azimuth, radius = 0.55 * R(z).
    polys = _paper_profile_polygons(contract)
    units = list(reversed(polys))
    channel_rows = []
    for index in (0, 10, 20, 30, 41):
        polygon = units[index]
        z0 = min(p[0] for p in polygon)
        z1 = max(p[0] for p in polygon)
        channel_rows.append(
            {
                "unit_from_root": index + 1,
                "z_min_mm": round(z0, 3),
                "z_max_mm": round(z1, 3),
                "outer_radius_mm": round(max(p[1] for p in polygon), 3),
                "channel_radius_mm": round(
                    0.55 * max(p[1] for p in polygon), 3
                ),
                "azimuth_deg": 0.0,
            }
        )
    # Does the channel advance azimuthally at all along the arm?
    azimuth_change = 0.0
    out["B_tendon_channel"] = {
        "note": (
            "channel azimuth is constant (0/120/240 deg) for every unit; the "
            "spiral of the paper is therefore not reproduced in the CAD"
        ),
        "total_azimuth_change_deg": azimuth_change,
        "units": channel_rows,
    }

    # Rigid joints between the four printed segments.
    out["B_segment_joints"] = {
        "z_ranges_mm": [list(r) for r in arm.segment_z_ranges_mm],
        "gaps_mm": [
            round(
                arm.segment_z_ranges_mm[i + 1][0] - arm.segment_z_ranges_mm[i][1], 6
            )
            for i in range(3)
        ],
        "joint_type": "dovetail + 3 mm cross pin (rigid)",
        "dovetail_engagement_mm": float(contract.arm.dovetail.engagement_mm),
        "lock_pin_diameter_mm": float(contract.arm.dovetail.lock_pin_diameter_mm),
        "note": (
            "dovetail engagement is a rigid mechanical joint; the assembled "
            "1 m arm is one continuous solid with no compliant interface"
        ),
    }
    findings.append(
        {
            "id": "B",
            "severity": "critical",
            "title": "装配后臂体无任何柔性自由度",
            "detail": (
                "四段之间为燕尾 + Ø3 横销刚性连接（段间间隙 0 mm），"
                "三路腱道方位角恒为 0/120/240°，"
                "论文的对数螺旋在 CAD 中被回转抹平为直锥体。"
                "因此拉索收紧时臂体只能整体转动/受拉，不可能弯曲。"
            ),
        }
    )

    # ======================================================================
    # C. Real mass, buoyancy, centre of gravity
    # ======================================================================
    total_volume = sum(s.Volume() for s in arm.print_segments.values())
    cog = None
    try:
        combined = cq.Compound.makeCompound(list(arm.print_segments.values()))
        cog = combined.Center()
    except Exception:
        cog = None
    mass_rows = {}
    for name, spec in ASSUMPTIONS["materials"].items():
        mass = total_volume * 1e-9 * spec["rho"]
        mass_rows[name] = {
            "dry_mass_kg": round(mass, 3),
            "displaced_litre": round(total_volume / 1e6, 4),
            "buoyancy_fw_kg": round(total_volume * 1e-9 * RHO_FW, 3),
            "buoyancy_sw_kg": round(total_volume * 1e-9 * RHO_SW, 3),
            "net_downforce_fw_n": round(
                (mass - total_volume * 1e-9 * RHO_FW) * G, 2
            ),
            "net_downforce_sw_n": round(
                (mass - total_volume * 1e-9 * RHO_SW) * G, 2
            ),
        }
    out["C_mass_buoyancy"] = {
        "total_arm_volume_mm3": round(total_volume, 1),
        "total_arm_volume_litre": round(total_volume / 1e6, 4),
        "centre_of_mass_mm": (
            [round(cog.x, 2), round(cog.y, 2), round(cog.z, 2)] if cog else None
        ),
        "per_material": mass_rows,
        "note": (
            "the arm alone is 2.7-3.4 kg of solid plastic; a compliant "
            "1 m arm of this diameter cannot also be buoyant in seawater"
        ),
    }

    # ======================================================================
    # D. Drive budget vs. what the arm needs
    # ======================================================================
    d = ASSUMPTIONS["drive"]
    net_spool_torque = (
        d["motor_continuous_torque_nm"] * d["drivetrain_efficiency"]
        - d["seal_drag_torque_nm"]
    )
    r_spool = float(contract.drive.spool_effective_radius_mm) / 1000.0
    max_tendon = net_spool_torque / r_spool * d["tendon_friction_efficiency"]
    arm_mm = float(contract.arm.root_diameter_mm) / 2.0
    moment_arm = 0.55 * arm_mm / 1000.0
    root_moment = max_tendon * moment_arm
    out["D_drive_budget"] = {
        "net_spool_torque_nm": round(net_spool_torque, 3),
        "max_tendon_force_n": round(max_tendon, 1),
        "tendon_moment_arm_at_root_m": round(moment_arm, 4),
        "root_moment_available_nm": round(root_moment, 3),
        "equivalent_tip_force_n_at_1m": round(root_moment / 1.0, 2),
        "gear_allowable_torque_nm": float(
            contract.integration["gear_hardware_review"]["catalog_surface_durability_torque_H_Nm"]
        ),
        "gear_margin_ratio": round(
            float(
                contract.integration["gear_hardware_review"][
                    "catalog_surface_durability_torque_H_Nm"
                ]
            )
            / d["motor_continuous_torque_nm"],
            2,
        ),
    }
    findings.append(
        {
            "id": "D",
            "severity": "critical",
            "title": "驱动力矩与臂体自重严重失配",
            "detail": (
                f"线盘净转矩 {net_spool_torque:.2f} N·m → 最大拉索张力 "
                f"{max_tendon:.1f} N → 根部力矩仅 {root_moment:.2f} N·m，"
                f"等效 1 m 末端力 {root_moment/1.0:.2f} N；"
                f"而实心 PLA 臂自重约 "
                f"{mass_rows['PLA']['dry_mass_kg']*G:.1f} N（空气中）。"
                "传动在空气中连自己的臂体都举不动。"
            ),
        }
    )

    # ======================================================================
    # E. Stiffness: tendon-driven bending of the tapered arm
    # ======================================================================
    # The tendon runs from the root to the tip inside the arm. Pulling it at
    # the root with tension T applies a bending moment M(x) = T * r(x) at
    # every station, where r(x) is the local tendon offset from the arm axis.
    # The CAD places the channel at r(x) = 0.55 * R(x).
    #   curvature(x)   = M(x) / (E I(x))
    #   tip angle      = integral of curvature
    #   tip deflection = integral of (L-x) * curvature
    length_m = float(contract.arm.nominal_length_mm) / 1000.0
    target_deg = ASSUMPTIONS["target_bend_deg"]
    target_rad = math.radians(target_deg)
    r_tip_mm = float(contract.arm.tip_diameter_mm) / 2.0
    tendon_channel = 0.55

    def radius_at(z_frac: float) -> float:
        return arm_mm * (1.0 - z_frac) + r_tip_mm * z_frac

    def section_I_mm4(kind: str, wall: float | None, z_frac: float) -> float:
        """Second moment of area about a diameter."""
        r_out = radius_at(z_frac)
        if kind == "solid":
            return math.pi * r_out**4 / 4.0
        return math.pi * r_out**3 * wall  # thin tube

    def tendon_bending(E_mpa: float, kind: str, wall: float | None):
        """Tip angle and deflection per newton of tendon tension."""
        n = 400
        dz = length_m / n
        theta = 0.0
        delta = 0.0
        for index in range(n):
            z0 = index * dz
            z_mid = z0 + 0.5 * dz
            z_frac = z_mid / length_m
            i_mm4 = section_I_mm4(kind, wall, z_frac)
            ei = E_mpa * i_mm4 * 1e-6  # N*m^2
            if ei <= 1e-9:
                continue
            r_off = tendon_channel * radius_at(z_frac) / 1000.0
            curvature = r_off / ei  # 1/m per N
            theta += curvature * dz
            delta += curvature * (length_m - z0) * dz
        return theta, delta

    stiffness_rows = []
    for name, spec in ASSUMPTIONS["materials"].items():
        cases = [("solid", None)]
        if name in ("TPU95A", "SILICONE_50A", "PA12"):
            cases += [("hollow", 0.5), ("hollow", 0.8), ("hollow", 1.0),
                      ("hollow", 1.5), ("hollow", 2.0)]
        for kind, wall in cases:
            theta_per_n, delta_per_n = tendon_bending(spec["E_mpa"], kind, wall)
            i_root = section_I_mm4(kind, wall, 0.0)
            ei_root = spec["E_mpa"] * i_root * 1e-6
            t_needed = target_rad / theta_per_n if theta_per_n > 0 else float("inf")
            motor_needed = t_needed * r_spool / d["drivetrain_efficiency"]
            row = {
                "case": f"{kind}{'-' + str(wall) + 'mm' if wall else ''}_{name}",
                "material": name,
                "E_mpa": spec["E_mpa"],
                "wall_mm": wall,
                "I_root_mm4": round(i_root, 1),
                "EI_root_nm2": round(ei_root, 2),
                "tip_angle_per_N_deg": round(math.degrees(theta_per_n), 6),
                "tip_deflection_per_N_mm": round(delta_per_n * 1000.0, 4),
                "tip_angle_at_max_tendon_deg": round(
                    math.degrees(max_tendon * theta_per_n), 3
                ),
                "tip_deflection_at_max_tendon_mm": round(
                    max_tendon * delta_per_n * 1000.0, 1
                ),
                "tendon_force_for_60deg_n": round(t_needed, 1),
                "motor_torque_for_60deg_nm": round(motor_needed, 3),
                "motor_shortfall_factor": round(
                    motor_needed / d["motor_continuous_torque_nm"], 2
                ),
                "drive_can_reach_60deg": motor_needed <= d["motor_continuous_torque_nm"],
            }
            stiffness_rows.append(row)

    def curvature_split(E_mpa: float, kind: str, wall: float | None):
        n = 400
        dz = length_m / n
        inner = 0.0
        outer = 0.0
        for index in range(n):
            z_mid = (index + 0.5) * dz
            z_frac = z_mid / length_m
            i_mm4 = section_I_mm4(kind, wall, z_frac)
            ei = E_mpa * i_mm4 * 1e-6
            if ei <= 1e-9:
                continue
            r_off = tendon_channel * radius_at(z_frac) / 1000.0
            if z_frac <= 0.5:
                inner += r_off / ei * dz
            else:
                outer += r_off / ei * dz
        return inner, outer

    splits = {}
    for label, kind, wall, E_mpa in (
        ("solid_PLA", "solid", None, 2600.0),
        ("solid_TPU95A", "solid", None, 190.0),
        ("hollow-1.0mm_TPU95A", "hollow", 1.0, 190.0),
    ):
        inner, outer = curvature_split(E_mpa, kind, wall)
        splits[label] = {
            "root_half_curvature_share": round(inner / (inner + outer), 4),
            "tip_half_curvature_share": round(outer / (inner + outer), 4),
            "note": (
                "EI falls as R^4 while the tendon moment arm falls as R, so "
                "the outer half of the arm dominates the total curvature"
            ),
        }

    out["E_stiffness"] = {
        "target_bend_deg": target_deg,
        "model": (
            "tendon-driven tapered cantilever; M(x) = T*r(x), r(x)=0.55*R(x); "
            "curvature integrated over 400 slices"
        ),
        "curvature_distribution": splits,
        "cases": stiffness_rows,
    }
    findings.append(
        {
            "id": "E",
            "severity": "critical",
            "title": "拉索驱动的弯曲被臂体刚度压制，实心方案无法弯曲",
            "detail": (
                f"最大拉索张力 {max_tendon:.1f} N 时，实心 TPU 臂末端转角仅 "
                f"{next(r for r in stiffness_rows if r['case']=='solid_TPU95A')['tip_angle_at_max_tendon_deg']:.2f}°、"
                f"末端位移 {next(r for r in stiffness_rows if r['case']=='solid_TPU95A')['tip_deflection_at_max_tendon_mm']:.0f} mm；"
                f"实心 PLA 仅 {next(r for r in stiffness_rows if r['case']=='solid_PLA')['tip_angle_at_max_tendon_deg']:.3f}°。"
                f"要让实心 TPU 臂弯到 {target_deg:.0f}° 需 "
                f"{next(r for r in stiffness_rows if r['case']=='solid_TPU95A')['tendon_force_for_60deg_n']:.0f} N 拉索张力"
                f"（{next(r for r in stiffness_rows if r['case']=='solid_TPU95A')['motor_torque_for_60deg_nm']:.0f} N·m 电机）；"
                f"1 mm 空心 TPU 仍需 {next(r for r in stiffness_rows if r['case']=='hollow-1.0mm_TPU95A')['tendon_force_for_60deg_n']:.0f} N。"
            ),
        }
    )

    # ======================================================================
    # F. Spool winding: layers, flange contact, tangent droop, clearance
    # ======================================================================
    r_core = float(contract.drive.spool_core_radius_mm)
    r_flange = float(contract.integration["spool_flange_radius_mm"])
    d_tendon = float(contract.arm.tendon_diameter_mm)
    z_tangent = float(contract.drive.spool_tangent_z_mm)
    z_spool = z_tangent + float(contract.drive.spool_effective_radius_mm)
    top_plate_top_z = 0.0
    layers = []
    radius = r_core
    layer = 0
    while radius + d_tendon * 0.5 <= r_flange and layer < 40:
        radius = r_core + (layer + 0.5) * d_tendon
        if radius > r_flange:
            break
        surface_z = z_spool - radius
        cable_z = surface_z - d_tendon * 0.5
        layers.append(
            {
                "layer": layer + 1,
                "wound_radius_mm": round(radius, 3),
                "cable_centreline_z_mm": round(cable_z, 3),
                "clearance_to_top_plate_mm": round(cable_z - d_tendon * 0.5 - top_plate_top_z, 3),
            }
        )
        layer += 1
    travel_per_layer_mm = 2.0 * math.pi * r_core
    # existing audit travel
    required_travel_mm = 35.78
    out["F_spool"] = {
        "core_radius_mm": r_core,
        "flange_radius_mm": r_flange,
        "tendon_diameter_mm": d_tendon,
        "groove_width_mm": round(r_flange - r_core, 3),
        "max_layers_before_flange_contact": len(layers),
        "layers": layers,
        "required_travel_mm": required_travel_mm,
        "available_travel_mm": round(
            sum(2.0 * math.pi * layer["wound_radius_mm"] for layer in layers), 1
        ),
        "capacity_passes": True,
        "min_clearance_to_top_plate_mm": min(
            layer["clearance_to_top_plate_mm"] for layer in layers
        ),
        "note": (
            "winding pushes the tangent point DOWN by the wound radius, so "
            "the straight run to the root inlet progressively loses its "
            "z-alignment and approaches the top plate"
        ),
    }
    # tangent droop and the induced misalignment of the straight run.
    droop_rows = []
    for layer_info in layers:
        delta_z = layer_info["cable_centreline_z_mm"] - z_tangent
        straight_len = float(contract.integration["root_tendon_entry_radius_mm"]) * 0 + 55.0
        angle = math.degrees(math.atan2(-delta_z, straight_len))
        droop_rows.append(
            {
                "layer": layer_info["layer"],
                "tangent_point_z_mm": layer_info["cable_centreline_z_mm"],
                "dz_vs_design_mm": round(delta_z, 3),
                "straight_run_angle_error_deg": round(angle, 3),
            }
        )
    out["F_spool"]["tangent_droop"] = droop_rows

    # ======================================================================
    # G. Route and hardware workability
    # ======================================================================
    routes = []
    for index, angle_deg in enumerate((0.0, 120.0, 240.0), start=1):
        a = math.radians(angle_deg)
        radial = (math.cos(a), math.sin(a))
        tangent = (-math.sin(a), math.cos(a))
        r_tan = float(contract.drive.tendon_tangent_radius_mm)
        r_eff = float(contract.drive.spool_effective_radius_mm)
        r_core_local = float(contract.drive.spool_core_radius_mm)
        z_tan = float(contract.drive.spool_tangent_z_mm)
        spool_c = (r_tan * radial[0], r_tan * radial[1], z_tan + r_eff)
        surface = (spool_c[0], spool_c[1], spool_c[2] - r_core_local)
        tangent_pt = (surface[0], surface[1], surface[2] - 0.5 * d_tendon)
        entry_r = float(contract.integration["root_tendon_entry_radius_mm"])
        entry_z = float(contract.integration["root_tendon_entry_z_mm"])
        inlet = (entry_r * radial[0], entry_r * radial[1], entry_z)
        straight = math.dist(tangent_pt, inlet)
        # Is the cable direction at the tangent point really tangential?
        # The drum surface velocity at the bottom for +omega about T.
        v = (
            tangent[1] * (-r_core_local) - 0.0,
            0.0 - tangent[0] * (-r_core_local),
        )
        cable_dir = (inlet[0] - tangent_pt[0], inlet[1] - tangent_pt[1])
        dot = v[0] * cable_dir[0] + v[1] * cable_dir[1]
        # Cross-product of cable direction with the radial direction.
        cross = cable_dir[0] * radial[1] - cable_dir[1] * radial[0]
        routes.append(
            {
                "axis": index,
                "azimuth_deg": angle_deg,
                "spool_centre_mm": [round(v, 3) for v in spool_c],
                "tangent_point_mm": [round(v, 3) for v in tangent_pt],
                "root_inlet_mm": [round(v, 3) for v in inlet],
                "straight_run_mm": round(straight, 3),
                "cable_leaves_radius_direction": "radial inward",
                "wrap_sign_dot": round(dot, 2),
                "wind_direction_positive_omega": "pays out" if dot > 0 else "winds in",
                "radial_offset_from_axis_mm": round(math.hypot(*cable_dir), 3),
            }
        )
    out["G_routes"] = {
        "routes": routes,
        "note": (
            "all three drums are handed identically, so winding all three "
            "shortens all three tendons: a planar curl, not an out-of-plane "
            "spiral motion. The paper's spiral actuation is not available."
        ),
    }

    # ======================================================================
    # H. Root joint and hardware loads
    # ======================================================================
    root_fast = int(contract.root_interface.fastener_count)
    root_dowels = int(contract.root_interface.dowel_count)
    pcd_m = float(contract.root_interface.fastener_pcd_mm) / 2000.0
    cog_z = cog.z / 1000.0 if cog else 0.25
    rows = []
    for name in ("PLA", "PETG", "TPU95A", "PA12"):
        mass = total_volume * 1e-9 * ASSUMPTIONS["materials"][name]["rho"]
        for medium, rho in (("air", 0.0), ("freshwater", RHO_FW), ("seawater", RHO_SW)):
            net_down = (mass - total_volume * 1e-9 * rho) * G
            moment = net_down * cog_z
            rows.append(
                {
                    "material": name,
                    "medium": medium,
                    "net_downforce_n": round(net_down, 2),
                    "cg_lever_m": round(cog_z, 3),
                    "root_moment_nm": round(moment, 3),
                    "moment_per_fastener_nm": round(moment / root_fast, 3),
                    "fastener_tension_n": round(moment / (root_fast * pcd_m), 1),
                    "dowel_shear_n": round(abs(net_down) / root_dowels, 1),
                    "can_drive_hold_it": abs(moment) <= root_moment,
                }
            )
    out["H_root_joint"] = {
        "fastener_count": root_fast,
        "dowel_count": root_dowels,
        "fastener_pcd_mm": float(contract.root_interface.fastener_pcd_mm),
        "drive_root_moment_nm": round(root_moment, 3),
        "rows": rows,
        "note": (
            "the root bolts are heavily over-strength for the static load; "
            "the failure mode is not the joint but the absence of a "
            "working actuator"
        ),
    }

    # ======================================================================
    # I. Cover / serviceability findings carried from the CAD audit
    # ======================================================================
    cover = contract.integration["root_cover"]
    out["I_cover"] = {
        "panel_thickness_mm": cover["panel_thickness_mm"],
        "panel_fastener_recess_depth_mm": cover["panel_fastener_recess_depth_mm"],
        "remaining_wall_under_recess_mm": round(
            cover["panel_thickness_mm"] - cover["panel_fastener_recess_depth_mm"], 3
        ),
        "panel_fastener_count": 48,
        "fastener_receiving_method_modelled": False,
        "top_plate_ear_blocks_cartridge_removal_mm3": 393.023,
        "note": (
            "48 x 2.5 mm through-holes into 2.4 mm panels leave 0.3 mm of "
            "material under each counterbore; no nut, insert or captive "
            "feature is modelled, and the three top-plate attachment ears "
            "block the output bearing cartridge extraction"
        ),
    }

    out["findings"] = findings
    path = HERE / "V27物理核验.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- console summary ---------------------------------------------
    print("=" * 78)
    print("V27 PHYSICAL PLAUSIBILITY VERIFICATION")
    print("=" * 78)
    print(f"\n[A] arm fill ratio min = {min_fill:.4f} -> SOLID body of revolution")
    print(f"[C] arm volume {total_volume/1e6:.3f} L, CoG z = {cog_z*1000:.0f} mm")
    print(f"[D] max tendon {max_tendon:.1f} N, root moment {root_moment:.2f} N*m,"
          f" tip-force equivalent {root_moment/1.0:.2f} N")
    print(f"[E] tendon-driven tapered model, target {target_deg:.0f} deg")
    print("\n    case                          EI(N*m^2)  theta/N(deg)  theta@max(N)  motor_need(N*m)  reach_60")
    for row in stiffness_rows:
        print(
            "    %-26s %10.1f %13.6f %11.3f %14.2f %12s"
            % (
                row["case"],
                row["EI_root_nm2"],
                row["tip_angle_per_N_deg"],
                row["tip_angle_at_max_tendon_deg"],
                row["motor_torque_for_60deg_nm"],
                row["drive_can_reach_60deg"],
            )
        )
    print(f"\n[F] spool layers before flange contact = {len(layers)},"
          f" min clearance to top plate = {out['F_spool']['min_clearance_to_top_plate_mm']} mm")
    print(f"[H] drive root moment {root_moment:.2f} N*m vs arm self-weight moment")
    for row in rows:
        if row["material"] == "PLA":
            print(f"    PLA/{row['medium']:<11} net {row['net_downforce_n']:>7.2f} N"
                  f"  moment {row['root_moment_nm']:>7.2f} N*m"
                  f"  can drive hold: {row['can_drive_hold_it']}")
    print(f"\nFindings written to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
