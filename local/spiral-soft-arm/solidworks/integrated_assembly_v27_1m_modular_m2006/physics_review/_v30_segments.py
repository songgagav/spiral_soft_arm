"""THE PRINT SEGMENTATION, FOR THE **NEW** DESIGN POINT (2026-12-05).

*** *** (2026-12-05) *** THE OLD SEGMENTATION WAS COMPUTED AGAINST THE
*** *** **V29's** LAYOUT (*** 42 units / 1000 mm / the tip 5 / the base
*** *** 120 ***), *** AND THE NEW POINT IS **33 UNITS / 708.9 mm / THE TIP
*** *** 8.2 / THE BASE 85.2**, *** SO THE OLD NUMBERS SAY NOTHING ABOUT
*** *** IT. *** *** AND THE SEGMENTATION IS **A REAL CONSTRAINT**: *** THE
*** *** ARM MUST BE PRINTABLE ON A **250 x 210 mm** BED.

*** *** AND THE RULE IS THE ONE `v29_print_segments.py` USES, *** AND IT
*** *** IS THE RIGHT ONE: *** WALK THE UNITS FROM THE TIP, *** AND CLOSE A
*** *** SEGMENT AS SOON AS ADDING THE NEXT UNIT WOULD MAKE IT LONGER THAN
*** *** THE BED's LONGER SIDE OR WIDER THAN ITS SHORTER SIDE. *** *** AND
*** *** THE CUTS ARE AT **UNIT BOUNDARIES**: *** A UNIT IS NEVER SPLIT,
*** *** BECAUSE THE JOINT MUST NOT LAND ON A CONE, *** AND THE CONE IS
*** *** WHERE THE SECTION's BENDING MOMENT PEAKS.

*** *** AND THIS MODULE **MEASURES** RATHER THAN ASSUMES: *** THE SEGMENTS
*** *** ARE BUILT FROM THE **V30's OWN** LAYOUT, *** AND EVERY SEGMENT's
*** *** LENGTH AND DIAMETER ARE **RE-MEASURED** FROM THE LAYOUT's OWN
*** *** RADII, *** NOT COPIED FROM A TABLE.
"""

import sys
import json
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace")
_KEEP = sys.stdout

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_layout as vl  # noqa: E402

#: THE BED: 250 x 210 mm (Prusa MK4, Bambu A1).
BED_X = 250.0
BED_Y = 210.0

#: THE MARGIN AROUND THE PART, mm.
BED_MARGIN_MM = 5.0


def the_span(lay, first, last):
    """THE SEGMENT's EXTENT: ITS FIRST UNIT's START TO ITS LAST's END."""
    u0 = lay.unit(first)
    u1 = lay.unit(last)
    x0 = u0.x_start
    x1 = u1.x_end
    radius = max(u.r_out_max for u in lay.units[first:last + 1])
    return x0, x1, radius


def the_segments(lay, bed=(BED_X, BED_Y)):
    """THE SEGMENTS, CUT AT UNIT BOUNDARIES."""
    bed_x = bed[0] - 2 * BED_MARGIN_MM
    bed_y = bed[1] - 2 * BED_MARGIN_MM
    segs = []
    first = 0
    while first < lay.unit_count:
        last = first
        while last + 1 < lay.unit_count:
            x0, x1, r = the_span(lay, first, last + 1)
            if (x1 - x0) > bed_x or (2.0 * r) > bed_y:
                break
            last += 1
        x0, x1, r = the_span(lay, first, last)
        segs.append({"the_first": first, "the_last": last,
                     "the_x0": x0, "the_x1": x1,
                     "the_len": x1 - x0, "the_dia": 2.0 * r,
                     "the_n": last - first + 1})
        first = last + 1
    return segs, bed_x, bed_y


def main():
    print("=" * 78)
    print()
    print("THE PRINT SEGMENTATION, FOR THE **NEW** DESIGN POINT")
    print()
    print("=" * 78)
    print()
    lay = vl.the_layout()
    print("  the layout: %d units, %.1f mm, the tip %.1f, the base %.1f"
          % (lay.unit_count, lay.length_mm, lay.tip_dia_mm,
             lay.base_dia_mm))
    print()
    segs, bed_x, bed_y = the_segments(lay)
    print("  %-6s %-6s %-11s %-11s %-6s"
          % ("the first", "the last", "the length", "the diameter", "the n"))
    for s in segs:
        print("  %-6d %-6d %-11.2f %-11.2f %-6d"
              % (s["the_first"], s["the_last"], s["the_len"], s["the_dia"],
                 s["the_n"]))
    print()
    print("  the bed: %.0f x %.0f, with a %.0f mm margin -> %.0f x %.0f"
          % (BED_X, BED_Y, BED_MARGIN_MM, bed_x, bed_y))
    print()
    longest = max(s["the_len"] for s in segs)
    widest = max(s["the_dia"] for s in segs)
    print("  the longest segment: %.2f mm  (the bed's long side: %.0f)"
          % (longest, bed_x))
    print("  the widest segment:  %.2f mm  (the bed's short side: %.0f)"
          % (widest, bed_y))
    print()
    fits = all(s["the_len"] <= bed_x and s["the_dia"] <= bed_y
               for s in segs)
    print("  *** THE ARM **FITS** THE BED: *** %s" % ("YES" if fits else "NO"))
    print("  *** %d SEGMENT(S) ***" % len(segs))
    print()

    notes = [
        {"the_check": "every segment fits the bed's long side",
         "the_expect": "under %.0f mm" % bed_x,
         "the_got": "%.2f mm" % longest,
         "the_pass": longest <= bed_x},
        {"the_check": "every segment fits the bed's short side",
         "the_expect": "under %.0f mm" % bed_y,
         "the_got": "%.2f mm" % widest,
         "the_pass": widest <= bed_y},
        {"the_check": "the segments cover every unit exactly once",
         "the_expect": "%d units" % lay.unit_count,
         "the_got": "%d units in %d segment(s)"
                    % (sum(s["the_n"] for s in segs), len(segs)),
         "the_pass": sum(s["the_n"] for s in segs) == lay.unit_count},
    ]
    nf = sum(1 for n in notes if not n["the_pass"])
    artefact = {"the_ok": nf == 0,
                "the_n_checks": len(notes),
                "the_n_failures": nf,
                "the_self_check": notes,
                "the_segments": segs,
                "the_longest": longest, "the_widest": widest,
                "the_bed": [BED_X, BED_Y]}
    with open(HERE / "_v30_segments.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote _v30_segments.json")
    print()
    print("  %d checks, %d failures" % (len(notes), nf))
    return 0 if nf == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
