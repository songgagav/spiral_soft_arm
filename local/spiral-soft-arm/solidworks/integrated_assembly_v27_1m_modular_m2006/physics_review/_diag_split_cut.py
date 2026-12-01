"""WHICH CUT SPLITS THE DRUM 50? -- THE FAITHFUL REPLAY.

*** (2026-12-01) *** The first replay of the drum's build said all
*** three drums were one piece, and the CAD's check said the drum 50
*** was two. *** The two disagreed because the replay did NOT use the
*** drum's own face law: *** it used `u.outer_radius(xl)` where
*** `build_the_drum` uses `vd.the_face_radius(prof, fl, r_bore)` --
*** and the face law is the cap that keeps the end faces from being
*** inflated past the layout's. *** So the replay was measuring a drum
*** that does not exist. ***

*** *** AND THE LESSON IS THE REPO's OWN: *** *a check must measure
*** against the law it verifies*. *** This replay measured against a
*** hand-copied profile instead of the function, and it read "1 piece"
*** for a drum that reads "2 pieces" -- a false PASS produced by a
*** third copy of a formula. *** See
*** [[a-check-must-measure-against-the-law-it-verifies]].

*** THIS REPLAY CALLS THE REAL FUNCTIONS, *** and counts the pieces
*** and their volumes after every step.
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_cad as vcad
import _v29_cad as cad
from v30_spine import Spine


def the_pieces(s):
    ss = s.Solids()
    return len(ss), [round(x.Volume(), 4) for x in ss]


def the_run():
    lay = vl.the_layout()
    spine = Spine(lay)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    for J in (49, 50, 51):
        u = lay.unit(J)
        if J >= lay.unit_count - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(lengths[J], gaps[J], bonds[J])
        rc = radii[J]
        r_bore = rc + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)

        print("=" * 88)
        print("THE DRUM %d: the length %8.4f mm, r_core %8.4f, the sag "
              "%8.4f, r_bore %8.4f, r_face %8.4f, r_out_max %8.4f"
              % (J, u.length, rc, sag, r_bore, r_face, u.r_out_max))
        print("   the gap %8.4f mm" % (gaps[J] if J < lay.unit_count else 0.0))
        print()

        ramp = max(1e-6, 0.30 * u.length)
        wires = []
        for xl in u.stations():
            prof = u.outer_radius(xl)
            fl = 0.0
            if xl < ramp:
                f = 1.0 - xl / ramp
                fl = r_face * (0.5 - 0.5 * math.cos(math.pi * f))
            if u.length - xl < ramp:
                f = 1.0 - (u.length - xl) / ramp
                fl = max(fl, r_face * (0.5 - 0.5 * math.cos(math.pi * f)))
            r_out = vd.the_face_radius(prof, fl, r_bore)
            wires.append(cad._wire(vd.the_hub_section(r_out,
                                                      min(r_face, r_out)), xl))
        solid = cq.Solid.makeLoft(wires, ruled=True)
        n, v = the_pieces(solid)
        print("   0. the loft:                      %d piece(s)  %s" % (n, v))

        bore = [cad._wire(cad.core_points(r_bore), xl) for xl in u.stations()]
        solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))
        n, v = the_pieces(solid)
        print("   1. after the bore:                %d piece(s)  %s" % (n, v))

        solid = vcad._cut_the_channel(solid, lay, J)
        n, v = the_pieces(solid)
        print("   2. after the channel:             %d piece(s)  %s" % (n, v))

        solid = vcad._cut_the_cavity(solid, lay, J, r_bore, r_face)
        n, v = the_pieces(solid)
        print("   3. after the cavity:              %d piece(s)  %s" % (n, v))

        # the placement is a ROTATION and a TRANSLATION -- neither can
        # split a solid, but the check must prove it
        d = spine.the_drum(J)
        ang = math.degrees(d["ang"])
        s2 = solid.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
        s2 = s2.translate(cq.Vector(d["p_tip"][0], d["p_tip"][1], 0.0))
        n, v = the_pieces(s2)
        print("   4. after the placement:           %d piece(s)  %s" % (n, v))
        print()

    # *** AND THE CACHED PATH MUST BE THE SAME: *** `build_the_drum` is
    # *** called with `use_cache=True` by the CAD, so the cache is the
    # *** path that is actually shipped. *** If the cache holds a solid
    # *** from the OLD law, the split may be IN THE CACHE and not in
    # *** the build. *** See [[the-drums-are-cached-on-a-geometry-signature]].
    print("=" * 88)
    print("THE CACHED PATH, FOR THE DRUM 50")
    print()
    sc = vcad.build_the_drum(lay, 50, 40.4525, 38.9525, use_cache=True)
    n, v = the_pieces(sc)
    print("   the cached drum 50: %d piece(s)  %s" % (n, v))
    print("   the cache's file: %s" % cad.the_cache_path()
          if hasattr(cad, "the_cache_path") else "")
    print()


if __name__ == "__main__":
    the_run()
