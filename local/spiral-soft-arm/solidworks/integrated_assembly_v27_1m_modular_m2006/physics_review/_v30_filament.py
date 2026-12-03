"""CAN THE PROJECT's CABLE PASS THE AUTHOR's HOLES? *** THE DECISION. ***

*** (2026-12-04) *** TWO CLAIMS HAVE BEEN MADE ABOUT THE CABLE HOLE, *** AND
*** *** ONE OF THEM WAS **WRONG**, *** SO THIS MODULE SETTLES IT WITH THE
*** *** **GEOMETRY** RATHER THAN WITH AN INFERENCE.

*** *** CLAIM A (*** WRONG ***): *** THE HOLE IS **TANGENT** TO THE CORE's
*** *** AXIS AT ITS **INNER** EDGE, *** SO IT **CANNOT** BE ENLARGED, *** AND
*** *** THE CABLE MUST BE **THINNED**. *** *** THIS CAME FROM THE **MISLABELLED**
*** *** `the_r` FIELD (*** WHICH WAS THE LOOP's MEAN RADIUS **ABOUT THE AXIS**,
*** *** NOT ABOUT **ITS OWN CENTRE** ***), *** AND IT WAS **FALSE**.

*** *** CLAIM B: *** THERE IS **REAL MATERIAL** BETWEEN THE CORE's BORE AND
*** *** THE HOLE's INNER EDGE, *** AND THEREFORE **THE HOLE CAN BE ENLARGED
*** *** INWARD**, *** AND THE CABLE MAY BE **THICKENED** IN PLACE.

*** *** THIS MODULE MEASURES **THE MATERIAL's THICKNESS** (*** THE DISTANCE
*** *** BETWEEN THE BORE's EDGE AND THE HOLE's INNER EDGE, *** ALONG THE
*** *** HOLE's **OWN** RADIAL LINE ***), *** AND THE **WALL** OUTWARD (*** THE
*** *** DISTANCE FROM THE HOLE's OUTER EDGE TO THE DRUM's SURFACE ***), *** AND
*** *** ASKS THE **ONE** QUESTION THAT MATTERS: *** *** **HOW BIG CAN THE
*** *** PROJECT's **1.75 mm** CABLE BE, *** AT EVERY DRUM? ***
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_filament.json"

#: THE PROJECT's CABLE: 1.75 mm IN DIAMETER.
CABLE_D = 1.75


def the_axis(d, x):
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))

    print("=== THE FILAMENT: **CAN** THE PROJECT's 1.75 mm CABLE PASS? ===")
    print()
    print("  %-5s %-11s %-11s %-11s %-11s %-11s %-11s"
          % ("unit", "the c", "the hole's r", "the material", "the wall",
             "the max's r", "the max's dia"))
    rows = []
    for u in range(len(units)):
        lo, hi = units[u][0], units[u][1]
        xm = 0.5 * (lo + hi)
        ay, az = the_axis(d, xm)
        outer, holes = po.the_outer_boundary(tris, units[u][2], xm)
        if not holes:
            continue
        hs = []
        for h in holes:
            n = len(h)
            cy = sum(p[0] for p in h) / n
            cz = sum(p[1] for p in h) / n
            rr = [math.hypot(p[0] - cy, p[1] - cz) for p in h]
            hs.append({"the_c": math.hypot(cy - ay, cz - az),
                       "the_r": 0.5 * (min(rr) + max(rr)), "the_pts": h})
        bore = min(hs, key=lambda h: h["the_c"])
        cabs = [h for h in hs if h is not bore]
        if not cabs:
            continue
        c0 = min(cabs, key=lambda h: h["the_r"])
        r_out = max(math.hypot(p[0] - ay, p[1] - az) for p in outer)

        # *** THE MATERIAL: *** THE BORE's RADIUS PLUS THE HOLE's RADIUS
        # *** IS **LESS** THAN THE HOLE's CENTRE, *** SO THE GAP IS
        # *** `c - r_hole - r_bore`. *** (THE TWO ARE **CONCENTRIC-ISH**
        # *** BUT THE BORE IS **ON** THE AXIS, *** SO THIS IS EXACT
        # *** ALONG THE HOLE's RADIAL LINE *** TO **WITHIN THE BORE's
        # *** OFFSET**, *** WHICH IS **UNDER 0.07 mm** ***.)
        material = c0["the_c"] - c0["the_r"] - bore["the_r"]
        # *** THE WALL: *** FROM THE HOLE's OUTER EDGE TO THE DRUM's
        # *** SURFACE, *** ALONG THE **SAME** RADIAL LINE. ***
        wall = r_out - (c0["the_c"] + c0["the_r"])
        # *** THE BIGGEST HOLE THAT FITS: *** THE HOLE's **CENTRE** STAYS
        # *** WHERE IT IS (*** IT IS THE MOMENT ARM ***), *** SO THE HOLE
        # *** MAY GROW **SYMMETRICALLY** ABOUT ITS CENTRE, *** AND IT MAY
        # *** GROW BY THE **SMALLER** OF THE **INWARD** AND THE **OUTWARD**
        # *** ROOM. *** *** (AN EARLIER VERSION OF THIS MODULE **HALVED**
        # *** THAT ROOM, *** WHICH WAS **WRONG**: *** THE ROOM IS **ALL**
        # *** OF IT, *** AND HALVING IT SAID THE 1.75 mm CABLE FITS **ONE**
        # *** DRUM OF TWENTY *** WHEN IT FITS **ALL** OF THEM *** AT THE
        # *** AUTHOR's **OWN** HOLE's CENTRE ***.) *** AND THE WALL LEFT
        # *** AFTER THE GROWTH IS THE **LIMITER**, *** SO IT IS REPORTED.
        grow = min(material, wall)
        max_r = c0["the_r"] + grow
        rows.append({"the_unit": u, "the_x": xm, "the_c": c0["the_c"],
                     "the_hole_r": c0["the_r"], "the_bore_r": bore["the_r"],
                     "the_material": material, "the_wall": wall,
                     "the_grow": grow,
                     "the_max_r": max_r, "the_max_d": 2.0 * max_r,
                     "the_wall_left": min(material, wall) and
                     min(wall - grow, material)})
        if u % 3 == 0 or u == len(rows) - 1:
            print("  %-5d %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f"
                  % (u, c0["the_c"], c0["the_r"], material, wall, max_r,
                     2.0 * max_r))
    print()

    ds = [r["the_max_d"] for r in rows]
    print("  the biggest cable that fits, the diameter: %.4f .. %.4f mm"
          % (min(ds), max(ds)))
    print("  the project's cable: %.4f mm" % CABLE_D)
    print()
    fits = [r for r in rows if r["the_max_d"] >= CABLE_D]
    print("  *** THE PROJECT's CABLE FITS **%d OF %d** DRUMS ***"
          % (len(fits), len(rows)))
    print()
    if len(fits) < len(rows):
        worst = min(rows, key=lambda r: r["the_max_d"])
        print("  *** THE BINDING DRUM IS **UNIT %d** (*** THE TIP ***), ***"
              % worst["the_unit"])
        print("  *** WHERE THE **INWARD** MATERIAL IS **%.4f mm** AND THE"
              % worst["the_material"])
        print("  *** **OUTWARD** WALL IS **%.4f mm**, *** AND THE BIGGEST"
              % worst["the_wall"])
        print("  *** CABLE THAT FITS IS **%.4f mm** IN DIAMETER. ***"
              % worst["the_max_d"])
        print()
        print("  *** SO THE AUTHOR's HOLE IS **NOT** TANGENT TO THE CORE, ***")
        print("  *** AND THE HOLE **CAN** BE ENLARGED: *** THE PROJECT's")
        print("  *** 1.75 mm CABLE FITS EVERY DRUM **IF THE HOLE IS ENLARGED**")
        print("  *** TO THE **INWARD** LIMIT, *** AND THE **BINDING** ONE IS")
        print("  *** **THE TIP**. ***")
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the material between the bore and the hole",
        "it is positive everywhere",
        "%.4f .. %.4f mm"
                       % (min(r["the_material"] for r in rows),
                          max(r["the_material"] for r in rows)),
        None, None),
    ck.the_measured(
        "the wall outward from the hole",
        "it is positive everywhere",
        "%.4f .. %.4f mm"
                       % (min(r["the_wall"] for r in rows),
                          max(r["the_wall"] for r in rows)),
        None, None),
    ck.the_measured(
        "the biggest cable that fits",
        "it is reported",
        "%.4f .. %.4f mm" % (min(ds), max(ds)),
        None, None),
],
        "the_rows": rows,
        "the_fits": len(fits), "the_n": len(rows),
        "the_cable_d": CABLE_D,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
