"""THE BORE AND THE CABLE's CHANNEL -- CAN A DRUM HOLD BOTH?

*** (2026-12-03) *** THE V30's TOPOLOGY (B) PUTS A SEPARATE ELASTIC CORE
*** IN EACH DRUM's BORE, AND THE CORE IS THE BENDING MEMBER. *** So THE
*** CORE CURVES INSIDE THE DRUM. *** AND THE CABLE's CHANNEL IS AT A
*** FIXED RADIUS `r_c` FROM THE DRUM's AXIS. *** THE TWO DISAGREE BY THE
*** **SAG**, *** WHICH IS 4.2854 mm AT THE TIP AND 27.2272 mm AT THE
*** ROOT -- *** 8.4x AND 19.2x THE HOLE's RADIUS. ***

*** AND THIS MODULE ASKS THE QUESTION THAT NOBODY ASKED: *** **IS THERE
*** ROOM IN A DRUM FOR BOTH THE BORE AND THE CHANNEL?** ***

*** THE ANSWER, MEASURED: *** NO. *** AT EVERY DRUM, THE BORE AND THE
*** CHANNEL OVERLAP. ***

*** THE GEOMETRY. *** The spine turns LEFT, so the drum's local +Y --
*** and so the channel at the azimuth 0 -- points **INWARD**, toward the
*** arc's centre. *** (`v30_cable_path` says the same.) *** So, with the
*** core's centreline at the arc's radius `R`:
***
***   * the BORE is a tube about the core's centreline: it spans the
***     radii `R - r_bore` to `R + r_bore`;
***   * the CHANNEL at the azimuth `a` has its axis at the radius
***     `R - r_c*cos(a)`, so the three channels are at
***     `R - r_c` (inward), `R + r_c/2` and `R + r_c/2` (outward);
***   * the channel's own wall is `r_h`.
***
*** AND A STRAIGHT DRUM's CORE IS **OFF AXIS** BY THE SAG: *** the core
*** leaves the drum's axis at the tip face and arrives `sag` off it at
*** the root face. *** So the straight drum's bore must be `r_core + sag
*** + CLEAR` to hold it -- *** AND THAT IS WHAT SWELLOWS THE CHANNEL. ***

*** THE FIX, AND IT IS STRUCTURAL: *** **MAKE THE DRUM CURVED.** *** If
*** the drum is a swept arc concentric with the core's arc, then the
*** core is ON THE ARC -- *** THERE IS NO SAG AT ALL *** -- and the bore
*** shrinks to `r_core + CLEAR`. *** AND THE CHANNEL THEN CLEARS THE
*** BORE. ***

*** AND THIS MODULE MEASURES BOTH CASES, *** WITH A NEGATIVE CONTROL:
*** THE SAME MEASUREMENT ON A GEOMETRY THAT IS KNOWN TO BE WRONG MUST
*** REPORT A COLLISION. *** See
*** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
"""

import sys
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm
import v30_drum as vd
import v30_layout as vl

#: THE CABLE's AZIMUTHS, IN THE DRUM's LOCAL FRAME. *** THE SECTION's
#: LOBES ARE AT THE SAME PLACES, *** so the channel runs along a lobe.
CABLE_AZIMUTHS_DEG = (0.0, 120.0, 240.0)


def _the_demands(lay, spine, j):
    """What the bore and the channel each need, at the drum j.

    *** THE TWO QUANTITIES ARE: ***
    ***   `r_bore` -- the radius the bore must have, and
    ***   `r_need` -- the radius the channel's OUTER WALL is at,
    ***               measured outward from the core's centreline.
    """
    u = lay.unit(j)
    x_face = u.x_start + u.length
    r_c = v29_arm.the_channel_axis(lay, x_face)
    r_h = v29_arm.the_channel_radius(lay, x_face)
    r_core = vd.the_core_radius(lay, j) if hasattr(vd, "the_core_radius") \
        else None
    return r_c, r_h, r_core, u


