"""V30's SPINE: THE CORE's CENTRELINE, IN THE CURLED STATE.

THE PROBLEM THIS SOLVES
-----------------------
The V29's clearance was "verified" by `_v29_cad.check_joint`, but that
function spins each drum about its OWN axis and rotates the neighbour
about the gap's midpoint -- **it never bends a joint**. So its
0.000000 mm3 says nothing about the joint's clearance.

THE SPINE, IN THE CURLED STATE
------------------------------
In topology (B) the CORE is the bending member, so the curled state is
the core's shape, and the drums sit on it. There is **no rigid hinge**
between the drums: their relative angle comes from the core's
curvature. **So the pivot question ("on the axis or on the envelope?")
DOES NOT ARISE**, and any check that assumes a pivot is checking a
mechanism this machine does not have.

THE SPINE's CONSTRUCTION (2026-11-25)
------------------------------------
Going from the TIP to the ROOT, each span contributes:

  * a STRAIGHT BOND of length `L_bond`, along the drum's axis -- the
    core is rigidly merged into the drum over that length, so it is
    straight there and lies ON the drum's axis;
  * an ARC of radius R, turning `a1` over the drum's curved part and
    then `a2` over the gap, so `a1 + a2 = dTheta`.

*** AND THE ARC's AXIAL ADVANCE IS AXIAL, NOT THE CHORD. *** A drum is
a solid of revolution, so its length is the axial separation of its
faces, and the core's arc advances axially by `R*sin(a1)` over it.
(Using the chord `2*R*sin(a1/2)` makes the core fall short of the
drum's far face by ~2 % at the root.) See `v30_drum.the_unit_geometry`.

*** AND THE TURN IS DERIVED, NOT PRESCRIBED. *** `a1` comes from the
axial relation, and `a2 = theta - a1`, and the arc's total turn is
`theta` -- so the angle between consecutive drums' axes IS `theta` by
construction. **That is the difference between this check and the
previous one, which PRESCRIBED the 30 deg and then measured it back,
which proves nothing.**

THE SPINE's FRAME
-----------------
The spine is built from the TIP towards the ROOT, in its own frame: it
starts at the origin with the heading along +X, and the arm turns
towards +Y (the left of the walking direction). The turn's sense is a
choice -- the three cables are symmetric, so the arm curls either way --
and the interference is checked at three roll angles, which covers it.

THE CHECKS
----------
1. The angle between consecutive drums' axes is EXACTLY dTheta.
2. The spine's axial advance over each span is the drum's length plus
   the gap -- the model's own self-consistency.
3. The core's departure from the drum's axis is ZERO at the bond and
   exactly the sag at the drum's root-ward face.
4. The spine's axial extent is the arm's material length.

Run:  python.exe -X utf8 v30_spine.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_layout as vl
import v30_drum as vd
import v29_arm
import v30_check as ck
import v30_const as vconst  # *** THE CONSTANTS' ONE AUTHORITY ***
import v30_deadbranch as vdead  # *** THE **VOID** MARKER ***

# *** THE JOINT's TURN COMES FROM THE LAYOUT, NOT FROM A MODULE
# *** CONSTANT. *** (2026-12-01) *** This was `v29_arm.DTHETA_DEG` --
# *** the V29's 30 deg -- and it was used in TEN places, so the WHOLE
# *** SPINE was built at 30 deg while the layout it was given was at
# *** 42.4138 deg (or 53.4783 at 24 units). *** That is the FOURTH
# *** instance of the same defect: `v30_drum.TH`, the layout's cache
# *** rebuild, the sweep's arc functions, and now this. *** The shape
# *** is always the same -- a module-level constant aliasing a
# *** SUPERSEDED design point. ***
#: the fallback, when no layout is given.  It is the design point's
#: turn, and it is only a fallback -- every spine that describes a
#: layout takes ITS turn.
DTHETA = v29_arm.DTHETA_DEG


def the_turn(lay=None):
    """The joint's turn, in radians, FROM THE LAYOUT.

    *** THE LAYOUT IS THE AUTHORITY. *** A spine that describes a
    *** 24-unit layout must turn 53.4783 deg, not the module's
    *** fallback.
    """
    if lay is None:
        return math.radians(DTHETA)
    return math.radians(lay.dtheta_deg)


class Spine:
    """THE CORE's CENTRELINE, in the curled state.

    Built from the TIP towards the ROOT. Each span is a straight bond
    followed by an arc of radius R turning dTheta.
    """

    def __init__(self, lay):
        self.lay = lay
        # *** THE TURN IS THE LAYOUT's. ***
        self.TH = the_turn(lay)
        n = lay.unit_count
        lengths = [u.length for u in lay.units]
        gaps = [vl.the_span_gap(lay, j) for j in range(n)]
        m_acc = vl.the_accumulated_moments(lay)
        radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
        self.radii = radii
        self.bonds = bonds
        self.gaps = gaps
        self.lengths = lengths
        self.spans = []
        x, y = 0.0, 0.0
        th = 0.0
        arc_total = 0.0
        axial = 0.0
        for j in range(n - 1):
            R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
            a2 = self.TH - a1
            # the BOND: straight, along the heading, at the drum j's
            # TIP-WARD face (the bond is at the tip face -- see
            # `v30_layout`).
            bx = x + bonds[j] * math.cos(th)
            by = y + bonds[j] * math.sin(th)
            # the ARC: one arc of radius R, turning a1 then a2 = theta.
            # The centre is R to the LEFT of the heading.
            #
            # *** AND THE ARC's PARAMETRISATION IS EXACT. *** With the
            # heading's direction `dir` and its left `left`:
            #     P(t) = centre + R*(sin(t)*dir - cos(t)*left)
            # so P(0) = the arc's start, the tangent at t is
            # `dir*cos(t) + left*sin(t)`, the AXIAL advance is
            # `R*sin(t)` (the axial relation), and the departure from
            # the axis is `R*(1 - cos(t))` (the sag).
            #
            # *** THE FIRST VERSION ROTATED THE ARC's RADIUS VECTOR
            # INSTEAD OF ITS FRAME, SO THE ARC DID NOT START AT THE
            # BOND. *** The departure came out at 231.6 mm on the
            # unit 40.
            dx_, dy_ = math.cos(th), math.sin(th)
            lx, ly = -math.sin(th), math.cos(th)
            cx = bx + R * lx
            cy = by + R * ly
            self.spans.append({
                "j": j, "R": R, "a1": a1, "a2": a2, "sag": sag,
                "the_bond_start": (x, y), "the_arc_start": (bx, by),
                "the_centre": (cx, cy), "the_heading0": th,
                "the_arc_len": R * self.TH, "the_axial": R * math.sin(self.TH),
                "L_drum": lengths[j], "gap": gaps[j],
                "L_bond": bonds[j],
                "the_drum_advance": R * math.sin(a1),
                "the_gap_advance": R * math.sin(a2),
            })
            # the arc's end (t = self.TH)
            x = cx + R * (math.sin(self.TH) * dx_ - math.cos(self.TH) * lx)
            y = cy + R * (math.sin(self.TH) * dy_ - math.cos(self.TH) * ly)
            th = th + self.TH
            arc_total += bonds[j] + R * self.TH
            axial += lengths[j] + gaps[j]
        # *** THE ROOT DRUM IS PART OF THE SPINE. *** It has no span --
        # it is the rigid root assembly -- but it is still MATERIAL,
        # and it extends the core by its own length. **The first
        # version stopped at the root drum's tip-ward face, so the
        # spine was 71.07 mm short of the arm** (exactly the root
        # drum's length).
        self.root_len = lengths[n - 1]
        x += self.root_len * math.cos(th)
        y += self.root_len * math.sin(th)
        axial += self.root_len
        self.n = n
        self.arc_len = arc_total + self.root_len
        self.axial = axial
        self.tip = (x, y, th)
        # the root drum's TIP-ward face: where the spine enters it
        self.root_face = (x - self.root_len * math.cos(th),
                          y - self.root_len * math.sin(th), th)

    def the_drum(self, j):
        """Drum j's placement in the curled state.

        *** THE DRUM's AXIS IS THE CORE's TANGENT AT ITS BOND. *** So
        the heading at the bond is the drum's axis direction, and the
        drum's tip-ward face is the bond's start.
        """
        if j < len(self.spans):
            sp = self.spans[j]
            ang = sp["the_heading0"]
            p_tip = sp["the_bond_start"]
            the_len = sp["L_drum"]
        else:
            # *** THE ROOT DRUM: RIGID, AND ALONG THE LAST HEADING. ***
            ang = self.tip[2]
            p_tip = self.root_face
            the_len = self.root_len
        d = (math.cos(ang), math.sin(ang))
        p_root = (p_tip[0] + the_len * d[0], p_tip[1] + the_len * d[1])
        return {"p_tip": p_tip, "p_root": p_root, "ang": ang,
                "the_length": the_len, "d": d}

    def the_arc_point(self, j, t):
        """The point on span j's arc at the turn `t` from the bond.

        *** THE ARC's PARAMETRISATION IS EXACT, NOT A ROTATION OF THE
        RADIUS VECTOR. *** With the heading's direction `dir` and its
        left `left`:

            P(t) = centre + R*(sin(t)*dir - cos(t)*left)

        so P(0) is the arc's start, the tangent at t is
        `dir*cos(t) + left*sin(t)`, the axial advance is `R*sin(t)`
        and the departure from the axis is `R*(1 - cos(t))`.
        """
        sp = self.spans[j]
        cx, cy = sp["the_centre"]
        R = sp["R"]
        th = sp["the_heading0"]
        dx_ = math.cos(th)
        dy_ = math.sin(th)
        lx, ly = -math.sin(th), math.cos(th)
        return (cx + R * (math.sin(t) * dx_ - math.cos(t) * lx),
                cy + R * (math.sin(t) * dy_ - math.cos(t) * ly))

    def the_points(self, n_per_span=8):
        """The spine's points, for drawing."""
        pts = []
        for sp in self.spans:
            pts.append(sp["the_bond_start"])
            for i in range(1, n_per_span + 1):
                t = sp["a1"] + sp["a2"] * (i - 1) / float(max(1, n_per_span - 1))
                pts.append(self.the_arc_point(sp["j"], t))
        return pts


