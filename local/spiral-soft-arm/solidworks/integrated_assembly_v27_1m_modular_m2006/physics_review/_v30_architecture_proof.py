"""THE THREE DEMANDS, AND WHY THEY CANNOT ALL HOLD AT ONCE.

*** (2026-12-04) *** THIS MODULE PROVES A CONTRADICTION IN THE V30's
*** DRUM ARCHITECTURE. *** *** IT IS NOT A CHECK THAT CAN PASS: *** IT
*** IS A PROOF THAT THE ARCHITECTURE HAS TO CHANGE. *** *** SEE
*** [[the-three-demands-cannot-all-hold-at-once]].

*** THE THREE DEMANDS ON ONE DRUM. *** Let `r_core` be the elastic
*** core's radius, `r_c` the cable channel's axis radius (WHICH IS ALSO
*** THE MOMENT ARM), `r_h` the channel's hole radius, `prof` the drum's
*** outer profile radius, and `sag` the core's departure from the drum's
*** axis.
***
***   (1) **THE CORE BENDS INSIDE THE DRUM.** *** The core is a curve
***       and the drum is a barrel, so the core leaves the drum's axis:
***       `sag = R·(1 − cos a1)`. *** AND THE CORE'S RADIUS LAW NEEDS
***       THIS: *** the free span is `R·Θ`, *** and if the bend were all
***       in the gaps the free span would collapse.
***
***   (2) **THE CHANNEL IS AT `r_c` FROM THE **CORE's** CENTRELINE.** ***
***       Because `r_c` IS the moment arm, *** and every core radius and
***       every stress in the whole design is sized from it. *** THIS IS
***       NOT NEGOTIABLE: *** move the channel and the moment changes.
***
***   (3) **THE DRUM's OUTER SURFACE IS AT `prof` FROM THE DRUM's AXIS.**
***       This is the layout's own profile law, *** and the joint's gap
***       law is sized on it: *** `g = 2·r_face·tan(Θ/2)`.

*** AND (1) + (2) + (3) ARE MUTUALLY INCOMPATIBLE. *** From (1) and
*** (2), *** the channel's distance from the DRUM's AXIS is `sag + r_c`.
*** From (3), *** the channel must be inside the section: ***
***
***     sag + r_c + r_h  ≤  prof
***
*** AND IT IS NOT. *** Measured at the drum 28: 71.2966 mm needed
*** against 49.2022 mm available — *** short by 22.0944 mm.

*** AND THE THREE WAYS OUT, EACH MEASURED: ***
***
***   (A) **RELOCATE THE CHANNEL** (break (2)): *** the channel moves in
***       towards the drum's axis, so the moment arm shrinks, so every
***       core radius and every stress changes. *** *** THE DESIGN'S
***       WHOLE STRENGTH BASIS MOVES. *** AND THE CHANNEL MUST STILL
***       CLEAR THE BORE, WHICH IS ON THE CORE, *** so it cannot go
***       below `r_core + r_h`.
***
***   (B) **STRAIGHTEN THE CORE IN THE DRUM** (break (1)): *** `a1 = 0`
***       and the bend moves entirely into the gaps. *** *** MEASURED:
***       THE FREE SPAN COLLAPSES FROM 20.53 mm TO 5.20 mm AT THE TIP,
***       THE CORE's RADIUS RISES BY 4^(1/4) = 1.414×, *** AND THE
***       STRESS RISES BY **2.00×** — *** because `σ ∝ M·r^-2` and
***       `r ∝ (M·l_free)^0.25`. *** *** THE DESIGN's MARGIN DIES.
***
***   (C) **CENTRE THE SECTION ON THE CORE** (break (3)): *** the drum's
***       outer surface is then at `prof` from the **CORE**, not from the
***       drum's axis. *** *** MEASURED: THE DRUM BECOMES **24.0086 mm
***       FATTER** AT THE DRUM 28, *** AND THE JOINT's GAP LAW, WHICH IS
***       SIZED ON THE FACE, *** NO LONGER HOLDS. *** *** THIS IS WHAT
***       `_v30_curved_drum.py` DOES, *** AND IT IS WHY THE CURVED DRUM
***       IS **NOT YET** A CORRECT ANSWER.

*** SO THE AUTHOR's ARCHITECTURE IS THE ONLY ONE THAT AVOIDS ALL THREE
*** BREAKAGES: *** ONE CONTINUOUS BODY, *** THE CORE MERGED INTO THE
*** SECTION, *** NO BORE, *** NO DISCRETE DRUMS, *** NO GAPS. *** SEE
*** [[spirobs-author-arm-is-one-solid-tpu-piece]] AND
*** [[the-v30-drum-must-be-curved-and-the-authors-units-are]].

*** AND THE NEGATIVE CONTROL: *** IF THE CONTRADICTION WERE A
*** MEASUREMENT ARTEFACT, *** then RELAXING ONE DEMAND WOULD NOT CLOSE
*** IT. *** *** IT DOES. *** SEE
*** [[a-zero-interference-needs-a-negative-control]].
"""

