"""Solve the segment cut positions from the UNIT BOUNDARIES.

WHY THE UNIT BOUNDARIES, AND NOT THE BARREL
-------------------------------------------
Measured (see _diag11.py): the plan cut at x = 750 and x = 500, which
are inside units k=3 and k=8. But the drum's material at the cut
plane is not the drum's full width - the drum PINCHES to r = 0 at
each unit's end planes and reaches its full radius only on the
barrel. Cutting at 750 (mid-barrel of k=3) means the segment from
500 to 750 still contains the whole of k=3's tip-side material out to
784.2, so its real extent is 500..784.2 plus the rib, i.e. 290 mm,
not 250.

So the CUT PLANE has to be a UNIT BOUNDARY, and the drum's material
ends there. The cut still has to be in the material, though - at a
unit's boundary the drum pinches to r = 0, and there is nothing to
hold a connector.

THE RESOLUTION: THE CUT IS AT A UNIT BOUNDARY, AND THE CONNECTOR
STRADDLES IT.

    root segment ends at the unit boundary x_b
      - it carries the SLOT, cut inwards from its tip end face
    tip segment starts at x_b
      - it carries the RIB, which grows out of its root end face

The rib's cross-section at the boundary is the arm's cross-section
AT that boundary, where the drum has pinched to r = 0. So the rib
cannot be anchored in the drum's wall there.

THE ACTUAL SOLUTION: THE RIB IS A PLATE THAT SITS ON THE FLAT AND
SPANS THE JOINT'S WHOLE LENGTH.

Read the author's own fabrication poster (step 3): the units are
chained by a flat tongue-and-slot, and the tongue is a flat plate on
the polygon's flat face, running the length of a unit. So the
connector is not a localised rib at the joint - it is a CONTINUOUS
RAIL along the arm's flat, and consecutive units' rails interlock at
the joint.

That is a much better fit for this arm, and it explains the poster's
picture, where every unit carries the same plate feature.

A continuous rail also removes the bed arithmetic problem entirely:
the rail is INSIDE the drum's footprint (it sits on the flat, within
the polygon's apothem), so it adds nothing to any segment's bounding
box, and the segments' extents are just the unit boundaries.

So the plan becomes:
  * cut at unit boundaries
  * each unit's root end face carries a female slot
  * each unit's tip end face carries a male tongue
  * both are at the polygon's flat azimuth, both taper with the arm
"""
from __future__ import annotations

import math
import sys

from v28_arm import build_arm_2d
from v28_build import _barrel_of
from v28_design import solve_paper_1m


def tables(lay):
    arm2d = build_arm_2d(
        a=lay.a, b=lay.b, dtheta_deg=lay.dtheta_deg, p=lay.p,
        elastic_percent=lay.elastic_percent, unit_count=lay.unit_count,
    )
    n = lay.unit_count
    us = {}
    ue = {}
    bar = {}
    for k in range(n):
        u = arm2d.units[n - 1 - k]
        us[k] = u.x_start
        ue[k] = u.x_end
        lo, hi, r = _barrel_of(lay.drum_profile[k])
        bar[k] = (u.x_start + lo, u.x_start + hi)
    return arm2d, us, ue, bar


def solve(lay, m=4, bed=256.0):
    """Pick m-1 unit boundaries that split the arm into m parts, each
    part's axial extent <= bed.

    Returns (cuts, boxes) where cuts are the boundary x positions
    (root-most first) and boxes are the parts' (x_lo, x_hi) extents.
    """
    arm2d, us, ue, bar = tables(lay)
    n = lay.unit_count
    root_end = arm2d.units[n - 1].x_end

    # the part boundaries are unit boundaries. Part 0 (root) spans
    # [c0, root_end]; part j spans [c_j, c_{j-1}]; the last spans
    # [0, c_{m-2}].
    bounds = sorted({round(us[k], 6) for k in range(n)} | {round(root_end, 6)})
    # root-most first
    bounds = sorted(bounds, reverse=True)

    best = None
    # choose m-1 boundaries from `bounds` (excluding 0 and root_end)
    inner = [b for b in bounds if 0.0 < b < root_end - 1e-9]

    def rec(i, chosen, hi_bound):
        """i = the number of boundaries chosen so far (root-most first).
        hi_bound = the root-ward limit for the next boundary."""
        nonlocal best
        if i == m - 1:
            # the tip part: [0, chosen[-1]]
            lo, hi = 0.0, chosen[-1]
            if hi - lo > bed + 1e-9 or hi - lo < 1.0:
                return
            boxes = []
            boxes.append((chosen[0], root_end))
            for j in range(1, m - 1):
                boxes.append((chosen[j], chosen[j - 1]))
            boxes.append((0.0, chosen[-1]))
            score = max(h - l for l, h in boxes)
            if best is None or score < best[0]:
                best = (score, list(chosen), boxes)
            return
        for b in inner:
            if b > hi_bound:
                continue
            # the part that ENDS at the previous chosen boundary and
            # STARTS at b: its extent is chosen[-1] - b
            if i == 0:
                extent = root_end - b
            else:
                extent = chosen[-1] - b
            if extent > bed + 1e-9 or extent < 1.0:
                continue
            # the remaining parts must fit the remaining material
            rec(i + 1, chosen + [b], b)
            if best is not None:
                return

    rec(0, [], root_end)
    return best


def main():
    lay = solve_paper_1m()
    print("layout: %d units, %.3f mm" % (lay.unit_count, lay.length_mm))
    print()
    for bed in (256.0,):
        r = solve(lay, m=4, bed=bed)
        if r is None:
            print("  bed %.0f: NO SOLUTION" % bed)
            continue
        score, cuts, boxes = r
        print("  bed %.0f: boxes %s   max %.0f"
              % (bed, " ".join("%.0f" % (h - l) for l, h in boxes), score))
        print("           cut boundaries: %s"
              % ", ".join("%.1f" % c for c in cuts))
    print()
    print("  how many parts can the 1 m arm take on a 256 mm bed?")
    for m in range(3, 8):
        r = solve(lay, m=m, bed=256.0)
        if r is None:
            print("    %d parts: NO" % m)
        else:
            score, cuts, boxes = r
            print("    %d parts: boxes %s  max %.0f"
                  % (m, " ".join("%.0f" % (h - l) for l, h in boxes), score))
    return 0


if __name__ == "__main__":
    sys.exit(main())
