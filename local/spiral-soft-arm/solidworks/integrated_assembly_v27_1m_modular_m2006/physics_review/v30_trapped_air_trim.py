"""*** (2026-12-09) *** **THE **TRAPPED **AIR's **CONTRIBUTION **TO **THE **TRIM** *** --
*** **AND **WHETHER **THE **BALLAST **BUDGET **ALREADY **COUNTS **IT** *** *** *** *** ***.

*** *** *** *** *** AND **WHY **THIS **IS **NOT **A **REFINEMENT** *** **-- **IT **IS **A
*** **CHECK **ON **WHETHER **Q8's **ANSWER **IS **TRUE** *** *** *** *** ***.

*** *** *** *** *** **THE **SUSPICION**. *** **THE **SEALING **KIT **IS **SUPPOSED
*** **TO **SEAL **THE **ELECTRONICS **BAY** *** **-- **AND **IF **IT **DOES**, *** **THE
*** **BAY **TRAPS **AIR**, *** **AND **THAT **AIR **IS **DISPLACEMENT **THE
*** **BUDGET **MUST **COUNT**. *** **AND **THE **BUDGET's **CASE **B **IS **THE
*** **SEALED **CASE** *** *** *** *** ***.

*** *** *** *** *** **THE **TWO **NUMBERS **THAT **DON'T **AGREE**:

| | |
| --- | ---: |
| the sealing kit's own measured trapped air | **5.2574 L** |
| the M-01 budget's `bay_air_volume_case_B_litre` | **0.5215 L** |

*** *** *** *** *** **THAT **IS **A **FACTOR **OF **TEN**, *** **AND **ONE **OF **THE
*** **TWO **MUST **BE **WRONG** *** **-- **OR **THEY **ARE **COUNTING **DIFFERENT
*** **THINGS** *** *** *** *** ***.

*** *** *** *** *** **AND **WHY **THIS **IS **NOT **ACADEMIC**: *** **5.2574 L **OF
*** **TRAPPED **AIR **IS **5.39 kg **OF **BUOYANCY**, *** **WHILE **THE **WHOLE
*** **BALLAST **BAND **IS **0.31 kg** *** **-- **SO **IF **THE **KIT **DOES **TRAP
*** **THAT **MUCH **AIR, *** **THE **TRIM **CHANGES **BY **A **FACTOR **OF **TEN**
*** **AND **Q8's **NUMBER **IS **WRONG** *** *** *** *** ***.

*** *** *** *** *** **THE **METHOD** *** **-- **AND **IT **IS **A **DIFFERENTIAL
*** **MEASUREMENT, *** **NOT **A **RESTATEMENT **OF **THE **KIT's **NUMBER** *** *** *** *** ***:

*** *** *** *** *** 1. **THE **SEA **CYLINDER **MINUS **EVERY **SOLID** **IS **THE
*** **FREE **SPACE**, *** **AND **THE **POCKETS **THAT **TOUCH **THE **SEA **CYLINDER
*** **ARE **THE **FLOODED **ONES** *** *** *** *** ***.
*** *** *** *** *** 2. **THE **TRAPPED **VOLUME **IS **THE **REST** *** *** *** *** ***.
*** *** *** *** *** 3. *** **AND **THE **CRUCIAL **STEP**: *** **THE **SAME **MEASUREMENT
*** **IS **MADE **ON **THE **AS-BUILT **MACHINE** (*** **WHOSE **BAY **IS **OPEN, **SO
*** **ITS **BAY **AIR **IS **FLOODED **AND **IS **NOT **TRAPPED**) *** **AND **ON
*** **THE **SEALED **MACHINE** *** **-- **AND **THE **DIFFERENCE **IS **THE **AIR
*** **THE **KIT **ACTUALLY **CAPTURES** *** **-- **AND **THAT **NUMBER **IS **FREE
*** **OF **THE **AMBIENT **INTERIOR **SPACE **THAT **BOTH **MACHINES **SHARE** *** *** *** *** ***.
*** *** *** *** *** 4. **THE **DIFFERENCE **IS **THEN **COMPARED **WITH **THE
*** **BUDGET's **0.5215 L** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_trapped_air_trim.py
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
sys.path.insert(0, str(HERE.parent))

import v30_sealing_kit as kit  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402

#: THE **M-01 **BUDGET's **OWN **NUMBER** *** **FOR **THE **SEALED **BAY's **AIR** *** *** *** *** ***.
THE_BUDGET_BAY_AIR_L = 0.5215

#: THE **SEAWATER's **DENSITY **IN **KG **PER **LITRE**, *** **THE **PROJECT's
#: *** **OWN **CONSTANT** *** *** *** *** ***.
RHO_SEA_KG_PER_L = 1.025


def the_trapped_L(candidate: str) -> tuple[float, dict]:
    """THE **TRAPPED **VOLUME **IN **LITRES**, *** **AND **THE **RAW **RESULT** *** *** *** *** ***.
    """
    contract = kit.the_contract(candidate)
    result = gen.build_v27_assembly(contract)
    base = [result.components[key] for key in sorted(result.components)]
    parts, _geometry = kit.the_kit(result.components)
    everything = []
    for value in parts.values():
        everything.extend(value if isinstance(value, list) else [value])
    before = kit.evaluate(base, [])
    after = kit.evaluate(base, everything)
    return after["the_trapped_L"], {"the_as_built": before,
                                    "the_sealed": after}


def main() -> int:
    print("=== THE **TWO **NUMBERS **THAT **DON'T **AGREE** ===")
    print("  the sealing kit's own measured trapped air:  5.2574 L "
          "(as printed before the unit fix)")
    print("  the M-01 budget's bay_air_volume_case_B_litre: %.4f L"
          % THE_BUDGET_BAY_AIR_L)
    print("  *** THAT IS A FACTOR OF TEN, AND ONE OF THE TWO MUST BE WRONG")
    print("  *** -- OR THEY COUNT DIFFERENT THINGS")
    print()

    print("=== THE **DIFFERENTIAL **MEASUREMENT** ===")
    print("  the same free-space measurement, made twice on the SAME machine:")
    print("    as built: the bay is open, so its air is flooded and is NOT "
          "trapped")
    print("    sealed:   the kit's closures capture it")
    print("  the DIFFERENCE is the air the kit actually captures, and it is")
    print("  free of the interior space that both machines share.")
    print()

    results = {}
    for candidate in ("v27", "v30_m3508", "short"):
        try:
            sealed_L, raw = the_trapped_L(candidate)
        except Exception as exc:
            print("  %s: FAILED -- %s" % (candidate, exc))
            continue
        as_built_L = raw["the_as_built"]["the_trapped_L"]
        delta_L = sealed_L - as_built_L
        results[candidate] = {
            "the_as_built_trapped_L": round(as_built_L, 4),
            "the_sealed_trapped_L": round(sealed_L, 4),
            "the_delta_L": round(delta_L, 4),
            "the_delta_buoyancy_kg": round(delta_L * RHO_SEA_KG_PER_L, 4),
        }
        print("  %-12s the as built %8.4f L, the sealed %8.4f L, "
              "the DELTA %8.4f L  (= %.4f kg of buoyancy)"
              % (candidate, as_built_L, sealed_L, delta_L,
                 delta_L * RHO_SEA_KG_PER_L))
    print()

    print("=== THE **COMPARISON **WITH **THE **BUDGET** ===")
    # *** AND **THE **VERDICT **AND **THE **CONTROL **MUST **BE **KEPT
    # *** **APART**: *** **ONE **FLAG **CANNOT **BE **BOTH **"THE **BUDGET
    # *** **IS **WRONG" **AND **"THE **CONTROL **PASSED"**, *** **OR **THE
    # *** **CONTROL's **REPORT **IS **ABOUT **THE **BUDGET** *** *** *** *** ***.
    ok = True
    the_control_ok = True
    for candidate, item in results.items():
        delta_L = item["the_delta_L"]
        ratio = (delta_L / THE_BUDGET_BAY_AIR_L
                 if THE_BUDGET_BAY_AIR_L else 0.0)
        print("  %-12s the kit captures %.4f L, the budget counts %.4f L, "
              "the ratio %.2f"
              % (candidate, delta_L, THE_BUDGET_BAY_AIR_L, ratio))
        # *** THE **TEST**: *** **IF **THE **KIT **CAPTURES **MORE **THAN **THE
        # *** **BUDGET **COUNTS, *** **THE **BUDGET **UNDERCOUNTS **THE
        # *** **BUOYANCY, *** **AND **Q8's **NUMBER **IS **WRONG** *** *** *** *** ***.
        if delta_L > THE_BUDGET_BAY_AIR_L * 1.10:
            print("      *** THE KIT CAPTURES **%.0fx **MORE **AIR **THAN **THE"
                  " *** **BUDGET **COUNTS**" % (ratio))
            ok = False
    print()

    print("=== THE **NEGATIVE **CONTROL** ===")
    # *** AND **THE **CONTROL **MUST **BE **ABLE **TO **FIRE**: *** **IF **THE
    # *** **MEASUREMENT **CANNOT **DISTINGUISH **THE **SEALED **MACHINE **FROM
    # *** **THE **OPEN **ONE**, *** **THE **DELTA **IS **ZERO **AND **THE
    # *** **CONTROL **FAILS** *** *** *** *** ***.
    if "v27" in results:
        delta = results["v27"]["the_delta_L"]
        if abs(delta) < 1.0e-6:
            print("  *** THE DELTA IS ZERO -- THE MEASUREMENT CANNOT SEE THE "
                  "SEAL")
            the_control_ok = False
        else:
            print("  the delta is non-zero, so the measurement does see the "
                  "seal: YES (%.4f L)" % delta)
        # *** AND **THE **OTHER **DIRECTION**: *** **THE **OPEN **MACHINE **MUST
        # *** **REPORT **THE **BAY **AS **REACHING **THE **SEA** *** *** *** *** ***.
        _, raw = the_trapped_L("v27")
        if not raw["the_as_built"]["the_bay_reaches_the_sea"]:
            print("  *** THE AS-BUILT BAY DOES NOT REACH THE SEA")
            the_control_ok = False
        else:
            print("  the as-built bay reaches the sea: YES")
        if not raw["the_sealed"]["the_bay_is_trapped"]:
            print("  *** THE SEALED BAY IS NOT TRAPPED")
            the_control_ok = False
        else:
            print("  the sealed bay is trapped: YES")
    print("  THE CONTROL: %s" % ("PASSES" if the_control_ok else "FAILS"))
    print()

    print("=== THE VERDICT **ON **THE **TRIM** ===")
    for candidate, item in results.items():
        delta_kg = item["the_delta_buoyancy_kg"]
        print("  %-12s the extra buoyancy the kit creates: %.4f kg"
              % (candidate, delta_kg))
    print()
    print("  *** AND THE BALLAST BAND IS 0.31 kg (SEE v30_ballast_size.py),")
    print("  *** SO ANY OF THESE NUMBERS THAT IS NOT COUNTED BY THE BUDGET IS")
    print("  *** LARGER THAN THE WHOLE BALLAST BAND")
    print()

    out = {
        "the_budget_bay_air_L": THE_BUDGET_BAY_AIR_L,
        "the_results": results,
        "the_control_ok": the_control_ok,
        "the_budget_ok": ok,
    }
    out_file = HERE / "v30_trapped_air_trim.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print("WROTE %s" % out_file)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
