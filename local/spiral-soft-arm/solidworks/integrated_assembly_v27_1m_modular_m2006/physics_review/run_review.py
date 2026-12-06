"""Entry point: run the V27 physical plausibility review."""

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

import physics_model as pm  # noqa: E402
from model_contract import load_contract  # noqa: E402


def main() -> int:
    contract = load_contract()
    report: dict = {
        "candidate_id": contract.candidate_id,
        "status": "physical_plausibility_estimate_not_physical_release",
        "hardware_validated": False,
        "qualified": False,
    }

    sections = pm.build_sections(contract, wall_thickness_mm=2.4)
    report["section_model"] = {
        "wall_thickness_mm": 2.4,
        "sample_count": len(sections),
        "note": (
            "hollow circular section; wall from 0.55*R tendon channel outward"
        ),
        "sections": [
            {
                "z_mm": round(s.z_mm, 3),
                "outer_radius_mm": round(s.outer_radius_mm, 3),
                "inner_radius_mm": round(s.inner_radius_mm, 3),
                "area_mm2": round(s.area_mm2, 3),
                "bending_inertia_mm4": round(s.bending_moment_mm4, 3),
            }
            for s in sections
        ],
    }

    stiffness_cases = []
    for material, modulus_range in pm.FLEX_MODULUS_PA.items():
        for modulus in modulus_range:
            result = pm.compute_stiffness(
                contract,
                sections,
                material=material,
                wall_thickness_mm=2.4,
                flex_modulus_mpa=modulus,
                density_kg_m3=pm.MATERIALS[material],
            )
            stiffness_cases.append(
                {
                    **{k: v for k, v in result.__dict__.items()},
                    "flex_modulus_mpa": modulus,
                }
            )
    report["stiffness"] = stiffness_cases

    drive = pm.compute_drive_budget(contract)
    report["drive_budget"] = drive.__dict__

    routes = pm.compute_spool_routes(contract)
    report["spool_routes"] = [r.__dict__ for r in routes]

    bends = pm.compute_bend_kinematics(
        contract,
        pm.StiffnessResult(**stiffness_cases[0]),
        drive,
        drive.max_tendon_force_n,
    )
    report["bend_kinematics"] = [b.__dict__ for b in bends]

    out = HERE / "V27物理合理性.json"
    out.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
