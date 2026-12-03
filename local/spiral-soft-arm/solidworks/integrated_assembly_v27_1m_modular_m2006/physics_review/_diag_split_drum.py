"""WHICH DRUM SPLITS, AND WHY?

*** (2026-12-01) *** At the new design point (52 units / 2600 mm /
*** the tip Ø8.8), `v30_cad`'s self-check reports ***"1 drums are
*** split, up to 2 pieces"*** -- ONE drum of the 52 comes apart into
*** two pieces, where the printed part must be ONE. ***

*** *** AND THE CHECK ALREADY EXISTS: *** the "every drum is one solid"
*** check is the one that caught 33 of the 42 drums splitting in the
*** V30 -- so this is the same failure returning in a much smaller
*** form, and it has to be found and explained, not tolerated. *** See
*** [[v30-the-drum-was-split-into-three-by-its-own-bore]].

*** THIS MODULE FINDS THE DRUM AND THE CAUSE: *** it rebuilds each
*** drum and reports the piece count, the drum's radii, and whether
*** the cavity's wall is the culprit (the cavity can cut a lobe off)
*** or the bore is (the bore can split the concave section).
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_cad as vcad
from v30_spine import Spine


def the_run():
    lay = vl.the_layout()
    spine = Spine(lay)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    print("THE DRUMS, AND THEIR PIECE COUNTS")
    print("=" * 92)
    print()
    print("  %3s %10s %10s %10s %10s %8s %8s" %
          ("j", "r_core", "the sag", "r_bore", "r_face", "the wall",
           "the pieces"))
    print()
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j >= lay.unit_count - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        rc = radii[j]
        r_bore = rc + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        try:
            s = vcad.build_v30_drum_at(lay, j, r_face, r_bore, spine)
            n = len(s.Solids())
            flag = "  *** SPLIT" if n != 1 else ""
        except Exception as e:
            n = -1
            flag = "  *** FAILED: %s" % str(e)[:40]
        print("  %3d %10.4f %10.4f %10.4f %10.4f %8.4f %8d%s"
              % (j, rc, sag, r_bore, r_face, vd.the_wall(u.r_out_max), n,
                 flag), flush=True)
    print()


if __name__ == "__main__":
    the_run()
