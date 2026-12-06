"""PATCH: THE GLOBAL GROOVE MUST BE BUILT IN THE UNROLLED FRAME.

*** (2026-12-03) *** THE CAD REPORTED:
*** ***
*** ***     the groove cut from 7 drums, 23 failure(s)
*** ***     *** THE GROOVE's CUT DID NOTHING ON THE DRUM 8
*** ***
*** *** AND THE ARM'S MASS CAME OUT AT 841.61 g. *** *** THE FIRST FIX
*** *** (COMMITTED AS "THE GROOVE MUST FOLLOW THE DRUM, NOT THE ARC")
*** *** FOLLOWED EACH DRUM's STRAIGHT AXIS, *** AND IT PUT THE GROOVE
*** *** EXACTLY ON THE AXIS (0.000000 mm), *** BUT IT STILL DID NOT CUT:
*** *** THE GROOVE's CENTRE IS THE CABLE's LINE, *** WHICH IS NOT ON THE
*** *** DRUM's AXIS -- IT IS AT "the_channel_axis" FROM IT.

*** *** AND THE MEASUREMENT THAT SETTLES IT: *** THE GROOVE's CENTRE AND
*** *** THE DRUM's CUT HOLE DIFFER BY 6.7 TO 7.7 mm -- *** THIRTEEN TIMES
*** *** THE HOLE's RADIUS. *** *** SO THE TWO CUTS DESCRIBE TWO DIFFERENT
*** *** CABLE PATHS, *** AND THE ARM HAD NO SINGLE ANSWER.

*** *** THE ANSWER IS THE V29's, *** AND IT IS THE PROVEN ONE. *** *** IN
*** *** THE V29, THE DRUM IS LOFTED ALONG +X IN THE UNROLLED FRAME, *** AND
*** *** THE CABLE CHANNEL IS CUT AS ONE GLOBAL OBJECT IN THAT SAME FRAME:
*** ***
*** ***     solid = solid.cut(cable_channel(lay))
*** *
*** *** THERE IS NO PER-DRUM CHANNEL IN THE V29 AT ALL. *** *** THE
*** *** DRUM's SECTION (THE MEASURED TREFOIL) AND THE CHANNEL ARE BOTH IN
*** *** THE UNROLLED FRAME, *** AT THE SAME AZIMUTHS (0/120/240), *** so
*** *** THE CHANNEL PASSES THROUGH EVERY DRUM's LOBE, *** AND THE CABLE
*** *** PATH IS CONTINUOUS FROM THE TIP TO THE ROOT. *** *** THAT IS THE
*** *** ARCHITECTURE, *** AND IT IS PROVEN BY A WORKING DESIGN. *** ***

*** THE V30 HAS BOTH, AND THEY DISAGREE. *** THE V30's PER-DRUM CHANNEL
*** *** IS CUT AT THE LOCAL AZIMUTHS 0/120/240 IN THE DRUM's OWN FRAME --
*** *** WHICH IS RIGHT -- *** BUT THEN THE DRUM IS ROTATED BY "ang_j" WHEN
*** *** IT IS PLACED ON THE SPINE, *** SO THE HOLE's WORLD AZIMUTH IS
*** *** "ang_j", *** WHICH ADVANCES 42.4138 DEG PER JOINT. *** *** MEASURED:
*** ***
*** ***     drum 0: the world azimuth of its local 0 =   0.0000 deg
*** ***     drum 1:                                       42.4138 deg
*** ***     drum 2:                                       84.8276 deg
*** ***
*** *** AND THE GROOVE's OWN RADIAL IS THE ARC's RADIAL, *** WHICH ALSO
*** *** ADVANCES 42.41 DEG PER JOINT -- *** BUT FROM A DIFFERENT PHASE.
*** *** THAT IS WHY THE TWO DISAGREE BY 6.7 TO 7.7 mm.

*** THE FIX: *** BUILD THE GROOVE IN THE UNROLLED FRAME, ALONG +X, *** AND
*** *** THEN CUT IT FROM EVERY DRUM IN THAT SAME FRAME. *** *** THE GROOVE
*** *** BECOMES A SINGLE STRAIGHT LOFT OVER THE WHOLE ARM -- *** EXACTLY
*** *** THE V29's "cable_channel" -- *** AND IT PASSES THROUGH EVERY
*** *** DRUM's LOBE BY CONSTRUCTION, *** BECAUSE BOTH ARE AT THE SAME
*** *** AZIMUTHS IN THE SAME FRAME. *** ***

*** AND THE PER-DRUM CHANNEL BECOMES REDUNDANT. *** *** IT IS A SECOND
*** *** COPY OF THE SAME CUT, *** AT A DIFFERENT RADIUS, *** AND IT IS
*** *** THE ONE THAT WAS MISALIGNED. *** *** SEE
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
*** *** AND [[the-arm-is-three-cable-and-the-cad-cut-one]].

*** *** AND THE ARC IS STILL NEEDED FOR THE RADIUS: *** the channel's
*** *** radius is a function of the arm's arc length x, *** so the groove's
*** *** SECTIONS MUST BE SAMPLED AT THE RIGHT x -- *** and the x IS the
*** *** drum's local coordinate plus its x_start. *** *** WHICH IS WHAT
*** *** THE FIRST FIX DID. *** *** SO THE FIRST FIX's x-MAPPING IS KEPT,
*** *** AND ONLY THE FRAME CHANGES.
"""

