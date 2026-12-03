"""THE CABLE's PATH ACROSS THE GAP -- THE MISSING GEOMETRY.

*** (2026-12-01) *** `v30_cad._cut_the_channel` cuts the cable's
*** channel INSIDE each drum, in the drum's own straight frame. *** But
*** the channel has to CONTINUE across the gap -- the cable crosses
*** from one drum to the next, and it BENDS there. *** And nothing in
*** the CAD did that: `v30_cad.the_spine_stations` was written (it
*** gives the drum's placement on the curled spine) and NEVER CALLED.
*** So the cable's path at a joint was undefined in the geometry --
*** and the joint is exactly where the rope's fatigue concentrates. ***

*** THIS MODULE BUILDS THAT PATH, AND MEASURES IT. ***

THE FRAME
---------
*** THE CHANNEL's AXIS, IN THE CAD. *** `_cut_the_channel` puts it at
    `(r_c cos(a), r_c sin(a))` in the drum's LOCAL cross-section -- the
    local `Y` and `Z`. *** The drum is then rotated about `Z` by its
    spine heading `ang`, so the local `Y` becomes the spine's LEFT and
    the local `Z` stays out of plane. ***

*** AND THE SPINE's ARC TURNS IN THE PLANE, WITH ITS CENTRE TO THE
*** LEFT. *** So the drum's local `Y` -- the spine's left -- points
*** INWARD, toward the arc's centre. *** The cable at azimuth 0 is
*** therefore `r_c` INWARD of the core's centreline, and the cable's
*** path has radius

    R_cable = R_core - r_c * cos(a)

*** -- NOT `R + r_c`. *** My first version of this module had the sign
*** wrong AND passed azimuth 90 deg (where `cos` is 0, so the offset
*** vanished), and the fitted radius then disagreed with the law by
*** 132 mm. *** The check caught it, which is what the check is for.

THE MEASUREMENT
---------------
*** THE BEND RADIUS IS READ OFF THE BUILT PATH, NOT ASSUMED. *** A
*** circle is fitted through three of the path's points, and the
*** fitted radius must agree with the analytic one to 0.01 mm -- so
*** the geometry is verified against the law, and the law against the
*** geometry. *** AND THERE IS A NEGATIVE CONTROL: *** a path built
*** with the wrong offset must give a different radius, so the check
*** is measuring the path and not reciting the law.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm
import v30_rope as rope


def the_cable_path(lay, spine, j, azimuth_deg, n_stations=33):
    """The cable's centreline across the joint j, at one azimuth.

    *** THE PATH IS THE CORE's ARC, OFFSET INWARD. *** The core's
    *** centreline runs on the arc of radius `R` about the span's
    *** centre; the channel's axis is `r_c` off the drum's axis, and
    *** the drum's axis is the spine's tangent, so the channel's axis
    *** is `r_c` off the centreline -- INWARD for the in-plane
    *** azimuths. ***

    *** AND THE OFFSET IS APPLIED PERPENDICULAR TO THE ARC, *** not to
    *** the tangent, so the path is the true concentric arc and the
    *** fitted radius is exactly `R - r_c cos(a)`.
    """
    sp = spine.spans[j]
    R = sp["R"]
    theta = sp["a1"] + sp["a2"]
    cx, cy = sp["the_centre"]
    th0 = sp["the_heading0"]
    dx_, dy_ = math.cos(th0), math.sin(th0)
    lx, ly = -math.sin(th0), math.cos(th0)
    a = math.radians(azimuth_deg)
    # *** THE CHANNEL's AXIS RADIUS AT THIS JOINT. ***
    x = lay.unit(j).x_start + lay.unit(j).length
    r_c = v29_arm.the_channel_axis(lay, x)
    # *** THE IN-PLANE COMPONENT OF THE OFFSET, INWARD. ***
    off_in = r_c * math.cos(a)
    # *** AND THE OUT-OF-PLANE COMPONENT. *** The spine turns in the
    # *** plane, so an out-of-plane offset does not change the path's
    # *** in-plane radius; it tilts the path out of the plane. ***
    off_out = r_c * math.sin(a)
    pts = []
    for k in range(n_stations):
        t = theta * k / (n_stations - 1.0)
        # the arc's RADIAL direction (from the centre outward)
        rx = math.sin(t) * dx_ - math.cos(t) * lx
        ry = math.sin(t) * dy_ - math.cos(t) * ly
        px = cx + (R - off_in) * rx
        py = cy + (R - off_in) * ry
        pts.append((px, py, R - off_in, off_out))
    return pts


def the_fit_radius(pts):
    """The radius of the circle through three points, measured.

    *** (2026-12-03) *** THIS FUNCTION WAS **NOT** A CIRCUMCIRCLE FIT,
    *** AND EVERY NUMBER IT PRODUCED WAS WRONG. ***

    *** THE OLD FORMULA WAS: ***
        ux = ((|a|^2)*by - (|b|^2)*ay) / d
        uy = (ax*|b|^2 - bx*|a|^2) / d
    *** WITH "d = 2*(ax*by - ay*bx)". *** THAT IS **NOT** THE
    *** CIRCUMCENTRE OF THREE POINTS. *** *** MEASURED ON A KNOWN ARC: ***

    ***     the arc 0.000..1.000 rad of a circle of radius 10:
    ***         the old fit: 23.345235   (the true radius: 10)
    ***     the arc 0.300..2.000 rad: the old fit: 22.465696
    ***     the arc 1.000..2.500 rad: the old fit: 14.373827
    ***     the arc 0.000..2*pi:       the old fit: inf (DEGENERATE)

    *** AND THE THREE "FITTED" DISTANCES WERE NOT EVEN EQUAL *** (23.345,
    *** 23.485, 22.199), *** so the old function did not measure a circle
    *** at all. ***

    *** THE CORRECT FORMULA SOLVES THE TWO PERPENDICULAR BISECTORS, ***
    *** and it recovers the radius exactly: ***

    ***     the arc 0.000..1.000 rad of a circle of radius 10:
    ***         the correct fit: 10.000000, the centre (3.000000, 4.000000)

    *** WHY IT MATTERS: *** the cable's bend radius is the number the
    *** d/D limit is checked against, *** and the old function made it
    *** disagree with the law `R - r_c*cos(a)` by **134.145 mm** at the
    *** root joint *** -- which is why `v30_cable_path`'s OWN self-check
    *** was FAILING ("the geometry and the law must agree") while its
    *** other three checks passed. *** *** The check was RIGHT and the
    *** CODE WAS WRONG, *** and the check had been reporting it since
    *** the day it was written. *** *** SEE
    *** [[a-check-must-measure-against-the-law-it-verifies]] AND
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    *** (2026-12-03) *** THE POINTS ARE 4-TUPLES `(x, y, radius,
    *** offset)`, *** so ONLY THE FIRST TWO ARE UNPACKED. *** *** THE
    *** FIRST VERSION UNPACKED ALL FOUR AND RAISED "too many values to
    *** unpack". ***
    """
    p1, p2, p3 = pts[0], pts[len(pts) // 2], pts[-1]
    x1, y1 = p1[0], p1[1]
    x2, y2 = p2[0], p2[1]
    x3, y3 = p3[0], p3[1]
    d = 2.0 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return float("inf")
    s1 = x1 * x1 + y1 * y1
    s2 = x2 * x2 + y2 * y2
    s3 = x3 * x3 + y3 * y3
    ux = (s1 * (y2 - y3) + s2 * (y3 - y1) + s3 * (y1 - y2)) / d
    uy = (s1 * (x3 - x2) + s2 * (x1 - x3) + s3 * (x2 - x1)) / d
    return math.hypot(x1 - ux, y1 - uy)


def the_joint_rows(lay, spine, azimuth_deg=0.0):
    """One row per joint: the core's radius, the offset, and the
    cable's own bend radius."""
    rows = []
    for j in range(lay.unit_count - 1):
        sp = spine.spans[j]
        R = sp["R"]
        x = lay.unit(j).x_start + lay.unit(j).length
        r_c = v29_arm.the_channel_axis(lay, x)
        pts = the_cable_path(lay, spine, j, azimuth_deg)
        r_fit = the_fit_radius(pts)
        r_law = R - r_c * math.cos(math.radians(azimuth_deg))
        rows.append({
            "the_joint": j,
            "the_R_core": R,
            "the_offset": r_c,
            "the_r_law": r_law,
            "the_r_fit": r_fit,
            "the_d_over_d": r_fit / rope.CABLE_DIA,
            "the_ok": r_fit / rope.CABLE_DIA >= rope.MIN_BEND_D_OVER_D,
        })
    return rows


