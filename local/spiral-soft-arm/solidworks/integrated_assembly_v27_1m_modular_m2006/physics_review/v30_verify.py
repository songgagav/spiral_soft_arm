"""V30's VERIFICATION SUITE: EVERYTHING, IN ONE PLACE, WITH CONTROLS.

This runs the V30's checks in the order they must be run, and it
**REFUSES to report a clearance PASS without a negative control**.

*** WHY THE SUITE EXISTS AT ALL. *** This project has produced THREE
FALSE PASSES IN A ROW, and each one had the same shape: a boolean that
returned 0.000000 mm3 for a reason that had nothing to do with
clearance. Once the drum was built in its LOCAL frame (so the bore was
cut nowhere near it), once the core was walked the WRONG WAY through
the drum (so it was built in the wrong end), and once the check
compared against a law that was not the law the part was built with.
**So EVERY clearance check in this suite has a NEGATIVE CONTROL beside
it, and a check whose control does not fire is a FAILURE, not a
pass.** See [[a-zero-interference-needs-a-negative-control]].

THE CHECKS, IN ORDER
--------------------
  1. THE MODEL's CONSISTENCY: the two copies of `the_span_gap` (in
     `v30_drum` and in `v30_layout`) must agree, or one of them has
     drifted.
  2. THE ARC's SELF-CHECK, ON THE SOLID: the core's departure from
     the drum's axis must be ZERO at the bond and exactly the sag at
     the drum's root-ward face -- and the core must ADVANCE in +X,
     into the drum (the old code walked it the other way, so it was
     built in the wrong end and every check below was vacuous).
  3. THE CORE IN THE DRUM: the curved core inside the truncated drum,
     boolean-intersected -- plus the negative control (the bore
     shrunk by 0.30 mm MUST produce an intrusion).
  4. THE SPINE: the joint's turn must be DERIVED to be exactly
     dTheta, and the arc's axial advance must be the drum plus the
     gap.
  5. THE DRUMS AGAINST EACH OTHER: the two drums in their curled
     positions, at three roll azimuths -- plus the negative control
     (the joint's angle perturbed must produce an interference).
  6. THE LAW: the accumulated core law, the fixed point, the total
     curl, the worst stress.
  7. THE DRIVE: the motor's load.

RUN:  python.exe -X utf8 v30_verify.py
"""
from __future__ import annotations

import gc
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

import cadquery as cq
import v29_arm
import v30_drum as vd
import v30_layout as vl
import v30_spine as vs
import _v29_cad as cad
import v30_const as vconst  # *** THE CONSTANTS' ONE AUTHORITY ***


def _the_report_memory(where: str) -> None:
    """*** REPORT THE MEMORY, *** AND **COLLECT** WHAT IS **FREE**. ***

    *** (2026-12-05) *** THIS VERIFY WAS **KILLED BY WINDOWS** (*** the
    *** event log's 2004, *** 5.59 GB ***) *** IN THE MIDDLE OF SECTION
    *** 5, *** WHICH IS THE **96 BOOLEAN INTERSECTIONS** *** OVER THE
    *** **33 DRUMS**. *** *** AND A PROCESS THAT VANISHES LEAVES **NO
    *** *** TRACE**: *** THE LOG's LAST LINE IS THE MATRIX's HEADER, *** AND
    *** *** THAT SAYS **NOTHING** ABOUT **WHERE** IT DIED. *** *** SO THE
    *** *** MEMORY GOES **INTO THE LOG**, *** AT EVERY PHASE BOUNDARY.

    *** AND `gc.collect()` IS **NOT** COSMETIC: *** OCC's BOOLEANS LEAVE
    *** *** PYTHON OBJECTS HOLDING **C** MEMORY, *** AND WITHOUT THE
    *** *** COLLECT THE PHASES' TEMPORARIES **ACCUMULATE** *** AND THE
    *** *** PEAK GROWS WITH EVERY SECTION.
    """
    gc.collect()
    try:
        import psutil
        _mb = psutil.Process().memory_info().rss / (1024.0 * 1024.0)
    except Exception:
        _mb = float("nan")
    print("     *** the memory at %-28s %8.1f MB ***" % (where, _mb))


E = vconst.E
STRENGTH = vconst.STRENGTH
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
TH = math.radians(DTHETA)
OK = True


NOTES = []


def say(ok, what, detail="", expect=None):
    """Record one check, and ACCUMULATE the overall verdict.

    *** THE COUNT MUST BE HERE. *** The module printed each check's
    *** verdict and set a global `OK`, but it never said HOW MANY checks
    *** there were -- so a check that was added and never wired in would
    *** be invisible, and a check that ran but was not counted would be
    *** invisible too. *** See
    *** [[a-check-that-is-not-counted-is-not-a-check]].

    *** AND THE ACCUMULATION MUST BE INSIDE THIS FUNCTION. *** Writing
    *** `OK = OK and say(...)` SHORT-CIRCUITS: once `OK` is False,
    *** `say` is never called again, so the tally under-counts EXACTLY
    *** WHEN SOMETHING FAILED. *** A tally that shrinks when you break
    *** something cannot be trusted to report a failure. *** See
    *** [[a-tally-that-shrinks-when-you-break-something-is-a-broken-tally]].
    """
    global OK
    # *** THE SAME FOUR KEYS AS EVERY OTHER MODULE. *** The verify used
    # *** to file its checks under `the_detail`, and every other one of
    # *** the fifteen modules used `the_expect` and `the_got`. *** So a
    # *** reader scanning for `the_expect` would have found this
    # *** module's ~17 checks MISSING -- and a missing key reads as
    # *** "no failures". *** See
    # *** [[every-artefact-must-carry-the-same-three-keys]].
    #
    # *** AND `the_expect` MUST SAY WHAT WAS EXPECTED, NOT "it passes".
    # *** The detail is WHAT WAS GOT; the expectation is what the
    # *** number was compared AGAINST. *** A reader who cannot see the
    # *** threshold cannot tell how much margin there was.
    NOTES.append({"the_check": what,
                  "the_expect": (expect if expect is not None
                                 else "the check must hold"),
                  "the_got": detail,
                  "the_detail": detail,
                  "the_pass": bool(ok)})
    if not ok:
        OK = False
    print("  [%s] %-52s %s" % ("PASS" if ok else "FAIL", what, detail))


def the_arc_envelope(R, a1, r_core, nt=600, np=180):
    """The TRUE radial demand of the curved core on the bore.

    *** THIS IS THE INDEPENDENT CHECK ON THE BORE's LAW. *** The law
    says `max(r_core + sag, r_core/cos(a1))`. This computes the real
    envelope -- the maximum distance from the drum's axis of any point
    of the core's tube -- by sampling the tube's surface, so the law
    is checked against the geometry rather than against itself.

    The tube is a circle of radius r_core about the arc's centreline
    `C(t) = (R sin t, R(cos t - 1))`, with the in-plane normal
    `(-sin t, cos t)` and the out-of-plane binormal `(0, 0, 1)`.
    """
    worst = 0.0
    for i in range(nt + 1):
        t = a1 * i / nt
        cy = R * (math.cos(t) - 1.0)
        for k in range(np):
            phi = 2.0 * math.pi * k / np
            py = cy + r_core * math.cos(phi) * math.cos(t)
            pz = r_core * math.sin(phi)
            worst = max(worst, math.hypot(py, pz))
    return worst


