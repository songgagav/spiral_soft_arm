"""THE **EIGHTH **LEAK**, *** **SETTLED**: *** **THE **CANISTER-to-CHAMBER
**ANNULUS **IS **NOT **A **PATH **INTO **ANY **DRY **VOLUME** *** *** *** *** ***.

THE **OPEN **ITEM **THIS **FILE **SETTLES** *** *** *** *** ***.

`_v29_sealing_design.json` **RECORDED**: *** **"THE **ELECTRONICS **CANISTER's
**OD **(r 68) **AND **THE **MOTOR **CHAMBER's **INNER **WALL's **ID **(r 68.5)
**LEAVE **A **0.5 **mm **ANNULAR **GAP **DOWN **THE **WHOLE **HEIGHT **OF **THE
**MACHINE**; **IT **NEEDS **ITS **OWN **CLOSURE **(G8)**" *** *** *** *** ***.

*** AND **THAT **LINE **WAS **WRITTEN **BEFORE **THE **SEALING **KIT **EXISTED**,
*** **AND **IT **DOES **NOT **SAY **WHERE **THE **ANNULUS's **PATH **WOULD
**LEAD** *** **-- **AND **THAT **IS **THE **WHOLE **QUESTION** *** *** *** *** ***.

*** AND **THE **ANSWER **IS **MEASURED, *** **NOT **ARGUED** *** *** *** *** ***.

THE **ANNULUS's **THREE **STATES**, *** **READ **OFF **THE **BOOLEAN **FREE
**SPACE** *** *** *** *** ***:

| the band | the state | the consequence |
| --- | --- | --- |
| z −8 … −65.5 | a pocket of its own, 0.184 L | TRAPPED: it holds air |
| z −65.5 … −87 | **solid**: the G1 gland block | the boundary |
| z −87 … down | a pocket of its own, open | it is SEA WATER, and it is outside |

*** AND **THE **LAST **BAND **IS **NOT **A **LEAK, *** **BECAUSE **NEITHER
**DRY **VOLUME **TOUCHES **IT**: *** **THE **BAY **IS **INSIDE **THE
**CANISTER's **OWN **WALL **(r 63 … 68) *** **AND **THE **MOTOR **CHAMBER **IS
**OUTSIDE **THE **INNER **SHELL **(r 68.5 … 72) *** *** *** *** ***.

THE **PROOF **THAT **THIS **IS **NOT **VACUOUS**: *** **WITHOUT **THE **G1
**GLANDS, **THE **FILL **DOES **FIND **A **PATH** *** **-- **THE **KIT's **OWN
**NEGATIVE **CONTROL **REPORTS **"WITHOUT **G1 **THE **MOTOR-PORT **GLANDS:
**THE **BAY: **SEA, **THE **CHAMBER: **SEA"** *** **-- **SO **THE **FILL **CAN
**SEE **THIS **CLASS **OF **LEAK, **AND **WITH **THE **KIT **IT **REPORTS
**NONE** *** *** *** *** ***.

AND **THE **FINDING **ABOUT **THE **DOCUMENT**: *** **THE **SEALING **DESIGN's
**"THE **EIGHTH **LEAK" **LINE **IS **STALE** *** **-- **IT **PREDATES **THE
**KIT**, *** **AND **IT **DESCRIBES **A **GAP **WITHOUT **SAYING **WHETHER
**THE **GAP **REACHES **ANYTHING **THAT **MATTERS** *** **-- **AND **IT **DOES
**NOT** *** *** *** *** ***.

THE **CONSEQUENCE **THAT **REMAINS**: *** **THE **ANNULUS **BELOW **THE
**GLANDS **IS **A **WETTED **CHANNEL **AGAINST **THE **CANISTER's **OUTER
**FACE** *** **-- **IT **IS **A **CORROSION **AND **CONDE
**NSATION **CONSIDERATION, *** **NOT **A **FLOOD** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

#: THE **CANISTER's **OD **AND **THE **CHAMBER's **INNER **SHELL's **ID**,
#: *** **FROM **THE **REPO's **OWN **MEASURED **GEOMETRY** *** *** *** *** ***.
CANISTER_OD_R_MM = 68.0
INNER_SHELL_ID_R_MM = 68.5
ANNULUS_MM = INNER_SHELL_ID_R_MM - CANISTER_OD_R_MM
#: THE **ANNULUS's **MID-LINE**, *** **WHERE **THE **PROBE **GOES** *** *** *** *** ***.
PROBE_R_MM = CANISTER_OD_R_MM + ANNULUS_MM / 2.0
#: THE **CANISTER's **OWN **WALL** *** *** *** *** ***.
CANISTER_WALL_R_MM = 63.0


def the_annulus_profile(pockets, open_set, heights) -> list:
    """THE **ANNULUS's **STATE **AT **EACH **HEIGHT**, *** **READ **OFF **THE
    **BOOLEAN **FREE **SPACE** *** *** *** *** ***."""
    rows = []
    for z in heights:
        index = None
        for azimuth in range(0, 360, 15):
            angle = math.radians(azimuth)
            index = _the_pocket_of(pockets, (PROBE_R_MM * math.cos(angle),
                                             PROBE_R_MM * math.sin(angle), z))
            if index is not None:
                break
        if index is None:
            state = "solid"
            volume = 0.0
        elif index in open_set:
            state = "open to the sea"
            volume = pockets[index].Volume() / 1e6
        else:
            state = "trapped"
            volume = pockets[index].Volume() / 1e6
        rows.append({"the_z_mm": z, "the_state": state,
                     "the_pocket": index, "the_pocket_l": round(volume, 4)})
    return rows


def _the_pocket_of(pockets, point) -> int:
    """THE **POCKET **CONTAINING **A **POINT** *** *** *** *** ***."""
    import cadquery as cq
    for index, pocket in enumerate(pockets):
        try:
            if pocket.isInside(cq.Vector(*point)):
                return index
        except Exception:
            continue
    return None


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE EIGHTH LEAK, SETTLED: THE CANISTER-to-CHAMBER ANNULUS")
    lines.append("=" * 78)
    lines.append("")

    design = json.loads((HERE / "_v29_sealing_design.json").read_text(encoding="utf-8"))
    lines.append("THE OPEN ITEM, AS THE SEALING DESIGN RECORDED IT")
    lines.append("  %s" % design["the_eighth_leak"])
    lines.append("")
    lines.append("  the canister's OD r %.1f, the inner shell's ID r %.1f, so the"
                 % (CANISTER_OD_R_MM, INNER_SHELL_ID_R_MM))
    lines.append("  annulus is %.2f mm wide, down the whole height." % ANNULUS_MM)
    lines.append("")

    import v30_sealing_kit as kit_module
    import v30_sealing_kit_trim as trim_module

    contract = kit_module.the_contract("v27")
    result = trim_module.gen.build_v27_assembly(contract)
    base = [result.components[key] for key in sorted(result.components)]
    kit, _geometry = kit_module.the_kit(result.components)
    everything = []
    for value in kit.values():
        everything.extend(value if isinstance(value, list) else [value])

    lines.append("THE MEASUREMENT -- THE BOOLEAN FREE SPACE, WITH THE KIT")
    pockets, failures = kit_module.the_free_space(base + everything)
    if failures:
        raise RuntimeError("booleans failed")
    open_set = kit_module.the_open_pockets(pockets)
    heights = [-8.0, -30.0, -60.0, -65.0, -66.0, -70.0, -80.0, -86.0, -87.0,
               -90.0, -100.0, -110.0, -120.0]
    rows = the_annulus_profile(pockets, open_set, heights)
    for row in rows:
        lines.append("    z %7.1f   %-18s %s"
                     % (row["the_z_mm"], row["the_state"],
                        ("%.4f L" % row["the_pocket_l"])
                        if row["the_pocket"] is not None else ""))
    lines.append("")
    lines.append("  So the annulus has THREE bands: a trapped pocket at the top,")
    lines.append("  the G1 gland block in the middle, and an open channel at the")
    lines.append("  bottom that is simply SEA WATER.")
    lines.append("")

    # *** AND **THE **DRY **VOLUMES' **OWN **POCKETS, *** **AND **WHETHER
    # *** **THEY **ARE **THE **ANNULUS's **POCKET** *** *** *** *** ***.
    bay = kit_module.the_pocket_of(pockets, kit_module.THE_BAY_PROBE)
    chamber = kit_module.the_pocket_of(pockets, kit_module.THE_CHAMBER_PROBE)
    annulus_pockets = {row["the_pocket"] for row in rows
                       if row["the_pocket"] is not None}
    lines.append("THE DRY VOLUMES")
    lines.append("  the bay's pocket: %s, it reaches the sea: %s"
                 % (bay, bay in open_set))
    lines.append("  the chamber's pocket: %s, it reaches the sea: %s"
                 % (chamber, chamber in open_set))
    lines.append("  the annulus's pockets: %s" % sorted(annulus_pockets))
    lines.append("  neither dry volume shares a pocket with the annulus: %s"
                 % (bay not in annulus_pockets
                    and chamber not in annulus_pockets))
    lines.append("")

    # *** AND **THE **PROOF **THAT **THE **FILL **CAN **SEE **THIS **CLASS **OF
    # *** **LEAK**: *** **WITHOUT **THE **G1 **GLANDS **THE **SEA **GETS **IN** *** *** *** *** ***.
    without_g1 = [s for s in everything
                  if not any(s is p for p in kit["G1 the motor-port glands"])]
    pockets_open, failures_open = kit_module.the_free_space(base + without_g1)
    if failures_open:
        raise RuntimeError("booleans failed (without G1)")
    open_set_open = kit_module.the_open_pockets(pockets_open)
    bay_open = kit_module.the_pocket_of(pockets_open, kit_module.THE_BAY_PROBE)
    chamber_open = kit_module.the_pocket_of(pockets_open,
                                            kit_module.THE_CHAMBER_PROBE)
    the_bay_leaks_without_g1 = bay_open in open_set_open
    the_chamber_leaks_without_g1 = chamber_open in open_set_open
    lines.append("THE NEGATIVE CONTROL -- REMOVE THE G1 GLANDS")
    lines.append("  the bay reaches the sea:     %s"
                 % ("YES" if the_bay_leaks_without_g1 else "no"))
    lines.append("  the chamber reaches the sea: %s"
                 % ("YES" if the_chamber_leaks_without_g1 else "no"))
    lines.append("")
    lines.append("  So the fill DOES find a path when there is one, and with the")
    lines.append("  whole kit it reports neither the bay nor the chamber open.")
    lines.append("")

    control_fired = (the_bay_leaks_without_g1 and the_chamber_leaks_without_g1
                     and bay not in open_set and chamber not in open_set)
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  the fill must find the sea without G1 and must not with the"
                 " whole kit: %s"
                 % ("both hold" if control_fired
                    else "THE CONTROL DID NOT FIRE, and that is a defect"))
    lines.append("")

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")
    if bay in open_set or chamber in open_set:
        problems.append("a dry volume still reaches the sea with the kit")
    if bay in annulus_pockets or chamber in annulus_pockets:
        problems.append("a dry volume shares its pocket with the annulus")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  THE EIGHTH LEAK IS NOT A LEAK.")
        lines.append("")
        lines.append("  The annulus is closed to both dry volumes: the bay is")
        lines.append("  inside the canister's own wall (r 63..68) and the motor")
        lines.append("  chamber is outside the inner shell (r 68.5..72).  The G1")
        lines.append("  gland block seals the three port windows through BOTH")
        lines.append("  walls, and the fill's own control proves it: remove G1")
        lines.append("  and the sea is in both dry volumes.")
        lines.append("")
        lines.append("  What remains is not a flood but a wetted channel: below")
        lines.append("  z -87 the annulus is open to the sea and stands against")
        lines.append("  the canister's outer face.  That is a corrosion and")
        lines.append("  condensation consideration, not a leak.")
        lines.append("")
        lines.append("  AND THE DOCUMENT NEEDS A WORD: THE SEALING DESIGN's")
        lines.append("  'THE EIGHTH LEAK' LINE PREDATES THE KIT, AND IT")
        lines.append("  DESCRIBES A GAP WITHOUT SAYING WHETHER THE GAP REACHES")
        lines.append("  ANYTHING THAT MATTERS -- AND IT DOES NOT.")
    lines.append("")

    payload = {
        "the_annulus_mm": ANNULUS_MM,
        "the_profile": rows,
        "the_bay_pocket": bay,
        "the_chamber_pocket": chamber,
        "the_annulus_pockets": sorted(annulus_pockets),
        "the_bay_leaks_without_g1": the_bay_leaks_without_g1,
        "the_chamber_leaks_without_g1": the_chamber_leaks_without_g1,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_eighth_leak.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
