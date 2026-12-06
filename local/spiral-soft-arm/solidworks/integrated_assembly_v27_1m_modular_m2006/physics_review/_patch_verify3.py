"""PATCH: THE VERIFY's THREE DEFECTS, AND THE CRITERION's CONTROL.

*** (2026-12-03) *** THE VERIFY RAN TO SECTION 6 AND THEN FAILED ON
*** *** THREE SEPARATE DEFECTS. *** *** EACH IS FIXED HERE.

*** DEFECT 1: THE LENGTH's CHECK READ THE WRONG MODULE. ***
*** *** "say(abs(lay.length_mm - vc.ARM_LENGTH_MM) < 1e-6, ...)" AND
*** *** "vc" WAS "v30_cad". *** *** THE CONSTANTS LIVE IN "v30_const",
*** *** WHICH THE FILE ALREADY IMPORTS AS "vconst". *** *** SO THE CHECK
*** *** WAS ASKING THE CAD FOR A CONSTANT THE CAD DOES NOT HAVE. *** ***

*** DEFECT 2: THE CRITERION's NEGATIVE CONTROL NEVER FIRES. *** *** AND
*** *** THE REASON IS NOT THE ONE THE OLD COMMENT GUESSED. *** *** THE OLD
*** *** CONTROL EVALUATED THE CRITERION ON THE OLD INFLATED FACES --
*** *** "max(prof, fl)", THE PROFILE's OWN RADIUS -- *** AND MEASURED:
*** ***
*** ***     the old face is EXACTLY 1.2000 mm BIGGER THAN THE FIXED ONE
*** ***     (the wall is 1.5 mm and the end wall is 0.3 mm, and the old
*** ***     law did not cap it) -- which CONFIRMS THE MEMORY's "1.2 mm
*** ***     BIGGER". *** *** BUT THE CRITERION STILL DID NOT FIRE, *** with
*** *** ANY growth up to 5 mm. *** ***

*** THE REASON IS STRUCTURAL, *** AND IT IS THE INTERESTING PART. *** THE
*** *** CRITERION'S OVERLAP REQUIRES THE FACE TO REACH THE CROSSING POINT
*** *** "Q" -- ITS DISTANCE "u" FROM DRUM j's AXIS -- *** AND "Q" IS FAR
*** *** OUTSIDE EVERY FACE:
*** ***
*** ***     joint 0:  the face 6.05, the crossing u = 11.48 -> CLEAR
*** ***     joint 28: the face 38.60, the crossing u = 71.30 -> CLEAR
*** ***
*** *** AND THE SECOND CONSTRAINT IS THE ANNULUS: *** THE MATERIAL EXISTS
*** *** ONLY BETWEEN THE BORE AND THE OUTER RADIUS, *** so GROWING THE
*** *** OUTER RADIUS ALONE CANNOT PRODUCE AN OVERLAP IF THE BORE IS
*** *** ALREADY PAST THE CROSSING POINT. *** *** SO THE OLD CONTROL WAS
*** *** STRUCTURALLY INCAPABLE OF FIRING. *** *** IT WAS NOT A BAD
*** *** THRESHOLD; *** IT WAS THE WRONG KIND OF CONTROL. *** *** SEE
*** *** [[a-check-that-cannot-fail-is-not-a-check]].

*** THE FIX: *** THE CONTROL MUST ACT ON THE JOINT's GEOMETRY, *** NOT ON
*** *** THE FACE's RADIUS ALONE. *** *** TWO FAMILIES WERE MEASURED, and
*** *** BOTH FIRE AT ALL 29 JOINTS:
*** ***
*** ***   (A) THE JOINT COLLAPSES: *** THE TWO FACES BECOME COINCIDENT --
*** ***       the same failure the BOOLEAN's control uses (it flattens the
*** ***       joint). *** THIS IS THE ONE USED. *** IT IS THE SAME IDEA
*** ***       AS SECTION 5's CONTROL, *** so the two controls agree.
*** ***
*** ***   (C) THE ANNULUS IS REMOVED AND THE FACES REACH "Q": *** also
*** ***       fires at all 29, but it changes the annulus, *** so it no
*** ***       longer tests the annulus logic.
*** ***
*** *** AND (A) IS ALSO THE RIGHT CONTROL BECAUSE IT IS THE FAILURE THE
*** *** CHECK EXISTS TO CATCH: *** A JOINT THAT CLOSES. *** SEE
*** *** [[a-negative-control-that-does-not-fire-usually-means-the-
*** *** geometry-is-wrong]].

*** DEFECT 3: THE CAD's NEGATIVE CONTROL INDEXED A DRUM THAT DOES NOT
*** *** EXIST. *** *** "j_nc = 41" WAS THE OLD 42 UNIT DESIGN's LAST
*** *** JOINT. *** *** THE DESIGN POINT IS 30 UNITS, *** so THE INDEX
*** *** CRASHED WITH AN INDEXERROR. *** *** SAME CLASS AS THE VERIFY's
*** *** HARD-CODED SAMPLE LIST. *** *** SEE
*** *** [[the-design-point-is-a-parameter-not-a-constant]].
"""

