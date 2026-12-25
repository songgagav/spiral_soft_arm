"""THE **PROBE**: *** **WHY **THE **MOTOR **PORTS **SCAN **RETURNS
*** **NOTHING** *** *** *** *** ***.

*** AND (2026-12-18) *** **THE **SEALING **KIT's **`the_ports`** **USED
*** **TO **FIND **THREE **PORTS**, *** **AND **NOW **IT **FINDS
*** **NONE** *** **-- **AND **THE **DOCUMENT **THEN **DIES **ON
*** **`max()` **OF **AN **EMPTY **SEQUENCE** *** *** *** *** ***.
*** AND *** **THIS **PROBE **REPORTS **EACH **FILTER's **COUNT** *** **SO
*** **THE **GATE **THAT **CLOSED **IS **NAMED** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_port_probe.py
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

import v30_sealing_kit as kit  # noqa: E402
import v30_assembly_service_process as asp  # noqa: E402
import v30_machine_contract as machine  # noqa: E402
import model_contract as mct  # noqa: E402


def main() -> int:
    contract = mct.load_contract(mct.PARAMETERS_PATH,
                                 overlay=machine.the_v30_machine_contract())
    components = asp._the_components(contract)

    chamber = components["fixed_common_motor_chamber"]
    chamber_z = kit.the_radial_extent(chamber)
    z_lo = chamber_z["the_z_min_mm"] + 5.0
    z_hi = chamber_z["the_z_max_mm"] - 5.0
    print("  the chamber's z: %.1f .. %.1f  -> the band %.1f .. %.1f"
          % (chamber_z["the_z_min_mm"], chamber_z["the_z_max_mm"], z_lo, z_hi))

    canister = components["v24_central_electronics_canister"]
    ce = kit.the_radial_extent(canister)
    port_r_min = float(ce["the_r_min_mm"]) - 20.0
    port_r_max = float(ce["the_r_max_mm"]) + 20.0
    print("  the canister's r: %.4f .. %.4f -> the band %.4f .. %.4f"
          % (ce["the_r_min_mm"], ce["the_r_max_mm"], port_r_min, port_r_max))

    for name in ("v24_central_electronics_canister", "fixed_common_motor_chamber"):
        solid = components[name]
        print("  --- %s" % name)
        n_cyl = 0
        n_span = 0
        n_z = 0
        n_rad = 0
        kept = []
        for face in solid.Faces():
            if face.geomType() != "CYLINDER":
                continue
            n_cyl += 1
            for wire in face.Wires():
                extent = kit.the_wire_extent(wire)
                if extent is None:
                    continue
                if extent["the_span_deg"] < 1.0 or extent["the_span_deg"] > 90.0:
                    continue
                n_span += 1
                if (extent["the_z_max_mm"] - extent["the_z_min_mm"]) > 30.0:
                    continue
                n_z += 1
                if not (z_lo <= extent["the_z_min_mm"]
                        and extent["the_z_max_mm"] <= z_hi):
                    continue
                if (extent["the_r_max_mm"] < port_r_min
                        or extent["the_r_min_mm"] > port_r_max):
                    continue
                n_rad += 1
                kept.append(extent)
            else:
                pass
        print("      the cylindrical faces %d, the wires %d, the z band %d, "
              "the radial band %d" % (n_cyl, n_span, n_z, n_rad))
        for extent in kept[:6]:
            print("        kept: az %.1f span %.2f z %.1f..%.1f r %.2f..%.2f"
                  % (extent["the_azimuth_min_deg"], extent["the_span_deg"],
                     extent["the_z_min_mm"], extent["the_z_max_mm"],
                     extent["the_r_min_mm"], extent["the_r_max_mm"]))
        # *** AND *** **AND **THE **Z-PASSING **WIRES **THAT **THE
        # *** **RADIAL **GATE **REJECTED** *** **-- **THE **GATE **IS
        # *** **THE **SUSPECT** *** *** *** *** ***.
        print("      the z-passing wires and their radial bands:")
        shown = 0
        for face in solid.Faces():
            if face.geomType() != "CYLINDER":
                continue
            for wire in face.Wires():
                extent = kit.the_wire_extent(wire)
                if extent is None:
                    continue
                if extent["the_span_deg"] < 1.0 or extent["the_span_deg"] > 90.0:
                    continue
                if (extent["the_z_max_mm"] - extent["the_z_min_mm"]) > 30.0:
                    continue
                if not (z_lo <= extent["the_z_min_mm"]
                        and extent["the_z_max_mm"] <= z_hi):
                    continue
                if shown < 14:
                    print("        az %7.2f span %6.2f z %7.1f..%-7.1f "
                          "r %8.3f..%-8.3f %s"
                          % (extent["the_azimuth_min_deg"],
                             extent["the_span_deg"],
                             extent["the_z_min_mm"], extent["the_z_max_mm"],
                             extent["the_r_min_mm"], extent["the_r_max_mm"],
                             "KEPT" if (extent["the_r_max_mm"] >= port_r_min
                                        and extent["the_r_min_mm"] <= port_r_max)
                             else "REJECTED"))
                shown += 1
    print("  the ports the kit finds: %d"
          % len(kit.the_ports(components)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
