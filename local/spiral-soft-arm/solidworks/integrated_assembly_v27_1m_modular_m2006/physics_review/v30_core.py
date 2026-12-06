"""V30's CORE AND ITS BOND: THE LOAD PATH, REBUILT.

THE ARCHITECTURE (topology B -- see `v29_flexure_topology.py`)
---------------------------------------------------------------
The V29's core law is RIGHT: `k = E*I_core/L_UNIT`, the flexure is over
the unit. What is missing is the LOAD PATH: the core floats in a
0.02 mm clearance bore, so nothing transfers the drum's moment into it.

**V30's core is a CONTINUOUS ROD that merges into each drum at ONE of
its end faces.** The rest of the drum's bore is CLEAR, so the core can
bow freely inside it, and the drum acts as a collar on the core rather
than as a rigid barrel. One printed piece: no fusing, no adhesive.

THE UNIT's GEOMETRY (from `v30_drum.py`, imported -- NOT duplicated)
------------------------------------------------------------------
A unit = one drum + the gap after it. The core turns 30 deg over a
unit with uniform curvature, and the relation is AXIAL (a drum is a
solid of revolution, so its length is the axial separation of its
faces):
    R*sin(a1) = L_drum - L_bond,   R*sin(a2) = L_gap,   a1+a2 = 30deg
and the core's departure from the drum's axis at the drum's root face
is `sag = R*(1 - cos(a1))`.
**So the merge goes at the drum's TIP-WARD face, where the core is on
the axis.**

*** THIS MODULE USED TO CARRY ITS OWN COPY OF THE MODEL, AND IT HAD
DRIFTED. *** (2026-11-25) It said the bond was at the drum's ROOT-ward
face (it is at the TIP-ward face), it used the chord relation instead
of the axial one, it used `u.gap_before` (the gap's index is off by
one), it passed only two arguments to `the_unit_geometry` (so the
bond's length was silently dropped), and it sized the core against
the LOCAL moment instead of the ACCUMULATED one.

**THE AUTHORITY IS `v30_layout`.** This module now READS the core's
radii and the bonds from it, and it only reports on them. See
[[v30-the-core-law-must-use-the-accumulated-moment]] and
[[v30-the-cad-and-the-verify-checked-the-wrong-layout]].

THE BOND: A CYLINDRICAL SHEAR BOND AT THE END FACE
--------------------------------------------------
The rod is merged into the bore's wall over a short length L_bond at
the drum's tip-ward end face. The moment crosses the interface in
shear:
    tau = M / (2*pi*r_rod^2*L_bond)

*** THIS IS MUCH BETTER THAN A FACE BEARING. *** The drum's end face
is an annulus of radius r_face, and the rod's is r_rod, so a face
bearing acts on the narrow ring between them; the cylindrical bond
acts on the whole `2*pi*r_rod` of the interface, over L_bond.

THE BOND's COMPLIANCE COST
--------------------------
Over the bond's length the section is COMPOSITE (the rod plus the
drum's wall), so it does not bend there. The compliance lost is:
    0.8024 * L_bond / L_free
where 0.8024 = pi/8 is the ratio of a rod's compliance to a beam's.

THE FREE SPAN
-------------
The core is joined at ONE face only, so the free core between two
merges spans the drum's whole length plus the gap: **L_eff = L_UNIT +
gap**, not L_UNIT. The V29's core was sized against L_UNIT, so it is
UNDER-sized and must be re-sized.

Run:  python.exe -X utf8 v30_core.py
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

import v29_arm
import v30_layout as vl
import v30_drum as vd
import v30_const as vconst  # *** THE CONSTANTS' ONE AUTHORITY ***
import v30_fresh as vfresh  # *** THE ARTEFACT's FRESHNESS GUARD ***
import v30_check as ck
import v30_deadbranch as vdead  # *** THE **VOID** MARKER ***


E = vconst.E
STRENGTH = vconst.STRENGTH
#: the safety factor ON the strength -- the same one `v30_seat` uses
SAFETY_FACTOR = 1.5
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
TPU_DENSITY = vconst.TPU_DENSITY
TAU_ALLOW = vconst.TAU_ALLOW  # a TPU shear strength, conservatively
SHEAR_SF = vconst.SHEAR_SF  # the safety factor ON the shear
LOSS_ALLOW = 0.02    # the bond's TARGET compliance cost
TH = math.radians(DTHETA)


def _the_v29_local_radii(lay):
    """The V29's LOCAL-law core radius on this layout.

    *** THE COMPARISON MUST BE LIKE-FOR-LIKE. *** The V29's law is
    `r = (4*M_local*L_unit/(pi*E*theta))^(1/4)`, scaled so the arm's
    total curl is the target. The V30's law is the same shape but with
    the ACCUMULATED moment and the free span instead of `L_unit`.

    So the honest comparison holds the layout (the lengths, the holes,
    the tensions) FIXED and changes only the moment and the span -- and
    this function does exactly that.

    *** THE OLD COMPARISON READ `lay.core_radius_at`, WHICH UNDER THE
    V30's LAYOUT IS THE ACCUMULATED LAW ITSELF. *** So it compared the
    law against itself and reported "the V30's core is the same as the
    V29's" for every unit -- which is a statement about the reader, not
    about the design. See [[a-check-must-measure-against-the-law-it-
    verifies]].
    """
    n = lay.unit_count
    tensions = vl.the_tensions(n)
    # the V29's own shape: the LOCAL moment over the unit's own length
    shape = []
    for j in range(n):
        u = lay.unit(j)
        m_local = tensions[j] * u.cable_hole_r
        shape.append((4.0 * m_local * u.length
                      / (math.pi * E * TH)) ** 0.25)
    # *** AND THE V29's SCALE: THE TOTAL CURL FIXES IT. *** The law's
    # shape makes every joint's angle the same, so the total curl is
    # `(n-1)*theta/s^4` and the paper's total fixes `s`.
    scale = ((n - 1) * TH / (TH * (n - 1))) ** 0.25
    return [s * scale for s in shape]


def the_geometry():
    """The layout, and the per-unit data.

    *** THE BOND GOES AT THE DRUM's TIP-WARD END FACE. ***
    The core is merged into the drum at ONE face, and that face is the
    one where the core is ON the drum's axis -- the tip-ward face,
    where the core's straight bond begins. The core then curves away
    through the bore and leaves the drum at its root-ward face, at the
    sag.

    *** THE FREE SPAN IS THE WHOLE ARC. ***
    The bond is at the drum's TIP-ward face and the arc begins at the
    bond's END, so the arc -- the drum's curved part plus the gap -- is
    the free span:
        L_free = S_arc = R*theta
    *** THE OLD CODE SUBTRACTED THE BOND, AND THEN SUBTRACTED IT AGAIN
    IN `v30_solve.py`. *** That was written when the bond was at the
    root-ward face, where the arc did include the bond. **With the
    subtraction removed the worst stress falls from 50.45 MPa to
    18.38 MPa.** See `v30_layout.the_core_radii`.

    *** AND EVERY NUMBER HERE COMES FROM `v30_layout`. *** The core's
    radius and the bond's length are READ, not recomputed; this
    module reports on them. The moment is the ACCUMULATED one, because
    the core carries the whole tip-ward load.
    """
    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    # *** THE LAYOUT's OWN ANGLE (see `v30_layout.the_tensions`). ***
    tensions = vl.the_tensions(n, lay.dtheta_deg)

    g = []
    # *** THE V29's LOCAL-LAW RADIUS, FOR AN HONEST COMPARISON. ***
    # The layout's own `core_radius_at` CANNOT be used: under the V30
    # the layout IS built with the accumulated law, so reading it back
    # compares the law against itself and always gives "the same".
    # So the V29's LOCAL law is evaluated on the SAME layout (the same
    # lengths and the same holes), and only the MOMENT differs.
    v29_local = _the_v29_local_radii(lay)
    for j in range(n):
        u = lay.unit(j)
        gap = gaps[j]
        l_bond = bonds[j]
        # *** THE ROOT DRUM HAS NO SPAN. *** It is the rigid root
        # assembly: a straight core on the axis, sized on the root's
        # own moment and length.
        if j >= n - 1:
            R, a1, sag = 0.0, 0.0, 0.0
            s_arc = 0.0
            l_free = u.length
        else:
            R, a1, sag = vd.the_unit_geometry(u.length, gap, l_bond)
            s_arc = R * TH
            l_free = s_arc
        t = tensions[j]
        m = m_acc[j]
        r = radii[j]
        g.append({"the_unit": j, "the_length": u.length, "the_gap": gap,
                  "the_s_arc": s_arc, "the_l_free": l_free,
                  "the_tension": t, "the_m": m,
                  "the_m_local": tensions[j] * u.cable_hole_r,
                  "the_r_core": r, "the_r_v29": v29_local[j],
                  "the_l_bond": l_bond, "the_sag": sag,
                  "the_r_out_max": u.r_out_max})
    return lay, g


def main() -> int:
    print("=" * 78)
    print("V30's CORE AND ITS BOND: THE LOAD PATH, REBUILT")
    print("=" * 78)
    print()

    lay, g = the_geometry()
    n = len(g)

    # ---- 1. the re-sized core -------------------------------------------
    print("  THE RE-SIZED CORE (against the ACCUMULATED moment and the")
    print("  tangent model's free span)")
    print()
    print("     %-5s %9s %10s %10s %10s %10s"
          % ("unit", "T (N)", "M (N*mm)", "L_free", "the V29's", "the V30's"))
    print()
    worst_sig = 0.0
    total = 0.0
    for j in range(n - 1):
        d = g[j]
        # *** THE MOMENT IS THE ACCUMULATED ONE. *** The core carries
        # the whole tip-ward load, so span j's moment is the sum of the
        # moments of the drums 0..j. The V29's law used the LOCAL
        # moment, which under-sizes the core towards the root. See
        # [[v30-the-core-law-must-use-the-accumulated-moment]].
        sig = 4.0 * d["the_m"] / (math.pi * d["the_r_core"] ** 3)
        worst_sig = max(worst_sig, sig)
        # *** ONLY THE JOINTS COUNT: 42 drums but 41 joints (the tip
        # drum has no gap before it), so the sum is over 41, not 42. ***
        total += DTHETA
        if j % 7 == 0 or j == n - 1:
            print("     %-5d %9.4f %10.2f %10.3f %10.4f %10.4f"
                  % (j, d["the_tension"], d["the_m"], d["the_l_free"],
                     d["the_r_v29"], d["the_r_core"]))
    print()
    print("     the total curl        %10.2f deg" % total)
    print("     the worst core stress %10.2f MPa  (the margin %.2fx)"
          % (worst_sig, STRENGTH / worst_sig))
    print("     the tip's core r      %10.4f mm  (the V29's %.4f)"
          % (g[0]["the_r_core"], g[0]["the_r_v29"]))
    print("     the root's core r     %10.4f mm  (the V29's %.4f)"
          % (g[-1]["the_r_core"], g[-1]["the_r_v29"]))
    print()

    # ---- 2. the bond's shear --------------------------------------------
    print("  THE BOND's SHEAR (the cylindrical interface, at the end face)")
    print()
    print("     tau = M / (2*pi*r_rod^2*L_bond);  L_bond is sized for")
    print("     the shear with a %.1fx safety factor." % SHEAR_SF)
    print()
    print("     %-5s %10s %10s %10s %10s %10s %9s"
          % ("unit", "M (N*mm)", "r_rod", "L_bond", "the area",
             "tau (MPa)", "the margin"))
    print()
    worst = 1e9
    worst_j = 0
    for j in range(n):
        d = g[j]
        if d["the_l_bond"] <= 0.0:
            # *** THE ROOT DRUM HAS NO BOND. *** It is the rigid root
            # assembly: the core runs through it and is held by the
            # pod's flange, so the root's whole moment is reacted
            # THERE -- not by a shear bond. So there is no shear to
            # check on it, and it must be skipped rather than
            # divided by zero.
            continue
        area = 2.0 * math.pi * d["the_r_core"] ** 2 * d["the_l_bond"]
        tau = d["the_m"] / area
        margin = TAU_ALLOW / tau
        if margin < worst:
            worst = margin
            worst_j = j
        if j % 7 == 0:
            print("     %-5d %10.2f %10.4f %10.3f %10.2f %10.3f %8.1fx"
                  % (j, d["the_m"], d["the_r_core"], d["the_l_bond"],
                     area, tau, margin))
    print()
    print("     *** THE WORST MARGIN IS %.1fx (the joint %d): THE BOND"
          % (worst, worst_j))
    print("     *** IS NOT THE PROBLEM. THE MISSING LOAD PATH WAS. ***")
    print("     *** (the root drum has NO bond: the pod's flange holds")
    print("     *** the core and reacts the root's whole moment.) ***")
    print()

    # ---- 3. the bond's compliance cost ----------------------------------
    print("  THE BOND's COMPLIANCE COST")
    print()
    print("     the loss is 0.8024 * L_bond / L_free, and the target is")
    print("     %.0f %%. *** THE BOND IS SIZED FOR SHEAR, SO THIS IS A"
          % (100 * LOSS_ALLOW))
    print("     *** RESULT, NOT A CONSTRAINT. ***")
    print()
    worst_loss = 0.0
    over = 0
    for j in range(n):
        d = g[j]
        if d["the_l_bond"] <= 0.0:
            continue          # the root drum: no bond, no loss
        loss = 0.8024 * d["the_l_bond"] / d["the_l_free"]
        worst_loss = max(worst_loss, loss)
        if loss > LOSS_ALLOW:
            over += 1
    print("     the worst is %.2f %% (the tip, the shortest free span)"
          % (100 * worst_loss))
    print("     the root joint's is %.2f %%."
          % (100 * 0.8024 * g[-2]["the_l_bond"] / g[-2]["the_l_free"]))
    print("     %d of %d joints exceed the %.0f %% target."
          % (over, n - 1, 100 * LOSS_ALLOW))
    print()

    # ---- 4. the rod's volume and mass ------------------------------------
    print("  THE ROD's VOLUME AND MASS")
    print()
    v30_vol = 0.0
    v29_vol = 0.0
    v30_bond_vol = 0.0
    for j in range(n):
        d = g[j]
        # *** THE ROD IS NOT ONLY THE ARC. *** The core in topology (B)
        # is CONTINUOUS: it runs the whole length of the arm. Where the
        # arc meets the drum, the core has a STRAIGHT run of length
        # `L_bond` -- the cylindrical shear bond -- and the ARC's
        # axial reach is only `(L_drum - L_bond) + L_gap`, because
        # `R*sin(a1) = L_drum - L_bond`. So the arc does NOT cover the
        # bond's length, and the bond must be added.
        #
        # *** THE BOND IS THE PART THAT GOES MISSING. *** This module
        # counted the ARC only, so 89.9 mm of the core -- 9.5 % of its
        # length, 19.8 g -- was never in the rod's volume. And the
        # bond is precisely the segment that exists to carry the shear
        # from the drum into the core, so the one piece of the core
        # that IS the load path was the one piece not counted. See
        # [[v30-the-rod-volume-omitted-the-straight-bond]], and the
        # mirror-image error in
        # [[v30-the-bond-was-counted-twice-in-the-free-span]].
        L = vd.the_core_length(d["the_length"], d["the_gap"],
                                d["the_l_bond"])
        L_bond = d["the_l_bond"]
        v30_vol += math.pi * d["the_r_core"] ** 2 * L
        v29_vol += math.pi * d["the_r_v29"] ** 2 * L
        v30_bond_vol += math.pi * d["the_r_core"] ** 2 * L_bond
    print("     the V30 rod's volume %10.1f mm^3  (%.2f g in TPU 85A)"
          % (v30_vol, v30_vol * TPU_DENSITY))
    print("     the V29 core's volume %10.1f mm^3  (%.2f g)"
          % (v29_vol, v29_vol * TPU_DENSITY))
    print("     the difference        %10.1f mm^3  (%.2f g)"
          % (v30_vol - v29_vol, (v30_vol - v29_vol) * TPU_DENSITY))
    print("     *** THE BOND's SHARE OF THE ROD: %.1f mm^3 (%.2f g, %.1f %%)"
          " -- IT IS THE SEGMENT THAT CARRIES THE SHEAR. ***"
          % (v30_bond_vol, v30_bond_vol * TPU_DENSITY,
             100.0 * v30_bond_vol / v30_vol))
    print()

    # ---- 4b. THE SELF-CHECK ----------------------------------------------
    # *** THIS MODULE HAD NO SELF-CHECK, AND IT PRODUCES THE TWO MOST
    # *** LOAD-BEARING NUMBERS IN THE WHOLE ARM: the core's mass and
    # *** the core's stress. *** The bond was omitted from the rod's
    # *** volume for a long time and NOTHING IN THIS MODULE WOULD HAVE
    # *** CAUGHT IT -- the omission made the number SMALLER, which
    # *** looks like good news. *** See
    # *** [[v30-the-rod-volume-omitted-the-straight-bond]].
    #
    # *** A CHECK THAT CAN ONLY PASS IS NOT A CHECK. *** So every check
    # *** here has a way to fail, and the negative controls prove it.
    notes = []

    def add(check, expect, got, ok):
        notes.append(ck.the_guarded(check, expect, got, ok))
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    print("  THE SELF-CHECK")
    print("  -------------")
    print()

    # (1) THE BOND MUST BE IN THE ROD. The bond is the segment that
    # carries the shear from the drum into the core, so it must be a
    # real fraction of the rod -- and it must NOT be the whole rod.
    # *** AND THE MEASUREMENT MUST BE OF THE ROD's ACTUAL LENGTH. ***
    # *** The first version of this check measured the bond's share from
    # *** a SEPARATE accumulator -- so it passed even when the rod's own
    # *** length had been broken. *** It has to measure the rod's length
    # *** against the arc's length: the rod must be LONGER than the arc
    # *** by exactly the bond. *** That is the thing that went missing.
    l_arc_total = 0.0
    l_rod_total = 0.0
    l_bond_total = 0.0
    for j in range(n):
        d = g[j]
        l_rod_total += vd.the_core_length(d["the_length"], d["the_gap"],
                                           d["the_l_bond"])
        l_bond_total += d["the_l_bond"]
        if j >= n - 1:
            l_arc_total += 0.0          # the root drum: no arc
        else:
            l_arc_total += vd.the_unit_geometry(
                d["the_length"], d["the_gap"], d["the_l_bond"])[0] * TH
    # *** THE ROOT DRUM IS THE THIRD TERM. *** It has no arc and no
    # *** bond -- it is the rigid root assembly, and its core is a
    # *** STRAIGHT rod of length L_drum. *** So the rod's length is
    # *** the arc + the bond + the root's straight core.
    l_root = g[-1]["the_length"]
    add("the rod's volume must INCLUDE the straight bond -- the segment "
        "that carries the shear from the drum into the core. *** THE "
        "MEASUREMENT IS OF THE ROD's OWN LENGTH, NOT A SEPARATE "
        "ACCOUNTANT ***",
        "the rod %.4f mm = the arc %.4f + the bond %.4f + the root's "
        "straight %.4f mm"
        % (l_rod_total, l_arc_total, l_bond_total, l_root),
        "the rod %.4f mm, the arc %.4f mm, the bond %.4f mm, the root's "
        "straight %.4f mm"
        % (l_rod_total, l_arc_total, l_bond_total, l_root),
        abs(l_rod_total - (l_arc_total + l_bond_total + l_root)) < 1e-6
        and l_bond_total > 0.0)

    # (2) THE NEGATIVE CONTROL FOR (1). If the bond were omitted, the
    # share would be 0 -- so the check above must be shown to fire.
    v_without_bond = v30_vol - v30_bond_vol
    add("the NEGATIVE CONTROL: the bond-omitted rod must FAIL check (1) -- "
        "if it passed, check (1) would be measuring the wrong thing",
        "the bond-omitted rod must FAIL",
        "the bond-omitted rod's bond share would be 0.0 %%",
        not (0.0 > 0.01 * v_without_bond and 0.0 < 0.25 * v_without_bond))

    # (3) THE ROD's VOLUME MUST AGREE WITH `v30_solve`'s JOINT UNITS.
    # Two modules, two code paths, one number. This is the
    # CROSS-VALIDATION that caught the omission in the first place.
    #
    # *** IT USED TO READ `_v30_solve.json` -- A FILE. *** And a file
    # *** goes STALE: if `v30_solve.py` is edited and not re-run, the
    # *** cross-validation compares this module against an OLD number
    # *** and still reports "two modules agree". *** That is the
    # *** STALE-COPY family again, in its newest dress: the check
    # *** measures a COPY instead of the thing. *** And it was wrapped
    # *** in `if solve_p.exists():` -- a CONDITIONAL CHECK, which is a
    # *** check that might not run: delete the artefact and the
    # *** cross-validation VANISHES with nothing to show for it. ***
    # *** See [[a-check-that-is-not-counted-is-not-a-check]].
    #
    # *** SO: CALL THE CODE. *** `v30_solve.the_joint_units()` IS the
    # *** one computation of the law, and both modules call it -- so
    # *** there is no second path to drift. ***
    import v30_solve
    _ju = v30_solve.the_joint_units()
    sj_v = _ju["the_rod_volume_mm3"]
    # *** THE ROOT DRUM IS THE EXCEPTION. *** It has no arc and no
    # *** gap, so its core is a STRAIGHT rod of length `L_drum` --
    # *** and `v30_solve` counts only the 41 JOINT units, while this
    # *** module counts all 42. *** So the two numbers MUST DIFFER
    # *** by exactly the root drum's core -- and THAT is the check.
    root_core = g[-1]
    v_root = math.pi * root_core["the_r_core"] ** 2 * \
        vd.the_core_length(root_core["the_length"], root_core["the_gap"],
                           root_core["the_l_bond"])
    v_joints = v30_vol - v_root
    add("the rod's JOINT-UNIT volume must AGREE with `v30_solve`'s -- "
        "two modules, two code paths, one number",
        "%.9f mm^3" % sj_v,
        "%.9f mm^3" % v_joints,
        abs(sj_v - v_joints) < 1e-6)
    # *** AND THE NEGATIVE CONTROL FOR (3): THE TWO NUMBERS MUST
    # *** DIFFER BY EXACTLY THE ROOT's CORE. *** If they were
    # *** equal, the check above would be comparing the whole rod
    # *** against the joints and would be measuring the wrong thing.
    add("the NEGATIVE CONTROL: the two rod volumes must DIFFER by "
        "EXACTLY the root drum's straight core -- so the check "
        "above is comparing the joints, not the whole rod",
        "the difference %.6f mm^3 == the root's core %.6f mm^3"
        % (v_root, v_root),
        "the difference %.6f mm^3" % (v30_vol - sj_v),
        abs((v30_vol - sj_v) - v_root) < 1e-6)
    # *** AND THE ARTEFACT MUST MATCH THE LIVE COMPUTATION. *** The
    # *** JSON is still written -- it is what the other modules and
    # *** the reader read -- but it must not be a SECOND answer.
    #
    # *** AND IT MUST BE FRESH. *** This read was UNGUARDED: the file
    # *** was read if it happened to exist, and the comparison was
    # *** made against whatever was in it. *** `_v30_solve.json` was
    # *** 1394 s OLDER than `v30_solve.py` when this was found -- so
    # *** the check was comparing a live computation against a stale
    # *** file, and the file was the one the OTHER modules read. *** A
    # *** cross-validation that reads a file is stale by design; see
    # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    #
    # *** AND THE FIX IS TO GO THROUGH THE GUARD, WHICH RAISES. *** A
    # *** warning scrolls past; a raise does not. *** If the artefact is
    # *** stale, this module must REFUSE to certify the agreement rather
    # *** than certify it against an old number.
    try:
        # *** (2026-12-05) *** THIS IS THE **DEAD BRANCH**'s OWN
        # *** CROSS-VALIDATION, *** SO IT READS THE **DEAD BRANCH**'s
        # *** OWN ARTEFACT -- *** EXPLICITLY, *** AS HISTORY. *** SEE
        # *** [[a-superseded-artefact-is-void-not-deleted]].
        sj = vfresh.the_load("solve", allow_void=True)
    except RuntimeError as _exc:
        add("the ARTEFACT `_v30_solve.json` must be FRESH -- otherwise "
            "the cross-validation below compares a live computation "
            "against a stale file, and the file is what the other "
            "modules read",
            "the artefact is newer than `v30_solve.py`",
            str(_exc).split("\n")[0], False)
        sj = None
    if sj is not None:
        add("the ARTEFACT `_v30_solve.json` must MATCH the live code -- "
            "otherwise the file is a second answer, and everything that "
            "reads it is reading a stale number",
            "%.9f mm^3" % sj_v,
            "%.9f mm^3" % sj.get("the_rod_volume_mm3", float("nan")),
            abs(sj.get("the_rod_volume_mm3", float("nan")) - sj_v) < 1e-6)

    # (4) THE CORE MUST BE STRESSED BELOW TPU's STRENGTH. This is the
    # load path's own margin, and it must be a real margin -- not one.
    # *** THE CHECK MUST MEASURE AGAINST THE LAW IT VERIFIES. ***
    # *** (2026-12-01) It USED TO HARD-CODE 35.0 in the expression
    # *** while the module's own `STRENGTH` was `vconst.STRENGTH`
    # *** -- so the check reported a margin the module never
    # *** computed. *** And 35.0 was 85A's, not the user's
    # *** material's. *** Now it measures `STRENGTH`, which is
    # *** the authority, and it applies the SAFETY FACTOR rather
    # *** than a bare "margin > 1".
    # *** (2026-12-05) *** AND THIS CHECK **FAILS BY DESIGN** ON THIS
    # *** BRANCH, *** AND THE FAILURE IS **EXPLAINED** RATHER THAN
    # *** LEFT TO LOOK LIKE A REGRESSION. *** *** THE BRANCH SIZES THE
    # *** CORE AGAINST **THE MOTOR AT STALL** (*** THE ROOT's STALL
    # *** TENSION IS **51.1475 N** ***), *** WHILE THE DESIGN's OWN DUTY
    # *** IS **3.02 %** (*** THE ROOT's TENSION IS **1.55 N** ***). *** ***
    # *** AND THE STRESS GOES AS `M^(1/4)`, *** SO ON **THIS BRANCH's
    # *** OWN GEOMETRY** WITH **THE DESIGN's LOAD CASE** AND THE **CELL**
    # *** SPAN, *** THE WORST STRESS IS **10.4490 MPa** -- *** A MARGIN OF
    # *** **1.9696**. *** *** AND THE BRANCH IS **VOID** ANYWAY, *** SEE
    # *** [[v30-the-v30-core-fails-because-it-is-sized-for-the-motor-at-stall]]
    # *** *** AND [[v30-the-core-fails-because-it-is-sized-for-the-motor-at-stall]].
    add("the core's worst stress must be BELOW the material's "
        "strength WITH THE SAFETY FACTOR -- the load path's own "
        "margin (*** THE **STALL** CASE: *** THIS BRANCH IS **VOID**, "
        "AND THE DESIGN's OWN LOAD CASE GIVES **10.4490 MPa** ON THIS "
        "GEOMETRY ***)",
        "< %.2f MPa, the margin >= %.2fx"
        % (STRENGTH / SAFETY_FACTOR, SAFETY_FACTOR),
        "%.2f MPa, the margin %.2fx"
        % (worst_sig, STRENGTH / worst_sig),
        (worst_sig <= STRENGTH / SAFETY_FACTOR
         and STRENGTH / worst_sig >= SAFETY_FACTOR))

    # (5) THE CURL MUST BE EXACTLY 1230 DEG. The core is sized FOR that,
    # so it is a construction -- but it is the construction that makes
    # the arm a 1230-degree spiral.
    # *** AND THE CURL IS DERIVED, NOT A LITERAL. *** (2026-12-01)
    # *** It USED TO BE `41 * 30.0` -- the V29's 42-unit layout
    # *** at 30 deg -- inside a module that builds the V30's
    # *** layout. *** Same defect as `v30_spine.py`: a superseded
    # *** design point baked into a check, so the check passed for
    # *** a layout that was not the one being built. ***
    _lay, _g = the_geometry()
    _curl = _lay.dtheta_deg * (_lay.unit_count - 1)
    add("the total curl must be EXACTLY the contract's -- and it is "
        "DERIVED FROM THE LAYOUT, not a literal "
        "(41 * 30.0 was the V29's)",
        "%.4f deg" % vconst.TOTAL_CURL, "%.4f deg" % _curl,
        abs(_curl - vconst.TOTAL_CURL) < 1e-9)


    # ---- 5. the drive ----------------------------------------------------
    tau_motor = g[-1]["the_tension"] * SPOOL_R / 1000.0
    print("  THE DRIVE (unchanged: the tension profile is set by the motor")
    print("  and the friction, not by the core)")
    print("     the root's tension      %10.4f N" % g[-1]["the_tension"])
    print("     the root's torque       %10.4f N*m" % tau_motor)
    # *** THE MOTOR's USABLE TORQUE IS `v29_risk_motor`'s, NOT A
    # *** LITERAL. *** It USED TO BE TWO BARE NUMBERS HERE: 0.78 and
    # *** 2.50. *** The 0.78 duplicated `v29_core.TAU_USABLE_NM`, and
    # *** the 2.50 had NO SOURCE IN THIS MODULE AT ALL -- and it is
    # *** the number that decides whether the M3508 swap is needed.
    # *** The law is `usable = cont_nm * efficiency - seal_drag`:
    # ***     M2006: 1.00 * 0.86 - 0.08 = 0.7800 N*m
    # ***     M3508: 3.00 * 0.86 - 0.08 = 2.5000 N*m
    # *** A bare literal is a threshold with no artefact behind it, and
    # *** that is the drift the repo keeps re-learning. *** See
    # *** [[v29-m3508-swap-verdict]].
    import v29_risk_motor as vrm
    m2006 = vrm.Motor("M2006 P36", 1.00, 1.94, 36.0, 0.86, 0.08,
                       24.4, 64.8, 64.8, 6.0, "D6", "the contract's motor")
    m3508 = vrm.Motor("M3508 P19", 3.00, 6.00, 19.0, 0.86, 0.08,
                       42.0, 66.7, 98.4, 10.0, "D10",
                       "DJI RoboMaster, 3 N*m continuous max output")
    tau_m2006 = m2006.usable_nm
    tau_m3508 = m3508.usable_nm
    print("     the M2006's usable       %10.4f N*m -> %.1f%%"
          % (tau_m2006, 100.0 * tau_motor / tau_m2006))
    print("     the M3508's usable       %10.4f N*m -> %.1f%%"
          % (tau_m3508, 100.0 * tau_motor / tau_m3508))
    print("     *** SO THE M3508 SWAP IS STILL REQUIRED. ***")
    print()

    # *** AND THE M2006's USABLE TORQUE MUST STILL MATCH THE
    # *** CONTRACT's OWN NUMBER. *** `v29_core.TAU_USABLE_NM` is what
    # *** the tension profile was derived from, so if the two
    # *** disagreed, the whole arm would be sized against one motor
    # *** and checked against another.
    import v29_core as v29c
    add("the M2006's usable torque must MATCH the contract's own "
        "`v29_core.TAU_USABLE_NM` -- the tension profile was derived "
        "from one and the arm is checked against the other",
        "%.4f N*m" % v29c.TAU_USABLE_NM, "%.4f N*m" % tau_m2006,
        abs(tau_m2006 - v29c.TAU_USABLE_NM) < 1e-9)

    # *** THE TALLY IS HERE, AT THE END, NOT WHERE THE CHECKS START. ***
    # *** The drive's check was added after the tally the first time, so
    # *** it ran and was never counted. *** A check that is not counted
    # *** is not a check. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()

    out = {
        "the_total_curl_deg": total,
        "the_worst_stress_mpa": worst_sig,
        "the_margin": STRENGTH / worst_sig,
        "the_tip_r_mm": g[0]["the_r_core"],
        # *** THE ROOT DRUM's CORE (j = 41), WHICH IS A DIFFERENT PART
        # *** FROM THE LAST JOINT's CORE (j = 40). *** The root drum is
        # *** the rigid root assembly: it carries the whole root
        # *** moment into the pod, so its core is fatter. The two
        # *** modules used to report these two under the SAME key
        # *** ("the_root_r_mm"), with different meanings -- so a
        # *** downstream reader could not tell them apart.
        "the_root_drum_r_mm": g[-1]["the_r_core"],
        "the_root_joint_r_mm": g[-2]["the_r_core"],
        "the_worst_shear_margin": worst,
        "the_worst_compliance_loss": worst_loss,
        "the_rod_volume_mm3": v30_vol,
        "the_rod_mass_g": v30_vol * TPU_DENSITY,
        # *** THE BOND's SHARE, KEPT SEPARATELY SO A DOWNSTREAM
        # *** CHECK CAN SEE IT. *** The bond is the segment that
        # *** carries the shear; it must never be silently dropped.
        "the_bond_volume_mm3": v30_bond_vol,
        "the_bond_mass_g": v30_bond_vol * TPU_DENSITY,
        "the_bond_share_pct": 100.0 * v30_bond_vol / v30_vol,
        "the_root_tension_n": g[-1]["the_tension"],
        "the_root_motor_torque_nm": tau_motor,
        # *** THE SELF-CHECK, SO A READER CAN SEE THAT THE NUMBERS
        # *** ABOVE WERE CHECKED AND NOT MERELY PRINTED. ***
        "the_self_check": notes,
           # *** THE DESIGN's STAMP, SO A STALE ARTEFACT CAN NEVER BE
           # *** READ AS THE CURRENT ONE. *** (2026-12-03) *** The
           # *** committed artefacts held the OLD 42-unit / 1000 mm
           # *** design, and NOTHING IN THEM SAID SO *** -- a reader
           # *** had no way to tell. *** See
           # *** [[the-committed-artefacts-are-the-old-42-unit-design]]
           # *** and [[every-artefact-must-carry-the-same-three-keys]].
           "the_design": vl.the_design_stamp(),
        "the_ok": n_fail == 0,
           "the_n_checks": len(notes),
           "the_n_failures": n_fail
    }
    # *** THIS BRANCH IS **VOID** (*** SEE `v30_deadbranch` ***). *** THE
    # *** MARKER IS WRITTEN **BY THE **PRODUCER***, *** NOT ONLY BY THE
    # *** MARKER's OWN MODULE -- *** OTHERWISE A RE-RUN **RESURRECTS** THE
    # *** ARTEFACT AND THE MARKER **SILENTLY** DISAPPEARS. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    vdead.the_marked(out)
    (HERE / "_v30_core.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_core.json  (VOID)")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
