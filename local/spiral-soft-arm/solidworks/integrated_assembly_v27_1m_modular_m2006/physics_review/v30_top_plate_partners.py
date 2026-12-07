"""THE TOP PLATE's OVERLAPPING PARTNERS, WITH THEIR z EXTENTS.

The relief check named three partners that share material with the top
plate.  The clash verdict also listed pairs the relief check did not
reach, because their bodies sit below the plate's band and so have no
section inside it.

This one prints, for every partner of the top plate: the name, the z
extent, and the overlap volume measured against the plate directly.
That is the list a reviewer needs, and it settles which of the two
readings is right.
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


def main() -> int:
    named = json.loads((HERE / "v30_occ_clash_verdict.json")
                       .read_text(encoding="utf-8"))
    step = Path(named["the_step"])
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

    raw = json.loads((HERE / "v30_occ_interference_check.json")
                     .read_text(encoding="utf-8"))

    plate_index = None
    for index, name in name_of.items():
        if name == "fixed_top_plate":
            plate_index = index
            break
    plate = solids[plate_index]
    box = plate.BoundingBox()
    print("the top plate: the index %d  z %.1f .. %.1f  the volume = %.1f mm^3"
          % (plate_index, box.zmin, box.zmax, plate.Volume()))
    print()

    print("=== THE TOP PLATE AGAINST EVERY SOLID IT OVERLAPS ===")
    print("  %10s  %-16s  %-38s" % ("the volume", "the z extent", "the part"))
    rows = []
    for index, solid in enumerate(solids):
        if index == plate_index:
            continue
        try:
            common = plate.intersect(solid)
            volume = sum(s.Volume() for s in common.Solids())
        except Exception:
            continue
        if volume <= 0.5:
            continue
        part_box = solid.BoundingBox()
        rows.append((volume, index, part_box, name_of.get(index)))
    rows.sort(key=lambda row: -row[0])
    for volume, index, part_box, name in rows:
        print("  %10.1f  z %6.1f..%6.1f  %s"
              % (volume, part_box.zmin, part_box.zmax,
                 name if name else "solid_%d" % index))

    print()
    print("the top plate's overlapping partners = %d" % len(rows))
    print("the total shared volume = %.1f mm^3"
          % sum(row[0] for row in rows))

    out = {
        "the_step": str(step),
        "the_plate_index": plate_index,
        "the_plate_z": [round(box.zmin, 2), round(box.zmax, 2)],
        "the_partners": [
            {"the_index": index,
             "the_name": name if name else "solid_%d" % index,
             "the_z": [round(part_box.zmin, 2), round(part_box.zmax, 2)],
             "the_shared_mm3": round(volume, 3)}
            for volume, index, part_box, name in rows],
    }
    out_file = HERE / "v30_top_plate_partners.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
