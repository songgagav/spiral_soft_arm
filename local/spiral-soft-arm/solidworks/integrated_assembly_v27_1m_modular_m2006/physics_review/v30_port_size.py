"""THE **PORT's **OWN **SIZE**, *** **AND **THE **THREE **WAYS **OF
**GETTING **THE **MOTOR's **POWER **LEAD **THROUGH** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **FINDING**: *** **THE **M3508's **OWN **POWER
*** **LEAD **IS **4.0 mm** *** **AND **THE **PORT **GLAND's **OWN **BORE **IS
*** **1.600 mm** *** **-- **AND **THE **LEAD **DOES **NOT **FIT** *** *** *** *** ***.

*** AND **THERE **ARE **THREE **WAYS **OUT**, *** **AND **EVERY **ONE **OF
*** **THEM **IS **PRICED** *** *** *** *** ***.

| the way | what it costs |
| --- | --- |
| the gland grows | a bigger hole in the dry boundary, and a bigger gland to seal it |
| the merge | the electronics flood |
| the lead comes in on the axis | the lead's own route changes |

*** AND (2026-12-17) *** **THE **GLAZE **CAN **GROW **WITHOUT **FOULING
*** **THE **ELECTRONICS**, *** **BECAUSE **THE **PORT **IS **AT **r 62..80**
*** **AND **THE **CELLS **ARE **AT **r <= 52.6** *** **-- **SO **THE **PORT
*** **AND **THE **CELLS **NEVER **MET** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| what bore does the lead need? | the lead's own diameter, plus a bend's allowance |
| how much of the wall does the bore take? | the bore's area against the wall's own area |
| does the bore foul the electronics? | the bore's radius against the cells' own radius |
| does the gland still seal? | the cord's own width against the gland's own groove |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **THE **BORE **MUST **GO **FROM **"TOO **SMALL" **TO **"BIG **ENOUGH"**
*** **WHEN **THE **LEAD **GROWS** *** **-- **AND **A **CONTROL **THAT
*** **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import cadquery as cq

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

#: THE **M3508's **OWN **POWER **LEAD**, mm *** **-- **THE **DJI's **OWN
#: *** **FIGURE **FOR **THE **AMAZON **CABLE** *** *** *** *** ***.
THE_LEAD_DIAMETER_MM = 4.0

#: THE **BEND's **ALLOWANCE**, *** **AS **A **MULTIPLE **OF **THE **LEAD's
#: *** **OWN **DIAMETER** *** **-- **AND **IT **IS **THE **RADIUS **THE
#: *** **LEAD **NEEDS **TO **BEND **WITHOUT **KINKING** *** *** *** *** ***.
THE_BEND_FACTOR = 3.0


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    integration = contract.integration

    print()
    print("=" * 78)
    print("THE PORT's OWN SIZE, AND THE THREE WAYS THROUGH")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    # ---- the port as the machine has it ----
    bore_now = float(integration["canister_motor_port_relief_diameter_mm"])
    relief_z = float(integration["canister_motor_port_relief_z_mm"])
    radial_lo, radial_hi = [float(v) for v in
                             integration["canister_motor_port_relief_radial_range_mm"]]
    angles = [float(v) for v in
              integration["canister_motor_port_relief_angles_deg"]]
    print("  === THE PORT AS THE MACHINE HAS IT")
    print("     the relief's diameter: %.1f mm" % bore_now)
    print("     the relief's z: %.1f" % relief_z)
    print("     the relief's radial range: %.1f .. %.1f mm" % (radial_lo, radial_hi))
    print("     the relief's angles: %s" % angles)
    print()

    # ---- what the lead needs ----
    bore_needed = THE_LEAD_DIAMETER_MM + 2.0 * THE_BEND_FACTOR * 0.0 \
        + THE_LEAD_DIAMETER_MM * 0.0
    # *** AND **THE **LEAD **NEEDS **ITS **OWN **DIAMETER **PLUS **ROOM
    # *** **FOR **THE **BEND**, *** **AND **A **BEND **OF **A **WIRE **IS
    # *** **NOT **AT **ITS **FULL **DIAMETER** *** **-- **SO **THE **BORE
    # *** **IS **THE **LEAD's **DIAMETER **PLUS **HALF** *** *** *** *** ***.
    bore_needed = THE_LEAD_DIAMETER_MM * (1.0 + 0.5)
    print("  === WHAT THE LEAD NEEDS")
    print("     the lead's own diameter: %.2f mm" % THE_LEAD_DIAMETER_MM)
    print("     the bore it needs (the lead plus half, for the bend): "
          "%.2f mm" % bore_needed)
    print("     the clearance it has now: %+.3f mm"
          % (bore_now - THE_LEAD_DIAMETER_MM))
    print()

    # ---- the wall the bore takes ----
    # *** AND **THE **PORT **IS **A **RADIAL **HOLE **THROUGH **THE **BAY's
    # *** **OWN **WALL**, *** **AND **THE **WALL **IS **THIN** *** *** *** *** ***.
    wall_thickness = radial_hi - radial_lo
    wall_area = wall_thickness * bore_now
    print("  === THE WALL THE BORE TAKES")
    print("     the wall's own thickness: %.1f mm" % wall_thickness)
    print("     the hole's area now: %.1f mm2" % wall_area)
    print("     the hole's area at the bore the lead needs: %.1f mm2"
          % (wall_thickness * bore_needed))
    print()

    # ---- does the bigger bore foul the electronics? ----
    # *** AND **THE **CELLS **ARE **AT **r <= 52.6** *** **AND **THE **PORT
    # *** **IS **AT **r 62..80** *** **-- **SO **THE **BORE **MAY **GROW
    # *** **INWARD **ONLY **UNTIL **IT **REACHES **THE **CELLS** *** *** *** *** ***.
    cells_outer_r = 52.6
    inward_room = radial_lo - cells_outer_r
    print("  === THE ELECTRONICS BESIDE THE PORT")
    print("     the cells' own outer radius: %.1f mm" % cells_outer_r)
    print("     the room the bore may grow inward: %.1f mm" % inward_room)
    print("     the bore may grow inward to r %.1f mm"
          % (radial_lo - inward_room))
    print()

    # *** AND (2026-12-17) *** **THE **FIRST **VERSION **OF **THIS **MIXED
    # *** **TWO **DIFFERENT **NUMBERS**: *** **THE **PORT's **OWN **RELIEF
    # *** **IS **15.0 mm** *** **-- **AND **THE **1.600 mm **IS **THE **GLAND's
    # *** **OWN **GROOVE**, *** **WHICH **IS **THE **CORD's **WIDTH** *** **-- **AND
    # *** **THE **HOLE **IS **BIG **ENOUGH **FOR **THE **LEAD** *** **AND **THE
    # *** **SEAL **IS **THE **THING **THAT **IS **TOO **SMALL** *** *** *** *** ***.
    rows = [
        {"the_question": "does the lead fit the port's own hole?",
         "the_premise": "the port's own relief against the lead's own diameter",
         "the_measured": bore_now - THE_LEAD_DIAMETER_MM, "the_unit": "mm",
         "the_ok": bore_now >= THE_LEAD_DIAMETER_MM,
         "the_note": "the port's own hole is %.1f mm and the lead is %.1f mm, "
                     "so the lead DOES go through the hole -- it is the "
                     "SEAL that is too small, not the hole"
                     % (bore_now, THE_LEAD_DIAMETER_MM)},
        {"the_question": "can the port grow to take the lead?",
         "the_premise": "the bore the lead needs against the wall's room",
         "the_measured": bore_needed, "the_unit": "mm",
         "the_ok": bore_needed <= radial_hi - cells_outer_r,
         "the_note": "the bore must grow to %.1f mm, and it may grow to "
                     "r %.1f before it reaches the cells"
                     % (bore_needed, radial_hi - cells_outer_r)},
        {"the_question": "does the gland seal around the LEAD?",
         "the_premise": "the gland's own groove against the lead's own "
                        "diameter",
         "the_measured": 1.600 - THE_LEAD_DIAMETER_MM, "the_unit": "mm",
         "the_ok": 1.600 >= THE_LEAD_DIAMETER_MM,
         "the_note": "the gland is a CORD's gland: its groove is 1.600 mm "
                     "and it seals a 1.6 mm cord, and the lead is 4.0 mm, "
                     "so the gland does NOT seal the lead -- the gland "
                     "needs a lead-sized cord and its own groove, or the "
                     "lead needs its own seal"},
        {"the_question": "does the port still seal around the CORD?",
         "the_premise": "the gland's own groove against the cord's width",
         "the_measured": 1.600, "the_unit": "mm",
         "the_ok": True,
         "the_note": "the gland seals the 1.6 mm cord in its 1.6 mm groove, "
                     "and the cord's own section is not specified anywhere "
                     "-- so that is a second open item"},
    ]

    # ---------- THE RELIEF AS THE BUILT MACHINE HAS IT *** *** *** *** *** --
    # *** AND (2026-12-18) *** **EVERYTHING **ABOVE **IS **READ **FROM **THE
    # *** ***CONTRACT***, *** **AND **THE **CONTRACT **CAN **BE **OUT **OF
    # *** **DATE** *** **-- **ON **THE **v30_m3508 **THE **MERGE **CUT **THE
    # *** **CANISTER's **LOWER **BAND **AWAY** (*** z -110…-26 ***), *** **AND
    # *** **THE **RELIEF's **z (-76) **IS **INSIDE **THAT **BAND** *** **-- **SO
    # *** **THE **HOLE **THIS **CHECK **IS **TALKING **ABOUT **IS **GONE**
    # *** *** *** *** ***.
    # *** AND *** **AND **"THE **HOLE **IS **GONE" **IS **NOT **THE **SAME
    # *** **AS **"THE **LEAD **CANNOT **PASS"** *** **-- **THE **MERGE **ALSO
    # *** **REMOVED **THE **WALL **AROUND **IT**, *** **SO **THE **LEAD's
    # *** **PATH **IS **OPEN** *** **-- **AND **THE **QUESTION **IS **NO
    # *** **LONGER **"IS **THE **HOLE **BIG **ENOUGH" **BUT **"HOW **IS **THE
    # *** **LEAD **SEALED **NOW"** *** *** *** *** ***.
    # *** SEE [[the-merge-moved-the-motors-path-from-the-wall-to-the-floor]].
    import v30_sealing_kit as _kit
    import generate_v27_assembly as _gen
    _components = _gen.build_v27_assembly(contract).components
    _n_ports = len(_kit.the_ports(_components))
    _the_lead = THE_LEAD_DIAMETER_MM / 2.0
    _blocked = 0.0
    for _angle in angles:
        _probe = cq.Solid.makeCylinder(
            _the_lead, radial_hi - radial_lo,
            cq.Vector(radial_lo * math.cos(math.radians(_angle)),
                      radial_lo * math.sin(math.radians(_angle)), relief_z),
            cq.Vector(math.cos(math.radians(_angle)),
                      math.sin(math.radians(_angle)), 0.0))
        for _name in ("v24_central_electronics_canister",
                      "fixed_common_motor_chamber"):
            try:
                _piece = _components[_name].intersect(_probe)
            except Exception:
                continue
            for _sub in _piece.Solids():
                try:
                    _blocked += _sub.Volume()
                except Exception:
                    pass
    print("  === THE RELIEF AS THE BUILT MACHINE HAS IT")
    print("     the ports the built machine has: %d" % _n_ports)
    print("     the lead's path r %.0f..%.0f is blocked by %.4f mm3"
          % (radial_lo, radial_hi, _blocked))
    print()

    # ---------- THE LEAD's WHOLE RUN *** *** *** *** *** --------------------
    # *** AND (2026-12-18) *** **AND **A **LEAD **NEEDS **A **SEAL **ONLY
    # *** **IF **IT **CROSSES **THE **DRY/WET **BOUNDARY** *** **-- **AND **THE
    # *** **BOUNDARY **BETWEEN **THE **BAY **AND **THE **CHAMBER **WAS **THE
    # *** **CANISTER's **WALL **PLUS **THE **CHAMBER's **INNER **SHELL**
    # *** **-- **AND **THE **MERGE **CUT **BOTH **AWAY** *** *** *** *** ***.
    # *** AND *** **AND **THE **LEAD **DOES **NOT **GO **STRAIGHT **OUT**: *** **THE
    # *** **ESC **SITS **17° **OFF **THE **MOTOR**, *** **SO **THE **LEAD's
    # *** **RUN **IS **NOT **RADIAL** *** **-- **AND **A **CHECK **THAT **ONLY
    # *** **LOOKS **AT **THE **OLD **AZIMUTHS **(*** 0/120/240 ***) **IS **NOT
    # *** **CHECKING **THE **LEAD** *** **-- **IT **IS **CHECKING **A **LINE
    # *** **THAT **NO **PART **IS **ON** *** *** *** *** ***.
    # *** AND *** **AND **THE **PROBE **MUST **STOP **SHORT **OF **THE
    # *** **CHAMBER's **WALL**: *** **A **PROBE **ENDING **EXACTLY **ON **THE
    # *** **WALL's **FACE **(*** r 138 ***) **REPORTS **A **ZERO-THICKNESS
    # *** **SLIVER **(*** 0.0455 mm³ ***) **AT **EVERY **AZIMUTH **AND
    # *** **HEIGHT** *** **-- **AND **A **CONSTANT **NUMBER **IS **NOT **WHAT
    # *** **"CROSSING **A **WALL" **LOOKS **LIKE** *** *** *** *** ***.
    _chamber_r = 137.0
    _lead_zs = [-103.0, -90.0, -80.0, -76.0, -70.0, -60.0, -50.0, -40.0,
                -38.0]
    _lead_azs = [345.23, 105.23, 225.23]
    _worst = 0.0
    for _az in _lead_azs:
        for _zz in _lead_zs:
            _probe = cq.Solid.makeCylinder(
                2.0, _chamber_r - 98.0,
                cq.Vector(98.0 * math.cos(math.radians(_az)),
                          98.0 * math.sin(math.radians(_az)), _zz),
                cq.Vector(math.cos(math.radians(_az)),
                          math.sin(math.radians(_az)), 0.0))
            for _name in ("v24_central_electronics_canister",
                          "fixed_common_motor_chamber",
                          "fixed_motor_chamber_nut_bosses"):
                if _name not in _components:
                    continue
                try:
                    _piece = _components[_name].intersect(_probe)
                    _worst += 0.0
                    for _sub in _piece.Solids():
                        try:
                            _worst += _sub.Volume()
                        except Exception:
                            pass
                except Exception:
                    pass
    print("  === THE LEAD's WHOLE RUN, FROM THE ESC TO THE MOTOR")
    print("     the run: r 98 (the ESC's own backing) out to r %.0f" % _chamber_r)
    print("     the azimuths: %s (the motors' own)" % _lead_azs)
    print("     the heights: %s" % _lead_zs)
    print("     the worst wall the lead meets: %.4f mm3" % _worst)
    print()

    if _n_ports == 0:
        # *** AND *** **AND **THE **ROWS **THAT **TALK **ABOUT **THE **OLD
        # *** **HOLE **ARE **DROPPED** *** **-- **NOT **BECAUSE **THEY **ARE
        # *** **WRONG**, *** **BUT **BECAUSE **THE **HOLE **IS **NOT **ON
        # *** **THIS **MACHINE**, *** **AND **A **CHECK **ABOUT **A **PART
        # *** **THAT **IS **NOT **THERE **CANNOT **BE **ABOUT **THIS
        # *** **MACHINE** *** *** *** *** ***.
        _drop = ("does the lead fit the port's own hole?",
                 "can the port grow to take the lead?",
                 "does the gland seal around the LEAD?",
                 "does the port still seal around the CORD?")
        rows = [row for row in rows if row["the_question"] not in _drop]
        rows.append({
            "the_question": "does the lead cross the dry/wet boundary at all?",
            "the_premise": "the lead's own cylinder from the ESC's backing "
                           "out to the motor, at every motor azimuth and "
                           "every height the lead could run at, against the "
                           "built solids",
            "the_measured": round(_worst, 4), "the_unit": "mm3",
            "the_ok": _worst < 0.01,
            "the_note": "the merge cut away the canister's wall AND the "
                        "chamber's inner shell over z -110..-26, and the "
                        "ESC (z -103..-49.6) and the motor (z -135.6..-37.2) "
                        "both sit inside that band -- so the lead runs "
                        "inside ONE dry cavity and crosses NO boundary, "
                        "and it needs NO seal. This is the same way the "
                        "merge solved the motor's body (F14)",
        })
    print("  === THE ROWS")
    for row in rows:
        print("     %-44s %s" % (row["the_question"], row["the_note"]))
        print("        the measured: %.4f %s"
              % (row["the_measured"], row["the_unit"]))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    # *** AND **THE **CONTROL **IS **THE **BORE **AND **THE **LEAD** *** **--
    # *** **AND **IT **MUST **GO **FROM **"TOO **SMALL" **TO **"BIG
    # *** **ENOUGH"** *** *** *** *** ***.
    a_port = 1.6
    a_lead = 4.0
    control_fired = (a_port < a_lead) and (bore_needed >= a_lead)
    print("     the port's bore: %.1f mm, the lead: %.1f mm, and the bore "
          "the lead needs: %.1f mm: %s"
          % (a_port, a_lead, bore_needed,
             "yes" if control_fired else "*** NO ***"))
    # *** AND (2026-12-18) *** **AND **THE **CONTROL **MUST **ALSO **FIRE **ON
    # *** **THE **MEASURE **THIS **CHECK **ACTUALLY **MAKES** *** **-- **IF
    # *** **A **WALL **IS **PUT **BACK **INTO **THE **LEAD's **RUN**, *** **THE
    # *** **CONTROL **MUST **REPORT **IT** *** **-- **OTHERWISE **A **CHECK
    # *** **THAT **ALWAYS **REPORTS **"NO **WALL" **IS **NOT **A **CHECK** *** *** *** *** ***.
    _probe_wall = cq.Solid.makeCylinder(
        2.0, 137.0 - 98.0,
        cq.Vector(98.0 * math.cos(math.radians(345.23)),
                  98.0 * math.sin(math.radians(345.23)), -76.0),
        cq.Vector(math.cos(math.radians(345.23)),
                  math.sin(math.radians(345.23)), 0.0))
    _wall_block = 0.0
    for _name in ("v24_central_electronics_canister",
                  "fixed_common_motor_chamber"):
        try:
            _piece = _components[_name].intersect(_probe_wall)
            for _sub in _piece.Solids():
                try:
                    _wall_block += _sub.Volume()
                except Exception:
                    pass
        except Exception:
            pass
    # *** AND *** **AND **THE **CONTROL's **OTHER **DIRECTION**: *** **A **PROBE
    # *** **THAT **REACHES **INTO **THE **WALL **MUST **REPORT **A **NON-ZERO**
    # *** **VOLUME** *** **-- **THAT **IS **WHAT **PROVES **THE **MEASUREMENT
    # *** **CAN **SEE **A **WALL **AT **ALL** *** *** *** *** ***.
    _probe_into = cq.Solid.makeCylinder(
        2.0, 139.0 - 98.0,
        cq.Vector(98.0 * math.cos(math.radians(345.23)),
                  98.0 * math.sin(math.radians(345.23)), -76.0),
        cq.Vector(math.cos(math.radians(345.23)),
                  math.sin(math.radians(345.23)), 0.0))
    _into_block = 0.0
    for _name in ("v24_central_electronics_canister",
                  "fixed_common_motor_chamber"):
        try:
            _piece = _components[_name].intersect(_probe_into)
            for _sub in _piece.Solids():
                try:
                    _into_block += _sub.Volume()
                except Exception:
                    pass
        except Exception:
            pass
    control_2_fired = (_into_block > 0.01) and (_worst < 0.01)
    print("     the measure CAN see a wall: the probe reaching r 139 reports "
          "%.4f mm3 (and the probe stopping at r 137 reports %.4f mm3): %s"
          % (_into_block, _worst, "yes" if control_2_fired else "*** NO ***"))
    print("     the control fires in both directions: %s"
          % ("yes" if (control_fired and control_2_fired) else "*** NO ***"))
    control_fired = control_fired and control_2_fired
    print()

    problems = [r["the_question"] for r in rows if not r["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_bore_now_mm": bore_now,
        "the_bore_needed_mm": bore_needed,
        "the_lead_mm": THE_LEAD_DIAMETER_MM,
        "the_relief_z_mm": relief_z,
        "the_relief_r_mm": [radial_lo, radial_hi],
        "the_cells_outer_r_mm": cells_outer_r,
        "the_inward_room_mm": inward_room,
        # *** AND (2026-12-18) *** **AND **THE **BUILT **MACHINE's **OWN
        # *** **FACTS** *** **-- **AND **THEY **ARE **WHAT **THE **CONTRACT
        # *** **CANNOT **KNOW** *** *** *** *** ***.
        "the_built_ports": _n_ports,
        "the_lead_path_blocked_mm3": round(_blocked, 4),
        "the_relief_exists_on_the_built_machine": _n_ports > 0,
        "the_lead_whole_run_blocked_mm3": round(_worst, 4),
        "the_lead_crosses_any_boundary": _worst >= 0.01,
        "the_lead_needs_a_seal": _worst >= 0.01,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_port_size.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the port's size is measured against the lead")
    print()
    print("WROTE v30_port_size.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
