"""THE GAP's LAW MUST ASK FOR THE JOINT's OWN BORE. *** AND THIS TEST
*** EXISTS BECAUSE IT ONCE DID NOT. ***

*** (2026-12-03) *** THE DEFECT. *** `v29_arm._build` called the
*** `joint_bore` argument as `joint_bore(j)` -- with a JOINT INDEX --
*** but the object passed was the bore's LAW, whose `__call__` takes an
*** AXIAL POSITION. *** So the index 50 was read as "50 mm along the
*** arm", *** and the law answered 4.0520 mm -- a bore NEAR THE TIP --
*** instead of the joint's 41.8384 mm. ***

*** *** CONSEQUENCE: *** EVERY gap in the arm was sized for a bore about
*** *** TEN TIMES TOO SMALL, *** and at the root the gap came out
*** *** 1.7231 mm where the law wanted 17.8759 mm, *** and the drums
*** *** touched: 535.198129 mm^3 at the joint 50. ***

*** ***WHY IT HID: *** THE FIXED POINT CONVERGED TO A RESIDUAL OF
*** *** 0.000000e+00. *** A CONVERGED FIXED POINT PROVES THE FIXED
*** *** POINT CONVERGED, NOT THAT IT CONVERGED TO THE RIGHT ANSWER.
*** *** SEE [[the-gap-law-asked-a-position-law-for-a-joint]]. ***

*** ***AND WHY THE FAILURE LOOKED LOCAL: *** JOINTS 0 TO 48 MEASURED
*** *** EXACTLY 0.000000 mm^3, *** so only the joint with the largest
*** *** bore failed -- which reads as "a problem at the root end". ***

*** THIS TEST MEASURES THE LAW AGAINST THE LAW IT SERVES. *** It does
*** not recompute the gap in parallel: *** it asks the layout what its
*** gaps are, and asks the law what they should be, and COMPARES THEM.
*** See [[a-check-must-measure-against-the-law-it-verifies]].
"""

import sys
import os
import math
import json

sys.path.insert(0, '.')
import v29_arm
import v30_layout as vl
import v30_const as vc

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES = []
OK = True


def add(check, expect, got, verdict):
    global OK
    NOTES.append({"the_check": check, "the_expect": expect,
                  "the_got": got, "the_pass": bool(verdict)})
    print("     [%s] %s" % ("PASS" if verdict else "FAIL", check))
    if not verdict:
        print("        expect: %s" % expect)
        print("        got:    %s" % got)
    OK = OK and bool(verdict)
    return verdict


