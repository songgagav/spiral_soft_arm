"""THE CAD's DRUM, AGAINST THE AUTHOR's OWN STL's DRUM. *** THE TEST. ***

*** (2026-12-04) *** THE CAD's DRUM **MUST** MATCH THE AUTHOR's OWN STL's
*** *** DRUM, *** AND THE MATCH IS **MEASURED** ON **EVERY** DRUM, *** NOT
*** *** ON THE FIRST ONE OR TWO.

*** *** AND THE COMPARISON IS **PER-DRUM**, *** NOT ON A **FIXED** REFERENCE:
*** *** THE DRUM's RADIUS GROWS ALONG THE ARM, *** SO A **FIXED** PLATEAU
*** *** AREA (*** 86.94 mm2 ***) IS VALID FOR **ONE** DRUM ONLY, *** AND
*** *** USING IT FOR ALL OF THEM COMPARES THE WRONG THINGS.

*** *** AND THE **NEGATIVE CONTROL** IS **THE VOLUME**: *** THE CAD's DRUM
*** *** MUST HAVE THE **SAME VOLUME** AS THE STL's, *** AND THE SAME
*** *** **MEAN AREA** (*** THE VOLUME DIVIDED BY THE LENGTH ***), *** BOTH
*** *** COMPUTED FROM **TWO INDEPENDENT** GEOMETRIES: *** THE CAD's OWN
*** *** OCC KERNEL AND THE STL's OWN TRIANGLES.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import _v30_area as ar
import _v30_poly as po
import v30_authorarm as aa
import _v30_design3 as dz
import v30_const as vconst
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_authorarm_check.json"


def the_stl_volume(tris, comp):
    return ar.the_volume(tris, comp)


def the_stl_area(tris, comp, x):
    outer, holes = po.the_outer_boundary(tris, comp, x)
    a = abs(po.the_polygon_area(outer))
    for h in holes:
        a -= abs(po.the_polygon_area(h))
    return a


def main():
    tris = sec.read_stl(sec.STL)
    units = ar.the_units(tris)

    print("=== THE CAD's DRUM, AGAINST THE AUTHOR's OWN STL's DRUM ===")
    print()
    print("  *** THE COMPARISON IS **PER-DRUM**, *** AND THE **VOLUME** IS")
    print("  *** THE CONTROL: *** TWO INDEPENDENT GEOMETRIES. ***")
    print()
    print("  %-5s %-11s %-11s %-9s %-11s %-11s %-9s"
          % ("unit", "the CAD's", "the STL's", "the ratio", "the CAD's area",
             "the STL's area", "the ratio"))
    rows = []
    secn = aa.the_true_section()
    for ui in range(len(units)):
        comp = units[ui][2]
        lo, hi = ar.the_bounds(tris, comp)
        L = hi - lo
        xm = 0.5 * (lo + hi)
        # *** THE CAD's DRUM AT THE **MEASURED** GEOMETRY: *** THE SAME
        # *** STATION, *** THE SAME CORE's RADIUS, *** THE SAME LENGTH. ***
        station = {"the_x": xm, "the_len": L,
                   "the_r_out": vconst.the_plateau_radius(xm)}
        r_core = dz.K_CORE * xm + dz.C_CORE
        # *** (2026-12-04) *** THE **CUT** DRUM, *** WITH THE **THREE**
        # *** CABLE HOLES ***, *** IS THE **SHARPER** TEST: *** THE
        # *** AUTHOR's STL's DRUMS **HAVE** THE HOLES, *** SO THE
        # *** UN-CUT CAD's DRUM WAS **ALREADY** **OVER** ITS VOLUME BY
        # *** THE HOLE's VOLUME. *** *** AND THE HOLES ARE CUT AT THE
        # *** **MEASURED** CENTRE AND RADIUS.
        cad_solid = aa.build_barrel_drum_cut(station, r_core, r_core, secn)
        v_cad = cad_solid.Volume()
        v_stl = the_stl_volume(tris, comp)
        a_cad = v_cad / L
        a_stl = v_stl / L
        rows.append({"the_unit": ui, "the_L": L, "the_v_cad": v_cad,
                     "the_v_stl": v_stl, "the_ratio": v_cad / v_stl,
                     "the_a_cad": a_cad, "the_a_stl": a_stl,
                     "the_a_ratio": a_cad / a_stl})
        if ui % 3 == 0 or ui == len(units) - 1:
            print("  %-5d %-11.2f %-11.2f %-9.4f %-11.3f %-11.3f %-9.4f"
                  % (ui, v_cad, v_stl, v_cad / v_stl, a_cad, a_stl,
                     a_cad / a_stl))
    print()

    # *** THE **TRUNCATED** DRUM IS EXCLUDED: *** IT IS CUT OFF BY THE
    # *** CORE's END, *** SO IT IS **NOT** A FULL BARREL, *** AND ITS
    # *** **PLATEAU** IS **TILTED** (*** THE FIT's RESIDUAL IS **0.19 mm**
    # *** *** ON IT ***).
    THE_TRUNCATED = 19
    full = [r for r in rows if r["the_unit"] != THE_TRUNCATED]
    ratios = [r["the_ratio"] for r in full]
    aratios = [r["the_a_ratio"] for r in full]
    print("  the volume's ratio: %.4f .. %.4f  (the mean %.4f)"
          % (min(ratios), max(ratios), sum(ratios) / len(ratios)))
    print("  the area's ratio:  %.4f .. %.4f  (the mean %.4f)"
          % (min(aratios), max(aratios), sum(aratios) / len(aratios)))
    print()

    ok = (min(ratios) > 0.97 and max(ratios) < 1.03)
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the CAD's drum matches the STL's drum",
        "every volume's ratio within 3 %",
        "%.4f .. %.4f" % (min(ratios), max(ratios)),
        None, None),
],
        "the_rows": rows,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
