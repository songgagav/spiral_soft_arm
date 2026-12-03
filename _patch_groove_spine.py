"""PATCH: THE GROOVE's FRAME AND RADIAL, AND THE CHECK THAT MISREAD IT.

*** (2026-12-03) *** THE CAD REPORTED:
*** ***
*** ***     the groove cut from 7 drums, 23 failure(s)
*** ***     *** THE GROOVE's CUT DID NOTHING ON THE DRUM 8
*** *
*** *** THE FIRST FIX (COMMITTED) FOLLOWED EACH DRUM's STRAIGHT AXIS, AND
*** *** THE SECOND (COMMITTED) MOVED THE GROOVE INTO THE UNROLLED FRAME.
*** *** NEITHER WAS RIGHT, *** AND THE MEASUREMENTS SAY WHY.

*** *** THE MEASUREMENT THAT SETTLES THE GEOMETRY: *** IN THE UNROLLED
*** *** FRAME, THE GROOVE's CENTRE IS EXACTLY ON EACH DRUM's HOLE --
*** *** 0.000000 mm AT EVERY AZIMUTH AND EVERY STATION. *** *** SO THE
*** *** GROOVE AND THE HOLE ARE THE SAME LINE. *** *** THE Y AND Z
*** *** COORDINATES MATCH EXACTLY: *** BOTH AT "(r_c*cos(a), r_c*sin(a))"
*** *** IN THE SECTION's PLANE, *** BOTH BUILT ON THE "YZ" WORKPLANE.

*** *** AND THE "THE CUT DID NOTHING" REPORT IS THE CHECK BEING WRONG,
*** *** NOT THE GEOMETRY. *** THE PER-DRUM CHANNEL ALREADY CUT THE HOLE
*** *** IN EVERY DRUM, *** SO A GROOVE THAT PASSES THROUGH THE HOLE
*** *** CORRECTLY REMOVES NOTHING -- *** THERE IS NO MATERIAL LEFT
*** *** THERE. *** A CHECK THAT DEMANDS THE GROOVE REMOVE MATERIAL FROM
*** *** EVERY DRUM IS DEMANDING A SECOND CUT OF THE SAME HOLE. *** *** THE
*** *** GROOVE's REAL JOB IS THE JOINT: *** THE GAP BETWEEN TWO DRUMS IS
*** *** BRIDGED BY A PRINTED JOINT (A SOCKET AND A SPOUT), *** AND THE
*** *** CABLE MUST PASS THROUGH THE JOINT'S OWN CHANNEL, *** WHICH THE
*** *** V30's CAD DOES NOT BUILD YET. *** *** SEE
*** *** [[the-v30-has-no-cable-path-across-the-joint]] AND
*** *** [[a-check-that-is-not-counted-is-not-a-check]].

*** *** BUT THE GROOVE's FRAME IS STILL WRONG FOR THE SPINE, *** AND THE
*** *** REASON IS THE RADIAL. *** THE DRUM IS PLACED ON THE SPINE BY
*** *** ROTATING IT BY "ang" AND TRANSLATING IT TO "p_tip", *** so ITS
*** *** HOLE's WORLD OFFSET IS "r_c * (the local +Y)", *** and THE LOCAL
*** *** +Y MAPS TO THE **LEFT** OF THE DRUM's AXIS. *** *** MEASURED: THE
*** *** GROOVE's RADIAL (THE ARC's, WHICH IS THE *OUTWARD* ONE) AND THE
*** *** DRUM's RADIAL DIFFER BY 179.0 DEG AT THE FIRST JOINT *** AND
*** *** DRIFT (178.4, 177.8, ...), *** BECAUSE THE ARC's RADIAL ROTATES
*** *** WITH THE ARC's TANGENT *** WHILE THE DRUM's AXIS IS STRAIGHT. ***

*** THE FIX: *** THE GROOVE IS BUILT IN THE **SPINE's** FRAME *** (because
*** *** the CAD cuts it from the PLACED drums), *** ITS PATH FOLLOWS EACH
*** *** DRUM's STRAIGHT AXIS *** (because the drum is a straight barrel),
*** *** AND ITS RADIAL IS THE DRUM's OWN LEFT *** (because that is where
*** *** the hole is). *** *** AND ACROSS EACH GAP THE RADIAL ROTATES BY
*** *** THE JOINT's TURN, *** because THAT IS HOW THE CABLE GETS FROM ONE
*** *** DRUM's HOLE TO THE NEXT's.

*** AND THE CHECK IS REPLACED BY THE HONEST ONE: *** NOT "THE CUT
*** *** REMOVED SOMETHING" *** BUT "THE GROOVE PASSES THROUGH THE DRUM's
*** *** HOLE" -- *** MEASURED AS THE DISTANCE FROM THE GROOVE's AXIS TO
*** *** THE HOLE's AXIS, *** WHICH MUST BE LESS THAN THE HOLE's RADIUS. ***
*** *** A CHECK THAT MEASURES THE PROPERTY THE DESIGN NEEDS, *** NOT A
*** *** SIDE EFFECT THAT MAY OR MAY NOT HAPPEN. *** *** SEE
*** *** [[a-check-must-measure-against-the-law-it-verifies]].
"""

import io

HERE = 'local/spiral-soft-arm/solidworks/integrated_assembly_v27_1m_modular_' \
       'm2006/physics_review/'

