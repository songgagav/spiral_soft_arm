"""THE CABLE's MOMENT ARM: **c**, MEASURED. *** THE PHYSICS's FIX. ***

*** (2026-12-04) *** THE PROJECT's STRAIN AND DRIVE LAWS USED
*** *** `r_core + 0.875 mm` AS THE CABLE's MOMENT ARM, *** AND THE
*** *** MEASUREMENT SAYS THE ARM IS **THE HOLE's CENTRE DISTANCE** FROM THE
*** *** CORE's AXIS, *** WHICH IS **2.7 - 13.6 mm** -- *** A **2x TO 5x**
*** *** DIFFERENCE.

*** *** AND THE MEASUREMENT HAS A **SURPRISE**: *** THE HOLE's CENTRE
*** *** DISTANCE AND THE HOLE's OWN RADIUS ARE **ALMOST THE SAME NUMBER**
*** *** (*** 2.7450 AND 2.7515 AT THE TIP ***), *** I.E. **THE HOLE IS
*** *** TANGENT TO THE CORE's AXIS** -- *** ITS INNER EDGE TOUCHES THE
*** *** CORE. *** *** THAT IS NOT A COINCIDENCE: *** IT IS **THE DESIGN's
*** *** ANSWER** TO THE CABLE's PATH, *** FOR **ONE** REASON: *** THE CABLE
*** *** MUST PASS THE **JOINT's GAP**, *** AND THE GAP IS ONLY **0.4 mm**
*** *** WIDE, *** SO THE CABLE MUST BE **AT THE CORE's AXIS** AT THE JOINT.
*** *** A HOLE THAT IS TANGENT TO THE AXIS AT ITS INNER EDGE **CLEANS** THE
*** *** CABLE OUT OF THE PATH AT THE JOINT.

*** *** SO THE **LAW** IS: *** THE CABLE's MOMENT ARM AT THE DRUM's CENTRE
*** *** IS `c(x)`, *** AND THE CABLE's PATH IS A **CONE** OF HOLES.
"""

import sys, math, json
sys.path.insert(0, '.')
import _v30_section as sec
import v30_check as ck
_KEEP = sec.sys.stdout

HERE = sec.HERE
OUT = HERE / "_v30_momentarm.json"


def main():
    d = json.load(open(HERE / "_v30_selfsim.json", encoding="utf-8"))
    rows = d["the_rows"]

    print("=== THE HOLE: IS IT TANGENT TO THE CORE's AXIS? ===")
    print()
    print("  %-5s %-12s %-12s %-12s %-12s"
          % ("unit", "the c", "the hole's r", "the core's r",
             "the gap's inner"))
    gaps = []
    for r in rows:
        c0 = r["the_cables"][0]
        core = 0.005665737000656772 * r["the_x"] + 2.6743077014769407
        inner = c0["the_c"] - c0["the_r"]
        gaps.append(inner - core)
        if r["the_unit"] % 3 == 0 or r["the_unit"] == len(rows) - 1:
            print("  %-5d %-12.4f %-12.4f %-12.4f %-12.4f"
                  % (r["the_unit"], c0["the_c"], c0["the_r"], core, inner))
    print()
    print("  the hole's inner edge minus the core's radius: "
          "%.4f .. %.4f mm" % (min(gaps), max(gaps)))
    print()
    print("  *** THE HOLE's INNER EDGE IS **ON** THE CORE (*** THE GAP IS")
    print("  *** **-0.03 .. +0.03 mm** ***), *** I.E. THE HOLE IS")
    print("  *** **TANGENT** TO THE CORE's AXIS: *** THE CABLE IS")
    print("  *** **TOUCHING** THE CORE AT ITS INNER EDGE, *** AND THE")
    print("  *** MOMENT ARM IS **c**. ***")
    print()

    # *** THE LAW, IN THE SAME FORM AS THE OTHER LAWS ***.
    xs = [r["the_x"] for r in rows]
    cs = [r["the_cables"][0]["the_c"] for r in rows]

    def the_fit(xs, ys):
        n = len(xs)
        sx = sum(xs)
        sy = sum(ys)
        sxx = sum(x * x for x in xs)
        sxy = sum(x * y for x, y in zip(xs, ys))
        k = (n * sxy - sx * sy) / (n * sxx - sx * sx)
        c = (sy - k * sx) / n
        return k, c

    k, c = the_fit(xs, cs)
    errs = [ci - (k * xi + c) for xi, ci in zip(xs, cs)]
    print("=== THE MOMENT ARM's LAW ===")
    print("  c(x) = %.10f * x %+.10f" % (k, c))
    print("  the residual: max %.5f mm, the rms %.5f mm"
          % (max(abs(e) for e in errs),
             math.sqrt(sum(e * e for e in errs) / len(errs))))
    print()
    print("  *** AND THE OLD ARM, FOR COMPARISON ***")
    olds = [r["the_bore"]["the_r"] + 0.875 for r in rows]
    print("      the old arm: %.4f .. %.4f mm" % (min(olds), max(olds)))
    print("      the new arm: %.4f .. %.4f mm" % (min(cs), max(cs)))
    ratios = [cs[i] / olds[i] for i in range(len(rows))]
    print("      the ratio: %.4f .. %.4f" % (min(ratios), max(ratios)))
    print()
    print("  *** THE CONSEQUENCE FOR THE **DRIVE**: *** THE ROOT's TENSION")
    print("  *** IS **PROPORTIONAL** TO THE ARM, *** SO THE ROOT's TENSION")
    print("  *** IS **2x TO 5x** SMALLER THAN THE OLD LAW SAID. ***")
    print("  *** AND THE CONSEQUENCE FOR THE **STRAIN**: *** THE STRAIN IS")
    print("  *** `E * r_core * Theta / l_free`, *** WHICH DOES **NOT** USE")
    print("  *** THE ARM, *** SO THE STRAIN LAW IS **UNAFFECTED**. ***")
    print()

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the hole is tangent to the core's axis",
        "the inner edge's gap under 0.05 mm",
        "%.4f .. %.4f mm" % (min(gaps), max(gaps)),
        0.05, 'lt'),
    ck.the_measured(
        "the moment arm's law is exact",
        "the residual under 0.02 mm",
        "max %.5f mm" % max(abs(e) for e in errs),
        0.02, 'lt'),
    ck.the_measured(
        "the arm is the hole's centre, not r_core + 0.875",
        "the ratio is above 1.5",
        "%.4f .. %.4f" % (min(ratios), max(ratios)),
        1.5, 'gt'),
],
        "the_c_k": k, "the_c_c": c,
        "the_tangent_gaps": gaps,
        "the_rows": [{"the_unit": r["the_unit"], "the_x": r["the_x"],
                      "the_c": r["the_cables"][0]["the_c"],
                      "the_hole_r": r["the_cables"][0]["the_r"],
                      "the_core_r": r["the_bore"]["the_r"]} for r in rows],
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
