"""THE CABLE's PATH CONTINUITY -- THE CHECK THAT MEASURES WHAT THE
DESIGN NEEDS, NOT A SIDE EFFECT.

*** (2026-12-03) *** THE CAD's CHECK WAS: *** "THE GROOVE's CUT REMOVED
*** *** SOMETHING FROM EVERY DRUM." *** *** THAT CHECK CANNOT FAIL ON A
*** *** CORRECT GEOMETRY, *** BECAUSE THE PER-DRUM CHANNEL HAS ALREADY
*** *** CUT THE HOLE -- *** SO A GROOVE THAT PASSES THROUGH THE HOLE
*** *** CORRECTLY REMOVES NOTHING. *** *** AND IT FAILED ON A CORRECT
*** *** GEOMETRY: *** THE GROOVE's CENTRE IS EXACTLY ON EVERY DRUM's HOLE
*** *** (0.000000 mm AT EVERY AZIMUTH AND EVERY STATION), *** AND THE
*** *** CHECK SAID "THE CUT DID NOTHING ON THE DRUM 8". ***

*** *** SEE [[a-check-must-measure-against-the-law-it-verifies]] AND
*** *** [[a-check-that-is-not-counted-is-not-a-check]]. ***

*** THIS MODULE MEASURES THE PROPERTY THE DESIGN NEEDS: *** IS THERE A
*** CONTINUOUS PATH FOR THE ROPE, FROM THE ROOT's DRUM TO THE TIP's? ***

*** THE PATH IS THE CABLE's AXIS, AND IT HAS TWO PIECES: ***
***   (1) INSIDE A DRUM: *** the hole's axis, in the drum's own frame. ***
***   (2) ACROSS A GAP: *** the core's arc, offset inward by `r_c*cos(a)`
***       -- which is what `_v30_gap_channel.the_gap_axis` builds and what
***       `v30_cable_path` measures. ***

*** AND THE CHECK IS: *** AT EACH JOINT, HOW FAR APART ARE THE TWO
*** PIECES's ENDS? *** *** THE ANSWER MUST BE LESS THAN THE HOLE's
*** RADIUS, *** OR THE ROPE LEAVES THE CHANNEL. ***

*** *** AND THE NEGATIVE CONTROL: *** THE SAME MEASUREMENT, WITH THE GAP's
*** *** ARC REPLACED BY THE STRAIGHT LINE THAT THE OLD CAD'S PATH IMPLIED,
*** *** MUST REPORT A LARGE DISCONTINUITY. *** *** SEE
*** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
"""

import sys
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm
import _v30_gap_channel as gc


def the_drum_hole_exit(lay, spine, j, azimuth_deg):
    """Where the drum j's STRAIGHT hole's axis leaves the drum.

    *** IN THE SPINE's FRAME. *** The hole is cut in the drum's local
    *** cross-section at `(r_c*cos(a), r_c*sin(a))`, and the drum is
    *** then rotated about Z by its heading `ang` -- so the local +Y
    *** becomes the spine's LEFT and the local +Z stays out of plane.
    *** The hole's axis is therefore at `r_c` from the drum's axis,
    *** along the local +Y, and the drum's axis ends at `p_root`.
    """
    u = lay.unit(j)
    x_face = u.x_start + u.length
    r_c = v29_arm.the_channel_axis(lay, x_face)
    a = math.radians(azimuth_deg)
    d = spine.the_drum(j)
    ang = d["ang"]
    lx, ly = -math.sin(ang), math.cos(ang)
    # the local +Y maps to the spine's left; the local +Z is out of plane
    y = r_c * math.cos(a)
    z = r_c * math.sin(a)
    return (d["p_root"][0] + y * lx, d["p_root"][1] + y * ly, z)


def the_next_drum_hole_entry(lay, spine, j, azimuth_deg):
    """Where the drum j+1's hole's axis begins -- at its tip face.

    *** THE PARAMETER IS THE DRUM's OWN INDEX, *** so the layout's unit
    *** is "unit(j)" and NOT "unit(j+1)". *** THE FIRST VERSION READ
    *** "unit(j + 1)" AND WENT PAST THE LAST DRUM. ***
    """
    u = lay.unit(j)
    x_face = u.x_start
    r_c = v29_arm.the_channel_axis(lay, x_face)
    a = math.radians(azimuth_deg)
    d = spine.the_drum(j)
    ang = d["ang"]
    lx, ly = -math.sin(ang), math.cos(ang)
    y = r_c * math.cos(a)
    z = r_c * math.sin(a)
    return (d["p_tip"][0] + y * lx, d["p_tip"][1] + y * ly, z)