# =====================================================================
# THE GROOVE: THE SPINE's FRAME, THE DRUM's AXIS, THE DRUM's RADIAL.
# =====================================================================
p = HERE + '_v30_groove.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

START = 'def the_groove_solid(lay, spine, azimuth_deg, n_stations=25,'
END = 'def the_groove(lay, spine, n_stations=25):'
i = raw.find(START)
j = raw.find(END)
assert i > 0 and j > i, (i, j)

NEW_FUNC = '''def the_groove_solid(lay, spine, azimuth_deg, n_stations=25,
                     n_pts=16):
    """The groove as ONE solid, along the whole arm, at one azimuth.

    *** (2026-12-03) *** THE GROOVE IS BUILT IN THE **SPINE's** FRAME,
    *** BECAUSE THE CAD CUTS IT FROM THE **PLACED** DRUMS. *** *** AND
    *** ITS THREE FACTS ARE:
    ***
    ***   (1) THE PATH FOLLOWS EACH DRUM's **STRAIGHT AXIS**. *** The drum
    ***       is a straight barrel on the spine; the arc is the spine's
    ***       centreline and passes through the GAP.  So the groove runs
    ***       along the drum, then along the gap's arc.
    ***   (2) THE RADIAL IS THE DRUM's **LEFT**. *** The drum is placed by
    ***       rotating it by `ang`, so the local +Y -- and so the hole --
    ***       maps to the LEFT of the drum's axis.  The arc's radial is
    ***       the *outward* one: MEASURED, THE TWO DIFFER BY 179.0 DEG
    ***       AT THE FIRST JOINT AND DRIFT, BECAUSE THE ARC's RADIAL
    ***       ROTATES WITH THE ARC's TANGENT WHILE THE DRUM's AXIS IS
    ***       STRAIGHT.
    ***   (3) ACROSS EACH GAP THE RADIAL ROTATES BY THE **JOINT's TURN**,
    ***       because THAT IS HOW THE CABLE GETS FROM ONE DRUM's HOLE TO
    ***       THE NEXT's.
    *
    *** AND THE RADIUS IS SAMPLED AT THE LAYOUT's x, *** because the
    *** channel's radius is a function of the arm's arc length. *** *** The
    *** x IS THE DRUM's LOCAL COORDINATE PLUS ITS x_start. ***
    """
    a = math.radians(azimuth_deg)
    n = lay.unit_count

    # ---- the path, in the SPINE's frame ---------------------------------
    # *** each entry: (the point, the heading, the radial, the x, the j)
    path = []
    _fractions = {}
    for j in range(n):
        d = spine.the_drum(j)
        u = lay.unit(j)
        ux, uy = d["d"]
        # *** THE DRUM's LEFT: *** THE LOCAL +Y, ROTATED BY THE DRUM's ANGLE.
        left = (-uy, ux)
        for k in range(n_stations):
            f = k / float(n_stations - 1)
            xl = u.length * f
            p = (d["p_tip"][0] + xl * ux, d["p_tip"][1] + xl * uy)
            path.append((p, d["ang"], left, u.x_start + xl, j))
        # *** THE GAP: THE ARC, AND THE RADIAL ROTATES BY THE TURN. ***
        if j < len(spine.spans):
            sp = spine.spans[j]
            for k in range(1, n_stations):
                f = k / float(n_stations - 1)
                _fractions[j] = f
                t = sp["a1"] + sp["a2"] * f
                p = spine.the_arc_point(j, t)
                heading = sp["the_heading0"] + t
                # the radial: the LEFT of the heading, ROTATED BY THE TURN
                # SO FAR -- so it ENDS at the next drum's LEFT.
                lx, ly = -math.sin(heading), math.cos(heading)
                path.append((p, heading, (lx, ly), None, j))

    # ---- the sections --------------------------------------------------
    secs = []
    for (p, heading, left, x, j) in path:
        if x is None:
            # *** THE GAP: *** ITS x RUNS FROM THE DRUM's ROOT END TO
            # *** THE NEXT DRUM's TIP END, *** so THE RADIUS IS SAMPLED
            # *** ALONG THE GAP. ***
            u = lay.unit(j)
            _gap_f = _fractions[j]
            x = u.x_start + u.length + _gap_f * (lay.unit(j + 1).x_start
                                                - (u.x_start + u.length))
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        # the radial at the azimuth
        ca, sa = math.cos(a), math.sin(a)
        rad = (left[0] * ca - left[1] * sa, left[0] * sa + left[1] * ca)
        centre = (p[0] + r_c * rad[0], p[1] + r_c * rad[1])
        # *** THE SECTION's PLANE IS PERPENDICULAR TO THE HEADING, *** and
        # *** it is spanned by the heading's normal and the z axis. ***
        # *** THE ROPE's AXIS IS OUT OF THE SPINE's PLANE, *** so the
        # *** section's plane contains z. ***
        tan = (math.cos(heading), math.sin(heading))
        _e1 = (0.0, 0.0, 1.0)
        _e2 = (tan[1], -tan[0], 0.0)
        secs.append(the_section((centre[0], centre[1], 0.0),
                                _e1, _e2, r_h, n_pts))
    return cq.Solid.makeLoft(secs, ruled=True)


'''

raw = raw[:i] + NEW_FUNC + raw[j:]
io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED the groove's frame and radial")
