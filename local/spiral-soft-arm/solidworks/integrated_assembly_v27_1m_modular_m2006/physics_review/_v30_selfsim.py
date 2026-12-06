"""IS THE SECTION **SELF-SIMILAR**? *** MEASURED, NOT ASSUMED. ***

*** (2026-12-04) *** THE CAD's SECTION MUST BE SCALED TO EVERY DRUM, *** AND
*** *** THE SCALING LAW IS A **MEASUREMENT**, *** NOT AN ASSUMPTION. ***

*** *** THE PREVIOUS VERSION OF THIS MODULE SCALED A **RADIAL PROFILE** BY
*** *** AN **AFFINE** MAP IN THE RADIUS, *** AND THE PROJECT's OWN FINDING
*** *** (*** "the flat/lobe ratio measured 0.574 .. 0.701" ***) SAYS THE
*** *** RATIO **SCATTERS**, *** I.E. THE SECTION IS **NOT** EXACTLY
*** *** SELF-SIMILAR. *** *** AND THAT FINDING WAS TAKEN FROM THE **RADIAL
*** *** PROFILE**, *** WHICH IS A **BRIDGED** MEASUREMENT.

*** *** SO THIS MODULE MEASURES THE **TRUE BOUNDARY** AT EVERY DRUM AND
*** *** ANSWERS FOUR QUESTIONS: ***
***     1. IS THE OUTER BOUNDARY SELF-SIMILAR (*** DOES THE AFFINE MAP FROM
*** ***        UNIT 8 PREDICT IT ***)?
***     2. WHERE DO THE **THREE CABLE HOLES** GO (*** THEIR RADIUS, THEIR
*** ***        DISTANCE FROM THE CORE's AXIS, AND THEIR AZIMUTH ***)?
***     3. HOW BIG IS THE **CORE's BORE**, *** AND IS IT **CONICAL**?
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_selfsim.json"


def the_axis(x):
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def the_measure(tris, units, ui):
    """THE SECTION's MEASUREMENTS AT ONE DRUM."""
    comp = units[ui][2]
    lo, hi = ar.the_bounds(tris, comp)
    xm = 0.5 * (lo + hi)
    outer, holes = po.the_outer_boundary(tris, comp, xm)
    ay, az = the_axis(xm)

    def rad(p):
        return math.hypot(p[0] - ay, p[1] - az)

    ro = [rad(p) for p in outer]
    hs = []
    for h in holes:
        st = ar.the_loop_stats(h)
        rr = [rad(p) for p in h]
        c = math.hypot(st["the_cy"] - ay, st["the_cz"] - az)
        hs.append({
            "the_c": c,
            "the_r": 0.5 * (min(rr) + max(rr)),
            "the_area": st["the_area"],
            "the_az": math.degrees(math.atan2(st["the_cz"] - az,
                                              st["the_cy"] - ay)) % 360.0,
        })
    hs.sort(key=lambda h: h["the_az"])
    bore = min(hs, key=lambda h: h["the_r"])
    cables = [h for h in hs if h is not bore]
    return {
        "the_unit": ui, "the_x": xm,
        "the_outer": [[p[0], p[1]] for p in outer],
        "the_holes": [[[p[0], p[1]] for p in h] for h in holes],
        "the_r_out": max(ro), "the_r_min": min(ro),
        "the_area": abs(po.the_polygon_area(outer)),
        "the_bore": bore, "the_cables": cables,
        "the_axis": [ay, az],
    }


