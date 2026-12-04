"""Dump real arm geometry: per-segment volume, bbox, and section radii."""

from __future__ import annotations

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
for _path in (str(HERE), str(V27)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from model_contract import load_contract  # noqa: E402
from arm_module import build_arm_module  # noqa: E402


def main() -> int:
    contract = load_contract()
    arm = build_arm_module(contract)
    out: dict = {
        "segments": {},
        "tendon_centerlines": [
            {
                "name": c.name,
                "angle_deg": c.angle_deg,
                "sample_count": len(c.samples),
                "samples": [[round(v, 4) for v in p] for p in c.samples],
            }
            for c in arm.tendon_centerlines
        ],
        "segment_z_ranges_mm": [list(r) for r in arm.segment_z_ranges_mm],
        "segment_boundary_z_mm": list(arm.segment_boundary_z_mm),
        "dovetails": [
            {
                "name": d.name,
                "unit_index": d.unit_index,
                "boundary_z_mm": d.boundary_z_mm,
                "engagement_mm": d.engagement_mm,
                "minimum_tendon_clearance_mm": d.minimum_tendon_clearance_mm,
                "lock_pin_length_mm": d.lock_pin_length_mm,
            }
            for d in arm.dovetails
        ],
    }
    for name, shape in arm.print_segments.items():
        bb = shape.BoundingBox()
        out["segments"][name] = {
            "volume_mm3": round(shape.Volume(), 3),
            "bbox": {
                "xmin": round(bb.xmin, 3),
                "xmax": round(bb.xmax, 3),
                "ymin": round(bb.ymin, 3),
                "ymax": round(bb.ymax, 3),
                "zmin": round(bb.zmin, 3),
                "zmax": round(bb.zmax, 3),
            },
            "solid_count": len(shape.Solids()),
        }
    total = sum(s["volume_mm3"] for s in out["segments"].values())
    out["total_arm_volume_mm3"] = round(total, 3)
    path = HERE / "arm_geometry.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print("total arm volume mm3:", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
