"""THE **PROBE**: *** **DOES **THE **POWER **LEAD's **RELIEF **STILL **EXIST**
*** **ON **THE **BUILT **MACHINE** *** *** *** *** ***.

*** AND (2026-12-18) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **`v30_port_size.py` **READS **THE **RELIEF **FROM **THE
*** ***CONTRACT***, *** **AND **SO **IT **CANNOT **KNOW **THAT **THE
*** ***MERGE **CUT **THE **CANISTER's **LOWER **BAND **AWAY** *** **-- **AND
*** **THAT **BAND **CONTAINS **THE **RELIEF's **z** (-76) *** *** *** *** ***.
*** AND *** **THE **PROBE **MEASURES **THE **BUILT **SOLIDS**: *** **CAN **A
*** ***LEAD **PASS **WHERE **THE **RELIEF **USED **TO **BE** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_relief_probe.py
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

import cadquery as cq  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_machine_contract as machine  # noqa: E402
import model_contract as mct  # noqa: E402


def the_lead_volume(solids, angle_deg, r_lo, r_hi, z, radius):
    """THE **VOLUME **OF **THE **LEAD's **CYLINDER **THAT **IS **INSIDE **A
    **SOLID** -- *** **ZERO **MEANS **THE **PATH **IS **CLEAR** *** *** *** *** ***.

    *** AND (2026-12-18) *** **AND **THE **CYLINDER **IS **BOUNDED **TO **THE
    *** **BAND **r_lo…r_hi** *** **-- **AND **THAT **IS **THE **WHOLE **POINT**
    *** **-- **AN **UNBOUNDED **PROBE **RUNS **ON **INTO **THE **NEXT
    *** **SOLID** (*** THE **CHAMBER's **OUTER **SHELL **AT **r 138…142***),
    *** **AND **IT **REPORTS **THAT **AS **A **"BLOCKAGE"**, *** **AND **THE
    *** **NUMBER **LOOKS **PERFECTLY **REASONABLE** *** *** *** *** ***.
    """
    total = 0.0
    length = float(r_hi) - float(r_lo)
    probe = cq.Solid.makeCylinder(
        radius, length,
        cq.Vector(r_lo * math.cos(math.radians(angle_deg)),
                  r_lo * math.sin(math.radians(angle_deg)), z),
        cq.Vector(math.cos(math.radians(angle_deg)),
                  math.sin(math.radians(angle_deg)), 0.0))
    for solid in solids:
        try:
            piece = solid.intersect(probe)
        except Exception:
            continue
        for sub in piece.Solids():
            try:
                total += sub.Volume()
            except Exception:
                pass
    return total


def main() -> int:
    overlay = machine.the_v30_machine_contract()
    contract = mct.load_contract(overlay=overlay)
    components = gen.build_v27_assembly(contract).components

    integration = contract.integration
    radius = float(integration["canister_motor_port_relief_diameter_mm"]) / 2.0
    z = float(integration["canister_motor_port_relief_z_mm"])
    r_lo, r_hi = [float(v) for v in
                  integration["canister_motor_port_relief_radial_range_mm"]]
    angles = [float(v) for v in
              integration["canister_motor_port_relief_angles_deg"]]
    print("  the relief the CONTRACT declares: r %.2f, z %.1f, r %.1f..%.1f, "
          "the angles %s" % (radius, z, r_lo, r_hi, angles))

    for name in ("v24_central_electronics_canister",
                 "fixed_common_motor_chamber"):
        solid = components[name]
        extent = kit.the_radial_extent(solid)
        print("  --- %s: the z %.1f..%.1f, the r %.1f..%.1f"
              % (name, extent["the_z_min_mm"], extent["the_z_max_mm"],
                 extent["the_r_min_mm"], extent["the_r_max_mm"]))

    # *** AND *** **THE **LEAD **PASSES **WHERE **THE **RELIEF **WAS** *** *** *** *** ***.
    solids = [components["v24_central_electronics_canister"],
              components["fixed_common_motor_chamber"]]
    for angle in angles:
        blocked = the_lead_volume(solids, angle, r_lo, r_hi, z, radius)
        print("    az %6.1f: the lead's path is blocked by %10.3f mm3"
              % (angle, blocked))

    # *** AND *** **AND **WHICH **SOLID **BLOCKS **IT** *** **-- **AND **WHERE
    # *** **ALONG **THE **RADIAL **RUN **THE **BLOCKAGE **SITS** *** *** *** *** ***.
    print()
    print("  --- WHICH SOLID BLOCKS IT, AND WHERE")
    for name in ("v24_central_electronics_canister",
                 "fixed_common_motor_chamber"):
        solid = components[name]
        for angle in angles[:1]:
            for r_start in (r_lo, 68.5, 72.0, 75.0):
                probe = cq.Solid.makeCylinder(
                    radius, 1.0,
                    cq.Vector(r_start * math.cos(math.radians(angle)),
                              r_start * math.sin(math.radians(angle)), z),
                    cq.Vector(math.cos(math.radians(angle)),
                              math.sin(math.radians(angle)), 0.0))
                try:
                    piece = solid.intersect(probe)
                    volume = sum(s.Volume() for s in piece.Solids())
                except Exception:
                    volume = -1.0
                print("    %-38s az %5.1f  r %5.1f : %9.3f mm3"
                      % (name, angle, r_start, volume))

    # *** AND *** **AND **THE **Z **PROFILE **OF **WHAT **IS **THERE** *** **-- **AT
    # *** **THE **RELIEF's **z** (-76) *** **AND **ABOVE **AND **BELOW** *** *** *** *** ***.
    print()
    print("  --- THE SOLID AT THE RELIEF's z, SAMPLED")
    for name in ("v24_central_electronics_canister",
                 "fixed_common_motor_chamber"):
        solid = components[name]
        for z_probe in (-90.0, -76.0, -60.0, -30.0, -20.0):
            probe = cq.Solid.makeCylinder(
                radius, 400.0,
                cq.Vector(r_lo * math.cos(math.radians(angles[0])),
                          r_lo * math.sin(math.radians(angles[0])), z_probe),
                cq.Vector(math.cos(math.radians(angles[0])),
                          math.sin(math.radians(angles[0])), 0.0))
            try:
                piece = solid.intersect(probe)
                volume = sum(s.Volume() for s in piece.Solids())
            except Exception:
                volume = -1.0
            print("    %-38s z %7.1f : %10.3f mm3"
                  % (name, z_probe, volume))

    # *** AND *** **AND **THE **CORRECT **MEASURE**: *** **THE **LEAD's **PATH
    # *** **IS **ONLY **THE **RUN **BETWEEN **THE **BAY **AND **THE
    # *** **CHAMBER's **CAVITY** (*** r 62…80 ***) *** **-- **AND **A **PROBE
    # *** **THAT **RUNS **ON **PAST **IT **HITS **THE **CHAMBER's **OUTER
    # *** **SHELL **AT **r 138…142**, *** **WHICH **IS **NOT **A **BLOCKAGE
    # *** **OF **THE **LEAD** *** **-- **THAT **IS **WHERE **THE **FIRST
    # *** **PROBE **GOT **707 mm³ **AND **CALLED **IT **A **BLOCKAGE** *** *** *** *** ***.
    print()
    print("  --- THE PATH BETWEEN THE BAY AND THE CHAMBER's CAVITY")
    for angle in angles:
        path = the_lead_volume(solids, angle, r_lo, 80.0, z, radius)
        print("    az %6.1f: the path r %.0f..80 is blocked by %9.4f mm3"
              % (angle, r_lo, path))

    # *** AND *** **AND **WHERE **THE **MATERIAL **IS **IF **ANY** *** **-- **A
    # *** **FINE **SWEEP **OF **THE **BAND **THE **LEAD **CROSSES** *** *** *** *** ***.
    print()
    print("  --- THE FINE SWEEP OF THE BAND r %.0f..80, az %.0f, z %.0f"
          % (r_lo, angles[0], z))
    for r_probe in (62.0, 63.0, 64.0, 66.0, 68.0, 68.5, 69.0, 70.0, 71.0,
                    72.0, 73.0, 75.0, 78.0):
        probe = cq.Solid.makeCylinder(
            radius, 1.0,
            cq.Vector(r_probe * math.cos(math.radians(angles[0])),
                      r_probe * math.sin(math.radians(angles[0])), z),
            cq.Vector(math.cos(math.radians(angles[0])),
                      math.sin(math.radians(angles[0])), 0.0))
        row = []
        for name in ("v24_central_electronics_canister",
                     "fixed_common_motor_chamber"):
            solid = components[name]
            try:
                piece = solid.intersect(probe)
                volume = sum(s.Volume() for s in piece.Solids())
            except Exception:
                volume = -1.0
            row.append("%9.4f" % volume)
        print("    r %5.1f : the canister %s   the chamber %s"
              % (r_probe, row[0], row[1]))

    # *** AND *** **AND **THE **PORTS **THE **SEALING **KIT **FOUND** *** *** *** *** ***.
    print("  the ports the kit finds on this machine: %d"
          % len(kit.the_ports(components)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
