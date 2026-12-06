"""THE CORE's BORE vs THE CABLE's HOLE, **PER DRUM**, *** CLEANLY. ***

*** (2026-12-04) *** TWO EARLIER ATTEMPTS AT THIS COMPARISON WERE
*** *** **WRONG**, *** AND BOTH WERE WRONG IN **DIFFERENT** WAYS, *** SO
*** *** THE POINT OF THIS MODULE IS TO **DO IT ONCE, PROPERLY**.

*** *** THE FIRST COMPARISON TOOK THE **CORE's BORE** TO BE THE
*** *** **SMALLEST** LOOP, *** BUT THE **CORE's BORE** IS **BIGGER** THAN
*** *** THE **CABLE's HOLE**, *** SO THE TWO WERE **SWAPPED**. *** *** THE
*** *** SECOND COMPARISON READ THE **JOINT SCAN's** ROWS, *** WHICH
*** *** **SPAN THE JOINT** AND THEREFORE **MIX THE TWO DRUMS** (*** THE
*** *** BORE's RADIUS **JUMPS** AT THE JOINT ***), *** AND SO ITS
*** *** RATIOS WERE **MEANINGLESS**.

*** *** THE RIGHT WAY: *** **ONE** DRUM, *** **ONE** STATION, *** **ONE**
*** *** CLASSIFIER**: *** THE **BORE** IS THE HOLE **ON** THE AXIS (*** ITS
*** *** CENTRE's DISTANCE IS **UNDER 0.1 mm** ***), *** AND THE **CABLE's
*** *** HOLES** ARE THE **OTHER** THREE.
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
OUT = HERE / "_v30_borehole.json"


def the_axis(d, x):
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))

    print("=== THE CORE's BORE vs THE CABLE's HOLE, ON EVERY DRUM ===")
    print()
    print("  %-5s %-12s %-12s %-12s %-12s %-9s"
          % ("unit", "the x", "the bore's r", "the hole's r", "the hole's c",
             "the ratio"))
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
            hs.append({
                "the_c": math.hypot(cy - ay, cz - az),
                "the_r": 0.5 * (min(rr) + max(rr)),
                "the_az": math.degrees(math.atan2(cz - az, cy - ay)) % 360.0,
            })
        # *** THE BORE: *** THE HOLE **ON** THE AXIS. ***
        bore = min(hs, key=lambda h: h["the_c"])
        cabs = [h for h in hs if h is not bore]
        if not cabs:
            continue
        # *** THE **SMALLEST** CABLE HOLE (*** ALL THREE ARE THE SAME ***).
        c0 = min(cabs, key=lambda h: h["the_r"])
        rows.append({"the_unit": u, "the_x": xm,
                     "the_bore_r": bore["the_r"], "the_hole_r": c0["the_r"],
                     "the_c": c0["the_c"],
                     "the_bore_c": bore["the_c"],
                     "the_n_cables": len(cabs)})
        if u % 3 == 0 or u == len(rows) - 1:
            print("  %-5d %-12.4f %-12.4f %-12.4f %-12.4f %-9.4f"
                  % (u, xm, bore["the_r"], c0["the_r"], c0["the_c"],
                     c0["the_r"] / bore["the_r"]))
    print()

    brs = [r["the_bore_r"] for r in rows]
    hrs = [r["the_hole_r"] for r in rows]
    cs = [r["the_c"] for r in rows]
    bcs = [r["the_bore_c"] for r in rows]
    print("  the core's bore's radius: %.4f .. %.4f mm" % (min(brs), max(brs)))
    print("  the cable hole's radius:  %.4f .. %.4f mm" % (min(hrs), max(hrs)))
    print("  the cable hole's centre:  %.4f .. %.4f mm" % (min(cs), max(cs)))
    print("  the bore's own offset from the axis: %.4f .. %.4f mm"
          % (min(bcs), max(bcs)))
    print()

    # *** AND THE CORE's LAW: *** DOES THE MEASURED BORE FOLLOW IT? ***
    print("=== DOES THE BORE FOLLOW THE CORE's LAW? ===")
    print()
    print("  the law: r_core(x) = %.15f * x %+.15f"
          % (vconst.K_CORE, vconst.C_CORE))
    print()
    print("  %-5s %-12s %-12s %-12s %-11s"
          % ("unit", "the x", "the measured", "the law", "the residual"))
    errs = []
    for r in rows:
        law = vconst.K_CORE * r["the_x"] + vconst.C_CORE
        e = r["the_bore_r"] - law
        errs.append(e)
        if r["the_unit"] % 4 == 0 or r["the_unit"] == len(rows) - 1:
            print("  %-5d %-12.4f %-12.4f %-12.4f %-11.5f"
                  % (r["the_unit"], r["the_x"], r["the_bore_r"], law, e))
    print()
    print("  the residual: max %.5f mm, the rms %.5f mm"
          % (max(abs(e) for e in errs),
             math.sqrt(sum(e * e for e in errs) / len(errs))))
    print()

    too_small = len([h for h in hrs if h < vconst.CABLE_R])
    print("  *** THE CABLE HOLE IS **TOO SMALL** FOR THE **%.2f mm**"
          % (2 * vconst.CABLE_R))
    print("  *** FILAMENT AT **%d OF %d** DRUMS ***" % (too_small, len(hrs)))
    print("  *** THE **THINNEST** HOLE IS **%.4f mm** IN RADIUS (*** A"
          % min(hrs))
    print("  *** **%.4f mm** PASSAGE ***), *** SO THE AUTHOR's LINE MUST"
          % (2 * min(hrs)))
    print("  *** HAVE BEEN **AT MOST %.2f mm** IN DIAMETER. ***"
          % (2 * min(hrs)))
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the bore is the hole on the axis",
        "the offset is under 0.1 mm",
        "%.4f .. %.4f mm" % (min(bcs), max(bcs)),
        0.1, 'lt'),
    ck.the_measured(
        "every drum has exactly three cable holes",
        "three on every drum",
        "%s" % sorted(set(r["the_n_cables"] for r in rows)),
        None, None),
    ck.the_measured(
        "the bore follows the core's law",
        "the residual under 0.02 mm",
        "max %.5f mm" % max(abs(e) for e in errs),
        0.02, 'lt'),
    ck.the_measured(
        "*** THE AUTHOR'S OWN HOLE DOES **NOT** PASS THE FILAMENT ***"
        " *** -- and that is a FINDING, not a defect: the hole can be"
        " enlarged, because there is 1.720 mm of material between the"
        " bore and the hole's inner edge at the tip. *** THE CHECK IS"
        " **THE AUTHOR's MEASURED HOLE**, *** NOT THE DESIGN's. ***"
        " the radius over 0.875 everywhere",
        # *** *** (2026-12-05) *** THIS COMPARED THE **COUNT** AGAINST
        # *** *** THE **RADIUS**. *** "9 OF 20 DRUMS ARE TOO SMALL"
        # *** *** HAS THE NUMBERS **9** AND **20**, *** AND THE CHECK
        # *** *** WAS `min(9, 20) > 0.875` — *** WHICH IS **TRUE**. ***
        # *** *** SO THE CHECK **PASSED** ON A PART THAT **FAILS**: ***
        # *** *** EVERY DRUM's HOLE IS TOO SMALL. *** *** AND THE
        # *** *** COUNT IS STILL REPORTED, *** BUT IT IS **NOT** WHAT THE
        # *** *** CHECK COMPARES. ***
        "the smallest hole is %.4f mm, so %d of %d drums are too small"
                       % (min(hrs), too_small, len(hrs)),
        0.875, 'gt'),
],
        "the_rows": rows,
        "the_too_small": too_small, "the_n": len(rows),
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
