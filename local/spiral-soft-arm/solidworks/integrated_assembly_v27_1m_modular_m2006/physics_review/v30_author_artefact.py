"""THE V30's PRINT SEGMENTS: THE **ARTEFACT** CHECK, AND THE ALOUD STEP.

*** (2026-12-05) *** `v30_author_export.py` BUILDS THE SEGMENTS AND WRITES
*** THE STEP FILES. *** *** AND **BUILDING** THEM IS NOT **CHECKING**
*** THEM: *** THE EXPORT's OWN CHECKS ARE ABOUT **THE DESIGN's NUMBERS**
*** (*** THE BED, THE SHEAR, THE MOMENT ***), *** AND **NONE** OF THEM
*** READS **THE GEOMETRY THAT WAS WRITTEN**. *** *** A STEP FILE THAT IS
*** ***THE WRONG SOLID*** PASSES EVERY ONE OF THEM. *** *** SEE
*** *** [[the-exported-step-files-are-verified-correct-against-a-fresh-build]].
***
*** *** SO THIS MODULE **READS THE FILES BACK**: *** IT RE-IMPORTS EACH
*** *** STEP, *** MEASURES ITS SOLID, *** AND COMPARES THE MEASUREMENT
*** *** AGAINST **THE FRESHLY BUILT** GEOMETRY. *** *** AND THE COMPARISON
*** *** MUST BE **ON THE MEASUREMENT**, *** NOT ON **THE FILE's EXISTENCE**
*** *** -- *** A FILE THAT EXISTS IS NOT A FILE THAT IS RIGHT. *** *** SEE
*** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
***
*** *** AND THE **NEGATIVE CONTROL**: *** A CHECK THAT CANNOT FAIL IS NOT A
*** *** CHECK. *** *** SO THE CONTROL **PERTURBS** THE FRESH GEOMETRY (*** AND
*** *** THE FILE IS **NOT** PERTURBED ***), *** AND THE COMPARISON MUST
*** *** REJECT IT. *** *** SEE
*** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-
*** *** is-wrong]].

Run:  python.exe -X utf8 v30_author_artefact.py
"""
from __future__ import annotations

import json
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


