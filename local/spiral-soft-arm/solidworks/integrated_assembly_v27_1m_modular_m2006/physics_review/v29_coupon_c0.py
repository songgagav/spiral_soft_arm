"""C0: THE FATIGUE COUPON. THE FIRST PRINT. THE MOST IMPORTANT ONE.

WHY THIS COUPON EXISTS AT ALL
------------------------------
**NO FATIGUE DATA EXISTS FOR THIS MATERIAL.** Neither eSUN nor Bambu
Lab publishes a fatigue limit for TPU 85A or 95A; the datasheets carry
a tensile strength (35 MPa) and an elongation at break (800 %), and
nothing about cycles. And I cannot look it up: what I used early on
as "a 12 MPa fatigue limit" was MY ESTIMATE, not a datasheet number,
and it must not be treated as one.

**AND THE ARM CYCLES.** It curls to reach and uncurls to release. The
tip's core runs at 13.72 MPa and a 16.1 % strain; the root's at
5.90 MPa and 6.9 %. If the tip's core creeps, the arm's shape drifts
and the grasp degrades -- and there would be no way to know until
after a 4-litre print and a long test.

**SO THE FIRST PRINT MEASURES IT.**

WHAT THE SPECIMEN IS
--------------------
A **cantilever bending-fatigue specimen**: a flat bar, clamped at one
end, cycled past its yield-like deflection and released.

**WHY A FLAT BAR AND NOT A ROD.** A rod in pure bending would need a
moment M applied at its tip; the bar is the same thing without the
fittings, and -- crucially -- **a flat bar can be gripped in a vice
and cycled by hand or by a simple crank**, whereas a rod's moment
needs a weight on a lever arm. The bench rig becomes trivial.

**WHY THE SPECIMEN'S GEOMETRY IS THE CORE'S.** The specimen is
scaled so that the stress at the clamp is EXACTLY the stress the
core's root sees in the arm. That is what makes the result
transferable: the coupon's failure means the arm's failure.

THE SCALING
-----------
For a cantilever of width b and thickness t, loaded by a tip force F
at a length L:

    sigma = 6 F L / (b t^2)

**AND THE STRAIN, WHICH IS THE TPU-RELEVANT NUMBER:**
    eps = sigma / E

**SO THE SPECIMEN IS SPECIFIED BY (sigma, eps, the thickness).** The
width sets the force needed, and the force is what the rig applies.

AND THE TARGET: **the tip's core's own numbers** -- 13.72 MPa and
16.1 % strain -- because that is the worst case in the arm. Plus one
specimen at 1.5x the stress, to find the margin.

THE SPECIMENS
-------------
    F1  the tip's core's stress, 13.72 MPa    the arm's worst case
    F2  the root's core's stress, 5.90 MPa     the arm's best case
    F3  1.5x the tip's stress, 20.58 MPa       the margin's edge
    F4  the same as F1, in the OTHER PRINT ORIENTATION

**F4 IS THE POINT OF THE WHOLE COUPON.** FDM prints are anisotropic:
a bar printed flat is strong along the layers and weak through them.
**AND THE CORE IN THE ARM IS PRINTED AXIALLY, so its bending stress
is in the LAYER direction.** So F1 and F4 bracket the real thing, and
the print orientation is decided by the result, not by assumption.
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
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

OUT = HERE / "_v29_coupon_c0.json"

#: the core's material, and its numbers.
E_MPA = 85.0
STRENGTH_MPA = 35.0
#: the arm's worst case (the tip's core) and its best (the root's).
TIP_STRESS_MPA = 13.72
ROOT_STRESS_MPA = 5.90

#: the specimen's proportions.
#:
#: *** THE GAUGE LENGTH IS THE WHOLE DESIGN. *** The elastic
#: deflection at the load point is
#:     delta = F L^3 / (3 E I) = 2 sigma L^2 / (E b t)
#: so for a given stress, delta grows as L^2. With L = 45 mm and a
#: 16 % strain, delta is 54 mm -- which is larger than the specimen's
#: own length, so the specimen would be bent past its geometry and
#: would not recover.
#:
#: **SO THE GAUGE IS SHORT.** At L = 20 mm the tip's case deflects
#: 10.8 mm, which is a real, visible cycle that still recovers.
THICKNESS_MM = 4.0       # t: the dimension that carries the stress
WIDTH_MM = 12.0          # b
LENGTH_MM = 20.0         # L: the clamp to the load point
CLAMP_LENGTH_MM = 12.0   # the part held in the vice
CLAMP_WIDTH_MM = 18.0
#: the tip's deflection: enough to be a real cycle, not a whisper.
DEFLECTION_MM = 10.0


def the_specimens():
    """The specimen set, with the load each one needs."""
    specs = []
    for tag, stress, note in (
            ("F1", TIP_STRESS_MPA,
             "the arm's WORST CASE: the tip's core"),
            ("F2", ROOT_STRESS_MPA,
             "the arm's best case: the root's core"),
            ("F3", 1.5 * TIP_STRESS_MPA,
             "the margin's edge: 1.5x the tip's stress"),
    ):
        # sigma = 6 F L/(b t^2)  ->  F = sigma b t^2/(6 L)
        f = stress * WIDTH_MM * THICKNESS_MM ** 2 / (6.0 * LENGTH_MM)
        strain = stress / E_MPA
        # the deflection at the load point: delta = F L^3/(3 E I),
        # I = b t^3/12
        i = WIDTH_MM * THICKNESS_MM ** 3 / 12.0
        delta = f * LENGTH_MM ** 3 / (3.0 * E_MPA * i)
        specs.append({
            "the_id": tag,
            "the_target_stress_mpa": stress,
            "the_note": note,
            "the_force_n": f,
            "the_strain": strain,
            "the_deflection_at_load_mm": delta,
            "the_thickness_mm": THICKNESS_MM,
            "the_width_mm": WIDTH_MM,
            "the_length_mm": LENGTH_MM,
            "the_clamp_length_mm": CLAMP_LENGTH_MM,
            "the_clamp_width_mm": CLAMP_WIDTH_MM,
            # the deflection must be SMALLER than the specimen's own
            # length, or the specimen cannot straighten again
            "the_recoverable": delta < LENGTH_MM * 0.9,
            "the_ratio": delta / LENGTH_MM,
        })
    # F4: F1 again, in the other orientation.
    f1 = specs[0]
    specs.append({
        "the_id": "F4",
        "the_target_stress_mpa": f1["the_target_stress_mpa"],
        "the_note": "*** F1 AGAIN, PRINTED FLAT. *** F1 is printed on"
                    " its side (the layers run along the length); F4 is"
                    " printed flat (the layers run across the width)."
                    " THE CORE IN THE ARM IS PRINTED AXIALLY, so F1 is"
                    " the one that matches -- and F4 is the one that"
                    " shows what the wrong orientation costs.",
        "the_force_n": f1["the_force_n"],
        "the_strain": f1["the_strain"],
        "the_deflection_at_load_mm": f1["the_deflection_at_load_mm"],
        "the_thickness_mm": THICKNESS_MM,
        "the_width_mm": WIDTH_MM,
        "the_length_mm": LENGTH_MM,
        "the_clamp_length_mm": CLAMP_LENGTH_MM,
        "the_clamp_width_mm": CLAMP_WIDTH_MM,
        "the_orientation": "flat (the layers across the width)",
        "the_recoverable": f1["the_recoverable"],
        "the_ratio": f1["the_ratio"],
    })
    return specs


def build_the_specimens():
    """The specimens, as solids, laid out on the bed."""
    import cadquery as cq

    built = {}
    x = 10.0
    for spec in the_specimens():
        # the gauge part: a flat bar, t thick, b wide
        bar = (cq.Workplane("XY")
               .rect(CLAMP_WIDTH_MM, LENGTH_MM + CLAMP_LENGTH_MM)
               .extrude(THICKNESS_MM))
        # the clamp: a thicker boss the vice can grip
        boss = (cq.Workplane("XY")
                .rect(CLAMP_WIDTH_MM, CLAMP_LENGTH_MM)
                .extrude(THICKNESS_MM * 2.0)
                .translate((0.0, (LENGTH_MM + CLAMP_LENGTH_MM) / 2.0
                            - CLAMP_LENGTH_MM / 2.0, 0.0)))
        solid = bar.union(boss).translate((x, 110.0, 0.0))
        built["c0_fatigue_%s" % spec["the_id"]] = solid
        x += CLAMP_WIDTH_MM + 25.0
    return built


def main() -> int:
    print("=" * 78)
    print("C0: THE FATIGUE COUPON -- THE FIRST PRINT")
    print("=" * 78)
    print()
    print("  *** NO FATIGUE DATA EXISTS FOR THIS MATERIAL. ***")
    print("  Neither eSUN nor Bambu Lab publishes one. The arm CYCLES,")
    print("  the tip's core runs at %.2f MPa and a %.1f %% strain, and"
          % (TIP_STRESS_MPA, 100 * TIP_STRESS_MPA / E_MPA))
    print("  without this coupon the arm's life is a guess.")
    print()

    specs = the_specimens()
    print("  THE SPECIMENS")
    print()
    print("     the id   the target stress   the force   the strain"
          "   the deflection   the delta/L   the note")
    for s in specs:
        print("     %4s   %12.2f MPa   %7.3f N   %7.2f %%   %11.3f mm"
              "   %9.2f" % (s["the_id"], s["the_target_stress_mpa"],
                           s["the_force_n"], 100 * s["the_strain"],
                           s["the_deflection_at_load_mm"], s["the_ratio"]))
        print("          %s" % s["the_note"])
    print()
    bad = [s for s in specs if not s["the_recoverable"]]
    if bad:
        print("     *** %d SPECIMENS DEFLECT MORE THAN THEIR OWN LENGTH,"
              % len(bad))
        print("     *** SO THEY WOULD NOT RECOVER. SHORTEN THE GAUGE. ***")
    else:
        print("     *** EVERY SPECIMEN'S DEFLECTION IS UNDER 90 %% OF ITS")
        print("     *** LENGTH, SO EVERY CYCLE RECOVERS. ***")
    print()

    print("  THE SPECIMEN")
    print("     a flat bar, %.0f x %.0f x %.0f mm, clamped over %.0f mm"
          % (CLAMP_WIDTH_MM, LENGTH_MM, THICKNESS_MM, CLAMP_LENGTH_MM))
    print("     so the gauge length is %.0f mm and the stress at the"
          % LENGTH_MM)
    print("     clamp is sigma = 6 F L/(b t^2).")
    print()
    print("     *** THE BENCH RIG IS A VICE AND A HAND. *** Clamp it,")
    print("     push the free end %.0f mm past its rest position and"
          % DEFLECTION_MM)
    print("     release. Count the cycles until a crack appears at the")
    print("     clamp's fillet. A strain gauge, or a dial indicator on")
    print("     the free end, reads the deflection.")
    print()
    print("     *** AND THE MEASUREMENT OF FAILURE IS NOT JUST A CRACK:")
    print("     *** ALSO MEASURE THE PERMANENT SET. A TPU core that")
    print("     *** takes a set at the clamp has crept, and the arm's")
    print("     *** joint angle has changed -- which is worse than a")
    print("     *** crack, because it is silent. ***")
    print()

    built = build_the_specimens()
    print("  THE BUILD")
    total = 0.0
    for name, solid in built.items():
        v = solid.val().Volume()
        total += v
        bb = solid.val().BoundingBox()
        print("     %-18s %9.1f mm^3   the span %.1f x %.1f x %.1f mm"
              % (name, v, bb.xlen, bb.ylen, bb.zlen))
    print("     the total volume %.1f mm^3 (%.1f g in TPU 85A)"
          % (total, total * 1.21e-3))
    print()

    # ---- the export -------------------------------------------------------
    try:
        import cadquery as cq
        out = cq.exporters.export(
            cq.Compound.makeCompound([s.val() for s in built.values()]),
            str(HERE / "c0_fatigue_coupon.step"))
        print("  written: c0_fatigue_coupon.step")
    except Exception as exc:
        print("  the export failed: %s" % exc)
    print()
    print("  THE BED")
    print("     250 x 210 mm. The set is laid out along the bed's X at"
          " y = 110,")
    print("     so it fits in ONE print -- and the whole point of C0 is")
    print("     that it is cheap enough to print twice, in both")
    print("     orientations, and to run to failure while the other")
    print("     jobs are going.")
    print()

    data = {
        "the_specimens": specs,
        "the_material": {"the_E_mpa": E_MPA,
                         "the_strength_mpa": STRENGTH_MPA},
        "the_built": {k: v.val().Volume() for k, v in built.items()},
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
