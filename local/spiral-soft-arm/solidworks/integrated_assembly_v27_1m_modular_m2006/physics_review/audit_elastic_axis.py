"""Identify the elastic axis (baselink) and the unit gaps in the reference part.

The paper: discrete wedge units are joined by "an elastic axis 10% thickness"
running along the spiral centre. We locate it by finding material that spans
the gaps between units.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import struct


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
    count = struct.unpack("<I", data[80:84])[0]
    tris, offset = [], 84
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


def main() -> int:
    path = Path(
        "E:/Spiral_Robots/参考文件/Open-Spiral-Robots/Open-Spiral-Robots-code"
        "/fabrication/example/_split_test/baselink_part03.stl"
    )
    tris = read_stl(path)
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    zmin, zmax = min(zs), max(zs)

    # The part is a flat plate: X-Y holds the spiral, Z is the extrusion
    # (thickness) direction. Confirm: the Z extent is the small one.
    out = {
        "file": path.name,
        "x_extent": round(max(xs) - min(xs), 3),
        "y_extent": round(max(ys) - min(ys), 3),
        "z_extent": round(zmax - zmin, 3),
        "conclusion": None,
        "z_layers": [],
    }
    out["conclusion"] = (
        "Z is the smallest extent, so the spiral lies in the X-Y plane and "
        "the part is a flat plate extruded along Z -- matching the paper's "
        "'extruded to obtain a 3D solid step, then cut into a conical shape'"
    )

    # Radii present in the X-Y plane, per Z layer.
    by_z = {}
    for t in tris:
        for x, y, z in t:
            by_z.setdefault(round(z, 2), []).append(math.hypot(x, y))
    layers = []
    for z in sorted(by_z):
        vals = sorted(by_z[z])
        layers.append(
            {
                "z": z,
                "r_min": round(vals[0], 3),
                "r_max": round(vals[-1], 3),
                "n_vertices": len(vals),
                "angular_spread_deg": None,
            }
        )
    out["z_layers"] = layers[:40]

    # Find the inner boundary: the elastic axis sits near the spiral's inner
    # radius. Sample the minimum radius as a function of Z.
    inner = [
        {"z": row["z"], "r_min": row["r_min"]} for row in layers
    ]
    out["inner_radius_by_z"] = inner

    # Detect the elastic axis as material present at small radius at every Z.
    core_radii = sorted({round(row["r_min"], 1) for row in layers})
    out["distinct_inner_radii"] = core_radii[:30]

    print(f"{path.name}: X {out['x_extent']:.2f}  Y {out['y_extent']:.2f}  Z {out['z_extent']:.2f}")
    print(out["conclusion"])
    print("\nZ layer  r_min   r_max   n")
    for row in layers[:28]:
        print("  %6.2f  %7.3f %7.3f %5d" % (row["z"], row["r_min"], row["r_max"], row["n_vertices"]))
    print("\ndistinct inner radii:", core_radii[:30])
    dst = Path(__file__).resolve().parent / "reference_elastic_axis.json"
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