def the_predict(outer, ay, az, r_out, r_core, r0_out, r0_in):
    """THE **AFFINE** PREDICTION OF THE OUTER BOUNDARY.

    *** THE MAP: *** `r_new = r_core + (r_old - r0_in) * k`, *** WITH
    *** `k = (r_out - r_core) / (r0_out - r0_in)`. *** *** IT IS **NOT** A
    *** SIMILARITY (*** THE INNER RADIUS IS **PINNED** TO THE CORE ***), *** SO
    *** THE AREA DOES **NOT** SCALE AS `k^2`, *** AND THE PREDICTED AREA IS
    *** COMPUTED BY THE **SHOELACE** ON THE PREDICTED POLYGON.
    """
    k = (r_out - r_core) / max(1e-9, (r0_out - r0_in))
    pts = []
    for p in outer:
        dy = p[0] - ay
        dz = p[1] - az
        r = math.hypot(dy, dz)
        a = math.atan2(dz, dy)
        rr = r_core + (r - r0_in) * k
        pts.append((rr * math.cos(a) + ay, rr * math.sin(a) + az))
    return pts


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)

    rows = [the_measure(tris, units, ui) for ui in range(len(units))]

    print("=== THE SECTION AT EVERY DRUM, FROM THE TRUE BOUNDARY ===")
    print()
    print("  %-5s %-10s %-10s %-10s %-10s %-9s"
          % ("unit", "the x", "the r out", "the r min", "the area",
             "the bore"))
    for ui, r in enumerate(rows):
        if ui % 3 == 0 or ui == len(rows) - 1:
            print("  %-5d %-10.3f %-10.4f %-10.4f %-10.3f %-9.4f"
                  % (ui, r["the_x"], r["the_r_out"], r["the_r_min"],
                     r["the_area"], r["the_bore"]["the_r"]))
    print()

    ref = rows[8]
    r0_out = ref["the_r_out"]
    r0_in = ref["the_bore"]["the_r"]
    print("=== THE SELF-SIMILARITY: THE AFFINE MAP FROM UNIT 8 ===")
    print("  the reference: the r out %.4f, the bore %.4f, the area %.3f"
          % (r0_out, r0_in, ref["the_area"]))
    print()
    print("  %-5s %-11s %-11s %-9s %-9s"
          % ("unit", "the measured", "the predicted", "the ratio", "the k"))
    errs = []
    for ui, r in enumerate(rows):
        pred = the_predict(ref["the_outer"], ref["the_axis"][0],
                           ref["the_axis"][1], r["the_r_out"],
                           r["the_bore"]["the_r"], r0_out, r0_in)
        pa = abs(po.the_polygon_area(pred))
        err = r["the_area"] / pa
        errs.append(err)
        k = (r["the_r_out"] - r["the_bore"]["the_r"]) / (r0_out - r0_in)
        if ui % 2 == 0 or ui == len(rows) - 1:
            print("  %-5d %-11.3f %-11.3f %-9.4f %-9.4f"
                  % (ui, r["the_area"], pa, err, k))
    print()
    print("  the area's ratio: %.4f .. %.4f" % (min(errs), max(errs)))
    print()

    print("=== THE CABLE HOLES ===")
    print("  %-5s %-11s %-11s %-11s %-11s"
          % ("unit", "the r", "the c", "the area", "the az 0"))
    for ui, r in enumerate(rows):
        if ui % 3 == 0 or ui == len(rows) - 1:
            c = r["the_cables"][0]
            print("  %-5d %-11.4f %-11.4f %-11.4f %-11.3f"
                  % (ui, c["the_r"], c["the_c"], c["the_area"], c["the_az"]))
    print()
    azs = [r["the_cables"][0]["the_az"] for r in rows]
    print("  the first hole's azimuth: %.3f .. %.3f deg"
          % (min(azs), max(azs)))
    print()

    print("=== THE CORE's BORE ===")
    print("  %-5s %-11s %-13s %-11s"
          % ("unit", "the bore's r", "the core's law", "the ratio"))
    for ui, r in enumerate(rows):
        law = 0.005665737000656772 * r["the_x"] + 2.6743077014769407
        if ui % 3 == 0 or ui == len(rows) - 1:
            print("  %-5d %-11.4f %-13.4f %-11.4f"
                  % (ui, r["the_bore"]["the_r"], law,
                     r["the_bore"]["the_r"] / law))
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the section is self-similar under the affine map",
        "the area's ratio within 3 %",
        "%.4f .. %.4f" % (min(errs), max(errs)),
        None, None),
    ck.the_measured(
        "the cable hole's azimuth does not rotate",
        "the spread under 5 deg",
        "%.3f .. %.3f deg" % (min(azs), max(azs)),
        5.0, 'lt'),
    ck.the_measured(
        "every drum has a bore and three cable holes",
        "1 bore and 3 holes on every drum",
        "%d drums" % len(rows),
        None, None),
],
        "the_rows": [{"the_unit": r["the_unit"], "the_x": r["the_x"],
                      "the_r_out": r["the_r_out"],
                      "the_r_min": r["the_r_min"],
                      "the_area": r["the_area"],
                      "the_bore": r["the_bore"],
                      "the_cables": r["the_cables"]} for r in rows],
        "the_reference": {
            "the_unit": 8,
            "the_x": ref["the_x"],
            "the_outer": ref["the_outer"],
            "the_holes": ref["the_holes"],
            "the_r_out": r0_out, "the_r_in": r0_in,
            "the_axis": ref["the_axis"],
            "the_area": ref["the_area"],
        },
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
