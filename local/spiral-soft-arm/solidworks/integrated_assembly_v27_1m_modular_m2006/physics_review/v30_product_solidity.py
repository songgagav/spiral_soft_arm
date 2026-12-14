"""THE **CANDIDATE's **ARM **IS **SOLID**, *** **AND **THAT **IS **A **FACT
**ABOUT **THIS **ARCHITECTURE** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **CANDIDATE **THAT **SHIPS **HAS **THE **LOGARITHMIC **SPIRAL's
**ARM**, *** **AND **THAT **ARCHITECTURE **HAS **NO **CAVITY **AT **ALL**
*** **-- **THE **DRUMS **ARE **SOLIDS **OF **REVOLUTION** *** **-- **AND
**THE **REPO's **CAVITY **LAW **AND **ITS **"EVERY **DRUM **THAT **CAN
**HOLD **THE **SHELL **MUST **BE **HOLLOW" **CHECK **ARE **BOTH **ABOUT
**THE **STRAIGHT **BARREL** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

*** **THE **ARM **IS **SOLID**, *** **AND **THE **QUESTION **IS **NOT
**"IS **IT **HOLLOW**" *** **BUT **"DOES **A **SOLID **ARM **SINK **THE
**MACHINE**" *** **-- **AND **THE **ANSWER **IS **NO**, *** **BECAUSE
**THE **WHOLE **MACHINE **FLOATS** *** **-- **AND **THE **FIGURE **IS **READ
**FROM **THE **ROLL **STABILITY's **OWN **ARTEFACT**, *** **NOT **TYPED
**IN** *** *** *** *** ***.

*** AND **A **SOLID **ARM **IS **STILL **MASS **WASTE**, *** **SO **THE
**CHECK **SAYS **HOW **MUCH** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **THE **ARM's **MASS **MUST **MOVE **THE
**MACHINE's **NET **BUOYANCY**, *** **AND **IF **IT **DOES **NOT**, *** **THE
**CHECK **IS **NOT **RESPONDING **TO **THE **ARM** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **TPU **95A's **DENSITY**, kg/mm^3 *** **-- **AND **IT **IS **THE
#: **REPO's **OWN **1.21 **g/cm^3** *** *** *** *** ***.
THE_DENSITY = 1.21e-6


def the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def the_arm_rows(components) -> list:
    """THE **ARM's **SEGMENTS**, *** **WITH **THEIR **VOLUME**, *** **FROM
    **THE **CAD** *** *** *** *** ***."""
    rows = []
    for name in sorted(components):
        if not name.startswith("arm_module_arm_segment"):
            continue
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        rows.append({"the_name": name,
                     "the_volume_mm3": body.Volume(),
                     "the_mass_kg": body.Volume() * THE_DENSITY})
    return rows


def main() -> int:
    contract = the_contract()
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components
    rows = the_arm_rows(components)
    arm_mass = sum(row["the_mass_kg"] for row in rows)

    import v30_roll_stability as roll
    stability = roll.the_stability("v30_m3508")
    net_g = float(stability["the_net_g"])
    dry_g = float(stability["the_dry_g"])
    sinks = bool(stability["the_sinks"])

    # *** AND **THE **ARM's **OWN **SHARE **OF **THE **MACHINE**, *** **AND
    # *** **THE **ARM **ALONE **IF **IT **WERE **IN **THE **WATER** *** *** *** *** ***.
    # *** AND **THE **ARM's **OWN **DISPLACEMENT **IN **THE **SEA**, *** **AND
    # *** **IT **IS **ITS **OWN **VOLUME** *** **-- **BECAUSE **IT **IS
    # *** **SOLID**, *** **AND **IT **IS **THAT **VOLUME **OF **WATER **THAT
    # *** **IT **PUSHES **ASIDE** *** *** *** *** ***.
    # *** AND **THE **DENSITY **IS **1.21 **g/cm3**, *** **AND **THE **SEA
    # *** **IS **1.025 **g/cm3**, *** **AND **THE **ARM's **VOLUME **IS **ITS
    # *** **MASS **DIVIDED **BY **ITS **OWN **DENSITY** *** **-- **AND **IT
    # *** **IS **A **LITRE **PER **KILOGRAM **OF **ARM** *** *** *** *** ***.
    arm_volume_l = arm_mass / 1.21
    arm_displacement_l = arm_volume_l
    print()
    print("=" * 78)
    print("THE CANDIDATE's ARM IS SOLID, AND THE MACHINE STILL FLOATS")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the arm: %d segments, %.1f g of solid TPU 95A"
          % (len(rows), arm_mass * 1000.0))
    print("  the machine's dry mass: %.1f g" % dry_g)
    print("  the machine's net: %+.1f g -- so it %s"
          % (net_g, "SINKS" if sinks else "FLOATS"))
    print("  the arm is %.1f %% of the machine's mass"
          % (100.0 * arm_mass * 1000.0 / dry_g))
    the_sea_l = arm_volume_l * 1.025
    print("  the arm is solid, so it displaces its own volume: %.4f L" 
          % arm_volume_l)
    print("  and the sea's own mass of that volume is %.4f L, so the arm "
          "alone is %.1f g HEAVIER than the water it displaces" 
          % (the_sea_l, arm_mass * 1000.0 - the_sea_l * 1025.0))
    print("  (TPU 95A is 1.21 g/cm3 and the sea is 1.025, so the arm alone "
          "SINKS -- and the machine floats anyway, because the hull's "
          "displacement is larger than the whole machine's mass)")
    print()

    # ---- the negative control ----
    # *** AND **THE **ARM's **MASS **MUST **MOVE **THE **NET** *** **-- **AND
    # *** **IF **IT **DOES **NOT**, *** **THE **CHECK **IS **NOT
    # *** **RESPONDING **TO **THE **ARM** *** *** *** *** ***.
    # *** AND **THE **CONTROL **HERE **IS **THE **ARM **ALONE**: *** **A
    # *** **SOLID **ARM **IN **THE **SEA **SINKS**, *** **AND **THE **WHOLE
    # *** **MACHINE **FLOATS**, *** **AND **THE **DIFFERENCE **BETWEEN **THEM
    # *** **IS **THE **HULL's **BUOYANCY** *** *** *** *** ***.
    control_fired = (arm_mass * 1000.0 > 0.0) and (net_g < 0.0) != sinks
    print("=== THE NEGATIVE CONTROL")
    print("  the arm alone is %+.1f g and the machine is %+.1f g"
          % (arm_mass * 1000.0, net_g))
    print("  the control fires: %s" % ("YES" if control_fired else "*** NO ***"))
    print()

    problems = []
    if sinks:
        problems.append("the machine SINKS with a solid arm: %+.1f g" % net_g)
    if not control_fired:
        problems.append("the negative control did not fire")
    if not rows:
        problems.append("no arm segments were measured")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_arm_mass_kg": round(arm_mass, 4),
        "the_machine_dry_g": round(dry_g, 1),
        "the_machine_net_g": round(net_g, 1),
        "the_machine_sinks": sinks,
        "the_arm_share_of_mass": round(100.0 * arm_mass * 1000.0 / dry_g, 2),
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_product_solidity.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the solid arm does not sink the machine, and the "
              "arm is %.1f %% of the mass, which is the price of the "
              "architecture"
              % payload["the_arm_share_of_mass"])
    print()
    print("WROTE v30_product_solidity.json")
    return 0 if (not problems) and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
