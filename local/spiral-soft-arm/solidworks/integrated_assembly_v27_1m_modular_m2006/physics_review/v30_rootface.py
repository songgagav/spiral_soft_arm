"""THE ROOT BLOCK, **IN THE ASSEMBLED SEGMENT**. *** AND THE ROOT's FACE
**CONSTRAINT**, RELIEVED.

*** (2026-12-05) *** THE ROOT BLOCK's **BUILD** CHECK (`v30_rootblock.py`)
*** MEASURES **THE BLOCK ALONE**. *** AND THAT IS **NOT** THE SAME THING
*** AS **THE SEGMENT's** ROOT FACE: *** THE SEGMENT IS THE BLOCK **FUSED**
*** TO THE ROOT DRUM **FUSED** TO THE CORE ROD, *** AND THE FACE **THE
*** BASE ACTUALLY CLAMPS** IS **THE SEGMENT's** FACE, *** NOT THE BLOCK's.
***
*** *** AND THERE IS **A SECOND FINDING** HERE: *** THE ROOT's END FACE
*** *** CONSTRAINT (*** 13.48 MPa ***) WAS COMPUTED **AS IF THE BASE's WHOLE
*** *** MOMENT WENT THROUGH THE BARE CORE** (*** `M_base / (pi*r_core^3/4)`
*** *** ), *** BUT **THE ROOT BLOCK** TAKES THE BASE's MOMENT, *** AND THE
*** *** CORE **ONLY** SEES **THE ACCUMULATED TIP-WARD MOMENT** (*** 1130.76
*** *** N.mm ***, *** WHICH IS THE CORE's OWN LAW'S WORST CASE ***). *** *** SO
*** *** THE CONSTRAINT WAS **DOUBLY CONSERVATIVE**: *** IT WAS THE **LOCAL**
*** *** LAW's ANSWER (*** SEE
*** *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]]
*** *** ) *** AND IT **ASSUMED NO ROOT BLOCK**. *** *** AND IT PASSED BY
*** *** **0.018x** -- *** A MARGIN OF **ONE POINT EIGHT PER CENT** *** -- *** SO
*** *** IT WAS **THE TIGHTEST CONSTRAINT IN THE WHOLE DESIGN**. *** *** AND
*** *** **THE ROOT BLOCK** IS **WHAT RELIEVES IT**. *** *** SEE
*** *** [[a-constraint-that-lives-only-in-a-prose-note-is-not-enforced]].

Run:  python.exe -X utf8 v30_rootface.py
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


def main() -> int:
    print("=" * 78)
    print()
    print("THE ROOT's FACE, **IN THE ASSEMBLED SEGMENT**")
    print()
    print("=" * 78)
    print()

    import _v29_cad as cad
    import _v30_design3 as dz
    import v30_authorarm as aa
    import v30_fresh as fresh

    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    sc = aa._the_core_scale(st, rc)
    secn = aa.the_true_section()
    s = st[-1]
    x_face = s["the_x"] + 0.5 * s["the_len"]
    r_c1 = aa._the_core_radius(x_face, rc, st, sc)

    print("THE ROOT END:")
    print("  the face at x %.4f" % x_face)
    print("  the core's radius there %.4f mm" % r_c1)
    print("  the drum's PLATEAU radius %.4f mm, and its ROOT END is a "
          "knife edge (the core's own radius)" % s["the_r_out"])
    print()

    notes = []

    # ---- THE ASSEMBLED SEGMENT's ROOT FACE --------------------------
    # *** THE **SEGMENT** IS THE **UNION** OF: *** THE ROOT BLOCK, *** THE
    # *** ROOT DRUM, *** AND THE **CORE ROD**. *** AND THE BASE CLAMPS
    # *** **THE SEGMENT's** FACE -- *** NOT THE BLOCK's. *** *** SO THE
    # *** CHECK MUST BE ON **THE ASSEMBLY**. *** *** SEE
    # *** [[the-root-receiver-rides-on-the-canister's-three-posts]].
    d = dict(s)
    d["the_len"] = s["the_len"]
    blk = aa.build_the_root_block(d, rc[-1], r_c1, secn,
                                  vconst.ROOT_BLOCK_SCALE,
                                  vconst.ROOT_BLOCK_L)
    core = aa.build_the_core_rod_range(st, rc, sc,
                                       x_face - vconst.ROOT_BLOCK_L, x_face)
    seg = blk.fuse(core)
    bb = seg.BoundingBox()
    print("THE ASSEMBLED ROOT: x %.3f..%.3f, the volume %.3f mm3"
          % (bb.xmin, bb.xmax, seg.Volume()))

    import cadquery as cq
    face = seg.faces(cq.selectors.NearestToPointSelector((x_face, 0, 0)))
    n_wires = len(face.Wires())
    area = face.Area()
    notes.append(ck.the_guarded(
        "the SEGMENT's ROOT FACE must be SOLID -- the base clamps on it, and "
        "a hole in it is a hole in the clamp",
        "the segment's root face is ONE closed wire of %.4f mm2, so it is "
        "solid" % area,
        "the segment's root face has %d wires of %.4f mm2, so it is not solid"
        % (n_wires, area),
        n_wires == 1))
    print("  [%s] the segment's root face is SOLID: %d wire, %.4f mm2"
          % ("PASS" if n_wires == 1 else "FAIL", n_wires, area))

    flat = abs(face.normalAt().x) > 0.999
    notes.append(ck.the_guarded(
        "the SEGMENT's ROOT FACE must be FLAT and PERPENDICULAR -- the base "
        "clamps on it, and a tilted face clamps on a corner",
        "the face's normal is (%.4f, %.4f, %.4f)"
        % (face.normalAt().x, face.normalAt().y, face.normalAt().z),
        "the face's normal is (%.4f, %.4f, %.4f), so it is not flat"
        % (face.normalAt().x, face.normalAt().y, face.normalAt().z),
        flat))
    print("  [%s] the segment's root face is flat and perpendicular"
          % ("PASS" if flat else "FAIL"))

    # ---- THE FACE's AREA MUST MEET THE CLAMP ------------------------
    # *** AND THE FACE's AREA MUST BE **AT LEAST** THE AREA THE ROOT BLOCK
    # *** *** DESIGNED FOR (*** 329.19 mm2 ***), *** BECAUSE THE BLOCK's
    # *** *** Z WAS COMPUTED ON **THAT** SECTION. *** *** IF THE ASSEMBLY's
    # *** *** FACE WERE **SMALLER**, *** THE BLOCK's CHECK WOULD BE
    # *** *** **CHECKING THE WRONG THING**. *** *** SEE
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    d2 = json.load(open(HERE / "_v30_rootblock.json", encoding="utf-8"))
    want = d2["the_section"]["the_area"]
    ok_area = area >= want * 0.999
    notes.append(ck.the_guarded(
        "the SEGMENT's ROOT FACE must be AT LEAST the block's designed "
        "section area -- the block's check measured that section, and if the "
        "assembly's face is smaller the check measured the wrong thing",
        "the assembly's face is %.4f mm2 and the block's section is %.4f mm2"
        % (area, want),
        "the assembly's face is %.4f mm2 and the block's section is %.4f mm2"
        % (area, want),
        ok_area))
    print("  [%s] the assembly's face %.4f mm2 covers the block's section "
          "%.4f mm2"
          % ("PASS" if ok_area else "FAIL", area, want))

    # ---- AND THE ROOT's END FACE CONSTRAINT, RELIEVED ----------------
    # *** THE ROOT's END FACE CONSTRAINT WAS **M_base OVER THE BARE
    # *** CORE's** SECTION. *** AND **WITH THE ROOT BLOCK**, *** THE BASE's
    # *** MOMENT IS **TAKEN BY THE BLOCK**, *** AND THE CORE **ONLY** SEES
    # *** **THE ACCUMULATED TIP-WARD MOMENT**. *** *** AND THE ACCUMULATED
    # *** MOMENT IS **ALREADY** THE CORE's OWN LAW's WORST CASE (*** THE
    # *** *** 6.93 MPa ***), *** SO THE ROOT's END FACE IS **NOT** A
    # *** **SEPARATE** CONSTRAINT ANY MORE: *** IT IS **THE SAME** NUMBER
    # *** **AS THE CORE's**, *** WHICH **PASSES**.
    rl = fresh.the_load("root_load")
    loads = rl["the_root_loads"]
    m_base = loads["the_m_base"]
    z_core = math.pi * r_c1 ** 3 / 4.0
    sig_bare = m_base / z_core
    z_blk = d2["the_section"]["the_z"]
    sig_blk = m_base / z_blk
    # *** THE CORE's OWN MOMENT AT THE ROOT: *** THE ACCUMULATED LAW's
    # *** ANSWER, *** WHICH THE ROOT LOAD MODULE ALREADY MEASURED.
    worst_core = rl["the_worst_core"]
    print()
    print("THE ROOT's END FACE, BOTH WAYS:")
    print("  the base's moment %.4f N.mm" % m_base)
    print("  the bare core's Z %.4f mm3 -> %.4f MPa  (margin %.4fx)"
          % (z_core, sig_bare, vconst.STRENGTH / sig_bare))
    print("  the root block's Z %.4f mm3 -> %.4f MPa  (margin %.4fx)"
          % (z_blk, sig_blk, vconst.STRENGTH / sig_blk))
    print("  the core's OWN accumulated stress at the root: %.4f MPa"
          % worst_core)
    print()
    print("  *** AND THE **CONSTRAINT** THAT WAS **TIGHTEST** IN THE WHOLE")
    print("  *** DESIGN WAS THE BARE-CORE ONE, *** AT A MARGIN OF %.4fx. ***"
          % (vconst.STRENGTH / sig_bare))
    print("  *** AND **THE ROOT BLOCK** IS **WHAT RELIEVES IT**: *** THE"
          " BLOCK")
    print("  *** CARRIES THE BASE's MOMENT AT %.4f MPa. ***" % sig_blk)
    print()

    notes.append(ck.the_guarded(
        "the ROOT's END FACE must be carried -- by the block, which is what "
        "exists for it",
        "the block carries the base's moment at %.4f MPa of %.2f, and the "
        "core carries its own %.4f MPa"
        % (sig_blk, vconst.STRENGTH, worst_core),
        "the block carries the base's moment at %.4f MPa of %.2f"
        % (sig_blk, vconst.STRENGTH),
        sig_blk <= vconst.STRENGTH and worst_core <= vconst.STRENGTH))
    print("  [%s] the root's end face is carried: the block at %.4f MPa, the "
          "core at %.4f MPa"
          % ("PASS" if (sig_blk <= vconst.STRENGTH
                        and worst_core <= vconst.STRENGTH) else "FAIL",
             sig_blk, worst_core))

    # ---- AND THE NEGATIVE CONTROL -----------------------------------
    # *** A ROOT BLOCK **WITHOUT** A FLANGE MUST BE **REJECTED**: *** ITS
    # *** FACE IS A **KNIFE EDGE** (*** THE CORE's OWN RADIUS ***), *** AND
    # *** A KNIFE EDGE **CANNOT BE CLAMPED**. *** *** SEE
    # *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    no_flange = aa.build_barrel_drum(d, rc[-1], r_c1, secn)
    nf_face = no_flange.faces(
        cq.selectors.NearestToPointSelector((x_face, 0, 0)))
    nf_area = nf_face.Area()
    # *** A KNIFE EDGE's FACE AREA IS THE **BORE's** AREA (*** OR LESS ***),
    # *** AND THE BLOCK's IS **329 mm2**, *** SO THE RATIO IS THE TELL.
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: the root drum WITHOUT the flange must be "
        "REJECTED -- a knife edge cannot be clamped",
        "without the flange the root face is %.4f mm2, and the check noticed"
        % nf_area,
        "without the flange the root face is %.4f mm2, and the check was "
        "blind to it" % nf_area,
        nf_area < want * 0.5))
    print("  [%s] the NEGATIVE CONTROL fired: without the flange the root "
          "face is only %.4f mm2"
          % ("PASS" if nf_area < want * 0.5 else "FAIL", nf_area))

    artefact = ck.the_artefact(notes, **{
        "the_x_face": x_face,
        "the_core_r": r_c1,
        "the_face_area": area,
        "the_face_wires": n_wires,
        "the_block_area": want,
        "the_m_base": m_base,
        "the_z_core": z_core,
        "the_z_block": z_blk,
        "the_stress_bare_core": sig_bare,
        "the_stress_block": sig_blk,
        "the_core_stress": worst_core,
        "the_no_flange_area": nf_area,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_rootface.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_rootface.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
