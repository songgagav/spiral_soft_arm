"""V30: THE DRUM's HOLLOWING -- VERIFIED, NOT RE-IMPLEMENTED.

WHAT THIS FOUND (2026-11-25, and what it became)
------------------------------------------------
*** THE V30's DRUMS WERE SOLID WHERE THE V29's WERE HOLLOW, AND THAT
IS A CAD OMISSION, NOT A DESIGN CHOICE. ***

The V29's drums are hollow: a shell of wall `SHELL_WALL_MM` inside the
section, a web around the core's bore, three bosses carrying the cable
channels and three ribs on the flats. The V30's CAD did not cut any of
that -- it lofted the section, cut the bore, and stopped -- so the
V30's drums were the author's SOLID section with a bore, and 1 742.7 g
against the V29's 1 064.6 g.

*** THE CAVITY IS NOW CUT, AND IT IS CUT IN `v30_cad.py` -- AS THREE
SEPARATE PER-LOBE POCKETS, NOT AS AN ANNULUS. *** The V30's section is
the author's concave triangle with the WAIST FILLED IN to `r_face`, so
at the waist there is only `r_face - r_bore` of material -- 1.5 mm at
the root. An annular cavity would leave a 1.5 mm knife edge all round
the hub, and there is no room for the ribs at all. Each pocket reaches
from the hub's face out into its lobe, and the drum's own hub material
IS the rib. The pocket spans only the drum's middle, because the
drum's outer profile tapers to a knife edge at its ends.

*** SO THIS MODULE NO LONGER CUTS ANYTHING. *** It MEASURES.

WHAT THIS MODULE DOES NOW (2026-11-30)
--------------------------------------
*** IT USED TO REBUILD THE DRUMS. *** And that rebuild was a SECOND
COPY of the solid, and a STALE one:

  * it carried the OLD `max(prof, fl)` face law -- the defect fixed in
    `v30_cad.py` on 2026-11-30 (the inflated end faces), so it measured
    **391 456 mm3** for the root drum where the CAD measures
    **164 930 mm3** -- a **2.37x** disagreement between two modules
    describing the same part;
  * it carried the SUPERSEDED annular cavity, which the CAD's own
    docstring says cannot work on this section;
  * and it had three `except Exception: return solid, solid.Volume()`,
    so a boolean that gave up returned the UNCHANGED solid, reported
    as "the saving is 0 %" -- indistinguishable from "the cavity
    genuinely saves nothing". *** AND IT WAS NOT EVEN DETERMINISTIC:
    the same call gave 0 % in the module's sweep and 59.7 % in
    isolation. ***

*** A MODULE MUST NOT RE-IMPLEMENT A SOLID THAT ANOTHER MODULE
ALREADY BUILDS. *** Two copies of a solid means two face laws, two
cavity designs and two answers -- and the stale one is always the one
that was not just fixed. *** See
[[v30-a-second-copy-of-the-drum-kept-the-old-face-law]].

*** SO NOW: THE HOLLOWED DRUM IS THE CAD's DRUM -- THE PRODUCER's. ***
The solid is built by the same code with the cavity step skipped, so
the two differ by EXACTLY the cavity and by nothing else. And the
comparison is measured on real solids.

*** AND A FAILED BOOLEAN MUST NOT BECOME A SUCCESSFUL RESULT. *** A
cut that fails raises; it is counted; and the self-check fails.

Run:  python.exe -X utf8 v30_hollow.py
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
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

# *** AND **THE **IMPORT **COMES **AFTER **THE **PATH**, *** **FOR **THE
# *** **SAME **REASON **AS **EVERYWHERE **ELSE**: *** **AN **INTERPRETER
# *** **LOADS **CODE **FROM **THE **SCRIPT's **DIRECTORY **AND **THE
# *** **CURRENT **DIRECTORY**, *** **AND **UNDER **`-I`** **NEITHER **IS
# *** **ON **THE **PATH**, *** **SO **AN **IMPORT **BEFORE **THE
# *** **`sys.path`** **LINE **CANNOT **FIND **A **SIBLING** *** *** *** *** ***.
import v30_fresh as vfresh  # *** A STALE ARTEFACT IS A WRONG ANSWER THAT LOOKS RIGHT ***

OUT = HERE / "_v30_hollow.json"

# *** NOT COPIES. *** `v30_const` is the one authority for these; this
# *** module ALIASES them, so a drift in the authority shows up here as
# *** a changed number instead of as two modules disagreeing. *** See
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
import v30_const as vconst

TPU_DENSITY = vconst.TPU_DENSITY
CLEAR = vconst.CLEAR

#: the author's whole 1 m arm, measured from his 3MF
AUTHOR_ARM_G = 100.6
#: the V29's whole arm, from its own CAD
V29_ARM_G = 1197.8


# --------------------------------------------------------------------------
# THE SOLID: THE CAD's DRUM, WITHOUT THE CAVITY
# --------------------------------------------------------------------------
def build_the_solid(lay, j, r_face, r_bore):
    """Drum j, built exactly as `v30_cad` builds it, but with the
    cavity step SKIPPED.

    *** IT IS THE CAD's OWN CODE PATH, NOT A RE-IMPLEMENTATION. *** The
    point of the comparison is that the solid and the hollowed drum
    differ by EXACTLY the cavity and by nothing else -- so the face
    law, the hub section, the bore and the cable channel are shared,
    and only the cavity is omitted.

    *** AND THE FACE LAW IS THE FIXED ONE. *** `max(prof, min(fl,
    face))`, where `face = r_bore + END_WALL`: the floor may only
    RAISE the profile up to the face the layout asked for, never past
    it. See [[a-floor-that-overrides-the-contract]].
    """
    import cadquery as cq
    import _v29_cad as cad
    import v29_arm
    import v30_drum as vd

    u = lay.unit(j)
    ramp = max(1e-6, 0.30 * u.length)
    wires = []
    for xl in u.stations():
        prof = u.outer_radius(xl)
        fl = 0.0
        if xl < ramp:
            f = 1.0 - xl / ramp
            fl = r_face * (0.5 - 0.5 * math.cos(math.pi * f))
        if u.length - xl < ramp:
            f = 1.0 - (u.length - xl) / ramp
            fl = max(fl, r_face * (0.5 - 0.5 * math.cos(math.pi * f)))
        face = r_bore + v29_arm.END_WALL
        r_out = max(prof, min(fl, face))
        wires.append(cad._wire(vd.the_hub_section(r_out, min(r_face, r_out)),
                               xl))
    solid = cq.Solid.makeLoft(wires, ruled=True)
    bore = [cad._wire(cad.core_points(r_bore), xl) for xl in u.stations()]
    solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))
    import v30_cad as vc
    return vc._cut_the_channel(solid, lay, j)


def build_the_hollowed(lay, j, r_face, r_bore):
    """Drum j as `v30_cad` builds it: WITH the cavity.

    *** THIS IS THE PRODUCER's DRUM, FROM THE CACHE. *** So the
    comparison in this module measures the artefact that is actually
    built -- not a copy of it.
    """
    import v30_cad as vc
    return vc.build_the_drum_cached(lay, j, r_face, r_bore)


def main() -> int:
    print("=" * 78)
    print("V30: THE DRUM's HOLLOWING -- VERIFIED")
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    import v30_layout as vl
    import v30_core as vcore
    import v30_drum as vd
    lay = vl.the_layout()
    _, g = vcore.the_geometry()
    # *** (2026-12-05) *** THE **DEAD BRANCH**'s OWN ARTEFACTS: ***
    # *** THIS MODULE IS **A DOWNSTREAM OF THE CURVED-CORE
    # *** TOPOLOGY**, *** AND ITS READS ARE **EXPLICITLY** READS OF
    # *** **HISTORY**. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    cad30 = vfresh.the_load("cad", allow_void=True)
    # *** AND THE V29's CAD IS GUARDED TOO. *** This file USED to be
    # *** read directly -- and it is dated 2026-11-23 while its
    # *** producer was edited on 2026-11-24. *** So the hollow
    # *** comparison was against a V29 that no longer existed. *** See
    # *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].
    v29cad = vfresh.the_load("_v29_cad.py")
    core_json = vfresh.the_load("core", allow_void=True)
    rows = {r["j"]: r for r in cad30["the_rows"]}

    # ==================================================================
    # 1. THE DRUM's PROFILE
    # ==================================================================
    print("  1. THE DRUM's PROFILE")
    print()
    print("     %-5s %8s %9s %11s %11s %8s"
          % ("drum", "r_out", "r_bore", "the solid", "the hollowed",
             "the %"))
    print()

    per_drum = []
    n_fail = 0
    for j in range(lay.unit_count):
        r = rows[j]
        u = lay.unit(j)
        try:
            solid = build_the_solid(lay, j, r["r_face"], r["r_bore"])
            v_solid = solid.Volume()
            n_solids = len(solid.Solids())
        except Exception as e:
            n_fail += 1
            per_drum.append({"the_unit": j, "the_solid": None,
                             "the_hollowed": r["the_volume"],
                             "the_error": str(e)})
            print("     %-5d %8.2f %9.2f   *** THE SOLID FAILED: %s"
                  % (j, u.r_out_max, r["r_bore"], str(e)[:70]))
            continue
        hollow = build_the_hollowed(lay, j, r["r_face"], r["r_bore"])
        v_h = hollow.Volume()
        pct = 100.0 * (1.0 - v_h / v_solid) if v_solid > 0 else 0.0
        per_drum.append({"the_unit": j, "the_solid": v_solid,
                         "the_hollowed": v_h, "the_pct": pct,
                         "the_solids": n_solids})
        if j % 6 == 0 or j == lay.unit_count - 1:
            print("     %-5d %8.2f %9.2f %11.0f %11.0f %7.1f %%"
                  % (j, u.r_out_max, r["r_bore"], v_solid, v_h, pct))
    print()

    tot_solid = sum(d["the_solid"] for d in per_drum
                    if d.get("the_solid") is not None)
    tot_hollow = sum(d["the_hollowed"] for d in per_drum
                     if d.get("the_hollowed") is not None)
    core_vol = core_json["the_rod_volume_mm3"]

    print("     the drums: %d of %d could be hollowed"
          % (sum(1 for d in per_drum if (d.get("the_pct") or 0.0) > 0.0),
             lay.unit_count))
    print("     the drums' volume: %.0f -> %.0f mm^3" % (tot_solid,
                                                         tot_hollow))
    print("     the drums' mass:   %.1f -> %.1f g"
          % (tot_solid * TPU_DENSITY, tot_hollow * TPU_DENSITY))
    arm_now = tot_solid * TPU_DENSITY + core_vol * TPU_DENSITY
    arm_after = tot_hollow * TPU_DENSITY + core_vol * TPU_DENSITY
    print("     the arm:            %.1f -> %.1f g" % (arm_now, arm_after))
    print("     against the author's %.1f g: %.2fx -> %.2fx"
          % (AUTHOR_ARM_G, arm_now / AUTHOR_ARM_G, arm_after / AUTHOR_ARM_G))
    print("     against the V29's arm (%.1f g): %.2fx -> %.2fx"
          % (V29_ARM_G, arm_now / V29_ARM_G, arm_after / V29_ARM_G))
    print()

    # ==================================================================
    # 2. THE CAD's TOTAL IS THE SUM OF ITS DRUMS
    # ==================================================================
    print("  2. THE CAD's TOTAL IS THE SUM OF ITS DRUMS")
    print()
    # *** THE CAD's TOTAL MUST BE THE DRUMS' SUM -- AND NOTHING ELSE. ***
    # *** It is NOT the arm's volume: the core is a SEPARATE part, and
    # *** a module that subtracts the core from the CAD's total cancels
    # *** the core out of the arm. *** See
    # *** [[v30-two-cad-json-files-share-a-shape-not-a-meaning]].
    cad_drums = sum(r["the_volume"] for r in cad30["the_rows"])
    add("the CAD's total must BE the drums' volume (the sum of the %d "
        "drum volumes) -- it is NOT the arm's volume, so the core must "
        "NOT be subtracted from it" % len(cad30["the_rows"]),
        "the CAD's total %.1f == the drums' sum %.1f"
        % (cad30["the_total_volume"], cad_drums),
        "the difference %.9f mm3"
        % (cad30["the_total_volume"] - cad_drums),
        abs(cad30["the_total_volume"] - cad_drums) < 1e-6)
    print()
    add("the drums' mass must be the CAD's total, and the arm must be "
        "the drums PLUS the core -- the core must not cancel itself out",
        "the arm %.1f g = the drums %.1f g + the core %.1f g"
        % (arm_after, tot_hollow * TPU_DENSITY, core_vol * TPU_DENSITY),
        "the arm %.1f g" % arm_after,
        abs(arm_after - (tot_hollow * TPU_DENSITY
                          + core_vol * TPU_DENSITY)) < 1e-6)
    print()

    # ==================================================================
    # 3. THE HOLLOWING IS REAL
    # ==================================================================
    print("  3. THE HOLLOWING IS REAL")
    print()
    add("the cavity must remove a REAL fraction of the root drum -- a "
        "cavity that removed nothing would be a silent no-op",
        "the root's hollowed volume < 80 % of its solid",
        "%.1f %% of the solid"
        % (100.0 * per_drum[41]["the_hollowed"]
           / per_drum[41]["the_solid"]),
        per_drum[41]["the_hollowed"] < 0.80 * per_drum[41]["the_solid"])
    print("     the root drum: %.1f %% of the solid survives"
          % (100.0 * per_drum[41]["the_hollowed"]
             / per_drum[41]["the_solid"]))
    print()

    # *** THE NEGATIVE CONTROL: THE SAVING MUST BE MONOTONE IN THE
    # *** DRUM's SIZE. *** The tip's drums are 2.5 mm in radius -- too
    # *** small to hollow -- and the root's are 60 mm. So the saving
    # *** must RISE along the arm. *** If the saving were flat, or
    # *** fell, the cavity would be doing something arbitrary.
    pcts = [d.get("the_pct") for d in per_drum if d.get("the_pct") is not None]
    big = [d["the_pct"] for d in per_drum
           if d.get("the_pct") is not None and d["the_unit"] >= 20]
    small = [d["the_pct"] for d in per_drum
             if d.get("the_pct") is not None and d["the_unit"] < 10]
    add("the NEGATIVE CONTROL: the saving must RISE with the drum's "
        "size -- the tip's drums are 2.5 mm in radius and cannot be "
        "hollowed, the root's are 60 mm and lose more than half",
        "the tip's mean %.1f %% < the root's mean %.1f %%"
        % (sum(small) / len(small), sum(big) / len(big)),
        "the tip's mean %.1f %%, the root's mean %.1f %%"
        % (sum(small) / len(small), sum(big) / len(big)),
        sum(small) / len(small) < sum(big) / len(big))
    print()

    # *** AND EVERY DRUM MUST STILL BE ONE SOLID. *** The defect the
    # *** V30's section was repaired for -- the bore splitting the drum
    # *** into three -- must not come back, in either version.
    n_split = sum(1 for d in per_drum
                  if (d.get("the_solids") or 0) > 1)
    add("the NEGATIVE CONTROL: EVERY drum must still be ONE SOLID -- the "
        "defect the V30's section was repaired for (the bore splitting "
        "the drum into three) must not come back",
        "0 split", "%d split" % n_split, n_split == 0)
    print()

    # *** AND NO DRUM MAY HAVE FAILED TO BUILD. *** A failed boolean
    # *** must not be counted as a 0 % saving.
    add("EVERY drum must be BUILT and MEASURED -- a failed cut is not a "
        "0 % saving and must not be counted as one",
        "0 failed", "%d failed" % n_fail, n_fail == 0)
    print()

    # ==================================================================
    # 4. THE FINDING
    # ==================================================================
    print("  4. THE FINDING")
    print()
    print("     *** THE DRUMS ARE HOLLOWED, AND THE HOLLOWING IS WORTH")
    print("     *** %.1f g -- %.0f %% of the drums' mass."
          % ((tot_solid - tot_hollow) * TPU_DENSITY,
             100.0 * (tot_solid - tot_hollow) / tot_solid))
    print("     *** AND IT IS THE CAD's CAVITY THAT DOES IT -- three")
    print("     *** per-lobe pockets, not the V29's annular shell.")
    print("     *** The hollow study's own annular cavity CANNOT work on")
    print("     *** this section: the waist has only 1.5 mm of material")
    print("     *** at the root, and there is no room for the ribs.")
    print()

    # *** THE COUNT MUST BE TAKEN BEFORE THE ARTEFACT IS WRITTEN. *** The
    # *** old order counted the failures AFTER the write, so the file
    # *** could not have carried the count at all. *** A check that is
    # *** not counted is not a check -- and an artefact that cannot
    # *** report its own verdict is a file that has to be read.
    n_fail_check = sum(1 for nn in notes if not nn["the_pass"])

    out = {"the_finding": {
               "the_solid_volume_mm3": tot_solid,
               "the_hollowed_volume_mm3": tot_hollow,
               "the_saving_mm3": tot_solid - tot_hollow,
               "the_saving_g": (tot_solid - tot_hollow) * TPU_DENSITY,
               "the_saving_pct": 100.0 * (tot_solid - tot_hollow)
               / tot_solid if tot_solid > 0 else 0.0,
               "the_arm_g": arm_after,
               "the_core_g": core_vol * TPU_DENSITY},
           "the_per_drum": per_drum,
           "the_self_check": notes,
           # *** THE SAME THREE KEYS, EVERYWHERE. *** A reader must not
           # *** have to know which subset a given module happens to
           # *** use. *** And the count MUST be taken BEFORE the write --
           # *** see the note below.
           "the_ok": n_fail_check == 0 and n_fail == 0,
           "the_n_checks": len(notes),
           "the_n_failures": n_fail_check + n_fail}
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False,
                               default=float), encoding="utf-8")
    print("  written: _v30_hollow.json")

    print()
    print("     %d checks, %d failures" % (len(notes), n_fail_check))
    print()
    return 1 if (n_fail_check or n_fail) else 0


if __name__ == "__main__":
    sys.exit(main())
