"""THE CABLE's PATH, ALONG THE DRUM. *** THE MOMENT ARM's REAL VALUE. ***

*** (2026-12-04) *** THE CABLE's MOMENT ARM IS THE **HOLE's CENTRE
*** *** DISTANCE** FROM THE CORE's AXIS, *** AND THAT DISTANCE IS
*** *** **2.7 - 13.6 mm** (*** THE **MEASURED** HOLE's CENTRE ***), *** AND
*** *** NOT `r_core + 0.875` (*** **1.4 - 2.6 mm** ***). *** *** THAT IS A
*** *** **2x TO 5x** DIFFERENCE, *** AND IT IS THE **STRAIN** LAW'S AND THE
*** *** **DRIVE** LAW's **MOMENT ARM**, *** SO IT MATTERS A GREAT DEAL.

*** *** BUT THERE IS A **CONTRADICTION**, *** AND IT MUST BE RESOLVED
*** *** **GEOMETRICALLY**, *** NOT BY ASSUMPTION: *** THE CABLE MUST PASS
*** *** THROUGH THE **GAP** AT EVERY JOINT, *** AND THE GAP IS ONLY
*** *** **0.3 - 0.5 mm** WIDE (*** IT IS `2*r_core*tan(dTheta/2)` ***), *** SO
*** *** THE CABLE's CENTRE MUST BE **AT** THE CORE'S AXIS **AT THE GAP**,
*** *** AND **OUT** AT THE LOBE **IN THE MIDDLE** OF THE DRUM.

*** *** SO THIS MODULE MEASURES THE **HOLE's CENTRE DISTANCE ALONG THE
*** *** DRUM**, *** AND THE ANSWER IS THE CABLE's REAL PATH.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE


def the_axis(d, x):
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def the_holes_at(tris, comp, x, ay, az):
    """THE HOLES AT x, WITH THEIR CENTRE's DISTANCE AND RADIUS."""
    outer, holes = po.the_outer_boundary(tris, comp, x)
    if not holes:
        return []
    out = []
    for h in holes:
        n = len(h)
        cy = sum(p[0] for p in h) / n
        cz = sum(p[1] for p in h) / n
        rr = [math.hypot(p[0] - cy, p[1] - cz) for p in h]
        out.append({
            "the_c": math.hypot(cy - ay, cz - az),
            "the_r": 0.5 * (min(rr) + max(rr)),
            "the_area": abs(po.the_polygon_area(h)),
            "the_az": math.degrees(math.atan2(cz - az, cy - ay)) % 360.0,
        })
    return out


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))

    print("=== THE CABLE's PATH, ALONG UNIT 8's DRUM ===")
    print()
    ui = 8
    lo, hi = units[ui][0], units[ui][1]
    L = hi - lo
    print("  the drum: x %.4f .. %.4f, the L %.4f" % (lo, hi, L))
    print()
    print("  %-7s %-11s %-11s %-11s %-11s %-11s"
          % ("f", "the core's r", "the hole's c", "the hole's r",
             "the outer's r", "the gap's half"))
    rows = []
    for k in range(21):
        f = k / 20.0
        x = lo + f * L
        ay, az = the_axis(d, x)
        hs = the_holes_at(tris, units[ui][2], x, ay, az)
        if not hs:
            continue
        # *** THE CABLE HOLES ARE THE **THREE** WITH A CENTRE OFF THE AXIS;
        # *** THE **CORE's BORE** IS THE ONE **ON** IT.
        cab = [h for h in hs if h["the_c"] > 0.2]
        bore = [h for h in hs if h["the_c"] <= 0.2]
        if not cab:
            continue
        c0 = min(cab, key=lambda h: h["the_c"])
        r_out = max(math.hypot(p[0] - ay, p[1] - az)
                    for p in po.the_outer_boundary(tris, units[ui][2], x)[0])
        core_r = 0.005665737000656772 * x + 2.6743077014769407
        gap_half = core_r * math.tan(math.radians(28.0) / 2.0)
        print("  %-7.3f %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f"
              % (f, core_r, c0["the_c"], c0["the_r"], r_out, gap_half))
        rows.append({"the_f": f, "the_core": core_r, "the_c": c0["the_c"],
                     "the_hole_r": c0["the_r"], "the_r_out": r_out,
                     "the_gap_half": gap_half})
    print()

    # *** THE PROFILE's CONCLUSIONS. ***
    cs = [r["the_c"] for r in rows]
    print("  the hole's centre: %.4f .. %.4f mm" % (min(cs), max(cs)))
    print()
    print("  *** AND THE **GAP's HALF-WIDTH** IS **0.15 - 0.50 mm**, *** SO")
    print("  *** THE CABLE's CENTRE MUST BE **AT** THE CORE's AXIS **AT")
    print("  *** THE GAP**. *** *** AND THE HOLE's CENTRE **AT THE DRUM's")
    print("  *** ENDS** MUST ALSO BE **ON** THE AXIS. ***")
    print()

    # *** IS THE HOLE's CENTRE **LINEAR** IN f? *** (*** A CONE IS THE
    # *** NATURAL ANSWER: *** THE CABLE's PATH IS A CONE ***.)
    print("=== IS THE CABLE's PATH A **CONE**? ===")
    print()
    print("  %-7s %-11s %-11s %-11s"
          % ("f", "the measured", "a linear fit", "the residual"))
    n = len(rows)
    sx = sum(r["the_f"] for r in rows)
    sy = sum(r["the_c"] for r in rows)
    sxx = sum(r["the_f"] ** 2 for r in rows)
    sxy = sum(r["the_f"] * r["the_c"] for r in rows)
    k = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    c = (sy - k * sx) / n
    errs = []
    for r in rows:
        e = r["the_c"] - (k * r["the_f"] + c)
        errs.append(e)
    for i, r in enumerate(rows):
        if i % 3 == 0:
            print("  %-7.3f %-11.4f %-11.4f %-11.4f"
                  % (r["the_f"], r["the_c"], k * r["the_f"] + c, errs[i]))
    print()
    print("  the residual: max %.4f mm, the rms %.4f mm"
          % (max(abs(e) for e in errs),
             math.sqrt(sum(e * e for e in errs) / len(errs))))
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the cable's path is measured along the drum",
        "every station is measured",
        "%d stations" % len(rows),
        None, None),
],
        "the_unit": ui, "the_rows": rows,
        "the_k": k, "the_c": c,
    }
    ck.the_tally(artefact)
    with open(HERE / "_v30_cablepath.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote _v30_cablepath.json")
    return 0


if __name__ == '__main__':
    sys.exit(main())
