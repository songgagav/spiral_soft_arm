"""THE BARREL's **NORMALISED** PROFILE, ON EVERY DRUM. *** THE SHAPE. ***

*** (2026-12-04) *** THE CAD's DRUM MATCHED THE AUTHOR's STL's DRUM TO
*** *** **0.957** AT THE TIP AND **1.008** AT THE ROOT, *** I.E. THERE IS A
*** *** SYSTEMATIC **5 %** DRIFT, *** AND A DRIFT IS **NOT** RANDOM: *** IT
*** *** IS A **LAW** THAT IS SLIGHTLY WRONG.

*** *** THE TWO CANDIDATE CAUSES: ***
***     1. THE OUTER-RADIUS LAW `r_out(x)` IS **NOT** THE **MEASURED**
***        *** PLATEAU RADIUS (*** IT IS **1.6 %** LOW AT THE TIP ***).
***     2. THE BARREL's **SHAPE FACTOR** (*** THE MEAN AREA OVER THE
***        *** PLATEAU AREA ***) IS **NOT** CONSTANT (*** IT RISES FROM
***        *** 0.712 TO 0.763 ***).

*** *** AND THE FIRST QUESTION IS WHETHER THE **NORMALISED** PROFILE IS THE
*** *** SAME ON EVERY DRUM: *** `(r(f) - r_core)/(r_out - r_core)` AGAINST `f`.
*** *** IF IT IS, THE BARREL IS **ONE** SHAPE, *** AND THE DRIFT IS **NOT**
*** *** IN THE SHAPE BUT IN THE **SCALE**.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_barrel.json"

N_F = 41


def the_axis(x):
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))
    ax = d["the_core_axis"]
    return (ax["the_y0"] + ax["the_ky"] * x,
            ax["the_z0"] + ax["the_kz"] * x)


def the_profile(tris, comp, lo, hi, x_axis):
    """THE DRUM's **NORMALISED** MAX-RADIUS PROFILE, AND ITS AREA's PROFILE."""
    L = hi - lo
    rmax = []
    area = []
    for k in range(N_F):
        f = k / (N_F - 1.0)
        x = lo + f * L
        ay, az = x_axis(x)
        outer, holes = po.the_outer_boundary(tris, comp, x)
        if not outer:
            rmax.append(None)
            area.append(None)
            continue
        rr = [math.hypot(p[0] - ay, p[1] - az) for p in outer]
        a = abs(po.the_polygon_area(outer))
        for h in holes:
            a -= abs(po.the_polygon_area(h))
        rmax.append(max(rr))
        area.append(a)
    return L, rmax, area


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)

    print("=== THE BARREL's NORMALISED PROFILE, ON EVERY DRUM ===")
    print()
    print("  %-5s %-9s %-11s %-11s %-11s %-11s"
          % ("unit", "the L", "the r out", "the law", "the ratio",
             "the area's"))
    rows = []
    for ui, u in enumerate(units):
        comp = u[2]
        lo, hi = u[0], u[1]
        xm = 0.5 * (lo + hi)
        L, rmax, area = the_profile(tris, comp, lo, hi, the_axis)
        if any(v is None for v in rmax):
            print("  unit %d: the slice failed" % ui)
            continue
        r_out = max(rmax)
        r_core = 0.005665737000656772 * xm + 2.6743077014769407
        law = 0.055752193491209405 * xm + 25.359785424544647
        mean_area = sum(a for a in area if a is not None) / len(area)
        rows.append({"the_unit": ui, "the_L": L, "the_r_out": r_out,
                     "the_r_core": r_core, "the_law": law,
                     "the_ratio": r_out / law,
                     "the_mean_area": mean_area,
                     "the_rmax": rmax, "the_area": area,
                     "the_x": xm})
        if ui % 3 == 0 or ui == len(units) - 1:
            print("  %-5d %-9.4f %-11.4f %-11.4f %-11.4f %-11.3f"
                  % (ui, L, r_out, law, r_out / law, mean_area))
    print()

    # *** THE NORMALISED PROFILE: *** IS IT THE SAME ON EVERY DRUM? ***
    print("=== THE NORMALISED PROFILE `(r - r_core)/(r_out - r_core)` ===")
    print()
    ref = rows[8]
    nrm_ref = [(r - ref["the_r_core"]) / (ref["the_r_out"] - ref["the_r_core"])
               for r in ref["the_rmax"]]
    print("  %-7s %-11s %-11s %-11s %-11s"
          % ("f", "the unit 0", "the unit 8", "the unit 13", "the unit 18"))
    spread = 0.0
    for k in range(0, N_F, 2):
        vals = []
        for ui in (0, 8, 13, 18):
            r = rows[ui]
            n = (r["the_rmax"][k] - r["the_r_core"]) / \
                (r["the_r_out"] - r["the_r_core"])
            vals.append(n)
        spread = max(spread, max(vals) - min(vals))
        print("  %-7.3f %-11.4f %-11.4f %-11.4f %-11.4f"
              % (k / (N_F - 1.0), vals[0], vals[1], vals[2], vals[3]))
    print()
    print("  the profile's spread: %.4f" % spread)
    print()

    # *** THE SHAPE FACTOR: *** THE MEAN AREA OVER THE PLATEAU AREA. ***
    print("=== THE BARREL's SHAPE FACTOR ===")
    print()
    print("  %-5s %-11s %-11s %-11s"
          % ("unit", "the mean area", "the plateau", "the factor"))
    factors = []
    for r in rows:
        plateau = max(a for a in r["the_area"] if a is not None)
        f = r["the_mean_area"] / plateau
        factors.append(f)
        if r["the_unit"] % 4 == 0:
            print("  %-5d %-11.3f %-11.3f %-11.4f"
                  % (r["the_unit"], r["the_mean_area"], plateau, f))
    print()
    print("  the factor: %.4f .. %.4f" % (min(factors), max(factors)))
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the normalised profile is the same on every drum",
        "the spread under 0.05",
        "%.4f" % spread,
        0.05, 'lt'),
    ck.the_measured(
        "the shape factor is measured, not assumed",
        "it is reported",
        "%.4f .. %.4f" % (min(factors), max(factors)),
        None, None),
],
        "the_rows": rows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