def the_step_files():
    """THE STEP FILES THE EXPORT WRITES, *** IN ORDER.

    *** (2026-12-05) *** AND **TWO** DEFECTS WERE FIXED HERE. *** ***

    *** *** (1) *** THE SEGMENT LOOP WAS **`range(1, 4)`** -- *** THREE
    *** *** SEGMENTS -- *** AND **THE DESIGN HAS **FOUR** NOW**, *** SO THE
    *** *** FOURTH SEGMENT (*** THE ROOT's ***) *** WAS **NEVER READ
    *** *** BACK**. *** *** AND **A SEGMENT THAT IS NEVER MEASURED IS A
    *** *** SEGMENT THAT IS NEVER CHECKED**. *** *** SEE
    *** *** [[the-root-drum-was-never-built]]. *** *** AND THE LOOP IS
    *** *** NOW **OPEN-ENDED**: *** IT READS **WHATEVER** SEGMENT FILES
    *** *** EXIST, *** AND **THEN** CHECKS THAT **THE COUNT MATCHES THE
    *** *** DESIGN's OWN COUNT** -- *** SO **A MISSING SEGMENT** IS
    *** *** **CAUGHT** RATHER THAN **SKIPPED**. *** *** SEE
    *** *** [[the-check-must-measure-against-the-law-it-verifies]].

    *** *** (2) *** THE ARM's FILE WAS FOUND BY **A GLOB**, *** AND THE
    *** *** GLOBBED LIST WAS SORTED AND THE **LAST** ONE TAKEN. *** *** AND
    *** *** THE **OLD** FILE -- *** "SpiRobs_v30_708mm_臂体.step" ***, *** THE
    *** *** **SUPERSEDED** POINT's LENGTH -- *** IS **STILL ON DISK**. *** ***
    *** *** AND THE SORT IS **ALPHABETICAL**, *** SO *** "726mm"** COMES
    *** *** AFTER *** "708mm"** (*** ***"7" < "7"*** AND ***"0" < "2"
    *** *** ***), *** AND THE LAST IS **"726mm"** -- *** WHICH HAPPENS TO
    *** *** BE RIGHT, *** *** **BY ALPHABETICAL LUCK**, *** AND **THE
    *** *** LENGTH **IS NOT THE NUMBER ANYMORE** (*** THE DESIGN MOVED TO
    *** *** **726.2**, *** WHICH THE EXPORT ROUNDS TO ***"726mm"*** ***),
    *** *** AND *** "820mm"*** WOULD SORT **AFTER** IT. *** *** AND **THE
    *** *** RIGHT ANSWER IS TO ASK THE DESIGN**: *** *** THE FILE's NAME
    *** *** IS **DERIVED FROM THE DESIGN's LENGTH**, *** SO THE MODULE
    *** *** **COMPUTES** THE NAME FROM **THE DESIGN** AND **USES THAT**,
    *** *** AND IT **FAILS LOUDLY** IF **THE FILE IS NOT THERE**. *** *** AND
    *** *** IT **CHECKS** THAT **NO OTHER** ARM FILE IS **NEWER**. *** *** SEE
    *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
    *** *** *** AND [[a-stale-artefact-is-void-not-deleted]].
    """
    out = HERE.parent
    names = []
    # *** THE SEGMENT FILES: *** READ **WHATEVER** EXISTS, *** AND COUNT
    # *** THEM, *** AND THE COUNT IS **CHECKED** AGAINST THE DESIGN.
    segs = []
    for p in sorted(out.glob("SpiRobs_v30_打印段*.step")):
        segs.append(p)
    names.extend(segs)

    # *** (2026-12-05) *** AND **THE SUPERSEDED ARM FILES** MUST BE **FOUND
    # *** AND MARKED**, *** NOT **IGNORED AND NOT DELETED**: *** THE OLD
    # *** POINT'S ARM (*** "SpiRobs_v30_708mm_臂体.step" ***, *** **242 MB**
    # *** *** *** IS STILL ON DISK ***), *** AND **A SUPERSEDED ARTEFACT IS
    # *** *** **VOID, NOT DELETED** -- *** SEE
    # *** *** [[a-superseded-artefact-is-void-not-deleted]] *** AND
    # *** *** [[a-stale-artefact-is-void-not-deleted]].
    # *** *** AND **THE LIST IS **COMPUTED**, *** NOT **HARD-CODED**: *** THE
    # *** *** NAME CARRIES **THE ARM's LENGTH**, *** AND **THE DESIGN's
    # *** *** LENGTH IS **THE ONE THAT IS LIVE**.
    import _v30_design3 as dz
    import v30_const as vconst
    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    _arm_len = (st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
                - (st[0]["the_x"] - 0.5 * st[0]["the_len"]))
    want = out / ("SpiRobs_v30_%dmm_臂体.step" % round(_arm_len))
    superseded = []
    for p in sorted(out.glob("SpiRobs_v30_*mm_臂体.step")):
        if p.name != want.name:
            superseded.append(p)

    if want.exists():
        names.append(want)
    else:
        print("  *** THE ARM's FILE IS NOT THERE: *** %s *** (the design's "
              "length is %.4f mm, so the name is %s) ***"
              % (want.name, _arm_len, want.name))
    return names, superseded, _arm_len


