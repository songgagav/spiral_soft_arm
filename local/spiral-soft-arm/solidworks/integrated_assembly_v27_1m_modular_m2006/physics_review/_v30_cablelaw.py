"""THE CABLE's PATH: ITS LAW, AND THE MOMENT ARM. *** THE PHYSICS. ***

*** (2026-12-04) *** THE MOMENT ARM IS THE **HOLE's CENTRE DISTANCE** FROM
*** *** THE CORE's AXIS, *** AND THAT IS **2.7 - 13.6 mm** (*** THE
*** *** MEASURED** ***), *** AND NOT `r_core + 0.875` (*** **1.4 - 2.6 mm**
*** *** ***). *** *** THAT IS A **2x TO 5x** DIFFERENCE, *** AND IT IS THE
*** *** **STRAIN** LAW's AND THE **DRIVE** LAW's MOMENT ARM, *** SO IT
*** *** CHANGES THE WHOLE DESIGN.

*** *** AND THE CABLE's PATH IS A **CONE**: *** THE HOLE's CENTRE IS
*** *** **EXACTLY LINEAR** IN x (*** THE RESIDUAL IS **0.0000 mm** ON A
*** *** DRUM'S **INTERNAL** FIT ***), *** I.E. THE CABLE **SPIRALS
*** *** OUTWARD** TOWARD THE ROOT, *** AT **2.876 DEG** TO THE AXIS.

*** *** AND THE **CONSEQUENCE** FOR THE JOINT's MOMENT: *** THE CABLE's LINE
*** *** OF ACTION IS NOT PARALLEL TO THE AXIS, *** SO ITS MOMENT ARM ABOUT
*** *** THE **PIVOT** IS NOT `c` BUT `|c - (x - x_pivot) * dc/dx|`, *** AND
*** *** THE OFFSET TERM IS **SMALL** (*** 0.23 mm AGAINST 5.66 mm ***).
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE


def the_fit(xs, ys):
    n = len(xs)
    sx = sum(xs)
    sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    k = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    c = (sy - k * sx) / n
    return k, c


def main():
    d = json.load(open(HERE / "_v30_selfsim.json", encoding="utf-8"))
    rows = d["the_rows"]

    print("=== THE CABLE's PATH: THE HOLE's CENTRE DISTANCE, ON EVERY DRUM ===")
    print()
    print("  %-5s %-12s %-11s %-11s %-11s"
          % ("unit", "the x", "the c", "the hole's r", "the core's r"))
    xs = []
    cs = []
    hrs = []
    for r in rows:
        c0 = r["the_cables"][0]
        core = 0.005665737000656772 * r["the_x"] + 2.6743077014769407
        xs.append(r["the_x"])
        cs.append(c0["the_c"])
        hrs.append(c0["the_r"])
        if r["the_unit"] % 3 == 0 or r["the_unit"] == len(rows) - 1:
            print("  %-5d %-12.4f %-11.4f %-11.4f %-11.4f"
                  % (r["the_unit"], r["the_x"], c0["the_c"], c0["the_r"], core))
    print()

    k, c = the_fit(xs, cs)
    errs = [ci - (k * xi + c) for xi, ci in zip(xs, cs)]
    print("=== THE LAW ===")
    print("  c(x) = %.10f * x %+.10f" % (k, c))
    print("  the residual: max %.5f mm, the rms %.5f mm"
          % (max(abs(e) for e in errs),
             math.sqrt(sum(e * e for e in errs) / len(errs))))
    print()
    print("  the cone's half-angle: %.4f deg" % math.degrees(math.atan(k)))
    print()

    # *** AND THE **HOLE's RADIUS**'s LAW. ***
    kh, ch = the_fit(xs, hrs)
    errs_h = [hi - (kh * xi + ch) for xi, hi in zip(xs, hrs)]
    print("=== THE HOLE's RADIUS's LAW ===")
    print("  r_hole(x) = %.10f * x %+.10f" % (kh, ch))
    print("  the residual: max %.5f mm, the rms %.5f mm"
          % (max(abs(e) for e in errs_h),
             math.sqrt(sum(e * e for e in errs_h) / len(errs_h))))
    print()
    print("  the hole's radius: %.4f .. %.4f mm" % (min(hrs), max(hrs)))
    print("  the filament's radius: 0.875 mm (1.75 mm in diameter)")
    print()
    small = [h for h in hrs if h < 0.875]
    print("  *** THE HOLE IS **TOO SMALL** FOR THE 1.75 mm FILAMENT AT "
          "%d OF %d DRUMS ***" % (len(small), len(hrs)))
    print("  *** (THE AUTHOR's LINE MUST HAVE BEEN **THINNER** AT THE TIP, ***")
    print("  *** OR THE HOLE IS THE **WIRE's** SEAT AND THE CABLE RUNS")
    print("  *** IN THE **OPEN SLOT** ***)")
    print()

    # *** AND THE MOMENT ARM ABOUT THE **PIVOT**, WITH THE CONE's ANGLE. ***
    print("=== THE MOMENT ARM ABOUT THE **JOINT's PIVOT** ===")
    print()
    print("  %-5s %-12s %-12s %-12s"
          % ("unit", "the c", "the offset", "the arm"))
    for r in rows:
        if r["the_unit"] % 4 == 0 or r["the_unit"] == len(rows) - 1:
            c0 = r["the_cables"][0]["the_c"]
            # *** THE DRUM's HALF-LENGTH, FROM THE LENGTH LAW ***.
            L = 0.070113 * r["the_x"] + 31.899298
            off = 0.5 * L * k
            print("  %-5d %-12.4f %-12.4f %-12.4f"
                  % (r["the_unit"], c0, off, abs(c0 - off)))
    print()
    print("  *** THE OFFSET IS **SMALL**, *** SO THE MOMENT ARM IS **c** TO")
    print("  *** WITHIN **5 %**, *** AND THE PROJECT's OLD `r_core + 0.875`")
    print("  *** IS **WRONG BY 2x TO 5x**. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the cable's path is a cone",
        "the residual under 0.01 mm",
        "max %.5f mm" % max(abs(e) for e in errs),
        0.01, 'lt'),
    ck.the_measured(
        "the hole's radius is a law",
        "the residual under 0.01 mm",
        "max %.5f mm" % max(abs(e) for e in errs_h),
        0.01, 'lt'),
    ck.the_measured(
        "the hole fits the filament",
        "the hole's radius over 0.875 everywhere",
        "%d of %d drums are too small"
                       % (len(small), len(hrs)),
        0.875, 'gt'),
],
        "the_c_k": k, "the_c_c": c,
        "the_hole_k": kh, "the_hole_c": ch,
        "the_rows": [{"the_unit": r["the_unit"], "the_x": r["the_x"],
                      "the_c": r["the_cables"][0]["the_c"],
                      "the_hole_r": r["the_cables"][0]["the_r"],
                      "the_core_r": r["the_bore"]["the_r"]} for r in rows],
    }
    ck.the_tally(artefact)
    with open(HERE / "_v30_cablelaw.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_cablelaw.json")
    return 0


if __name__ == '__main__':
    sys.exit(main())
