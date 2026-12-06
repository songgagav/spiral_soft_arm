"""DOES THE **SLOT** REACH THE CORE? *** THE DECISIVE TOPOLOGY CHECK. ***

*** (2026-12-04) *** AN EARLIER MEASUREMENT CLAIMED THAT THE **SLOT's
*** *** FLOOR IS THE CORE's RADIUS** (*** AND THE AGREEMENT WAS **0.08 -
*** *** 3.7 %** ***), *** AND THAT THEREFORE THE CABLE RUNS **ON** THE
*** *** CORE. *** *** THAT MEASUREMENT WAS TAKEN FROM THE **RADIAL
*** *** PROFILE**, *** WHOSE **MINIMUM** RADIUS IS **THE BORE**, *** NOT A
*** *** SLOT: *** THE **BORE** IS THE **INNERMOST** THING IN THE SECTION,
*** *** AND ITS RADIUS **IS** THE CORE's LAW. *** *** SO THE "SLOT FLOOR =
*** *** CORE" AGREEMENT WAS A **REDISCOVERY** OF THE CORE's LAW, *** AND
*** *** IT PROVED **NOTHING** ABOUT THE SLOT.

*** *** THE RIGHT MEASUREMENT IS **TOPOLOGICAL**: *** IS THE MATERIAL
*** *** BETWEEN THE **BORE** AND THE **SLOT** CONTINUOUS? *** I.E. WHAT IS
*** *** THE **GAP** BETWEEN THE **BORE's** OUTER EDGE AND THE **SLOT's**
*** *** FLOOR? *** *** IF IT IS **NON-ZERO**, *** THE SLOT DOES **NOT** REACH
*** *** THE CORE, *** AND THE CABLE DOES **NOT** RUN ON IT.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_const as vconst
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_slottopo.json"


def the_axis(d, x):
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def the_min_distance(a, b):
    """THE MINIMUM DISTANCE BETWEEN TWO POLYGONS' **POINTS**."""
    best = 1e18
    for p in a:
        for q in b:
            dd = math.hypot(p[0] - q[0], p[1] - q[1])
            if dd < best:
                best = dd
    return best


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))

    print("=== THE BORE, THE SLOT's FLOOR, AND THE MATERIAL BETWEEN ===")
    print()
    print("  %-5s %-11s %-11s %-11s %-11s %-11s"
          % ("unit", "the bore's r", "the core's r", "the floor's r",
             "the wall", "the c"))
    rows = []
    for u in range(len(units)):
        lo, hi = units[u][0], units[u][1]
        xm = 0.5 * (lo + hi)
        ay, az = the_axis(d, xm)
        outer, holes = po.the_outer_boundary(tris, units[u][2], xm)
        if not holes:
            continue
        # *** THE BORE: *** THE HOLE **ON** THE AXIS. ***
        best = None
        cabs = []
        for h in holes:
            n = len(h)
            cy = sum(p[0] for p in h) / n
            cz = sum(p[1] for p in h) / n
            rr = [math.hypot(p[0] - cy, p[1] - cz) for p in h]
            c = math.hypot(cy - ay, cz - az)
            if c < 0.1:
                best = (h, 0.5 * (min(rr) + max(rr)))
            else:
                cabs.append((h, 0.5 * (min(rr) + max(rr)), c))
        if best is None or not cabs:
            continue
        bore_loop, bore_r = best
        # *** THE SLOT's FLOOR: *** THE OUTER's MINIMUM RADIUS. ***
        floor_r = min(math.hypot(p[0] - ay, p[1] - az) for p in outer)
        # *** THE MATERIAL BETWEEN: *** THE DISTANCE FROM THE BORE's EDGE
        # *** TO THE SLOT's FLOOR, *** ALONG THE SLOT's AZIMUTH. ***
        # *** THE SIMPLEST HONEST MEASURE: *** THE **MINIMUM** DISTANCE
        # *** BETWEEN THE BORE's LOOP AND THE OUTER's LOOP. ***
        gap = the_min_distance(bore_loop, outer)
        core = vconst.K_CORE * xm + vconst.C_CORE
        rows.append({"the_unit": u, "the_x": xm, "the_bore_r": bore_r,
                     "the_core_r": core, "the_floor_r": floor_r,
                     "the_gap": gap, "the_c": cabs[0][2],
                     "the_hole_r": cabs[0][1]})
        if u % 3 == 0 or u == len(rows) - 1:
            print("  %-5d %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f"
                  % (u, bore_r, core, floor_r, gap, cabs[0][2]))
    print()

    gaps = [r["the_gap"] for r in rows]
    print("  the MATERIAL BETWEEN THE BORE AND THE SLOT: %.4f .. %.4f mm"
          % (min(gaps), max(gaps)))
    print()
    if min(gaps) > 0.05:
        print("  *** THE SLOT DOES **NOT** REACH THE CORE: *** THERE IS")
        print("  *** **%.3f - %.3f mm** OF MATERIAL BETWEEN THE **BORE**"
              % (min(gaps), max(gaps)))
        print("  *** AND THE **SLOT**, *** ON EVERY DRUM. ***")
        print()
        print("  *** SO THE CABLE DOES **NOT** RUN **ON** THE CORE, *** AND")
        print("  *** THE MOMENT ARM IS **NOT** `r_core + 0.875`. ***")
        print()
        print("  *** THE **EARLIER** MEASUREMENT TOOK THE **RADIAL")
        print("  *** PROFILE's** **MINIMUM** RADIUS, *** WHICH IS **THE BORE**")
        print("  *** -- *** SO IT REDISCOVERED THE **CORE's LAW** AND")
        print("  *** **PROVED** **NOTHING** ABOUT THE **SLOT**. ***")
    else:
        print("  *** THE SLOT **DOES** REACH THE CORE. ***")
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the material between the bore and the slot",
        "it is measured on every drum",
        "%.4f .. %.4f mm" % (min(gaps), max(gaps)),
        None, None),
    ck.the_measured(
        "the cable hole's own radius",
        "it is measured on every drum",
        "%.4f .. %.4f mm"
                       % (min(r["the_hole_r"] for r in rows),
                          max(r["the_hole_r"] for r in rows)),
        None, None),
],
        "the_rows": rows,
        "the_slot_reaches_the_core": bool(min(gaps) <= 0.05),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
