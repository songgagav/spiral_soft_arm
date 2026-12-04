"""Decisive structural checks on the V27 arm.

1. Is the arm a solid body of revolution or a hollow shell?
2. Is there any compliant/articulation feature between units or segments?
3. Real CAD mass, buoyancy and section stiffness.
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
from arm_module import build_arm_module  # noqa: E402

DENSITIES = {"PLA": 1240.0, "PETG": 1270.0, "TPU95A": 1200.0, "PA12": 1010.0}


def main() -> int:
    contract = load_contract()
    arm = build_arm_module(contract)
    out: dict = {"candidate_id": contract.candidate_id}

    # --- 1. Cross-section boolean at several heights -------------------
    segment = arm.print_segments["arm_segment_01"]
    section_rows = []
    for z_mm in (4.0, 20.0, 60.0, 120.0):
        try:
            cutter = cq.Workplane("XY").workplane(offset=z_mm).circle(200.0).extrude(0.02)
            sliver = segment.intersect(cutter)
            area = sliver.Volume() / 0.02
        except Exception as exc:  # pragma: no cover - diagnostic path
            section_rows.append({"z_mm": z_mm, "error": str(exc)})
            continue
        # Outer radius from the same slice.
        try:
            cutter_big = cq.Workplane("XY").workplane(offset=z_mm).circle(200.0).extrude(0.02)
            sec = segment.intersect(cutter_big)
            bb = sec.BoundingBox()
            r_max = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
        except Exception:
            r_max = float("nan")
        disc = math.pi * r_max**2 if r_max == r_max else float("nan")
        section_rows.append(
            {
                "z_mm": z_mm,
                "section_area_mm2": round(area, 2),
                "outer_radius_mm": round(r_max, 3),
                "filled_disc_area_mm2": round(disc, 2) if disc == disc else None,
                "fill_ratio": round(area / disc, 4) if disc == disc and disc else None,
            }
        )
    out["cross_sections"] = section_rows

    # --- 2. Volume / mass / buoyancy ----------------------------------
    volumes = {name: shape.Volume() for name, shape in arm.print_segments.items()}
    total_volume = sum(volumes.values())
    out["segment_volumes_mm3"] = {k: round(v, 1) for k, v in volumes.items()}
    out["total_arm_volume_mm3"] = round(total_volume, 1)
    out["total_arm_volume_litre"] = round(total_volume / 1e6, 4)
    out["mass_by_material_kg"] = {
        name: round(total_volume * 1e-9 * density, 3)
        for name, density in DENSITIES.items()
    }
    out["displaced_volume_litre"] = round(total_volume / 1e6, 4)
    out["buoyancy_kg_freshwater"] = round(total_volume * 1e-9 * 1000.0, 3)
    out["buoyancy_kg_seawater"] = round(total_volume * 1e-9 * 1025.0, 3)
    for name, density in DENSITIES.items():
        out.setdefault("net_buoyancy_kg", {})[name] = round(
            total_volume * 1e-9 * 1025.0 - total_volume * 1e-9 * density, 3
        )

    # --- 3. Segment articulation: any gap / hinge between segments? -----
    bounds = [list(r) for r in arm.segment_z_ranges_mm]
    out["segment_z_ranges_mm"] = bounds
    out["segment_gaps_mm"] = [
        round(bounds[i + 1][0] - bounds[i][1], 4) for i in range(len(bounds) - 1)
    ]

    # --- 4. Solid-section bending stiffness, per material --------------
    # Root section is the governing one: solid disc, R = root_diameter/2.
    root_radius = 0.5 * float(contract.arm.root_diameter_mm)
    i_solid = math.pi * root_radius**4 / 4.0  # bending about a diameter
    stiffness = {}
    for name, e_pa in (
        ("TPU95A", 120e6),
        ("TPU95A_hi", 260e6),
        ("PA12", 1100e6),
        ("PETG", 1900e6),
        ("PLA", 2600e6),
    ):
        ei = e_pa * i_solid * 1e-12  # N*m^2
        length = float(contract.arm.nominal_length_mm) / 1000.0
        k_tip = 3.0 * ei / length**3  # N/m
        stiffness[name] = {
            "E_pa": e_pa,
            "I_root_mm4": round(i_solid, 1),
            "EI_root_nm2": round(ei, 2),
            "tip_stiffness_n_per_m": round(k_tip, 1),
            "tip_deflection_at_78N_mm": round(78.0 / k_tip * 1000.0, 3),
            "tip_angle_at_78N_deg": round(
                math.degrees(1.5 * 78.0 / k_tip / length), 3
            ),
        }
    out["solid_section_stiffness"] = stiffness

    # --- 5. Required stiffness to reach a target bend ------------------
    max_tendon_force = 56.0  # from the drive budget
    moment_arm_root_mm = 0.55 * root_radius
    root_moment_nm = max_tendon_force * moment_arm_root_mm / 1000.0
    out["drive_reach"] = {
        "max_tendon_force_n": max_tendon_force,
        "tendon_moment_arm_at_root_mm": round(moment_arm_root_mm, 2),
        "root_moment_available_nm": round(root_moment_nm, 3),
        "required_EI_for_60deg_nm2": None,
    }
    length_m = float(contract.arm.nominal_length_mm) / 1000.0
    tip_deflection_for_60deg = length_m * math.tan(math.radians(30.0))
    required_ei = (
        max_tendon_force * length_m**3 / (3.0 * tip_deflection_for_60deg)
    )
    out["drive_reach"]["required_EI_for_60deg_nm2"] = round(required_ei, 2)
    out["drive_reach"]["tip_deflection_for_60deg_m"] = round(tip_deflection_for_60deg, 4)
    out["drive_reach"]["solid_arm_EI_ratio"] = round(
        stiffness["TPU95A"]["EI_root_nm2"] / required_ei, 1
    )

    # --- 6. What a hollow shell would need -----------------------------
    shell_rows = []
    for thickness in (0.8, 1.0, 1.2, 1.5, 2.0, 2.4):
        i_shell = math.pi * root_radius**3 * thickness  # thin tube
        for name, e_pa in (("TPU95A", 120e6), ("PA12", 1100e6)):
            ei = e_pa * i_shell * 1e-12
            k_tip = 3.0 * ei / length_m**3
            shell_rows.append(
                {
                    "material": name,
                    "wall_mm": thickness,
                    "EI_root_nm2": round(ei, 2),
                    "tip_stiffness_n_per_m": round(k_tip, 1),
                    "tip_angle_at_78N_deg": round(
                        math.degrees(1.5 * 78.0 / k_tip / length_m), 2
                    ),
                    "meets_60deg_target": ei >= required_ei,
                }
            )
    out["hollow_shell_stiffness"] = shell_rows

    path = HERE / "arm_structure_audit.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print(json.dumps(out, ensure_ascii=False, indent=2)[:2000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
