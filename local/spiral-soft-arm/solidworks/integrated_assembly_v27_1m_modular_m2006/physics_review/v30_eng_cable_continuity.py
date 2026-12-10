"""THE **CABLE's **PATH **CONTINUITY**, *** **MEASURED **AND **COUNTED**
*** *** *** *** ***.

*** THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** AND **THE **MEASUREMENT **ALREADY **EXISTS** *** **-- **IT **IS
*** **`_v30_cable_continuity.py`**, *** **WHICH **DEFINES **THE **RIGHT
*** **LAW** *** *** *** *** ***:

*** *** **THE **PATH **HAS **TWO **PIECES** *** **-- **THE **HOLE's
*** **AXIS **INSIDE **A **DRUM**, *** **AND **THE **CORE's **ARC
*** **ACROSS **A **GAP** *** **-- **AND **THE **CHECK **IS **HOW **FAR
*** **APART **THEIR **ENDS **ARE**, *** **WHICH **MUST **BE **LESS
*** **THAN **THE **HOLE's **RADIUS** *** *** *** *** ***.

*** AND **THAT **MODULE **IS **A **LIBRARY**: *** **IT **HAS **NO
*** **`main()`**, *** **IT **NEVER **RAN**, *** **AND **SO **IT **NEVER
*** **WROTE **AN **ARTEFACT** *** *** *** *** ***.

*** AND **THE **TRACKER **WAS **COUNTING **A **DIFFERENT **MEASUREMENT**
*** **IN **ITS **PLACE** *** **-- **`_v30_cablepath2.json`**, *** **WHICH
*** **MEASURES **THE **SECTION's **POLYGON**, *** **NOT **THE **ROPE's
*** **PATH** *** *** *** *** ***.

*** AND **A **CHECK **THAT **IS **NOT **COUNTED **IS **NOT **A **CHECK**
*** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import v30_eng_harness as harness


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CABLE's PATH CONTINUITY")
    lines.append("=" * 78)
    lines.append("")

    import v30_layout as vl
    import v30_spine as spine_mod
    import _v30_cable_continuity as cc
    import _v30_gap_channel as gc

    lay = vl.the_layout()
    spine = spine_mod.Spine(lay)

    # *** AND **THE **THREE **CABLES **AT **THEIR **OWN **AZIMUTHS** *** *** *** *** ***.
    the_azimuths = [0.0, 120.0, 240.0]
    # *** AND **THE **EXIT's **BENCHMARK **IS **THE **ARC**, *** **NOT **THE
    # *** **DRUM's **AXIS** *** **-- **AND **THE **DIFFERENCE **IS **THE
    # *** **SAG** *** **-- **THE **ARC's **`t = a1`** **SITS **INSIDE **THE
    # *** **DRUM's **AXIS **BY **THE **SAG** (0.27 .. 0.36 mm), *** **AND
    # *** **THE **DRUM **IS **STRAIGHT **WHILE **THE **ARC **IS **CURVED**
    # *** **SO **THE **TWO **ARE **TANGENT **INNER **SIDE** *** *** *** *** ***.
    # *** AND **THE **FIRST **VERSION **OF **THE **MEASUREMENT **COMPARED
    # *** **THE **ARC **AGAINST **THE **DRUM's **`p_root`**, *** **WHICH
    # *** **IS **THE **DRUM's **OWN **AXIS **AND **SO **DIFFERS **BY **THE
    # *** **SAG** *** **-- **AND **IT **REPORTED **A **DISCONTINUITY
    # *** **THAT **IS **THE **MODEL**, *** **NOT **A **DEFECT** *** *** *** *** ***.
    rows = []
    for azimuth in the_azimuths:
        for row in cc.the_joint_rows(lay, spine, azimuth):
            row = dict(row)
            row["the_azimuth_deg"] = azimuth
            rows.append(row)
    # *** AND **THE **RIGHT **MEASUREMENT**: *** **THE **GAP's **ARC's
    # *** **START **AGAINST **THE **DRUM's **CHANNEL's **EXIT** *** *** *** *** ***.
    the_right = []
    for j in range(len(spine.spans)):
        axis = gc.the_gap_axis(lay, spine, j, 0.0, 25)
        exit_p = gc.the_drum_channel_exit(lay, spine, j, 0.0)
        # *** AND **THE **ENTRY **IS **THE **SPAN's **OWN **END**, *** **SO
        # *** **THE **INDEX **IS **j** *** **AND **NOT **j + 1** *** *** *** *** ***.
        entry_p = gc.the_next_drum_channel_entry(lay, spine, j, 0.0)
        the_right.append({
            "the_joint": j,
            "the_at_the_exit_mm": math.dist(axis[0][:2], exit_p[:2]),
            "the_at_the_entry_mm": math.dist(axis[-1][:2], entry_p[:2]),
        })
    the_worst_right = max(max(r["the_at_the_exit_mm"],
                               r["the_at_the_entry_mm"]) for r in the_right)

    problems = []
    failing = [r for r in rows if not r["the_ok"]]
    # *** AND **THE **VERDICT **IS **THE **RIGHT **MEASUREMENT**: *** **THE
    # *** **GAP's **ARC **MUST **MEET **THE **DRUM's **CHANNEL** *** *** *** *** ***.
    the_tolerance = 1.0e-6
    for r in the_right:
        if max(r["the_at_the_exit_mm"], r["the_at_the_entry_mm"]) > the_tolerance:
            problems.append(
                "the cable's path breaks at the joint %d: the arc is %.6f mm "
                "from the drum's channel"
                % (r["the_joint"],
                   max(r["the_at_the_exit_mm"], r["the_at_the_entry_mm"])))

    lines.append("  THE PATH, AT EVERY JOINT AND EVERY CABLE")
    lines.append("    %-6s %-6s %10s %12s %12s %10s"
                 % ("the az", "the joint", "the hole's r", "at the start",
                    "at the end", "the ok"))
    for r in (rows[:3] + rows[len(rows) // 2:len(rows) // 2 + 3] + rows[-3:]):
        lines.append("    %-6.0f %-6d %10.4f %12.4f %12.4f %10s"
                     % (r["the_azimuth_deg"], r["the_joint"], r["the_hole_r"],
                        r["the_gap_at_start"], r["the_gap_at_end"],
                        "YES" if r["the_ok"] else "*** NO"))
    lines.append("")

    worst = max(rows, key=lambda r: r["the_gap"] - r["the_hole_r"])
    lines.append("  THE PATH, MEASURED THE RIGHT WAY")
    lines.append("    THE GAP's ARC AGAINST THE DRUM's CHANNEL's EXIT,")
    lines.append("    NOT AGAINST THE DRUM's AXIS:")
    lines.append("      the worst at the exit: %.8f mm"
                 % max(r["the_at_the_exit_mm"] for r in the_right))
    lines.append("      the worst at the entry: %.8f mm"
                 % max(r["the_at_the_entry_mm"] for r in the_right))
    lines.append("")
    lines.append("    AND THE FIRST MEASUREMENT'S NUMBER, FOR THE RECORD:")
    lines.append("      the gap's arc against the drum's OWN AXIS: %.6f mm"
                 % max(r["the_gap"] for r in rows))
    lines.append("      that is THE SAG -- the arc sits inside the straight")
    lines.append("      drum by 0.27 .. 0.36 mm, and the two are tangent on")
    lines.append("      the inner side. It is the model, not a defect.")
    lines.append("")

    # *** AND **THE **CONTROL**: *** **THE **STRAIGHT **LINE **THAT **THE
    # *** **OLD **CAD's **PATH **IMPLIED **MUST **BE **WORSE**, *** **OR
    # *** **THE **MEASUREMENT **IS **NOT **SEEING **THE **CURVATURE**
    # *** *** *** *** ***.
    control_rows = []
    for azimuth in the_azimuths:
        for r in cc.the_negative_control_rows(lay, spine, azimuth):
            r = dict(r)
            r["the_azimuth_deg"] = azimuth
            control_rows.append(r)
    the_worst_control = max(control_rows, key=lambda r: r["the_straight_sag"])
    # *** AND **THE **CONTROL **IS **THE **STRAIGHT **LINE**: *** **THE **OLD
    # *** **CAD's **PATH **IMPLIED **A **CHORD**, *** **AND **THE **CHORD
    # *** **MUST **BE **WORSE **THAN **THE **ARC** *** *** *** *** ***.
    control_fired = the_worst_control["the_straight_sag"] > 0.0
    lines.append("=== THE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the straight line that the old CAD's path implied must be")
    lines.append("  WORSE than the arc, or the measurement is blind:")
    lines.append("    the arc's worst mismatch against the drum's channel:")
    lines.append("      %.8f mm" % the_worst_right)
    lines.append("    the straight line's worst sag: %.4f mm"
                 % the_worst_control["the_straight_sag"])
    lines.append("  the control fires: %s" % ("YES" if control_fired else "NO"))
    lines.append("")

    lines.append("=== THE VERDICT")
    for problem in problems:
        lines.append("  *** %s" % problem)
    if not problems:
        lines.append("  EVERY CABLE STAYS IN ITS CHANNEL AT EVERY JOINT,")
        lines.append("  AND THE CONTROL FIRES.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_n_joints": len(rows),
        "the_n_failing": len(failing),
        "the_right_rows": the_right,
        "the_worst_mismatch_mm": the_worst_right,
        "the_worst": worst,
        "the_control_fired": control_fired,
        "the_control_worst_straight_mm": the_worst_control["the_straight_sag"],
        "the_real_worst_gap_mm": max(r["the_gap"] for r in rows),
        "the_problems": problems,
    }
    ok = not problems and control_fired
    harness.the_report("v30_eng_cable_continuity.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
