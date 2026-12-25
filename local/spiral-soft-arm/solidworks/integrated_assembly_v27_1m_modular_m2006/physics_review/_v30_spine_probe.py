"""THE **PROBE**: *** **DOES **THE **SPINE's **CHAIN **REPRODUCE **THE
*** **LAYOUT's **PHYSICAL **GAPS** *** *** *** *** ***.

*** AND (2026-12-18) *** **WHY **THIS **PROBE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **MOTION **SIMULATION **POSES **THE **DRUMS **ON **THE
*** **SPINE**, *** **AND **IF **THE **SPINE's **CHAIN **DOES **NOT
*** **REPRODUCE **THE **LAYOUT's **GAPS**, *** **THEN **THE **POSED
*** **DRUMS **ARE **NOT **THE **DESIGNED **ARM** *** *** *** *** ***.
*** AND *** **AND **THE **INTERFERENCE **MEASURED **ON **THEM **WOULD **BE
*** **A **MEASUREMENT **OF **THE **WRONG **THING** *** *** *** *** ***.

*** AND *** **AND **THE **SPINE's **ARC **IS **SOLVED **AT **THE
*** **MODULE's **TURN** (*** 14 deg ***), *** **NOT **AT **THE
*** **LAYOUT's **TURN**, *** **SO **A **POSED **SPINE **IS **ALREADY
*** **INCONSISTENT **WITH **THE **LAYOUT** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_spine_probe.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_layout as vl  # noqa: E402
import v30_spine as vs  # noqa: E402
import v30_drum as vd  # noqa: E402


def main() -> int:
    lay = vl.the_layout(use_cache=False)
    n = lay.unit_count
    print("  the layout: %d units, %.3f mm, dTheta %.4f deg"
          % (n, lay.length_mm, lay.dtheta_deg))
    spine = vs.Spine(lay)
    print("  the spine's turn: %.4f deg, the spine's axial: %.3f mm"
          % (math.degrees(spine.TH), spine.axial))
    the_axial = sum(u.length for u in lay.units) + sum(
        lay.unit(j).gap_before for j in range(1, n))
    print("  the layout's axial: %.3f mm" % the_axial)

    print()
    print("  j   the drum's len   the design's gap   the spine's gap   the diff")
    worst = 0.0
    for j in range(n - 1):
        d = spine.the_drum(j)
        nxt = spine.the_drum(j + 1)
        # *** AND *** **THE **SPINE's **GAP**, *** **MEASURED **ALONG **THE
        # *** **DRUM's **OWN **AXIS** *** *** *** *** ***.
        along = ((nxt["p_tip"][0] - d["p_root"][0]) * d["d"][0]
                 + (nxt["p_tip"][1] - d["p_root"][1]) * d["d"][1])
        want = lay.unit(j + 1).gap_before
        worst = max(worst, abs(along - want))
        if j < 6 or j > n - 4:
            print("  %2d   %10.4f   %14.4f   %14.4f   %8.4f"
                  % (j, d["the_length"], want, along, along - want))
    print("  ... the worst gap error: %.4f mm" % worst)

    print()
    print("  === THE **ARC's **OWN **CHECK**, AT **THE **DESIGN's **TURN")
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    for j in range(3):
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        a2 = spine.TH - a1
        print("  j=%d  R=%.4f  a1=%.4f deg  a2=%.4f deg" % (j, R,
                                                           math.degrees(a1),
                                                           math.degrees(a2)))
        print("        R*sin(a1) = %.4f   (the drum's len - the bond = %.4f)"
              % (R * math.sin(a1), lengths[j] - bonds[j]))
        print("        R*sin(a2) = %.4f   (the layout's gap = %.4f)"
              % (R * math.sin(a2), gaps[j]))
        print("        the sag    = %.4f" % sag)
        print("        the wedge the joint opens at r_bore: %.4f mm"
              % (2.0 * (radii[j] + sag + vd.CLEAR)
                 * math.tan(spine.TH / 2.0)))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
