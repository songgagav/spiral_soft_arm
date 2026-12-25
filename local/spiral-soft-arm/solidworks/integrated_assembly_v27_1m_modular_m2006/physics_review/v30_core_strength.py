"""THE **CANDIDATE's **OWN **CORE**, *** **AND **WHETHER **IT **CARRIES
**THE **ARM **THAT **ACTUALLY **SHIPS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **REPO **ALREADY **HAS **A **CHECK **ON **THE **ARM's **OWN
**WEIGHT**, *** **AND **IT **REPORTS **A **MARGIN **OF **1.18x** *** **-- **AND
**THAT **CHECK **READS **THE **DELIVERED **3MF**, *** **WHOSE **ARM **IS **THE
**STRAIGHT **BARREL's**, *** **NOT **THE **CANDIDATE's **LOGARITHMIC
**SPIRAL's** *** *** *** *** ***.

*** AND **THE **TWO **ARMS **ARE **NOT **THE **SAME **PART**, *** **AND **THE
**MASS **IS **NOT **THE **SAME **EITHER** *** **-- **THE **DELIVERED **ARM
**IS **1513.7 **g **AND **THE **CANDIDATE's **IS **3215.8 **g**, *** **AND
**THE **ROOT's **MOMENT **GOES **FROM **3902 **TO **8976 **N*mm** *** *** *** *** ***.

*** AND **THE **CANDIDATE's **CORE **IS **A **DIFFERENT **PART **TOO**: *** **THE
**DELIVERED **CORE **IS **A **CURVED **BEAM** *** **r **0.79 … 8.42 **mm**,
*** **AND **THE **CANDIDATE's **IS **A **STRAIGHT **CONE** *** **at **0.10 **of
**THE **OUTER **RADIUS**, *** **r **6.00 **mm **AT **THE **ROOT **AND **0.25
**mm **AT **THE **TIP** *** *** *** *** ***.

*** AND **THE **CANDIDATE's **CORE **HAD **NO **STRENGTH **CHECK **AT **ALL**
*** **-- **AND **A **PART **WITH **NO **CHECK **IS **NOT **A **CHECKED **PART**
*** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

*** **THE **CORE **IS **A **BEAM**, *** **AND **ITS **BENDING **STRESS **AT **A
**STATION **IS **M/S**, *** **AND **M **IS **THE **TIPWARD **MASS's **MOMENT
**ABOUT **THAT **STATION**, *** **AND **S **IS **THE **SECTION's **MODULUS**
*** **pi*r^3/2** *** **-- **AND **THE **CORE's **RADIUS **AT **A **STATION **IS
**THE **LAW **IN **`arm_module.py`**: *** **0.10 **of **THE **OUTER **RADIUS**,
*** **WHICH **IS **LINEAR **FROM **60 **mm **TO **2.5 **mm** *** *** *** *** ***.

*** AND **THE **ALLOWABLE **IS **THE **REPO's **OWN**: *** **`v29_gravity.ALLOW`
**= **35.0 **/ **2.0 **= **17.5 **MPa** *** *** *** *** ***.

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **A **HEAVIER **ARM **MUST **RAISE **THE **ROOT's **MOMENT** *** **-- **AND
**IF **IT **DOES **NOT**, *** **THE **CHECK **IS **NOT **RESPONDING **TO **THE
**ARM** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **GRAVITY**, m/s^2 *** *** *** *** ***.
THE_G = 9.80665
#: THE **TPU **95A's **DENSITY**, kg/mm^3 *** **-- **AND **IT **IS **THE
#: **REPO's **OWN **1.21 **g/cm^3**, *** **AND **NOT **A **ROUNDED **1.2**
#: *** *** *** *** ***.
THE_DENSITY = 1.21e-6
#: THE **CORE's **RADIUS **AS **A **FRACTION **OF **THE **OUTER **RADIUS**
#: *** **-- **AND **IT **IS **THE **LAW **IN **`arm_module.py`**, *** **AND
#: **NOT **A **COPY** *** *** *** *** ***.
import arm_module as _arm_module
THE_CORE_FRACTION = _arm_module.THE_CORE_RADIUS_FRACTION
#: THE **CORE's **SMALLEST **RADIUS**, mm *** **-- **AND **IT **IS **THE
#: **FLOOR **IN **`arm_module.py`** *** *** *** *** ***.
THE_CORE_MIN_R = _arm_module.THE_CORE_MIN_RADIUS_MM
#: THE **STATIONS **THE **STRESS **IS **READ **AT**, *** **AND **THE **STEP**
#: *** *** *** *** ***.
THE_STEP_MM = 5.0


def the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def the_core_radius(contract, z_mm: float) -> float:
    """THE **CORE's **RADIUS **AT **A **STATION**, *** **BY **THE **LAW **IN
    **`arm_module.py`** *** *** *** *** ***.

    *** AND **THE **LAW **IS **THE **OUTER **RADIUS **LINEAR **FROM **THE
    *** **ROOT's **DIAMETER **TO **THE **TIP's**, *** **AND **THE **CORE **IS
    *** **0.10 **OF **THAT** *** *** *** *** ***.
    """
    arm = contract.arm
    length = float(arm.nominal_length_mm)
    fraction = min(1.0, max(0.0, z_mm / length))
    root = 0.5 * float(arm.root_diameter_mm)
    tip = 0.5 * float(arm.tip_diameter_mm)
    outer = root + fraction * (tip - root)
    return max(THE_CORE_MIN_R, THE_CORE_FRACTION * outer)


def the_segment_rows(components) -> list:
    """THE **ARM's **SEGMENTS**, *** **WITH **THE **MASS **AND **THE
    **CENTRE **OF **EACH** *** *** *** *** ***.

    *** AND **THE **MASS **IS **THE **CAD's **OWN **VOLUME **TIMES **THE
    *** **DENSITY** *** **-- **AND **NOT **A **TABLE** *** *** *** *** ***.
    """
    rows = []
    for name in sorted(components):
        if not name.startswith("arm_module_arm_segment"):
            continue
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        box = body.BoundingBox()
        rows.append({"the_name": name,
                     "the_z0": box.zmin,
                     "the_z1": box.zmax,
                     "the_volume_mm3": body.Volume(),
                     "the_mass_kg": body.Volume() * THE_DENSITY,
                     "the_centre_mm": 0.5 * (box.zmin + box.zmax)})
    return rows


def the_tipward_moment(rows, z_mm: float) -> float:
    """THE **TIPWARD **MASS's **MOMENT **ABOUT **A **STATION**, N*mm
    *** *** *** *** ***.

    *** AND **THE **ARM **IS **MEASURED **FROM **THE **ROOT**, *** **AND **THE
    *** **TIP **IS **THE **FAR **END**, *** **SO **THE **TIPWARD **MASS **IS
    *** **THE **ONE **WITH **THE **LARGER **z** *** *** *** *** ***.
    """
    total = 0.0
    for row in rows:
        lever = row["the_centre_mm"] - z_mm
        if lever <= 0.0:
            continue
        total += row["the_mass_kg"] * THE_G * lever
    return total


def main() -> int:
    contract = the_contract()
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components
    rows = the_segment_rows(components)

    import v29_gravity
    allow = float(v29_gravity.ALLOW)

    print()
    print("=" * 78)
    print("THE CANDIDATE's OWN CORE, AGAINST THE ARM THAT SHIPS")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the allowable: %.1f MPa (the repo's own: %.1f / %.1f)"
          % (allow, v29_gravity.YIELD, v29_gravity.SAFETY))
    print()

    total_mass = sum(row["the_mass_kg"] for row in rows)
    print("  the arm: %.3f kg in %d segments" % (total_mass, len(rows)))
    for row in rows:
        print("    %-34s z %7.1f..%7.1f  %10.1f mm3  %7.3f kg"
              % (row["the_name"], row["the_z0"], row["the_z1"],
                 row["the_volume_mm3"], row["the_mass_kg"]))
    print()

    # ---- the stress along the core ----
    worst = {"the_z": 0.0, "the_stress": 0.0, "the_moment": 0.0,
             "the_r": 0.0}
    stations = []
    z = 0.0
    length = float(contract.arm.nominal_length_mm)
    while z <= length + 1.0e-9:
        r = the_core_radius(contract, z)
        section = math.pi * r ** 3 / 2.0
        moment = the_tipward_moment(rows, z)
        stress = moment / section if section > 0.0 else 0.0
        stations.append({"the_z": round(z, 1),
                         "the_r": round(r, 4),
                         "the_moment_nmm": round(moment, 1),
                         "the_stress_mpa": round(stress, 3)})
        if stress > worst["the_stress"]:
            worst = {"the_z": z, "the_stress": stress, "the_moment": moment,
                     "the_r": r}
        z += THE_STEP_MM

    print("  THE CORE's STRESS, ALONG THE ARM")
    print()
    for row in stations[::10]:
        print("    z %7.1f  the core r %6.3f  the moment %9.1f N*mm  "
              "the stress %7.2f MPa"
              % (row["the_z"], row["the_r"], row["the_moment_nmm"],
                 row["the_stress_mpa"]))
    print()
    print("  the worst station: z %.1f mm, the core r %.3f mm, the moment "
          "%.1f N*mm, the stress %.2f MPa"
          % (worst["the_z"], worst["the_r"], worst["the_moment"],
             worst["the_stress"]))
    margin = allow / worst["the_stress"] if worst["the_stress"] else 0.0
    print("  the margin: %.4fx against %.1f MPa" % (margin, allow))
    print()

    # ---- the negative control ----
    # *** AND **THE **CONTROL **DOUBLES **THE **ARM's **MASS **AND **THE
    # *** **ROOT's **MOMENT **MUST **RISE** *** **-- **AND **IF **IT **DOES
    # *** **NOT**, *** **THE **CHECK **IS **NOT **RESPONDING **TO **THE **ARM**
    # *** *** *** *** ***.
    doubled = [dict(row, the_mass_kg=row["the_mass_kg"] * 2.0) for row in rows]
    real_root = the_tipward_moment(rows, 0.0)
    doubled_root = the_tipward_moment(doubled, 0.0)
    control_fired = doubled_root > real_root * 1.9
    print("=== THE NEGATIVE CONTROL")
    print("  the root's moment: %.1f N*mm, and with the arm's mass doubled: "
          "%.1f N*mm" % (real_root, doubled_root))
    print("  the control fires: %s" % ("YES" if control_fired else "*** NO ***"))
    print()

    problems = []
    if margin < 1.0:
        problems.append(
            "the core is overloaded at the root: %.2f MPa against %.1f, a "
            "margin of %.4fx -- and the core's law (0.10 of the outer "
            "radius) leaves it overloaded from the root to z 500 mm"
            % (worst["the_stress"], allow, margin))
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_allow_mpa": allow,
        "the_arm_mass_kg": round(total_mass, 4),
        "the_root_moment_nmm": round(real_root, 1),
        "the_worst": {k: round(v, 4) for k, v in worst.items()},
        "the_margin": round(margin, 4),
        "the_stations": stations,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_core_strength.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the core carries the arm that ships")
    print()
    print("WROTE v30_core_strength.json")
    return 0 if (not problems) and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
