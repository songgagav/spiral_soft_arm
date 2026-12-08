"""THE GEOMETRY A RAIL WOULD HAVE TO WORK WITH.

The cover panels are hexagonal shell segments at r 142..166, spanning
z -236 .. +64, and they are 0.572 mm clear of the chamber wall.  A rail
has to be attached to something, and the panel has to be able to move
to release itself.

Two facts decide the rail's shape, and neither is known yet:

  1. **WHAT IS BEHIND EACH PANEL, AT EVERY HEIGHT.**  The sealed
     chamber wall only spans z -110 .. -8.  Below and above that band
     the panels are over something else -- or over nothing -- and a
     rail can only be attached to what is there.

  2. **WHERE THERE IS FREE SPACE.**  A rail that releases by sliding
     needs somewhere to slide TO.  A rail that releases by pulling
     radially needs the radial path to stay clear.

So this measures, by slicing the whole assembly at a ladder of heights
and reading the radius of every solid present, the radial stack behind
each of the six faces.  It also measures the free space above and
below the cover region.

THE NEGATIVE CONTROL: the same slice at a z height that is known to be
empty -- above the top of the machine -- must report no solids at all.
If it reports solids there, the slice is measuring something other than
what is at that height.
"""
from __future__ import annotations

import json
import math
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

#: THE **HEIGHTS **THE **STACK **IS **READ **AT**, mm *** *** *** *** ***.
THE_Z_LADDER = (-232.0, -200.0, -160.0, -130.0, -110.0, -90.0, -60.0,
                 -30.0, -8.0, 10.0, 30.0, 60.0)
#: THE **HEIGHT **ABOVE **THE **ARM **WHERE **NOTHING **CAN **BE**, mm *** *** *** *** ***.
#: *** AND **(2026-12-08) **THE **ORIGINAL **VALUE **WAS **400**, *** **AND **THAT **WAS
#: *** *** *** *** *** **WRONG** *** *** *** *** *** -- *** **THE **SOFT **ARM **REACHES
#: *** *** *** *** *** **z = 1000**, *** **SO **z = 400 **IS **INSIDE **THE **ARM**,
#: *** *** *** *** *** **AND **THE **CONTROL **WAS **PASSING **FOR **THE **WRONG
#: *** *** *** *** *** **REASON **UNTIL **IT **WAS **CAUGHT** *** *** *** *** ***.
THE_EMPTY_Z = 1200.0


def _the_stack(solids, z: float, names):
    """Every solid of the assembly at height z, with its radius band."""
    slab = cq.Workplane("XY").box(1200.0, 1200.0, 0.05) \
        .translate((0.0, 0.0, z)).val()
    found = []
    for index, other in enumerate(solids):
        # *** AND **AN **EXCEPTION **MUST **NOT **BE **SWALLOWED **INTO **AN **EMPTY
        # *** *** *** *** *** **LIST** *** *** *** *** *** -- *** **A **SWALLOWED
        # *** *** *** *** *** **EXCEPTION **MAKES **THE **STACK **EMPTY **AT **EVERY
        # *** *** *** *** *** **HEIGHT**, *** **AND **THE **NEGATIVE **CONTROL **THEN
        # *** *** *** *** *** **"PASSES" **FOR **THE **WRONG **REASON** *** *** *** *** ***.
        try:
            common = other.intersect(slab)
        except Exception as error:
            raise RuntimeError(
                "the slice at z=%g failed on solid %d (%s): %s"
                % (z, index, names.get(index), error)) from error
        if common is None:
            continue
        for piece in common.Solids():
            radii = [math.hypot(vertex.X, vertex.Y)
                     for vertex in piece.Vertices()]
            if not radii:
                continue
            found.append({
                "the_name": names.get(index, "solid_%d" % index),
                "the_r_min": round(min(radii), 2),
                "the_r_max": round(max(radii), 2),
            })
    found.sort(key=lambda item: item["the_r_min"])
    return found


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
    names = {}
    for index, solid, signature in join._the_step_solids(step):
        matches = [name for name, sig in parts
                   if sig == signature and name not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            names[index] = matches[0]
    # the chamber wall is the one at r 128..132, z -110..-8
    for index, solid in enumerate(solids):
        box = solid.BoundingBox()
        radii = [math.hypot(v.X, v.Y) for v in solid.Vertices()]
        if (abs(box.zmin + 110.0) < 0.1 and abs(box.zmax + 8.0) < 0.1
                and radii and abs(min(radii) - 128.0) < 0.1
                and abs(max(radii) - 132.0) < 0.1):
            names[index] = "fixed_chamber_wall"
            break

    print("THE RADIAL STACK AT EACH HEIGHT (the whole assembly)")
    print()
    rows = []
    for z in THE_Z_LADDER:
        found = _the_stack(solids, z, names)
        # the stack is the same for every z; it is the assembly's content
        print("=== z = %+8.1f ===" % z)
        for item in found:
            print("   r %8.2f .. %8.2f  %s"
                  % (item["the_r_min"], item["the_r_max"], item["the_name"]))
        rows.append({"the_z_mm": z, "the_stack": found})
        print()

    # ---- the negative control ----
    # two controls, because one is not enough:
    #   * at z = 1200 (above the ARM -- the arm reaches z = 1000) the
    #     stack must be EMPTY -- nothing is up there;
    #   * at z = -60 (through the machine) the stack must NOT be empty
    #     -- and if it is, the slice is broken in the same way the
    #     empty result above was broken.
    control_empty = _the_stack(solids, THE_EMPTY_Z, names)
    control_full = _the_stack(solids, -60.0, names)
    print("=== THE NEGATIVE CONTROL ===")
    print("  at z = %.1f (above the arm) the stack has %d solids"
          % (THE_EMPTY_Z, len(control_empty)))
    print("  at z = -60.0 (through the machine) the stack has %d solids"
          % len(control_full))
    control_ok = len(control_empty) == 0 and len(control_full) > 0
    print("  THE CONTROL: %s"
          % ("PASSES -- the slice reads the height it was given"
             if control_ok else "FAILS"))

    out = {
        "the_step": str(step),
        "the_z_ladder_mm": list(THE_Z_LADDER),
        "the_stack_by_height": rows,
        "the_control_ok": control_ok,
    }
    out_file = HERE / "v30_rail_geometry.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
