"""DOES THE GAP's CHANNEL GOUGE THE DRUM's WALL?

*** (2026-12-01) *** The gap's channel OVERLAPS drum j by up to
*** 3.98 mm^3. *** That overlap is EXPECTED -- the gap's channel is the
*** CONTINUATION of the drum's own channel, so the two overlap where
*** they meet. *** The question is whether the overlap is only the
*** drum's channel (harmless: the material is already gone) or whether
*** the gap's channel eats into the drum's WALL (a defect). ***

*** THE DECISIVE TEST: *** take the drum, and CUT THE GAP's VOID from
*** it twice:
***
***     plain      = V(drum)              - V(drum & void)
***     channelled = V(drum - its own channel) - V((drum - its own
***                   channel) & void)
***
*** *** IF THEY ARE EQUAL, THE GAP's CHANNEL REMOVES NOTHING NEW: *** the
*** overlap was the drum's own channel all along, and the cut is
*** harmless. *** IF THE CHANNELLED ONE IS SMALLER, THE GAP's CHANNEL
*** EATS THE WALL. ***
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v30_layout as vl
import v29_arm
import v30_spine
import _v30_gap_channel as gc
import v30_cad as cad
import v30_drum as vd


def the_placed_probe(lay, spine, j, azimuth):
    """The channel's probe, carried to the spine -- the same frame the
    drum is in."""
    d = spine.the_drum(j)
    ang = math.degrees(d["ang"])
    probe = cad._the_channel_probe(lay, j, azimuth)
    if probe is None:
        return None
    probe = probe.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
    probe = probe.translate(cq.Vector(d["p_tip"][0], d["p_tip"][1], 0.0))
    return probe


def the_run():
    lay = vl.the_layout()
    spine = v30_spine.Spine(lay)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    M = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, M)

    drums = []
    for j in range(n):
        u = lay.unit(j)
        if j >= n - 1:
            sag = 0.0
        else:
            _R, _a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        rc = radii[j]
        r_bore = rc + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        drums.append(cad.build_v30_drum_at(lay, j, r_face, r_bore, spine))

    print("  %-4s %-3s %12s %12s %12s" %
          ("j", "az", "plain", "channelled", "the gouge"))
    print()
    worst_gouge = 0.0
    worst_j = -1
    for j in range(n - 1):
        for ai, az in enumerate(cad.CABLE_AZIMUTHS):
            void = gc.the_gap_channel_solid(lay, spine, j, az)
            plain = 0.0
            chann = 0.0
            for k in (j, j + 1):
                d = drums[k]
                v0 = d.Volume()
                try:
                    inter = d.intersect(void)
                    vi = inter.Volume() if inter is not None else 0.0
                except Exception:
                    vi = 0.0
                plain += v0 - vi
                # the drum WITH its channel: cut the channel's probe out
                d2 = d
                for az2 in cad.CABLE_AZIMUTHS:
                    pr = the_placed_probe(lay, spine, k, az2)
                    if pr is None:
                        continue
                    try:
                        d2 = d2.cut(pr)
                    except Exception:
                        pass
                v1 = d2.Volume()
                try:
                    inter2 = d2.intersect(void)
                    vi2 = inter2.Volume() if inter2 is not None else 0.0
                except Exception:
                    vi2 = 0.0
                chann += v1 - vi2
            gouge = chann - plain
            if gouge > worst_gouge:
                worst_gouge, worst_j = gouge, j
            if j % max(1, (n - 1) // 8) == 0 and ai == 0:
                print("  %-4d %-3d %12.4f %12.4f %12.4f"
                      % (j, ai, plain, chann, gouge))
    print()
    print("  the worst gouge into the wall: %.4f mm3 (at the joint %d)"
          % (worst_gouge, worst_j))
    return worst_gouge


if __name__ == "__main__":
    print("=" * 78)
    print("DOES THE GAP's CHANNEL GOUGE THE DRUM's WALL?")
    print("=" * 78)
    print()
    the_run()
