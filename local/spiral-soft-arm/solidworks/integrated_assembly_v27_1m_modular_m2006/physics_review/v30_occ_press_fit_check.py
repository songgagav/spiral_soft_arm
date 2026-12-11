"""ARE THE OVERLAPS PRESS FITS OR ERRORS?  THE MEASUREMENT ANSWERS IT.

The interference check found 60 overlapping pairs.  An overlap is not
automatically a fault: a press fit is an overlap by design.

So each overlapping pair is measured for the thing that tells the two
apart: **the overlap's THICKNESS.**  A press fit overlaps by the amount
of interference, which is small -- it is what makes it a fit.  Two parts
that were never meant to touch overlap by whatever the modelling
mistake was, and that is usually large.

The measurement is on the intersection solid itself: its bounding box,
and its thinnest dimension.

*** AND **A **PAIR **IS **REPORTED **AS **A **PRESS **FIT **ONLY **IF **THE **INTERSECTION
# *** *** *** *** *** *** **IS **THIN** *** *** *** *** ***.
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
#: *** AND **THE **STEP **IS **THE **ONE **OF **THE **MACHINE **THAT
#: *** **SHIPS**, *** **AND **IT **IS **NAMED **AFTER **THE **CONTRACT's
#: *** **OWN **SUFFIX** *** **-- **AND **THE **OLD **`SpiRobs_1000mm模块化总装.step`**
#: *** **IS **A **DIFFERENT **MACHINE**, *** **EXPORTED **ON **12-08**, *** **AND
#: *** **ITS **TWELVE **COVER **PANELS **ARE **NOT **THE **v30's** *** *** *** *** ***.
from v30_step_matching import the_live_step  # noqa: E402

#: THE **OVERLAP's **THICKNESS **ABOVE **WHICH **IT **IS **NOT **A **PRESS **FIT**, mm *** *** *** *** ***.
THE_PRESS_FIT_MAX_MM = 1.5


def _the_intersection(first, second):
    common = first.intersect(second)
    if common is None:
        return None
    if hasattr(common, "val"):
        common = common.val()
    solids = common.Solids()
    if not solids:
        return None
    return solids[0] if len(solids) == 1 else cq.Compound.makeCompound(solids)


def main() -> int:
    named_report = json.loads((HERE / "v30_occ_interference_named.json")
                              .read_text(encoding="utf-8"))
    step = Path(named_report["the_step"])
    if not step.exists():
        step = the_live_step().resolve()

    print("reading %s ..." % step.name)
    shape = cq.importers.importStep(str(step))
    if hasattr(shape, "val"):
        shape = shape.val()
    solids = shape.Solids()
    print("  the solid count = %d" % len(solids))

    # ---- the index -> name map, from the join that has already run ----
    import v30_occ_interference_join as join
    solids_list = join._the_step_solids(step)
    named = join._the_named_parts()
    used = {}
    name_of = {}
    for index, solid, signature in solids_list:
        matches = [n for n, sig in named
                   if sig == signature and n not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            name_of[index] = matches[0]
    print("  the named solids = %d of %d" % (len(name_of), len(solids)))

    # ---- the measurement, on every overlapping pair ----
    # the RAW report carries the solid indices; the named one carries the
    # names, and the names are put on by the index below.
    raw = json.loads((HERE / "v30_occ_interference_check.json")
                     .read_text(encoding="utf-8"))
    out = []
    for pair in raw["the_pairs"]:
        first_index = int(pair["the_first"].replace("solid_", ""))
        second_index = int(pair["the_second"].replace("solid_", ""))
        common = _the_intersection(solids[first_index], solids[second_index])
        if common is None:
            continue
        box = common.BoundingBox()
        sizes = (box.xlen, box.ylen, box.zlen)
        thin = min(sizes)
        out.append({
            "the_first": name_of.get(first_index, "solid_%d" % first_index),
            "the_second": name_of.get(second_index, "solid_%d" % second_index),
            "the_volume_mm3": pair["the_volume_mm3"],
            "the_thin_mm": round(thin, 3),
            "the_longest_mm": round(max(sizes), 3),
            "the_is_a_press_fit": thin <= THE_PRESS_FIT_MAX_MM,
        })

    out.sort(key=lambda item: -item["the_volume_mm3"])
    print()
    print("=== THE OVERLAP's THICKNESS, LARGEST FIRST ===")
    print("  %10s  %10s  %-6s  %s"
          % ("the volume", "the thin", "the fit", "the pair"))
    for item in out:
        print("  %10.1f  %10.3f  %-6s  %s <-> %s"
              % (item["the_volume_mm3"], item["the_thin_mm"],
                 "FIT" if item["the_is_a_press_fit"] else "NO",
                 item["the_first"], item["the_second"]))

    fits = sum(1 for item in out if item["the_is_a_press_fit"])
    print()
    print("the press fits = %d of %d" % (fits, len(out)))
    print("the overlaps that are NOT a press fit = %d" % (len(out) - fits))
    print("THE PRESS FIT LIMIT = %.2f mm" % THE_PRESS_FIT_MAX_MM)

    payload = {
        "the_step": str(step),
        "the_press_fit_max_mm": THE_PRESS_FIT_MAX_MM,
        "the_pairs": out,
        "the_press_fits": fits,
        "the_not_press_fits": len(out) - fits,
    }
    out_file = HERE / "v30_occ_press_fit_check.json"
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
