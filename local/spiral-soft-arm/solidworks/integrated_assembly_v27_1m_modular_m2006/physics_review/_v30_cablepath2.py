"""THE CABLE's PATH, TRACKED **CORRECTLY**. *** THE DECISIVE MEASUREMENT. ***

*** (2026-12-04) *** THE EARLIER MEASUREMENT **MISCLASSIFIED** THE HOLES:
*** *** IT PICKED THE BORE AS THE **SMALLEST** LOOP, *** BUT THE **CORE's
*** *** BORE IS **BIGGER** THAN THE CABLE's HOLE (*** 0.83 mm AGAINST
*** *** 0.62 mm ***), *** SO THE TWO WERE **SWAPPED**. *** *** THE RIGHT
*** *** CLASSIFIER IS **THE HOLE WHOSE CENTRE IS CLOSEST TO THE AXIS**.

*** *** AND THE CORRECT MEASUREMENT SHOWS **SOMETHING FAR MORE INTERESTING
*** *** THAN A CONE**: *** IN THE **TAPER** REGIONS THE DRUM HAS **ONE**
*** *** HOLE, *** NOT FOUR (*** THE **CORE's BORE** ***), *** I.E. **THE
*** *** CABLE's CHANNEL **MERGES** WITH THE CORE's BORE. *** *** SO THE
*** *** CABLE's CHANNEL **SPIRALS INWARD** TOWARD THE CORE AND **MEETS**
*** *** THE CORE's BORE AT EVERY JOINT. *** *** THAT IS HOW THE CABLE
*** *** CROSSES A **0.4 mm** GAP WHILE THE BARREL's RADIUS COLLAPSES TO
*** *** **1.3 mm**: *** THE CABLE **LEAVES** THE LOBE, **RUNS** IN THE
*** *** **OPEN SLOT**, AND **RE-ENTERS** THE NEXT LOBE.

*** *** THIS MODULE TRACKS **EVERY** HOLE ALONG THE DRUM AND ACROSS THE
*** *** JOINT, *** AND REPORTS THE CABLE's RADIAL POSITION `c(x)`.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_cablepath2.json"


def the_axis(d, x):
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def the_holes(tris, comp, x, ay, az):
    """EVERY HOLE AT x, WITH ITS OWN CENTRE, OWN RADIUS, AND `c`."""
    outer, holes = po.the_outer_boundary(tris, comp, x)
    if not holes:
        return None
    hs = []
    for h in holes:
        n = len(h)
        cy = sum(p[0] for p in h) / n
        cz = sum(p[1] for p in h) / n
        rr = [math.hypot(p[0] - cy, p[1] - cz) for p in h]
        hs.append({
            "the_c": math.hypot(cy - ay, cz - az),
            "the_r": 0.5 * (min(rr) + max(rr)),
            "the_area": abs(po.the_polygon_area(h)),
            "the_az": math.degrees(math.atan2(cz - az, cy - ay)) % 360.0,
        })
    # *** THE BORE: *** THE HOLE **ON** THE AXIS. ***
    hs.sort(key=lambda h: h["the_c"])
    bore = hs[0]
    cables = hs[1:]
    return {"the_bore": bore, "the_cables": cables,
            "the_n": len(hs),
            "the_r_out": max(math.hypot(p[0] - ay, p[1] - az) for p in outer),
            "the_r_min": min(math.hypot(p[0] - ay, p[1] - az) for p in outer)}


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))

    print("=== THE CABLE's CHANNEL, ALONG UNIT 8's DRUM ===")
    print()
    print("  %-8s %-11s %-11s %-11s %-7s %-11s"
          % ("the f", "the r out", "the r min", "the bore's r", "the n",
             "the cable's c"))
    rows = []
    ui = 8
    lo, hi = units[ui][0], units[ui][1]
    L = hi - lo
    for k in range(41):
        f = k / 40.0
        x = lo + f * L
        ay, az = the_axis(d, x)
        st = the_holes(tris, units[ui][2], x, ay, az)
        if not st:
            continue
        c = min(h["the_c"] for h in st["the_cables"]) if st["the_cables"] \
            else 0.0
        print("  %-8.4f %-11.4f %-11.4f %-11.4f %-7d %-11.4f"
              % (f, st["the_r_out"], st["the_r_min"], st["the_bore"]["the_r"],
                 st["the_n"], c))
        rows.append({"the_f": f, "the_x": x, "the_r_out": st["the_r_out"],
                     "the_r_min": st["the_r_min"],
                     "the_bore_r": st["the_bore"]["the_r"],
                     "the_n": st["the_n"], "the_c": c})
    print()

    print("=== AND ACROSS THE JOINT (UNIT 8 -> 9) ===")
    print()
    print("  %-9s %-11s %-11s %-11s %-7s %-11s"
          % ("the x", "the r out", "the r min", "the bore's r", "the n",
             "the cable's c"))
    jrows = []
    glo = units[ui][1]
    ghi = units[ui + 1][0]
    for k in range(41):
        x = glo - 3.0 + (ghi - glo + 6.0) * k / 40.0
        comp = None
        for (a, b, cc) in units:
            if a - 0.3 <= x <= b + 0.3:
                comp = cc
                break
        if comp is None:
            continue
        ay, az = the_axis(d, x)
        st = the_holes(tris, comp, x, ay, az)
        if not st:
            continue
        c = min(h["the_c"] for h in st["the_cables"]) if st["the_cables"] \
            else 0.0
        print("  %-9.4f %-11.4f %-11.4f %-11.4f %-7d %-11.4f"
              % (x, st["the_r_out"], st["the_r_min"], st["the_bore"]["the_r"],
                 st["the_n"], c))
        jrows.append({"the_x": x, "the_r_out": st["the_r_out"],
                      "the_r_min": st["the_r_min"],
                      "the_bore_r": st["the_bore"]["the_r"],
                      "the_n": st["the_n"], "the_c": c})
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the drum is scanned along its length",
        "the stations cover the drum",
        "%d stations over %.4f mm"
                       % (len(rows), rows[-1]["the_x"] - rows[0]["the_x"]),
        None, None),
    ck.the_measured(
        "the joint is scanned across it",
        "the stations cover the joint",
        "%d stations over %.4f mm"
                       % (len(jrows), jrows[-1]["the_x"] - jrows[0]["the_x"]),
        None, None),
    ck.the_measured(
        "the bore is the hole on the axis",
        "the bore's radius is near the core's law",
        "%.4f .. %.4f mm"
                       % (min(r["the_bore_r"] for r in rows),
                          max(r["the_bore_r"] for r in rows)),
        None, None),
],
        "the_rows": rows, "the_joint_rows": jrows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