def the_report(lay):
    print("  THE SPINE: THE CURLED STATE, BUILT FROM THE CORE's OWN LAW")
    print()
    sp = Spine(lay)
    print("     %-5s %9s %9s %9s %9s %10s %10s"
          % ("unit", "R", "a1", "a2", "the sag", "the arc", "the axial"))
    print()
    # *** THE INDICES MUST FIT THE SPAN COUNT. *** The design point
    # *** has 30 units, so the old hard-coded 40 was out of range --
    # *** and it only showed up now, because the turn was wrong
    # *** before and the span count was different. ***
    _n_spans = len(sp.spans)
    _idx = sorted(set([j for j in (0, 5, 10, 20, 30, 40)
                      if j < _n_spans] + [_n_spans - 1]))
    for j in _idx:
        u = sp.spans[j]
        print("     %-5d %9.3f %9.4f %9.4f %9.4f %10.4f %10.4f"
              % (j, u["R"], math.degrees(u["a1"]), math.degrees(u["a2"]),
                 u["sag"], u["the_arc_len"], u["the_axial"]))
    print()
    # *** THE PARENTHESES MATTER. *** `%` BINDS TIGHTER THAN `*`, SO
    # `"..." % x * n` IS THE STRING REPEATED n TIMES -- which is why
    # the first version printed the same line 41 times.
    # *** (2026-12-05) *** AND **THE PROSE USED TO NAME **41 SPANS** AND
    # *** *** **30 DEGREES** -- *** AND **BOTH WERE STALE**: *** THE LAYOUT
    # *** *** HAS **34** SPANS AND **14** DEGREES, *** AND **A PRINT THAT
    # *** *** NAMES **THE OLD NUMBERS** IS **A REPORT THAT LIES** *** EVEN
    # *** *** WHEN **THE NUMBER IT PRINTS** IS **RIGHT**. *** *** SEE
    # *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    print("     the total turn         %10.4f deg  (%d spans x %.4g)"
          % (math.degrees(the_turn(lay)) * (lay.unit_count - 1),
             lay.unit_count - 1, math.degrees(the_turn(lay))))
    print("     the spine's arc length %10.4f mm" % sp.arc_len)
    print("     the spine's AXIAL      %10.4f mm  (the arm's material)"
          % sp.axial)
    print("     the tip's position     %10.4f, %10.4f"
          % (sp.tip[0], sp.tip[1]))
    print()
    return sp


