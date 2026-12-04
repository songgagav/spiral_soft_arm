"""THE SHAFT PASSAGE, exactly: the top plate's hole and the free bands.

This is the single measurement the seal design turns on. For each
shaft it reports:
  * every cylindrical face of the top plate near the axis (the hole);
  * the free radial bands about the axis at every height, with any
    failed boolean cut REPORTED (a silent cut failure shows up as
    free space where there is material).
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
OUT = HERE / "_v29_shaft_passage.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
R_WINDOW = 30.0


def bands(space, x, y, z, half=0.15):
    slab = cq.Solid.makeBox(2 * R_WINDOW, 2 * R_WINDOW, 2 * half,
                            cq.Vector(x - R_WINDOW, y - R_WINDOW, z - half))
    try:
        s = space.intersect(slab)
        s = s.clean()
    except Exception as exc:
        return None, str(exc)
    if s is None or s.Volume() < 0.005:
        return [], ""
    out = []
    for piece in s.Solids():
        rs = [math.hypot(v.X - x, v.Y - y) for v in piece.Vertices()]
        if rs:
            out.append((round(min(rs), 2), round(max(rs), 2)))
    out.sort()
    return out, ""


def main() -> int:
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]

    report = {}
    for tag, (x, y) in SHAFT_AXES.items():
        print("=" * 78)
        print("THE TOP PLATE's faces near the shaft %s, (%.2f, %.2f)"
              % (tag, x, y))
        print("=" * 78)
        plate = comp["fixed_top_plate"]
        for face in plate.Faces():
            fb = face.BoundingBox()
            c = face.Center()
            d = math.hypot(c.x - x, c.y - y)
            if d > 45.0:
                continue
            kind = face.geomType()
            extra = ""
            if kind == "CYLINDER":
                # the radius: the distance from the face's axis to a
                # vertex, measured in the plane
                pts = [v for v in face.Vertices()]
                if pts:
                    cx = sum(p.X for p in pts) / len(pts)
                    cy = sum(p.Y for p in pts) / len(pts)
                    rr = [math.hypot(p.X - cx, p.Y - cy) for p in pts]
                    extra = " r %.3f, the axis (%.2f, %.2f) at %.2f from " \
                            "the shaft" % (sum(rr) / len(rr), cx, cy,
                                           math.hypot(cx - x, cy - y))
            print("   %-10s the area %9.2f  z %7.2f..%7.2f  the centre "
                  "(x %7.2f, y %7.2f) %.2f from the shaft%s"
                  % (kind, face.Area(), fb.zmin, fb.zmax, c.x, c.y, d, extra))
        print()

        # the free bands
        window = cq.Solid.makeCylinder(R_WINDOW, 60.0,
                                       cq.Vector(x, y, -40.0))
        space = window
        failures = []
        for name, part in comp.items():
            try:
                shared = window.intersect(part)
                shared = shared.clean()
            except Exception as exc:
                failures.append((name, "the intersect failed: %s" % exc))
                continue
            if shared.Volume() < 0.02:
                continue
            try:
                space = space.cut(shared)
            except Exception as exc:
                failures.append((name, "the cut failed: %s" % exc))
        try:
            space = space.clean()
        except Exception:
            pass

        print("   the free radial bands about the axis (r %.0f window):"
              % R_WINDOW)
        for z in range(-38, 12):
            b, err = bands(space, x, y, float(z))
            if err:
                print("      z=%+4d   (the measurement failed: %s)" % (z, err))
                continue
            if not b:
                print("      z=%+4d   (solid all the way out)" % z)
            else:
                print("      z=%+4d   %s"
                      % (z, ", ".join("r %.2f..%.2f" % t for t in b)))
        if failures:
            print("   THE BOOLEAN FAILURES:")
            for name, why in failures:
                print("      %-44s %s" % (name, why))
        print()
        report[tag] = {"the_failures": failures}

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
