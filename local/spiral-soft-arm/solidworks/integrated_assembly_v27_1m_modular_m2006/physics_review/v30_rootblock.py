"""THE ROOT BLOCK, **IN THE AUTHOR's FORM**. *** THE LAST PART OF THE CHAIN.

*** (2026-12-05) *** THE ROOT DRUM's OUTER RADIUS FALLS TO **THE CORE's OWN
*** RADIUS**, *** SO ITS ROOT END IS **A KNIFE EDGE**, *** AND **A KNIFE EDGE
*** CANNOT BE CLAMPED**: *** THE BASE MUST REACT **3007.96 N.mm** (*** THE
*** ARM's WHOLE WEIGHT MOMENT PLUS THE ROOT CABLE's MOMENT ABOUT THE CORE
*** ***), *** AND THERE IS **NOTHING** TO HOLD IT WITH.
***
*** *** AND THE AUTHOR SOLVED THIS **ALREADY**: *** HIS ROOT BLOCK (*** HIS
*** COMPONENT 20 ***) WAS **MEASURED** FROM HIS OWN STL IN THIS MODULE's
*** SIBLING: *** IT SPANS x -172.80 .. -158.94, *** ITS ROOT FACE AT
*** -158.94 IS **SOLID** (*** ONE LOOP ***), *** THE AREA IS **166.83 mm2**,
*** THE RADIUS IS **7.787 .. 10.521**, *** AND IT IS **NOT ROUND** -- IT IS
*** A **FLAT THREE-LOBE** WITH EIGHT VERTICES. *** *** AND **3 mm** INBOARD
*** THE FACE BECOMES A **NECK** (*** r 3.546 .. 9.130 ***), *** AND **5 mm**
*** INBOARD IT IS **THE DRUM** (*** r 7.462 .. 16.280, *** WITH THE THREE
*** CABLE HOLES ***). *** *** AND THE AUTHOR's **CORE** IS A **SEPARATE THIN
*** ROD** (*** r **1.78** AT THE ROOT ***) THAT RUNS **PAST** THE ROOT
*** BLOCK. *** *** SEE
*** *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]] *** AND
*** *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
***
*** *** AND OURS IS **THE SAME MOVE**: *** THE DRUM's ROOT TAPER IS
*** *** **TRUNCATED**, *** AND A **SOLID FLANGE** (*** NO BORE, *** NO CABLE
*** *** HOLES ***) RUNS FROM THE TRUNCATION TO THE ROOT FACE, *** AND THE
*** *** CORE's ROD **ENDS AT THE TRUNCATION**, *** SO ITS END IS **BURIED**
*** *** AND NO HOLE SHOWS. *** *** AND IT IS **NOT A NEW PART** -- *** IT IS
*** *** **THE ROOT DRUM**, *** WITH ITS TAPER STOPPED SHORT. *** *** SEE
*** *** [[v29-root-flange-on-the-measured-section]].
***
*** *** AND THE CHECKS: *** (1) *** THE ROOT FACE MUST BE **SOLID** (*** ONE
*** *** CLOSED WIRE, *** NO HOLE ***); *** (2) *** IT MUST BE **FLAT** AND
*** *** PERPENDICULAR TO THE ARM's AXIS; *** (3) *** ITS **SECTION MODULUS**
*** *** MUST CARRY THE BASE's MOMENT; *** (4) *** ITS RADIUS MUST EXCEED
*** *** THE CORE's, *** SO THE CORE IS **INSIDE** IT AND **NOT** EXPOSED;
*** *** *** (5) *** IT MUST BE **AT LEAST** THE AUTHOR's ROOT FACE's AREA --
*** *** *** THE AUTHOR's ARM **WORKS**, *** SO A FACE **SMALLER** THAN HIS IS
*** *** *** **NOT** PROVEN; *** *** AND (6) *** THE NEGATIVE CONTROL: *** A
*** *** BLOCK THAT BARELY EXCEEDS THE CORE MUST BE **REJECTED**. *** *** SEE
*** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].

Run:  python.exe -X utf8 v30_rootblock.py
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

#: THE ROOT BLOCK's RADIUS. *** AND IT IS **A PARAMETER**, *** NOT A
#: CONSTANT, *** AND IT IS **THE LEVER**: *** THE BASE's MOMENT IS FIXED BY
#: *** THE ARM, *** AND THE BLOCK's **SECTION MODULUS** GROWS AS `r^3`, *** SO
#: *** A BIGGER BLOCK SPREADS THE LOAD OVER MORE OF THE BASE. *** *** AND
#: *** **THE AUTHOR's** ROOT BLOCK IS **r 7.787 .. 10.521** (*** A FLAT
#: *** THREE-LOBE, *** NOT A CIRCLE ***), *** AND ITS Z IS **497.0 mm³**.
#: *** *** OURS MUST EXCEED **THE CORE's** RADIUS (*** 6.574 mm AT THE NEW
#: *** *** POINT ***), *** AND **14 mm** GIVES A FACE OF **473.15 mm²** --
#: *** *** **2.84x** THE AUTHOR's -- AND A Z OF **2414.7 mm³**, *** WHICH
#: *** *** CARRIES THE BASE's MOMENT AT **1.25 MPa**, *** A MARGIN OF
#: *** *** **16.5x**. *** *** SEE
#: *** [[v29-root-flange-on-the-measured-section]].
#:
#: *** AND IT IS **AN IMPORT**, *** NOT A COPY: *** THE EXPORT BUILDS THE
#: *** ROOT BLOCK TOO, *** AND **TWO COPIES** OF A CONSTANT **DRIFT**. *** ***
#: *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
R_BLOCK = vconst.ROOT_BLOCK_SCALE

#: THE ROOT BLOCK's FLANGE LENGTH, ALONG THE AXIS. *** AND IT IS **SHORT**:
#: *** THE MOMENT IS **ABOUT THE AXIS**, *** SO A SHORT FLANGE SPREADS IT AND
#: *** A LONG ONE ONLY ADDS MASS. *** *** AND THE AUTHOR's OWN ROOT BLOCK IS
#: *** **13.86 mm** LONG, *** OF WHICH THE FLANGE (*** FROM THE NECK TO THE
#: *** FACE ***) IS ABOUT **3 mm**. *** *** OURS IS **8 mm**, *** WHICH IS
#: *** **PRINTED** ON ONE PASS AND **CLAMPED** FLAT.
L_BLOCK = vconst.ROOT_BLOCK_L

#: THE AUTHOR's ROOT FACE, MEASURED FROM HIS STL. *** AND IT IS **THE
#: ANCHOR**: *** HIS ARM **WORKS**, *** SO A FACE **SMALLER** THAN HIS IS **NOT
#: *** PROVEN. *** *** SEE
#: *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
THE_AUTHOR_FACE_AREA = 166.8334
THE_AUTHOR_FACE_R_MIN = 7.787
THE_AUTHOR_FACE_R_MAX = 10.5207
THE_AUTHOR_FACE_Z = 496.9979


def the_root_loads():
    """THE LOADS **THE BASE** MUST REACT, READ FROM THE ROOT-LOAD
    ARTEFACT.

    *** AND IT IS **REFUSED** IF IT IS **STALE**, *** SO THE ROOT BLOCK CAN
    *** NEVER BE BUILT ON A **SUPERSEDED** MOMENT. *** *** SEE
    *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    """
    import v30_fresh as fresh
    d = fresh.the_load("root_load")
    rl = d["the_root_loads"]
    return {"the_m_base": rl["the_m_base"],
            "the_x_root": rl["the_x_root"],
            "the_m_weight": rl["the_m_weight"],
            "the_m_cable": rl["the_m_cable"]}


def the_author_face(scale):
    """THE **AUTHOR's ROOT FACE**, SCALED.

    *** AND IT IS **THE AUTHOR's EXACT POLYGON**, *** MEASURED FROM HIS
    *** *** OWN STL** (*** THE COMPONENT AT x -172.80 .. -158.94 ***, *** THE
    *** *** ROOT FACE AT x -158.94 ***): *** **NINE** POINTS IN THE FACE's
    *** *** OWN CENTRE's FRAME ***:
    ***
    ***     (-6.2578, -4.6343)   (-7.2178, -4.6343)   (-7.2178, -4.3343)
    ***     (-7.2178,  5.7928)   ( 7.8222,  5.7928)   ( 8.7822,  5.7928)
    ***     ( 8.7822,  5.4928)   ( 8.7822, -4.6343)   (-6.2578, -4.6343)
    ***
    *** *** WHICH IS A **FLAT SLOT**: *** **16.0 x 10.43 mm**, *** WITH A
    *** *** **0.96 x 0.30 mm** NOTCH **AT ONE CORNER**. *** *** AND IT IS
    *** *** **NOT ROUND**, *** AND IT IS **NOT** THE DRUM's THREE-LOBE: *** IT
    *** *** IS A **CLAMPING FACE**, *** FLAT **BECAUSE THE BASE's FLANGE IS
    *** *** FLAT**. *** *** SEE
    *** *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]]
    *** *** AND [[v29-root-flange-on-the-measured-section]].
    ***
    *** *** AND **THE SCALE** IS **THE LEVER**: *** THE BASE's MOMENT IS
    *** *** FIXED BY THE ARM, *** AND THE FACE's **SECTION MODULUS** GROWS AS
    *** *** `scale^3`, *** SO A BIGGER FACE SPREADS THE LOAD. *** *** AND THE
    *** *** SCALE MUST BE **BIG ENOUGH** FOR **THE CORE** TO FIT INSIDE (***
    *** *** THE CORE's RADIUS AT THE ROOT IS **6.574 mm** ***), *** AND THE
    *** *** CORE MUST BE **BURIED** IN THE FACE, *** NOT EXPOSED.
    """
    # *** AND IT IS **AN IMPORT**, *** NOT A COPY: *** THE CAD BUILDS THE
    # *** ROOT BLOCK's SLOT FROM **THE SAME** FUNCTION, *** AND **TWO COPIES**
    # *** OF A SHAPE **DRIFT**. *** *** SEE
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import v30_authorarm as aa
    return aa.the_root_face_polygon(scale)


def the_block_section(scale, r_core):
    """THE ROOT FACE's SECTION, AND ITS **SECTION MODULUS** ABOUT THE
    ARM's AXIS.

    *** AND THE SECTION IS **THE AUTHOR's FLAT SLOT**, *** SCALED -- *** NOT
    *** *** THE DRUM's THREE-LOBE. *** *** THE FIRST VERSION SCALED THE
    *** *** DRUM's OUTER BOUNDARY, *** BUT `the_scaled_boundary` **PINS THE
    *** *** BORE TO THE CORE**, *** SO ITS "OUTER" POLYGON CARRIES **THE
    *** *** HOLE's SEMANTICS** -- *** AND AT A SMALL SCALE ITS AREA
    *** *** **COLLAPSES** (*** 135 mm2 AT r_out **6.60**, *** WHERE THE
    *** *** SCALE FACTOR IS **0.004** ***), *** WHICH MADE THE **NEGATIVE
    *** *** CONTROL **PASS** (*** 6.84 MPa ***) *** ON A BLOCK THAT SHOULD
    *** *** HAVE FAILED. *** *** SEE
    *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]]
    *** *** AND [[the-section-must-be-a-boundary-not-a-radial-profile]].
    ***
    *** *** AND THE FACE IS **SOLID**: *** THE AUTHOR's IS (*** ONE LOOP,
    *** *** NO HOLE ***), *** AND OURS MUST BE TOO.
    """
    outer = the_author_face(scale)
    n = len(outer)
    area = 0.0
    ixx = 0.0
    iyy = 0.0
    for k in range(n):
        x0, y0 = outer[k]
        x1, y1 = outer[(k + 1) % n]
        cr = x0 * y1 - x1 * y0
        area += cr
        iyy += (x0 * x0 + x0 * x1 + x1 * x1) * cr
        ixx += (y0 * y0 + y0 * y1 + y1 * y1) * cr
    area = abs(area * 0.5)
    ixx = abs(ixx / 12.0)
    iyy = abs(iyy / 12.0)
    i_pol = ixx + iyy
    r_out = max(math.hypot(p[0], p[1]) for p in outer)
    z = i_pol / r_out
    return {"the_area": area, "the_i": i_pol, "the_r_out": r_out, "the_z": z,
            "the_outer": outer,
            "the_r_max": r_out,
            "the_r_min": min(math.hypot(p[0], p[1]) for p in outer)}


def main() -> int:
    print("=" * 78)
    print()
    print("THE ROOT BLOCK, IN THE AUTHOR's FORM")
    print()
    print("=" * 78)
    print()

    import _v30_design3 as dz
    import v30_authorarm as aa

    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    scale = aa._the_core_scale(st, rc)
    s_root = st[-1]
    x_root = s_root["the_x"] + 0.5 * s_root["the_len"]
    r_core_end = aa._the_core_radius(x_root, rc, st, scale)
    loads = the_root_loads()

    print("THE ARM's ROOT END:")
    print("  the root face at x %.4f, the core's radius there %.4f mm"
          % (x_root, r_core_end))
    print("  the base must react %.4f N.mm" % loads["the_m_base"])
    print()
    print("THE AUTHOR's ROOT BLOCK, MEASURED FROM HIS STL:")
    print("  the root face: the area %.4f mm2, the r %.3f..%.3f, SOLID"
          % (THE_AUTHOR_FACE_AREA, THE_AUTHOR_FACE_R_MIN,
             THE_AUTHOR_FACE_R_MAX))
    print("  its Z %.4f mm3, and it carries 10630 N.mm" % THE_AUTHOR_FACE_Z)
    print()
    print("THE ROOT BLOCK:")
    print("  the face's scale %.3f (the author's own is 1.0), the flange %.3f mm"
          % (R_BLOCK, L_BLOCK))
    sec = the_block_section(R_BLOCK, r_core_end)
    print("  the face's area %.4f mm2 (%.2fx the author's), the Z %.4f mm3 "
          "(%.2fx his)"
          % (sec["the_area"], sec["the_area"] / THE_AUTHOR_FACE_AREA,
             sec["the_z"], sec["the_z"] / THE_AUTHOR_FACE_Z))
    sig = loads["the_m_base"] / sec["the_z"]
    print("  the face's stress %.4f MPa against %.2f -> a margin of %.3fx"
          % (sig, vconst.STRENGTH, vconst.STRENGTH / sig))
    print()

    notes = []

    # ---- 1) THE FACE MUST BE SOLID -----------------------------------
    # *** THE CHECK IS **THE WIRE COUNT ON THE FACE**, *** *** NOT** AN
    # *** INFERENCE FROM A VOLUME. *** *** A PROBE-CYLINDER's VOLUME TEST
    # *** SAID "28.9 % REMOVED" FOR A **PERFECTLY SOLID** BLOCK (*** BECAUSE
    # *** THE PROBE CUT THE BLOCK's OWN BORE OUT ***), *** SO THE VOLUME
    # *** TEST MEASURED **THE WRONG THING**. *** *** SEE
    # *** [[a-probe-that-is-a-hole-must-be-measured-against-the-uncut-material]].
    import cadquery as cq
    secn = aa.the_true_section()
    solid = aa.build_the_root_block(s_root, rc[-1], r_core_end, secn,
                                    R_BLOCK, L_BLOCK)
    bb = solid.BoundingBox()
    print("THE BLOCK AS BUILT: x %.3f..%.3f, the volume %.3f mm3"
          % (bb.xmin, bb.xmax, solid.Volume()))
    face = solid.faces(cq.selectors.NearestToPointSelector((x_root, 0, 0)))
    n_wires = len(face.Wires())
    solid_face = (n_wires == 1)
    notes.append(ck.the_guarded(
        "the ROOT's FACE must be SOLID -- a face with a hole in it cannot be "
        "clamped, and the core must be inside it and not exposed",
        "the root's face is ONE closed wire of %.4f mm2, so it is solid"
        % face.Area(),
        "the root's face has %d wires of %.4f mm2, so it is not solid"
        % (n_wires, face.Area()),
        solid_face))
    print("  [%s] the root's face is SOLID: it has %d wire of %.4f mm2"
          % ("PASS" if solid_face else "FAIL", n_wires, face.Area()))

    # ---- 2) THE FACE MUST BE FLAT AND PERPENDICULAR -------------------
    flat = abs(face.normalAt().x) > 0.999
    notes.append(ck.the_guarded(
        "the ROOT's FACE must be FLAT and PERPENDICULAR to the arm's axis -- "
        "the base clamps on it, and a tilted face clamps on a corner",
        "the face's normal is (%.4f, %.4f, %.4f), so it is flat and "
        "perpendicular" % (face.normalAt().x, face.normalAt().y,
                           face.normalAt().z),
        "the face's normal is (%.4f, %.4f, %.4f), so it is not flat and "
        "perpendicular" % (face.normalAt().x, face.normalAt().y,
                           face.normalAt().z),
        flat))
    print("  [%s] the root's face is flat and perpendicular: the normal is "
          "(%.4f, %.4f, %.4f)"
          % ("PASS" if flat else "FAIL", face.normalAt().x, face.normalAt().y,
             face.normalAt().z))

    # ---- 3) THE SECTION MODULUS MUST CARRY THE MOMENT ----------------
    notes.append(ck.the_guarded(
        "the ROOT BLOCK's SECTION must carry the base's moment -- the block "
        "exists to spread the base's moment over a clampable face",
        "the face carries %.4f MPa of %.2f, a margin of %.3fx"
        % (sig, vconst.STRENGTH, vconst.STRENGTH / sig),
        "the face carries %.4f MPa of %.2f" % (sig, vconst.STRENGTH),
        sig <= vconst.STRENGTH))
    print("  [%s] the block's section carries the base's moment: %.4f MPa of "
          "%.2f (a margin of %.3fx)"
          % ("PASS" if sig <= vconst.STRENGTH else "FAIL", sig,
             vconst.STRENGTH, vconst.STRENGTH / sig))

    # ---- 4) THE BLOCK MUST EXCEED THE CORE ----------------------------
    notes.append(ck.the_guarded(
        "the ROOT FACE's INNER RADIUS must exceed the core's -- otherwise "
        "the core is exposed and there is no solid face to clamp",
        "the face's inner r %.4f mm exceeds the core's %.4f mm"
        % (sec["the_r_min"], r_core_end),
        "the face's inner r %.4f mm does not exceed the core's %.4f mm"
        % (sec["the_r_min"], r_core_end),
        sec["the_r_min"] > r_core_end))
    print("  [%s] the face's inner r %.4f exceeds the core's %.4f"
          % ("PASS" if sec["the_r_min"] > r_core_end else "FAIL",
             sec["the_r_min"], r_core_end))

    # ---- 5) AND IT MUST BE AT LEAST THE AUTHOR's FACE ----------------
    # *** THE AUTHOR's ARM **WORKS**, *** SO A ROOT FACE **SMALLER** THAN
    # *** HIS IS **NOT PROVEN**. *** *** THIS IS **THE ANCHOR**. *** *** SEE
    # *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
    big = face.Area() >= THE_AUTHOR_FACE_AREA
    notes.append(ck.the_guarded(
        "the ROOT's FACE must be AT LEAST the author's -- the author's arm "
        "WORKS, so a smaller face is not proven",
        "our face is %.4f mm2 and the author's is %.4f mm2"
        % (face.Area(), THE_AUTHOR_FACE_AREA),
        "our face is %.4f mm2 and the author's is %.4f mm2"
        % (face.Area(), THE_AUTHOR_FACE_AREA),
        big))
    print("  [%s] the root's face %.4f mm2 is at least the author's %.4f mm2"
          % ("PASS" if big else "FAIL", face.Area(), THE_AUTHOR_FACE_AREA))

    # ---- 6) THE NEGATIVE CONTROL: A BLOCK THAT BARELY CLEARS THE CORE --
    # *** A BLOCK THAT **DOES NOT EXCEED** THE CORE MUST BE **REJECTED**,
    # *** AND THE CHECK MUST NOTICE. *** *** SEE
    # *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    # ***
    # *** *** AND THE CONTROL's BLOCK MUST BE **STILL POSITIVE**: *** THE
    # *** *** FIRST VERSION CHOSE `0.80 * r_core`, *** BUT A BLOCK **UNDER**
    # *** *** THE CORE's RADIUS MAKES THE AFFINE SCALING's `k` **NEGATIVE**
    # *** *** (*** `k = (r_out - r_core)/(r_out_ref - r_bore_ref)` ***), *** AND
    # *** *** THE **SECTION's** SIGNS FLIP, *** SO THE CONTROL REPORTED
    # *** *** **-12.84 MPa** -- *** A **NEGATIVE** STRESS, *** WHICH IS
    # *** *** **NOT** A FAILURE *** BUT **A SIGN ERROR**. *** *** AND A
    # *** *** CONTROL THAT PASSES **FOR THE WRONG REASON** IS **NOT** A
    # *** *** CONTROL. *** *** SEE
    # *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    # *** THE CONTROL's SCALE IS **THE SMALLEST** THAT STILL **COVERS** THE
    # *** CORE: *** AT **0.90** THE FACE's INNER RADIUS IS **7.0083**, *** AND
    # *** AT **0.80** IT IS **6.2296** -- *** **UNDER** THE CORE's **6.574**,
    # *** *** SO THE CORE WOULD **STICK OUT** AND THE FACE WOULD BE **A
    # *** *** RING**, *** WHICH **CANNOT BE CLAMPED**. *** *** AND ITS
    # *** *** STRESS IS **11.82 MPa**, *** WHICH **IS** UNDER THE LIMIT -- *** SO
    # *** *** THE **STRENGTH** CHECK ALONE **WOULD ACCEPT IT**, *** AND THE
    # *** *** ONLY **THING** THAT REJECTS IT IS **THE CORE COVERING**. *** ***
    # *** *** AND **THAT IS THE POINT**: *** THE CONTROL MUST BE **REJECTED
    # *** *** BY THE **WHOLE RULE**, *** NOT BY ONE PART OF IT. *** *** SEE
    # *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    bad_scale = 0.80
    bad_sec = the_block_section(bad_scale, r_core_end)
    bad_sig = loads["the_m_base"] / bad_sec["the_z"]
    bad_ok = (bad_sec["the_r_min"] > r_core_end
              and bad_sig <= vconst.STRENGTH)
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: a face too small to bury the core must be "
        "REJECTED -- a check that accepts it is a check that cannot fail",
        "a face at the scale %.2f has an inner r of %.4f mm, under the "
        "core's %.4f, and the check noticed"
        % (bad_scale, bad_sec["the_r_min"], r_core_end),
        "a face at the scale %.2f has an inner r of %.4f mm, under the "
        "core's %.4f, and the check was blind to it"
        % (bad_scale, bad_sec["the_r_min"], r_core_end),
        not bad_ok))
    print("  [%s] the NEGATIVE CONTROL fired: a face at the scale %.2f has "
          "an inner r of %.4f mm, under the core's %.4f"
          % ("PASS" if not bad_ok else "FAIL", bad_scale,
             bad_sec["the_r_min"], r_core_end))

    # ---- 6b) AND THE SECTION's SIGNS MUST BE POSITIVE -----------------
    notes.append(ck.the_guarded(
        "the SECTION's AREA and SECOND MOMENT must be POSITIVE -- a negative "
        "one is a sign error, and a negative stress is not a pass",
        "the section's area is %.4f mm2 and its Z is %.4f mm3, both positive"
        % (sec["the_area"], sec["the_z"]),
        "the section's area is %.4f mm2 and its Z is %.4f mm3"
        % (sec["the_area"], sec["the_z"]),
        sec["the_area"] > 0.0 and sec["the_z"] > 0.0))
    print("  [%s] the section's area and Z are positive"
          % ("PASS" if (sec["the_area"] > 0.0 and sec["the_z"] > 0.0)
             else "FAIL"))

    # ---- 7) AND THE BLOCK MUST FIT THE PRINT ---------------------------
    seg_dia = 2.0 * s_root["the_r_out"]
    face_w = 2.0 * 8.7822 * R_BLOCK
    fits = face_w < seg_dia
    notes.append(ck.the_guarded(
        "the ROOT BLOCK must fit the last segment's width -- it is printed "
        "with the arm, and the root drum already sets that width",
        "the face is %.2f mm across and the segment is %.2f mm across"
        % (face_w, seg_dia),
        "the face is %.2f mm across and the segment is only %.2f mm across"
        % (face_w, seg_dia),
        fits))
    print("  [%s] the face fits the segment: %.2f mm across against %.2f mm"
          % ("PASS" if fits else "FAIL", face_w, seg_dia))

    artefact = ck.the_artefact(notes, **{
        "the_r_block": R_BLOCK,
        "the_l_block": L_BLOCK,
        "the_core_r_end": r_core_end,
        "the_m_base": loads["the_m_base"],
        "the_section": sec,
        "the_face_area": face.Area(),
        "the_face_wires": n_wires,
        "the_face_stress": sig,
        "the_face_margin": vconst.STRENGTH / sig,
        "the_author_face_area": THE_AUTHOR_FACE_AREA,
        "the_author_face_z": THE_AUTHOR_FACE_Z,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_rootblock.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_rootblock.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
