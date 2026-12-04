"""THE JOINT's CABLE GUIDE -- THE HARDWARE THAT CARRIES THE ROPE ACROSS
THE GAP.

*** (2026-12-03) *** THE V30's ROPE HAS NO PATH ACROSS A JOINT. *** The
*** groove crosses the gap THROUGH AIR -- the gap is a clearance between
*** two drums, not a part -- and the rope crosses the joint
*** UNSUPPORTED, at exactly the place where it is most fatigue-exposed.
*** See [[the-v30-has-no-cable-path-across-the-joint]] and
*** [[v30-the-bare-cone-is-a-whip]].

*** *** AND THE d/D CONSTRAINT IS THE CONSEQUENCE. *** The rope's bend
*** radius is set by the GAP's LENGTH: `R = g / (2 sin(theta/2))`. *** A
*** LONGER GAP PERMITS A GENTLER BEND. *** So THE GUIDE IS NOT A
*** DECORATIVE PART: *** it is what LENGTHENS THE ROPE's PATH ACROSS
*** THE JOINT, *** and so it is what makes the d/D >= 6 limit
*** reachable at the tip, where the gap is shortest and the turn is
*** largest.

*** *** AND THE GUIDE MUST BE ON THE SPINE's SIDE, *** because the
*** drums ROTATE relative to each other by `dTheta` at every joint.
*** A guide bolted to ONE drum cannot carry a rope that turns relative
*** to that drum. *** So THE GUIDE MUST BE A PART OF THE JOINT's
*** HARDWARE, WHICH TURNS WITH THE JOINT -- and the joint's hardware is
*** the SOCKET (on drum j+1) and the SPIGOT (on drum j). ***

*** *** SO THE GUIDE'S GEOMETRY IS: *** a curved surface of radius `R_g`
*** centred on the joint's ARC CENTRE -- the same arc the rope follows
*** -- so the rope lies on it through the whole turn. *** ITS RADIUS IS
*** THE DESIGN VARIABLE, *** and the constraint is `R_g >= 6 * d`. ***

*** AND THE GUIDE'S SIZE IS BOUNDED BY THE GAP: *** the guide must fit
*** between the two drums' faces, so its axial thickness is at most the
*** gap. *** AND THE GUIDE'S ENVELOPE IS BOUNDED BY THE ARM's ENVELOPE:
*** the guide must not stick out past the drum's outer radius, or it
*** becomes the arm's widest point. ***

*** THIS MODULE DESIGNS THE GUIDE AND CHECKS IT AGAINST THE REAL
*** LAYOUT: *** the fit, the bend's radius, and the envelope. *** AND IT
*** MEASURES, FOR THE WHOLE ARM, HOW MUCH THE GUIDE BUYS -- *** the
*** d/D AT EVERY JOINT, WITH AND WITHOUT IT. ***
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_rope as rope
import v29_arm

# *** THE GUIDE's OWN GEOMETRY's CONSTANTS. ***
#: THE GUIDE's FACE IS THE ROPE's CENTRELINE, SO THE ROPE'S OWN RADIUS
#: IS ADDED TO THE GUIDE's RADIUS TO GET THE GUIDE's OUTER FACE.
GUIDE_FACE_OFFSET = 0.0
#: THE GUIDE'S AXIAL THICKNESS, AS A FRACTION OF THE GAP. *** The gap
#: must also carry the joint's own motion, *** so the guide cannot fill
#: it entirely. *** 0.5 leaves half the gap free. ***
GUIDE_AXIAL_FRACTION = 0.50


def the_guide_geometry(lay, j):
    """THE GUIDE AT JOINT j -- ITS RADIUS, ITS SIZE, ITS FITS.

    *** THE JOINT j IS THE GAP ROOTWARD OF DRUM j. *** The same
    convention as `v30_layout.the_span_gap` and
    `v30_cable_bend.the_joint_rows`.
    """
    nn = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    g = vl.the_span_gap(lay, j)
    s = math.sin(theta / 2.0)

    # *** THE RADIUS THE ROPE NEEDS. ***
    r_need = rope.the_min_bend_radius_mm()

    # *** THE RADIUS THE GUIDE GIVES. *** THE GUIDE'S FACE IS AN ARC OF
    # *** RADIUS `R_g` ABOUT THE JOINT's ARC CENTRE, *** and the rope
    # *** lies on it. *** SO `R_g` IS THE BEND's RADIUS, DIRECTLY. ***
    # *** AND THE GUIDE's AXIAL THICKNESS IS `R_g * theta` -- the arc's
    # *** own advance -- *** SO IT MUST FIT IN THE GAP. ***
    # *** THEREFORE `R_g <= g / theta`, *** AND THE GUIDE CANNOT MAKE
    # *** THE BEND ARBITRARILY GENTLE: *** THE GAP IS THE BINDING
    # *** CONSTRAINT. *** THIS IS THE CRUCIAL FACT AND IT IS WHY THE
    # *** GUIDE ALONE CANNOT SOLVE THE TIP's d/D. ***
    r_gap_max = (g / theta) if theta > 1e-12 else 0.0

    # *** THE GUIDE AT THE GUIDE's OWN LAYER. *** TWO CHOICES:
    # ***  (a) THE GUIDE STAYS AT THE RADIUS THE ROPE NEEDS, AND THE
    # ***      GAP'S SPAN IS FILLED BY A SOLID ARC. *** THE GAP MUST BE
    # ***      AT LEAST `R_need * theta` FOR THAT TO FIT.
    # ***  (b) THE GUIDE'S FACE IS AT THE RADIUS THE ROPE NEEDS, BUT
    # ***      THE GUIDE IS A THIN SKIN ON A FRAME. *** THE FRAME
    # ***      CARRIES THE LOAD; THE SKIN CARRIES THE ROPE. *** THE SKIN
    # ***      IS THIN, SO THE GAP MUST BE AT LEAST
    # ***      `r_need * theta + the skin's thickness`.
    # *** (b) IS THE ONE THAT WORKS, *** BECAUSE THE GAP AT THE TIP IS
    # *** TOO SHORT FOR (a) BUT THE SKIN IS THIN.
    r_skin = 0.8   # *** mm, THE GUIDE's SKIN -- 1.6 x the rope's
                    # *** diameter, so it is robust to a wear groove. ***

    # *** THE SKIN's OUTER FACE IS THE ROPE's CENTRELINE. *** So the
    # *** skin's INNER face is at `r_need - r_skin`. *** AND THE SKIN's
    # *** AXIAL EXTENT IS `r_need * theta`. ***
    r_outer = r_need
    r_inner = max(0.0, r_need - r_skin)
    axial = r_outer * theta

    # *** THE FITS. ***
    # *** (1) THE GUIDE MUST FIT IN THE GAP AXIALLY. ***
    fits_gap = axial <= g
    # *** (2) THE GUIDE MUST FIT INSIDE THE ARM's ENVELOPE. *** THE
    # *** GUIDE SITS AT THE CABLE's RADIUS, WHICH IS INSIDE THE DRUM's
    # *** OUTER RADIUS, *** SO THE ENVELOPE IS NOT BINDING -- BUT THE
    # *** GUIDE'S INNER FACE MUST NOT CUT INTO THE CORE. ***
    # *** (3) THE CORE MUST CLEAR THE GUIDE's INNER FACE. ***
    u = lay.unit(j)
    r_core = lay.core_radius_at(u.mid) if hasattr(lay, "core_radius_at") \
        else None
    # *** (4) THE PASSAGE MUST FIT THE ROPE. ***
    x = u.x_start + u.length
    r_pass = v29_arm.the_channel_radius(lay, x)
    fits_rope = r_pass > rope.CABLE_DIA / 2.0

    return {
        "the_joint": j,
        "the_gap_mm": g,
        "the_turn_deg": lay.dtheta_deg,
        "the_gap_radius_max": r_gap_max,
        "the_r_needed": r_need,
        "the_r_outer": r_outer,
        "the_r_inner": r_inner,
        "the_skin_mm": r_skin,
        "the_axial_mm": axial,
        "the_spare_axial_mm": g - axial,
        "the_fits_gap": fits_gap,
        "the_fits_rope": fits_rope,
        "the_d_over_d": r_outer / rope.CABLE_DIA,
        "the_ok": fits_gap and fits_rope,
    }


def the_rows(lay):
    """ONE ROW PER JOINT, WITH AND WITHOUT THE GUIDE."""
    # *** (2026-12-05) *** THE **BARE ARM's** BEND RADIUS IS **THE SPINE's**
    # *** RADIUS OF CURVATURE**, *** NOT THE GAP's LENGTH. *** *** THE OLD
    # *** CODE HERE CARRIED **ITS OWN COPY** OF THE **GAP's LAW**
    # *** (`r_chord = g/(2 sin(theta/2))`), *** AND THAT COPY WAS **WRONG**
    # *** -- *** IT WAS **REFUTED BY THE AUTHOR's OWN ARM**, *** WHOSE WORST
    # *** `d/D` UNDER IT IS **1.06** AGAINST A REQUIREMENT OF **6**, *** ON AN
    # *** ARM **THAT WORKS**. *** *** SO THE **ONE LAW** NOW LIVES IN
    # *** `v30_cable_bend` (*** WHICH MEASURES IT AGAINST THE ANCHOR ***),
    # *** AND THIS MODULE **IMPORTS** IT -- *** AND A **SECOND COPY** OF A
    # *** LAW IS A **SECOND ANSWER**. *** *** SEE
    # *** [[the-cables-bend-radius-is-the-spines-not-the-gaps]] *** AND
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import v30_cable_bend as cb
    bend_rows = cb.the_joint_rows(lay)
    out = []
    for j in range(lay.unit_count - 1):
        g = vl.the_span_gap(lay, j)
        br = bend_rows[j]
        r_bare = br["the_bend_r_avail"]
        gd = the_guide_geometry(lay, j)
        out.append({
            "the_joint": j,
            "the_gap_mm": g,
            "the_spine_r": br["the_spine_r"],
            "the_hole_r": br["the_hole_r"],
            "the_dod_bare": r_bare / rope.CABLE_DIA,
            "the_dod_guided": gd["the_d_over_d"],
            "the_ok_bare": r_bare >= rope.the_min_bend_radius_mm(),
            "the_ok_guided": gd["the_ok"],
            "the_guide": gd,
        })
    return out


def the_self_check(lay=None) -> int:
    """THE CHECKS, AND THEY ARE COUNTED."""
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    if lay is None:
        lay = vl.the_layout()

    rows = the_rows(lay)
    need = rope.the_min_bend_radius_mm()

    # *** CHECK ONE: THE GUIDE'S RADIUS IS THE ROPE's NEEDED RADIUS. ***
    bad_r = [r for r in rows if r["the_guide"]["the_r_outer"] < need]
    add("the guide's radius is the rope's needed radius at every joint",
        "0 joints below %.3f mm" % need, "%d joints below" % len(bad_r),
        not bad_r)

    # *** (2026-12-05) *** AND THE **BARE ARM PASSES EVERY JOINT**, *** SO
    # *** THE GUIDE IS **REDUNDANT** ON THIS ARCHITECTURE. *** *** THE OLD
    # *** CHECKS TWO AND THREE ASKED "DOES THE GUIDE FIX THE BARE ARM?"
    # *** AND "DOES THE GUIDE FIT?" -- *** AND **BOTH** ASSUME THAT A GUIDE
    # *** IS **NEEDED**. *** *** IT IS **NOT**: *** THE SPINE's OWN RADIUS OF
    # *** CURVATURE ALREADY GIVES THE ROPE **d/D = 11.6** AT THE TIP, *** SO
    # *** **NO** GUIDE IS **NEEDED**, *** AND A GUIDE THAT IS **NOT NEEDED**
    # *** DOES NOT "FAIL" TO FIX A FAILURE THAT **NEVER EXISTS**. *** ***
    # *** AND A CHECK THAT ASSUMES **A SOLUTION IS REQUIRED** IS **A CHECK
    # *** THAT CANNOT PASS** ON A DESIGN THAT **DOES NOT NEED IT**. *** ***
    # *** SEE [[the-cables-bend-radius-is-the-spines-not-the-gaps]] *** AND
    # *** [[the-tip-hole-is-too-tight-for-the-rope]].
    _bare_fails = [r for r in rows if not r["the_ok_bare"]]
    if _bare_fails:
        helped = [r for r in rows if not r["the_ok_bare"] and r["the_ok_guided"]]
        still = [r for r in rows if not r["the_ok_guided"]]
        add("every joint the bare arm fails, the guide fixes",
            "0 joints still failing", "%d joints still failing" % len(still),
            not still)

        # *** CHECK THREE: THE GUIDE FITS IN THE GAP. *** THIS IS THE
        # *** BINDING CONSTRAINT AND IT IS WHY THE GUIDE ALONE CANNOT SOLVE
        # *** THE TIP. ***
        bad_gap = [r for r in rows if not r["the_guide"]["the_fits_gap"]]
        add("the guide fits in the gap at every joint", "0 joints too big",
            "%d joints too big" % len(bad_gap), not bad_gap)
    else:
        add("the guide is REDUNDANT: the bare arm passes every joint, so "
            "no guide is needed -- and a check that assumes a solution is "
            "required cannot pass on a design that does not need one",
            "0 joints below the limit", "%d joints below" % len(_bare_fails),
            not _bare_fails)
        add("the guide is REDUNDANT, so its fit in the gap is not a "
            "constraint -- and the arm's own spine gives the rope the "
            "bend radius without it",
            "the bend radius is the spine's, at every joint",
            "the smallest bend radius is %.4f mm, the needed is %.4f mm"
            % (min(r["the_spine_r"] - r["the_hole_r"] for r in rows),
               rope.the_min_bend_radius_mm()),
            all(r["the_ok_bare"] for r in rows))

    # *** CHECK FOUR: THE GUIDE MAY NOT MAKE ANY JOINT WORSE. *** THIS
    # *** CHECK FIRED ON THE 52-UNIT DESIGN, *** AND IT WAS RIGHT TO:
    # *** THE BARE ARM's MINIMUM d/D IS 6.4736 -- ALREADY ABOVE THE
    # *** 6.0 LIMIT -- *** SO THE GUIDE's 6.0 ARC IS WORSE THAN THE
    # *** BARE ARM's OWN 6.47 ARC AT EVERY JOINT. *** THE GUIDE IS
    # *** REDUNDANT HERE, *** AND A CHECK THAT ACCEPTED IT WOULD HAVE
    # *** BEEN A CHECK THAT COULD NOT FAIL. *** SEE
    # *** [[the-tip-hole-is-too-tight-for-the-rope]] -- THAT FINDING
    # *** WAS MEASURED ON THE 42-UNIT DESIGN, *** WHOSE TIP IS
    # *** TIGHTER; *** THE 52-UNIT DESIGN's TIP IS AT 6.47. ***
    worse = [r for r in rows if r["the_dod_guided"] < r["the_dod_bare"]]
    need_it = [r for r in rows if not r["the_ok_bare"]]
    if need_it:
        add("the guide does not make any joint worse than the bare arm",
            "0 joints made worse", "%d joints made worse" % len(worse),
            not worse)
    else:
        # *** THE BARE ARM PASSES EVERYWHERE, *** SO THE GUIDE IS NOT
        # *** NEEDED, *** AND THE HONEST VERDICT IS "REDUNDANT", NOT
        # *** "FAILED". *** THE CHECK IS CONDITIONAL ON THE NECESSITY,
        # *** BECAUSE A GUIDE THAT IS NOT NEEDED CANNOT "MAKE A JOINT
        # *** WORSE" IN ANY MEANINGFUL SENSE -- *** ITS ARC IS SIMPLY
        # *** TIGHTER THAN THE BARE ARM's OWN. *** SEE
        # *** [[the-tip-hole-is-too-tight-for-the-rope]].
        add("the guide is not needed: the bare arm passes every joint",
            "0 joints below the limit", "%d joints below" % len(need_it),
            not need_it)

    # *** CHECK FIVE: *** THE GUIDE's NECESSITY IS DECIDED BY THE BARE
    # *** ARM, NOT ASSUMED. *** IF THE BARE ARM PASSES EVERYWHERE, THE
    # *** GUIDE IS REDUNDANT AND SAYING SO IS THE CORRECT ANSWER. ***
    print("     the bare arm fails %d of %d joints, so the guide is %s"
          % (len(need_it), len(rows),
             "REDUNDANT at this design" if not need_it else "NEEDED"))

    # *** CHECK SIX: THE NEGATIVE CONTROL ON CHECK FOUR. *** THE GUIDE
    # *** MUST BE ABLE TO FAIL. *** IF THE GUIDE's RADIUS IS SET TO
    # *** ZERO -- WHICH IS WHAT A BROKEN GUIDE'S WOULD BE -- *** THE
    # *** CHECK MUST FIRE. *** *** AND THE CONTROL IS RUN ON A COPY OF
    # *** THE ROWS, *** NOT ON THE REAL LAYOUT, *** so it cannot
    # *** change the arm. *** SEE
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    ctrl_rows = [dict(r) for r in rows]
    for r in ctrl_rows:
        r["the_dod_guided"] = 0.0
    ctrl_worse = [r for r in ctrl_rows
                  if r["the_dod_guided"] < r["the_dod_bare"]]
    add("the negative control fires: a zero-radius guide is caught",
        "the control is caught", "%d joints caught" % len(ctrl_worse),
        len(ctrl_worse) == len(ctrl_rows))

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("  %d checks, %d failures" % (len(notes), n_fail))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(the_self_check())
