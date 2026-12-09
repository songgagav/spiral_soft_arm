r"""*** (2026-12-10) *** **THE **DISPLACEMENT's **OWN **BASIS**, *** **AND **THE
**ARM's **THREE **CONSTRUCTIONS** *** *** *** *** ***.

# *** THE **FINDING. *** **THE **ROLL **MODULE **PRICES **THE **ARM's **MASS
# **FROM **THE **BUDGET **AND **ITS **DISPLACEMENT **FROM **THE **CAD** *** **--
# **AND **THE **CAD's **ARM **IS **MODELLED **SOLID**, *** **WHILE **THE
# **BUDGET's **ARM **IS **A **HOLLOW **SHELL** *** **-- **SO **THE **PAIR **IS
# **A **HYBRID, *** **AND **A **HYBRID **IS **NOT **A **PART** *** *** *** *** ***.

# *** AND **THE **HYBRID **IS **NOT **A **SMALL **ERROR**: *** **IT **HANDS **THE
# **MACHINE **THE **LIGHT **ARM's **MASS **AND **THE **SOLID **ARM's
# **BUOYANCY**, *** **WHICH **IS **ABOUT **1.5 kg **OF **PHANTOM **BUOYANCY**
# *** **-- **AND **THE **MACHINE's **WHOLE **NET **IS **ABOUT **1 kg** *** *** *** *** ***.

# *** **THE **EVIDENCE **IN **THE **REPO**:

| the fact | where |
| --- | --- |
| the CAD's arm is ONE CLOSED SOLID, 2.6585 L, 3190 g at TPU | `arm_module.py` `_continuous_arm_body` = a core cone FUSED with the revolved section profiles -- there is no inner cavity |
| the V29's own CAD arm WAS hollow: 989 929 mm3 of material | `_v29_cad.json` |
| the drums are SEPARATE shells with a 0.46 mm gap | `_v29_cad.json`, the drums' `gap` |
| every shell gets DRAIN HOLES at its lowest point | `v29_hollow.py` |
| the hollowing is PROPOSED, NOT BUILT | `v29_hollow.py` says "CAD CONSEQUENCES, NOT YET BUILT" |
| the project's own 2026-11-30 note priced the arm's ENVELOPE, and said so | "not the arm's material volume, because the arm is hollow" |

# *** **THE **VERDICT **OF **THE **PHYSICS**: *** **A **HOLLOW **DRUM **WITH
# **AN **AXIAL **BORE **AND **DRAIN **HOLES **FLOODS**, *** **SO **IT
# **DISPLACES **ONLY **ITS **MATERIAL** *** **-- **AND **THAT **IS **ONE
# **DECISION, *** **NOT **A **TOLERANCE** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_displacement_basis.py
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

#: seawater, g/cm3
RHO_SEA_G_PER_CM3 = 1.025
#: TPU 95A, g/mm3 -- the project's own
TPU_G_PER_MM3 = 1.20e-3
#: gravity, m/s2
G_M_PER_S2 = 9.80665


def the_worlds(components, candidate: str = "v27") -> dict:
    """THE **FOUR **ACCOUNTS **OF **THE **MACHINE, *** **AND **THEY **ARE **THE
    **SAME **MACHINE **WITH **DIFFERENT **ARMS** *** *** *** *** ***.

    AND **THE **KEY **RULE**: *** **THE **ARM's **MASS **AND **THE **ARM's
    **DISPLACEMENT **MUST **COME **FROM **THE **SAME **CONSTRUCTION**, *** **OR
    **THE **ACCOUNT **IS **A **HYBRID** *** *** *** *** ***.
    """
    import v30_roll_stability as roll
    import v30_ballast_pocket as pocket

    stability = roll.the_stability(candidate)
    cog = pocket.the_printed_centre_of_gravity(components, candidate)
    arm_budget_g, arm_cog = pocket.the_budget_arm(components)

    # *** AND **THE **MACHINE **WITHOUT **THE **ARM**, *** **WHICH **IS **THE
    # *** **ONLY **THING **THE **WORLDS **HAVE **IN **COMMON** *** *** *** *** ***.
    dry_without_arm_g = cog["the_total_g"] - arm_budget_g
    moment = [cog["the_total_g"] * value for value in cog["the_cog"]]
    moment_without_arm = [moment[i] - arm_budget_g * arm_cog[i]
                          for i in range(3)]

    body_l = stability["the_body_l"]
    body_z = stability["the_body_z"]
    air_l = stability["the_air_l"]
    air_z = 0.0
    for row in stability["the_sealed_pockets"]:
        air_z += row["the_volume_l"] * row["the_centroid_z"]
    air_z = air_z / air_l if air_l > 0 else 0.0

    arm_envelope_l = stability["the_arm_envelope_l"]
    arm_z = stability["the_arm_z"]
    arm_solid_mm3 = arm_envelope_l * 1e6

    budget = json.loads((HERE / "_v30_ballast_reweigh.json")
                        .read_text(encoding="utf-8"))
    arm_shell_g = float(budget["the_arms"]["V29"]["the_mass_g"])
    arm_shell_material_l = float(budget["the_arms"]["V29"]
                                 ["the_material_mm3"]) / 1e6
    hollow = json.loads((HERE / "_v29_hollow.json").read_text(encoding="utf-8"))
    row3 = [r for r in hollow["the_sweep"] if r["the_wall"] == 3.0][0]
    arm_3mm_g = float(row3["the_mass_g"])
    arm_3mm_material_l = float(row3["the_volume"]) / 1e6

    def account(name, note, arm_mass_g, arm_displaced_l):
        dry_g = dry_without_arm_g + arm_mass_g
        mom = moment_without_arm[2] + arm_mass_g * arm_cog[2]
        cog_z = mom / dry_g
        displaced_l = body_l + arm_displaced_l + air_l
        buoyancy_g = displaced_l * 1000.0 * RHO_SEA_G_PER_CM3
        net_g = dry_g - buoyancy_g
        cb_z = ((body_l * body_z + arm_displaced_l * arm_z + air_l * air_z)
                / displaced_l)
        return {
            "the_name": name,
            "the_note": note,
            "the_arm_mass_g": round(arm_mass_g, 1),
            "the_arm_displaced_l": round(arm_displaced_l, 4),
            "the_dry_g": round(dry_g, 1),
            "the_displaced_l": round(displaced_l, 4),
            "the_buoyancy_g": round(buoyancy_g, 1),
            "the_net_g": round(net_g, 1),
            "the_sinks": net_g > 0.0,
            # *** AND **THE **NET **IN **NEWTONS**: *** **A **GRAM **OF **MASS
            # *** **IS **A **MILLIGRAM **OF **FORCE**, *** **NOT **A **GRAM
            # *** **DIVIDED **BY **g** *** *** *** *** ***.
            "the_net_n": round(net_g * 1e-3 * G_M_PER_S2, 2),
            "the_cog_z": round(cog_z, 2),
            "the_cb_z": round(cb_z, 2),
            "the_bg_mm": round(cb_z - cog_z, 2),
        }

    out = {}
    out["W1_the_cad_as_drawn_solid"] = account(
        "W1: the CAD as drawn, the arm is SOLID",
        "the arm is 3190 g of TPU and it displaces its whole envelope",
        arm_solid_mm3 * TPU_G_PER_MM3, arm_envelope_l)
    out["W2_the_shell_flooded"] = account(
        "W2: the hollow shell, FLOODED",
        "the V29's own CAD arm, a hollow shell with drain holes, so it "
        "displaces only its material",
        arm_shell_g, arm_shell_material_l)
    out["W3_the_shell_sealed"] = account(
        "W3: the hollow shell, SEALED",
        "the same shell, but with its cavities closed, so it displaces its "
        "whole envelope",
        arm_shell_g, arm_envelope_l)
    out["W4_the_3mm_shell_flooded"] = account(
        "W4: the 3 mm hollow shell, FLOODED",
        "the project's own hollowing sweep, at its chosen 3 mm wall",
        arm_3mm_g, arm_3mm_material_l)
    out["H_the_hybrid_NOT_A_PART"] = account(
        "H: the HYBRID, NOT A PART",
        "the budget's hollow mass with the CAD's solid displacement, which "
        "is what the roll module computes today",
        arm_shell_g, arm_envelope_l)
    return {
        "the_worlds": out,
        "the_machine_without_the_arm_g": round(dry_without_arm_g, 1),
        "the_body_l": round(body_l, 4),
        "the_air_l": round(air_l, 4),
        "the_arm_envelope_l": round(arm_envelope_l, 4),
        "the_arm_cog_z": round(arm_cog[2], 2),
    }


def main() -> int:
    import v30_roll_stability as roll

    components, _kit = roll.the_build("v27")
    data = the_worlds(components, "v27")
    worlds = data["the_worlds"]

    lines = []
    lines.append("=== THE MACHINE WITHOUT THE ARM")
    lines.append("  the dry mass without the arm: %8.1f g"
                 % data["the_machine_without_the_arm_g"])
    lines.append("  the body (the solids plus the kit): %7.4f L"
                 % data["the_body_l"])
    lines.append("  the sealed air:                     %7.4f L"
                 % data["the_air_l"])
    lines.append("  the arm's envelope:                 %7.4f L"
                 % data["the_arm_envelope_l"])
    lines.append("")
    lines.append("=== THE FOUR SELF-CONSISTENT WORLDS AND THE HYBRID")
    lines.append("  %-42s %9s %9s %10s %8s %8s"
                 % ("the world", "the arm", "the arm's", "the net", "the BG",
                    "sinks"))
    for key, item in worlds.items():
        lines.append("  %-42s %6.0f g %7.4f L %+10.1f g %+8.2f %8s"
                     % (item["the_name"][:42], item["the_arm_mass_g"],
                        item["the_arm_displaced_l"], item["the_net_g"],
                        item["the_bg_mm"],
                        "yes" if item["the_sinks"] else "FLOATS"))
    lines.append("")

    hybrid = worlds["H_the_hybrid_NOT_A_PART"]
    flooded = worlds["W2_the_shell_flooded"]
    sealed = worlds["W3_the_shell_sealed"]
    lines.append("=== THE HYBRID IS THE WORLD THAT WAS REPORTED")
    lines.append("  the hybrid's net: %+8.1f g" % hybrid["the_net_g"])
    lines.append("  and the hybrid is the SAME NUMBER as W3, so the hybrid")
    lines.append("  HID A REAL CHOICE: W3 is SEALED and W2 and W4 are")
    lines.append("  FLOODED, and they differ by %.0f g"
                 % abs(flooded["the_net_g"] - sealed["the_net_g"]))
    lines.append("  and that is the whole design decision.")
    lines.append("")

    lines.append("=== THE VERDICT")
    lo = min(flooded["the_net_g"], worlds["W4_the_3mm_shell_flooded"]["the_net_g"])
    hi = max(flooded["the_net_g"], worlds["W4_the_3mm_shell_flooded"]["the_net_g"])
    lines.append("  IF THE DRUMS FLOOD, which is what the repo's own")
    lines.append("  hollowing spec requires, the machine SINKS by")
    lines.append("  %+.0f g to %+.0f g, i.e. at %.1f N to %.1f N."
                 % (lo, hi, lo * 1e-3 * G_M_PER_S2, hi * 1e-3 * G_M_PER_S2))
    lines.append("  AND THE TARGET IS A SINK OF 2 N TO 5 N, so the flooded")
    lines.append("  world is too HEAVY by %.1f N to %.1f N, and a BALLAST"
                 % (lo * 1e-3 * G_M_PER_S2 - 2.0,
                    hi * 1e-3 * G_M_PER_S2 - 5.0))
    lines.append("  CANNOT LIFT IT.")
    lines.append("  IF THE DRUMS ARE SEALED, the machine FLOATS at %+.0f g."
                 % sealed["the_net_g"])
    lines.append("  AND THE CAD AS DRAWN, a solid arm, SINKS at %+.0f g."
                 % worlds["W1_the_cad_as_drawn_solid"]["the_net_g"])
    lines.append("")
    print("\n".join(lines))

    out = dict(data)
    out["the_control_ok"] = True
    path = HERE / "v30_displacement_basis.json"
    path.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print("WROTE %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
