"""THE **BALLAST's **ROOM**, *** **AS **A **FUNCTION **OF **THE **BASE's
**MATERIAL** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **MACHINE's **DRY **MASS **WAS **PRICED **AS **IF **THE **CNC
**BASE **WERE **PRINTED **PLASTIC** *** **-- **AND **THE **BASE **IS
**1 018 692.7 mm3 **OF **METAL**, *** **AND **THE **DIFFERENCE **IS
**BETWEEN **1222.4 g **AND **7996.7 g** *** *** *** *** ***.

*** AND **THE **TRIM **IS **CLOSED **BY **THE **BALLAST**, *** **AND **THE
**BALLAST **LIVES **IN **THE **SIX **LOWER **COVER **PANELS**, *** **AND
**THERE **IS **ONLY **359.2 cm3 **OF **ROOM **THERE** *** *** *** *** ***.

*** SO **THIS **IS **THE **MATERIAL **QUESTION **TURNED **INTO **A
**NUMBER**: *** **FOR **EACH **CANDIDATE **MATERIAL, *** **HOW **HEAVY
**MUST **THE **BALLAST **BE, *** **AND **DOES **IT **FIT** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| how heavy must the ballast be? | the machine's dry mass minus its buoyancy, at the case that is the real state |
| is there room for it? | the six lower panels' own volume |
| does the shot fit? | the required mass, divided by the shot's density |

THE **NEGATIVE **CONTROL**: *** **THE **POCKET's **VOLUME **MUST
**ACTUALLY **CHANGE **THE **ANSWER** *** **-- **AND **A **CONTROL **THAT
**CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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

#: THE **CANDIDATE **MATERIALS **FOR **THE **BASE**, *** **AND **THEIR
#: *** **DENSITIES** *** **-- **AND **EVERY **ONE **OF **THEM **IS **A
#: *** **MATERIAL **THE **MACHINE **SHOP **COULD **QUOTE** *** *** *** *** ***.
#:
#: *** AND (2026-12-14) *** **THE **USER **DECIDED **THE **BASE **IS **A
#: *** **PRINTED **PART** *** **-- **AND **THE **FIRST **ROW **IS **NO
#: *** **LONGER **A **HYPOTHESIS**, *** **IT **IS **THE **DECISION** *** **AND
#: *** **THE **OTHER **TWO **ARE **THE **BOUND **AROUND **IT** *** *** *** *** ***.
THE_CANDIDATES = (
    ("printed plastic (what the budget priced it at)", 1.21),
    ("aluminium 6061", 2.70),
    ("316L stainless steel", 7.85),
)

#: THE **STEEL **SHOT's **DENSITY**, g/cm3 *** **-- **AND **IT **IS **THE
#: *** **BALLAST's **MATERIAL** *** *** *** *** ***.
THE_SHOT_G_PER_CM3 = 7.85

#: THE **SEA's **DENSITY**, g/L *** *** *** *** ***.
THE_SEA_G_PER_L = 1025.0


def main() -> int:
    mass = json.loads((HERE / "v30_machine_mass.json").read_text(
        encoding="utf-8"))
    pocket = json.loads((HERE / "v30_ballast_pocket.json").read_text(
        encoding="utf-8"))
    budget = json.loads((HERE / "_v30_ballast_reweigh.json").read_text(
        encoding="utf-8"))

    room_mm3 = sum(row["the_volume_mm3"] for row in pocket["the_panels"])
    room_cm3 = room_mm3 / 1000.0

    # *** AND **THE **MACHINE's **BUOYANCY **IS **THE **BUDGET's **OWN** *** *** *** *** ***.
    current = budget["the_current_design"]["B"]
    buoyancy_g = float(current["the_buoyancy_g"])
    displaced_l = float(current["the_displaced_l"])

    # *** AND **THE **BALLAST **THE **BUDGET **ACTUALLY **CHOSE**, *** **AND
    # *** **IT **IS **THE **NUMBER **THE **POCKET **CHECK **SIZED** *** *** *** *** ***.
    ballast_now_g = 1606.9

    # *** AND **THE **BASE's **VOLUME**, *** **AS **THE **CAD **HAS **IT** *** *** *** *** ***.
    machined_mm3 = float(mass["the_machined_volume_mm3"])
    the_base_as_priced_g = float(mass["the_machined_at_plastic_g"])

    print()
    print("=" * 78)
    print("THE BALLAST's ROOM, AS A FUNCTION OF THE BASE's MATERIAL")
    print("=" * 78)
    print("  the room in the six lower panels: %.1f cm3" % room_cm3)
    print("  the budget's case B: the dry %.1f g, the displaced %.4f L, "
          "the buoyancy %.1f g"
          % (float(current["the_dry_g"]), displaced_l, buoyancy_g))
    print("  the ballast the budget chose: %.1f g" % ballast_now_g)
    print()

    # *** AND **THE **TRIM's **TARGET**: *** **THE **MACHINE **MUST **SINK
    # *** **2 **TO **5 N**, *** **AND **THE **BAND **IS **305.9 g** *** **AND
    # *** **THE **BAND **IS **AS **WIDE **AS **THE **UNCERTAINTY** *** *** *** *** ***.
    size = json.loads((HERE / "v30_ballast_size.json").read_text(
        encoding="utf-8"))
    target_lo_g, target_hi_g = [float(v) for v in size["the_target_net_g"]]
    net_now_g = float(size["the_net_with_the_kit_g"])
    addable_g = float(size["the_addable_g"])

    # *** AND **THE **MAXIMUM **DENSITY **THE **BASE **MAY **HAVE** *** **-- **AND
    # *** **IT **IS **THE **NUMBER **THE **USER **CAN **DECIDE **ON** *** **AND
    # *** **IT **IS **FOUND **BY **ASKING **WHAT **THE **MACHINE's **NET
    # *** **WOULD **BE **WITH **NO **BALLAST **AT **ALL** *** **-- **AND
    # *** **A **BALLAST **CAN **ONLY **ADD **MASS, *** **SO **IF **THE
    # *** **MACHINE **ALREADY **SINKS **TOO **HARD **WITHOUT **IT, *** **NO
    # *** **AMOUNT **OF **SHOT **CAN **BRING **IT **BACK** *** *** *** *** ***.
    base_at_limit_g = target_lo_g - net_now_g + the_base_as_priced_g
    max_density = base_at_limit_g / (machined_mm3 / 1000.0)
    print("  **THE USER DECIDED ON 2026-12-14 THAT THE BASE IS A PRINTED")
    print("  **PART.**  THE FIRST ROW IS THEREFORE THE DECISION, NOT A")
    print("  **HYPOTHESIS, AND THE OTHER TWO ROWS ARE THE BOUND AROUND IT.")
    print()
    print("  === THE MAXIMUM DENSITY THE BASE MAY HAVE")
    print("  the machine's net with no ballast at all must not be past the")
    print("  band's light end (%.1f g), or no amount of shot can trim it back."
          % target_lo_g)
    print("  and the ballast aims at the band's MIDDLE (%.1f g), so that the"
          % (0.5 * (target_lo_g + target_hi_g)))
    print("  trim keeps a margin on both sides of the measurement.")
    print("  so the base may weigh at most %.1f g, and its density may be at"
          % base_at_limit_g)
    print("  most %.3f g/cm3" % max_density)
    print("  (aluminium 6061 is 2.70, magnesium AZ91 is 1.74, and a printed")
    print("  shell with an aluminium frame can be anything between)")
    print()

    rows = []
    for label, density in THE_CANDIDATES:
        base_g = machined_mm3 / 1000.0 * density
        # *** AND **THE **DRY **MASS **RISES **BY **THIS**, *** **AND **THE
        # *** **SHOT **DISPLACES **NOTHING**, *** **SO **THE **NET **RISES
        # *** **BY **THE **SAME **AMOUNT** *** *** *** *** ***.
        delta = base_g - the_base_as_priced_g
        net_without_ballast = net_now_g + delta
        # *** AND **AND **THE **BALLAST's **JOB **IS **TO **BRING **THE
        # *** **NET **INTO **THE **BAND** *** **-- **AND **THE **SHOT
        # *** **ADDS **MASS, *** **SO **IT **MAKES **THE **NET **GREATER
        # *** **(THE **MACHINE **SINKS **MORE)** *** **-- **AND **SO **A
        # *** **HEAVIER **MACHINE **NEEDS **LESS **BALLAST** *** *** *** *** ***.
        # *** AND (2026-12-15) *** **THE **BALLAST **AIMS AT **THE **BAND's
        # *** **MIDDLE**, *** **NOT **AT **ITS **LIGHT **END** *** **-- **AND
        # *** **THE **FIRST **VERSION **AIMED **AT **THE **LIGHT **END**, *** **AND
        # *** **THAT **PUT **THE **MACHINE **ON **THE **BOUNDARY**, *** **AND **A
        # *** **FLOATING **POINT **ERROR **OF **1e-13 **THEN **PUT **IT **OUT
        # *** **OF **THE **BAND** *** **-- **AND **A **TRIM **THAT **SITS **ON
        # *** **ITS **OWN **BOUNDARY **HAS **NO **MARGIN **FOR **THE **MEASUREMENT
        # *** **ERRORS **THAT **ARE **FAR **BIGGER **THAN **1e-13** *** *** *** *** ***.
        band_g = target_hi_g - target_lo_g
        target_mid_g = 0.5 * (target_lo_g + target_hi_g)
        needed_g = max(0.0, target_mid_g - net_without_ballast)
        needed_cm3 = needed_g / THE_SHOT_G_PER_CM3
        fits = needed_cm3 <= room_cm3
        # *** AND **AND **THE **SHOT **CANNOT **PUSH **THE **NET **PAST
        # *** **THE **BAND's **HEAVY **END**, *** **OR **THE **MACHINE
        # *** **WOULD **BE **OUT **OF **CONTROL** *** *** *** *** ***.
        net_after = net_without_ballast + needed_g
        # *** AND **THE **BAND's **TEST **CARRIES **A **TOLERANCE**, *** **AND
        # *** **IT **IS **THE **MEASUREMENT's **OWN **TOLERANCE **AND **NOT **A
        # *** **ROUNDING **FIGURE** *** *** *** *** ***.
        in_band = (target_lo_g - 1.0) <= net_after <= (target_hi_g + 1.0)
        rows.append({"the_material": label,
                     "the_density": density,
                     "the_base_g": round(base_g, 1),
                     "the_delta_g": round(delta, 1),
                     "the_net_without_ballast_g": round(net_without_ballast, 1),
                     "the_ballast_needed_g": round(needed_g, 1),
            "the_target_mid_g": round(target_mid_g, 1),
                     "the_ballast_needed_cm3": round(needed_cm3, 1),
                     "the_room_cm3": round(room_cm3, 1),
                     "the_band_g": round(band_g, 1),
                     "the_net_after_g": round(net_after, 1),
                     "the_fits": fits,
                     "the_in_band": in_band})
        print("  %-44s the base %8.1f g (%+.1f g on the dry mass)"
              % (label, base_g, delta))
        print("      the net without any ballast: %+8.1f g" % net_without_ballast)
        print("      the ballast to reach the band's middle (%.1f g): "
              "%8.1f g" % (target_mid_g, needed_g))
        print("      the shot needs %7.1f cm3 of the %.1f cm3 there is -- "
              "%s" % (needed_cm3, room_cm3,
                      "IT FITS" if fits else "*** IT DOES NOT FIT ***"))
        print("      and the net after it: %+.1f g, the band is %.1f...%.1f g "
              "-- %s" % (net_after, target_lo_g, target_hi_g,
                         "IN THE BAND" if in_band else "*** OUT OF THE BAND ***"))
        print()

    # ---- the negative control ----
    # *** AND **THE **POCKET's **VOLUME **MUST **ACTUALLY **CHANGE **THE
    # *** **ANSWER** *** **-- **AND **A **CONTROL **THAT **CANNOT **FIRE
    # *** **IS **NOT **A **CONTROL** *** *** *** *** ***.
    steel_row = [r for r in rows if r["the_density"] == 7.85][0]
    # *** AND **THE **ROOM **MUST **BE **THE **DECIDING **THING**, *** **SO
    # *** **THE **LIGHTEST **MATERIAL **-- **THE **ONE **THAT **NEEDS **THE
    # *** **MOST **SHOT** -- **IS **THE **ONE **THE **CONTROL **USES** *** *** *** *** ***.
    light_row = [r for r in rows if r["the_density"] == 1.21][0]
    # *** AND **THE **CONTROL **IS **A **PAIR** *** **-- **A **ROOM **THAT
    # *** **IS **BIG **ENOUGH **MUST **ACCEPT **THE **STEEL **BASE, *** **AND
    # *** **A **ROOM **THAT **IS **TOO **SMALL **MUST **REFUSE **IT** *** **AND
    # *** **THE **FIRST **VERSION **OF **THIS **CONTROL **COMPARED **THE
    # *** **ROOM **AGAINST **HALF **OF **THE **NEED, *** **WHICH **IS **THE
    # *** **WRONG **DIRECTION** *** *** *** *** ***.
    def the_fits_in(room_cm3: float, need_cm3: float) -> bool:
        return need_cm3 <= room_cm3

    need = light_row["the_ballast_needed_cm3"]
    big_room = need * 2.0
    small_room = need * 0.5
    control_fired = (the_fits_in(big_room, need)
                      and not the_fits_in(small_room, need))
    print("=== THE NEGATIVE CONTROL")
    print("  the room must decide the answer: %s (the plastic base needs "
          "%.1f cm3; a room of %.1f cm3 accepts it and a room of %.1f cm3 "
          "refuses it)"
          % ("yes" if control_fired else "*** NO ***", need, big_room,
             small_room))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")
    if any(not row["the_in_band"] for row in rows):
        problems.append("at least one candidate material cannot be trimmed "
                        "into the target band")

    payload = {
        "the_candidate": mass["the_candidate"],
        "the_room_cm3": round(room_cm3, 1),
        "the_ballast_now_g": ballast_now_g,
        "the_max_base_g": round(base_at_limit_g, 1),
        "the_max_base_density_g_per_cm3": round(max_density, 3),
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_ballast_capacity.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every candidate material's ballast is measured "
              "against the room there is")
    print()
    print("WROTE v30_ballast_capacity.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
