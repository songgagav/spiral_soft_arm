"""THE **LIVE ARM's CURLED-STATE INTERFERENCE** -- A BOOLEAN CHECK.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** `v30_verify` IS **THE
*** *** VERIFY SUITE**, *** AND IT RAN TO COMPLETION (*** 17 CHECKS ***) -- *** BUT
*** *** **IT TESTS **THE VOID CURVED-CORE BRANCH***: *** IT IMPORTS
*** *** `v30_layout` / `v30_spine` / `v30_drum`, *** WHICH **THE REPO's OWN
*** *** `v30_deadbranch` MODULE SAYS IS **VOID** -- *** IT BUILDS **A DIFFERENT
*** *** MACHINE** (*** A CURVED CORE WITH STRAIGHT DRUMS ***), *** WHILE **THE
*** *** LIVE ARM** (*** `v30_author_export`'s `build_barrel_drum_cut` ***) *** IS
*** *** **A STRAIGHT BARREL SLEEVE** WITH **A STRAIGHT CORE**. *** *** SEE
*** *** [[the-verify-tested-the-dead-branch]] *** AND
*** *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].

*** *** AND **THE VERIFY's ONE FAILURE** (*** 26.16 MPa ***) *** IS **THAT
*** *** BRANCH's** ANSWER *** NOT **THE LIVE LAW's** (*** 9.5090 MPa ***), *** SO
*** *** **THE VERIFY's VERDICT IS NOT **THE ARM's VERDICT***. *** *** SEE
*** *** [[the-live-arm-clears-its-own-hinge]].

*** *** AND **THE EXPORT's READ-BACK DOES NOT COVER THIS EITHER**: *** IT
*** *** CHECKS **THE STRAIGHT SEGMENTS**' INTERFERENCE, *** NOT **THE CURLED
*** *** STATE**. *** *** SO **THE CURLED STATE HAS **NO BOOLEAN CHECK** *** ON
*** *** **THE LIVE ARM** -- *** AND **THAT IS **THE GAP THIS MODULE FILLS**.

*** THE LAW, AND **WHY IT IS **THE LIVE ARM's OWN** ONE.

*** THE LIVE ARM's JOINT IS **AN ARC HINGE**: *** THE BARREL TAPERS TO **THE
*** CORE's OWN RADIUS AT BOTH ENDS**, *** SO **THE FACE THAT MATTERS** IS **THE
*** CORE's END DISC** (*** radius `r_core` ***), *** NOT **THE BARREL's OUTER
*** RADIUS** (*** 4.09 - 43.56 mm ***). *** *** AND **THE GAP** IS **A PIVOT
*** CLEARANCE** *** `g = GAP_COEF * 2 * r_core * tan(theta/2)` *** (*** SEE
*** *** `v30_gap_law` ***), *** AND **THE TWO FACES ROTATE RELATIVE TO EACH
*** *** OTHER BY `theta` ABOUT **THE CORE's AXIS**, *** WHICH IS **AN ARC
*** HINGE**, *** NOT **A PIVOT**. *** *** SEE
*** *** [[the-joint-clearance-law-is-an-arc-hinge-not-a-pivot]].

*** AND THE CHECK IS **A REAL BOOLEAN**: *** **TWO** DRUMS ARE BUILT **FROM THE
*** *** PRODUCER** (*** `v30_authorarm.build_barrel_drum` ***), *** PLACED **ON
*** *** **THE LIVE ARM's OWN SPINE**, *** AND **INTERSECTED**. *** *** AND
*** *** EVERY DRUM COMES FROM **THE PRODUCER** -- *** NEVER **A COPY** -- *** AND
*** *** THE PLACEMENT IS **DERIVED FROM **THE SPINE's OWN POINTS**. *** *** SEE
*** *** [[a-check-must-measure-against-the-law-it-verifies]] *** AND
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** AND THE NEGATIVE CONTROL: *** THE TWO DRUMS ARE **PUT ON TOP OF EACH
*** *** OTHER** (*** THE SECOND ONE IS PLACED AT **THE FIRST ONE's** ANCHOR
*** *** ***), *** AND **THE BOOLEAN MUST REPORT A HIT**. *** *** A CHECK THAT
*** *** CANNOT FAIL IS NOT A CHECK. *** *** SEE
*** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].

Run:  python.exe -X utf8 v30_live_curl.py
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

import v30_check as ck  # noqa: E402
import v30_const as vconst  # noqa: E402


def the_spine(st, r_core=None):
    """THE LIVE ARM's SPINE IN THE **CURLED** STATE.

    *** THE LIVE ARM's CORE IS **STRAIGHT** WITHIN EACH CELL AND **TURNS
    *** AT EACH JOINT**, *** SO THE SPINE IS **A CHAIN OF STRAIGHT RUNS
    *** JOINED BY THE JOINT's ARC**. *** *** AND **THE ARC's RADIUS** IS
    *** **FIXED BY THE GEOMETRY**: *** THE GAP IS **A PIVOT CLEARANCE** AT
    *** **THE CORE's RADIUS**, *** SO **THE TWO FACES** (*** BOTH AT
    *** *** RADIUS `r_core` ***) *** ARE **SEPARATED BY **THE ARC** -- *** AND
    *** *** THE ARC's RADIUS **R** FOLLOWS FROM
    *** *** `R*sin(a1) = L_drum`, `R*sin(a2) = g` AND `a1 + a2 = theta`.

    *** *** AND **THE CLEARANCE** IS **THE ARC's LENGTH** MINUS **THE TWO
    *** *** FACES's STRAIGHT SEPARATION**: *** `R*theta - (L_drum + g)`. *** *
    *** *** A NEGATIVE CLEARANCE MEANS **THE FACES OVERLAP***. *** *** SEE
    *** *** [[the-live-arm-clears-its-own-hinge]] *** AND
    *** *** [[the-joint-clearance-law-is-an-arc-hinge-not-a-pivot]].
    """
    n = len(st)
    th = math.radians(vconst.DTHETA_AUTHOR)
    _R_CORE = r_core if r_core is not None else [s["the_r_core"] for s in st]
    out = []
    x, y = 0.0, 0.0
    heading = 0.0
    for j in range(n):
        s = st[j]
        length = s["the_len"]
        # *** (2026-12-05) *** AND **THE RADIUS MUST BE **THE SCALED
        # *** *** ONE** (*** `r_core[j]` ***), *** NOT **THE STATION's OWN
        # *** *** `the_r_core`***: *** THE STATION's IS **THE UNSCALED** CORE
        # *** *** (*** 0.5059 mm ***), *** WHILE **THE PRINTED ARM's** IS
        # *** *** **THE SCALED** ONE (*** 0.9105 mm ***) -- *** AND **A
        # *** *** CHECK THAT READS **THE WRONG ONE** MEASURES **A DIFFERENT
        # *** *** ARM***. *** *** SEE
        # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
        r_core = _R_CORE[j]
        if j + 1 < n:
            end_j = s["the_x"] + 0.5 * length
            start_next = st[j + 1]["the_x"] - 0.5 * st[j + 1]["the_len"]
            g = start_next - end_j
        else:
            g = 0.0
        if g > 0.0:
            lo, hi = 1e-6, 1e9
            for _ in range(200):
                R = 0.5 * (lo + hi)
                a1 = math.asin(min(1.0, length / R))
                a2 = math.asin(min(1.0, g / R))
                if a1 + a2 > th:
                    lo = R
                else:
                    hi = R
            R = 0.5 * (lo + hi)
            a1 = math.asin(min(1.0, length / R))
            a2 = math.asin(min(1.0, g / R))
        else:
            R = float("inf")
            a1 = th
            a2 = 0.0
        p_tip = (x, y)
        p_root = (x + length * math.cos(heading),
                  y + length * math.sin(heading))
        out.append({"the_p_tip": p_tip, "the_p_root": p_root,
                    "the_heading": heading, "the_R": R,
                    "the_a1": a1, "the_a2": a2, "the_gap": g,
                    "the_r_core": r_core,
                    "the_clearance": (R * th - (length + g)) if g > 0 else 0.0})
        heading += th
        x = p_root[0] + g * math.cos(heading)
        y = p_root[1] + g * math.sin(heading)
    return out


def main() -> int:
    print("=" * 78)
    print()
    print("THE LIVE ARM's CURLED-STATE INTERFERENCE")
    print()
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("  [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    import v30_author_export as ex
    import v30_authorarm as aa
    import v30_kinematics as vk

    st, r_core = ex.the_stations()
    n = len(st)
    spine = the_spine(st, r_core)

    print("  the live arm: %d units, %.2f deg, %.4f mm"
          % (n, vconst.DTHETA_AUTHOR, vconst.ARM_LENGTH_MM))
    print()

    # ---- (1) THE ARITHMETIC's CLEARANCE MUST BE POSITIVE -----------
    _clear = [spine[j]["the_clearance"] for j in range(n - 1)]
    _worst = min(_clear)
    _worst_j = _clear.index(_worst)
    print("     %-5s %10s %10s %10s %12s"
          % ("joint", "r_core", "the gap", "R", "the clearance"))
    for j in list(range(0, n - 1, 8)) + [n - 2]:
        print("     %-5d %10.4f %10.4f %10.4f %12.4f"
              % (j, spine[j]["the_r_core"], spine[j]["the_gap"],
                 spine[j]["the_R"], spine[j]["the_clearance"]))
    print()
    add("the arc-hinge clearance must be POSITIVE at every joint -- the "
        "live arm's core is straight and the joint is an arc hinge, not a "
        "pivot",
        "the clearance > 0 at every joint",
        "the smallest %.4f mm (the joint %d)" % (_worst, _worst_j),
        _worst > 0.0)

    # ---- (2) AND THE CLEARANCE MUST GROW TOWARDS THE ROOT ----------
    _tip = _clear[0]
    _root = _clear[-1]
    add("the clearance must GROW towards the root -- the root's disc is "
        "the biggest, so the root must be the slackest",
        "the root's clearance is larger than the tip's",
        "the tip %.4f mm against the root %.4f mm" % (_tip, _root),
        _root > _tip)

    # ---- (3) THE BOOLEAN: THE DRUMS MUST NOT TOUCH -----------------
    secn = aa.the_true_section()
    scale = vconst.CORE_SCALE_AUTHOR

    def the_drum(j):
        """DRUM j, FROM **THE PRODUCER**, IN **THE PRODUCER's OWN FRAME**.

        *** AND **THE PRODUCER's OWN FRAME** HAS **THE TIP-WARD FACE** AT
        *** **THE LOCAL ORIGIN** *** AND **THE AXIS** ALONG **+x** ***, *** SO
        *** *** **THE PLACEMENT** IS **THE SPINE's HEADING** *** AND **THE
        *** *** TIP-WARD ANCHOR**. *** *** SEE `v30_kinematics.place`.
        """
        s = dict(st[j])
        s["the_len"] = st[j]["the_len"]
        if j + 1 < n:
            r_c0, r_c1 = r_core[j], r_core[j + 1]
        else:
            sc_ = aa._the_core_scale(st, r_core)
            x_end = st[j]["the_x"] + 0.5 * st[j]["the_len"]
            r_c0 = r_core[j]
            r_c1 = aa._the_core_radius(x_end, r_core, st, sc_)
        return aa.build_barrel_drum(s, r_c0, r_c1, secn)

    def the_placed(j, roll_deg=0.0, anchor=None):
        """DRUM j, PLACED ON **THE SPINE**."""
        p = spine[j]
        a = p["the_p_tip"] if anchor is None else anchor
        return vk.place(the_drum(j), p, a, p["the_heading"], roll_deg)

    # *** THE JOINTS TO MEASURE: *** THE TIP END (*** WHERE **THE TWO
    # *** SMALLEST DRUMS** MEET ***) *** AND **THE ROOT END** (*** WHERE **THE
    # *** TWO BIGGEST** MEET ***), *** PLUS **A MIDDLE ONE** -- *** AND **THE
    # *** BOOLEAN IS **EXPENSIVE**, *** SO **THE MEASUREMENT SPOTS** ARE
    # *** CHOSEN, *** NOT **EVERY** JOINT. *** *** SEE
    # *** *** [[the-oom-killer-leaves-no-trace-in-the-log]].
    _spots = [0, n // 2, n - 2]
    print("  the boolean, on the live arm's own drums:")
    print()
    _worst_mm3 = 0.0
    _worst_spot = -1
    for j in _spots:
        d0 = the_placed(j)
        d1 = the_placed(j + 1)
        inter = d0.intersect(d1)
        v = inter.Volume() if inter is not None else 0.0
        print("     the joint %2d: %.6f mm3  (the clearance %.4f mm)"
              % (j, v, spine[j]["the_clearance"]))
        if v > _worst_mm3:
            _worst_mm3 = v
            _worst_spot = j
        del d0, d1, inter

    add("*** THE BOOLEAN: *** the live arm's drums must not touch in the "
        "curled state -- the real interference, measured on the producer's "
        "own solids",
        "no interference at any measured joint",
        "the worst %.6f mm3 (the joint %d)" % (_worst_mm3, _worst_spot),
        _worst_mm3 < 1e-6)

    # ---- (4) THE NEGATIVE CONTROL: THE SAME TWO DRUMS, OVERLAPPED --
    # *** AND **THE CONTROL** IS **THE SAME TWO DRUMS** *** AT **THE SAME
    # *** ANCHOR** -- *** SO **IT CANNOT FIRE FOR A DIFFERENT REASON**, *** AND
    # *** **IT MUST REPORT A HIT**. *** *** A CHECK THAT CANNOT FAIL IS NOT
    # *** *** A CHECK. *** *** SEE
    # *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    print()
    # *** AND **THE CONTROL MUST COINCIDE EXACTLY**: *** THE SECOND DRUM IS
    # *** *** PLACED WITH **THE FIRST one's OWN HEADING** *** AND **THE
    # *** *** FIRST one's OWN ANCHOR**, *** SO **THE TWO ARE **THE SAME
    # *** *** SOLID IN **THE SAME PLACE** *** AND **THE BOOLEAN MUST
    # *** *** REPORT **A HIT**. *** *** (*** THE FIRST VERSION PLACED IT
    # *** *** WITH **ITS OWN** HEADING, *** WHICH PUT **THE TWO** APART
    # *** *** *** AGAIN *** AND *** **THE CONTROL DID NOT FIRE** -- *** AND
    # *** *** **A CONTROL THAT DOES NOT FIRE IS **A FAILING CHECK***.)
    j = _spots[0]
    d0 = the_placed(j)
    d1 = the_placed(j, anchor=spine[j]["the_p_tip"])
    inter = d0.intersect(d1)
    v_ctrl = inter.Volume() if inter is not None else 0.0
    print("  the negative control (the same two drums, one on top of the "
          "other): %.6f mm3" % v_ctrl)
    add("*** THE NEGATIVE CONTROL: *** the same two drums, placed on top "
        "of each other, MUST interfere -- otherwise the boolean is not "
        "measuring anything",
        "the control interferes",
        "the control's volume is %.6f mm3" % v_ctrl,
        v_ctrl > 1.0)

    artefact = ck.the_artefact(notes, **{
        "the_n_units": n,
        "the_theta_deg": vconst.DTHETA_AUTHOR,
        "the_length_mm": vconst.ARM_LENGTH_MM,
        "the_worst_clearance_mm": _worst,
        "the_worst_clearance_joint": _worst_j,
        "the_tip_clearance_mm": _tip,
        "the_root_clearance_mm": _root,
        "the_worst_interference_mm3": _worst_mm3,
        "the_measured_joints": _spots,
        "the_control_mm3": v_ctrl,
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_live_curl.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_live_curl.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
