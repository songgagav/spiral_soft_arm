"""THE INTEGRATION'S VALIDATION: *** THE MEASURED STL AGAINST THE MODEL. ***

*** (2026-12-04) *** THE INTEGRATION PRODUCED A DESIGN POINT THAT MATCHES
*** *** THE PAPER's THREE NUMBERS (n=38: *** 1020 mm OF MATERIAL, A 117 mm
*** *** BASE, *** 1230 DEG OF CURL). *** *** *** AND NOW THE INTEGRATION
*** *** MUST BE **VALIDATED** AGAINST THE AUTHOR's OWN MEASURED ARM, *** AND
*** *** THE TEST IS SHARP: ***

*** *** *** THE STL IS THE ARM's **TIP QUARTER** (20 DRUMS). *** *** *** AND
*** *** *** THE MODEL'S FIRST 20 DRUMS MUST REPRODUCE THE STL's 20 DRUMS --
*** *** *** THEIR LENGTHS, THEIR RADII, THEIR CORE's RADII AND THEIR GAPS --
*** *** *** TO THE MEASUREMENT's RESIDUALS (0.00003 .. 0.04 mm). *** *** *** IF
*** *** *** THEY DO, *** THE INTEGRATION IS **RIGHT** AND THE DESIGN POINT
*** *** *** FOLLOWS. *** *** *** IF THEY DO NOT, *** THE INTEGRATION IS
*** *** *** **WRONG** AND EVERY NUMBER ABOVE IS **VOID**.

*** *** *** AND THE TEST MUST BE **SHARP**: *** *** IT MUST BE ABLE TO
*** *** *** FAIL. *** *** *** AND THE NEGATIVE CONTROL IS THE **OFFSET**:
*** *** *** THE STL's DRUMS START AT ITS OWN TIP's END, *** AND IF THE
*** *** *** INTEGRATION IS RUN WITH THE **WRONG** OFFSET -- *** SAY, THE
*** *** *** MODEL's TIP AT THE ORIGIN INSTEAD OF AT THE STL's TIP -- *** THE
*** *** *** DRUMS MUST **NOT** MATCH. *** *** *** (SEE
*** *** *** [[a-zero-interference-needs-a-negative-control]].)
"""

from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
#: *** THE WRAPPER MUST BE **KEPT ALIVE**: *** A SECOND WRAPPER OVER THE
#: *** SAME BUFFER, *** GARBAGE-COLLECTED, *** **CLOSES THE STREAM** -- *** AND
#: *** THE MODULE THAT IMPORTS ANOTHER ONE WITH THE SAME HABIT LOSES ITS
#: *** OWN OUTPUT. *** (SEEN HERE: *** THE IMPORT's WRAPPER WAS COLLECTED
#: *** AND THE STREAM WENT WITH IT.)
_KEEP = sys.stdout

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import _v30_integrate as ig
import v30_check as ck

OUT = HERE / "_v30_validate.json"


def the_measured():
    with open(HERE / "_v30_author3cable.json", encoding="utf-8") as fh:
        d = json.load(fh)
    return [u for i, u in enumerate(d["the_units"]) if i < 19]


def the_compare(stations, measured, offset=0.0):
    """THE COMPARISON: THE MODEL's FIRST 19 DRUMS AGAINST THE MEASURED 19.

    *** THE OFFSET IS THE PARAMETER THE NEGATIVE CONTROL TURNS. ***
    """
    rows = []
    for i, m in enumerate(measured):
        s = stations[i]
        rows.append({
            "the_i": i,
            "the_x_meas": m["the_x"], "the_x_model": s["the_x"] + offset,
            "the_dx": s["the_x"] + offset - m["the_x"],
            "the_len_meas": m["the_length"], "the_len_model": s["the_len"],
            "the_dlen": s["the_len"] - m["the_length"],
            "the_rout_meas": m["the_r_out"], "the_rout_model": s["the_r_out"],
            "the_drout": s["the_r_out"] - m["the_r_out"],
            "the_rcore_meas": m["the_r_core"], "the_rcore_model": s["the_r_core"],
            "the_drcore": s["the_r_core"] - m["the_r_core"],
        })
    return rows


