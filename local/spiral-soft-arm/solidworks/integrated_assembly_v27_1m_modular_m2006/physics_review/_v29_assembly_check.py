"""IS THE V29's ARM ASSEMBLABLE AS IT STANDS?

The core is ONE continuous tapered rod, and the five print segments
are bored around it. This checks whether the segments can actually be
put onto that rod.
"""
import math

import v29_arm
import v29_core
import v29_print_segments as ps


def main():
    lay = v29_arm.solve_with_core(verbose=False)
    rows, scale, tt = v29_core.the_report(lay)
    segs, _, _ = ps.the_segments(lay)

    print("THE CORE IS ONE CONTINUOUS TAPERED ROD")
    print("  r %.4f mm at the tip -> %.4f mm at the root"
          % (lay.core_radius_at(0.0), lay.core_radius_at(lay.length_mm)))
    print()
    print("segment  units     x0      x1    the core r  x0     x1")
    for s in segs:
        print("  %d      %2d-%2d  %7.2f %7.2f    %8.4f  %8.4f"
              % (s.index, s.unit_first, s.unit_last, s.x_start, s.x_end,
                 lay.core_radius_at(s.x_start), lay.core_radius_at(s.x_end)))
    print()
    r_root = lay.core_radius_at(lay.length_mm)
    r_tip_bore = rows[0]["the_bore_r_mm"]
    print("THE ASSEMBLY QUESTION")
    print("  FROM THE TIP END: segment 0 (the smallest bore) goes on")
    print("    first, but then segment 1 has a bigger bore and cannot")
    print("    pass over segment 0.")
    print("  FROM THE ROOT END: segment 4 (the biggest bore) goes on")
    print("    first, but the rod's root end is %.4f mm in radius and" % r_root)
    print("    segment 0's bore is only %.4f mm, so the rod cannot pass" % r_tip_bore)
    print("    through segment 0.")
    print()
    print("  *** SO THE ARM AS BUILT CANNOT BE ASSEMBLED. ***")
    print()
    print("  THE CONSEQUENCE FOR THE BALL SEAT")
    print("  The core has to be MERGED into the segments (option 1), so")
    print("  each seam has TWO separate core stubs meeting in the gap.")
    print("  The seam therefore has to carry:")
    print("    * the MOMENT  -- by a ball seat (or anything else), and")
    print("    * the AXIAL TENSION -- the core's two stubs are pulled")
    print("      apart by the cables' tension, and a ball seat does NOT")
    print("      resist axial pull-out.")
    print()
    print("  And here is the finding that makes the ball seat's job")
    print("  clear: at a seam the flexure is NOT the core over the gap.")
    print("  It is the core over the UNIT, because the drums on both")
    print("  sides of the seam are in the SAME segment... no wait.")
    print("  The seam is BETWEEN segments, so the two drums at the seam")
    print("  are in DIFFERENT segments and the core alone spans the gap.")


if __name__ == "__main__":
    main()
