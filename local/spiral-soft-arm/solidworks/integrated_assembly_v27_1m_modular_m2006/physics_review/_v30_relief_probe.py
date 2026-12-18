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

    # *** AND (2026-12-18) *** **AND **THE **LAW **THAT **DECIDES **THE
    # *** **LEAD** *** **-- **A **LEAD **NEEDS **A **SEAL **ONLY **IF **IT
    # *** **CROSSES **THE **DRY/WET **BOUNDARY** *** **-- **AND **THE
    # *** **BOUNDARY **BETWEEN **THE **BAY **AND **THE **CHAMBER **IS **THE
    # *** **CANISTER's **WALL **(*** r 63…68 ***) **PLUS **THE **CHAMBER's
    # *** **INNER **SHELL **(*** r 68.5…72 ***) *** **-- **AND **THE **MERGE
    # *** **CUT **BOTH **OF **THEM **OUT **OVER **z −110…−26**, *** **AND **THE
    # *** **CUT **IS **A **FULL **ANNULUS** *** *** *** *** ***.
    # *** AND *** **SO **THE **QUESTION **IS **"IS **THERE **ANY **WALL
    # *** **LEFT **IN **THE **LEAD's **OWN **z **BAND"** *** **-- **AND **THE
    # *** **LEAD's **z **BAND **IS **THE **ESC's **OWN **z **BAND**
    # *** **(-80…-30)**, *** **BECAUSE **THE **ESC **IS **WHERE **THE **LEAD
    # *** **STARTS** *** *** *** *** ***.
    print()
    print("  --- IS THERE ANY WALL LEFT IN THE LEAD's OWN z BAND?")
    _band = contract.integration.get("the_esc_z_mm")
    _esc_z = (-80.0, -30.0)
    print("     the ESC's own z band: %.1f .. %.1f" % _esc_z)
    _motor_z = (-102.0, -37.2)
    print("     the motor's own z band: %.1f .. %.1f" % _motor_z)
    _az_list = [345.23, 105.23, 225.23, 2.231, 122.231, 242.231]
    _worst = 0.0
    _z = -108.0
    while _z <= -24.0:
        _row = []
        for _az in _az_list:
            _probe = cq.Solid.makeCylinder(
                2.0, 10.0,
                cq.Vector(62.0 * math.cos(math.radians(_az)),
                          62.0 * math.sin(math.radians(_az)), _z),
                cq.Vector(math.cos(math.radians(_az)),
                          math.sin(math.radians(_az)), 0.0))
            _vol = 0.0
            for _name in ("v24_central_electronics_canister",
                          "fixed_common_motor_chamber"):
                try:
                    _piece = components[_name].intersect(_probe)
                    _vol += sum(s.Volume() for s in _piece.Solids())
                except Exception:
                    pass
            _worst = max(_worst, _vol)
            _row.append("%7.2f" % _vol)
        print("    z %7.1f : %s" % (_z, " ".join(_row)))
        _z += 4.0
    print("     the worst wall volume in the band: %.3f mm3" % _worst)
    print("     the azimuths: the motors' 345.23/105.23/225.23 and "
          "the ESCs' 2.23/122.23/242.23")

    # *** AND *** **AND **WHERE **THE **ESC **AND **THE **MOTOR **ACTUALLY
    # *** **SIT** *** **-- **BECAUSE **A **WALL **THAT **IS **GONE **ONLY
    # *** **HELPS **IF **THE **LEAD's **WHOLE **RUN **IS **INSIDE **THE
    # *** **BAND **WHERE **IT **IS **GONE** *** *** *** *** ***.
    print()
    print("  --- WHERE THE ESC AND THE MOTOR ACTUALLY ARE")
    for _key in sorted(components):
        if not (_key.startswith("removable_motor")
                or "esc" in _key.lower()
                or "c620" in _key.lower()):
            continue
        _ext = kit.the_radial_extent(components[_key])
        print("    %-44s z %7.1f..%7.1f  r %6.1f..%6.1f"
              % (_key, _ext["the_z_min_mm"], _ext["the_z_max_mm"],
                 _ext["the_r_min_mm"], _ext["the_r_max_mm"]))

    # *** AND (2026-12-18) *** **AND **THE **WHOLE **LEAD, **END **TO **END** ***
    # *** **-- **FROM **THE **ESC's **OWN **BACKING **(*** r ~100 ***) **OUT **TO
    # *** **THE **MOTOR's **OWN **BODY **(*** r ~110…134 ***), *** **AT **EVERY
    # *** **HEIGHT **THE **LEAD **COULD **RUN **AT** *** *** *** *** ***.
    # *** AND *** **AND **THE **RULE**: *** **IF **THE **LEAD **CROSSES **NO
    # *** **WALL **ANYWHERE **ALONG **ITS **RUN**, *** **THEN **IT **NEEDS
    # *** **NO **SEAL**, *** **AND **THE **MERGE **HAS **SOLVED **THE
    # *** **MOTOR's **LEADS **THE **SAME **WAY **IT **SOLVED **THE **MOTOR's
    # *** **BODY** *** *** *** *** ***.
    print()
    print("  --- THE WHOLE LEAD, END TO END (the ESC to the motor)")
    _lead_zs = [-103.0, -90.0, -80.0, -76.0, -70.0, -60.0, -50.0, -40.0,
                -38.0]
    _lead_azs = [345.23, 105.23, 225.23]

    # *** AND (2026-12-18) *** **AND **THE **END **OF **THE **PROBE **MATTERS**
    # *** **-- **THE **FIRST **VERSION **ENDED **AT **r 138**, *** **WHICH **IS
    # *** **EXACTLY **THE **CHAMBER's **OUTER **SHELL's **INNER **FACE** *** **--
    # *** **AND **SO **THE **PROBE's **END **CAP **TANGENT **TO **IT **AND
    # *** **OCC **REPORTED **A **ZERO-THICKNESS **SLIVER**: *** **0.046 mm³
    # *** **AT **EVERY **AZIMUTH **AND **EVERY **HEIGHT** *** **-- **AND **A
    # *** **CONSTANT **NUMBER **IS **NOT **WHAT **"CROSSING **A **WALL" **LOOKS
    # *** **LIKE** *** *** *** *** ***.
    # *** AND *** **AND **THE **PROOF **IS **THE **SWEEP**: *** **IF **THE
    # *** **SLIVER **IS **THE **END **CAP**, *** **IT **GROWS **AS **THE **PROBE
    # *** **REACHES **INTO **THE **WALL** *** **-- **AND **IT **VANISHES **WHEN
    # *** **THE **PROBE **STOPS **SHORT **OF **IT** *** *** *** *** ***.
    print("     --- THE PROBE's END-RADIUS SWEEP (is the sliver the end cap?)")
    for _r_end in (134.0, 135.0, 136.0, 137.0, 137.5, 138.0, 138.5, 139.0):
        _probe = cq.Solid.makeCylinder(
            2.0, _r_end - 98.0,
            cq.Vector(98.0 * math.cos(math.radians(345.23)),
                      98.0 * math.sin(math.radians(345.23)), -76.0),
            cq.Vector(math.cos(math.radians(345.23)),
                      math.sin(math.radians(345.23)), 0.0))
        _vol = 0.0
        for _name in ("v24_central_electronics_canister",
                      "fixed_common_motor_chamber",
                      "fixed_motor_chamber_nut_bosses"):
            if _name not in components:
                continue
            try:
                _piece = components[_name].intersect(_probe)
                _vol += sum(s.Volume() for s in _piece.Solids())
            except Exception:
                pass
        print("       the probe ends at r %6.1f : %9.4f mm3" % (_r_end, _vol))

    _lead_blocked = {}
    for _az in _lead_azs:
        for _zz in _lead_zs:
            _probe = cq.Solid.makeCylinder(
                2.0, 137.0 - 98.0,
                cq.Vector(98.0 * math.cos(math.radians(_az)),
                          98.0 * math.sin(math.radians(_az)), _zz),
                cq.Vector(math.cos(math.radians(_az)),
                          math.sin(math.radians(_az)), 0.0))
            _vol = 0.0
            for _name in ("v24_central_electronics_canister",
                          "fixed_common_motor_chamber",
                          "fixed_motor_chamber_nut_bosses"):
                if _name not in components:
                    continue
                try:
                    _piece = components[_name].intersect(_probe)
                    _vol += sum(s.Volume() for s in _piece.Solids())
                except Exception:
                    pass
            _lead_blocked[(_az, _zz)] = _vol
    _worst_lead = max(_lead_blocked.values())
    print()
    print("     the run: from the ESC's backing (r 98) out to r 137")
    for _az in _lead_azs:
        print("     az %7.2f : %s"
              % (_az, " ".join("%7.3f" % _lead_blocked[(_az, _zz)]
                               for _zz in _lead_zs)))
    print("     the heights: %s" % _lead_zs)
    print("     the worst wall the lead meets: %.4f mm3" % _worst_lead)
    print("     => the lead crosses NO wall: %s"
          % ("YES -- it needs no seal" if _worst_lead < 0.01
             else "NO -- it crosses something"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