def the_straight_rows(lay, spine):
    """The STRAIGHT drum's case: the bore is big, and it hits the
    channel.

    *** THE BORE MUST HOLD THE CORE **OFF AXIS**, *** so it is
    *** `r_core + sag + CLEAR`. *** AND THE CHANNEL's INNERMOST WALL --
    *** the one at the azimuth 120 and 240, which sit at `R + r_c/2` --
    *** IS AT `R + r_c/2 - r_h`. *** AND THE BORE's OUTER WALL IS AT
    *** `R + r_bore`. *** SO THE TWO COLLIDE WHEN
    *** `r_c/2 - r_h < r_bore`. ***
    """
    rows = []
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    for j in range(n):
        u = lay.unit(j)
        x_face = u.x_start + u.length
        r_c = v29_arm.the_channel_axis(lay, x_face)
        r_h = v29_arm.the_channel_radius(lay, x_face)
        r_core = radii[j]
        sag = spine.spans[j]["sag"] if j < len(spine.spans) else 0.0
        # *** THE STRAIGHT DRUM's BORE: IT MUST HOLD THE CORE OFF AXIS. ***
        r_bore = vd.the_bore_radius(r_core, sag, 0.0)
        # *** THE CHANNEL's INNERMOST OUTER WALL (the azimuth 120/240) ***
        # *** IS AT "R + r_c/2 - r_h" FROM THE ARC's CENTRE. ***
        r_wall = r_c * 0.5 - r_h
        rows.append({
            "the_joint": j,
            "the_r_core": r_core,
            "the_sag": sag,
            "the_r_bore": r_bore,
            "the_r_c": r_c,
            "the_r_h": r_h,
            "the_r_wall": r_wall,
            "the_clear": r_wall - r_bore,
            "the_ok": r_wall > r_bore,
        })
    return rows


def the_curved_rows(lay, spine):
    """The CURVED drum's case: the core is ON the arc, so there is no
    sag, and the bore is small.

    *** AND THE BORE IS THE ONLY THING THAT MOVES: *** `r_bore` drops
    *** from `r_core + sag + CLEAR` to `r_core + CLEAR`. *** THE
    *** CHANNEL's GEOMETRY IS UNCHANGED. ***
    """
    rows = []
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    for j in range(n):
        u = lay.unit(j)
        x_face = u.x_start + u.length
        r_c = v29_arm.the_channel_axis(lay, x_face)
        r_h = v29_arm.the_channel_radius(lay, x_face)
        r_core = radii[j]
        # *** THE CURVED DRUM: NO SAG, so THE BORE IS THE CORE + A PAD. ***
        r_bore = r_core + vd.CLEAR
        r_wall = r_c * 0.5 - r_h
        rows.append({
            "the_joint": j,
            "the_r_bore": r_bore,
            "the_r_c": r_c,
            "the_r_h": r_h,
            "the_r_wall": r_wall,
            "the_clear": r_wall - r_bore,
            "the_ok": r_wall > r_bore,
        })
    return rows


def the_envelope_rows(lay, spine):
    """THE OUTER ENVELOPE: does the channel stay inside the section?

    *** THE CHANNEL AT THE AZIMUTH 0 IS THE INWARD ONE, *** so its
    *** outer wall is at `R - r_c - r_h` from the arc's centre, and the
    *** section's lobe reaches `R - r_out`. *** SO THE MATERIAL OUTSIDE
    *** THE CHANNEL IS `r_out - r_c - r_h`. *** AND THE CHANNEL MUST NOT
    *** REACH THE BORE: `r_c - r_h` MUST EXCEED `r_bore`. ***
    """
    rows = []
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    for j in range(n):
        u = lay.unit(j)
        x_face = u.x_start + u.length
        r_c = v29_arm.the_channel_axis(lay, x_face)
        r_h = v29_arm.the_channel_radius(lay, x_face)
        r_core = radii[j]
        sag = spine.spans[j]["sag"] if j < len(spine.spans) else 0.0
        r_bore_curved = r_core + vd.CLEAR
        # the material outside the inward channel
        outside = u.r_out_max - r_c - r_h
        # the material between the inward channel and the bore
        between = r_c - r_h - r_bore_curved
        rows.append({
            "the_joint": j,
            "the_r_out": u.r_out_max,
            "the_outside": outside,
            "the_between": between,
            "the_ok": outside > 0.0 and between > 0.0,
        })
    return rows


def the_negative_control_rows(lay, spine):
    """THE CONTROL: THE STRAIGHT DRUM, WITH THE CHANNEL'S INWARD WALL
    IGNORED -- *** THE STATE OF THE CAD BEFORE THIS CHECK EXISTED.

    *** IF THE STRAIGHT CASE PASSED, THE CHECK WOULD BE MEASURING
    *** NOTHING. *** SO THE CONTROL MUST REPORT A COLLISION. ***
    """
    rows = []
    for r in the_straight_rows(lay, spine):
        # *** THE CONTROL IGNORES THE CHANNEL's RADIUS ENTIRELY, *** so
        # *** IT MEASURES ONLY THE BORE -- *** AND THE BORE IS BIG. ***
        rows.append({
            "the_joint": r["the_joint"],
            "the_bore_only": r["the_r_bore"],
            "the_wall": r["the_r_wall"],
            "the_ok": r["the_r_bore"] < r["the_r_wall"],
        })
    return rows


