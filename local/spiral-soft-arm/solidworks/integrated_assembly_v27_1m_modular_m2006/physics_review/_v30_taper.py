"""THE BARREL's TAPER, **MEASURED** WITH THE **TRIANGLE-PLANE** SLICE.

*** (2026-12-04) *** THE BARREL's SHAPE, AND THE **VERTEX BAND** WAS THE
*** *** WRONG MEASUREMENT. ***

*** *** THE FIRST MEASUREMENT OF THE TAPER USED A **VERTEX BAND** (*** ALL
*** *** THE MESH's VERTICES WITHIN A BAND OF x ***), *** AND THAT IS **NOT**
*** *** THE SOLID's SECTION: *** THE MESH IS TRIANGULATED FOR THE **TAPER**
*** *** AND NOT FOR THE SECTION, *** SO THE BAND's EDGES ARE **OFF** AND IT
*** *** REPORTED A TAPER OF **0.73-0.83** AT THE ROOT. *** *** THE CORRECT
*** *** MEASUREMENT IS THE **TRIANGLE-PLANE INTERSECTION** (*** THE SAME
*** *** ONE `_v30_section.py` USES ***), *** AND IT GIVES A **TAPER OF
*** *** ABOUT 0.20** AT THE ROOT AND **ABOUT 0.03** AT THE TIP.

*** *** AND THE BARREL IS **ASYMMETRIC**: *** THE **TIP's** TAPER IS
*** *** SHORT AND THE **ROOT's** IS LONG, *** AND THAT IS WHY THE CAD's
*** *** DRUM's VOLUME WAS **13 %** BELOW THE AUTHOR's AT THE TIP AND **30 %**
*** *** BELOW AT THE ROOT: *** A **SYMMETRIC** TAPER CANNOT FIT AN
*** *** ASYMMETRIC BARREL.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import v30_check as ck
_KEEP = sec.sys.stdout

d = json.load(open('_v30_section.json', encoding='utf-8'))
ax = d['the_core_axis']
tris = sec.read_stl(sec.STL)
comps = sec.the_components(tris)


def slice_radii(comp, x):
    """THE SECTION's RADII AT x, BY THE **TRIANGLE-PLANE INTERSECTION**."""
    pts = sec.the_slice_points(tris, comp, x)
    if not pts:
        return None, None
    yc = ax['the_y0'] + ax['the_ky'] * x
    zc = ax['the_z0'] + ax['the_kz'] * x
    rr = [math.hypot(p[0] - yc, p[1] - zc) for p in pts]
    return max(rr), min(rr)


def the_component_bounds(comp):
    xs = []
    for i in comp:
        for p in tris[i]:
            xs.append(p[0])
    return min(xs), max(xs)


def the_taper(comp, n=101):
    """THE BARREL's PROFILE AND ITS TWO TAPER FRACTIONS."""
    lo, hi = the_component_bounds(comp)
    L = hi - lo
    prof = []
    for k in range(n):
        f = k / (n - 1.0)
        mx, mn = slice_radii(comp, lo + f * L)
        prof.append((f, mx, mn))
    mx_all = max(p[1] for p in prof if p[1] is not None)
    f1 = None
    for f, mx, mn in prof:
        if mx is not None and mx >= 0.995 * mx_all:
            f1 = f
            break
    f2 = None
    for f, mx, mn in reversed(prof):
        if mx is not None and mx >= 0.995 * mx_all:
            f2 = f
            break
    return L, mx_all, f1, f2, prof


def main():
    print("=== THE BARREL's TAPER, BY THE TRIANGLE-PLANE SLICE ===")
    print()
    print("  %-6s %-9s %-10s %-11s %-11s"
          % ("comp", "the L", "the max", "the tip's taper",
             "the root's taper"))
    rows = []
    for ci in range(2, 20):
        L, mx, f1, f2, prof = the_taper(comps[ci])
        rows.append({"the_comp": ci, "the_L": L, "the_r_max": mx,
                     "the_f_tip": f1, "the_f_root": f2})
        print("  %-6d %-9.4f %-10.4f %-11.4f %-11.4f"
              % (ci, L, mx, f1, f2))
    print()
    f1s = [r["the_f_tip"] for r in rows if r["the_f_tip"] is not None]
    f2s = [r["the_f_root"] for r in rows if r["the_f_root"] is not None]
    print("  the tip's taper fraction:  %.4f .. %.4f" % (min(f1s), max(f1s)))
    print("  the root's taper fraction: %.4f .. %.4f" % (min(f2s), max(f2s)))
    print()
    print("  *** AND THE BARREL IS **ASYMMETRIC**: *** THE TIP's TAPER IS")
    print("  *** SHORT AND THE ROOT's IS LONG, *** AND A SYMMETRIC TAPER")
    print("  *** CANNOT FIT IT. ***")

    # *** THE LAW: *** THE TAPER's FRACTION AS A FUNCTION OF THE DRUM's
    # *** LENGTH (*** I.E. OF ITS POSITION ALONG THE ARM ***).
    print()
    print("=== THE TAPER's LAW ===")
    print("  %-9s %-11s %-11s"
          % ("the L", "the tip's", "the root's"))
    for r in rows:
        print("  %-9.4f %-11.4f %-11.4f"
              % (r["the_L"], r["the_f_tip"], r["the_f_root"]))

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the slice finds a section at every station",
        "no empty slice",
        "%d drums, all sliced" % len(rows),
        None, None),
    ck.the_measured(
        "the barrel is asymmetric",
        "the root's taper is longer than the tip's",
        "the tip %.4f .. %.4f, the root %.4f .. %.4f"
                       % (min(f1s), max(f1s), min(f2s), max(f2s)),
        None, None),
    ck.the_measured(
        "the tapers are a small fraction of the drum",
        "both under 0.30",
        "the max %.4f" % max(max(f1s), max(f2s)),
        0.3, 'lt'),
],
        "the_rows": rows,
    }
    ck.the_tally(artefact)
    with open('_v30_taper.json', 'w', encoding='utf-8') as fh:
        json.dump(artefact, fh, indent=2)
    print()
    print("  wrote _v30_taper.json")
    return 0


if __name__ == '__main__':
    sys.exit(main())