import io

HERE = 'local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_' \
       'm2006/physics_review/'
p = HERE + '_v30_groove.py'

raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

# ---- THE WHOLE FUNCTION, REPLACED ------------------------------------
START = 'def the_groove_solid(lay, spine, azimuth_deg, n_stations=25,'
END = 'def the_groove(lay, spine, n_stations=25):'

i = raw.find(START)
j = raw.find(END)
assert i > 0 and j > i, (i, j)

NEW_FUNC = '''def the_groove_solid(lay, spine, azimuth_deg, n_stations=25,
                     n_pts=16):
    """The groove as ONE solid, along the WHOLE ARM, at one azimuth.

    *** (2026-12-03) *** THE GROOVE IS BUILT IN THE **UNROLLED** FRAME,
    *** ALONG +X -- *** EXACTLY AS THE V29's "cable_channel" IS. *** ***

    *** THE V29's PROVEN ARCHITECTURE: *** THE DRUM IS LOFTED ALONG +X IN
    *** THE UNROLLED FRAME, AND THE CHANNEL IS CUT AS ONE GLOBAL OBJECT
    *** IN THAT SAME FRAME -- "solid = solid.cut(cable_channel(lay))" --
    *** THERE IS NO PER-DRUM CHANNEL AT ALL. *** THE DRUM's SECTION AND
    *** THE CHANNEL ARE BOTH AT THE AZIMUTHS 0/120/240 IN THE SAME FRAME,
    *** so THE CHANNEL PASSES THROUGH EVERY DRUM's LOBE, AND THE CABLE
    *** PATH IS CONTINUOUS FROM THE TIP TO THE ROOT. ***

    *** THE V30 HAD BOTH, AND THEY DISAGREE. *** THE PER-DRUM CHANNEL IS
    *** CUT AT THE LOCAL AZIMUTHS, WHICH IS RIGHT -- *** BUT THE DRUM IS
    *** THEN ROTATED BY "ang_j" WHEN IT IS PLACED ON THE SPINE, so THE
    *** HOLE's WORLD AZIMUTH ADVANCES 42.4138 DEG PER JOINT. *** AND THE
    *** GROOVE's OWN RADIAL IS THE ARC's RADIAL, WHICH ADVANCES 42.41 DEG
    *** PER JOINT FROM A DIFFERENT PHASE. *** MEASURED: THE GROOVE's
    *** CENTRE AND THE DRUM's CUT HOLE DIFFER BY 6.7 TO 7.7 mm -- THIRTEEN
    *** TIMES THE HOLE's RADIUS -- so THE ARM HAD TWO CABLE PATHS AND NO
    *** SINGLE ANSWER. ***

    *** THE FIX: *** BUILD THE GROOVE IN THE UNROLLED FRAME. *** IT
    *** BECOMES A SINGLE STRAIGHT LOFT OVER THE WHOLE ARM, AND IT PASSES
    *** THROUGH EVERY DRUM's LOBE BY CONSTRUCTION.

    *** AND THE RADIUS IS STILL SAMPLED AT THE RIGHT x: *** the channel's
    *** radius is a function of the arm's arc length, *** and the x IS
    *** the drum's local coordinate plus its x_start. *** THE ARC IS
    *** NEEDED FOR THE x, NOT FOR THE SHAPE.
    """
    a = math.radians(azimuth_deg)
    n = lay.unit_count

    # ---- the path, in the UNROLLED frame: x along the arm --------------
    path = []
    for j in range(n):
        u = lay.unit(j)
        for k in range(n_stations):
            xl = u.length * k / float(n_stations - 1)
            path.append((u.x_start + xl, j, xl))

    # ---- the sections --------------------------------------------------
    secs = []
    for (x, j, xl) in path:
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        # the section's centre: at the moment arm, at the azimuth, in the
        # unrolled frame's y
        cy = r_c * math.sin(a)
        cz = r_c * math.cos(a)
        # the section's plane is the unrolled frame's YZ plane, so its
        # basis is Y and Z
        _e1 = (0.0, 1.0, 0.0)
        _e2 = (0.0, 0.0, 1.0)
        secs.append(the_section((x, cy, cz), _e1, _e2, r_h, n_pts))
    return cq.Solid.makeLoft(secs, ruled=True)


'''

raw = raw[:i] + NEW_FUNC + raw[j:]
io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the groove's frame")
