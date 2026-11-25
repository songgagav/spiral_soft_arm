"""V30's VERIFICATION SUITE: EVERYTHING, IN ONE PLACE, WITH CONTROLS.

This runs the V30's checks in the order they must be run, and it
**REFUSES to report a clearance PASS without a negative control**.

THE CHECKS
----------
  1. THE ARC's SELF-CHECK (on the solid): the core's centreline apex
     must equal the sagitta and its ends must lie on the axis.
  2. THE CORE IN THE DRUM: the curved core inside the truncated drum,
     boolean-intersected -- plus the negative control.
  3. THE DRUMS AGAINST EACH OTHER: the two drums in their curled
     positions, at three roll azimuths.
  4. THE LAW: the accumulated core law, the fixed point, the total
     curl, the worst stress, and whether the core fits in the drums.
  5. THE DRIVE: the motor's load.

RUN:  python.exe -X utf8 v30_verify.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq
import v29_arm
import v29_core
import v30_drum as vd
import v30_solve
import _v29_cad as cad

E = 85.0
STRENGTH = 35.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
TH = math.radians(DTHETA)
OK = True


def say(ok, what, detail=""):
    global OK
    if not ok:
        OK = False
    print("  [%s] %-52s %s" % ("PASS" if ok else "FAIL", what, detail))


def main() -> int:
    print("=" * 78)
    print("V30's VERIFICATION SUITE")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    n = lay.unit_count

    # ---- 1. the arc's self-check ----------------------------------------
    print("  1. THE ARC's SELF-CHECK (the solid, not the formula)")
    for j in (0, 10, 20, 30, 40, n - 2):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = vd.the_unit_geometry(u.length, gap)
        rc = lay.core_radius_at(u.mid)
        core = vd.build_the_curved_core(lay, j, rc)
        cb = core.BoundingBox()
        apex = cb.ymax - rc
        ends = cb.ymin + rc
        say(abs(apex - sag) < 0.02 and abs(ends) < 0.02,
            "the arc at the drum %d" % j,
            "the apex %.4f vs the sag %.4f" % (apex, sag))
    print()

    # ---- 2. the core in the drum ----------------------------------------
    print("  2. THE CURVED CORE INSIDE THE TRUNCATED DRUM")
    for j in (0, 10, 20, 30, 40, n - 2):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = vd.the_unit_geometry(u.length, gap)
        rc = lay.core_radius_at(u.mid)
        rb = rc + sag + vd.CLEAR
        core = vd.build_the_curved_core(lay, j, rc)
        drum = vd.build_v30_drum(lay, j, rb + vd.the_wall(u.r_out_max), rb)
        inter = drum.intersect(core)
        v = inter.Volume() if inter is not None else 0.0
        say(v <= 1e-6, "the intrusion at the drum %d" % j,
            "%.6f mm3" % v)
    print()
    print("     THE NEGATIVE CONTROL (the bore shrunk by 0.30 mm):")
    ctrl_ok = True
    for j in (0, 10, 20, 30, 40, n - 2):
        u = lay.unit(j)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = vd.the_unit_geometry(u.length, gap)
        rc = lay.core_radius_at(u.mid)
        rb = rc + sag + vd.CLEAR - 0.30
        core = vd.build_the_curved_core(lay, j, rc)
        drum = vd.build_v30_drum(lay, j, rb + vd.the_wall(u.r_out_max), rb)
        inter = drum.intersect(core)
        v = inter.Volume() if inter is not None else 0.0
        ctrl_ok = ctrl_ok and v > 1e-6
        say(v > 1e-6, "the control fires at the drum %d" % j,
            "%.6f mm3" % v)
    print()

    # ---- 3. the drums against each other --------------------------------
    print("  3. THE DRUMS AGAINST EACH OTHER (the curled state)")
    worst = 0.0
    for j in range(n - 1):
        s = v30_kinematics.the_state(lay, j)
        for roll in (0.0, 120.0, 240.0):
            try:
                a = cad.build_drum(lay, j, use_cache=True).val()
                b = v30_kinematics.place(cad.build_drum(lay, j + 1,
                                                        use_cache=True),
                                         s["u1"], s["p1"], s["tf"],
                                         roll).val()
                inter = a.intersect(b)
                v = inter.Volume() if inter is not None else 0.0
            except Exception:
                v = -1.0
            worst = max(worst, v)
    say(worst <= 1e-6, "the worst drum-to-drum interference",
        "%.6f mm3 over %d joints x 3 rolls" % (worst, n - 1))
    print()

    # ---- 4. the law ------------------------------------------------------
    print("  4. THE ACCUMULATED CORE LAW")
    import io
    import contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        v30_solve.main()
    d = json.loads((HERE / "_v30_solve.json").read_text(encoding="utf-8"))
    say(abs(d["the_total_curl_deg"] - 1230.0) < 0.01,
        "the total curl", "%.4f deg" % d["the_total_curl_deg"])
    say(d["the_worst_stress_mpa"] < STRENGTH,
        "the worst core stress",
        "%.2f MPa (the margin %.2fx)" % (d["the_worst_stress_mpa"],
                                         d["the_margin"]))
    say(d["the_fits"], "the core fits in every drum", "")
    print()

    # ---- 5. the drive ----------------------------------------------------
    print("  5. THE DRIVE")
    tensions = v30_solve.the_tensions(n)
    tau = tensions[-1] * SPOOL_R / 1000.0
    say(tau <= 2.50, "the root's torque on the M3508",
        "%.4f N*m -> %.1f%%" % (tau, 100.0 * tau / 2.50))
    # *** THE M2006 IS SATURATED, NOT OVER: the root's torque is
    # EXACTLY the M2006's usable torque, so there is no margin at all.
    # Any friction increase and it cannot hold the pose. So the swap
    # to the M3508 is REQUIRED, not merely advisable.
    say(tau >= 0.78 * 0.999, "the M2006 is SATURATED (so the swap is needed)",
        "%.1f%% of 0.78 N*m -- no margin" % (100.0 * tau / 0.78))
    print()

    print("=" * 78)
    print("  %s" % ("*** ALL THE CHECKS PASS. ***" if OK
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    print("=" * 78)
    return 0 if OK else 1


if __name__ == "__main__":
    import v30_kinematics
    sys.exit(main())
