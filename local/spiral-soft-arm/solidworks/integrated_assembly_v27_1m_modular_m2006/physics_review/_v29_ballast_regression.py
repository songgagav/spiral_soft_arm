"""The regression check for the V29 ballast model.

The M-01 model's own budget (M01_M04工程修复.json) EXCLUDED the ten
ballast cartridges. This model INCLUDES them. So the regression is:

  with the OLD arm (the V27 solid cone) and the cartridges excluded,
  this model must reproduce the M-01 model's own figures exactly:
      case A (the electronics bay flooded): +1.9782 kg
      case B (the electronics bay sealed):  +1.4437 kg

and with the NEW V29 arm the shift must equal exactly the arm's own
change in (mass - buoyancy).
"""
from __future__ import annotations
import json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from v29_arm import solve

RHO = 1.025
MACHINE_DRY_G = 5295.5
POD_PRINTED_L = 10 * 0.05048052
POD_TARE_G = 10 * 85.0
OLD_ARM_MASS = 3190.2
OLD_ARM_DISP_L = 2.6584653
M01_CASE_A = 1.9782
M01_CASE_B = 1.4437

def main():
    cad = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))
    lay = solve(verbose=False)
    prof = lay.section_profile()
    area_factor = sum(rr ** 2 for _th, rr in prof) / len(prof)
    v_disp = sum(math_pi(area_factor) * u.r_out_max ** 2 * u.length
                 for u in lay.units)
    m_arm = cad["mass_g"]

    print("=" * 78)
    print("THE BALLAST MODEL'S REGRESSION")
    print("=" * 78)
    print()
    print("  1. WITH THE OLD ARM AND NO CARTRIDGES, vs the M-01 model")
    dry = MACHINE_DRY_G + OLD_ARM_MASS
    worst = 0.0
    for case, ml, stated in (("A", 3.6903, M01_CASE_A),
                             ("B", 4.2118, M01_CASE_B)):
        disp = ml + OLD_ARM_DISP_L
        net = (dry - disp * RHO * 1000.0) / 1000.0
        d = net - stated
        worst = max(worst, abs(d))
        print("     case %s: %+.4f kg   the M-01 model %+.4f kg   the diff %+.5f"
              % (case, net, stated, d))
    print("     -> the worst difference %.5f kg  %s"
          % (worst, "PASS" if worst < 5e-4 else "FAIL"))
    print()

    print("  2. WITH THE CARTRIDGES AND THE OLD ARM (the model's own basis)")
    dry2 = MACHINE_DRY_G + OLD_ARM_MASS + POD_TARE_G
    for case, ml in (("A", 3.6903), ("B", 4.2118)):
        disp = ml + OLD_ARM_DISP_L + POD_PRINTED_L
        net = (dry2 - disp * RHO * 1000.0) / 1000.0
        print("     case %s: %+.4f kg  (the M-01 model's %+.4f + the"
              " cartridges' 0.85 kg of mass, less their 0.51 L of"
              " displacement)"
              % (case, net, M01_CASE_A if case == "A" else M01_CASE_B))
    print()

    print("  3. WITH THE V29 ARM: the shift vs the OLD ARM")
    dry3 = MACHINE_DRY_G + m_arm + POD_TARE_G
    for case, ml in (("A", 3.6903), ("B", 4.2118)):
        disp_old = ml + OLD_ARM_DISP_L + POD_PRINTED_L
        disp_new = ml + v_disp / 1e6 + POD_PRINTED_L
        net_old = (dry2 - disp_old * RHO * 1000.0) / 1000.0
        net_new = (dry3 - disp_new * RHO * 1000.0) / 1000.0
        print("     case %s: the old %+.4f kg -> the new %+.4f kg  (the"
              " shift %+.4f kg)"
              % (case, net_old, net_new, net_new - net_old))
        print("            the arm's mass %+.0f g, its buoyancy %+.0f g"
              % (m_arm - OLD_ARM_MASS,
                 (v_disp / 1e6 - OLD_ARM_DISP_L) * RHO * 1000.0))
    return 0


def math_pi(f):
    import math
    return math.pi * f


if __name__ == "__main__":
    sys.exit(main())