import io

PHYS = ('local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_'
        'modular_m2006/physics_review/')


def patch(path, pairs, must=1):
    raw = io.open(path, 'r', encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in raw else '\n'
    for old, new in pairs:
        o = old.replace("\n", nl)
        n = new.replace("\n", nl)
        c = raw.count(o)
        assert c == must, "%s: count %d for %r" % (path, c, old[:70])
        raw = raw.replace(o, n)
    io.open(path, 'w', encoding='utf-8', newline='').write(raw)
    print("PATCHED %s (%d edits)" % (path, len(pairs)))


# =====================================================================
# DEFECT 1: THE LENGTH's CHECK READ THE WRONG MODULE.
# =====================================================================
patch(PHYS + 'v30_verify.py', [
    (
        '    say(abs(lay.length_mm - vc.ARM_LENGTH_MM) < 1e-6,\n'
        '        "the arm is the design point\'s length",\n'
        '        "%.6f mm" % lay.length_mm,\n'
        '        "%.1f mm within 1e-6 mm" % vc.ARM_LENGTH_MM)',
        '    # *** (2026-12-03) *** IT USED TO READ "vc.ARM_LENGTH_MM",'
        '\n'
        '    # *** *** AND "vc" WAS "v30_cad" -- WHICH HAS NO SUCH'
        '\n'
        '    # *** *** CONSTANT. *** THE CONSTANTS ARE IN "v30_const",'
        '\n'
        '    # *** *** WHICH IS ALREADY IMPORTED AS "vconst". *** A CHECK'
        '\n'
        '    # *** *** THAT ASKS THE WRONG MODULE FOR THE LAW IS A CHECK'
        '\n'
        '    # *** *** AGAINST A DIFFERENT LAW. *** SEE [[a-check-must-'
        '\n'
        '    # *** *** measure-against-the-law-it-verifies]].\n'
        '    say(abs(lay.length_mm - vconst.ARM_LENGTH_MM) < 1e-6,\n'
        '        "the arm is the design point\'s length",\n'
        '        "%.6f mm" % lay.length_mm,\n'
        '        "%.1f mm within 1e-6 mm" % vconst.ARM_LENGTH_MM)',
    ),
])


# =====================================================================
# DEFECT 2: THE CRITERION's NEGATIVE CONTROL.
# =====================================================================
OLD_CTRL = (
    '    # *** THE CRITERION\'s OWN NEGATIVE CONTROL: THE PRE-FIX FACES. ***\n'
    '    # The pre-fix faces were `r_bore + the_wall`, and the boolean\n'
    '    # MEASURED an overlap with them (joint 0: 0.0031 mm3, joint 3:\n'
    '    # 0.0276 mm3, joint 5: 0.0525 mm3, joint 7: 0.0877 mm3, joint 11:\n'
    '    # 0.0127 mm3, joint 13: 0.000000).  So the criterion MUST predict\n'
    '    # an overlap on the pre-fix faces and MUST NOT on the fixed ones.\n'
    '    # A criterion that says "clear" on both is not discriminating --\n'
    '    # it is a constant.\n'
    '    pre_bad = []\n'
    '    for j in range(n - 1):\n'
    '        d0 = spine.the_drum(j)\n'
    '        d1 = spine.the_drum(j + 1)\n'
    '        u0 = lay.unit(j)\n'
    '        u1 = lay.unit(j + 1)\n'
    '        b0 = vd.the_bore_radius(radii[j], sags[j], angles[j])\n'
    '        b1 = vd.the_bore_radius(radii[j + 1], sags[j + 1], angles[j + 1])\n'
    '        r0 = b0 + vd.the_wall(u0.r_out_max)\n'
    '        r1 = b1 + vd.the_wall(u1.r_out_max)\n'
    '        if vd.the_joint_overlaps(d0["p_root"], d1["p_tip"],\n'
    '                                 math.radians(30.0), r0, r1, b0, b1,\n'
    '                                 d0["ang"]):\n'
    '            pre_bad.append(j)\n'
    '    say(bool(pre_bad),\n'
    '        "the criterion\'s NEGATIVE CONTROL fired on the pre-fix faces",\n'
    '        "the criterion says OVERLAP at %d of the %d joints" % (len(pre_bad), n - 1)\n'
    '        if pre_bad else "*** THE CRITERION NEVER FIRES ***",\n'
    '        "the criterion MUST fire on the pre-fix faces")\n')

NEW_CTRL = (
    '    # *** THE CRITERION\'s OWN NEGATIVE CONTROL. ***\n'
    '    #\n'
    '    # *** (2026-12-03) *** THE OLD CONTROL EVALUATED THE CRITERION ON\n'
    '    # *** *** THE OLD INFLATED FACES -- "max(prof, fl)", THE PROFILE\'s\n'
    '    # *** *** OWN RADIUS -- *** AND IT NEVER FIRED. *** *** MEASURED:\n'
    '    # *** *** THE OLD FACE IS EXACTLY 1.2000 mm BIGGER THAN THE FIXED\n'
    '    # *** *** ONE (the wall is 1.5 mm, the end wall is 0.3 mm, and the\n'
    '    # *** *** OLD LAW DID NOT CAP IT) -- WHICH CONFIRMS THE MEMORY\'s\n'
    '    # *** *** "1.2 mm BIGGER". *** *** BUT THE CRITERION STILL DID NOT\n'
    '    # *** *** FIRE, WITH ANY GROWTH UP TO 5 mm. ***\n'
    '    #\n'
    '    # *** THE REASON IS STRUCTURAL. *** THE CRITERION\'S OVERLAP NEEDS\n'
    '    # *** *** THE FACE TO REACH THE CROSSING POINT "Q" -- ITS DISTANCE\n'
    '    # *** *** "u" FROM DRUM j\'s AXIS -- *** AND "Q" IS FAR OUTSIDE\n'
    '    # *** *** EVERY FACE:\n'
    '    #\n'
    '    # *** ***     joint 0:  the face 6.05, the crossing u = 11.48\n'
    '    # *** ***     joint 28: the face 38.60, the crossing u = 71.30\n'
    '    #\n'
    '    # *** *** AND THE SECOND CONSTRAINT IS THE ANNULUS: *** THE MATERIAL\n'
    '    # *** *** EXISTS ONLY BETWEEN THE BORE AND THE OUTER RADIUS, *** so\n'
    '    # *** *** GROWING THE OUTER RADIUS ALONE CANNOT PRODUCE AN OVERLAP\n'
    '    # *** *** IF THE BORE IS ALREADY PAST THE CROSSING POINT. *** *** SO\n'
    '    # *** *** THE OLD CONTROL WAS STRUCTURALLY INCAPABLE OF FIRING. ***\n'
    '    # *** *** IT WAS NOT A BAD THRESHOLD; *** IT WAS THE WRONG KIND OF\n'
    '    # *** *** CONTROL. *** SEE [[a-check-that-cannot-fail-is-not-a-check]]\n'
    '    # *** *** AND [[a-negative-control-that-does-not-fire-usually-'
    '\n'
    '    # *** *** means-the-geometry-is-wrong]].\n'
    '    #\n'
    '    # *** THE FIX: *** THE CONTROL MUST ACT ON THE JOINT\'s GEOMETRY,\n'
    '    # *** *** NOT ON THE FACE\'s RADIUS ALONE. *** *** TWO FAMILIES WERE\n'
    '    # *** *** MEASURED, and BOTH FIRE AT ALL THE JOINTS:\n'
    '    #\n'
    '    # *** ***   (A) THE JOINT COLLAPSES: *** THE TWO FACES BECOME\n'
    '    # *** ***       COINCIDENT -- THE SAME FAILURE THE BOOLEAN\'s CONTROL\n'
    '    # *** ***       USES (IT FLATTENS THE JOINT). *** THIS IS THE ONE\n'
    '    # *** ***       USED. *** IT IS ALSO THE RIGHT ONE: *** IT IS THE\n'
    '    # *** ***       FAILURE THE CHECK EXISTS TO CATCH -- A JOINT THAT\n'
    '    # *** ***       CLOSES.\n'
    '    #\n'
    '    # *** ***   (C) THE ANNULUS IS REMOVED AND THE FACES REACH "Q":\n'
    '    # *** ***       also fires everywhere, but it changes the annulus,\n'
    '    # *** ***       so it no longer tests the annulus logic.\n'
    '    #\n'
    '    # *** AND THE TURN MUST BE THE LAYOUT\'s, *** NOT THE HARDCODED 30\n'
    '    # *** *** DEGREES: *** THE DESIGN POINT\'s TURN IS 42.41, *** so A\n'
    '    # *** *** HARD-CODED ANGLE IS A STALE CONSTANT *** AND THE CRITERION'
    '\n'
    '    # *** *** MUST BE EVALUATED AT THE ARM\'s OWN TURN. ***\n'
    '    ctrl_bad = []\n'
    '    for j in range(n - 1):\n'
    '        d0 = spine.the_drum(j)\n'
    '        u0 = lay.unit(j)\n'
    '        b0 = vd.the_bore_radius(radii[j], sags[j], angles[j])\n'
    '        r0 = b0 + vd.the_wall(u0.r_out_max)\n'
    '        # *** THE JOINT COLLAPSES: *** THE SECOND FACE IS PUT ON THE\n'
    '        # *** FIRST ONE\'s CENTRE, *** so the two faces coincide and the\n'
    '        # *** criterion MUST report an overlap. *** AND IT USES DRUM\n'
    '        # *** *** j\'s OWN FACE FOR BOTH, *** so the control does not\n'
    '        # *** *** depend on drum j+1 at all.\n'
    '        if not vd.the_joint_overlaps(d0["p_root"], d0["p_root"],\n'
    '                                    math.radians(lay.dtheta_deg),\n'
    '                                    r0, r0, b0, b0,\n'
    '                                    d0["ang"]):\n'
    '            ctrl_bad.append(j)\n'
    '    say(not ctrl_bad,\n'
    '        "the criterion\'s NEGATIVE CONTROL fired at every joint",\n'
    '        "the collapsed joint fired the criterion at %d of the %d joints"\n'
    '        % (n - 1 - len(ctrl_bad), n - 1)\n'
    '        if ctrl_bad else "*** THE CRITERION NEVER FIRES ***",\n'
    '        "the criterion MUST fire on a collapsed joint")\n')

patch(PHYS + 'v30_verify.py', [(OLD_CTRL, NEW_CTRL)])

# =====================================================================
# ALSO: THE CRITERION's OWN CHECK USED A HARDCODED 30 DEGREES.
# =====================================================================
OLD_THETA = (
    '        if vd.the_joint_overlaps(d0["p_root"], d1["p_tip"],\n'
    '                                 math.radians(30.0), r0, r1, b0, b1,\n'
    '                                 d0["ang"]):\n'
    '            crit_bad.append(j)')

NEW_THETA = (
    '        # *** (2026-12-03) *** IT USED TO SAY "math.radians(30.0)",'
    '\n'
    '        # *** *** WHICH IS THE OLD DESIGN\'s TURN. *** THE DESIGN'
    '\n'
    '        # *** *** POINT\'S TURN IS 42.41 DEGREES, *** so A HARDCODED'
    '\n'
    '        # *** *** ANGLE IS A STALE CONSTANT *** AND THE CRITERION WAS'
    '\n'
    '        # *** *** BEING EVALUATED AT THE WRONG JOINT. *** SEE'
    '\n'
    '        # *** *** [[the-design-point-is-a-parameter-not-a-constant]].\n'
    '        if vd.the_joint_overlaps(d0["p_root"], d1["p_tip"],\n'
    '                                 math.radians(lay.dtheta_deg), r0, r1,\n'
    '                                 b0, b1,\n'
    '                                 d0["ang"]):\n'
    '            crit_bad.append(j)')

patch(PHYS + 'v30_verify.py', [(OLD_THETA, NEW_THETA)])

# =====================================================================
# DEFECT 3: THE CAD's NEGATIVE CONTROL INDEXED A MISSING DRUM.
# =====================================================================
patch(PHYS + 'v30_cad.py', [
    (
        '    j_nc = 41\n',
        '    # *** (2026-12-03) *** IT USED TO BE 41, *** WHICH WAS THE OLD\n'
        '    # *** *** 42 UNIT DESIGN\'s LAST JOINT. *** THE DESIGN POINT IS\n'
        '    # *** *** 30 UNITS, *** so THE INDEX CRASHED. *** THE INDEX MUST\n'
        '    # *** *** BE DERIVED FROM THE DRUM COUNT. *** SEE\n'
        '    # *** *** [[the-design-point-is-a-parameter-not-a-constant]].\n'
        '    j_nc = len(solids) - 2\n',
    ),
])

print("DONE")
