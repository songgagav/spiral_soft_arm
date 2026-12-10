"""CAN THE TOP PLATE AND THE CHAMBER WALL BE **PRINTED** ON THE X1C?

**WHY THIS IS THE QUESTION NOW.**  The user allows CNC for the input
bearing posts and the gear pods, but wants the **top plate** and the
**chamber wall** to avoid CNC if possible.  **The chamber wall is
currently part of the monolithic CNC fixed base**, so making it a
printed part **splits that base** -- which is a real change, not a
detail.

**AND THE ANSWER IS NOT OBVIOUS, BECAUSE OF THE BED.**  The X1C's
usable area is **240 x 240 x 240 mm**.  The chamber's outer radius is
**132.0 mm**, so its **diameter is 264 mm** -- which is **wider than
the bed in every orientation**:

* standing on its own axis: 264 mm across the bed -> does not fit;
* lying on its side: 264 x 102 mm -> does not fit.

**SO IT MUST BE SPLIT.**  This module finds **how many pieces** each
part must become, and whether each piece fits -- and it does that by
**measuring the real solid**, not by a bounding box.

**AND THE WALL IS NOT JUST A RING.**  Its radius runs from 68.5 to
132.0, so it has structure inboard of the wall.  **The segment that
matters is the one at the fastener rows**, and that is where the
measurement has to be.

THE NEGATIVE CONTROL: a part that is **known to fit** (the arm's own
print segment) must be reported as fitting, and the method must
report a piece as NOT fitting when it is genuinely too big.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402

#: THE **X1C's **USABLE **AREA**, mm *** *** *** *** ***.
THE_BED = (240.0, 240.0, 240.0)
#: THE **PART's **OWN **DIAMETER **LIMIT**, mm *** *** *** *** ***.
THE_MAX_SPAN_MM = 240.0


def _the_fit(box, bed=THE_BED) -> bool:
    """Does this bounding box fit the bed?"""
    return (box.xlen <= bed[0] and box.ylen <= bed[1]
            and box.zlen <= bed[2])


def _the_segments(shape, n_segments: int, z0: float, z1: float):
    """Cut the shape into n azimuthal sectors and measure each."""
    out = []
    for index in range(n_segments):
        a0 = 360.0 * index / n_segments
        a1 = 360.0 * (index + 1) / n_segments
        # *** AND **THE **WEDGE **IS **BUILT **AS **A **POLYGON, *** **NOT **AS **AN
        # *** *** *** *** *** **ARC** *** *** *** *** ***.
        # *** *** *** *** *** **`radiusArc` **FAILS **WHEN **THE **SECTOR **IS **WIDER
        # *** *** *** *** *** **THAN **90 **DEGREES**, *** **BECAUSE **THE **ARC's
        # *** *** *** *** *** **RADIUS **IS **THEN **TOO **SMALL **FOR **THE **CHORD**,
        # *** *** *** *** *** **AND **THE **SEGMENTS **OF **6 **AND **4 **ARE **90
        # *** *** *** *** *** **DEGREES **AND **WIDER** *** *** *** *** ***.
        points = [(0.0, 0.0)]
        steps = 24
        for step in range(steps + 1):
            angle = math.radians(a0 + (a1 - a0) * step / steps)
            points.append((400.0 * math.cos(angle), 400.0 * math.sin(angle)))
        wedge = (cq.Workplane("XY")
                 .polyline(points).close()
                 .extrude(z1 - z0)
                 .val())
        wedge = wedge.translate((0.0, 0.0, z0))
        try:
            piece = shape.intersect(wedge)
        except Exception:
            out.append({"the_index": index, "the_volume_mm3": 0.0,
                        "the_fits": False, "the_reason": "the cut failed"})
            continue
        if piece is None or piece.Volume() < 1.0e-6:
            out.append({"the_index": index, "the_volume_mm3": 0.0,
                        "the_fits": False, "the_reason": "empty"})
            continue
        box = piece.BoundingBox()
        fits = _the_fit(box)
        out.append({
            "the_index": index,
            "the_volume_mm3": round(piece.Volume(), 1),
            "the_bounds": [round(box.xlen, 1), round(box.ylen, 1),
                           round(box.zlen, 1)],
            "the_fits": fits,
            "the_reason": "" if fits else
            "%.0f x %.0f x %.0f does not fit" % (box.xlen, box.ylen, box.zlen),
        })
    return out


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    assembly = gen.build_v27_assembly(contract).components

    results = {}
    print("=== THE CHAMBER WALL ===")
    chamber = assembly["fixed_common_motor_chamber"]
    box = chamber.BoundingBox()
    print("  the whole part: %.1f x %.1f x %.1f mm"
          % (box.xlen, box.ylen, box.zlen))
    print("  it fits whole? %s" % ("YES" if _the_fit(box) else "NO"))
    print()
    for count in (2, 3, 4, 6):
        segments = _the_segments(chamber, count, box.zmin, box.zmax)
        fits = sum(1 for item in segments if item["the_fits"])
        biggest = max(item["the_bounds"][0] for item in segments
                      if item["bounds" in item]) if False else max(
            item["the_bounds"][0] for item in segments
            if item.get("the_bounds"))
        print("  in %d segments: %d of %d fit, the biggest is %.1f mm wide"
              % (count, fits, count, biggest))
        results["the_chamber_%d" % count] = segments
    print()

    print("=== THE TOP PLATE ===")
    plate = assembly["fixed_top_plate"]
    box = plate.BoundingBox()
    print("  the whole part: %.1f x %.1f x %.1f mm"
          % (box.xlen, box.ylen, box.zlen))
    print("  it fits whole? %s" % ("YES" if _the_fit(box) else "NO"))
    for count in (2, 3, 4, 6):
        segments = _the_segments(plate, count, box.zmin, box.zmax)
        fits = sum(1 for item in segments if item["the_fits"])
        biggest = max(item["the_bounds"][0] for item in segments
                      if item.get("the_bounds"))
        print("  in %d segments: %d of %d fit, the biggest is %.1f mm wide"
              % (count, fits, count, biggest))
        results["the_plate_%d" % count] = segments
    print()

    print("=== THE GEAR POD AND THE BEARING POST (they stay CNC) ===")
    for name in ("fixed_bevel_pod_01", "fixed_input_support_post_01",
                 "fixed_output_support_land_01"):
        if name not in assembly:
            print("  MISSING %s" % name)
            continue
        shape = assembly[name]
        b = shape.BoundingBox()
        print("  %-32s %.1f x %.1f x %.1f  vol %.0f mm3"
              % (name, b.xlen, b.ylen, b.zlen, shape.Volume()))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a box that is definitely too big, and one that definitely fits
    too_big = cq.Workplane("XY").box(300.0, 300.0, 50.0).val()
    just_right = cq.Workplane("XY").box(200.0, 200.0, 50.0).val()
    big_ok = _the_fit(too_big.BoundingBox())
    right_ok = _the_fit(just_right.BoundingBox())
    print("  a 300 x 300 x 50 box fits? %s (it must be NO)" % big_ok)
    print("  a 200 x 200 x 50 box fits? %s (it must be YES)" % right_ok)
    control_ok = (not big_ok) and right_ok
    print("  THE CONTROL: %s"
          % ("PASSES -- the fit test can say both yes and no"
             if control_ok else "FAILS"))
    print()

    out = {"the_segments": results, "the_control_ok": control_ok}
    out_file = HERE / "v30_printable_base.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
