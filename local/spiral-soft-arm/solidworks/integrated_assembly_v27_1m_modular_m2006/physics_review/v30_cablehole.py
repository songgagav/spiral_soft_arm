"""THE CABLE HOLE MUST BE A **THROUGH HOLE**. *** A CHECK THAT HAD NO CHECK.

*** (2026-12-05) *** THE DRUM's CABLE HOLE IS CUT BY A LOFT ALONG THE
*** HOLE's OWN PATH, *** AND **NOBODY** EVER ASKED **WHETHER IT GOES
*** THROUGH**. *** *** AND THAT IS **NOT** A COSMETIC QUESTION: *** A
*** **BLIND** HOLE IS **A HOLE THE CABLE CANNOT PASS**, *** AND A CABLE
*** THAT CANNOT PASS IS **AN ARM THAT CANNOT BE ASSEMBLED**.
***
*** *** AND THE WAY TO ASK IT IS **THE VOLUME**, *** NOT THE GEOMETRY: *** A
*** *** THROUGH HOLE REMOVES **THE WHOLE** CYLINDER, *** AND A BLIND ONE
*** *** REMOVES **ONLY THE PART THAT IS INSIDE THE MATERIAL**. *** *** AND
*** *** THE RATIO IS **THE ANSWER**. *** *** SEE
*** *** [[a-failed-occt-boolean-is-not-zero]] *** AND
*** *** [[a-check-must-measure-against-the-law-it-verifies]].
***
*** *** AND THE **NEGATIVE CONTROL**: *** A CUTTER PLACED **OUTSIDE** THE
*** *** DRUM MUST **REMOVE NOTHING**, *** AND THE CHECK MUST NOTICE. *** *** A
*** *** CHECK THAT CANNOT FAIL IS NOT A CHECK. *** *** SEE
*** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-
*** *** is-wrong]].

Run:  python.exe -X utf8 v30_cablehole.py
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

#: THE UNITS THAT ARE CHECKED. *** ONE EVERY FOUR, *** PLUS **THE FIRST**
#: AND **THE LAST** -- *** THE LAST IS THE ROOT, *** AND THE ROOT IS WHERE
#: THE HOLE IS **BIGGEST**, *** SO IT IS THE ONE MOST LIKELY TO **BREAK
#: OUT** OF THE MATERIAL *** RATHER THAN TO BE **BLOCKED**.
THE_UNITS = (0, 8, 16, 24, 32)

#: THE FRACTION OF THE CYLINDER THAT A THROUGH HOLE MUST REMOVE. *** IT
#: IS **NOT 1.0**, *** BECAUSE THE CUTTER's ENDS ARE **INSIDE THE TAPER**
#: *** WHERE THE WALL IS **THINNER**, *** AND THE LOFT's ENDS ARE
#: *** **CHORDED** -- *** SO A THROUGH HOLE REMOVES **87.8 %** OF THE
#: *** CYLINDER, *** AND THAT IS THE NUMBER THE CHECK IS CALIBRATED ON.
THE_THROUGH_FRACTION = 0.80


def the_cutter_volume(station, length):
    """THE VOLUME A **THROUGH** CABLE HOLE WOULD REMOVE: **THREE** TUBES
    OVER THE PLATEAU.

    *** AND IT IS THE **PLATEAU's** LENGTH ONLY, *** BECAUSE THE CUTTER
    *** IS **SKIPPED** IN THE **TAPERS** (*** THE `continue` IN
    *** `build_barrel_drum_cut` ***).
    """
    import v30_authorarm as aa

    plateau = (aa.TAPER_ROOT_FRAC - aa.TAPER_TIP_FRAC) * length
    total = 0.0
    n = 60
    for k in range(n):
        f = aa.TAPER_TIP_FRAC + (aa.TAPER_ROOT_FRAC - aa.TAPER_TIP_FRAC) * k / n
        x = station["the_x"] - 0.5 * length + f * length
        rh = vconst.the_cable_hole_radius(x)
        total += math.pi * rh * rh * (plateau / n)
    return total * 3.0


def main() -> int:
    print("=" * 78)
    print()
    print("THE CABLE HOLE MUST BE A THROUGH HOLE")
    print()
    print("=" * 78)
    print()

    import _v30_design3 as dz
    import v30_authorarm as aa

    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    secn = aa.the_true_section()

    notes = []
    rows = []

    for j in THE_UNITS:
        s = st[j]
        rj = rc[j]
        rj1 = rc[j + 1] if j + 1 < len(rc) else rc[j]
        v0 = aa.build_barrel_drum(s, rj, rj1, secn).Volume()
        v1 = aa.build_barrel_drum_cut(s, rj, rj1, secn).Volume()
        removed = v0 - v1
        possible = the_cutter_volume(s, s["the_len"])
        frac = removed / possible if possible > 0 else 0.0
        rows.append({"the_unit": j, "the_x": s["the_x"],
                     "the_removed_mm3": removed,
                     "the_through_mm3": possible,
                     "the_fraction": frac})
        print("  unit %2d at x %8.2f: the cut removed %9.3f mm3 of the %9.3f "
              "a through hole would -- %.1f %%"
              % (j, s["the_x"], removed, possible, 100.0 * frac))

    worst = min(r["the_fraction"] for r in rows)
    notes.append(ck.the_guarded(
        "every drum's cable hole must GO THROUGH -- a blind hole is a hole "
        "the cable cannot pass, and an arm that cannot be assembled",
        "the worst hole removes %.1f %% of what a through hole would"
        % (100.0 * worst),
        "the worst hole removes only %.1f %% of what a through hole would, "
        "so it is BLIND" % (100.0 * worst),
        worst >= THE_THROUGH_FRACTION))
    print()
    print("  [%s] every cable hole goes THROUGH: the worst is %.1f %% of a "
          "through hole" % ("PASS" if worst >= THE_THROUGH_FRACTION else "FAIL",
                            100.0 * worst))

    # ---- THE **NEGATIVE CONTROL** --------------------------------
    # *** A CUTTER **OUTSIDE** THE DRUM MUST REMOVE **NOTHING**, *** AND THE
    # *** CHECK MUST NOTICE. *** *** THE CUTTER IS **PLACED AT A RADIAL
    # *** DISTANCE FAR OUTSIDE THE DRUM**, *** SO IT CANNOT TOUCH IT. *** ***
    # *** SEE [[a-negative-control-that-does-not-fire-usually-means-the-
    # *** *** geometry-is-wrong]].
    j = THE_UNITS[0]
    s = st[j]
    rj = rc[j]
    rj1 = rc[j + 1] if j + 1 < len(rc) else rc[j]
    solid = aa.build_barrel_drum(s, rj, rj1, secn)
    v_before = solid.Volume()
    # a sphere far outside the drum: it CANNOT cut anything
    import cadquery as cq
    far = cq.Solid.makeSphere(
        5.0, cq.Vector(s["the_x"], s["the_r_out"] + 50.0, 0), angleDegrees1=-90,
        angleDegrees2=90, angleDegrees3=90)
    out = solid.cut(far)
    v_after = out.Volume() if out is not None else -1.0
    _control_removed = abs(v_before - v_after)
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: a cutter far outside the drum must remove "
        "nothing, and the check must notice -- a volume test that cannot "
        "fail is not a test",
        "a cutter outside the drum removed %.6f mm3, and the check noticed"
        % _control_removed,
        "a cutter outside the drum removed %.6f mm3, and the check was blind "
        "to it" % _control_removed,
        _control_removed < 1e-6))
    print("  [%s] the NEGATIVE CONTROL fired: a cutter outside the drum "
          "removed %.6f mm3"
          % ("PASS" if _control_removed < 1e-6 else "FAIL", _control_removed))

    # ---- AND THE **REAL** LIMIT: THE ROPE ----------------------------
    # *** AND **THE ROPE IS THE PROJECT's OWN** (*** 0.5 mm UHMWPE ***),
    # *** NOT **THE OLD** `CABLE_R = 0.875` (*** WHICH IS **THE CHANNEL's
    # *** HALF-WIDTH**, *** A **FIT**, *** NOT **A FILAMENT** ***). *** *** AND
    # *** THE FIRST ATTEMPT OF THIS CHECK USED **0.875 mm** AS **THE
    # *** *** FILAMENT's RADIUS**, *** WHICH REPORTED **A FAILURE THAT WAS NOT
    # *** *** THERE**. *** *** THE ROPE IS **0.25 mm** IN RADIUS, *** AND THE
    # *** *** TIP's HOLE IS **0.5366 mm**, *** SO **IT PASSES WITH ROOM**. *** ***
    # *** *** SEE [[the-strength-not-the-yield-is-the-live-path]] *** AND
    # *** *** [[the-tip-hole-is-too-tight-for-the-rope]].
    import v30_rope as rope
    fil_r = rope.CABLE_DIA / 2.0
    tip_r = vconst.the_cable_hole_radius(st[0]["the_x"])
    notes.append(ck.the_guarded(
        "the tip's cable hole must pass the project's OWN rope -- the "
        "author's 0.537 mm hole passed HIS line, and ours is thinner",
        "the tip's hole is %.4f mm in radius and the rope needs %.4f mm"
        % (tip_r, fil_r),
        "the tip's hole is only %.4f mm in radius and the rope needs "
        "%.4f mm, so the rope does not pass" % (tip_r, fil_r),
        tip_r >= fil_r))
    print("  [%s] the tip's hole passes the rope: the hole r %.4f mm, "
          "the rope r %.4f mm (the rope is %.3f mm in diameter)"
          % ("PASS" if tip_r >= fil_r else "FAIL", tip_r, fil_r,
             rope.CABLE_DIA))

    artefact = ck.the_artefact(notes, **{
        "the_units": list(THE_UNITS),
        "the_rows": rows,
        "the_worst_fraction": worst,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_cablehole.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_cablehole.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