def the_sampled_indices(n):
    """THE DRUMS THE CHECKS SAMPLE, DERIVED FROM THE UNIT COUNT.

    *** (2026-12-03) *** THIS USED TO BE THE HARD-CODED LIST
    *** (0, 10, 20, 30, 40, n-1), IN FOUR PLACES. *** *** IT FIT THE
    *** OLD 52 UNIT COUNT *** AND CRASHED WITH AN INDEXERROR AT 30
    *** UNITS. *** *** THE DESIGN's UNIT COUNT IS A PARAMETER, *** so
    *** THE INDICES MUST BE DERIVED FROM IT. ***

    *** AND ONE LIST IN FOUR PLACES IS FOUR COPIES OF A CONSTANT, ***
    *** WHICH IS THE SIGNAL TO MAKE IT AN IMPORT. ***

    *** AND THEY NEVER REPEAT: *** A CHECK THAT SAMPLES THE SAME
    *** DRUM THREE TIMES IS ONE CHECK WEARING THREE HATS.
    """
    _frac = (0.0, 0.25, 0.5, 0.75, 1.0)
    return sorted(set(min(n - 1, int(round(f * (n - 1))))
                      for f in _frac))


def main() -> int:
    print("=" * 78)
    print("V30's VERIFICATION SUITE")
    print("=" * 78)
    print()
    print("  *** EVERY CLEARANCE CHECK BELOW HAS A NEGATIVE CONTROL.")
    print("  *** A CHECK WHOSE CONTROL DOES NOT FIRE IS A FAILURE.")
    print()

    # *** THE NOTES MUST START EMPTY. *** `NOTES` is module-level, so a
    # *** second call to `main()` in the same process would APPEND to
    # *** the first run's checks -- and the tally would count every
    # *** check twice. *** A count that grows when you run it twice is
    # *** a count measuring the wrong thing. *** See
    # *** [[a-counter-in-the-worker-measures-calls-not-the-part]].
    del NOTES[:]
    global OK
    OK = True

    lay = vl.the_layout()
    spine = vs.Spine(lay)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    sags = vl.the_sags(lay, lengths, gaps, bonds)
    angles = vl.the_angles(lay, lengths, gaps, bonds)

    # ---- 1. the model's consistency ------------------------------------
    print("  1. THE MODEL's CONSISTENCY")
    print()
    worst = 0.0
    for j in range(n):
        worst = max(worst, abs(vd.the_span_gap(lay, j) - gaps[j]))
    say(worst < 1e-12, "the two copies of the_span_gap agree",
        "the worst difference %.2e mm" % worst,
        "the difference < 1e-12 mm")
    print()

    # ---- 2. the arc's self-check, on the solid -------------------------
    print("  2. THE ARC's SELF-CHECK, ON THE SOLID")
    print()
    print("     %-5s %10s %10s %10s %10s %s"
          % ("drum", "the sag", "the far", "the bond", "the x", "verdict"))
    print()
    arc_ok = True
    for j in the_sampled_indices(n):
        u = lay.unit(j)
        # *** THE SAG MUST COME FROM THE LAYOUT, NOT FROM A PARALLEL
        #     RECOMPUTATION. *** The root drum has NO span -- it is the
        #     rigid root assembly -- so the layout's sag for it is 0,
        #     and the arc's self-check must compare the solid against
        #     THAT. *** The first version called `the_unit_geometry`
        #     here, which MANUFACTURES a span out of the root drum's
        #     length (a gap of 0 puts the whole 30 deg inside the
        #     drum) and returned a sag of 19.05 mm -- so the check
        #     was comparing a straight core against a bent core's
        #     sag. *** That is the same class of error as the
        #     interference it was guarding: a quantity recomputed in
        #     parallel with the law instead of read from it. ***
        sag = sags[j]
        R, a1, _sag = vd.the_unit_geometry(u.length, gaps[j], bonds[j])
        core = vd.build_the_curved_core(lay, j, radii[j], l_bond=bonds[j])
        cb = core.BoundingBox()
        # *** THE ARC CURVES TOWARDS -y. *** `build_the_curved_core`
        # puts the arc's centre at `(x_bond, -R)`, so the core's
        # centreline leaves the axis towards -y and the tube's extremes
        # are: the far end at `ymin + r_core` and the bond end at
        # `ymax - r_core`.
        #
        # *** THE FIRST VERSION HAD THE SIGNS SWAPPED, AND SO IT
        # REPORTED "the far 0.0000" AND "the bond -0.3718" FOR EVERY
        # DRUM -- which is the ARC'S SIGN, NOT A DEFECT. *** The
        # numbers are right once they are read against the arc's
        # direction.
        far = cb.ymin + radii[j]
        at_bond = cb.ymax - radii[j]
        # *** THE CORE DEPARTS TOWARDS -y, SO THE DEPARTURE IS NEGATIVE.
        # *** The SAG IS A MAGNITUDE: the radial distance from the
        # axis, which is what the bore has to clear. So the check is
        # on the MAGNITUDE, and the SIGN is checked separately -- it
        # must be the SAME at every drum, because the bore's law is
        # `r_core + sag` and it would be wrong if the core bulged
        # INWARD at some drums.
        far_mag = abs(far)
        the_sign = -1.0 if far < 0.0 else 1.0
        # *** AND THE CORE MUST ADVANCE IN +X -- INTO THE DRUM. *** The
        # old code walked the arc towards -X, so the core was built in
        # the drum's WRONG END, and every clearance check below was
        # vacuous.
        #
        # *** AND THE ADVANCE IS THE WHOLE DRUM. *** The straight bond
        # (length `l_bond`) plus the arc's axial advance (`R*sin(a1)`)
        # is the drum's length -- the axial relation. (The first
        # version compared only the arc's part against the whole
        # drum, and it was wrong by the bond's length.)
        advances = abs((cb.xmax - u.x_start) - u.length) < 0.05
        # *** THE TOLERANCE MUST ALLOW FOR THE ARC's DISCRETISATION. ***
        # The core is a ruled loft through N_ARC stations, so the
        # chord's sagitta shortens the arc by `R*(1-cos(a1/2N))` --
        # 0.0217 mm at the root, with 48 stations on a 131.6 mm arc.
        # The first version used a flat 0.02 mm tolerance and so
        # failed the root drum by 0.0012 mm -- a discretisation
        # artefact, not a defect.
        tol = R * (1.0 - math.cos(0.5 * a1 / vd.N_ARC)) + 0.002
        # *** THE ROOT DRUM'S CORE IS STRAIGHT, SO IT HAS NO SIGN. ***
        # A straight cylinder's extremes are at `ymin + r` and
        # `ymax - r`, both exactly 0.0 -- the sign test would read
        # "+1" and fail, which would be an artefact of the ROOT
        # DRUM's nature, not a defect. So the sign is required only
        # on the drums that actually curve.
        the_sign_ok = (the_sign == -1.0) or (j >= n - 1)
        good = (abs(far_mag - sag) < tol) and (abs(at_bond) < tol)             and advances and the_sign_ok
        arc_ok = arc_ok and good
        print("     %-5d %10.4f %10.4f %10.4f %10.3f %s"
              % (j, sag, far, at_bond, cb.xmax - u.x_start,
                 "OK" if good else "*** WRONG ***"))
    print()
    say(arc_ok, "the core's arc is right on every drum",
        "" if arc_ok else "the checks below are VACUOUS",
        "the arc is right on EVERY drum")
    print("     *** THE CORE DEPARTS TOWARDS -y AT EVERY DRUM (the sign")
    print("     *** is uniform, so the bore's law `r_core + sag` holds")
    print("     *** at every drum and not inward at some). ***")
    if not arc_ok:
        print()
        print("  *** THE ARC IS WRONG: THE CLEARANCE CHECKS BELOW MEAN")
        print("  *** NOTHING, AND THE SUITE STOPS HERE. ***")
        return 1
    print()

    # ---- 3. the core in the drum ---------------------------------------
    print("  3. THE CORE IN THE TRUNCATED DRUM")
    print()
    print("     %-5s %10s %10s %10s %12s %14s"
          % ("drum", "r_core", "r_bore", "the sag", "the intrus.",
             "the control"))
    print()
    inter_ok = True
    ctrl_ok = True
    for j in the_sampled_indices(n):
        u = lay.unit(j)
        # *** THE ROOT DRUM HAS NO SPAN. *** It is the rigid root
        # assembly: its sag is 0 and its angle is 0, so its bore is
        # `r_core + CLEAR` and nothing else. The first version of
        # this check called `the_unit_geometry` on it -- which
        # manufactures a SPAN out of the root drum's length and gives
        # a sag of 19.05 mm, so the bore came out at 33.06 instead of
        # 14.02. It was over-conservative rather than dangerous, but
        # it was wrong, and it is the same class of error as the
        # others: **a quantity recomputed in parallel with the law
        # instead of read from it.** The shared layout's `sags` and
        # `angles` already handle the root drum, so they are used.
        rc = radii[j]
        core = vd.build_the_curved_core(lay, j, rc, l_bond=bonds[j])
        rb = vd.the_bore_radius(rc, sags[j], angles[j])
        drum = vd.build_v30_drum(lay, j, rb + vd.the_wall(u.r_out_max), rb)
        # *** THE BOOLEAN MUST BE GUARDED. *** An OCC `intersect` that
        # *** fails can return the SOLID UNCHANGED rather than raising
        # *** -- and an unchanged drum reports a huge intrusion, while a
        # *** degenerate one raises "Null TopoDS_Shape object". *** And
        # *** `inter is not None` does NOT catch either: a failed
        # *** boolean that returns the drum is not None, and its volume
        # *** is the drum's whole volume. *** So the guard has to be an
        # *** EXCEPTION HANDLER, and a failure must be a FAILURE --
        # *** never a small number. *** See
        # *** [[v30-a-second-copy-of-the-drum-kept-the-old-face-law]].
        try:
            inter = drum.intersect(core)
            v = inter.Volume() if inter is not None else 0.0
            if inter is None:
                v = float("nan")
        except Exception as e:
            v = float("nan")
            print("     *** THE BOOLEAN FAILED AT THE DRUM %d: %s" % (j, e))
        # *** THE NEGATIVE CONTROL MUST BE RELATIVE, NOT ABSOLUTE. ***
        # The first version shaved a FIXED 0.30 mm off the bore -- and
        # on the drums whose margin is larger than that (the unit 30's
        # is 0.68 mm and the unit 40's is 1.49 mm) the core still
        # fitted, so **the control did not fire and the test was
        # vacuous on exactly the drums that matter most.** The control
        # now shrinks the bore until it is BELOW the core's envelope,
        # so it must fail everywhere.
        if j >= n - 1:
            env = rc
        else:
            R0, a10, _s = vd.the_unit_geometry(lengths[j], gaps[j],
                                               bonds[j])
            env = the_arc_envelope(R0, a10, rc)
        rb1 = env - 0.10
        drum1 = vd.build_v30_drum(lay, j, rb1 + vd.the_wall(u.r_out_max), rb1)
        # *** THE CONTROL's BOOLEAN NEEDS THE SAME GUARD. *** A failed
        # *** boolean that returned the drum UNCHANGED would report a
        # *** LARGE intrusion -- which would look like the control
        # *** firing when it did not. *** A failed boolean must be a
        # *** failure, never a number.
        try:
            inter1 = drum1.intersect(core)
            v1 = inter1.Volume() if inter1 is not None else 0.0
            if inter1 is None:
                v1 = float("nan")
        except Exception as e:
            v1 = float("nan")
            print("     *** THE CONTROL's BOOLEAN FAILED AT THE DRUM %d: %s"
                  % (j, e))
        # *** A NaN IS NEITHER A PASS NOR A FAILURE. *** It is a GAP IN
        # *** THE EVIDENCE, and it must be reported as one. *** `nan`
        # *** compares false against everything, so both `v < 1e-6` and
        # *** `v1 > 1e-6` are False for it -- which is right for the
        # *** control (a broken control has not fired) but WRONG for
        # *** the interference (a broken measurement has not passed
        # *** either). *** So the interference is checked explicitly.
        good = (v == v) and (v < 1e-6)
        fired = (v1 == v1) and (v1 > 1e-6)
        if v != v:
            print("     *** THE INTERFERENCE AT THE DRUM %d WAS NOT "
                  "MEASURED ***" % j)
        inter_ok = inter_ok and good
        ctrl_ok = ctrl_ok and fired
        print("     %-5d %10.4f %10.4f %10.4f %12.6f %14.6f %s"
              % (j, rc, rb, sag, v, v1, "" if (good and fired)
                 else ("*** THE INTERFERENCE ***" if not good
                       else "*** THE CONTROL DID NOT FIRE ***")))
    print()
    say(inter_ok, "the core never touches the bore",
        "" if inter_ok else "there is an intrusion",
        "0 mm^3 of intrusion at every drum")
    say(ctrl_ok, "the NEGATIVE CONTROL fired on every drum",
        "" if ctrl_ok else "the test is BROKEN",
        "the control fires at EVERY drum")
    print()

    # ---- 3a. THE DRUM MUST BE ONE SOLID --------------------------------
    print("  3a. THE DRUM IS ONE PIECE")
    print()
    # *** THE FIFTH FALSE PASS. *** The author's measured section is a
    # CONCAVE TRIANGLE -- three lobes at 0/120/240 deg and three flats
    # at 60/180/300 deg whose radius is only 0.4748 * r_out. Topology
    # (B) needs a ROUND bore on the axis, and `r_bore` is 0.48..0.55
    # of r_out over the arm -- **LARGER than the waist**. So the bore
    # cut through the concave corners and **split the drum into three
    # pieces, on 33 of the 42 drums.**
    #
    # AND EVERY CHECK STILL PASSED, because the fragments do not touch
    # the core: the check was measuring the pieces, not the drum.
    #
    # So the drum's SOLID COUNT is now a check in its own right.
    print("     %-5s %10s %10s %8s %12s"
          % ("drum", "r_out", "r_bore", "solids", "the volume"))
    print()
    one_ok = True
    for j in the_sampled_indices(n):
        u = lay.unit(j)
        rb = vd.the_bore_radius(radii[j], sags[j], angles[j])
        rf = rb + vd.the_wall(u.r_out_max)
        drum = vd.build_v30_drum(lay, j, rf, rb)
        ss = drum.Solids()
        good = len(ss) == 1
        one_ok = one_ok and good
        print("     %-5d %10.4f %10.4f %8d %12.1f %s"
              % (j, u.r_out_max, rb, len(ss),
                 sum(s.Volume() for s in ss), "" if good
                 else "*** SPLIT INTO %d ***" % len(ss)))
    print()
    say(one_ok, "every drum is ONE solid",
        "" if one_ok else "the bore split the drum",
        "1 solid per drum")
    print("     *** THE HUB SECTION (the author's lobes with the waist")
    print("     *** filled in to r_face) IS WHAT MAKES THIS TRUE. ***")
    print()

    # ---- 3b. the bore's law against the true envelope -------------------
    print("  3b. THE BORE's LAW, AGAINST THE TRUE ENVELOPE")
    print()
    print("     %-5s %11s %11s %11s %11s"
          % ("drum", "the law", "the envelope", "the margin",
             "the tilted"))
    print()
    law_ok = True
    for j in the_sampled_indices(n):
        u = lay.unit(j)
        if j >= n - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(u.length, gaps[j], bonds[j])
        rc = radii[j]
        law = vd.the_bore_radius(rc, sag, a1)
        # *** THE ROOT DRUM HAS NO SPAN, SO ITS CORE IS STRAIGHT. ***
        env = rc if j >= n - 1 else the_arc_envelope(R, a1, rc)
        tilted = rc / max(1e-6, math.cos(a1))
        good = law >= env - 1e-9
        law_ok = law_ok and good
        print("     %-5d %11.4f %11.4f %11.4f %11.4f %s"
              % (j, law, env, law - env, tilted, "" if good
                 else "*** TOO SMALL ***"))
    print()
    say(law_ok, "the bore's law clears the true envelope",
        "" if law_ok else "the law is optimistic",
        "the envelope is inside the bore at every drum")
    print()

    # ---- 4. the spine ----------------------------------------------------
    print("  4. THE SPINE: THE TURN IS DERIVED, NOT PRESCRIBED")
    print()
    # *** THE EXPECTED TURN IS THE LAYOUT's OWN. *** (2026-12-03) *** This
    # *** check HARDCODED 30 deg, *** but the layout's turn is
    # *** `lay.dtheta_deg` -- 1230 deg over (n - 1) joints, which is
    # *** 24.1176 deg at 51 units, NOT 30. *** *** SO THE CHECK WAS
    # *** COMPARING THE SPINE AGAINST A CONSTANT THAT IS NOT THE LAW,
    # *** and it reported a 5.88 deg error on a spine that was exactly
    # *** right. *** *** THE MEASUREMENT CONFIRMS IT: *** 30.000000 -
    # *** 1230/51 = 5.882353 deg, *** which is the error it reported. ***
    # *** SEE [[a-check-must-measure-against-the-law-it-verifies]].
    the_turn_deg = lay.dtheta_deg
    worst = 0.0
    for j in range(n - 1):
        a = spine.the_drum(j)["ang"]
        b = spine.the_drum(j + 1)["ang"]
        worst = max(worst, abs(math.degrees(b - a) - the_turn_deg))
    say(worst < 1e-9, "every joint turns exactly the layout's turn",
        "the worst error %.2e deg" % worst,
        "the error < 1e-9 deg at every joint (the turn %.6f deg)"
        % the_turn_deg)
    # *** THE NEGATIVE CONTROL FOR THE TURN. *** (2026-12-03) *** A CHECK
    # *** THAT CANNOT FAIL IS NOT A CHECK, *** and this one compared the
    # *** spine against a HARDCODED 30 deg *** that was not the law. *** So
    # *** it reported a 5.88 deg error on a spine that was exactly right.
    # *** *** THE CONTROL: *** THE OLD, WRONG EXPECTATION (30 deg) MUST
    # *** FAIL AGAINST THIS SPINE. *** If it ever passes, the check has
    # *** stopped testing anything. ***
    # *** (2026-12-05) *** AND **THE CONTROL's OWN EXPECTATION WAS **A
    # *** *** HARD-CODED 30 DEGREES** -- *** AND **THAT IS **A SECOND COPY
    # *** *** OF **A TURN**, *** AND **IT IS **THE ONE** THAT **THE CONSTANT
    # *** *** SCANNER FLAGGED**. *** *** BUT THE CONTROL **NEEDS** A TURN
    # *** *** THAT IS **NOT THE LAYOUT's** -- *** OTHERWISE IT IS VACUOUS.
    # *** *** *** AND **A HARDCODED "WRONG" NUMBER** IS **NOT THE SAME AS
    # *** *** *** A **DERIVED** ONE**: *** THE HARDCODED 30 IS **CORRECT
    # *** *** *** ONLY** *** WHILE **THE LAYOUT's TURN IS **14***, *** AND
    # *** *** *** THE DAY **THE LAYOUT MOVES TO 30** *** THE CONTROL
    # *** *** *** **STOPS FIRING** *** AND *** **THE CHECK DIES SILENTLY**.
    # *** *** *** SEE
    # *** *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    # ***
    # *** *** SO THE CONTROL's TURN IS **DERIVED**: *** A TURN THAT IS
    # *** *** *** **GUARANTEED DIFFERENT** *** FROM **THE LAYOUT's** -- *** THE
    # *** *** *** LAID-OVER-ONE IS **THE DESIGN's OWN TURN PLUS ONE DEGREE**,
    # *** *** *** WHICH **IS DIFFERENT BY CONSTRUCTION** *** AND **WILL
    # *** *** *** STAY DIFFERENT** *** WHATEVER **THE POINT BECOMES**.
    _ctrl_turn = the_turn_deg + 1.0
    ctrl_worst = 0.0
    for j in range(n - 1):
        a = spine.the_drum(j)["ang"]
        b = spine.the_drum(j + 1)["ang"]
        ctrl_worst = max(ctrl_worst, abs(math.degrees(b - a) - _ctrl_turn))
    ctrl_fired = ctrl_worst > 1e-6
    say(ctrl_fired, "the NEGATIVE CONTROL for the turn fired",
        "" if ctrl_fired else "the test is BROKEN",
        "a wrong expectation (%.1f deg against the layout's %.1f) FAILS "
        "against this spine (the error %.6f deg)"
        % (_ctrl_turn, the_turn_deg, ctrl_worst))
    worst = 0.0
    for j in range(n - 1):
        u = spine.spans[j]
        adv = u["L_bond"] + u["the_drum_advance"] + u["the_gap_advance"]
        worst = max(worst, abs(adv - (u["L_drum"] + u["gap"])))
    say(worst < 1e-9, "the arc's axial advance is the drum plus the gap",
        "the worst error %.2e mm" % worst,
        "the error < 1e-9 mm at every joint")
    worst = 0.0
    for j in range(n - 1):
        u = spine.spans[j]
        d = spine.the_drum(j)
        nx, ny = -d["d"][1], d["d"][0]
        p0 = u["the_bond_start"]
        e0 = abs((p0[0] - d["p_tip"][0]) * nx + (p0[1] - d["p_tip"][1]) * ny)
        # *** THE SAG IS AT `t = a1`, THE DRUM's ROOT-WARD FACE. *** The
        # span's end (`t = a1 + a2`) is the NEXT drum's tip-ward face,
        # which is further along the arc and so further from this
        # drum's axis. (The first version measured at the span's end,
        # and reported a 6.55 mm error that does not exist.)
        p1 = spine.the_arc_point(j, u["a1"])
        e1 = abs((p1[0] - d["p_tip"][0]) * nx + (p1[1] - d["p_tip"][1]) * ny)
        worst = max(worst, max(e0, abs(e1 - u["sag"])))
    say(worst < 1e-9, "the departure is 0 at the bond and the sag at the far",
        "the worst error %.2e mm" % worst,
        "the error < 1e-9 mm at every drum")
    print()

    # ---- 5. the drums against each other --------------------------------
    _the_report_memory("before section 5")
    print("  5. THE DRUMS AGAINST EACH OTHER, IN THE CURLED STATE")
    print()
    print("     %-5s %14s %14s %14s"
          % ("joint", "roll 0", "roll 120", "roll 240"))
    print()
    import v30_kinematics as vk
    import v30_cad as vc

    # *** THE CHECK MUST BE MEASURED ON THE V30's OWN DRUM. ***
    # *** This section used `_v29_cad.build_drum` -- the V29's drum:
    #     the full-length, un-truncated barrel with the author's
    #     CONCAVE section and the V29's cavity. *** But the V30's drum
    #     is TRUNCATED (its root-ward end is cut back so the core can
    #     curve) and it has the HUB section. *** So the check was
    #     measuring clearance on a DIFFERENT PART from the one that
    #     gets printed -- the same class of error as the four V30
    #     false passes before it. ***
    # *** AND THE RULE IS THE ONE THE REPO KEEPS RE-LEARNING: A CHECK
    #     MUST MEASURE THE ARTEFACT, NOT A COPY OF IT. *** So the drums
    #     come from `v30_cad.build_v30_drum_at` -- THE PRODUCER --
    #     which is also where the cavity and the channel are cut. ***
    def the_v30_drum(j):
        """Drum j as the producer builds it: placed on the spine."""
        u = lay.unit(j)
        rc = radii[j]
        rb = vd.the_bore_radius(rc, sags[j], angles[j])
        rf = rb + vd.the_wall(u.r_out_max)
        # *** THE UNPLACED DRUM. *** `build_v30_drum_at` would place it
        # on the spine, and then `vk.place` would place it AGAIN --
        # which is what happened, and it moved every drum off its
        # joint. *** So the drum is built in its OWN frame and placed
        # exactly once, by the caller. ***
        return vc.build_the_drum_cached(lay, j, rf, rb)

    # *** AND THE DRUMS ARE CACHED **ON DISK**, BY THE PRODUCER: *** SEE
    # *** `v30_cad.build_the_drum_cached`. *** *** SO **THIS MODULE'S OWN
    # *** IN-MEMORY `_drum_cache`** WAS **REDUNDANT** *** AND WAS **THE
    # *** MEMORY LEAK**: *** IT HELD **EVERY** DRUM -- **EACH** ONE **A
    # *** BOOLEAN-HEAVY SOLID** WITH **ITS** CAVITY AND **ITS** CHANNEL --
    # *** *** ALIVE FOR THE WHOLE SECTION, *** AND THE SECTION THEN RAN
    # *** **TWO** FULL PASSES (*** THE MEASUREMENT *** AND **THE NEGATIVE
    # *** CONTROL ***), *** AND **THAT** IS WHAT WINDOWS KILLED AT **5.59
    # *** GB**. *** *** SEE
    # *** *** [[the-oom-killer-leaves-no-trace-in-the-log]] *** AND
    # *** *** [[a-stale-cache-hides-the-fix-it-was-built-by]].
    _drum_cache = {}

    def the_cached_drum(j):
        """THE DRUM, FROM THE **ON-DISK** CACHE, **NOT HELD** FOREVER.

        *** AND THE SLIDING WINDOW IS THE POINT: *** ONLY **TWO** DRUMS
        *** ARE ALIVE AT ONCE (*** THE ONE BEING MEASURED *** AND **THE ONE
        *** IT IS MEASURED AGAINST ***), *** AND BOTH ARE **DROPPED** AS
        *** SOON AS THE JOINT IS DONE. *** *** THE ON-DISK CACHE MAKES
        *** THAT FREE: *** RE-READING A BREP IS **CHEAP** NEXT TO A
        *** BOOLEAN. *** *** AND **THE MEASUREMENT AND THE CONTROL ARE
        *** NOW **ONE PASS**: *** THEY SHARE **THE SAME** TWO DRUMS, *** SO
        *** THE CONTROL'S SECOND SET OF BOOLEANS IS **GONE**, *** AND THE
        *** PEAK IS **HALVED** AGAIN.
        """
        return the_v30_drum(j)

    worst = 0.0
    worst_j = -1
    worst_roll = 0.0
    # *** EVERY MEASUREMENT IS KEPT, SO A FAILED BOOLEAN CAN BE COUNTED.
    # *** A NaN in here means "not measured", and the verdict below
    # *** treats it as a failure, not as a zero.
    all_vals = []
    # *** AND THE **CONTROL's** RESULTS ARE COLLECTED **HERE**, *** IN THE
    # *** SAME LOOP, *** SO **ONE** PAIR OF DRUMS SERVES **BOTH**.
    ctrl_vals = []
    for j in range(n - 1):
        st = vk.the_state(lay, spine, j)
        vals = []
        # *** (2026-12-05) *** AND THE **TWO** DRUMS ARE **BUILT ONCE PER
        # *** JOINT**, *** AND THE **THREE** ROLLS **REUSE** THEM, *** AND
        # *** THE **CONTROL** **REUSES** THEM TOO. *** *** THE OLD CODE
        # *** BUILT **TWO** DRUMS **PER ROLL** (*** SIX PER JOINT ***) ***
        # *** AND THEN RAN **A SECOND PASS** FOR THE CONTROL (*** TWO MORE
        # *** ***), *** AND HELD **EVERYTHING** IN `_drum_cache`. *** *** NOW
        # *** **TWO** DRUMS ARE ALIVE AT ONCE, *** AND THEY ARE **DROPPED**
        # *** AT THE END OF THE JOINT. *** *** SEE
        # *** *** [[the-oom-killer-leaves-no-trace-in-the-log]].
        _dj = the_cached_drum(j)
        _dj1 = the_cached_drum(j + 1)
        for roll in (0.0, 120.0, 240.0):
            # *** BOTH DRUMS ARE PLACED ON THE SPINE. *** The first
            # version left drum j in the LAYOUT's frame and put drum
            # j+1 in the SPINE's frame. The spine is built from the
            # TIP and the layout from the ROOT, so the frames differ
            # by 0.189 mm at the tip -- and by MILLIMETRES at every
            # other joint. **So 40 of the 41 joints reported
            # 0.000000 mm3 because the two solids were nowhere near
            # each other: the check was VACUOUS.** See
            # [[v30-the-interference-check-mixed-two-frames]].
            d0 = spine.the_drum(j)
            d1 = spine.the_drum(j + 1)
            a = vk.place(cq.Workplane("XY").newObject([_dj]),
                         st["u0"], d0["p_tip"], d0["ang"], 0.0).val()
            b = vk.place(cq.Workplane("XY").newObject([_dj1]),
                         st["u1"], d1["p_tip"], d1["ang"], roll).val()
            # *** THE BOOLEAN MUST BE GUARDED. *** This is THE check --
            # *** the 3D joint interference, the whole reason the verify
            # *** suite exists. *** A failed OCC `intersect` that returns
            # *** the SOLID UNCHANGED would report a huge number, and a
            # *** degenerate one raises "Null TopoDS_Shape object" and
            # *** `inter is not None` would read the exception as 0.0 --
            # *** WHICH READS AS "NO INTERFERENCE". *** So the failure
            # *** must be a NaN, and the verdict must treat a NaN as
            # *** "NOT MEASURED", not as a pass. *** See
            # *** [[v30-a-second-copy-of-the-drum-kept-the-old-face-law]].
            try:
                inter = a.intersect(b)
                _v = inter.Volume() if inter is not None else 0.0
                if inter is None:
                    _v = float("nan")
            except Exception as e:
                _v = float("nan")
                print("     *** THE BOOLEAN FAILED AT THE JOINT %d (the "
                      "roll %.0f deg): %s" % (j, roll, e))
            vals.append(_v)
            all_vals.append(_v)
            if _v == _v and _v > worst:
                worst = _v
                worst_j = j
                worst_roll = roll
            # *** AND THE **PLACED** SOLIDS ARE **DROPPED** AT ONCE: *** THEY
            # *** ARE **THE BOOLEAN's** INPUTS, *** AND THE BOOLEAN IS
            # *** **DONE** WITH THEM.
            del a, b, inter
        # ---- AND THE NEGATIVE CONTROL, **IN THE SAME LOOP** ----------
        # *** THE CONTROL: *** **flatten the joint** -- put drum j+1 at
        # *** drum j's own angle, *** so the two drums are COAXIAL and
        # *** overlap heavily. *** That must produce a large
        # *** interference at EVERY joint. *** *** AND IT **SHARES** THE
        # *** **TWO** DRUMS *** WITH THE MEASUREMENT ABOVE, *** SO IT COSTS
        # *** **ONE** BOOLEAN, *** NOT **A SECOND PASS**. *** *** SEE
        # *** *** [[v30-the-interference-check-mixed-two-frames]].
        # *** *** OCCT CAN RETURN A NULL SHAPE FOR TWO COINCIDENT SOLIDS.
        # *** The first version of this control put drum j+1 exactly on
        # *** top of drum j -- perfectly coaxial, perfectly overlapping --
        # *** and OCCT's `intersect` raised "Null TopoDS_Shape object"
        # *** instead of returning the overlap. So the control is now
        # *** **slightly rotated** (1 deg instead of 30), which still
        # *** overlaps heavily but is not a degenerate coincidence.
        a = vk.place(cq.Workplane("XY").newObject([_dj]),
                     st["u0"], d0["p_tip"], d0["ang"], 0.0).val()
        b = vk.place(cq.Workplane("XY").newObject([_dj1]),
                     st["u1"], d0["p_tip"], d0["ang"] + math.radians(1.0),
                     0.0).val()
        try:
            inter = a.intersect(b)
            _cv = inter.Volume() if inter is not None else 0.0
            if inter is None:
                _cv = float("nan")
        except Exception:
            # *** A FAILED BOOLEAN IS NOT A SMALL NUMBER. *** It is a gap
            # *** in the evidence. *** `nan` compares false against
            # *** everything, so the control FAILs, which is right: a
            # *** control that could not be measured has not fired. *** SEE
            # *** [[a-failed-occt-boolean-is-not-zero]].
            _cv = float("nan")
        ctrl_vals.append(_cv)
        # *** AND THE JOINT IS DONE: *** THE TWO DRUMS AND THE PLACED
        # *** SOLIDS ARE **DROPPED**, *** SO THE MEMORY DOES NOT GROW WITH
        # *** THE ARM's LENGTH. *** *** THIS IS THE WHOLE FIX.
        del a, b, inter, _dj, _dj1
        if j % 8 == 0 or j == n - 2:
            print("     %-5d %14.6f %14.6f %14.6f" % (j, vals[0], vals[1],
                                                      vals[2]))
        if j % 6 == 0:
            _the_report_memory("in section 5, the joint %d" % j)
    print()
    # *** A NaN IS NOT A PASS. *** If any boolean failed, the number it
    # *** would have produced is UNKNOWN -- and an unknown is not zero.
    # *** The check must FAIL, and it must say why. *** (Without this,
    # *** a failed boolean would be counted as "no interference" -- the
    # *** most expensive kind of false pass.)
    n_nan = sum(1 for v in all_vals if v != v)
    if n_nan:
        say(False, "the drums never touch in the curled state",
            "%d of the %d booleans FAILED -- the interference was NOT "
            "measured" % (n_nan, len(all_vals)),
            "0 mm^3, and every boolean must have SUCCEEDED")
    else:
        say(worst < 1e-6, "the drums never touch in the curled state",
            "the worst %.6f mm3 (the joint %d, the roll %.0f deg)"
            % (worst, worst_j, worst_roll),
            "0 mm^3 over every joint and every roll")

    # *** THE NEGATIVE CONTROL FOR THE INTERFERENCE. *** The check
    # above had reported 0.000000 mm3 at 40 of the 41 joints for a
    # reason that had nothing to do with clearance (the two frames).
    # So it needs a control that PROVES the boolean can see an
    # overlap at these very drums.
    #
    # The control: **flatten the joint** -- put drum j+1 at drum j's
    # own angle, so the two drums are COAXIAL and overlap heavily.
    # That must produce a large interference at EVERY joint.
    print()
    # *** (2026-12-05) *** AND THE CONTROL's BOOLEANS **WERE ALREADY
    # *** RUN**, *** IN THE **SAME LOOP** AS THE MEASUREMENT, *** ON **THE
    # *** SAME TWO DRUMS. *** *** THE OLD CODE RAN **A SECOND FULL PASS**
    # *** FOR THE CONTROL, *** WHICH BUILT **EVERY** DRUM **AGAIN** AND
    # *** HELD **EVERYTHING** -- *** AND **THAT** SECOND PASS IS **WHY
    # *** WINDOWS KILLED THE VERIFY AT **5.59 GB**. *** *** SEE
    # *** *** [[the-oom-killer-leaves-no-trace-in-the-log]].
    ctrl_ok = True
    ctrl_worst = float("inf")
    for j, v in enumerate(ctrl_vals):
        if v == v:
            ctrl_worst = min(ctrl_worst, v)
        if not ((v == v) and (v > 1e-6)):
            ctrl_ok = False
            print("     *** THE CONTROL DID NOT FIRE AT THE JOINT %d"
                  % j)
    say(ctrl_ok, "the NEGATIVE CONTROL fired at every joint",
        "the smallest control %.4f mm3 (the joint flattened)" % ctrl_worst,
        "the control fires at EVERY joint")
    print()

    # ---- 5b. the ANALYTIC JOINT CRITERION ------------------------------
    # *** THE BOOLEAN IS THE TRUTH, BUT IT IS SLOW AND IT CANNOT TELL
    #     YOU WHY. *** So the analytic criterion is checked beside it:
    #     the same geometry, evaluated in closed form.  If the two
    #     disagree at any joint, the criterion is wrong -- and a
    #     criterion that is wrong is worse than no criterion, because
    #     it is faster and looks authoritative.
    #
    # *** AND THE CRITERION IS CHECKED WITH THE PRE-FIX FACES TOO. ***
    # A criterion that says "clear" everywhere is worthless, and the
    # pre-fix faces are a KNOWN-BAD case with a KNOWN boolean answer
    # (joints 0 and 7 overlap, joint 13 does not).  So the criterion
    # must PREDICT the known-bad overlap, or it is not discriminating.
    _the_report_memory("before section 5b")
    print("  5b. THE ANALYTIC JOINT CRITERION, AGAINST THE BOOLEAN")
    print()

    def the_face_radii(j, tip):
        """(the inner radius, the outer radius) of drum j's TIP or ROOT
        face, measured OFF THE SOLID -- because the check must measure
        the artefact, not the layout.

        *** THE JOINT USES TWO DIFFERENT FACES. *** The joint between
        drum j and drum j+1 is drum j's ROOT face and drum j+1's TIP
        face.  The drum's own frame has the tip-ward face at the local
        origin and the root-ward face at `u.length`.
        """
        u = lay.unit(j)
        rb = vd.the_bore_radius(radii[j], sags[j], angles[j])
        rf = rb + vd.the_wall(u.r_out_max)
        s = vc.build_the_drum_cached(lay, j, rf, rb)
        x = 0.0 if tip else u.length
        rmax = 0.0
        rmin = float("inf")
        for f in s.Faces():
            try:
                c = f.Center()
            except Exception:
                continue
            if abs(c.x - x) > 1e-6:
                continue
            for w in f.Wires():
                for e in w.Edges():
                    for p in (e.positionAt(0.5), e.positionAt(0.0),
                              e.positionAt(1.0)):
                        r = math.hypot(p.y, p.z)
                        rmax = max(rmax, r)
                        rmin = min(rmin, r)
        if rmin == float("inf"):
            rmin = 0.0
        return rmin, rmax

    crit_bad = []
    for j in range(n - 1):
        d0 = spine.the_drum(j)
        d1 = spine.the_drum(j + 1)
        # *** DRUM j's ROOT FACE AND DRUM j+1's TIP FACE. ***
        b0, r0 = the_face_radii(j, tip=False)
        b1, r1 = the_face_radii(j + 1, tip=True)
        # *** (2026-12-03) *** IT USED TO SAY "math.radians(30.0)",
        # *** *** WHICH IS THE OLD DESIGN's TURN. *** THE DESIGN
        # *** *** POINT'S TURN WAS 42.41 DEGREES WHEN THIS WAS WRITTEN,
        # *** *** AND IT IS **NOT** 42.41 NOW (*** THE LIVE POINT's TURN
        # *** *** IS 14 DEGREES ***) -- *** AND **A COMMENT THAT NAMES THE
        # *** *** NUMBER IS **THE SAME STALE CONSTANT** *** THE COMMENT IS
        # *** *** COMPLAINING ABOUT, *** JUST IN PROSE ***. *** *** SO THE
        # *** *** COMMENT NAMES NO NUMBER: *** THE TURN IS
        # *** *** `lay.dtheta_deg`, *** AND THE PROSE MUST NOT BECOME A
        # *** *** SECOND COPY OF IT. *** SEE
        # *** *** [[the-design-point-is-a-parameter-not-a-constant]].
        if vd.the_joint_overlaps(d0["p_root"], d1["p_tip"],
                                 math.radians(lay.dtheta_deg), r0, r1,
                                 b0, b1,
                                 d0["ang"]):
            crit_bad.append(j)
    say(not crit_bad,
        "the criterion agrees: no joint overlaps",
        "" if not crit_bad else "the criterion says OVERLAP at %s"
        % crit_bad,
        "the criterion reports no overlap at any joint")

    # *** THE CRITERION's OWN NEGATIVE CONTROL. ***
    #
    # *** (2026-12-03) *** THE OLD CONTROL EVALUATED THE CRITERION ON
    # *** *** THE OLD INFLATED FACES -- "max(prof, fl)", THE PROFILE's
    # *** *** OWN RADIUS -- *** AND IT NEVER FIRED. *** *** MEASURED:
    # *** *** THE OLD FACE IS EXACTLY 1.2000 mm BIGGER THAN THE FIXED
    # *** *** ONE (the wall is 1.5 mm, the end wall is 0.3 mm, and the
    # *** *** OLD LAW DID NOT CAP IT) -- WHICH CONFIRMS THE MEMORY's
    # *** *** "1.2 mm BIGGER". *** *** BUT THE CRITERION STILL DID NOT
    # *** *** FIRE, WITH ANY GROWTH UP TO 5 mm. ***
    #
    # *** THE REASON IS STRUCTURAL. *** THE CRITERION'S OVERLAP NEEDS
    # *** *** THE FACE TO REACH THE CROSSING POINT "Q" -- ITS DISTANCE
    # *** *** "u" FROM DRUM j's AXIS -- *** AND "Q" IS FAR OUTSIDE
    # *** *** EVERY FACE:
    #
    # *** ***     joint 0:  the face 6.05, the crossing u = 11.48
    # *** ***     joint 28: the face 38.60, the crossing u = 71.30
    #
    # *** *** AND THE SECOND CONSTRAINT IS THE ANNULUS: *** THE MATERIAL
    # *** *** EXISTS ONLY BETWEEN THE BORE AND THE OUTER RADIUS, *** so
    # *** *** GROWING THE OUTER RADIUS ALONE CANNOT PRODUCE AN OVERLAP
    # *** *** IF THE BORE IS ALREADY PAST THE CROSSING POINT. *** *** SO
    # *** *** THE OLD CONTROL WAS STRUCTURALLY INCAPABLE OF FIRING. ***
    # *** *** IT WAS NOT A BAD THRESHOLD; *** IT WAS THE WRONG KIND OF
    # *** *** CONTROL. *** SEE [[a-check-that-cannot-fail-is-not-a-check]]
    # *** *** AND [[a-negative-control-that-does-not-fire-usually-
    # *** *** means-the-geometry-is-wrong]].
    #
    # *** THE FIX: *** THE CONTROL MUST ACT ON THE JOINT's GEOMETRY,
    # *** *** NOT ON THE FACE's RADIUS ALONE. *** *** TWO FAMILIES WERE
    # *** *** MEASURED, and BOTH FIRE AT ALL THE JOINTS:
    #
    # *** ***   (A) THE JOINT COLLAPSES: *** THE TWO FACES BECOME
    # *** ***       COINCIDENT -- THE SAME FAILURE THE BOOLEAN's CONTROL
    # *** ***       USES (IT FLATTENS THE JOINT). *** THIS IS THE ONE
    # *** ***       USED. *** IT IS ALSO THE RIGHT ONE: *** IT IS THE
    # *** ***       FAILURE THE CHECK EXISTS TO CATCH -- A JOINT THAT
    # *** ***       CLOSES.
    #
    # *** ***   (C) THE ANNULUS IS REMOVED AND THE FACES REACH "Q":
    # *** ***       also fires everywhere, but it changes the annulus,
    # *** ***       so it no longer tests the annulus logic.
    #
    # *** AND THE TURN MUST BE THE LAYOUT's, *** NOT THE HARDCODED 30
    # *** *** DEGREES: *** THE DESIGN POINT's TURN IS **NOT A CONSTANT**
    # *** *** (*** IT HAS BEEN 42.41 AND IT IS 14 NOW ***), *** so A
    # *** *** HARD-CODED ANGLE IS A STALE CONSTANT *** AND THE CRITERION
    # *** *** MUST BE EVALUATED AT THE ARM's OWN TURN. *** *** AND NOTE
    # *** *** THAT **THE COMMENT ABOVE USED TO NAME 42.41** *** AND **IT
    # *** *** WAS ALREADY STALE** *** -- *** SEE
    # *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    ctrl_bad = []
    for j in range(n - 1):
        d0 = spine.the_drum(j)
        u0 = lay.unit(j)
        b0 = vd.the_bore_radius(radii[j], sags[j], angles[j])
        r0 = b0 + vd.the_wall(u0.r_out_max)
        # *** THE JOINT COLLAPSES: *** THE SECOND FACE IS PUT ON THE
        # *** FIRST ONE's CENTRE, *** so the two faces coincide and the
        # *** criterion MUST report an overlap. *** AND IT USES DRUM
        # *** *** j's OWN FACE FOR BOTH, *** so the control does not
        # *** *** depend on drum j+1 at all.
        if not vd.the_joint_overlaps(d0["p_root"], d0["p_root"],
                                    math.radians(lay.dtheta_deg),
                                    r0, r0, b0, b0,
                                    d0["ang"]):
            ctrl_bad.append(j)
    # *** (2026-12-03) *** THE "%" BINDS TIGHTER THAN THE CONDITIONAL,
    # *** *** so THE MESSAGE WAS PARSED AS "("% ...) if ctrl_bad else
    # *** *** 'NEVER FIRES'", *** AND THE CONTROL *DOES* FIRE WHEN
    # *** *** "ctrl_bad" IS EMPTY -- *** so IT PRINTED "NEVER FIRES"
    # *** *** EXACTLY WHEN IT FIRED MOST. *** A PASS THAT CARRIES THE
    # *** *** FAILURE's WORDS IS A PASS THE READER CANNOT TRUST. ***
    _ctrl_msg = ("the collapsed joint fired the criterion at %d of the "
                 "%d joints" % (n - 1 - len(ctrl_bad), n - 1)
                 if not ctrl_bad else
                 "*** THE CRITERION NEVER FIRES AT %d OF THE %d "
                 "JOINTS ***" % (len(ctrl_bad), n - 1))
    say(not ctrl_bad,
        "the criterion's NEGATIVE CONTROL fired at every joint",
        _ctrl_msg,
        "the criterion MUST fire on a collapsed joint")
    print()

    # ---- 6. the law ------------------------------------------------------
    _the_report_memory("before section 6")
    print("  6. THE CORE's LAW")
    print()
    tensions = vl.the_tensions(n, lay.dtheta_deg)
    # the stress: sigma = M*c/I on the core's outermost fibre
    worst_sigma = 0.0
    worst_j = -1
    for j in range(n):
        rc = radii[j]
        M = m_acc[j]
        I = math.pi * rc ** 4 / 4.0
        sig = M * rc / I
        if sig > worst_sigma:
            worst_sigma = sig
            worst_j = j
    say(worst_sigma < STRENGTH, "the core's stress is under TPU's strength",
        "the worst %.3f MPa (the unit %d) against %.1f"
        % (worst_sigma, worst_j, STRENGTH),
        "the stress < %.1f MPa" % STRENGTH)
    # *** (2026-12-03) *** THE LENGTH's EXPECTATION WAS HARDCODED
    # *** *** AT 1000 mm, *** WHICH WAS THE V29's GLOBAL AND IS NOT
    # *** *** THE DESIGN POINT. *** THE CHECK MUST READ THE DESIGN
    # *** *** POINT, *** or IT ANSWERS A QUESTION ABOUT A DIFFERENT
    # *** *** ARM. *** *** SEE [[a-check-must-measure-against-the-law
    # *** *** -it-verifies]]. *** A CONSTANT IS A SMELL. ***
    # *** (2026-12-03) *** IT USED TO READ "vc.ARM_LENGTH_MM",
    # *** *** AND "vc" WAS "v30_cad" -- WHICH HAS NO SUCH
    # *** *** CONSTANT. *** THE CONSTANTS ARE IN "v30_const",
    # *** *** WHICH IS ALREADY IMPORTED AS "vconst". *** A CHECK
    # *** *** THAT ASKS THE WRONG MODULE FOR THE LAW IS A CHECK
    # *** *** AGAINST A DIFFERENT LAW. *** SEE [[a-check-must-
    # *** *** measure-against-the-law-it-verifies]].
    say(abs(lay.length_mm - vconst.ARM_LENGTH_MM) < 1e-6,
        "the arm is the design point's length",
        "%.6f mm" % lay.length_mm,
        "%.1f mm within 1e-6 mm" % vconst.ARM_LENGTH_MM)
    print()

    # ---- 7. the drive ----------------------------------------------------
    print("  7. THE DRIVE")
    print()
    # *** THE MOTOR'S LOAD IS A TORQUE AT THE SPOOL, NOT AT THE ARM's
    # CABLE HOLE. *** The first version of this check compared the
    # arm's moment at the cable hole (18.45 N*m) with the motor's
    # torque at the spool (0.78 N*m) -- **two different quantities** --
    # and reported a 3500x overload that does not exist.
    #
    # The motor delivers `tau = T * r_spool`, so the tension it can
    # give at the spool is `0.78 / 0.01525` = 51.15 N. And the root's
    # cable tension IS 51.15 N (the law is built from that), so the
    # motor is at **100 %** -- which is the known, deliberate finding:
    # the M2006 is saturated and friction is not a lever. See
    # [[v29-the-motor-is-saturated-at-100-percent]].
    t_root = tensions[-1]
    t_max = 0.78 / (SPOOL_R / 1000.0)
    load = t_root / t_max
    say(load <= 1.0 + 1e-6, "the motor's torque covers the root's tension",
        "the load %.4f N against %.4f N (%.1f %%)"
        % (t_root, t_max, 100.0 * load),
        "the load <= 100 % of the motor's usable torque")
    # and the arm's moment at the cable hole, for the record
    m_root = m_acc[-1]
    print("           the arm's moment at the root's hole: %.2f N*m"
          % (m_root / 1000.0))
    print("     *** THE MOTOR IS AT 100 %%: THAT IS THE KNOWN FINDING,")
    print("     *** AND FRICTION IS NOT A LEVER. ***")
    print()

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n_ in NOTES if not n_["the_pass"])
    print()
    print("  %d checks, %d failures" % (len(NOTES), n_fail))
    print()
    print("  %s" % ("*** ALL GREEN. ***" if OK
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    print()
    out = {"the_ok": OK, "the_worst_interference_mm3": worst,
           "the_worst_stress_mpa": worst_sigma,
           # *** THE DESIGN's STAMP, SO A STALE ARTEFACT CAN NEVER BE READ
           # *** AS THE CURRENT ONE. *** (2026-12-03) *** See
           # *** [[the-committed-artefacts-are-the-old-42-unit-design]].
           "the_design": vl.the_design_stamp(),
           "the_self_check": NOTES, "the_n_checks": len(NOTES),
           "the_n_failures": n_fail}
    (HERE / "_v30_verify.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_verify.json")
    return 0 if OK else 1


if __name__ == "__main__":
    sys.exit(main())
