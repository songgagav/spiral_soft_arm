"""THE CABLE's BEND, MEASURED WHERE THE CABLE ACTUALLY BENDS.

*** (2026-12-01) *** This module went through THREE versions, and the
*** first two measured the wrong thing. *** The record of why is the
*** point of the module, because both wrong versions looked right.

VERSION 1: THE HOLE's AXIS RADIUS.  Wrong.  `unit.cable_hole_r` is
the hole's AXIS -- the position of the channel off the drum's axis,
which is the MOMENT ARM (0.60 of the arm's radius).  The rope does
not bend there.  It measured d/D 5.0 at the tip and called it a
marginal failure.

VERSION 2: THE CHANNEL's PASSAGE RADIUS.  Also wrong, but for a
subtler reason.  The channel's radius (the paper's law: 1.0 mm at the
tip, 3.0 mm at the base) is the size of the PASSAGE -- the hole the
rope sits in.  It is a FIT, not a BEND.  A rope in a 1.0 mm hole is
not bent by the hole; it is bent by the PATH it follows.

VERSION 3: THE PATH.  *** THIS IS THE RIGHT ONE. *** The channel is
straight through each drum (it is a loft along the drum's axis), so
the rope is STRAIGHT inside a drum.  *** ALL THE BENDING HAPPENS
ACROSS THE GAP, *** where the rope turns from one drum's axis to the
next drum's axis -- a turn of `dTheta`.

So the bend's radius is set by the GAP's LENGTH and the TURN: a
circular arc that turns `theta` and advances axially by `g` has its
radius at

    R = g / (2 * sin(theta/2))

*** AND `d/D` IS `R / D`, NOT `2R / D`. *** The bend
*** radius is the rope's CENTRELINE's radius, so it is compared
*** with the rope's DIAMETER directly. *** (The first version
*** of this display printed `2R/D` and so reported d/D 6.8 at the
*** tip, where the truth is 3.4. ***)

*** AND THAT IS AN UPPER BOUND ON THE RADIUS AVAILABLE. *** A longer
gap permits a gentler bend; a shorter gap forces a tighter one.  And
the rope wants `R >= 6 * d = 3.0 mm`.  So the constraint is

    the gap's length must be at least `6 * d * 2 * sin(theta/2)`

*** WHICH IS A REAL CONSTRAINT AT THE TIP, WHERE THE GAP IS SHORTEST
*** AND THE TURN IS LARGEST. ***

AND THE SECOND HALF OF THE FINDING: *** THE GAP'S CHANNEL IS NOT
BUILT AT ALL. *** `v30_cad._cut_the_channel` cuts the channel inside
each drum; nothing routes the rope across the gap.  So the rope's
path across a joint is undefined in the CAD -- and the joint is
exactly where the rope is most fatigue-exposed.  That is a design
gap, not a tuning problem.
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


def the_joint_rows(lay):
    """One row per joint: the gap, the turn, and the bend's radius.

    *** THE JOINT j IS THE GAP ROOTWARD OF DRUM j. *** That is the
    same convention as `v30_layout.the_span_gap`, so the rows line up
    with the layout's own spans.
    """
    import v30_layout as vl
    r_rope = rope.CABLE_DIA / 2.0
    theta = math.radians(lay.dtheta_deg)
    rows = []
    for j in range(lay.unit_count - 1):
        g = vl.the_span_gap(lay, j)
        # *** THE ARC THAT TURNS theta AND ADVANCES BY g. ***
        # R = g / (2 sin(theta/2)).  A zero gap means the drums touch,
        # and there is no arc at all.
        s = math.sin(theta / 2.0)
        # *** TWO BOUNDS, BOTH FROM THE GAP's LENGTH. *** The cable
        # *** turns `theta` while it crosses a gap of axial length
        # *** `g`, and there are two defensible ways to read that:
        # ***   (a) the CHORD model -- the arc's two ends are `g`
        # ***       apart, so `2 R sin(theta/2) = g`;
        # ***   (b) the AXIAL model -- the arc's axial advance is
        # ***       `g`, and the spine's own parametrisation gives
        # ***       that advance as `R sin(theta)`.
        # *** They differ by 7 % at the tip (1.702 vs 1.825 mm), and
        # *** BOTH fail the rope's 3.0 mm, so the finding does not
        # *** depend on the choice. *** The verdict uses the MORE
        # *** PERMISSIVE one -- so it cannot be accused of being
        # *** pessimistic. ***
        r_chord = (g / (2.0 * s)) if s > 1e-12 else 0.0
        r_axial = (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12             else 0.0
        r_avail = max(r_chord, r_axial)
        # *** AND THE CHANNEL's SIZE AT THE JOINT: the rope must FIT. ***
        x = lay.unit(j).x_start + lay.unit(j).length
        r_pass = v29_arm.the_channel_radius(lay, x)
        rows.append({
            "the_joint": j,
            "the_gap_mm": g,
            "the_turn_deg": lay.dtheta_deg,
            "the_bend_r_avail": r_avail,
            "the_bend_r_chord": r_chord,
            "the_bend_r_axial": r_axial,
            "the_bend_r_needed": rope.the_min_bend_radius_mm(),
            "the_d_over_d": r_avail / rope.CABLE_DIA,
            "the_passage_r": r_pass,
            "the_fits": r_pass > r_rope,
            "the_ok": r_avail >= rope.the_min_bend_radius_mm(),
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

    rows = the_joint_rows(lay)
    bad = [r for r in rows if not r["the_ok"]]
    n_bad = len(bad)
    tight = [r for r in rows if r["the_ok"]]

    print("  THE CABLE's BEND, AT EVERY JOINT")
    print()
    print("     %-6s %-9s %-11s %-11s %-13s %-8s %-8s"
          % ("joint", "the gap", "R chord", "R axial", "the bend r",
             "d/D", "the verdict"))
    show = set(range(min(6, len(rows))))
    show |= set(range(max(0, len(rows) - 4), len(rows)))
    show |= set(r["the_joint"] for r in bad[:4])
    for r in rows:
        if r["the_joint"] in show:
            print("     %-6d %-9.4f %-11.4f %-11.4f %-13.4f %-8.3f %-8s"
                  % (r["the_joint"], r["the_gap_mm"],
                     r["the_bend_r_chord"], r["the_bend_r_axial"],
                     r["the_bend_r_avail"], r["the_d_over_d"],
                     "OK" if r["the_ok"] else "TOO TIGHT"))
    print()

    add("the rope's bend must be checked AT EVERY joint, not just the "
        "tip -- the cable turns at every joint",
        "a row for each of the %d joints" % len(rows),
        "%d rows" % len(rows),
        len(rows) == lay.unit_count - 1)

    add("*** THE NEGATIVE CONTROL: *** at least one joint must be TOO "
        "TIGHT, or the check is not measuring the geometry",
        "at least one joint too tight",
        "%d of %d joints too tight (the worst: joint %d, d/D = %.3f)"
        % (n_bad, len(rows),
           min(rows, key=lambda r: r["the_d_over_d"])["the_joint"],
           min(r["the_d_over_d"] for r in rows))
        if bad else "NONE TOO TIGHT",
        n_bad > 0)

    worst = min(rows, key=lambda r: r["the_d_over_d"])
    add("the worst bend must be at the TIP's joint, where the gap is "
        "shortest and the turn is largest",
        "the tip's joint (joint 0) or thereabouts",
        "joint %d, d/D = %.3f"
        % (worst["the_joint"], worst["the_d_over_d"]),
        worst["the_joint"] <= 1)

    # *** AND THE GAP's LENGTH MUST BE QUANTIFIED: the fix is to make
    # *** the gap longer at the tip, and this says by how much.
    # *** AND THE GAP's LENGTH MUST SATISFY BOTH BOUNDS. *** The
    # *** chord model needs `g >= 2 R sin(theta/2)`; the axial model
    # *** needs `g >= R sin(theta)`. *** The binding one is the
    # *** larger, so BOTH are stated. ***
    _th = math.radians(lay.dtheta_deg)
    need_gap_chord = rope.the_min_bend_radius_mm() * 2.0 * math.sin(_th / 2.0)
    need_gap_axial = rope.the_min_bend_radius_mm() * math.sin(_th)
    need_gap = max(need_gap_chord, need_gap_axial)
    add("the gap's length must be at least `6*d*2*sin(theta/2)` for the "
        "rope's bend to be legal -- and the tip's gap must be measured "
        "against it",
        "the tip's gap >= %.4f mm (the chord model) and >= %.4f mm "
        "(the axial model)" % (need_gap_chord, need_gap_axial),
        "the tip's gap is %.4f mm (short by %.4f mm on the binding one)"
        % (rows[0]["the_gap_mm"], need_gap - rows[0]["the_gap_mm"]),
        rows[0]["the_gap_mm"] >= need_gap)

    # *** AND THE CHANNEL MUST ADMIT THE ROPE EVERYWHERE. ***
    add("the channel must admit the rope at every joint (a FIT, not a "
        "bend) -- the rope's radius is %.3f mm" % (rope.CABLE_DIA / 2.0),
        "the passage's radius > %.3f mm everywhere"
        % (rope.CABLE_DIA / 2.0),
        "the smallest passage's radius is %.4f mm"
        % min(r["the_passage_r"] for r in rows),
        all(r["the_fits"] for r in rows))

    # *** AND THE BIGGEST FINDING: THE GAP's CHANNEL IS NOT BUILT. ***
    import v30_cad
    has_gap_channel = hasattr(v30_cad, "_cut_the_gap_channel")
    add("*** THE GAP's CHANNEL MUST BE BUILT, *** or the rope's path "
        "across a joint -- where it is most fatigue-exposed -- is "
        "undefined in the CAD",
        "v30_cad builds the channel across the gap",
        "v30_cad has %s"
        % ("_cut_the_gap_channel" if has_gap_channel
           else "NO gap-channel builder"),
        has_gap_channel)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE CABLE's BEND")
    print("=" * 78)
    print()
    raise SystemExit(the_self_check())
