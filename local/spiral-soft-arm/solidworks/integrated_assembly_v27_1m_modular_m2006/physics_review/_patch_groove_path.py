"""PATCH: THE GLOBAL GROOVE's PATH DOES NOT FOLLOW THE DRUMS.

*** (2026-12-03) *** THE CAD's SELF-CHECK REPORTED:
*** ***
*** ***     the groove cut from 7 drums, 23 failure(s)
*** ***     *** THE GROOVE's CUT DID NOTHING ON THE DRUM 8
*** ***     ... (through the drum 21)
*** ***
*** *** AND THE ARM'S MASS CAME OUT AT 841.61 g, *** WHICH IS FAR TOO
*** *** HEAVY: *** THE GROOVE IS THE CABLE's CHANNEL, *** SO A DRUM WITH
*** *** NO GROOVE IS A DRUM WITH NO CABLE PASSAGE.
*** *
*** *** THE ROOT CAUSE IS THE PATH, AND IT IS STRUCTURAL. *** THE GROOVE's
*** *** PATH IS BUILT FROM "spine.the_arc_point(j, t)" -- THE ARC. *** BUT
*** *** THE DRUM IS NOT AN ARC: *** "spine.the_drum(j)" PUTS THE DRUM ON A
*** *** STRAIGHT LINE ALONG THE TANGENT AT ITS BOND:
*** ***
*** ***     d = (cos(ang), sin(ang))
*** ***     p_root = p_tip + the_length * d
*** *
*** *** THE ARC IS THE SPINE's CENTRELINE, WHICH PASSES THROUGH THE GAP,
*** *** NOT THROUGH THE DRUM. *** SO THE GROOVE WAS FOLLoWING A PATH THAT
*** *** IS 4.3 TO 11.9 mm AWAY FROM THE DRUM IT WAS SUPPOSED TO CUT:
*** ***
*** ***     drum 0: the arc's distance to the drum's axis  4.29 .. 7.24 mm
*** ***     drum 3:                                       4.98 .. 8.63 mm
*** ***     drum 8:                                       6.80 .. 11.86 mm
*** *
*** *** AND THE GROOVE's RADIUS IS ABOUT 1 mm, *** SO THE CUT MISSED THE
*** *** DRUM ENTIRELY. *** THE CHECK CAUGHT IT, *** because the CAD
*** *** GUARDS THE BOOLEAN AND COUNTS THE FAILURES.

*** AND THE SECOND DEFECT IS THE SAME PLACE. *** THE SECTION's RADIUS
*** *** COMES FROM THE LAYOUT's "x", AND "x" WAS COMPUTED AS:
*** ***
*** ***     x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH
*** *
*** *** "spine.TH" IS THE JOINT's TURN (0.7403 rad), *** NOT A SPAN
*** *** FRACTION, *** AND "t" IS AN ARC ANGLE IN RADIANS -- *** so THE
*** *** DIVISION IS DIMENSIONALLY WRONG. *** AT THE FIRST STATION IT GAVE
*** *** x = 13.36 mm WHERE THE UNIT BEGINS AT 1.73 mm, *** AND AT THE
*** *** LAST IT GAVE 17.00 mm WHERE THE UNIT ENDS AT 17.00 mm -- *** so
*** *** THE WHOLE SPAN's SECTIONS WERE SAMPLED FROM THE UNIT's LAST
*** *** THIRD. *** THE RADIUS IS A FUNCTION OF x, *** so THE GROOVE WAS
*** *** ALSO THE WRONG SIZE.

*** THE FIX: *** THE PATH MUST FOLLOW THE PART IT CUTS. *** FOR EACH
*** *** DRUM, THE GROOVE RUNS ALONG THAT DRUM's STRAIGHT AXIS, FROM ITS
*** *** TIP FACE TO ITS ROOT FACE, *** WITH THE HEADING CONSTANT (THE
*** *** DRUM IS STRAIGHT). *** THE GAP's ARC IS THE STRAIGHT DRUM's
*** *** CONTINUATION, *** so THE PATH IS CONTINUOUS: *** THE DRUM's AXIS
*** *** ENDS WHERE THE GAP's ARC BEGINS. *** SEE
*** *** [[the-v30-has-no-cable-path-across-the-joint]] AND
*** *** [[a-check-that-is-not-counted-is-not-a-check]].
*** *
*** *** AND THE RADIUS's "x" MUST BE THE LAYOUT's x OF THE POINT ON THE
*** *** DRUM, *** which IS THE LOCAL COORDINATE ALONG THE AXIS: ***
*** *** "x_start + the_local_distance". *** SO THE TWO ARE FIXED BY THE
*** *** SAME FACT: *** THE GROOVE FOLLOWS THE DRUM, *** SO IT SAMPLES THE
*** *** DRUM's OWN RADIUS LAW AT ITS OWN COORDINATES.
"""

import io

p = ('local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_'
     'm2006/physics_review/_v30_groove.py')

raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

OLD_PATH = (
    '    # ---- the path, as (point, heading, j, t, f) -----------------------\n'
    '    path = []\n'
    '    for j in range(n - 1):\n'
    '        sp = spine.spans[j]\n'
    '        for k in range(n_stations):\n'
    '            t = sp["a1"] + sp["a2"] * k / float(n_stations - 1)\n'
    '            p = spine.the_arc_point(j, t)\n'
    '            heading = sp["the_heading0"] + t\n'
    '            path.append((p, heading, j, t, k / float(n_stations - 1)))\n')