def _the_distance(p, q):
    return math.sqrt((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2)


def the_joint_rows(lay, spine, azimuth_deg=0.0):
    """One row per joint: the discontinuity at each end of the gap.

    *** THE MEASURED PROPERTY IS THE GAP BETWEEN THE TWO PIECES OF THE
    *** PATH. *** A rope of diameter `d` needs that gap to be less than
    *** the hole's radius, or it cannot be threaded.
    """
    rows = []
    # *** THE JOINT COUNT IS THE SPAN COUNT, NOT THE UNIT COUNT MINUS
    # *** ONE: *** A JOINT IS BETWEEN TWO DRUMS, so with 30 drums there
    # *** are 29 joints, and the last drum has no successor. *** THE
    # *** SPINE's OWN SPAN COUNT IS THE AUTHORITY. ***
    for j in range(len(spine.spans)):
        ax = gc.the_gap_axis(lay, spine, j, azimuth_deg, 25)
        exit_p = the_drum_hole_exit(lay, spine, j, azimuth_deg)
        entry_p = the_next_drum_hole_entry(lay, spine, j + 1, azimuth_deg)
        x_face = lay.unit(j).x_start + lay.unit(j).length
        r_h = v29_arm.the_channel_radius(lay, x_face)
        d_start = _the_distance(ax[0], exit_p)
        d_end = _the_distance(ax[-1], entry_p)
        rows.append({
            "the_joint": j,
            "the_hole_r": r_h,
            "the_gap_at_start": d_start,
            "the_gap_at_end": d_end,
            "the_gap": max(d_start, d_end),
            "the_ok": max(d_start, d_end) <= r_h,
        })
    return rows


def the_negative_control_rows(lay, spine, azimuth_deg=0.0):
    """THE CONTROL: THE GAP's ARC REPLACED BY A STRAIGHT LINE.

    *** IF THE REAL GEOMETRY GAVE A SMALL DISCONTINUITY AND THE
    *** STRAIGHT ONE ALSO GAVE A SMALL ONE, *** THEN THE CHECK WOULD BE
    *** MEASURING NOTHING. *** SO THE STRAIGHT PATH -- WHICH IS WHAT THE
    *** OLD CAD's PER-DRUM CHANNEL IMPLIED -- *** MUST GIVE A LARGE ONE.
    """
    rows = []
    for j in range(len(spine.spans)):
        exit_p = the_drum_hole_exit(lay, spine, j, azimuth_deg)
        entry_p = the_next_drum_hole_entry(lay, spine, j + 1, azimuth_deg)
        ax = gc.the_gap_axis(lay, spine, j, azimuth_deg, 25)
        # the straight line from the exit to the entry: does it pass
        # through the gap's arc?  the CONTROL's number is how far the
        # arc's midpoint is from that straight line.
        mid = ax[len(ax) // 2]
        # the distance from the midpoint to the straight line
        vx, vy = entry_p[0] - exit_p[0], entry_p[1] - exit_p[1]
        wx, wy = mid[0] - exit_p[0], mid[1] - exit_p[1]
        L2 = vx * vx + vy * vy
        if L2 < 1e-12:
            dist = float("inf")
        else:
            t = max(0.0, min(1.0, (wx * vx + wy * vy) / L2))
            px, py = exit_p[0] + t * vx, exit_p[1] + t * vy
            dist = math.hypot(mid[0] - px, mid[1] - py)
        rows.append({"the_joint": j, "the_straight_sag": dist})
    return rows


def the_report(lay, spine):
    print("  THE CABLE's PATH CONTINUITY")
    print()
    rows = the_joint_rows(lay, spine, 0.0)
    ctrl = the_negative_control_rows(lay, spine, 0.0)
    print("     %-5s %10s %12s %12s %12s"
          % ("joint", "the hole's r", "at the start", "at the end",
             "the control"))
    print()
    for r, c in zip(rows, ctrl):
        print("     %-5d %10.4f %12.4f %12.4f %12.4f"
              % (r["the_joint"], r["the_hole_r"], r["the_gap_at_start"],
                 r["the_gap_at_end"], c["the_straight_sag"]))
    print()
    worst = max(rows, key=lambda r: r["the_gap"])
    print("     the worst: the joint %d, the gap %.4f mm, the hole's "
          "radius %.4f mm" % (worst["the_joint"], worst["the_gap"],
                              worst["the_hole_r"]))
    return rows, ctrl
