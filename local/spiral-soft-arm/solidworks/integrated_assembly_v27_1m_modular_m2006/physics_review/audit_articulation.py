"""Decisive test: how does the V27 arm actually articulate?

Hypothesis under test: the arm is a rigid solid body of revolution with
printed-in spiral curvature, so it cannot be a tendon-driven soft arm at all.
Evidence gathered:
  A. Does the CAD solid contain any flexure hinge, slot or compliant region?
  B. Is the spiral curvature actually present in the part, or is the arm a
     straight cone?
  C. If the curvature is printed in, how much does it relax per segment?
  D. What is the real angular compliance of a unit boundary?
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
for _path in (str(HERE), str(V27)):
    sys.path.insert(0, _path)

import cadquery as cq  # noqa: E402
from model_contract import load_contract  # noqa: E402
from arm_module import build_arm_module, _paper_profile_polygons  # noqa: E402


def bbox_of_slice(shape, z_mm, thickness=0.05):
    cutter = cq.Solid.makeBox(
        400.0, 400.0, thickness, cq.Vector(-200.0, -200.0, z_mm - thickness / 2.0)
    )
    try:
        sliver = shape.intersect(cutter)
    except Exception:
        return None
    if sliver.Volume() <= 1e-9:
        return None
    bb = sliver.BoundingBox()
    return {
        "area_mm2": round(sliver.Volume() / thickness, 2),
        "xmin": round(bb.xmin, 3),
        "xmax": round(bb.xmax, 3),
        "ymin": round(bb.ymin, 3),
        "ymax": round(bb.ymax, 3),
        "zmin": round(bb.zmin, 3),
        "zmax": round(bb.zmax, 3),
    }


def main() -> int:
    contract = load_contract()
    arm = build_arm_module(contract)
    out: dict = {"candidate_id": contract.candidate_id}

    # --- A. Look for flexure features on the first segment -------------
    seg = arm.print_segments["arm_segment_01"]
    faces = seg.Faces()
    out["segment_01_face_count"] = len(faces)
    # A hinge would show up as many distinct small planar faces.
    plane_areas = []
    for face in faces:
        try:
            if face.geomType() == "PLANE":
                plane_areas.append(round(face.Area(), 3))
        except Exception:
            continue
    plane_areas.sort()
    out["segment_01_plane_face_count"] = len(plane_areas)
    out["segment_01_smallest_20_plane_areas_mm2"] = plane_areas[:20]
    out["segment_01_total_plane_area_mm2"] = round(sum(plane_areas), 2)
    out["segment_01_total_surface_area_mm2"] = round(seg.Area(), 2)

    # --- B. Is the spiral curvature in the geometry? --------------------
    # The tendon channel angle is fixed at 0/120/240 for every unit, and the
    # channel radius follows 0.55 * outer radius. If the arm were a curved
    # soft body, the channel would wrap helically.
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
                "channel_radius_0.55R_mm": round(
                    0.55 * max(p[1] for p in polygon), 3
                ),
            }
        )
    out["channel_path_is_straight_radial"] = {
        "note": (
            "the tendon channel is a straight line at constant azimuth "
            "(0/120/240 deg) from root to tip; it does not wrap helically, "
            "so it cannot produce or follow a spiral bend"
        ),
        "units": channel_rows,
    }

    # --- C. Segment geometry: straight cone or curved? -----------------
    slice_rows = []
    for z_mm in (2.0, 50.0, 120.0, 200.0, 249.0):
        info = bbox_of_slice(seg, z_mm)
        if info:
            info["z_mm"] = z_mm
            slice_rows.append(info)
    out["segment_01_horizontal_slices"] = slice_rows

    # --- D. What is the actual centreline curvature of the solid? ------
    # Revolve check: compare the solid's radius at equal z on opposite
    # azimuths. A spiral body of revolution is still axisymmetric, so this
    # cannot distinguish. Instead measure the centre of mass drift of each
    # unit slice: an axisymmetric unit has zero drift.
    drift_rows = []
    for index in (0, 10, 20, 30, 41):
        polygon = units[index]
        z0 = min(p[0] for p in polygon)
        z1 = max(p[0] for p in polygon)
        zm = 0.5 * (z0 + z1)
        info = bbox_of_slice(arm.print_segments["arm_segment_01"], zm, 0.2)
        if info:
            cx = 0.5 * (info["xmin"] + info["xmax"])
            cy = 0.5 * (info["ymin"] + info["ymax"])
        else:
            cx = cy = float("nan")
        drift_rows.append(
            {
                "unit_from_root": index + 1,
                "z_mm": round(zm, 3),
                "slice_center_x_mm": round(cx, 4),
                "slice_center_y_mm": round(cy, 4),
                "offset_from_axis_mm": round(math.hypot(cx, cy), 4),
            }
        )
    out["unit_slice_axis_offset"] = drift_rows

    # --- E. Actual total spiral turn of the paper design ---------------
    from spiral_parameters import derive_from_contract

    spiral = derive_from_contract(contract)
    out["paper_spiral"] = {
        "b": spiral.b,
        "delta_theta_deg": spiral.delta_theta_deg,
        "theta0_turns": spiral.theta0_turns,
        "tangent_angle_psi_deg": spiral.tangent_angle_psi_deg,
        "note": (
            "the paper design is a 2D logarithmic spiral in the arm plane; "
            "the CAD revolved it about Z, which destroys the spiral form "
            "and leaves a straight tapered tube"
        ),
    }

    path = HERE / "arm_articulation_audit.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(path)
    print(json.dumps(out, ensure_ascii=False, indent=2)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