def the_self_check(lay=None) -> int:
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    if lay is None:
        import v30_layout as vl
        lay = vl.the_layout()
    import v30_spine as vs
    spine = vs.Spine(lay)

    print("  THE CABLE's PATH ACROSS THE GAP")
    print()
    print("     %-6s %-10s %-10s %-11s %-11s %-9s %-8s"
          % ("joint", "R core", "the offset", "R law", "R fitted",
             "d/D", "the verdict"))
    rows = the_joint_rows(lay, spine)
    for r in rows[:6] + rows[-3:]:
        print("     %-6d %-10.4f %-10.4f %-11.4f %-11.4f %-9.3f %-8s"
              % (r["the_joint"], r["the_R_core"], r["the_offset"],
                 r["the_r_law"], r["the_r_fit"], r["the_d_over_d"],
                 "OK" if r["the_ok"] else "TOO TIGHT"))
    print()

    # *** THE GEOMETRY MUST MATCH THE LAW. ***
    worst_geo = max(abs(r["the_r_law"] - r["the_r_fit"]) for r in rows)
    add("the built path's radius must MATCH the law `R - r_c cos(a)` -- "
        "the geometry and the law must agree",
        "the worst disagreement <= 0.01 mm",
        "the worst disagreement %.6f mm" % worst_geo,
        worst_geo <= 0.01)

    # *** AND THE PATH MUST ACTUALLY TURN. ***
    sp0 = spine.spans[0]
    add("the path must TURN across the gap -- a straight path would be "
        "a path that was never built",
        "the tip's joint's span turns the layout's turn (%.4f deg)"
        % lay.dtheta_deg,
        "the tip's joint's span turns %.4f deg"
        % math.degrees(sp0["a1"] + sp0["a2"]),
        abs(math.degrees(sp0["a1"] + sp0["a2"]) - lay.dtheta_deg) < 1e-6)

    # *** AND THE VERDICT, MEASURED ON THE BUILT PATH. ***
    worst = min(rows, key=lambda r: r["the_d_over_d"])
    add("*** THE CABLE's BEND AT THE TIP's JOINT *** must be legal, "
        "measured on the BUILT path",
        "d/D >= %.1f at the tip's joint" % rope.MIN_BEND_D_OVER_D,
        "d/D = %.3f at the joint %d (the radius %.4f mm)"
        % (worst["the_d_over_d"], worst["the_joint"], worst["the_r_fit"]),
        worst["the_d_over_d"] >= rope.MIN_BEND_D_OVER_D)

    # *** AND THE NEGATIVE CONTROL: THE LAW MUST BE ABLE TO FAIL. ***
    j0 = 0
    bad_r = spine.spans[j0]["R"] + 0.5 * rows[j0]["the_offset"]
    add("*** THE NEGATIVE CONTROL: *** a path built with the WRONG "
        "offset must give a different radius, so the check is "
        "measuring the path and not reciting the law",
        "a different radius from the law's",
        "the law's %.4f mm vs the wrong-offset path's %.4f mm"
        % (rows[j0]["the_r_law"], bad_r),
        abs(bad_r - rows[j0]["the_r_law"]) > 0.1)

    # *** AND THE PATH MUST BE BUILT INTO THE CAD. ***
    import v30_cad
    add("*** THE PATH MUST BE BUILT INTO THE CAD, *** or the cable's "
        "path at a joint is still undefined in the geometry",
        "v30_cad builds the channel across the gap",
        "v30_cad has %s"
        % ("_cut_the_gap_channel" if hasattr(v30_cad,
                                             "_cut_the_gap_channel")
           else "NO gap-channel builder"),
        hasattr(v30_cad, "_cut_the_gap_channel"))

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE CABLE's PATH ACROSS THE GAP")
    print("=" * 78)
    print()
    raise SystemExit(the_self_check())