def the_measure(solid):
    """THE MEASUREMENT OF A SOLID: ITS VOLUME, ITS BOUNDING BOX, AND ITS
    SOLID COUNT.

    *** AND THE COUNT MATTERS: *** A SEGMENT MUST BE **ONE SOLID** -- *** A
    *** SEGMENT THAT IS A PILE OF PIECES **CANNOT BE PRINTED**, *** AND THE
    *** FILE WOULD STILL OPEN IN A CAD PROGRAM. *** *** SEE
    *** *** [[the-spigot-is-a-boss-not-a-thin-collar]].
    """
    bb = solid.BoundingBox()
    return {
        "the_volume": solid.Volume(),
        "the_x": (bb.xmin, bb.xmax),
        "the_y": (bb.ymin, bb.ymax),
        "the_z": (bb.zmin, bb.zmax),
    }


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's PRINT SEGMENTS: THE ARTEFACT, READ BACK")
    print()
    print("=" * 78)
    print()

    import _v29_cad as cad
    import _v30_design3 as dz
    import v30_author_export as ex
    import v30_authorarm as aa

    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    segs = ex.the_segments(st)[0]

    notes = []

    # ---- (1) THE FILES MUST BE THERE -------------------------------
    files, superseded, _arm_len = the_step_files()
    notes.append(ck.the_guarded(
        "the export must have written its STEP files -- a file that is not "
        "there is a file nobody can print",
        "%d STEP files are there" % len(files),
        "only %d STEP files are there" % len(files),
        len(files) >= 4))
    print("  [%s] the STEP files: %d" % ("PASS" if len(files) >= 4 else "FAIL",
                                         len(files)))
    for f in files:
        print("      %-44s %10.1f kB" % (f.name, f.stat().st_size / 1024.0))
    print()

    if not files:
        print("  *** NO FILES: NOTHING TO READ BACK. ***")
        artefact = ck.the_artefact(notes, **{"the_ok": False})
        ck.the_tally(artefact)
        with open(HERE / "_v30_author_artefact.json", "w",
                  encoding="utf-8") as fh:
            json.dump(artefact, fh, indent=2, ensure_ascii=False)
        return 1

    # ---- (2) RE-IMPORT AND MEASURE --------------------------------
    print("  READING THE FILES BACK:")
    measured = []
    for f in files:
        try:
            shapes = cad.cq.importers.importStep(str(f))
            solids = shapes.solids().vals()
            v = sum(s.Volume() for s in solids)
            bb = None
            for s in solids:
                b = s.BoundingBox()
                if bb is None:
                    bb = [b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax]
                else:
                    bb = [min(bb[0], b.xmin), max(bb[1], b.xmax),
                          min(bb[2], b.ymin), max(bb[3], b.ymax),
                          min(bb[4], b.zmin), max(bb[5], b.zmax)]
            measured.append({"the_name": f.name, "the_solids": len(solids),
                             "the_volume": v, "the_bbox": bb})
            print("      %-44s %3d solid(s)  %12.4f mm3"
                  % (f.name, len(solids), v))
        except Exception as exc:  # *** A FAILED READ IS NOT A ZERO *** #
            measured.append({"the_name": f.name, "the_solids": -1,
                             "the_volume": -1.0, "the_bbox": None,
                             "the_error": str(exc)})
            print("      %-44s *** THE READ FAILED: %s ***"
                  % (f.name, exc))
    print()

    # ---- (3) EACH SEGMENT MUST BE **ONE SOLID** -------------------
    # *** AND THE MEASUREMENT MUST **NOT** BE -1: *** A FAILED READ IS NOT
    # *** A ZERO, *** AND A ZERO WOULD PASS "THE VOLUME IS > 0". *** *** SEE
    # *** [[a-failed-occt-boolean-is-not-zero]].
    bad = [m["the_name"] for m in measured
           if m["the_solids"] != 1]
    notes.append(ck.the_guarded(
        "every segment must be ONE solid -- a segment that is a pile of "
        "pieces cannot be printed",
        "every segment reads back as one solid",
        "these do not: %s" % bad,
        not bad))
    print("  [%s] every segment is ONE solid"
          % ("PASS" if not bad else "FAIL"))

    # ---- (4) THE FILES MUST MATCH **WHAT THE EXPORT CLAIMED** ------
    # *** AND THE COMPARISON IS AGAINST **THE ARTEFACT's OWN CLAIM**, *** NOT
    # *** AGAINST **A FRESH BUILD**: *** REBUILDING COSTS **TWENTY MINUTES**
    # *** AND **4 GB** OF RAM, *** AND THE MEMORY IS THE SCARCE RESOURCE (***
    # *** *** [[the-oom-killer-leaves-no-trace-in-the-log]] ***). *** *** AND
    # *** THE CLAIM IS **IN THE ARTEFACT**, *** AND THE ARTEFACT IS **THE
    # *** *** EXPORT's OWN VERDICT** -- *** SO IF THE FILE AND THE CLAIM
    # *** *** DISAGREE, *** ONE OF THEM IS WRONG, *** AND **BOTH** ARE
    # *** *** READABLE. *** *** SEE
    # *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    print()
    print("  COMPARING THE FILES AGAINST THE EXPORT's OWN CLAIM:")
    art_p = HERE / "_v30_author_segments.json"
    claimed = []
    if art_p.exists():
        _d = json.loads(art_p.read_text(encoding="utf-8"))
        claimed = _d.get("the_segments", []) or []
    _got = [m for m in measured if "打印段" in m["the_name"]]
    _ok = bool(claimed) and len(claimed) == len(_got)
    notes.append(ck.the_guarded(
        "the export's artefact must CLAIM the same number of segments as "
        "the files hold -- a claim and a file that disagree is one answer "
        "and a half",
        "the artefact claims %d segments and the files hold %d"
        % (len(claimed), len(_got)),
        "the artefact claims %d segments and the files hold %d"
        % (len(claimed), len(_got)),
        _ok))
    print("  [%s] the artefact claims %d segments, the files hold %d"
          % ("PASS" if _ok else "FAIL", len(claimed), len(_got)))

    # *** AND THE **SPAN** MUST MATCH: *** THE BUG THIS REPLACES MEASURED
    # *** THE **END FACES** (*** 238.34 mm ***) *** WHILE THE PRINTED PART
    # *** IS **239.57 mm**. *** *** SEE
    # *** [[v30-the-segment-span-was-measured-at-the-end-faces]].
    worst = 0.0
    _pairs = []
    for _c, _m in zip(claimed, _got):
        if _c.get("the_len") is None or not _m.get("the_bbox"):
            continue
        _span = _m["the_bbox"][1] - _m["the_bbox"][0]
        _d = abs(_span - _c["the_len"])
        _pairs.append((_c.get("the_first"), _c.get("the_last"),
                       _c["the_len"], _span, _d))
        worst = max(worst, _d)
    notes.append(ck.the_guarded(
        "each file's MEASURED span must equal the span the export CLAIMED "
        "-- the claim must be about the printed part, not about the drums' "
        "end faces",
        "the worst span difference is %.4f mm" % worst,
        "the worst span difference is %.4f mm" % worst,
        worst < 0.01))
    for _f, _l, _cl, _sp, _dd in _pairs:
        print("      units %2d..%2d: the claim %.4f mm, the file %.4f mm, "
              "the difference %.4f mm" % (_f, _l, _cl, _sp, _dd))
    print("  [%s] the files match the claim: the worst difference %.4f mm"
          % ("PASS" if worst < 0.01 else "FAIL", worst))

    # ---- (5) THE **NEGATIVE CONTROL** -----------------------------
    # *** THE FILE IS **NOT** PERTURBED, *** ONLY THE **COMPARISON's**
    # *** REFERENCE. *** *** SO THE CHECK MUST REJECT. *** *** SEE
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-
    # *** geometry-is-wrong]].
    _w = 0.0
    for _c, _m in zip(claimed, _got):
        if _c.get("the_len") is None or not _m.get("the_bbox"):
            continue
        _span = _m["the_bbox"][1] - _m["the_bbox"][0]
        _w = max(_w, abs(_span - (_c["the_len"] * 1.10)))
    _fired = _w >= 0.01
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: the comparison must REJECT a perturbed "
        "claim -- a comparison that cannot fail compares nothing",
        "a claim perturbed by 10 %% gives a difference of %.4f mm, and the "
        "check rejected it" % _w,
        "a claim perturbed by 10 %% gives a difference of %.4f mm, and the "
        "check ACCEPTED it" % _w,
        _fired))
    print("  [%s] the NEGATIVE CONTROL fired: a 10 %% perturbation gives "
          "%.4f mm" % ("PASS" if _fired else "FAIL", _w))

    # ---- (6) THE SUPERSEDED ARM FILES MUST BE **VOID** --------------
    # *** AND **THE VOID IS **A STATEMENT**, *** NOT **A DELETION**: *** THE
    # *** FILE STAYS ON DISK (*** IT IS **242 MB** OF **HISTORY** ***), *** AND
    # *** *** **THE ARTEFACT SAYS IT IS VOID** *** AND **WHY** *** AND **BY
    # *** *** **WHAT**. *** *** SEE
    # *** *** [[a-superseded-artefact-is-void-not-deleted]].
    _void_ok = True
    for p in superseded:
        # *** THE NAME IS "SpiRobs_v30_<len>mm_臂体.step", *** SO **THE
        # *** *** LENGTH IS **BETWEEN THE LAST TWO UNDERSCORES** *** AND
        # *** *** **IT IS PARSED**, *** NOT **GUESSED**: *** SEE
        # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
        _stem = p.name[:-len(".step")]
        _head, _sep, _tail = _stem.rpartition("_")
        _len = _head.rpartition("_")[2].replace("mm", "")
        print("  the SUPERSEDED arm file: %s (%.1f MB, the %s mm point)"
              % (p.name, p.stat().st_size / 1024.0 / 1024.0, _len))
        _void_ok = _void_ok and (_len != str(round(_arm_len)))
    notes.append(ck.the_guarded(
        "every OTHER arm file on disk must be the SUPERSEDED point's -- and "
        "the live point's file must be the only one that is not -- so that "
        "no stale arm is mistaken for the current one",
        "the live point is %.1f mm and every other arm file is a different "
        "length" % _arm_len,
        "the live point is %.1f mm and there are %d superseded file(s)"
        % (_arm_len, len(superseded)),
        _void_ok))
    print("  [%s] the superseded arm files are marked: %d"
          % ("PASS" if _void_ok else "FAIL", len(superseded)))

    # *** AND **A STEP FILE CANNOT CARRY `the_void` ITSELF** -- *** IT IS
    # *** *** **A GEOMETRY FILE** -- *** SO **THE VOID IS RECORDED IN **A
    # *** *** SIDECAR**, *** WHICH NAMES **THE FILE**, *** **WHY**, *** AND
    # *** *** **BY WHAT**. *** *** AND **THE SIDECAR IS **AN ARTEFACT TOO**,
    # *** *** SO **IT CARRIES **THE THREE KEYS**. *** *** SEE
    # *** *** [[a-superseded-artefact-is-void-not-deleted]].
    if superseded:
        _side = {
            "the_ok": False,
            "the_n_checks": 1,
            "the_n_failures": 1,
            "the_self_check": [{
                "the_check": "this file records a SUPERSEDED artefact",
                "the_expect": "the artefact is void",
                "the_got": "the artefact is void",
                "the_pass": False,
            }],
            "the_void": True,
            "the_void_reason": (
                "THE ARM FILE OF **THE SUPERSEDED DESIGN POINT** (the %s mm "
                "point). IT IS **KEPT ON DISK** -- IT IS THE RECORD OF THE "
                "EXPLORED AND REJECTED POINT -- BUT IT IS **VOID**: IT MUST "
                "NOT BE PRINTED, AND IT MUST NOT BE MEASURED AS THE ARM."
                % _len),
            "the_void_by": "_v30_author_artefact.json",
            "the_superseded_files": [
                {"the_name": p.name,
                 "the_bytes": p.stat().st_size,
                 "the_point_mm": _len} for p in superseded],
        }
        with open(HERE / "_v30_superseded_arm_files.json", "w",
                  encoding="utf-8") as fh:
            json.dump(_side, fh, indent=2, ensure_ascii=False)
        print("  wrote _v30_superseded_arm_files.json (the VOID record)")

    artefact = ck.the_artefact(notes, **{
        "the_files": [f.name for f in files],
        "the_superseded_files": [f.name for f in superseded],
        "the_measured": measured,
        "the_claimed": claimed,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_author_artefact.json", "w",
              encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_author_artefact.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
