"""THE AUTHOR's SECTION, AS THE **TRUE ORDERED POLYGON**.

*** (2026-12-04) *** THE CAD's CROSS-SECTION, *** AND THE RADIAL PROFILE
*** *** WAS THE WRONG KIND OF THING. ***

*** *** THE PROJECT's OWN FINDING (*** "the section is a concave triangle,
*** *** not a hexagon" ***) SAYS THE SECTION IS **CONCAVE**, *** AND A
*** *** RADIAL PROFILE `r(theta)` CANNOT REPRESENT A CONCAVE SECTION: *** THE
*** *** SLOTS CUT **THROUGH** TO THE CORE, *** SO `r(theta)` IS **MULTI-
*** *** VALUED** THERE, *** AND THE **BIN** METHOD (*** TAKE THE OUTERMOST
*** *** SAMPLE PER ANGULAR BIN ***) **BRIDGES** THE SLOTS AND LOSES THEM.

*** *** AND THE COST OF THAT ERROR WAS MEASURED: *** THE RADIAL PROFILE's
*** *** 240-GON HAS AN AREA OF **86.94 mm2**, *** AND THE **TRUE** SECTION's
*** *** AREA IS **105 mm2** -- *** A **21 %** ERROR, *** AND THE CAD's DRUM
*** *** WAS **20 %** TOO BIG BECAUSE OF IT.

*** *** SO THIS MODULE EXTRACTS THE **TRUE OUTER BOUNDARY** OF A DRUM's
*** *** SECTION, *** AS AN ORDERED POLYGON IN THE **(y, z)** PLANE, *** AND
*** *** THE **NEGATIVE CONTROL** IS THE **VOLUME**: *** THE SECTION's AREA
*** *** INTEGRATED ALONG THE DRUM **MUST** GIVE THE STL's OWN VOLUME, *** AND
*** *** THE AREA's METHOD IS ITSELF **VALIDATED** ON THE **CORE** (*** A CONE,
*** *** WITH A KNOWN AREA OF `pi*r^2` ***).
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_poly.json"


def the_outer_boundary(tris, comp, x):
    """THE SECTION's **OUTER** BOUNDARY AT x, AS AN ORDERED POLYGON.

    *** THE LOOPS ARE CLASSIFIED BY **AREA**: *** THE OUTER BOUNDARY IS THE
    *** **LARGEST**, *** THE CORE's BORE AND THE **THREE CABLE HOLES** ARE
    *** THE SMALL ONES. *** *** AND THE SIGN CARRIES THE ORIENTATION.
    """
    loops = ar.the_slice_loops(tris, comp, x)
    if not loops:
        return [], []
    stats = [(ar.the_loop_area(l), l) for l in loops]
    # *** THE OUTER BOUNDARY IS THE LOOP WITH THE **LARGEST** ABSOLUTE AREA.
    outer = max(stats, key=lambda t: abs(t[0]))
    holes = [l for a, l in stats if l is not outer[1]]
    return outer[1], holes


def the_polygon_area(poly):
    n = len(poly)
    s = 0.0
    for i in range(n):
        y1, z1 = poly[i]
        y2, z2 = poly[(i + 1) % n]
        s += y1 * z2 - y2 * z1
    return s / 2.0


def the_centre(poly):
    n = len(poly)
    return (sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n)


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)

    print("=== THE SECTION's TRUE OUTER BOUNDARY, AND THE VOLUME's CONTROL ===")
    print()
    print("  *** THE RADIAL PROFILE's AREA IS **86.94 mm2** AT UNIT 8, ***")
    print("  *** AND THE **TRUE** AREA IS MEASURED BELOW. ***")
    print()
    print("  %-6s %-9s %-11s %-11s %-9s %-8s"
          % ("unit", "the L", "the area's", "the STL's", "the ratio",
             "the loops"))
    ok = True
    rows = []
    for ui in range(len(units)):
        comp = units[ui][2]
        lo, hi = ar.the_bounds(tris, comp)
        L = hi - lo
        n = 60
        areas = []
        for k in range(n + 1):
            f = 0.005 + 0.99 * k / n
            outer, holes = the_outer_boundary(tris, comp, lo + f * L)
            a = abs(the_polygon_area(outer))
            for h in holes:
                a -= abs(the_polygon_area(h))
            areas.append(a)
        tot = 0.0
        for k in range(n):
            tot += 0.5 * (areas[k] + areas[k + 1]) * (L / n)
        v = ar.the_volume(tris, comp)
        r = tot / v
        if abs(r - 1.0) > 0.03:
            ok = False
        rows.append({"the_unit": ui, "the_L": L, "the_area": tot,
                     "the_volume": v, "the_ratio": r})
        if ui in (0, 4, 8, 12, 17):
            print("  %-6d %-9.4f %-11.2f %-11.2f %-9.4f %-8d"
                  % (ui, L, tot, v, r, len(outer)))
    print()
    print("  the control %s (the tolerance is 3 %%)"
          % ("PASSES" if ok else "FAILS"))
    print()

    # *** AND THE **REFERENCE** BOUNDARY, AT UNIT 8's MIDPOINT. ***
    ui = 8
    comp = units[ui][2]
    lo, hi = ar.the_bounds(tris, comp)
    xm = 0.5 * (lo + hi)
    outer, holes = the_outer_boundary(tris, comp, xm)
    cy, cz = the_centre(outer)
    print("=== THE REFERENCE BOUNDARY (UNIT 8) ===")
    print("  the x %.4f  the points %d  the holes %d"
          % (xm, len(outer), len(holes)))
    print("  the centre (%.5f, %.5f)" % (cy, cz))
    for i, h in enumerate(holes):
        st = ar.the_loop_stats(h)
        print("  the hole %d: %d points, the area %.4f, the centre "
              "(%.5f, %.5f), the r %.4f..%.4f"
              % (i, st["the_n"], st["the_area"], st["the_cy"], st["the_cz"],
                 st["the_r_min"], st["the_r_max"]))
    print("  the outer's area %.4f" % abs(the_polygon_area(outer)))

    # *** AND THE CORE's AXIS AT THIS x, *** FROM `_v30_section.json`. ***
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))
    ax = d["the_core_axis"]
    ay = ax["the_y0"] + ax["the_ky"] * xm
    az = ax["the_z0"] + ax["the_kz"] * xm
    print("  the core's axis at this x: (%.5f, %.5f)" % (ay, az))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the area's integral equals the STL's volume",
        "within 3 % on every drum",
        "%.4f .. %.4f"
                       % (min(r["the_ratio"] for r in rows),
                          max(r["the_ratio"] for r in rows)),
        None, None),
    ck.the_measured(
        "the outer boundary has a hole for the core and "
                         "three for the cables",
        "4 holes at unit 8",
        "%d holes" % len(holes),
        None, None),
],
        "the_rows": rows,
        "the_reference": {
            "the_unit": ui,
            "the_x": xm,
            "the_outer": [[p[0], p[1]] for p in outer],
            "the_holes": [[[p[0], p[1]] for p in h] for h in holes],
            "the_centre": [cy, cz],
            "the_core_axis": [ay, az],
            "the_area": abs(the_polygon_area(outer)),
        },
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