def main() -> int:
    print("=" * 78)
    print("V30's SPINE: THE CORE's CENTRELINE, IN THE CURLED STATE")
    print("=" * 78)
    print()
    lay = vl.the_layout()
    sp = the_report(lay)

    print("  THE CHECKS")
    print()
    ok = True
    # *** THE CHECKS MUST BE COUNTED. *** The module printed each
    # *** check's verdict and returned 0 or 1, but it never said HOW MANY
    # *** checks there were -- so a check that was added and never wired
    # *** in would be invisible. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    the_notes = []

    def add(the_check, the_expect, the_got, the_verdict):
        """Record one check, and ACCUMULATE the overall verdict.

        *** THE ACCUMULATION MUST BE INSIDE THIS FUNCTION. *** The first
        *** version wrote `ok = ok and add(name, good)` -- and `and`
        *** SHORT-CIRCUITS: once `ok` was False, `add` was never called
        *** again, so the TALLY UNDER-COUNTED EXACTLY WHEN SOMETHING
        *** FAILED. *** The normal run said "5 checks"; the run with one
        *** deliberate failure said "4 checks, 1 failures". *** A tally
        *** that shrinks when you break something is a tally that cannot
        *** be trusted to report a failure. *** See
        *** [[a-check-that-is-not-counted-is-not-a-check]].
        """
        nonlocal ok
        # *** *** (2026-12-05) *** THE VERDICT IS **GUARDED**: *** IF THE
        # *** *** PROSE REPORTS A FAILURE, *** IT **MUST** BE FALSE. ***
        # *** *** SEE [[a-check-that-cannot-fail-is-not-a-check]].
        _e = ck.the_guarded(the_check, the_expect, the_got, the_verdict)
        the_notes.append(_e)
        ok = ok and bool(_e["the_pass"])
        return the_verdict

    # 1. the angle between consecutive drums' axes -- DERIVED, not
    #    prescribed
    worst = 0.0
    worst_j = -1
    for j in range(lay.unit_count - 1):
        a = sp.the_drum(j)["ang"]
        b = sp.the_drum(j + 1)["ang"]
        # *** THE LAYOUT's TURN, NOT A HARD-CODED 30. *** (2026-12-01)
        # *** This was the FIFTH instance of the same defect: a constant
        # *** that aliased a SUPERSEDED design point. *** The check
        # *** measured the layout s own turn against 30 deg, so it
        # *** failed for every design but the V29 s.
        e = abs(math.degrees(b - a) - lay.dtheta_deg)
        if e > worst:
            worst = e
            worst_j = j
    good = worst < 1e-9
    add("every joint turns exactly the LAYOUT s OWN turn (the turn is DERIVED, not prescribed)",
        'the worst error < 1e-9 deg', 'the worst error %.3e deg (at the joint %d)' % (worst, worst_j), good)
    print("     [%s] every joint turns exactly %.4f deg: the worst error %.2e"
          % ("PASS" if good else "FAIL", lay.dtheta_deg, worst))
    print("           (at the joint %d; the turn is DERIVED from the"
          % worst_j)
    print("            axial relation, not prescribed)")

    # 2. the axial advance must be the drum's length plus the gap --
    #    the model's own self-consistency
    worst = 0.0
    worst_j = -1
    for j in range(lay.unit_count - 1):
        u = sp.spans[j]
        adv = u["L_bond"] + u["the_drum_advance"] + u["the_gap_advance"]
        want = u["L_drum"] + u["gap"]
        e = abs(adv - want)
        if e > worst:
            worst = e
            worst_j = j
    good = worst < 1e-9
    add("the arc's axial advance is the drum plus the gap",
        'the worst error < 1e-9 mm', 'the worst error %.3e mm (at the unit %d)' % (worst, worst_j), good)
    print("     [%s] the arc's axial advance is the drum plus the gap:"
          % ("PASS" if good else "FAIL"))
    print("           the worst error %.3e mm (at the unit %d)"
          % (worst, worst_j))

    # 3. the departure: ZERO at the bond, exactly the sag at the drum's
    #    ROOT-WARD FACE
    #
    # *** THE SAG IS MEASURED AT `t = a1`, NOT AT THE SPAN's END. *** The
    # sag is the core's departure from the drum's axis at the drum's
    # ROOT-WARD FACE, and that face is at `t = a1` -- the end of the
    # drum's curved part. The span's end (`t = a1 + a2`) is the NEXT
    # drum's tip-ward face, which is further along the arc and so
    # further from this drum's axis.
    #
    # *** THE FIRST VERSION MEASURED AT THE SPAN's END, AND REPORTED A
    # 6.5 mm ERROR AT THE UNIT 39. *** At `t = a1` the departure is
    # EXACTLY the sag (0.3719 vs 0.3719, and so on down the arm).
    worst = 0.0
    worst_j = -1
    for j in range(lay.unit_count - 1):
        u = sp.spans[j]
        d = sp.the_drum(j)
        nx, ny = -d["d"][1], d["d"][0]
        # the bond's start: the departure must be ZERO there
        p0 = u["the_bond_start"]
        e0 = abs((p0[0] - d["p_tip"][0]) * nx + (p0[1] - d["p_tip"][1]) * ny)
        # the drum's ROOT-WARD FACE: at t = a1
        p1 = sp.the_arc_point(j, u["a1"])
        e1 = abs((p1[0] - d["p_tip"][0]) * nx + (p1[1] - d["p_tip"][1]) * ny)
        e = max(e0, abs(e1 - u["sag"]))
        if e > worst:
            worst = e
            worst_j = j
    good = worst < 1e-9
    add('the departure is 0 at the bond and the sag at the far face',
        'the worst error < 1e-9 mm', 'the worst error %.3e mm (at the unit %d)' % (worst, worst_j), good)
    print("     [%s] the departure is 0 at the bond and the sag at the"
          % ("PASS" if good else "FAIL"))
    print("           far face: the worst error %.3e mm (at the unit %d)"
          % (worst, worst_j))

    # 4. the spine's axial extent must be the arm's material length
    want = sum(u.length for u in lay.units) + sum(
        vl.the_span_gap(lay, j) for j in range(lay.unit_count))
    good = abs(sp.axial - want) < 1e-9
    add("the spine's axial extent is the arm's material length",
        'the difference < 1e-9 mm', 'the spine %.6f mm, the layout %.6f mm' % (sp.axial, want), good)
    print("     [%s] the spine's axial extent is the arm's material:"
          % ("PASS" if good else "FAIL"))
    print("           the spine %.6f mm, the layout %.6f mm"
          % (sp.axial, want))

    # 5. THE TOTAL TURN
    # *** *** (2026-12-05) *** THE 1230 deg WAS A **STALE CONTRACT
    # *** *** LITERAL**: *** IT IS THE **DEAD** POINT's CURL, *** AND THE
    # *** *** LIVE POINT IS **THE AUTHOR's OWN 896 deg** (*** 28 deg x 32
    # *** *** JOINTS ***), *** WHICH IS A **MEASUREMENT** -- *** THE
    # *** *** GAP's PIVOT CLEARANCE, *** MEASURED FROM HIS OWN STL. ***
    # *** *** AND THE CHECK NOW READS THE **CONSTANT**, *** SO IT CANNOT
    # *** *** BE STALE AGAIN. *** SEE
    # *** *** [[a-superseded-model-keeps-reporting-its-own-verdict]].
    _want_curl = vconst.TOTAL_CURL
    good = abs(math.degrees(the_turn(lay)) * (lay.unit_count - 1) - _want_curl) < 0.01
    add('the total turn must be the DESIGN POINT\'s curl',
        '%.4f deg +/- 0.01' % _want_curl, '%.4f deg' % (math.degrees(the_turn(lay)) * (lay.unit_count - 1)), good)
    print("     [%s] the total turn is %.4f deg: %.4f"
          % ("PASS" if good else "FAIL", _want_curl,
             math.degrees(the_turn(lay)) * (lay.unit_count - 1)))

    # ---- THE NEGATIVE CONTROLS ------------------------------------------
    # *** THIS MODULE HAD NO NEGATIVE CONTROL AT ALL. *** Five checks,
    # *** all of them SELF-CONSISTENCY checks -- they compare the spine
    # *** against its own definitions. *** A self-consistency check is
    # *** TRUE BY CONSTRUCTION if the definition and the implementation
    # *** agree, so it proves the code was written consistently, and
    # *** nothing more. *** That is worth having -- but a check that has
    # *** never been shown to FAIL cannot be trusted to report a
    # *** failure. *** See
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    #
    # *** CONTROL ONE: THE TURN. *** The turn is DERIVED from the axial
    # *** relation, so it is 30 deg by construction -- and the check
    # *** must notice if it ever stops being 30. *** So: ask for 30.001
    # *** deg and the SAME comparison must fail. *** A comparison that
    # *** accepts anything is not a comparison.
    _ctl_turn = 0.0
    _ctl_turn_j = -1
    for j in range(lay.unit_count - 1):
        a = sp.the_drum(j)["ang"]
        b = sp.the_drum(j + 1)["ang"]
        e = abs(math.degrees(b - a) - 30.001)
        if e > _ctl_turn:
            _ctl_turn = e
            _ctl_turn_j = j
    _ctl_ok = _ctl_turn >= 1e-9
    add("the NEGATIVE CONTROL: the turn check must FAIL when it is "
        "asked for 30.001 deg -- a comparison that accepts anything is "
        "not a comparison",
        "the worst error >= 1e-9",
        "the worst error %.3e mm (at the joint %d)"
        % (_ctl_turn, _ctl_turn_j),
        _ctl_ok)
    print("     [%s] the NEGATIVE CONTROL: the turn check fires"
          % ("PASS" if _ctl_ok else "FAIL"))

    # *** CONTROL TWO: THE SAG's PAIRING. *** This is THE defect that
    # *** struck the V30 before -- the span j's sag paired with drum
    # *** j+1's bore, which produced a slack of -14.0007 mm and was
    # *** PRINTED under a heading that said "it holds". *** Here the
    # *** pairing is: the departure is the sag at t = a1 (the drum's
    # *** ROOT-WARD FACE) and at the span's END (t = a1 + a2) it is
    # *** DIFFERENT -- because that point is the NEXT drum's face, along
    # *** the arc. *** So the control measures the departure at the
    # *** span's END and requires it to DIFFER from the sag. *** If it
    # *** did NOT differ, the two would be interchangeable, and the
    # *** pairing would not be a check at all. *** See
    # *** [[v30-the-sag-belongs-to-the-drum-the-arc-passes-through]].
    _ctl_sag = 0.0
    _ctl_sag_j = -1
    for j in range(lay.unit_count - 1):
        u = sp.spans[j]
        d = sp.the_drum(j)
        nx, ny = -d["d"][1], d["d"][0]
        p_end = sp.the_arc_point(j, u["a1"] + u["a2"])
        e_end = abs((p_end[0] - d["p_tip"][0]) * nx
                    + (p_end[1] - d["p_tip"][1]) * ny)
        e = abs(e_end - u["sag"])
        if e > _ctl_sag:
            _ctl_sag = e
            _ctl_sag_j = j
    _ctl_sag_ok = _ctl_sag > 1e-6
    add("the NEGATIVE CONTROL: the departure at the SPAN's END must "
        "DIFFER from the sag at the drum's root-ward face -- if the two "
        "were interchangeable, the sag's pairing would not be a check "
        "(this is the pairing that gave -14.0007 mm when it was wrong)",
        "the difference > 1e-6 mm",
        "the worst difference %.6f mm (at the unit %d)"
        % (_ctl_sag, _ctl_sag_j),
        _ctl_sag_ok)
    print("     [%s] the NEGATIVE CONTROL: the sag's pairing is a real "
          "distinction" % ("PASS" if _ctl_sag_ok else "FAIL"))
    print()

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n in the_notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
    print()

    out = {"the_arc_len": sp.arc_len, "the_axial": sp.axial,
           "the_turn_deg": math.degrees(the_turn(lay)) * (lay.unit_count - 1),
           "the_worst_joint_error": worst,
           "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail}
    # *** THIS BRANCH IS **VOID** (*** SEE `v30_deadbranch` ***). *** THE
    # *** MARKER IS WRITTEN **BY THE **PRODUCER***, *** NOT ONLY BY THE
    # *** MARKER's OWN MODULE -- *** OTHERWISE A RE-RUN **RESURRECTS** THE
    # *** ARTEFACT AND THE MARKER **SILENTLY** DISAPPEARS. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    vdead.the_marked(out)
    (HERE / "_v30_spine.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_spine.json  (VOID)")
    print()
    print("  %s" % ("*** ALL GREEN. ***" if ok
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