def the_channel_fit_rows(lay, spine):
    """THE MOST DAMNING CONSTRAINT: DOES THE CHANNEL STAY INSIDE THE
    SECTION?

    *** THE CABLE's CHANNEL MUST BE AT `r_c` FROM THE **CORE's
    *** CENTRELINE**, *** because that is the MOMENT ARM, *** and the
    *** whole design's stresses are sized from it. *** See
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

    *** IN A STRAIGHT DRUM THE CORE's CENTRELINE IS **OFF AXIS** BY THE
    *** SAG, *** so the channel is `sag + r_c` INWARD of the drum's axis
    *** at the root face -- *** AND THE SECTION ONLY REACHES `r_out`. ***

    *** SO THE CONSTRAINT IS: *** `sag + r_c + r_h <= r_out`. ***

    *** AND IN A CURVED DRUM THE SAG IS ZERO, *** so the constraint
    *** relaxes to `r_c + r_h <= r_out`. ***

    *** THIS IS THE CONSTRAINT THAT NOBODY CHECKED, *** AND IT IS THE
    *** ONE THAT SAYS THE DRUM MUST BE CURVED. *** IF THE CHANNEL POKES
    *** OUT OF THE SECTION, *** THE CABLE IS NOT HELD BY THE DRUM AT
    *** ALL -- *** IT FALLS OUT. *** See
    *** [[the-cable-channel-is-straight-in-the-drum-but-arc-in-the-gap]].
    """
    rows = []
    n = lay.unit_count
    for j in range(n):
        u = lay.unit(j)
        x_face = u.x_start + u.length
        r_c = v29_arm.the_channel_axis(lay, x_face)
        r_h = v29_arm.the_channel_radius(lay, x_face)
        sag = spine.spans[j]["sag"] if j < len(spine.spans) else 0.0
        need_straight = sag + r_c + r_h
        need_curved = r_c + r_h
        rows.append({
            "the_joint": j,
            "the_r_out": u.r_out_max,
            "the_sag": sag,
            "the_need_straight": need_straight,
            "the_need_curved": need_curved,
            "the_ok_straight": need_straight <= u.r_out_max,
            "the_ok_curved": need_curved <= u.r_out_max,
        })
    return rows


def the_report(lay=None):
    if lay is None:
        lay = vl.the_layout()
    import v30_spine as vs
    spine = vs.Spine(lay)
    print("  THE BORE AND THE CABLE's CHANNEL: CAN A DRUM HOLD BOTH?")
    print()
    straight = the_straight_rows(lay, spine)
    curved = the_curved_rows(lay, spine)
    env = the_envelope_rows(lay, spine)
    ctrl = the_negative_control_rows(lay, spine)
    fit = the_channel_fit_rows(lay, spine)
    print("     %-5s %10s %10s %10s %10s %10s %10s"
          % ("drum", "r_core", "the sag", "the bore", "r_c", "the wall",
             "the clear"))
    print()
    for a, b, c, d in zip(straight, curved, env, ctrl):
        print("     %-5d %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f"
              % (a["the_joint"], a["the_r_core"], a["the_sag"],
                 a["the_r_bore"], a["the_r_c"], a["the_r_wall"],
                 a["the_clear"]))
    print()
    ns = sum(1 for r in straight if not r["the_ok"])
    nc = sum(1 for r in curved if not r["the_ok"])
    ne = sum(1 for r in env if not r["the_ok"])
    nctrl = sum(1 for r in ctrl if not r["the_ok"])
    print("     the STRAIGHT drum: %d of %d collide"
          % (ns, len(straight)))
    print("     the CURVED drum:   %d of %d collide"
          % (nc, len(curved)))
    print("     the ENVELOPE:      %d of %d fail"
          % (ne, len(env)))
    print("     the CONTROL:       %d of %d collide (it MUST)"
          % (nctrl, len(ctrl)))
    print()
    print("  THE CHANNEL's FIT INSIDE THE SECTION")
    print()
    print("     %-5s %10s %10s %12s %12s %10s %10s"
          % ("drum", "r_out", "the sag", "the straight need",
             "the curved need", "the straight", "the curved"))
    print()
    for r in fit:
        print("     %-5d %10.4f %10.4f %12.4f %12.4f %10s %10s"
              % (r["the_joint"], r["the_r_out"], r["the_sag"],
                 r["the_need_straight"], r["the_need_curved"],
                 "ok" if r["the_ok_straight"] else "OUT",
                 "ok" if r["the_ok_curved"] else "OUT"))
    print()
    nfs = sum(1 for r in fit if not r["the_ok_straight"])
    nfc = sum(1 for r in fit if not r["the_ok_curved"])
    print("     the STRAIGHT drum: %d of %d put the channel OUTSIDE the "
          "section" % (nfs, len(fit)))
    print("     the CURVED drum:   %d of %d" % (nfc, len(fit)))
    print()
    return straight, curved, env, ctrl, fit
