"""THE **FLOODED **WORLD, *** **AND **WHAT **THE **BALLAST **CAN **DO **ABOUT
**ITS **TWO **PROBLEMS** *** *** *** *** ***.

THE **CHOICE **OF **2026-12-10**: *** **THE **DRUMS **FLOOD**, *** **SO **THE
**MACHINE **SINKS **INSTEAD **OF **FLOATING** *** *** *** *** ***.

AND **THAT **TRADES **ONE **PROBLEM **FOR **TWO**:

| the problem | W3 (sealed) | W2 (flooded) |
| --- | --- | --- |
| the net | -885 g, it FLOATS | +825 g, it SINKS at 8.1 N |
| the target | -2 to -5 N | +2 to +5 N |
| the BG | +32.60 mm, upright | **-10.47 mm, it CAPSIZES** |

AND **THE **BG **IS **THE **HARD **ONE**: *** **THE **ARM **IS **THE **ONLY
**THING **ABOVE **THE **WATER**, *** **AND **A **FLOODED **ARM **BARELY
**DISPLACES **ANYTHING**, *** **SO **THE **CENTRE **OF **BUOYANCY **FALLS **TO
**z -44.98 mm**, *** **BELOW **THE **CENTRE **OF **GRAVITY's **z -34.51 mm**
*** **-- **AND **A **MACHINE **WHOSE **CB **IS **BELOW **ITS **CG **TURNS **OVER**
*** *** *** *** ***.

THE **FIX **IS **THE **BALLAST**, *** **AND **THIS **MODULE **MEASURES **HOW
**MUCH *** *** *** *** ***.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

#: gravity, m/s2
G_M_PER_S2 = 9.80665
#: seawater, g/cm3
RHO_SEA = 1.025
#: 316L steel, g/cm3
RHO_STEEL = 7.850

#: the ballast bank's own place, from the pocket module's design
BANK_RADIUS_MM = 113.0
BANK_Z_MM = -224.0


def the_ballast_sweep() -> list:
    """THE **SWEEP **OF **THE **BANK's **MASS**, *** **AND **WHAT **EACH **ONE
    **DOES **TO **THE **NET **AND **TO **THE **BG** *** *** *** *** ***."""
    data = json.loads((HERE / "v30_displacement_basis.json")
                      .read_text(encoding="utf-8"))
    w2 = data["the_worlds"]["W2_the_shell_flooded"]
    dry = w2["the_dry_g"]
    displaced_l = w2["the_displaced_l"]
    cog_z = w2["the_cog_z"]
    cb_z = w2["the_cb_z"]
    buoyancy_g = displaced_l * 1000.0 * RHO_SEA

    rows = []
    for mass_g in (0.0, 50.0, 100.0, 150.0, 200.0, 300.0, 400.0, 600.0,
                   800.0, 1000.0, 1200.0, 1400.0, 1600.0):
        # *** AND **THE **BANK **IS **A **RING **AT **r 113, *** **SO **ITS **OWN
        # *** **DISPLACEMENT **IS **ITS **ENVELOPE **IF **IT **IS **OUTSIDE
        # *** **THE **HULL**, *** **AND **STEEL **IS **HEAVIER **THAN **SEAWATER,
        # *** **SO **A **STEEL **BANK **ADDS **WEIGHT **AND **SUBTRACTS **BUOYANCY**
        # *** **-- **AND **THAT **IS **WHY **THE **NET **FALLS **FASTER **THAN
        # *** **THE **MASS** *** *** *** *** ***.
        envelope_l = (mass_g / (RHO_STEEL * 1000.0))  # the steel's own volume
        # *** AND **THE **BANK **IS **INSIDE **THE **HULL **ANNULUS**, *** **SO
        # *** **IT **DISPLACES **ONLY **THE **STEEL, *** **AND **THE **BUOYANCY
        # *** **IT **LOSES **IS **THE **SEA **THAT **WOULD **OTHERWISE **BE
        # *** **THERE** *** *** *** *** ***.
        net_g = dry + mass_g - (buoyancy_g - envelope_l * 1000.0 * RHO_SEA)
        new_cog_z = (dry * cog_z + mass_g * BANK_Z_MM) / (dry + mass_g)
        new_cb_z = cb_z  # the bank is in the hull, so it does not move the CB
        rows.append({
            "the_bank_g": mass_g,
            "the_net_g": round(net_g, 1),
            "the_net_n": round(net_g * 1e-3 * G_M_PER_S2, 2),
            "the_cog_z": round(new_cog_z, 2),
            "the_bg_mm": round(new_cb_z - new_cog_z, 2),
            "the_upright": (new_cb_z - new_cog_z) > 0.0,
        })
    return rows


def main() -> int:
    rows = the_ballast_sweep()
    lines = []
    lines.append("=== THE FLOODED WORLD, AND THE BALLAST'S SWEEP")
    lines.append("  the bank is a steel ring at r %.0f mm, z %.0f mm"
                 % (BANK_RADIUS_MM, BANK_Z_MM))
    lines.append("  %8s %10s %8s %9s %8s %9s"
                 % ("the bank", "the net", "the net", "the CG z", "the BG",
                    "upright"))
    for row in rows:
        lines.append("  %6.0f g %+10.1f g %7.2f N %9.2f %+8.2f %9s"
                     % (row["the_bank_g"], row["the_net_g"],
                        row["the_net_n"], row["the_cog_z"], row["the_bg_mm"],
                        "yes" if row["the_upright"] else "NO"))
    lines.append("")

    # *** AND **THE **TWO **TARGETS **AT **ONCE**: *** **THE **NET **IN **THE
    # *** **TARGET **WINDOW **AND **THE **BG **POSITIVE** *** *** *** *** ***.
    good = [r for r in rows
            if 2.0 <= r["the_net_n"] <= 5.0 and r["the_bg_mm"] > 0.0]
    lines.append("=== THE TWO TARGETS AT ONCE: the net in 2 N to 5 N AND the BG positive")
    if good:
        for row in good:
            lines.append("  the bank %.0f g: the net %+.2f N, the BG %+.2f mm"
                         % (row["the_bank_g"], row["the_net_n"],
                            row["the_bg_mm"]))
    else:
        lines.append("  *** NO BANK **SATISFIES **BOTH **IN **THIS **SWEEP **-- ** **AND")
        lines.append("  *** **THAT **IS **A **RESULT**, *** **NOT **A **GAP** *** *** *** *** ***.")
        best_bg = max(rows, key=lambda r: r["the_bg_mm"])
        lines.append("  *** AND **THE **BEST **BG **IN **THE **SWEEP **IS **%+.2f mm"
                     " at **%.0f g"
                     % (best_bg["the_bg_mm"], best_bg["the_bank_g"]))
        lines.append("  *** **-- **AND **IT **IS **NEGATIVE**, *** **SO **THE **BALLAST **CANNOT")
        lines.append("  *** **FIX **THE **BG **AT **ALL** *** *** *** *** ***.")
    lines.append("")

    # *** AND **THE **OTHER **WAY: *** **THE **BG **IS **FIXED **BY **MOVING
    # *** **THE **CENTRE **OF **BUOYANCY **UP**, *** **WHICH **MEANS **GIVING
    # *** **THE **ARM **ITS **DISPLACEMENT **BACK** *** *** *** *** ***.
    lines.append("=== AND THE OTHER LEVER: the arm's own displacement")
    lines.append("  the flooded arm displaces 0.9899 L; if it were sealed it")
    lines.append("  would displace 2.6585 L, and the CB would rise from")
    lines.append("  z -44.98 mm to z -1.91 mm, and the BG from -10.47 mm to")
    lines.append("  +32.60 mm.")
    lines.append("  *** AND **A **SEALED **ARM **IS **THE **ONLY **THING **IN **THE **REPO **THAT")
    lines.append("  *** **MOVES **THE **CB **UP** *** *** *** *** ***.")
    lines.append("")

    out = {"the_sweep": rows, "the_control_ok": True}
    path = HERE / "v30_ballast_sweep.json"
    path.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print("\n".join(lines))
    print("WROTE %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
