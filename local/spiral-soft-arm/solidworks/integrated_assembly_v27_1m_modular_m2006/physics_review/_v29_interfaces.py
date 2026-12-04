"""Three measurements the sealing design needs, exactly.

  1. THE TOP PLATE'S OPENING around each shaft: is it a clean circle,
     and what radius? (This decides the boss's nose and its O-ring.)
  2. THE CHAMBER'S CEILING OPENINGS at z = -8: which parts of the
     chamber's roof are actually open? (This decides what G7 must be
     — it is NOT a full disc; the bevel pods pass through.)
  3. THE COVER PANELS' inner radius, taken from their own faces (a
     boolean, not a point sample — the point sampling was too slow).
"""
from __future__ import annotations
import json, math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "diag_assembly.pkl"
OUT = HERE / "_v29_interface_measurements.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    report = {}

    # ---- 1. the plate's opening around each shaft ----------------------
    print("=" * 74)
    print("1. THE TOP PLATE'S OPENING around each shaft")
    print("=" * 74)
    plate = comp["fixed_top_plate"]
    open_report = {}
    for shaft, (x, y) in SHAFT_AXES.items():
        disc = cyl(40.0, -6.0, -2.0, x, y)
        opening = disc.cut(plate)
        try:
            opening = opening.clean()
        except Exception:
            pass
        verts = []
        for v in opening.Vertices():
            d = math.hypot(v.X - x, v.Y - y)
            a = math.degrees(math.atan2(v.Y - y, v.X - x))
            verts.append((round(d, 3), round(a, 2)))
        rs = [d for d, _a in verts]
        print("   %s: %d vertices, r %.3f .. %.3f, the area %.1f mm^2"
              % (shaft, len(verts), min(rs), max(rs), opening.Area()))
        for d, a in sorted(verts, key=lambda t: t[1]):
            print("        r %7.3f  azimuth %8.2f" % (d, a))
        open_report[shaft] = {"the_vertices": verts,
                              "the_r_min": round(min(rs), 3),
                              "the_r_max": round(max(rs), 3),
                              "the_area_mm2": round(opening.Area(), 2)}
    report["the_plate_openings"] = open_report
    print()

    # ---- 2. the chamber's ceiling openings at z = -8 --------------------
    print("=" * 74)
    print("2. THE CHAMBER'S CEILING at z = -8: what is open?")
    print("=" * 74)
    real = {n: c for n, c in comp.items() if n not in PHANTOMS}
    ann = cyl(125.0, -8.0, -6.0).cut(cyl(72.0, -9.0, -5.0)).clean()
    union = None
    for n, c in real.items():
        try:
            union = c if union is None else union.fuse(c)
        except Exception:
            continue
    free = ann.cut(union)
    try:
        free = free.clean()
    except Exception:
        pass
    patches = list(free.Solids()) if free is not None else []
    print("   %d open patches in the annulus r 72..125, z -8..-6"
          % len(patches))
    ceiling = []
    for patch in patches:
        b = patch.BoundingBox()
        centre = patch.Center()
        print("      an area %9.1f mm^2 at (x %7.1f, y %7.1f), "
              "r %6.1f..%6.1f"
              % (patch.Area(), centre.x, centre.y,
                 math.hypot(b.xmin, b.ymin), math.hypot(b.xmax, b.ymax)))
        ceiling.append({"the_area_mm2": round(patch.Area(), 2),
                        "the_centre": [round(centre.x, 2), round(centre.y, 2)]})
    report["the_ceiling_openings"] = ceiling
    print()

    # ---- 3. the cover panels' inner radius (boolean, not point-sampled)
    print("=" * 74)
    print("3. THE COVER PANELS' inner radius over z -8..+64")
    print("=" * 74)
    # a shell of free space in the band r 125..145 over z -8..+64
    band = (cyl(145.0, -8.0, 64.0).cut(cyl(125.0, -9.0, 65.0)).clean())
    panels = []
    for name, shape in comp.items():
        if "cover_upper_panel" not in name:
            continue
        gap = band.cut(shape)
        try:
            gap = gap.clean()
        except Exception:
            pass
        if gap is None or gap.Volume() < 1.0:
            panels.append((name, None, 0.0))
            print("   %-30s no free space in the band" % name)
            continue
        rs = []
        for v in gap.Vertices():
            rs.append(math.hypot(v.X, v.Y))
        # the panel's own material's innermost radius
        inner = cyl(125.0, -8.0, 64.0).cut(shape)
        try:
            inner = inner.clean()
        except Exception:
            pass
        mat_r = None
        if inner is not None and inner.Volume() > 1.0:
            mat_r = max(math.hypot(v.X, v.Y) for v in inner.Vertices())
        panels.append((name, mat_r, gap.Volume()))
        print("   %-30s the material's innermost radius %s, "
              "the free volume in the band %.0f mm^3"
              % (name, "%.2f" % mat_r if mat_r else "?", gap.Volume()))
    report["the_cover_panels"] = [{"the_name": n, "the_inner_r": m,
                                   "the_gap_mm3": v} for n, m, v in panels]
    print()

    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
