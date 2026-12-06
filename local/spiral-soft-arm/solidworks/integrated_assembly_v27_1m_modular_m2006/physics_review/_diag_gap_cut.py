"""CAN THE GAP's CHANNEL ACTUALLY BE CUT?

*** (2026-12-01) *** The channel's radius from the core's centreline
*** is `r_c` -- the moment arm -- so the rope's path clears the rod by
*** `r_c - r_core - r_h`. *** That is POSITIVE at every drum (0.89 mm
*** at the tip), so the ROD is not in the way. ***

*** BUT THE DRUMS ARE. *** The channel's path crosses the joint, and
*** the joint is BETWEEN two drums -- but the drums are BARRELS on a
*** curve, so the channel's path passes NEAR the neighbouring drum's
*** outer wall. *** If the void overlaps the neighbour's material, the
*** cut would gouge the drum -- and the joint's clearance law was
*** sized to keep the drums apart, not to keep the channel clear. ***
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v30_layout as vl
import v30_const as vc
import v29_arm
import v30_spine
import _v30_gap_channel as gc
import v30_cad as cad


def the_run(n_units=None, dtheta=None, tip=None, length=None):
    lay = vl.the_layout(n_units=n_units, dtheta_deg=dtheta,
                         tip_dia_mm=tip, length_mm=length)
    spine = v30_spine.Spine(lay)
    n = lay.unit_count

    # the drums, placed on the spine
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, M)
    drums = []
    for j in range(n):
        u = lay.unit(j)
        if j >= n - 1:
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = cad.vd.the_unit_geometry(lengths[j], gaps[j],
                                                   bonds[j])
        rc = radii[j]
        r_bore = rc + sag + cad.vd.CLEAR
        r_face = r_bore + cad.vd.the_wall(u.r_out_max)
        drums.append(cad.build_v30_drum_at(lay, j, r_face, r_bore, spine))

    print("  the unit count %d" % n)
    print("  %-4s %10s %10s %10s %10s" %
          ("j", "the void", "drum j", "drum j+1", "the neighbours"))
    print()
    worst_overlap = 0.0
    worst_j = -1
    failures = 0
    for j in range(n - 1):
        for az in cad.CABLE_AZIMUTHS:
            try:
                void = gc.the_gap_channel_solid(lay, spine, j, az)
            except Exception as exc:
                print("     *** the void failed at the joint %d: %s"
                      % (j, exc))
                failures += 1
                continue
            v = void.Volume()
            for k in (j, j + 1):
                try:
                    inter = drums[k].intersect(void)
                    ov = inter.Volume() if inter is not None else 0.0
                except Exception:
                    ov = float("nan")
                if ov == ov and ov > worst_overlap:
                    worst_overlap, worst_j = ov, j
                if j % max(1, n // 8) == 0 and az == cad.CABLE_AZIMUTHS[0]:
                    print("  %-4d %10.1f %10.1f %10.1f %10.1f"
                          % (j, v, inter.Volume() if inter is not None else -1,
                             0.0, ov))
    print()
    print("  the worst overlap of a gap's channel with a drum: %.4f mm3 "
          "(at the joint %d)" % (worst_overlap, worst_j))
    print("  the void's own volume: %.1f mm3"
          % gc.the_gap_channel_solid(lay, spine, 0,
                                     cad.CABLE_AZIMUTHS[0]).Volume())
    return worst_overlap


if __name__ == "__main__":
    print("=" * 78)
    print("CAN THE GAP's CHANNEL BE CUT? (the V30's CURRENT design point)")
    print("=" * 78)
    print()
    the_run()