import sys
import math
import json
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm
import v30_layout as vl
import v30_spine as vs
import v30_check as ck

OUT = HERE / "_v30_architecture.json"


def the_rows(lay=None, spine=None):
    """The three demands, and the contradiction, at every drum."""
    if lay is None:
        lay = vl.the_layout()
    if spine is None:
        spine = vs.Spine(lay)
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j >= len(spine.spans):
            # *** THE ROOT DRUM IS RIGID: *** no span, no bend, no sag,
            # *** so the contradiction does not arise there.
            continue
        sp = spine.spans[j]
        R, a1 = sp["R"], sp["a1"]
        sag = R * (1.0 - math.cos(a1))
        x = u.x_start + 0.5 * u.length
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        prof = u.outer_radius(0.5 * u.length)
        # *** (1) + (2) AGAINST (3): *** THE CHANNEL's DISTANCE FROM THE
        # *** DRUM's AXIS, AGAINST THE SECTION's RADIUS.
        need = sag + r_c + r_h
        short = need - prof
        # *** (C): THE DRUM CENTRED ON THE CORE, *** AND HOW MUCH
        # *** FATTER IT GETS.
        fat = sag
        # *** (B): THE FREE SPAN IF THE BEND MOVED TO THE GAPS, *** AND
        # *** THE STRESS MULTIPLIER THAT FOLLOWS.
        th = math.radians(lay.dtheta_deg)
        gap = lay.unit(j + 1).x_start - (u.x_start + u.length)
        R_gap = gap / max(1e-9, math.sin(th))
        l_free_now = R * th
        l_free_gap = R_gap * th
        # *** `σ ∝ M·r^-2` AND `r ∝ (M·l_free)^0.25`, *** SO
        # *** `σ ∝ l_free^-0.5`. *** THE RATIO IS THE ROOT.
        stress_ratio = math.sqrt(l_free_now / max(1e-12, l_free_gap))
        rows.append({
            "the_joint": j,
            "the_sag_mm": sag,
            "the_channel_axis_mm": r_c,
            "the_channel_radius_mm": r_h,
            "the_profile_mm": prof,
            "the_need_mm": need,
            "the_shortfall_mm": short,
            "the_contradiction": short > 0.0,
            "the_drum_fatter_if_centred_on_the_core_mm": fat,
            "the_free_span_now_mm": l_free_now,
            "the_free_span_if_the_bend_moved_to_the_gaps_mm": l_free_gap,
            "the_stress_multiplier_if_the_bend_moved_to_the_gaps": stress_ratio,
        })
    return rows


def the_negative_control(lay=None, spine=None):
    """THE CONTROL: RELAXING ONE DEMAND MUST CLOSE THE CONTRADICTION.

    *** IF IT DID NOT, *** THE CONTRADICTION WOULD BE A MEASUREMENT
    *** ARTEFACT RATHER THAN A REAL CONFLICT. *** *** SEE
    *** [[a-zero-interference-needs-a-negative-control]].
    """
    if lay is None:
        lay = vl.the_layout()
    rows = the_rows(lay, spine)
    bad = [r for r in rows if r["the_contradiction"]]
    if not bad:
        return {"the_n_contradicting": 0, "the_ok": True,
                "the_note": "there is no contradiction to relax"}
    j = bad[-1]["the_joint"]
    r = bad[-1]
    # *** RELAX (3): THE DRUM CENTRED ON THE CORE. *** THEN THE CHANNEL
    # *** IS AT `r_c` FROM THE **CORE**, *** AND THE SECTION IS AROUND
    # *** THE CORE, *** SO THE CHANNEL FITS BY CONSTRUCTION.
    closed_by_core = (r["the_need_mm"] - r["the_sag_mm"]) - r["the_profile_mm"]
    # *** RELAX (1): THE CORE STRAIGHT IN THE DRUM. *** THEN THE SAG IS
    # *** ZERO, *** AND THE CHANNEL FITS IF `r_c + r_h ≤ prof`.
    closed_by_straight = (r["the_channel_axis_mm"]
                          + r["the_channel_radius_mm"]) - r["the_profile_mm"]
    return {
        "the_joint": j,
        "the_n_contradicting": len(bad),
        "the_shortfall_mm": r["the_shortfall_mm"],
        "the_closed_by_centring_on_the_core_mm": closed_by_core,
        "the_closed_by_straightening_the_core_mm": closed_by_straight,
        "the_ok": (closed_by_core < 0.0 and closed_by_straight < 0.0),
    }


