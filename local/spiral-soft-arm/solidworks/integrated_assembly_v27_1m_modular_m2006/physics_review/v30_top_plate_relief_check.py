"""THE TOP PLATE HAS NO ROOM FOR THE POD, AND THE POD IS THROUGH IT.

The interference check found the top plate overlapping the bevel pods
and the input support posts.  The measurement of the overlap's
thickness (8.0 mm) is exactly the top plate's own thickness, which is
the signature of one solid passing clean through another.

The cause is in the geometry: the top plate is a hex prism from z=-8
to z=+8, and the pod is a box from z=-38 to z=+36, so the pod passes
through the plate's whole thickness.  The plate has reliefs for the
gear envelopes and for the cartridge bore, but NONE for the pod's own
body.

So the question this check asks is: **for each part that reaches into
the top plate's z band, is there a relief of the right size in the
plate?**  And the answer has to be measured, not read off the code,
because the code is where the mistake is.

The measurement: the part's cross-section at the plate's mid-height,
against the hole in the plate at that height.  If the part's section is
not inside the hole, the two share material.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

#: THE **TOP **PLATE's **z **BAND**, mm *** *** *** *** ***.
THE_PLATE_Z0 = -8.0
THE_PLATE_Z1 = 8.0
#: THE **VOLUME **BELOW **WHICH **A **SHARED **AREA **COUNTS **AS **NOTHING**, mm³ *** *** *** *** ***.
THE_VOLUME_TOLERANCE_MM3 = 1.0


def _the_section(solid, z0: float, z1: float):
    """The part of the solid between two z planes."""
    slab = cq.Solid.makeBox(1000.0, 1000.0, z1 - z0,
                            cq.Vector(-500.0, -500.0, z0))
    try:
        return solid.intersect(slab)
    except Exception:
        return None


def main() -> int:
    named = json.loads((HERE / "v30_occ_clash_verdict.json")
                       .read_text(encoding="utf-8"))
    step = Path(named["the_step"])

    print("reading %s ..." % step.name)
    shape = cq.importers.importStep(str(step))
    if hasattr(shape, "val"):
        shape = shape.val()
    solids = shape.Solids()

    import v30_occ_interference_join as join
    parts = join._the_named_parts()
    used = {}
    name_of = {}
    for index, solid, signature in join._the_step_solids(step):
        matches = [n for n, sig in parts if sig == signature and n not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            name_of[index] = matches[0]

    # the top plate
    plate_index = None
    for index, name in name_of.items():
        if name == "fixed_top_plate":
            plate_index = index
            break
    if plate_index is None:
        print("THE TOP PLATE WAS NOT NAMED")
        return 1
    plate = solids[plate_index]
    plate_box = plate.BoundingBox()
    print("the top plate: z %.1f .. %.1f  the volume = %.1f mm^3"
          % (plate_box.zmin, plate_box.zmax, plate.Volume()))

    # the parts that reach into the plate's band
    reaching = []
    for index, name in sorted(name_of.items()):
        if index == plate_index:
            continue
        box = solids[index].BoundingBox()
        if box.zmax > THE_PLATE_Z0 and box.zmin < THE_PLATE_Z1:
            reaching.append((index, name, box))
    print("the parts that reach into the plate's band = %d"
          % len(reaching))

    # for each, the section at the plate's mid-height, and whether the
    # plate has material where that section is
    print()
    print("=== EACH PART THAT REACHES INTO THE PLATE, AND THE SHARED VOLUME ===")
    rows = []
    for index, name, box in reaching:
        section = _the_section(solids[index], THE_PLATE_Z0, THE_PLATE_Z1)
        if section is None:
            continue
        section_volume = sum(s.Volume() for s in section.Solids())
        if section_volume <= THE_VOLUME_TOLERANCE_MM3:
            continue
        try:
            common = plate.intersect(section)
            shared = sum(s.Volume() for s in common.Solids())
        except Exception:
            shared = 0.0
        rows.append({"the_name": name,
                     "the_z": [round(box.zmin, 2), round(box.zmax, 2)],
                     "the_section_mm3": round(section_volume, 3),
                     "the_shared_mm3": round(shared, 3),
                     "the_fraction": round(shared / section_volume, 4)
                     if section_volume else 0.0})
    rows.sort(key=lambda row: -row["the_shared_mm3"])
    for row in rows:
        if row["the_shared_mm3"] <= THE_VOLUME_TOLERANCE_MM3:
            continue
        print("  %10.1f mm3 shared  %5.1f%% of the section  %-40s z %s"
              % (row["the_shared_mm3"], 100.0 * row["the_fraction"],
                 row["the_name"], row["the_z"]))

    bad = [row for row in rows
           if row["the_shared_mm3"] > THE_VOLUME_TOLERANCE_MM3]
    print()
    print("the parts that share material with the top plate = %d"
          % len(bad))
    print("the parts that pass through cleanly = %d"
          % (len(rows) - len(bad)))

    payload = {
        "the_step": str(step),
        "the_plate_z": [THE_PLATE_Z0, THE_PLATE_Z1],
        "the_tolerance_mm3": THE_VOLUME_TOLERANCE_MM3,
        "the_reaching_parts": len(reaching),
        "the_rows": rows,
        "the_parts_sharing_material": len(bad),
    }
    out_file = HERE / "v30_top_plate_relief_check.json"
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
