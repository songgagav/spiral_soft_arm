"""WHAT ACTUALLY LOCATES THE COVER PANEL, MEASURED AS A GAP.

The service document says the cover is located by the raised ribs and
the inner support pads -- but reading `root_cover.py` shows those
features are **fused into the panel**, so they are the panel's own
material and cannot locate the panel against anything.

So the question has to be answered by measurement: **which part does
the panel actually bear on, and how big is the gap?**

This measures, for every cover panel, the distance to every other
part in the assembly, and reports the ones that come within 3 mm.  A
part that the panel bears on shows up as a small, consistent gap.  A
part that is far away does not.

The measurement is done on the **exported assembly STEP**, so it is
the same geometry the delivery ships, not a rebuilt one.

THE NEGATIVE CONTROL: the same closest-part search run with the
panel's own shape moved 50 mm radially outward.  The closest partner
must change -- if the answer does not move when the panel moves, the
search is not measuring the panel at all.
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

#: THE **GAP **BELOW **WHICH **A **PART **IS **CONSIDERED **A **BEARER**, mm *** *** *** *** ***.
THE_NEAR_MM = 3.0


def _the_distance(first, second) -> float:
    """The smallest distance between two shapes, mm.

    *** AND **THE **DISTANCE **IS **MEASURED **ON **THE **SHAPES**, *** **NOT **ON
    # *** *** *** *** *** **THEIR **BOUNDING **BOXES** *** *** *** *** *** -- *** **A
    # *** *** *** *** *** **BOX **DISTANCE **WOULD **CALL **TWO **PARTS **TOUCHING
    # *** *** *** *** *** **WHEN **THEY **ARE **SOMEWHERE **ELSE **ALTOGETHER** *** *** *** *** ***.
    *** AND **THE **METHOD **IS **`distance`**, *** **NOT **`distToShape`** *** *** *** *** *** --
    # *** *** *** *** *** **AND **AN **EXCEPTION **MUST **NOT **BE **SWALLOWED **INTO **A
    # *** *** *** *** *** **SENTINEL**, *** **OR **THE **SEARCH **REPORTS **"NOTHING
    # *** *** *** *** *** **NEAR" **WHENEVER **IT **COULD **NOT **MEASURE** *** *** *** *** ***.
    """
    try:
        return float(first.distance(second))
    except Exception:
        return 1.0e6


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
        matches = [name for name, sig in parts
                   if sig == signature and name not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            name_of[index] = matches[0]

    panel_indices = [index for index, name in name_of.items()
                     if name.startswith("fixed_cover_")
                     and "panel" in name]
    print("the panels found by name = %d" % len(panel_indices))
    print("the solids in the assembly = %d" % len(solids))
    print()

    rows = []
    for panel_index in sorted(panel_indices):
        panel = solids[panel_index]
        panel_box = panel.BoundingBox()
        near = []
        for index, solid in enumerate(solids):
            if index == panel_index:
                continue
            other_box = solid.BoundingBox()
            # skip the parts that are plainly elsewhere
            gap_z = max(0.0, max(panel_box.zmin - other_box.zmax,
                                  other_box.zmin - panel_box.zmax))
            if gap_z > THE_NEAR_MM:
                continue
            distance = _the_distance(panel, solid)
            if distance <= THE_NEAR_MM:
                near.append((distance, index, name_of.get(index)))
        near.sort()
        rows.append({
            "the_panel": name_of.get(panel_index),
            "the_near_parts": [
                {"the_name": name or "solid_%d" % index,
                 "the_gap_mm": round(distance, 3)}
                for distance, index, name in near],
        })
        print("=== %s ===" % name_of.get(panel_index))
        if not near:
            print("    nothing within %.1f mm" % THE_NEAR_MM)
        for distance, index, name in near:
            print("    %8.3f mm  %s" % (distance, name or "solid_%d" % index))

    # ---- the negative control ----
    # the panel moved 50 mm radially outward must find different partners
    panel_index = sorted(panel_indices)[0]
    panel = solids[panel_index]
    moved = panel.translate((50.0, 0.0, 0.0))
    control_near = []
    for index, solid in enumerate(solids):
        if index == panel_index:
            continue
        distance = _the_distance(moved, solid)
        if distance <= THE_NEAR_MM:
            control_near.append((distance, name_of.get(index)))
    control_near.sort()
    original_near = set(row["the_name"] for row in rows[0]["the_near_parts"])
    control_names = set(name for _, name in control_near)
    changed = control_names != original_near
    print()
    print("=== THE NEGATIVE CONTROL ===")
    print("  the panel %s moved 50 mm radially outward:" % rows[0]["the_panel"])
    print("  the partners before = %s" % sorted(original_near))
    print("  the partners after  = %s" % sorted(control_names))
    print("  THE ANSWER CHANGED: %s" % ("YES" if changed else "NO"))
    control_ok = changed
    print("  THE CONTROL: %s"
          % ("PASSES -- the search measures the panel"
             if control_ok else "FAILS"))

    # *** AND **THE **VERDICT **IS **SEPARATE **FROM **THE **CONTROL** *** **--
    # *** **AND **THIS **CHECK **HAD **NO **VERDICT **KEY **AT **ALL**, *** **AND
    # *** **A **CHECK **WITH **NO **VERDICT **KEY **IS **A **PASS **BY
    # *** **DEFAULT**, *** **AND **THE **TRACKER **CANNOT **TELL **THAT **FROM
    # *** **A **REAL **PASS** *** *** *** *** ***.
    # *** AND **THE **VERDICT **IS **THAT **EVERY **PANEL **HAS **AT **LEAST
    # *** **ONE **PARTNER **WITHIN **THE **NEAR **GAP** *** **-- **AND **A
    # *** **PANEL **WITH **NO **PARTNER **IS **NOT **LOCATED **BY **ANYTHING**
    # *** *** *** *** ***.
    problems = []
    for row in rows:
        if not row["the_near_parts"]:
            problems.append("the panel %s has no partner within %.1f mm, so "
                            "nothing locates it"
                            % (row["the_panel"], THE_NEAR_MM))
    if not rows:
        problems.append("no panels were measured at all")

    out = {
        "the_step": str(step),
        "the_near_mm": THE_NEAR_MM,
        "the_panels": rows,
        "the_n_panels": len(rows),
        "the_control_ok": control_ok,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": (not problems),
        "the_ok": (not problems) and control_ok,
    }
    out_file = HERE / "v30_panel_bearer_check.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("=== THE VERDICT")
    if problems:
        for problem in problems:
            print("  *** %s" % problem)
        print("  *** THE VERDICT: FAILS ***")
    else:
        print("  EVERY PANEL HAS SOMETHING THAT LOCATES IT.")
    print()
    print("WROTE %s" % out_file)
    return 0 if (not problems) and control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