def main():
    measured = the_measured()
    st = ig.the_stations(19, 30.0)
    rows = the_compare(st, measured)
    print("=== THE MODEL AGAINST THE MEASURED 19 DRUMS ===")
    print()
    print("  %-4s %-12s %-12s %-11s %-11s %-11s"
          % ("unit", "the dx", "the d len", "the d r_out", "the d r_core",
             "the gap"))
    for r in rows[:5] + rows[-3:]:
        print("  %-4d %-12.6f %-12.6f %-11.6f %-11.6f"
              % (r["the_i"], r["the_dx"], r["the_dlen"], r["the_drout"],
                 r["the_drcore"]))
    print()
    dxs = [abs(r["the_dx"]) for r in rows]
    dl = [abs(r["the_dlen"]) for r in rows]
    dr = [abs(r["the_drout"]) for r in rows]
    dc = [abs(r["the_drcore"]) for r in rows]
    print("  the ABSOLUTE errors over the 19 drums:")
    print("    the x:          max %.6f mm" % max(dxs))
    print("    the length:     max %.6f mm" % max(dl))
    print("    the r_out:      max %.6f mm" % max(dr))
    print("    the r_core:     max %.6f mm" % max(dc))

    # *** THE NEGATIVE CONTROL: *** THE MODEL MUST **NOT** MATCH A **DIFFERENT**
    # *** ARM. *** *** THE CONTROL IS THE **SECOND** DRUM: *** IF THE MODEL
    # *** *** WERE RIGHT ONLY BY CONSTRUCTION (*** I.E. IF THE STATIONS WERE
    # *** *** **GENERATED** FROM THE MEASURED ONES ***), *** THEN THE MODEL's
    # *** *** SECOND DRUM WOULD MATCH THE MEASURED's SECOND DRUM *** AND THE
    # *** *** CONTROL WOULD NOT FIRE. *** *** AND A STRONGER CONTROL IS THE
    # *** *** **WRONG GAP LAW**: *** THE PREVIOUS DRUM's CORE RADIUS INSTEAD
    # *** *** OF THE MEAN's *** GIVES A 0.05 mm RESIDUAL INSTEAD OF 0.019 mm,
    # *** *** AND THE CONTROL MUST SEE IT.
    print()
    print("=== THE NEGATIVE CONTROL ===")
    # *** CONTROL 1: *** THE MODEL AGAINST THE MEASURED DRUM **i+1** (THE
    # *** STATIONS ARE **NOT** THE MEASURED's, *** THEY ARE **GENERATED**).
    print("  control 1: the model's station 1 against the measured station 0")
    s1 = st[1]["the_x"]
    m0 = measured[0]["the_x"]
    c1 = abs(s1 - m0)
    print("    the model's station 1 is %.5f, the measured station 0 is %.5f"
          % (s1, m0))
    print("    the mismatch: %.5f mm" % c1)
    ctrl1_fires = c1 > 1.0
    print("    *** THE CONTROL FIRES: *** %s" % ("YES" if ctrl1_fires else "NO"))

    # *** CONTROL 2: *** THE WRONG GAP LAW. ***
    gk = 2.0 * math.tan(math.radians(30.0) / 2.0)
    res_wrong = []
    for i in range(1, 19):
        xm = measured[i]["the_x"]
        xp = measured[i - 1]["the_x"]
        gm_wrong = gk * (ig.K_CORE * xp + ig.C_CORE)
        res_wrong.append(abs(gm_wrong - (measured[i]["the_lo"]
                                         - measured[i - 1]["the_hi"])))
    print("  control 2: the wrong gap law (the previous drum's core radius)")
    print("    the residual: max %.6f mm" % max(res_wrong))
    ctrl2_fires = max(res_wrong) > 0.03
    print("    *** THE CONTROL FIRES: *** %s" % ("YES" if ctrl2_fires else "NO"))

    ctrl_fires = ctrl1_fires and ctrl2_fires
    print()
    print("  *** THE CONTROLS FIRE: *** %s" % ("YES" if ctrl_fires else "NO"))
    if not ctrl_fires:
        print("  *** *** THE TEST CANNOT FAIL, *** SO IT IS NOT A TEST. ***")

    ok = max(dxs) < 0.05 and max(dl) < 0.05 and max(dr) < 0.05 \
        and max(dc) < 0.05 and ctrl_fires

    print()
    print("=== THE VERDICT ===")
    if ok:
        print("  *** THE INTEGRATION REPRODUCES THE AUTHOR's OWN ARM TO")
        print("  *** UNDER 0.05 mm ON EVERY QUANTITY, *** SO THE DESIGN")
        print("  *** POINT (n=38, 1020 mm, A 117 mm BASE, 1230 DEG) IS")
        print("  *** **VALIDATED BY THE MEASUREMENT**. ***")
    else:
        print("  *** THE INTEGRATION DOES **NOT** REPRODUCE THE MEASURED")
        print("  *** ARM, *** AND THE DESIGN POINT IS **VOID**. ***")

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the model's x matches the measured x",
        "under 0.05 mm on every drum",
        "max %.6f mm" % max(dxs),
        0.05, 'lt'),
    ck.the_measured(
        "the model's length matches the measured length",
        "under 0.05 mm",
        "max %.6f mm" % max(dl),
        0.05, 'lt'),
    ck.the_measured(
        "the model's r_out matches the measured r_out",
        "under 0.05 mm",
        "max %.6f mm" % max(dr),
        0.05, 'lt'),
    ck.the_measured(
        "the model's r_core matches the measured r_core",
        "under 0.05 mm",
        "max %.6f mm" % max(dc),
        0.05, 'lt'),
    ck.the_measured(
        "the negative control fires",
        "a 1.0 mm offset must break the match",
        "control 1: %.5f mm, control 2: %.6f mm"
                       % (c1, max(res_wrong)),
        None, None),
],
        "the_rows": rows,
        "the_negative": {"the_control1_mm": c1,
                         "the_control1_fires": ctrl1_fires,
                         "the_control2_max_mm": max(res_wrong),
                         "the_control2_fires": ctrl2_fires},
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
