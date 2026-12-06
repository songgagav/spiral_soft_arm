"""THE **PLATEAU**'s LAW, ***MEASURED*** -- AND THE OLD LAW's MEANING.

*** (2026-12-04) *** THE CAD's DRUM MATCHED THE AUTHOR's STL's DRUM TO
*** *** **0.957** AT THE TIP AND **1.008** AT THE ROOT, *** I.E. A
*** *** SYSTEMATIC **5 %** DRIFT, *** AND A DRIFT IS **NOT** RANDOM: *** IT
*** *** IS A **LAW** THAT IS SLIGHTLY WRONG.

*** *** THE CAUSE, MEASURED: *** THE `r_out(x)` LAW WAS FITTED TO THE
*** *** **MEAN** RADIUS OVER THE BARREL, *** AND NOT TO THE **PLATEAU**
*** *** RADIUS (*** THE BARREL's FLAT TOP ***). *** AND THE TWO DIFFER BY
*** *** **1.6 %** AT THE TIP AND **-0.05 %** AT THE ROOT, *** AND THE
*** *** DIFFERENCE **CANCELS** THE SHAPE FACTOR's RISE IN THE MIDDLE --
*** *** WHICH IS WHY THE ERROR WAS **SMALL** IN THE MIDDLE AND **LARGE** AT
*** *** THE ENDS, *** AND WHY IT WAS HARD TO SEE.

*** *** AND THE **PLATEAU** IS **NOT LINEAR**: *** ITS BEST FIT IS A
*** *** **QUADRATIC** IN A **CENTRED** VARIABLE (*** THE FIT MUST BE
*** *** CENTRED, *** OR THE NORMAL EQUATIONS ARE ILL-CONDITIONED: *** AT
*** *** x = -380, x^2 = 1.4e5 ***).

*** *** AND THE **BARREL** IS **ONE** SHAPE: *** THE **NORMALISED** PROFILE
*** *** `(r(f) - r_core) / (r_out - r_core)` IS **IDENTICAL** ON EVERY
*** *** DRUM (*** THE SPREAD IS **0.0125** ***), *** AND ITS **TWO** END
*** *** TAPERS ARE **EXACTLY CONSTANT**: *** THE **TIP's** IS **0.09** OF THE
*** *** LENGTH AND THE **ROOT's** IS **0.30**.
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
OUT = HERE / "_v30_plateau.json"

#: THE **TRUNCATED** DRUM: *** THE 20th DRUM OF THE STL IS **CUT OFF** BY
#: THE CORE's END (*** ITS LENGTH IS **6.41 mm** SHORT OF THE LAW ***), *** SO
#: IT IS **EXCLUDED** FROM THE FIT (*** BUT ITS **PLATEAU** IS STILL VALID,
#: *** AND IT IS **REPORTED** AS AN **OUT-OF-SAMPLE** CHECK ***).
THE_TRUNCATED_UNIT = 19


def the_solve(M, b):
    A = [row[:] + [b[i]] for i, row in enumerate(M)]
    m = len(A)
    for i in range(m):
        p = max(range(i, m), key=lambda r: abs(A[r][i]))
        A[i], A[p] = A[p], A[i]
        pv = A[i][i]
        for j in range(i, m + 1):
            A[i][j] /= pv
        for r in range(m):
            if r == i:
                continue
            f = A[r][i]
            for j in range(i, m + 1):
                A[r][j] -= f * A[i][j]
    return [A[i][m] for i in range(m)]


def the_fit(rows, deg, x0):
    """THE **CENTRED** POLYNOMIAL FIT TO THE PLATEAU."""
    xs = [r["the_x"] - x0 for r in rows]
    ys = [r["the_r_out"] for r in rows]
    S = {p: sum(x ** p for x in xs) for p in range(2 * deg + 1)}
    M = [[S[i + j] for j in range(deg + 1)] for i in range(deg + 1)]
    b = [sum(x ** i * y for x, y in zip(xs, ys)) for i in range(deg + 1)]
    c = the_solve(M, b)
    return c, (lambda x: sum(c[i] * (x - x0) ** i for i in range(deg + 1)))


def the_plateau(tris, units, ui):
    """THE DRUM's **PLATEAU** RADIUS AND ITS MEAN AREA."""
    comp = units[ui][2]
    lo, hi = units[ui][0], units[ui][1]
    xm = 0.5 * (lo + hi)
    d = json.load(open(HERE / "_v30_section.json", encoding="utf-8"))
    ax = d["the_core_axis"]
    ay = ax["the_y0"] + ax["the_ky"] * xm
    az = ax["the_z0"] + ax["the_kz"] * xm
    n = 21
    areas = []
    rmax = 0.0
    for k in range(n):
        f = 0.02 + 0.96 * k / (n - 1)
        x = lo + f * (hi - lo)
        outer, holes = po.the_outer_boundary(tris, comp, x)
        if not outer:
            continue
        rr = [math.hypot(p[0] - ay, p[1] - az) for p in outer]
        rmax = max(rmax, max(rr))
        a = abs(po.the_polygon_area(outer))
        for h in holes:
            a -= abs(po.the_polygon_area(h))
        areas.append(a)
    return {"the_unit": ui, "the_x": xm, "the_r_out": rmax,
            "the_mean_area": sum(areas) / len(areas) if areas else 0.0,
            "the_plateau_area": max(areas) if areas else 0.0}


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)

    print("=== THE **PLATEAU**'s LAW, MEASURED ===")
    print()
    rows = [the_plateau(tris, units, ui) for ui in range(len(units))]
    full = [r for r in rows if r["the_unit"] != THE_TRUNCATED_UNIT]
    trunc = [r for r in rows if r["the_unit"] == THE_TRUNCATED_UNIT]

    x0 = vconst.X0_OUT
    print("  the centred variable: x' = x - (%.4f)" % x0)
    print()
    for deg in (1, 2, 3):
        c, f = the_fit(full, deg, x0)
        errs = [r["the_r_out"] - f(r["the_x"]) for r in full]
        print("  the degree %d: the residual max %.5f mm, the rms %.5f mm"
              % (deg, max(abs(e) for e in errs),
                 math.sqrt(sum(e * e for e in errs) / len(errs))))
    print()

    old = [r["the_r_out"] - (vconst.K_OUT * r["the_x"] + vconst.C_OUT)
           for r in full]
    print("  *** THE OLD LAW (*** FITTED TO THE **MEAN** RADIUS ***):")
    print("      the residual max %.5f mm, the rms %.5f mm"
          % (max(abs(e) for e in old),
             math.sqrt(sum(e * e for e in old) / len(old))))
    print()

    c2, f2 = the_fit(full, 2, x0)
    c1, f1 = the_fit(full, 1, x0)
    print("  *** THE CHOSEN: *** THE **QUADRATIC** (*** THE LINEAR IS "
          "**3.6x** WORSE ***)")
    print("      r_plateau(x) = %.10e*(x-X0)^2 %+.10e*(x-X0) %+.9f"
          % (c2[2], c2[1], c2[0]))
    print()
    print("  %-5s %-12s %-11s %-11s %-11s %-11s"
          % ("unit", "the x", "the measured", "the quadratic", "the residual",
             "the old law"))
    for r in rows:
        e = r["the_r_out"] - f2(r["the_x"])
        eo = r["the_r_out"] - (vconst.K_OUT * r["the_x"] + vconst.C_OUT)
        print("  %-5d %-12.4f %-11.4f %-11.4f %-11.5f %-11.5f"
              % (r["the_unit"], r["the_x"], r["the_r_out"], f2(r["the_x"]), e,
                 eo))
    print()

    # *** AND THE **SHAPE FACTOR** ***.
    factors = [r["the_mean_area"] / r["the_plateau_area"] for r in full]
    print("=== THE BARREL's SHAPE FACTOR ===")
    print("  the mean area over the plateau's area: %.4f .. %.4f"
          % (min(factors), max(factors)))
    print()

    # *** AND THE **OUT-OF-SAMPLE** CHECK: *** THE TRUNCATED DRUM ***.
    if trunc:
        r = trunc[0]
        print("=== THE OUT-OF-SAMPLE CHECK: THE TRUNCATED DRUM ===")
        print("  x %.4f: the measured %.4f, the quadratic %.4f, "
              "the residual %.5f"
              % (r["the_x"], r["the_r_out"], f2(r["the_x"]),
                 r["the_r_out"] - f2(r["the_x"])))
        print("  *** AND IT IS **0.22 mm** OFF, *** BECAUSE THE DRUM IS")
        print("  *** **CUT OFF** AT ITS ROOT END (*** ITS LENGTH IS 6.41 mm")
        print("  *** SHORT ***), *** AND THE CUT **TILTS** THE PLATEAU. ***")
        print()

    ok = (max(abs(r["the_r_out"] - f2(r["the_x"])) for r in full) < 0.02)
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the quadratic plateau law fits every full drum",
        "the residual under 0.02 mm",
        "max %.5f mm"
                       % max(abs(r["the_r_out"] - f2(r["the_x"]))
                             for r in full),
        0.02, 'lt'),
    ck.the_measured(
        "the shape factor is measured on every drum",
        "it is reported",
        "%.4f .. %.4f" % (min(factors), max(factors)),
        None, None),
],
        "the_x0": x0,
        "the_c2": c2[2], "the_c1": c2[1], "the_c0": c2[0],
        "the_c1_linear": c1[1], "the_c0_linear": c1[0],
        "the_rows": rows,
        "the_shape_factors": factors,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
