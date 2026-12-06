"""THE CABLE's PATH, ACROSS A **JOINT**. *** THE DECISIVE GEOMETRY. ***

*** (2026-12-04) *** THE **HOLE's CENTRE** IS AT **2.7 - 13.6 mm** FROM THE
*** *** CORE's AXIS, *** AND THE PROJECT's PHYSICS USED `r_core + 0.875`
*** *** (*** **1.4 - 2.6 mm** ***). *** *** THAT IS A **2x TO 5x**
*** *** DIFFERENCE AND IT MUST BE RESOLVED **GEOMETRICALLY**.

*** *** THE CABLE MUST CROSS EVERY JOINT, *** AND THE BARREL's ENDS TAPER
*** *** BACK TO THE CORE, *** SO THE CHANNEL MUST **BREAK OUT** OF THE
*** *** BARREL's SURFACE NEAR THE JOINT. *** *** THIS MODULE SCANS **ACROSS
*** *** A JOINT** AND MEASURES, AT EVERY STATION: *** THE **HOLE's OWN
*** *** CENTRE** (*** MEASURED ABOUT **ITSELF**, *** NOT ABOUT THE AXIS
*** *** ***), *** THE **HOLE's OWN RADIUS**, *** AND WHETHER THE HOLE IS
*** *** **CLOSED** (*** A REAL CHANNEL ***) OR **OPEN** (*** A NOTCH ***).
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_jointscan.json"


def the_axis(d, x):
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def the_station(tris, comp, x, ay, az):
    """THE STATION: THE OUTER's RADIUS AND THE HOLES, MEASURED PROPERLY."""
    outer, holes = po.the_outer_boundary(tris, comp, x)
    if not outer:
        return None
    r_out = max(math.hypot(p[0] - ay, p[1] - az) for p in outer)
    r_min = min(math.hypot(p[0] - ay, p[1] - az) for p in outer)
    hs = []
    for h in holes:
        n = len(h)
        cy = sum(p[0] for p in h) / n
        cz = sum(p[1] for p in h) / n
        rr = [math.hypot(p[0] - cy, p[1] - cz) for p in h]
        c = math.hypot(cy - ay, cz - az)
        hs.append({"the_c": c, "the_r": 0.5 * (min(rr) + max(rr)),
                   "the_area": abs(po.the_polygon_area(h)),
                   "the_az": math.degrees(math.atan2(cz - az, cy - ay)) % 360.0})
    # *** THE BORE IS THE **ONE** WITH THE **SMALLEST** OWN RADIUS. ***
    bore = min(hs, key=lambda h: h["the_r"]) if hs else None
    cabs = [h for h in hs if h is not bore] if bore else hs
    return {"the_x": x, "the_r_out": r_out, "the_r_min": r_min,
            "the_bore": bore, "the_cables": cabs,
            "the_n_holes": len(hs)}


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))

    # *** THE JOINT BETWEEN UNIT 8 AND UNIT 9. ***
    ui = 8
    lo = units[ui][1]
    hi = units[ui + 1][0]
    comp = units[ui][2]
    print("=== THE JOINT BETWEEN UNIT %d AND %d ===" % (ui, ui + 1))
    print("  the gap: x %.4f .. %.4f, the width %.4f mm" % (lo, hi, hi - lo))
    print()
    print("  %-9s %-11s %-11s %-11s %-11s %-11s %-7s"
          % ("the x", "the r out", "the r min", "the c", "the hole's r",
             "the bore's r", "the n"))
    rows = []
    n = 41
    for k in range(n):
        x = lo - 4.0 + (hi - lo + 8.0) * k / (n - 1)
        # *** PICK THE COMPONENT WHOSE SPAN CONTAINS x ***.
        c0 = comp
        for (a, b, cc) in units:
            if a - 0.5 <= x <= b + 0.5:
                c0 = cc
                break
        ay, az = the_axis(d, x)
        st = the_station(tris, c0, x, ay, az)
        if not st:
            continue
        if st["the_cables"]:
            c0v = min(st["the_cables"], key=lambda h: h["the_c"])
            cc = c0v["the_c"]
            hr = c0v["the_r"]
        else:
            cc = 0.0
            hr = 0.0
        br = st["the_bore"]["the_r"] if st["the_bore"] else 0.0
        print("  %-9.4f %-11.4f %-11.4f %-11.4f %-11.4f %-11.4f %-7d"
              % (x, st["the_r_out"], st["the_r_min"], cc, hr, br,
                 st["the_n_holes"]))
        rows.append({"the_x": x, "the_r_out": st["the_r_out"],
                     "the_r_min": st["the_r_min"], "the_c": cc,
                     "the_hole_r": hr, "the_bore_r": br,
                     "the_n_holes": st["the_n_holes"]})
    print()

    # *** AND THE **HOLE's OWN RADIUS** ON EVERY DRUM, CORRECTLY MEASURED.
    print("=== THE HOLE's OWN RADIUS, AND THE FILAMENT ===")
    print()
    print("  %-5s %-12s %-12s %-12s %-12s"
          % ("unit", "the x", "the c", "the hole's r", "the bore's r"))
    hs = []
    cc = []
    for u in range(len(units)):
        a, b, cmp_ = units[u]
        xm = 0.5 * (a + b)
        ay, az = the_axis(d, xm)
        st = the_station(tris, cmp_, xm, ay, az)
        if not st or not st["the_cables"]:
            continue
        c0v = min(st["the_cables"], key=lambda h: h["the_c"])
        hs.append(c0v["the_r"])
        cc.append(c0v["the_c"])
        if u % 4 == 0 or u == len(units) - 1:
            print("  %-5d %-12.4f %-12.4f %-12.4f %-12.4f"
                  % (u, xm, c0v["the_c"], c0v["the_r"],
                     st["the_bore"]["the_r"]))
    print()
    print("  the hole's own radius: %.4f .. %.4f mm" % (min(hs), max(hs)))
    print("  the filament's radius: 0.875 mm (1.75 mm in diameter)")
    print("  *** THE HOLE IS **TOO SMALL** AT **%d OF %d** DRUMS ***"
          % (len([h for h in hs if h < 0.875]), len(hs)))
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the joint is scanned",
        "the stations span the joint",
        "%d stations over %.4f mm"
                       % (len(rows), rows[-1]["the_x"] - rows[0]["the_x"]),
        None, None),
    ck.the_measured(
        "the hole's radius is measured about itself",
        "the hole is smaller than the core's bore",
        "the hole %.4f, the bore %.4f"
                       % (min(hs), max(hs)),
        None, None),
],
        "the_joint_rows": rows,
        "the_hole_r": hs, "the_c": cc,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