def the_self_check(lay=None) -> int:
    lay = lay or vl.the_layout()
    spine = vs.Spine(lay)
    rows = the_rows(lay, spine)
    ctrl = the_negative_control(lay, spine)
    bad = [r for r in rows if r["the_contradiction"]]
    print()
    print("  THE THREE DEMANDS, AND THE CONTRADICTION")
    print()
    print("     %-5s %10s %10s %10s %12s %12s %10s"
          % ("drum", "the sag", "r_c", "r_h", "the need", "the profile",
             "the verdict"))
    print()
    for r in rows:
        if r["the_joint"] % 6 and r["the_joint"] != rows[-1]["the_joint"]:
            continue
        print("     %-5d %10.4f %10.4f %10.4f %12.4f %12.4f %10s"
              % (r["the_joint"], r["the_sag_mm"], r["the_channel_axis_mm"],
                 r["the_channel_radius_mm"], r["the_need_mm"],
                 r["the_profile_mm"],
                 "SHORT %.4f" % r["the_shortfall_mm"]
                 if r["the_contradiction"] else "ok"))
    print()
    print("     %d of %d drums carry the contradiction (the root drum is "
          "rigid and has no span)" % (len(bad), len(rows)))
    print()
    print("     THE THREE WAYS OUT, MEASURED:")
    print("       (A) RELOCATE THE CHANNEL: the moment arm changes, so "
          "every core radius")
    print("           and every stress changes -- the design's strength "
          "basis moves.")
    print("       (B) STRAIGHTEN THE CORE IN THE DRUM: the free span "
          "falls from")
    print("           %.2f mm to %.2f mm at the drum %d, and the stress "
          "rises %.3fx."
          % (rows[-1]["the_free_span_now_mm"],
             rows[-1]["the_free_span_if_the_bend_moved_to_the_gaps_mm"],
             rows[-1]["the_joint"],
             rows[-1]["the_stress_multiplier_if_the_bend_moved_to_the_gaps"]))
    print("       (C) CENTRE THE SECTION ON THE CORE: the drum becomes "
          "%.4f mm fatter"
          % rows[-1]["the_drum_fatter_if_centred_on_the_core_mm"])
    print("           at the drum %d, and the joint's gap law, which is "
          "sized on the" % rows[-1]["the_joint"])
    print("           face, no longer holds.")
    print()
    print("     THE NEGATIVE CONTROL: relaxing one demand must close the "
          "contradiction.")
    print("       centred on the core: %+.4f mm (must be < 0)"
          % ctrl["the_closed_by_centring_on_the_core_mm"])
    print("       the core straight:    %+.4f mm (must be < 0)"
          % ctrl["the_closed_by_straightening_the_core_mm"])
    print()
    n_fail = 0 if ctrl["the_ok"] else 1
    print("     the contradiction is PROVED: %s"
          % ("yes, %d drums" % len(bad) if bad else "NO -- and the control "
             "says it should be there"))
    return n_fail


def main():
    n_fail = the_self_check()
    lay = vl.the_layout()
    spine = vs.Spine(lay)
    rows = the_rows(lay, spine)
    ctrl = the_negative_control(lay, spine)
    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the NEGATIVE CONTROL: relaxing one of the three "
                         "demands must close the contradiction",
        "both relaxations close it",
        "%+.4f mm and %+.4f mm"
                         % (ctrl["the_closed_by_centring_on_the_core_mm"],
                            ctrl["the_closed_by_straightening_the_core_mm"]),
        None, None),
],
        "the_rows": rows,
        "the_control": ctrl,
    }
    ck.the_tally(artefact)
    OUT.write_text(json.dumps(artefact, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("  wrote %s" % OUT.name)
    return n_fail


if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
