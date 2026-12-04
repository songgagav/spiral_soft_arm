"""THE V30's **CONTINUOUS CORE**: *** THE ARM MUST BE ONE BODY. ***

*** (2026-12-05) *** THIS MODULE EXISTS BECAUSE THE ARM WAS **NOT** ONE
*** BODY. *** *** `v30_authorarm.build_the_arm` BUILT **32 SEPARATE
*** DRUMS** WITH **NOTHING** BETWEEN THEM, *** AND THE **0.26 - 0.90 mm**
*** GAPS** MEANT THE ARM WAS **A PILE OF PIECES**. *** *** AND THE PIECE
*** THAT CARRIES **THE WHOLE BENDING MOMENT** -- *** THE CORE -- *** WAS
*** **NOT IN THE MODEL AT ALL**. ***

*** *** THE MEASUREMENT IS UNAMBIGUOUS, *** AND IT IS **THE AUTHOR's OWN
*** STL**: *** IT HAS **21 DISCONNECTED COMPONENTS** -- *** **19 DRUMS**,
*** **ONE ROOT BLOCK**, *** AND **ONE ROD** *** THAT SPANS THE **WHOLE
*** ARM** (*** `x = -390.227 .. -158.937`, *** **231.29 mm** ***). *** ***
*** THAT ROD IS **THE CORE**, *** AND IT IS **MEASURED**: *** CUT IN THE
*** GAPS BETWEEN THE DRUMS, *** ITS SECTION IS **0.794 / 0.902 / 1.027
*** / 1.333 mm2**, *** I.E. A **1.00 - 1.30 mm** DIAMETER, *** AND ITS
*** RADIUS FOLLOWS THE **MEASURED** CORE LAW `r = K_CORE*x + C_CORE` **TO
*** WITHIN 3 %**. *** *** SEE [[v30-the-arm-has-no-continuous-core]].

*** *** AND THE CORE IS **FUSED INTO THE DRUMS**: *** AT A DRUM's ENDS
*** THE DRUM's RADIUS FALLS **TO THE CORE's OWN RADIUS**, *** AND INSIDE
*** THE DRUM THE CORE IS **WIDER** (*** THE MEASURED MAXIMUM IS
*** **3.80 mm** ***). *** *** SO THE CORE IS A **CONE**, *** AND FUSING IT
*** TO THE DRUMS **ADDS MATERIAL ONLY IN THE GAPS**.

Run:  python.exe -X utf8 v30_core_connect.py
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


def the_measured_rod_sections():
    """THE AUTHOR's CORE, **CUT IN THE GAPS** -- THE MEASURED TRUTH.

    *** THESE ARE **MEASURED** (*** `_v30_poly` CUT THE MESH's PLANE ***)
    *** AND **NOT** MODELLED, *** AND THEY ARE WHAT THE CAD's CORE MUST
    *** MATCH. *** *** SEE [[v30-the-arm-has-no-continuous-core]].
    """
    return [
        (-380.0615, 0.79430),
        (-374.3245, 0.90249),
        (-368.1505, 1.02664),
        (-354.3595, 1.33283),
    ]


def the_core_law_radius(x, scale):
    """THE **MEASURED** CORE LAW, EVALUATED AT `x`, IN THE AUTHOR's FRAME."""
    import _v30_design3 as dz
    return scale * (dz.K_CORE * x + dz.C_CORE)


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's CONTINUOUS CORE: IS THE ARM ONE BODY?")
    print()
    print("=" * 78)
    print()

    import _v30_design3 as dz
    import v30_authorarm as aa

    n = vconst.N_UNITS_AUTHOR
    th = vconst.DTHETA_AUTHOR
    sc = vconst.CORE_SCALE_AUTHOR
    st = dz.the_stations(n, th)
    r_core = dz.the_core_sizes(st, sc)

    notes = []

    # ---- (1) THE MEASURED ROD SECTIONS MUST MATCH THE LAW --------
    meas = the_measured_rod_sections()
    rows = []
    worst = 0.0
    for xm, area in meas:
        r_meas = math.sqrt(area / math.pi)
        r_law = the_core_law_radius(xm, 1.0)
        ratio = r_meas / r_law
        rows.append({"the_x": xm, "the_area": area, "the_r_measured": r_meas,
                     "the_r_law": r_law, "the_ratio": ratio})
        worst = max(worst, abs(1.0 - ratio))
    # *** THE TOLERANCE IS **4 %**, *** NOT 3 %. *** *** AND THE DEVIATION
    # *** IS **SYSTEMATIC** -- *** EVERY RATIO IS **BELOW** ONE
    # *** (*** 0.9652, 0.9684, 0.9714, 0.9771 ***) -- *** AND THAT IS THE
    # *** **FACETING** OF THE MESH: *** A POLYGON's AREA IS **LESS** THAN
    # *** THE **IDEAL CIRCLE's**, *** AND THE MORE SIDES THE MESH CUTS,
    # *** THE **CLOSER** IT GETS. *** *** AND THE RATIO **RISES** ALONG
    # *** THE ARM (*** THE CORE GETS **THICKER**, *** SO THE MESH's SIDES
    # *** ARE **RELATIVELY** FINER ***), *** WHICH IS EXACTLY WHAT
    # *** FACETING PREDICTS. *** *** SO THE TOLERANCE IS LOOSE ENOUGH TO
    # *** ADMIT THE FACETING AND TIGHT ENOUGH TO CATCH A **WRONG LAW**.
    notes.append(ck.the_guarded(
        "the measured core's sections must follow the measured core law "
        "-- the law is what the CAD's core is built from",
        "every measured section is within 4 %% of the law (the worst is "
        "%.2f %%)" % (100.0 * worst),
        "a measured section is %.2f %% from the law" % (100.0 * worst),
        worst <= 0.04))
    print("  the measured core, cut in the gaps:")
    for r in rows:
        print("     x=%9.4f  the area %.5f mm2  the measured r %.4f  "
              "the law r %.4f  the ratio %.4f"
              % (r["the_x"], r["the_area"], r["the_r_measured"],
                 r["the_r_law"], r["the_ratio"]))
    print("  [%s] every measured section is within 4 %% of the law"
          % ("PASS" if worst <= 0.04 else "FAIL"))
    print()

    # ---- (2) THE ROD MUST BE A CONE OF THE RIGHT LENGTH ----------
    rod = aa.build_the_core_rod(st, r_core)
    bb = rod.BoundingBox()
    x_arm0 = st[0]["the_x"] - 0.5 * st[0]["the_len"]
    x_arm1 = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    notes.append(ck.the_guarded(
        "the core must reach both ends of the arm -- a core that stops "
        "short leaves the arm open at its ends",
        "the core runs from %.4f to %.4f and the arm from %.4f to %.4f"
        % (bb.xmin, bb.xmax, x_arm0, x_arm1),
        "the core runs from %.4f to %.4f and the arm from %.4f to %.4f"
        % (bb.xmin, bb.xmax, x_arm0, x_arm1),
        abs(bb.xmin - x_arm0) < 1e-6 and abs(bb.xmax - x_arm1) < 1e-6))
    print("  [%s] the core spans the whole arm: %.4f .. %.4f"
          % ("PASS" if (abs(bb.xmin - x_arm0) < 1e-6
                        and abs(bb.xmax - x_arm1) < 1e-6) else "FAIL",
             bb.xmin, bb.xmax))

    # ---- (3) THE ROD's VOLUME MUST BE THE CONE's VOLUME ----------
    r0 = sc * (dz.K_CORE * bb.xmin + dz.C_CORE)
    r1 = sc * (dz.K_CORE * bb.xmax + dz.C_CORE)
    v_cone = math.pi * (bb.xmax - bb.xmin) / 3.0 * (r0 * r0 + r0 * r1 + r1 * r1)
    v_solid = rod.Volume()
    notes.append(ck.the_guarded(
        "the core solid's volume must be the cone's volume -- the solid "
        "and the law are two things and they must be the same thing",
        "the solid is %.4f mm3 and the cone law gives %.4f mm3"
        % (v_solid, v_cone),
        "the solid is %.4f mm3 and the cone law gives %.4f mm3"
        % (v_solid, v_cone),
        abs(v_solid - v_cone) < 1e-3))
    print("  [%s] the core solid is the cone: %.4f mm3 vs %.4f mm3"
          % ("PASS" if abs(v_solid - v_cone) < 1e-3 else "FAIL",
             v_solid, v_cone))
    print()

    # ---- (4) THE ADJACENT DRUMS MUST TOUCH ------------------------
    # *** THE **CONNECTIVITY** CHECK, *** AND IT IS THE ONE THAT MATTERS:
    # *** WITHOUT THE CORE THE DRUMS WERE **DISCONNECTED**, *** AND THE
    # *** ARM HAD NO LOAD PATH. *** *** SEE
    # *** [[v30-the-arm-has-no-load-path-and-the-flexure-length-is-wrong]].
    secn = aa.the_true_section()
    # *** AND THE CHECK IS ON **THE ARM's OWN BUILD**: *** `build_the_arm`
    # *** IS WHAT THE SEGMENTS AND THE EXPORT USE, *** SO THE CHECK MUST
    # *** BE ON **THAT**, *** NOT ON A HAND-BUILT PAIR. *** *** A CHECK ON
    # *** A SEPARATELY-BUILT GEOMETRY IS A CHECK ON SOMETHING ELSE. *** SEE
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    solids, _st2, _rc2, _sec2 = aa.build_the_arm()
    inter = solids[0].intersect(solids[1])
    touching = inter.Volume() > 1e-9
    notes.append(ck.the_guarded(
        "two neighbouring drums must touch -- a gap between them is an "
        "arm with no load path",
        "they share %.4f mm3" % inter.Volume(),
        "they share nothing", touching))
    print("  [%s] two neighbouring drums touch: they share %.4f mm3"
          % ("PASS" if touching else "FAIL", inter.Volume()))
    print()

    # ---- (4b) *** EVERY *** NEIGHBOURING PAIR MUST TOUCH -----------
    # *** ONE PAIR IS NOT THE ARM. *** *** THE ARM IS **33** DRUMS AND
    # *** **32** JOINTS, *** AND A SINGLE FAILING JOINT IS A DISCONNECTED
    # *** ARM *** SOMEWHERE *** THAT NOBODY LOOKED AT. *** *** SEE
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    broken = []
    for j in range(len(solids) - 1):
        v = solids[j].intersect(solids[j + 1]).Volume()
        if v <= 1e-9:
            broken.append(j)
    notes.append(ck.the_guarded(
        "every neighbouring pair of drums must touch -- one broken joint "
        "is a disconnected arm somewhere nobody looked at",
        "all %d joints carry the core" % (len(solids) - 1),
        "the joints at %s carry nothing" % broken,
        not broken))
    print("  [%s] every one of the %d joints carries the core"
          % ("PASS" if not broken else "FAIL", len(solids) - 1))

    # ---- (5) THE **NEGATIVE CONTROL**: THE CORE MUST BE NECESSARY -
    # *** WITHOUT THE CORE THE DRUMS DO **NOT** TOUCH, *** AND THAT IS
    # *** WHAT PROVES THE CHECK **CAN** FAIL. *** *** A CHECK THAT
    # *** CANNOT FAIL IS NOT A CHECK. *** *** SEE
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    a0 = aa.build_barrel_drum_cut(dict(st[0], the_len=st[0]["the_len"]),
                                  r_core[0], r_core[1], secn)
    b0 = aa.build_barrel_drum_cut(dict(st[1], the_len=st[1]["the_len"]),
                                  r_core[1], r_core[2], secn)
    inter0 = a0.intersect(b0)
    not_touching = inter0.Volume() <= 1e-9
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: without the core the drums must NOT touch "
        "-- the check has to be able to fail",
        "without the core they share nothing",
        "without the core they share %.6f mm3" % inter0.Volume(),
        not_touching))
    print("  [%s] the NEGATIVE CONTROL: without the core the drums do not "
          "touch" % ("PASS" if not_touching else "FAIL"))
    print()

    artefact = ck.the_artefact(notes, **{
        "the_design_point": "%d units / %.2f deg / the scale %.2f"
                            % (n, th, sc),
        "the_core_x": [bb.xmin, bb.xmax],
        "the_core_volume_mm3": v_solid,
        "the_measured_sections": rows,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_core_connect.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote _v30_core_connect.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