NEW_PATH = (
    '    # ---- the path, as (point, heading, j, the_local_x) --------------\n'
    '    #\n'
    '    # *** (2026-12-03) *** THE PATH MUST FOLLOW THE PART IT CUTS.\n'
    '    # *** *** IT USED TO FOLLOW THE SPINE\'s ARC, *** BUT THE DRUM IS\n'
    '    # *** *** NOT AN ARC: "spine.the_drum(j)" PUTS IT ON A STRAIGHT\n'
    '    # *** *** LINE ALONG THE TANGENT AT ITS BOND. *** THE ARC IS THE\n'
    '    # *** *** SPINE\'s CENTRELINE, WHICH PASSES THROUGH THE GAP AND NOT\n'
    '    # *** *** THROUGH THE DRUM. *** SO THE GROOVE WAS 4.3 TO 11.9 mm\n'
    '    # *** *** AWAY FROM THE DRUM IT WAS SUPPOSED TO CUT, *** AND THE\n'
    '    # *** *** CUT MISSED THE DRUM ENTIRELY. ***\n'
    '    #\n'
    '    # *** THE FIX: *** THE GROOVE RUNS ALONG EACH DRUM\'s OWN STRAIGHT\n'
    '    # *** *** AXIS, FROM ITS TIP FACE TO ITS ROOT FACE, *** WITH A\n'
    '    # *** *** CONSTANT HEADING -- *** AND THE GAP\'s ARC IS THE STRAIGHT\n'
    '    # *** *** DRUM\'s CONTINUATION, *** so THE PATH IS CONTINUOUS.\n'
    '    path = []\n'
    '    for j in range(n - 1):\n'
    '        sp = spine.spans[j]\n'
    '        d = spine.the_drum(j)\n'
    '        u = lay.unit(j)\n'
    '        ux, uy = d["d"]\n'
    '        ang = d["ang"]\n'
    '        # --- THE DRUM: STRAIGHT, ALONG ITS OWN AXIS ---\n'
    '        for k in range(n_stations):\n'
    '            f = k / float(n_stations - 1)\n'
    '            xl = u.length * f\n'
    '            p = (d["p_tip"][0] + xl * ux, d["p_tip"][1] + xl * uy)\n'
    '            path.append((p, ang, j, xl))\n'
    '        # --- THE GAP: THE ARC, WHICH IS THE DRUM\'s CONTINUATION ---\n'
    '        for k in range(1, n_stations):\n'
    '            f = k / float(n_stations - 1)\n'
    '            t = sp["a1"] + sp["a2"] * f\n'
    '            p = spine.the_arc_point(j, t)\n'
    '            heading = sp["the_heading0"] + t\n'
    '            path.append((p, heading, j, None))\n')

assert raw.count(OLD_PATH) == 1, raw.count(OLD_PATH)
raw = raw.replace(OLD_PATH, NEW_PATH)

# ---- THE ROOT DRUM's PATH ENTRY: IT USED "t = None" AND "f" ----
OLD_ROOT = (
    '        path.append((_p, spine.tip[2], n - 1, None, _f))\n')
NEW_ROOT = (
    '        path.append((_p, spine.tip[2], n - 1,\n'
    '                     lay.unit(n - 1).length * _f))\n')
assert raw.count(OLD_ROOT) == 1, raw.count(OLD_ROOT)
raw = raw.replace(OLD_ROOT, NEW_ROOT)

# ---- THE SECTION LOOP: THE "x" WAS DIMENSIONALLY WRONG ----
OLD_LOOP = (
    '    secs = []\n'
    '    for i, (p, heading, j, t, f) in enumerate(path):\n'
    '        # the layout\'s x at this point of the spine\n'
    '        if t is None:\n'
    '            # the root drum: the x advances along the drum\'s length\n'
    '            x = lay.unit(j).x_start + lay.unit(j).length * f\n'
    '        else:\n'
    '            x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH\n')

NEW_LOOP = (
    '    secs = []\n'
    '    for i, (p, heading, j, xl) in enumerate(path):\n'
    '        # the layout\'s x at this point of the path\n'
    '        #\n'
    '        # *** (2026-12-03) *** IT USED TO SAY\n'
    '        #\n'
    '        # ***     x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH\n'
    '        #\n'
    '        # *** WHICH IS DIMENSIONALLY WRONG: "spine.TH" IS THE JOINT\'s\n'
    '        # *** TURN (0.7403 rad), NOT A SPAN FRACTION, AND "t" WAS AN ARC\n'
    '        # *** ANGLE IN RADIANS. *** AT THE FIRST STATION IT GAVE\n'
    '        # *** x = 13.36 mm WHERE THE UNIT BEGINS AT 1.73 mm, *** AND AT\n'
    '        # *** THE LAST 17.00 mm WHERE THE UNIT ENDS AT 17.00 mm -- *** so\n'
    '        # *** THE WHOLE SPAN\'s SECTIONS WERE SAMPLED FROM THE UNIT\'s\n'
    '        # *** LAST THIRD. *** AND THE RADIUS IS A FUNCTION OF x, *** so\n'
    '        # *** THE GROOVE WAS ALSO THE WRONG SIZE.\n'
    '        #\n'
    '        # *** NOW THE PATH CARRIES THE LOCAL DISTANCE ALONG THE DRUM\n'
    '        # *** ITSELF, *** so THE RADIUS IS SAMPLED AT THE DRUM\'s OWN\n'
    '        # *** COORDINATES. *** FOR THE GAP, "xl" IS None *** AND THE x\n'
    '        # *** IS THE DRUM\'s ROOT END, *** which IS WHERE THE GAP STARTS.\n'
    '        if xl is None:\n'
    '            x = lay.unit(j).x_start + lay.unit(j).length\n'
    '        else:\n'
    '            x = lay.unit(j).x_start + xl\n')

assert raw.count(OLD_LOOP) == 1, raw.count(OLD_LOOP)
raw = raw.replace(OLD_LOOP, NEW_LOOP)

io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the groove's path")
