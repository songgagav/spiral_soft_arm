"""Settle the reference SpiRob geometry definitively.

Questions:
  1. Is the reference part a flat plate (spiral in XY, extruded in Z) or a
     cone/3D body (spiral wrapped about Z)?
  2. Are there gaps between units, and what is the elastic-axis thickness
     relative to unit width?
  3. What is the unit count, the per-unit angular step, and the taper?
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


def analyse(tris):
    zs = sorted({round(p[2], 4) for t in tris for p in t})
    # How many distinct Z layers? A flat plate has few; a cone has many.
    zs_sorted = sorted(set(zs))
    # Radial extent as a function of Z
    by_z = {}
    for t in tris:
        for x, y, z in t:
            by_z.setdefault(round(z, 2), []).append(math.hypot(x, y))
    prof = []
    for z in sorted(by_z):
        vals = by_z[z]
        prof.append(
            {
                "z": z,
                "r_mean": round(sum(vals) / len(vals), 3),
                "r_min": round(min(vals), 3),
                "r_max": round(max(vals), 3),
                "n": len(vals),
            }
        )
    # Angular occupancy: which (theta) values have material, per Z band
    bands = 12
    zmin, zmax = min(zs_sorted), max(zs_sorted)
    ang = [[] for _ in range(bands)]
    for t in tris:
        for x, y, z in t:
            b = min(bands - 1, int((z - zmin) / max(zmax - zmin, 1e-9) * bands))
            ang[b].append(math.degrees(math.atan2(y, x)) % 360.0)
    ang_rows = []
    for i, vals in enumerate(ang):
        if not vals:
            continue
        # Angular gaps = evidence of separated units
        sv = sorted(vals)
        gaps = []
        for j in range(1, len(sv)):
            d = sv[j] - sv[j - 1]
            if d > 5.0:
                gaps.append(round(d, 1))
        ang_rows.append(
            {
                "band": i,
                "z_lo": round(zmin + (zmax - zmin) * i / bands, 2),
                "angle_occupancy_pct": round(100.0 * len(set(round(v, 1) for v in vals)) / 360.0, 1),
                "n_gaps_over_5deg": len(gaps),
                "largest_gaps_deg": sorted(gaps, reverse=True)[:4],
            }
        )
    return {
        "z_layers": len(zs_sorted),
        "z_min": round(zmin, 3),
        "z_max": round(zmax, 3),
        "z_span": round(zmax - zmin, 3),
        "radius_profile": prof,
        "angular_occupancy": ang_rows,
    }


def main() -> int:
    root = Path(
        "E:/Spiral_Robots/参考文件/Open-Spiral-Robots/Open-Spiral-Robots-code"
        "/fabrication/example/_split_test"
    )
    out = {"parts": []}
    for path in sorted(root.glob("*.stl")):
        tris = read_stl(path)
        info = analyse(tris)
        info["file"] = path.name
        info["triangles"] = len(tris)
        out["parts"].append(info)
        print(f"\n=== {path.name}  ({len(tris)} tris) ===")
        print(f"  Z layers {info['z_layers']}  span {info['z_span']} mm "
              f"({info['z_min']} .. {info['z_max']})")
        for row in info["radius_profile"]:
            if abs(row["z"] * 4 - round(row["z"] * 4)) < 0.01 and row["n"] > 20:
                pass
        prof = info["radius_profile"]
        step = max(1, len(prof) // 8)
        for row in prof[::step]:
            print(f"    z={row['z']:7.2f}  r_mean={row['r_mean']:7.3f}  "
                  f"r[{row['r_min']:.2f}..{row['r_max']:.2f}]  n={row['n']}")
        for row in info["angular_occupancy"]:
            print(f"    band {row['band']:2d} z>{row['z_lo']:7.2f}  "
                  f"angle_occ={row['angle_occupancy_pct']:5.1f}%  "
                  f"gaps>{row['n_gaps_over_5deg']} {row['largest_gaps_deg']}")
    path = Path(__file__).resolve().parent / "reference_geometry.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nwrote", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
