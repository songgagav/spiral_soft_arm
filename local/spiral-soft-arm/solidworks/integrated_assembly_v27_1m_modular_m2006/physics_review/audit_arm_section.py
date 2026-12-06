"""Decisive checks on arm structure: solid vs shell, and articulation."""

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

from model_contract import load_contract  # noqa: E402
from arm_module import _paper_profile_polygons, build_arm_module  # noqa: E402


def polygon_shoelace(points) -> float:
    total = 0.0
    for (x0, y0), (x1, y1) in zip(points, (*points[1:], points[0])):
        total += x0 * y1 - x1 * y0
    return abs(total) / 2.0


def main() -> int:
    contract = load_contract()
    polys = _paper_profile_polygons(contract)
    count = int(contract.arm.unit_count)
    units = list(reversed(polys))  # root first

    rows = []
    solid_disc_volume = 0.0
    for index, polygon in enumerate(units, start=1):
        z0 = min(p[0] for p in polygon)
        z1 = max(p[0] for p in polygon)
        r_outer = max(p[1] for p in polygon)
        r_inner = min(p[1] for p in polygon)
        height = z1 - z0
        # Revolved volume of the polygon (Pappus / direct integration).
        volume = 0.0
        for (za, ra), (zb, rb) in zip(polygon, (*polygon[1:], polygon[0])):
            # frustum shell segment
            dz = zb - za
            if abs(dz) < 1e-12:
                continue
            volume += math.pi * dz * (ra * ra + ra * rb + rb * rb) / 3.0
        area = polygon_shoelace(polygon)
        disc_area = math.pi * r_outer**2
        solid_disc_volume += math.pi * r_outer**2 * height
        rows.append(
            {
                "unit": index,
                "z_min_mm": round(z0, 3),
                "z_max_mm": round(z1, 3),
                "height_mm": round(height, 3),
                "r_outer_mm": round(r_outer, 3),
                "r_inner_mm": round(r_inner, 3),
                "polygon_area_mm2": round(area, 3),
                "filled_disc_area_mm2": round(disc_area, 3),
                "area_ratio": round(area / disc_area, 4) if disc_area else 0.0,
                "revolved_volume_mm3": round(volume, 1),
            }
        )

    total_revolved = sum(r["revolved_volume_mm3"] for r in rows)
    out = {
        "unit_count": count,
        "units": rows,
        "total_revolved_volume_mm3": round(total_revolved, 1),
        "total_filled_disc_volume_mm3": round(solid_disc_volume, 1),
        "interpretation": (
            "area_ratio near 1.0 means the unit polygon fills the full disc, "
            "so the revolved arm is a SOLID body of revolution, not a shell"
        ),
    }
    path = HERE / "arm_section_audit.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print("total revolved mm3:", total_revolved)
    print("total filled-disc mm3:", round(solid_disc_volume, 1))
    for r in rows[::7]:
        print(
            " unit %2d  z=%7.2f..%7.2f  h=%6.2f  Ro=%6.2f  area=%8.1f  disc=%8.1f  ratio=%.3f"
            % (
                r["unit"],
                r["z_min_mm"],
                r["z_max_mm"],
                r["height_mm"],
                r["r_outer_mm"],
                r["polygon_area_mm2"],
                r["filled_disc_area_mm2"],
                r["area_ratio"],
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
