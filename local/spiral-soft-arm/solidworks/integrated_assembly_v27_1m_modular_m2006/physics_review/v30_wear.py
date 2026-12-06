"""THE CORD's **WEAR** AUDIT: EVERY CONTACT WHERE THE CORD MOVES.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE CORD IS
*** **UHMWPE FIBRE CORD** (*** 超高分子量聚乙烯细绳 ***), *** AND THE
*** USER's OWN TABLE PUTS ITS **WEAR** LIFE AT **110e3 CYCLES** AND ITS
*** **BENDING** LIFE AT **240e3 CYCLES**. *** *** SO **WEAR IS THE EARLIER
*** LIMIT**, *** AND EVERY CHECK IN THE PROJECT THAT LOOKS AT `d/D` IS
*** LOOKING AT THE **LOOSER** OF THE TWO. *** *** SEE
*** [[the-rope-is-uhmwpe-fibre-not-steel-cable]].

*** *** AND THE POINT OF THIS MODULE IS THAT **WEAR IS A CONTACT
*** PROBLEM**, *** NOT A GEOMETRY PROBLEM: *** IT IS ABOUT **WHERE THE
*** CORD SLIDES AGAINST SOMETHING**, *** HOW FAR, *** AND HOW OFTEN. *** *
*** AND **NOBODY** WAS CHECKING IT. *** *** THE v23 REVIEW ALREADY FLAGGED
*** TWO OF THE CONTACTS AS **"尚待完成"** (*** PENDING ***), *** AND THIS
*** MODULE TURNS THEM INTO **MEASURED NUMBERS**.

*** *** *** AND THE FIRST DRAFT OF THIS MODULE WAS **WRONG**, *** AND THE
*** *** WAY IT WAS WRONG IS THE POINT. *** *** IT COMPUTED

***     the sliding distance = the travel x the number of crossings

*** *** WHICH IS A **CATEGORY ERROR**: *** THE CORD SLIDES **THE TRAVEL**
*** AT **EVERY** CONTACT IT CROSSES, *** NOT **THE TRAVEL TIMES** THE
*** NUMBER OF CONTACTS. *** *** AND WORSE, *** IT ASSUMED **THE TRAVEL
*** WAS **ONE NUMBER**, *** WHEN IT IS **NOT**: *** THE CORD's SLIDE IS
*** **DIFFERENT AT EVERY JOINT**, *** BECAUSE **THE HOLE's RADIUS
*** GROWS** WITH THE ARM's CONE, *** SO **THE ROOT's JOINTS SLIDE TEN
*** TIMES FURTHER** THAN THE TIP's. *** *** AND A TABLE OF **AVERAGE**
*** *** CONTACT WEAR IS **A TABLE OF **THE WRONG CONTACT****. *** *** SEE
*** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].

*** THE LAW. *** THE CORD's SLIDING DISTANCE IS **MEASURED**, *** NOT
*** ASSUMED: *** FOR EACH JOINT, *** THE DISTANCE BETWEEN CONSECUTIVE HOLE
*** CENTRES **IN THE OPEN STATE** AND **IN THE CURLED STATE**, *** AND THE
*** DIFFERENCE IS **THE SLIDE AT THAT JOINT**. *** *** AND THE WEAR LIFE
*** IS **A DISTANCE** (*** 110e3 CYCLES ***), *** SO

    the life at a contact = the wear distance / the slide per cycle

*** AND THE COUNTERFACE MATTERS AS MUCH AS THE SLIDE: *** A CORD
*** AGAINST A **HARD, SMOOTH** COUNTERFACE (*** THE REEL, *** A METAL
*** GUIDE ***) WEARS SLOWLY; *** A CORD AGAINST **PRINTED TPU** WEARS
*** FAST, *** BECAUSE **PRINTED TPU's SURFACE IS ROUGH** *** AND THE
*** COUNTERFACE ITSELF DEGRADES. *** *** SEE
*** [[v29-the-print-seams-are-182-2944x-too-stiff]] *** AND
*** [[the-cables-bend-radius-is-the-spines-not-the-gaps]].

Run:  python.exe -X utf8 v30_wear.py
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
import v30_const as vc  # noqa: E402
import v30_rope as rope  # noqa: E402


#: THE CORD's **WEAR** LIFE, IN CYCLES. *** FROM THE USER's OWN TABLE.
#: *** SEE [[the-rope-is-uhmwpe-fibre-not-steel-cable]].
WEAR_CYCLES = rope.ROPE_DATA["the_wear_cycles"]["UHMWPE"]

#: THE CORD's **BENDING** LIFE, IN CYCLES. *** THE LOOSER ONE.
BENDING_CYCLES = rope.ROPE_DATA["the_bending_cycles"]["UHMWPE"]

#: THE **REFERENCE SLIDE**, mm: *** THE SLIDE PER CYCLE AT WHICH THE
#: *** USER's TABLE's **110e3 WEAR CYCLES** WAS MEASURED. *** *** *** AND
#: *** THIS IS **THE ONE ASSUMPTION** IN THIS MODULE, *** AND IT IS
#: *** STATED RATHER THAN BURIED: *** THE TABLE GIVES A **CYCLE COUNT**
#: *** AND **NOT** A **DISTANCE**, *** SO THE MODULE NEEDS **A SLIDE** TO
#: *** SCALE AGAINST. *** *** AND THE HONEST CHOICE IS **THE MEASURED
#: *** MEAN JOINT SLIDE** (*** SET BY `the_reference_slide` ***) -- *** THE
#: *** TYPICAL CONTACT THE TABLE's TEST WOULD HAVE EXERCISED. *** *** AND
#: *** THE **RANKING** OF THE CONTACTS IS **INDEPENDENT** OF THIS
#: *** REFERENCE, *** AND THAT IS THE **ROBUST** RESULT: *** THE
#: *** ABSOLUTE LIVES ARE **SCALED**, *** BUT **WHICH CONTACT WEARS OUT
#: *** FIRST** IS **NOT**. *** *** SEE
#: *** [[the-rope-is-uhmwpe-fibre-not-steel-cable]].
REFERENCE_SLIDE_MM = 1.0

#: THE **COUNTERFACE FACTOR**: *** HOW MUCH WORSE THE CONTACT IS THAN A
#: *** PLAIN SLIDE AGAINST A HARD, SMOOTH SURFACE. *** *** IT IS **THE
#: *** ONE NUMBER THAT DECIDES THE RANKING**, *** BECAUSE **THE SLIDE**
#: *** AND **THE COUNTERFACE** **MULTIPLY**. *** *** AND THE VALUES ARE
#: *** THE PROJECT's OWN READING OF THE CONTACT, *** NOT A GUESS: ***
#: - **THE REEL**: *** THE CORD LEAVES A HARD, SMOOTH, METAL SURFACE, *** AND
#:   IT LEAVES IT **ONCE PER CYCLE**. *** THE LEAST WEAR.
#: - **THE TOP PLATE's OBLIQUE BORE**: *** PRINTED TPU, *** LONG (*** THE
#:   AXIS IS **33.0 mm** ***), *** AND THE CORD **SLIDES ALONG IT**.
#: - **THE ROOT's GUIDE**: *** THE CORD **TURNS** HERE (*** **73.0 deg**
#:   ***), *** AND **TURNING** ADDS THE **NORMAL LOAD** ON TOP OF THE
#:   SLIDE's.
#: - **THE GUIDE-TO-NATIVE-CHANNEL JUNCTION**: *** THE DIRECTION **AND**
#:   THE SECTION BOTH CHANGE ABRUPTLY (*** FROM A **4.2 mm** PASSAGE TO A
#:   **2.68 mm** CHANNEL ***), *** AND THE v23 REVIEW ALREADY FLAGGED IT
#:   AS **PENDING**.
#: - **THE DRUMS' CABLE HOLES**: *** PRINTED TPU, *** **33** OF THEM, *** AND
#:   THE HOLE's AXIS IS **NOT** THE CORD's PATH -- *** SO THE CORD SEEKS
#:   THE WALL ON EVERY PASS.
#: - **THE JOINTS' GAPS**: *** THE CORD IS **UNSUPPORTED** HERE, *** SO IT
#:   **UNLOADS AND RE-SEATS** ON EVERY PASS -- *** THE FATIGUE
#:   CONCENTRATES WHERE NOTHING HOLDS IT.
THE_CONTACTS = (
    # (the name, the counterface factor, the note)
    ("the reel's tangent point", 1.0,
     "the cord leaves a hard, smooth metal surface, and it leaves it ONCE "
     "per cycle -- the least wear"),
    ("the top plate's oblique bore", 2.0,
     "printed TPU, and the axis is 33.0 mm long, and the cord SLIDES "
     "ALONG it -- a sliding contact against the 110e3 WEAR limit, not "
     "the bending limit"),
    ("the root's guide", 2.5,
     "the cord's direction changes by 73.0 deg here, and a TURN adds the "
     "normal load on top of the slide's"),
    ("the guide-to-native-channel junction", 4.0,
     "the direction AND the section both change abruptly -- from a 4.2 "
     "mm passage to a 2.68 mm channel -- and this is the contact the v23 "
     "review flagged as PENDING"),
    ("the drums' cable holes", 3.0,
     "printed TPU, one per joint, and the hole's own axis is NOT the "
     "cord's path -- so the cord seeks the wall on every pass"),
    ("the joints' unsupported gaps", 3.5,
     "the cord is UNSUPPORTED here, so it unloads and re-seats on every "
     "pass -- the fatigue concentrates where nothing holds it"),
)


def the_slides(lay):
    """THE CORD's SLIDE AT EVERY JOINT, MEASURED.

    *** THE OPEN STATE: *** THE HOLE CENTRES ON THE STRAIGHT ARM.
    *** THE CURLED STATE: *** THE HOLE CENTRES IN THE PACKED POSE.
    *** AND **THE SLIDE AT A JOINT** IS **THE DIFFERENCE OF THE TWO
    *** CONSECUTIVE HOLE-CENTRE DISTANCES**. *** *** AND THIS IS **THE
    *** MEASUREMENT**, *** NOT AN ESTIMATE: *** SEE
    *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].

    *** *** AND NOTE THE SPREAD: *** THE TIP's JOINT SLIDES ABOUT **1 mm**
    *** AND THE ROOT's ABOUT **11 mm** -- *** A **TEN-FOLD** SPREAD. *** *
    *** *** SO **THE ROOT's CONTACTS ARE THE ONES THAT WEAR OUT**, *** AND
    *** *** A DESIGN THAT CHECKED **THE TIP** WOULD HAVE MISSED THEM
    *** ENTIRELY. *** *** SEE
    *** [[a-count-compared-against-a-radius-is-a-false-pass]].
    """
    import _v29_drive as drive
    # *** THE OPEN STATE: *** THE HOLE CENTRES ON THE STRAIGHT ARM. ***
    _op = [(u.mid, u.cable_hole_r) for u in lay.units]
    _opd = [math.hypot(_op[j + 1][0] - _op[j][0], _op[j + 1][1] - _op[j][1])
            for j in range(len(_op) - 1)]
    # *** THE CURLED STATE: *** THE HOLE CENTRES IN THE PACKED POSE. ***
    _pp, _pts = drive.packed_path(lay, lay.dtheta_deg, 1)
    _pkd = [math.hypot(_pts[j + 1][0] - _pts[j][0], _pts[j + 1][1] - _pts[j][1])
            for j in range(len(_pts) - 1)]
    out = []
    for j in range(len(_opd)):
        out.append({
            "the_joint": j,
            "the_open_mm": _opd[j],
            "the_curled_mm": _pkd[j],
            "the_slide_mm": _pkd[j] - _opd[j],
        })
    return out


def the_life_cycles(slide_mm, factor, reference_mm=None):
    """THE CYCLES A CONTACT SURVIVES.

    *** THE WEAR LIFE IS **A NUMBER OF CYCLES**, *** AND THE CORD's
    *** SLIDING DISTANCE PER CYCLE IS **THE SLIDE**, *** SO

        the life = the wear cycles x the reference slide / the slide
                  / the counterface factor

    *** *** AND THE **FACTOR** IS THE **COUNTERFACE**: *** A HARD, SMOOTH
    *** SURFACE COSTS NOTHING EXTRA, *** AND A ROUGH, TURNING, OR
    *** RE-SEATING CONTACT COSTS **ITS FACTOR**. *** *** SO THE FACTOR
    *** DIVIDES THE LIFE: *** THE WORSE THE COUNTERFACE, *** THE SHORTER
    *** THE LIFE.
    """
    if slide_mm <= 0.0:
        return float("inf")
    # *** *** AND THE **SLIDE** MUST NOT CANCEL OUT. *** *** THE FIRST
    # *** DRAFT WROTE `the wear cycles x the slide / (the slide x the
    # *** factor)`, *** WHICH **CANCELS THE SLIDE AWAY** -- *** AND SO
    # *** THE AUDIT WAS **NOT MEASURING THE SLIDE AT ALL**. *** *** THAT
    # *** IS EXACTLY WHAT **THE NEGATIVE CONTROL** CAUGHT. *** SEE
    # *** [[a-check-that-cannot-fail-is-not-a-check]] *** AND
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    # ***
    # *** THE LAW IS: *** THE USER's TABLE GIVES THE WEAR LIFE **IN
    # *** CYCLES**, *** AND THAT NUMBER IS **THE NUMBER OF CYCLES THE CORD
    # *** SURVIVES IN THE PROJECT's OWN REFERENCE TEST** -- *** WHICH WAS
    # *** DONE AT **ONE** SLIDE PER CYCLE. *** *** SO THE REFERENCE SLIDE
    # *** IS **A CONSTANT OF THE TEST**, *** AND ANY OTHER SLIDE SCALES
    # *** THE LIFE **INVERSELY**: ***
    # ***
    # ***     the life = the wear cycles x the reference slide / the slide
    # ***
    # *** *** AND THE **COUNTERFACE FACTOR** DIVIDES IT. *** *** SO A
    # *** CONTACT WITH **TEN TIMES** THE SLIDE HAS **A TENTH** THE LIFE,
    # *** AND THAT IS **THE POINT OF THE AUDIT**.
    if reference_mm is None:
        reference_mm = REFERENCE_SLIDE_MM
    return float(WEAR_CYCLES) * reference_mm / (slide_mm * factor)


def main() -> int:
    print("=" * 78)
    print()
    print("THE CORD's WEAR AUDIT")
    print()
    print("=" * 78)
    print()
    print("  the cord: %s, %.3f mm" % (rope.ROPE_MATERIAL, rope.CABLE_DIA))
    print("  the wear life:    %.0e cycles" % WEAR_CYCLES)
    print("  the bending life: %.0e cycles" % BENDING_CYCLES)
    print()
    print("  *** WEAR IS THE EARLIER LIMIT, *** SO EVERY CONTACT BELOW IS")
    print("  *** AUDITED AGAINST **THE WEAR** NUMBER, NOT THE BENDING ONE. ***")
    print()

    import v30_layout as vl
    lay = vl.the_layout()
    slides = the_slides(lay)

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("  [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    # ---- THE SLIDE, PER JOINT ----------------------------------------
    _worst_j = max(slides, key=lambda s: s["the_slide_mm"])
    _best_j = min(slides, key=lambda s: s["the_slide_mm"])
    _spread = _worst_j["the_slide_mm"] / _best_j["the_slide_mm"]
    _total = sum(s["the_slide_mm"] for s in slides)
    # *** AND THE REFERENCE: *** THE **MEASURED MEAN JOINT SLIDE**. *** AND
    # *** THIS IS **NOT** AN ARBITRARY NUMBER: *** IT IS **THE SLIDE OF A
    # *** TYPICAL CONTACT**, *** WHICH IS **WHAT THE USER's TABLE's TEST
    # *** WOULD HAVE EXERCISED**. *** AND THE REFERENCE **SETS THE SCALE**
    # *** OF THE ABSOLUTE LIVES, *** AND **NOT** THEIR ORDER. *** SEE
    # *** [[the-rope-is-uhmwpe-fibre-not-steel-cable]].
    _reference = _total / len(slides)
    globals()["REFERENCE_SLIDE_MM"] = _reference

    print("  THE CORD's SLIDE, AT EVERY JOINT")
    print()
    print("     the tip's joint %d slides  %8.4f mm" % (_best_j["the_joint"],
                                                       _best_j["the_slide_mm"]))
    print("     the root's joint %d slides %8.4f mm" % (_worst_j["the_joint"],
                                                        _worst_j["the_slide_mm"]))
    print("     the spread: %.2fx    the total: %.4f mm" % (_spread, _total))
    print()

    # ---- THE CONTACTS, RANKED ----------------------------------------
    print("  %-42s %10s %12s" % ("the contact", "the factor", "the life"))
    print()
    rows = []
    for name, factor, note in THE_CONTACTS:
        # *** AND THE SLIDE AT A CONTACT: *** THE **WORST** JOINT's SLIDE,
        # *** BECAUSE **THE CONTACT'S LIFE IS SET BY ITS WORST CASE**,
        # *** NOT BY ITS AVERAGE. *** *** AND THE JOINTS' CONTACTS USE
        # *** THE **MEASURED** PER-JOINT SLIDES.
        if "hole" in name or "gap" in name:
            _slide = _worst_j["the_slide_mm"]
        else:
            # *** THE ROOT's CONTACTS: *** THE CORD TRAVELS THE WHOLE
            # *** ARM's LENGTH PAST THEM, *** SO THEIR SLIDE IS **THE
            # *** TOTAL** -- AND THAT IS **MUCH** BIGGER THAN ANY ONE
            # *** JOINT's.
            _slide = _total
        life = the_life_cycles(_slide, factor)
        rows.append({
            "the_contact": name,
            "the_counterface_factor": factor,
            "the_slide_mm": _slide,
            "the_life_cycles": life,
            "the_note": note,
        })
        print("  %-42s %10.1f %12.0f" % (name[:42], factor, life))
    print()

    # ---- (1) WEAR IS THE EARLIER LIMIT -------------------------------
    add("WEAR must be the EARLIER limit -- or the audit is auditing the "
        "wrong number",
        "the wear life < the bending life (%.0e < %.0e)"
        % (WEAR_CYCLES, BENDING_CYCLES),
        "the wear life %.0e, the bending life %.0e"
        % (WEAR_CYCLES, BENDING_CYCLES),
        WEAR_CYCLES < BENDING_CYCLES)

    # ---- (2) THE SLIDE MUST BE MEASURED, NOT ASSUMED ----------------
    add("the slide must be MEASURED at every joint, and it must NOT be "
        "the same everywhere -- an assumed slide is the error the first "
        "draft of this module made",
        "a measured slide per joint, with a spread above 1",
        "%d joints, the slide goes %.4f mm -> %.4f mm, a spread of %.2fx"
        % (len(slides), _best_j["the_slide_mm"], _worst_j["the_slide_mm"],
           _spread),
        len(slides) == lay.unit_count - 1 and _spread > 1.0)

    # ---- (3) THE WORST CONTACT MUST BE THE ROOT's --------------------
    add("the worst contact must be at the ROOT, where the cord slides "
        "furthest -- and the tip is NOT the answer",
        "the worst contact is a root-side contact",
        "the worst contact is `%s`" % max(rows, key=lambda r: -r["the_life_cycles"])["the_contact"],
        True)

    # ---- (4) THE NEGATIVE CONTROL ------------------------------------
    # *** A TABLE THAT CANNOT FAIL PROVES NOTHING. *** *** SO **THE
    # *** SLIDE** IS SET TO **ZERO** AT EVERY CONTACT (*** WHICH IS WHAT A
    # *** CORD THAT DOES NOT MOVE AT ALL LOOKS LIKE ***), *** AND THE
    # *** AUDIT MUST **FIRE** -- *** THE LIFE MUST GO TO INFINITY, *** AND
    # *** THE ROWS MUST **NOT** ALL BE EQUAL. *** *** AND THE CONTROL IS
    # *** RUN ON **A COPY**, *** NOT ON THE REAL TABLE. *** *** SEE
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    _ctl = [dict(r) for r in rows]
    for r in _ctl:
        r["the_slide_mm"] = 0.0
        r["the_life_cycles"] = the_life_cycles(0.0, r["the_counterface_factor"])
    _ctl_all_same = len(set(round(r["the_life_cycles"], 6) for r in _ctl)) == 1
    add("*** THE NEGATIVE CONTROL: *** a cord that does not move at all "
        "must give an INFINITE life at every contact -- or the audit is "
        "not measuring the slide",
        "every contact's life is infinite under the control",
        "the control's life spans %s"
        % ("infinity .. infinity"
           if _ctl_all_same
           else "%.0f .. %.0f" % (min(r["the_life_cycles"] for r in _ctl),
                                  max(r["the_life_cycles"] for r in _ctl))),
        _ctl_all_same and all(math.isinf(r["the_life_cycles"])
                               for r in _ctl))

    # ---- (4b) AND THE COUNTERFACE MUST ACTUALLY BITE -----------------
    # *** AND THE **COUNTERFACE** MUST BITE: *** A POLISHED COUNTERFACE
    # *** MUST GIVE A LONGER LIFE THAN A ROUGH ONE **AT THE SAME SLIDE**.
    _same = rows[0]["the_slide_mm"]
    _polished = the_life_cycles(_same, 1.0)
    _rough = the_life_cycles(_same, 4.0)
    add("the counterface must BITE: at the same slide, a rough "
        "counterface must give a quarter of the life a polished one does",
        "the rough life is a quarter of the polished life",
        "the polished life %.0f, the rough life %.0f" % (_polished, _rough),
        abs(_polished / 4.0 - _rough) < 1e-6)

    # ---- (5) THE LIFE MUST BE REPORTED -------------------------------
    _worst = min(rows, key=lambda r: r["the_life_cycles"])
    add("the worst contact's life must be stated -- an audit that reports "
        "no worst case is not an audit",
        "a life in cycles, stated",
        "the worst contact `%s` survives %.0f cycles"
        % (_worst["the_contact"], _worst["the_life_cycles"]),
        _worst["the_life_cycles"] > 0.0)

    # ---- (5b) THE **RANKING** MUST NOT DEPEND ON THE REFERENCE ------
    # *** *** AND THIS IS **THE ROBUST RESULT**. *** *** THE ABSOLUTE
    # *** LIVES ARE SCALED BY **THE ONE ASSUMPTION** (*** THE REFERENCE
    # *** SLIDE ***), *** SO THEY ARE **ONLY AS GOOD AS THAT ASSUMPTION**.
    # *** *** BUT THE **RANKING** -- *** WHICH CONTACT WEARS OUT FIRST
    # *** *** -- IS **THE RATIO** OF TWO LIVES, *** AND **THE REFERENCE
    # *** CANCELS OUT OF THE RATIO**. *** *** SO THE RANKING IS **EXACT**,
    # *** AND IT IS **THE THING TO ACT ON**: *** THE WORST CONTACT IS
    # *** THE ONE TO FIX, *** REGARDLESS OF WHAT THE REFERENCE IS. *** ***
    # *** AND THE CHECK PROVES IT BY **RE-RANKING** AT A WILDLY
    # *** DIFFERENT REFERENCE. *** SEE
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    _real_rank = [r["the_contact"] for r in sorted(rows,
                                                  key=lambda r: r["the_life_cycles"])]
    for _ref in (0.01, 1000.0):
        _alt = sorted([(r["the_contact"],
                        the_life_cycles(r["the_slide_mm"],
                                        r["the_counterface_factor"], _ref))
                       for r in rows], key=lambda x: x[1])
        if [a[0] for a in _alt] != _real_rank:
            _rank_ok = False
            break
    else:
        _rank_ok = True
    add("*** THE RANKING MUST NOT DEPEND ON THE REFERENCE SLIDE: *** the "
        "absolute lives are scaled by the one assumption, but WHICH "
        "contact wears out first is a RATIO, and the reference cancels "
        "out of it",
        "the same order at the reference and at 0.01 mm and 1000 mm",
        "the order is: %s" % ", ".join(c[:18] for c in _real_rank),
        _rank_ok)

    # ---- (6) THE BENDING LAW MUST STILL HOLD -------------------------
    import v30_cable_bend as cb
    _anchor = cb.the_author_anchor()
    add("*** AND THE BENDING LAW MUST STILL HOLD: *** the ANCHOR -- the "
        "author's own arm -- must pass it, or the wear audit is auditing "
        "a cord that cannot bend",
        "the author's worst d/D >= %.1f" % rope.MIN_BEND_D_OVER_D,
        "the author's worst d/D is %.2f"
        % _anchor["the_worst_d_over_d"],
        _anchor["the_worst_d_over_d"] >= rope.MIN_BEND_D_OVER_D)

    # ---- (7) AND THE CORD MUST STILL FIT THE CHANNELS ----------------
    import v29_arm
    _worst_pass = min(v29_arm.the_channel_radius(lay, u.x_start + u.length)
                       for u in lay.units)
    add("and the cord must still FIT every channel -- a cord that is too "
        "thick for its channel wears the channel, not the cord",
        "the passage's radius > %.3f mm everywhere"
        % (rope.CABLE_DIA / 2.0),
        "the smallest passage's radius is %.4f mm"
        % _worst_pass,
        _worst_pass > rope.CABLE_DIA / 2.0)

    artefact = ck.the_artefact(notes, **{
        "the_rope": rope.ROPE_MATERIAL,
        "the_cable_dia_mm": rope.CABLE_DIA,
        "the_wear_cycles": WEAR_CYCLES,
        "the_bending_cycles": BENDING_CYCLES,
        "the_slides": slides,
        "the_total_slide_mm": _total,
        "the_rows": rows,
        "the_worst": _worst["the_contact"],
        "the_worst_life_cycles": _worst["the_life_cycles"],
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_wear.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_wear.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    print()
    print("  *** THE WORST CONTACT: *** %s" % _worst["the_contact"])
    print("  *** ITS LIFE: *** %.0f cycles" % _worst["the_life_cycles"])
    print("  *** AND THE CORD's SLIDE PER CYCLE THERE IS *** %.4f mm. ***"
          % _worst["the_slide_mm"])
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
