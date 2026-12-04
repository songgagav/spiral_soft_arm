"""Decisive check: rebuild the reference's 3-cable unit solid and compare it
against the reference's own printed STL.

This settles three questions at once:
  1. Is the printed part a revolved drum (as the reference's export code
     does) or something else?
  2. Where does the cable channel sit relative to the material?
  3. Is the elastic core present in the printed part?

Source of truth for the geometry: the reference tool's
`_build_unfold_polygons` + `_build_frustum_solid`, ported in
reference_geometry.py. Source of truth for the printed part:
fabrication/example/_split_test2/baselink_part0*.stl
"""

from __future__ import annotations

import collections
import json
import math
from pathlib import Path
import sys

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from reference_geometry import _build_unfold_polygons  # noqa: E402

REF_ROOT = Path(
    "E:/Spiral_Robots/参考文件/Open-Spiral-Robots/Open-Spiral-Robots-code"
    "/fabrication/example/_split_test2"
)


def read_stl(path: Path):
    data = path.read_bytes()
    header = data[:2048]
    if header[:5] == b"solid" and b"facet" in header:
        text = data.decode("utf-8", errors="replace")
        tris, verts = [], []
        for line in text.splitlines():
            line = line.strip()
            if line.startswith("vertex"):
                parts = line.split()
                verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
                if len(verts) == 3:
                    tris.append(tuple(verts))
                    verts = []
        return tris
    import struct

    count = struct.unpack("<I", data[80:84])[0]
    tris = []
    offset = 84
    for _ in range(count):
        vals = struct.unpack("<12fH", data[offset : offset + 50])
        tris.append(
            [
                (vals[3], vals[4], vals[5]),
                (vals[6], vals[7], vals[8]),
                (vals[9], vals[10], vals[11]),
            ]
        )
        offset += 50
    return tris


def stl_radius_profile(path: Path, step: float = 0.5):
    tris = read_stl(path)
    by = collections.defaultdict(list)
    for t in tris:
        for x, y, z in t:
            by[round(z, 3)].append(math.hypot(x, y))
    prof = []
    for z in sorted(by):
        v = by[z]
        prof.append((z, min(v), max(v)))
    return prof


def revolve_reference_unit(a, b, dtheta_deg, p, unit_index):
    """Rebuild one unit exactly as the reference's 3-cable export does:
    `cq.Workplane("XY").polyline(poly).close().revolve(360, (0,0,0), (1,0,0))`.
    """
    turns = 4.0
    primary, _ = _build_unfold_polygons(a, b, dtheta_deg, p, turns, 40)
    poly = list(primary[unit_index])
    solid = (
        cq.Workplane("XY")
        .polyline(poly)
        .close()
        .revolve(360, (0, 0, 0), (1, 0, 0))
        .val()
    )
    return solid, poly


def main() -> int:
    out = {}

    # ---- the reference's own defaults -------------------------------------
    a, b, dtheta_deg, p = 4.95, 0.1764, 30, 0.5
    turns = 4.0
    primary, _ = _build_unfold_polygons(a, b, dtheta_deg, p, turns, 40)
    poly_root = list(primary[-1])
    print("reference layout, ROOT unit polygon (x=axial, y=radial):")
    for x, y in poly_root:
        print(f"   {x:10.4f} {y:10.4f}")

    x0 = min(x for x, _ in poly_root)
    x1 = max(x for x, _ in poly_root)
    print(f"\nroot unit spans x {x0:.3f} .. {x1:.3f}  (len {x1-x0:.3f})")
    print(f"root unit max radius {max(y for _,y in poly_root):.4f}")

    # ---- rebuild it as a solid and measure its radius profile -------------
    solid = (
        cq.Workplane("XY")
        .polyline(poly_root)
        .close()
        .revolve(360, (0, 0, 0), (1, 0, 0))
        .val()
    )
    bb = solid.BoundingBox()
    print(f"\nrevolved solid bbox: X {bb.xmin:.3f}..{bb.xmax:.3f} "
          f"Y {bb.ymin:.3f}..{bb.ymax:.3f} Z {bb.zmin:.3f}..{bb.zmax:.3f}")
    print(f"revolved solid volume {solid.Volume():.2f} mm^3")

    # radius of the revolved solid along X (the arm axis)
    xs = [bb.xmin + (bb.xmax - bb.xmin) * i / 40 for i in range(41)]
    prof = []
    for x in xs:
        # slice: use a thin cut and take the max radius
        try:
            sl = solid.cut(
                cq.Workplane("XY").box(0.02, 400, 400).translate((x, 0, 0)).val()
            )
            if sl.Volume() <= 0:
                r = 0.0
            else:
                sbb = sl.BoundingBox()
                r = max(
                    math.hypot(v.X, v.Y)
                    for v in sl.Vertices()
                ) if sl.Vertices() else 0.0
        except Exception:
            r = 0.0
        prof.append((round(x, 2), round(r, 3)))

    print("\nrevolved solid radius vs X:")
    for x, r in prof:
        print(f"   x={x:8.2f}  r={r:8.3f}")

    out["reference_unit_polygon"] = poly_root
    out["revolved_bbox"] = {
        "x": [bb.xmin, bb.xmax], "y": [bb.ymin, bb.ymax], "z": [bb.zmin, bb.zmax]
    }
    out["revolved_volume_mm3"] = solid.Volume()
    out["revolved_radius_vs_x"] = prof

    # ---- the printed STL ---------------------------------------------------
    for name in ("baselink_part01.stl", "baselink_part04.stl"):
        path = REF_ROOT / name
        if not path.exists():
            continue
        prf = stl_radius_profile(path)
        zs = [p[0] for p in prf]
        print(f"\n{name}: z {min(zs):.2f}..{max(zs):.2f}")
        # widest annulus
        best = max(prf, key=lambda p: p[2] - p[1])
        print(f"   widest annulus at z={best[0]:.2f}: r {best[1]:.3f}..{best[2]:.3f}")
        for z, lo, hi in prf[:: max(1, len(prf) // 12)]:
            print(f"   z={z:8.3f}  r {lo:8.3f}..{hi:8.3f}")
        out[name] = {
            "z_min": min(zs),
            "z_max": max(zs),
            "widest_annulus": {"z": best[0], "r_min": best[1], "r_max": best[2]},
            "profile": prf[:: max(1, len(prf) // 60)],
        }

    path = HERE / "reference_geometry_check.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