def main():
    print("=" * 78)
    print("THE GAP's LAW MUST ASK FOR THE JOINT's OWN BORE")
    print("=" * 78)
    print()

    lay = vl.the_layout(use_cache=False)
    n = lay.unit_count
    holder = vl.the_bore_law_holder(lay)
    gk = 2.0 * math.tan(math.radians(lay.dtheta_deg) / 2.0)

    # ---- 1. THE GAP MUST EQUAL THE LAW's GAP, AT EVERY JOINT. ----
    worst = 0.0
    worst_j = -1
    for j in range(n - 1):
        g_law = gk * holder.the_joint_bore(j)
        act = lay.unit(j + 1).gap_before
        d = abs(act - g_law)
        if d > worst:
            worst = d
            worst_j = j
    add("every joint's gap MUST equal the law's gap -- the gap is "
        "sized by the gap law, so a disagreement means the law was "
        "asked the wrong question",
        "the worst disagreement < 1e-6 mm",
        "the worst disagreement %.9f mm (the joint %d)" % (worst, worst_j),
        worst < 1e-6)

    # ---- 2. AND THE ROOT's GAP MUST CLEAR THE WEDGE. ----
    # *** THE JOINT's WEDGE OPENS AT THE LARGER OF THE TWO BORES, ***
    # *** AND IT OPENS BY `2*r*tan(dTheta/2)` ON EACH SIDE. ***
    worst_clear = None
    worst_clear_j = -1
    for j in range(n - 1):
        need = gk * holder.the_joint_bore(j)
        have = lay.unit(j + 1).gap_before
        c = have - need
        if worst_clear is None or c < worst_clear:
            worst_clear = c
            worst_clear_j = j
    add("every joint's gap must CLEAR THE WEDGE the joint opens -- "
        "the wedge is 2*r*tan(dTheta/2) at the joint's own bore",
        "the clearance >= 0 at every joint",
        "the worst clearance %.6f mm (the joint %d)"
        % (worst_clear, worst_clear_j),
        worst_clear is not None and worst_clear >= -1e-9)

    # ---- 3. THE NEGATIVE CONTROL: THE OLD CALL MUST FAIL. ----
    # *** THE OLD CALL WAS `joint_bore(j)` ON A POSITION LAW. *** *** THE
    # *** CONTROL REPRODUCES IT AND REQUIRES IT TO DISAGREE. *** *** A
    # *** CONTROL THAT PASSES IS NOT A CONTROL. ***
    ctrl_worst = 0.0
    for j in range(n - 1):
        g_law = gk * holder.the_joint_bore(j)
        # *** THE OLD WAY: THE INDEX AS A POSITION. ***
        g_old = gk * holder(j)
        act = lay.unit(j + 1).gap_before
        ctrl_worst = max(ctrl_worst, abs(act - g_old))
    add("the NEGATIVE CONTROL: the OLD call -- the joint index used as "
        "a POSITION -- must DISAGREE with the layout's gaps, or the "
        "test cannot tell the right call from the wrong one",
        "the old call disagrees by > 1 mm at some joint",
        "the old call's worst disagreement %.6f mm" % ctrl_worst,
        ctrl_worst > 1.0)

    # ---- 4. AND THE JOINT's BORE MUST NOT BE THE POSITION's. ----
    # *** THE JOINT's BORE IS THE MAX OF TWO UNITS' BORES; *** *** THE
    # *** POSITION LAW AT THE SAME INDEX IS SOMETHING ELSE ENTIRELY. ***
    n_diff = 0
    worst_d = 0.0
    for j in range(n - 1):
        a = holder.the_joint_bore(j)
        b = holder(j)
        if abs(a - b) > 1e-9:
            n_diff += 1
            worst_d = max(worst_d, abs(a - b))
    add("the joint's own bore MUST DIFFER from the position law at the "
        "same index -- the two answer different questions, and "
        "confusing them is the defect this test exists for",
        "they differ at every joint",
        "they differ at %d of %d joints, the biggest difference "
        "%.4f mm" % (n_diff, n - 1, worst_d),
        n_diff == n - 1)

    # ---- 5. THE CACHED LAW MUST ANSWER THE SAME. ----
    cached = vl.the_bore_law_cached(holder)
    worst_c = 0.0
    for j in range(n - 1):
        worst_c = max(worst_c, abs(cached.the_joint_bore(j)
                                   - holder.the_joint_bore(j)))
    add("the CACHED law must answer the joint's bore exactly as the "
        "holder does -- the cache serves the law, it does not keep its "
        "own copy",
        "the difference < 1e-9 mm",
        "the worst difference %.9f mm" % worst_c,
        worst_c < 1e-9)

    # ---- 6. AND `_build` MUST ASK BY THE OBJECT's OWN NAME. ----
    # *** THE CALL SITE IS CHECKED DIRECTLY, *** because the layout
    # *** could be right for the wrong reason. *** SEE
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    src = None
    try:
        import inspect
        src = inspect.getsource(v29_arm._build)
    except Exception:
        src = ""
    add("the call site must ask for the joint's bore BY ITS OWN NAME -- "
        "the source must call `the_joint_bore`, not the bare callable",
        "the source contains `the_joint_bore`",
        "the source contains it: %s"
        % ("the_joint_bore" in src if src else "the source could not be "
           "read"),
        bool(src) and "the_joint_bore" in src)

    n_fail = sum(1 for x in NOTES if not x["the_pass"])
    out = {"the_self_check": NOTES, "the_ok": n_fail == 0,
           "the_n_checks": len(NOTES), "the_n_failures": n_fail}
    with open(os.path.join(HERE, "_v30_gap_law.json"), "w",
              encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, default=float)
    print()
    print("     %d checks, %d failures" % (len(NOTES), n_fail))
    print()
    print("  written: _v30_gap_law.json")
    print()
    print("  *** %s ***" % ("ALL GREEN" if n_fail == 0 else "SOMETHING FAILED"))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
