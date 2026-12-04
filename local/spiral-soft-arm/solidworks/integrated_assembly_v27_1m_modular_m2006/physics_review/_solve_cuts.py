"""Solve the segment cut positions for the 1 m arm on a 256 mm bed.

THE ARITHMETIC THAT DECIDES EVERYTHING
--------------------------------------
The paper: "the length of the robot is 1 m, and it comprises four
parts assembled using dovetail connectors". So four parts, on a
Bambu X1C with a 256 mm bed. Four parts of at most 256 mm give
1024 mm of bed for a 1000 mm arm, i.e. 24 mm of slack for three
joints - and each joint CONSUMES bed, because the dovetail's rib has
to cross the cut plane into the neighbouring part's slot. So the two
parts of a joint OVERLAP axially, and the overlap is spent twice over
in the bed budget.

That makes the rib's REACH a hard geometric constraint, not a free
parameter: with a reach q, m parts and a bed B, an arm of length L is
printable only if

    L + (m-1)*q <= m*B

For L = 1000, m = 4, B = 256:  q <= 8 mm.

But the TOTAL is not the binding constraint - the individual parts are,
because the arm's units are wildly non-uniform (the root unit is
77.6 mm long, the tip unit 3.2 mm) and the root part carries the
120 mm base drum.

THE SOLVE - A GREEDY WALK, NOT A SEARCH
--------------------------------------
The parts are contiguous along the arm, so the part boundaries ARE the
cut positions. Walking from the root outwards, each cut is bounded
on one side by the previous cut (fixed) and on the other by the bed.

    part 0 (root):  [c0, root_end]              len = root_end - c0
    part j:         [c_j, c_{j-1}]              len = c_{j-1} - c_j
    part m-1 (tip): [0, c_{m-2}]                len = c_{m-2}

For the rib on the TIP side, the part that owns the rib also carries
`reach` mm of the neighbour's material, so:

    part j (j < m-1): len = c_{j-1} - c_j + reach

Each cut must land in a unit's BARREL (the constant-radius plateau),
because a unit's end planes have no material at all.

So the walk is: for each part, the cut must lie in
    [prev_cut - (bed - reach), prev_cut]      (root side bound)
and must be a barrel position. There is a unique greedy choice: take
the cut as far towards the tip as the bed allows, then check whether
the remaining material can still be covered by the remaining parts.
If not, pull the cut back towards the root and retry.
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
    bar = {}
    for k in range(n):
        u = arm2d.units[n - 1 - k]
        us[k] = u.x_start
        lo, hi, r = _barrel_of(lay.drum_profile[k])
        bar[k] = (u.x_start + lo, u.x_start + hi)
    return arm2d, us, bar


def barrel_positions(bar, lo, hi, step=0.2):
    """The barrel positions inside [lo, hi], root-most first."""
    out = []
    for k, (blo, bhi) in sorted(bar.items()):
        a = max(blo, lo)
        b = min(bhi, hi)
        if b < a:
            continue
        n = max(1, int(round((b - a) / step)))
        for i in range(n + 1):
            out.append((k, a + (b - a) * i / n))
    # unique, sorted root-most first
    seen = set()
    res = []
    for k, x in sorted(out, key=lambda c: -c[1]):
        key = (k, round(x, 3))
        if key in seen:
            continue
        seen.add(key)
        res.append((k, x))
    return res


def solve(lay, m=4, bed=256.0, reach=5.0):
    """Find cut positions for m parts. Returns (cuts, boxes) or None."""
    arm2d, us, bar = tables(lay)
    n = lay.unit_count
    root_end = arm2d.units[n - 1].x_end

    # part 0 (root): its box is [c0, root_end], len = root_end - c0
    c0_cands = [c for c in barrel_positions(bar, 0.0, root_end)
                if root_end - c[1] <= bed + 1e-9 and root_end - c[1] > 1.0]
    # the root-most cut must be as far towards the root as the bed
    # allows, but not so far that the rest cannot be covered
    if not c0_cands:
        return None
    c0_cands.sort(key=lambda c: c[1])  # root-most first

    best = None
    for c0 in c0_cands:
        res = _walk(bar, us, root_end, m, bed, reach, [c0])
        if res is None:
            continue
        score = max(hi - lo for lo, hi in res[1])
        if best is None or score < best[0]:
            best = (score, res[0], res[1])
        break   # c0 is already the best (root-most) candidate
    return best


def _walk(bar, us, root_end, m, bed, reach, cuts):
    """Extend the cut list to m-1 cuts. Returns (cuts, boxes) or None."""
    if len(cuts) == m - 1:
        # the tip part's box: [0, c_last + reach]
        tip_hi = cuts[-1][1] + reach
        if tip_hi > bed + 1e-9 or tip_hi < 1.0:
            return None
        boxes = []
        boxes.append((cuts[0][1], root_end))
        for i in range(len(cuts) - 1):
            boxes.append((us[cuts[i + 1][0]], cuts[i][1] + reach))
        boxes.append((0.0, tip_hi))
        return (list(cuts), boxes)

    prev_x = cuts[-1][1]
    prev_k = cuts[-1][0]
    # the part that ENDS at prev_x and STARTS at the next cut c must
    # satisfy  prev_x - c + reach <= bed
    lo_lim = prev_x - (bed - reach)
    cands = [c for c in barrel_positions(bar, 0.0, lo_lim)
             if c[0] > prev_k and prev_x - c[1] + reach <= bed + 1e-9
             and prev_x - c[1] + reach > 1.0]
    # take the most root-ward candidate first (largest x)
    cands.sort(key=lambda c: -c[1])
    for c in cands:
        res = _walk(bar, us, root_end, m, bed, reach, cuts + [c])
        if res is not None:
            return res
    return None


def main():
    lay = solve_paper_1m()
    print("layout: %d units, %.3f mm" % (lay.unit_count, lay.length_mm))
    print()
    print("  reach   boxes (mm)                       max    total")
    for reach in (0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0):
        r = solve(lay, m=4, bed=256.0, reach=reach)
        if r is None:
            print("  %5.1f  NO" % reach)
            continue
        score, cuts, boxes = r
        txt = " ".join("%.0f" % (hi - lo) for lo, hi in boxes)
        tot = sum(hi - lo for lo, hi in boxes)
        print("  %5.1f  %-30s %.0f   %.0f"
              % (reach, txt, score, tot))
        print("          cuts: %s"
              % ", ".join("k=%d@%.1f" % (k, x) for k, x in cuts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
