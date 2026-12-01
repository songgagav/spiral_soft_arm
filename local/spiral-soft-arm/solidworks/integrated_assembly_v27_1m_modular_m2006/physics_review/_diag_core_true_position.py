"""WHERE IS THE CORE, REALLY? -- THE DIRECT MEASUREMENT.

*** (2026-12-01) *** THE DRUM 50 SPLITS because the V30's bore (38.95
*** mm) is larger than the drum's own profile at its root end (15.59
*** mm). *** And the reason is a DISAGREEMENT BETWEEN TWO MODELS: ***

*** THE V30's MODEL: *** the core's departure from the drum's axis is
*** `sag = R*(1 - cos(a1))`, and the bore is `r_core + sag + CLEAR` over
*** the WHOLE drum -- so at the drum's ROOT-ward end the bore is 38.95
*** mm, 24.2 mm of which is the departure.

*** THE LAYOUT's MODEL: *** the bore is piecewise-constant per unit and
*** at the drum 50's root-ward end it reads **15.29 mm** -- the ROOT
*** drum's bore -- so the layout sized the profile for a bore of
*** 15.29 + END_WALL = 15.59, and the profile necks down to exactly
*** that.

*** *** SO ONE OF THE TWO IS WRONG, AND THIS MEASURES WHICH. *** The
*** core's centreline is DETERMINED by the geometry: it is bonded to
*** every drum's axis at that drum's tip-ward face, and it runs from
*** one to the next. *** So the core's centreline is the polyline
*** through the drums' tip-face centres, and its distance from each
*** drum's AXIS LINE is a MEASUREMENT, not a model. ***

*** *** AND THE MEASUREMENT IS THE TIE-BREAKER: *** if the core really
*** is 24 mm off-axis at the drum 50's root face, then the LAYOUT's
*** profile is too thin there and the LAYOUT is wrong; if the core is
*** nearly on-axis, then the V30's `sag` law is wrong and the BORE is
*** too big. *** See [[v30-the-bore-must-follow-the-core-not-outrun-it]].
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v29_arm
from v30_spine import Spine


def the_perp_dist(px, py, ax, ay, dx, dy):
    """the distance from the point (px,py) to the LINE through
    (ax,ay) with the direction (dx,dy)."""
    vx, vy = px - ax, py - ay
    t = vx * dx + vy * dy
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy), t


def the_run():
    lay = vl.the_layout()
    spine = Spine(lay)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    # the drums' tip-face centres and their axes
    the_d = [spine.the_drum(j) for j in range(lay.unit_count)]

    print("THE CORE's CENTRELINE, MEASURED FROM THE SPINE")
    print("=" * 100)
    print()
    print("THE CORE's DEPARTURE FROM EACH DRUM's AXIS, MEASURED vs THE MODEL")
    print()
    print("  %3s %10s %12s %12s %12s %12s %12s" %
          ("j", "the model's", "the measured", "the model's", "the measured",
           "the profile", "the bore"))
    print("  %3s %10s %12s %12s %12s %12s %12s" %
          ("", "the sag", "at the root", "sag", "bore+wall", "min prof",
           "the V30's"))
    print()

    worst = []
    for j in range(lay.unit_count - 1):
        d0 = the_d[j]
        d1 = the_d[j + 1]
        p0 = (d0["p_tip"][0], d0["p_tip"][1])
        p1 = (d1["p_tip"][0], d1["p_tip"][1])
        ang = d0["ang"]
        dx, dy = math.cos(ang), math.sin(ang)
        # the model's sag at this drum
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                          theta=math.radians(lay.dtheta_deg))
        u = lay.unit(j)
        rc = radii[j]
        # the profile's minimum over the drum
        profs = [u.outer_radius(xl) for xl in u.stations()]
        p_min = min(profs)
        # the measured departure at the drum's ROOT-ward end: the
        # distance from the core's centreline (the polyline p0->p1) to
        # the drum's axis line, at the drum's root end's axial position
        L = u.length
        # the point on the polyline at the drum's root end: the polyline
        # is p0 -> p1, and its axial advance over the drum is the drum's
        # length + the gap. So the fraction along it is
        f = L / max(1e-9, math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
        f = min(1.0, max(0.0, f))
        px = p0[0] + f * (p1[0] - p0[0])
        py = p0[1] + f * (p1[1] - p0[1])
        dist, t = the_perp_dist(px, py, p0[0], p0[1], dx, dy)
        # the bore the layout wants at the drum's root end
        try:
            lb = lay.bore_radius_at(u.x_start + L)
        except Exception:
            lb = float("nan")
        r_bore = rc + sag + vd.CLEAR
        if j % 8 == 0 or j >= lay.unit_count - 4:
            print("  %3d %10.4f %12.4f %12.4f %12.4f %12.4f %12.4f"
                  % (j, sag, dist, rc + sag, rc + dist + vd.CLEAR,
                     p_min, r_bore))
        worst.append((j, dist, sag, p_min, r_bore, lb))

    print()
    print("THE CONFLICT, EVERY DRUM: the measured departure vs the "
          "model's sag")
    print()
    print("  %3s %12s %12s %12s %12s %12s" %
          ("j", "the measured", "the model's", "the profile's",
           "the V30's bore", "the layout's"))
    print("  %3s %12s %12s %12s %12s %12s" %
          ("", "departure", "sag", "min prof", "r_core+sag+C",
           "bore"))
    print()
    bad = 0
    for (j, dist, sag, p_min, r_bore, lb) in worst:
        flag = ""
        if r_bore > p_min:
            flag = "  *** THE V30's BORE EXCEEDS THE PROFILE"
            bad += 1
        print("  %3d %12.4f %12.4f %12.4f %12.4f %12.4f%s"
              % (j, dist, sag, p_min, r_bore, lb, flag))
    print()
    print("*** %d of %d drums have the V30's bore OUTSIDE the profile. ***"
          % (bad, len(worst)))
    print()


if __name__ == "__main__":
    the_run()
