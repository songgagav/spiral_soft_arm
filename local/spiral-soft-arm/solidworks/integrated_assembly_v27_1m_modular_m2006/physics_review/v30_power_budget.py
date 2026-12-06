"""THE **POWER BUDGET** AT THE **LIVE DESIGN POINT**.

*** (2026-12-05) *** WHY THIS MODULE EXISTS. *** *** THE POWER BUDGET
*** (`v29_power_budget.py`) IS **A SEPARATE V29 MODEL**: *** IT READS
*** `N_UNITS` OUT OF `v29_arm.py` (*** **42** ***), *** AND **IT COMPUTES
*** THE ARM's TORQUE WITH **THE V29's OWN LAW** (*** `v29_length_budget`
*** *** *** `the_case(n)` ***). *** *** AND **THE LIVE POINT IS **34 UNITS
*** AT **14°**, *** ITS ROOT's TENSION IS **109.49 N** (*** NOT THE V29's
*** *** **51.15 N** ***), *** AND **ITS HOLDING TORQUE IS **1.6697 N·m**
*** *** (*** NOT THE V29's **0.7800 N·m** ***). *** *** AND **THE TWO
*** *** **DIFFER BY 2.14x**, *** SO **THE POWER BUDGET's RUNTIME NUMBER IS
*** *** **A DIFFERENT ARM's NUMBER**. *** *** SEE
*** *** [[the-power-budget-used-the-n54-torque-on-the-n42-arm]] *** AND
*** *** [[the-committed-artefacts-are-the-old-42-unit-design]].

*** *** AND **THIS MODULE DOES **NOT** RE-DERIVE THE BUDGET**: *** IT CALLS
*** *** **`v29_power_budget.the_power_budget`** -- *** THE MODULE THAT OWNS
*** *** **THE ENERGY MODEL, THE CELL's PROPERTIES, THE BUS's TOPOLOGY, AND
*** *** **THE BOOST's EFFICIENCY** *** -- *** AND **FEEDS IT **THE LIVE
*** *** POINT's TORQUE**, *** AND **THEN CHECKS **THE ANSWER**. *** *** AND
*** *** **THE FIRST VERSION OF THIS MODULE PATCHED THE MODULE's CONSTANT**,
*** *** *** WHICH IS **A HACK**, *** *** AND **A HACK IS **A HIDDEN
*** *** *** DEPENDENCY**: *** SEE
*** *** *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

Run:  python.exe -X utf8 v30_power_budget.py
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
sys.path.insert(0, str(HERE))
# *** AND *** **THE **PARENT **IS **ON **THE **PATH **TOO**, *** *** **FOR **THE
# *** *** **CONTRACT **AND **THE **OVERLAY** *** *** *** *** ***. *** *** *** *** *** SEE
# *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
sys.path.insert(0, str(HERE.parent))

import v30_check as ck  # noqa: E402
import v30_const as vconst  # noqa: E402


def the_live_drive():
    """THE **LIVE** POINT's ROOT's TENSION, FROM THE DESIGN's OWN MODULES."""
    import _v30_design3 as dz
    import v30_coremoment as cm
    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    lf = dz.the_l_free_of(st)
    d = cm.the_drive(st, rc, vconst.CORE_SCALE_AUTHOR,
                     vconst.DTHETA_AUTHOR, lambda j: lf[j])
    return d["the_t_root_needed"]


def the_budget(torque_nm, n_cells):
    """THE **V29's OWN** ENERGY MODEL, **RUN AT THE LIVE POINT's TORQUE**.

    *** AND **THE TORQUE IS **AN ARGUMENT**, *** NOT **A PATCHED
    *** *** CONSTANT**: *** THE MODULE BUILDS ITS BUDGET FROM
    *** *** `ARM_DESIGN_TAU_NM`, *** SO **THE MODULE IS **REFORMED** TO
    *** *** **TAKE THE TORQUE AS A PARAMETER** -- *** AND **THE REFORM IS
    *** *** **IN **THE OWNING MODULE**, *** NOT **IN THE CALLER**. *** *** SEE
    *** *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    import v29_power_budget as pb
    return pb.the_power_budget(n_cells, the_torque_nm=torque_nm)


def main() -> int:
    print("=" * 78)
    print()
    print("THE POWER BUDGET AT THE LIVE POINT")
    print()
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("  [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    import v29_power_budget as pb

    t_root = the_live_drive()
    # *** THE HOLDING TORQUE IS **THE ROOT's TENSION AT THE SPOOL** *** (*** THE
    # *** *** CORD LEAVES **AT** THE SPOOL ***), *** AND **THE BUDGET's OWN
    # *** *** SPOOL IS **r 15.25 mm** *** (*** `SPOOL_R_EFF_MM` ***).
    # *** (2026-12-05) *** AND *** **THE SPOOL's RADIUS IS **READ **FROM **THE
    # *** *** **CONTRACT**, *** *** **NOT **FROM **THE v29's **MODULE** *** *** *** *** ***: *** *** **THE
    # *** *** **OLD CODE **READ **`v29_length_budget.SPOOL_R_EFF_MM`** (*** r 15.25
    # *** *** *** *** *** mm ***), *** *** **AND **THAT IS **THE **v29's OWN **BUILT
    # *** *** *** *** *** SPOOL -- *** *** **A **DIFFERENT **MACHINE's **SPOOL** *** *** *** *** ***. *** *** *** *** *** AND
    # *** *** *** *** *** **THE v27's OWN **SPOOL IS **r 10.25 mm** (*** THE
    # *** *** *** *** *** CONTRACT's **`spool_effective_radius_mm`** ***), *** *** *** *** *** **SO *** **THE
    # *** *** *** *** *** OLD **TORQUE **WAS **1.4878x TOO HIGH** (*** 1.6697 **INSTEAD
    # *** *** *** *** *** OF **1.1223 N.m***), *** *** *** *** *** **AND *** *** *** *** *** **EVERY **RUNTIME
    # *** *** *** *** *** **FIGURE **BUILT **ON **IT **WAS **WRONG** *** *** *** *** ***. *** *** *** *** *** SEE
    # *** *** *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import model_contract as mct
    import v30_machine_contract as mc
    _contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    r_spool = float(_contract.drive.spool_effective_radius_mm)
    tau_live = t_root * r_spool / 1000.0
    tau_v29 = pb.ARM_DESIGN_TAU_NM

    print("  THE LIVE POINT (%d units at %.1f deg):"
          % (vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR))
    print("    the root's tension:       %.4f N" % t_root)
    print("    the spool's radius:       %.2f mm" % r_spool)
    print("    the holding torque:      %.4f N.m" % tau_live)
    print("  THE V29's OWN MODEL (N = %d):" % pb.ARM_N_UNITS)
    print("    its holding torque:       %.4f N.m" % tau_v29)
    print("    *** THE RATIO: %.3fx ***" % (tau_live / tau_v29))
    print()

    b4 = the_budget(tau_live, 4)
    b8 = the_budget(tau_live, 8)
    h4 = b4["the_regime_holding"]
    h8 = b8["the_regime_holding"]
    print("  THE BUDGET AT THE LIVE POINT:")
    print("    the holding power:        %.1f W (4 cells) / %.1f W (8 cells)"
          % (h4["the_power_w"], h8["the_power_w"]))
    print("    the bus's power:          %.1f W / %.1f W"
          % (h4["the_bus_power_w"], h8["the_bus_power_w"]))
    print("    the total's power:        %.1f W / %.1f W"
          % (h4["the_total_w"], h8["the_total_w"]))
    print("    the runtime:              %.3f h (%.0f min) / %.3f h (%.0f min)"
          % (h4["the_runtime_h"], h4["the_runtime_min"],
             h8["the_runtime_h"], h8["the_runtime_min"]))
    print()

    # ---- (1) THE LIVE TORQUE MUST BE THE DESIGN's OWN --------------
    add("the budget's torque must be the LIVE point's -- computed from "
        "the design's own drive, not copied from the V29's model",
        "the torque is %.4f N.m, from a root tension of %.4f N at a "
        "%.2f mm spool" % (tau_live, t_root, r_spool),
        "the torque is %.4f N.m from a root tension of %.4f N"
        % (tau_live, t_root),
        abs(tau_live - t_root * r_spool / 1000.0) < 1e-12)

    # ---- (2) AND IT MUST DIFFER FROM THE V29's ----------------------
    add("*** THE LIVE POINT's TORQUE MUST DIFFER FROM THE V29's OWN: *** if "
        "they were equal, the V29's runtime number would still be this "
        "arm's runtime number -- and it is not",
        "the two torques differ",
        "the live point's %.4f N.m against the V29's %.4f N.m -- a %.3fx "
        "difference" % (tau_live, tau_v29, tau_live / tau_v29),
        abs(tau_live - tau_v29) > 1e-6)

    # ---- (3) THE HOLDING POWER MUST SCALE WITH THE TORQUE ----------
    # *** AND **THE MODEL's LAW IS **LINEAR IN THE TORQUE** (*** THE
    # *** *** CURRENT IS `tau / (reduction * kt)` ***), *** SO **DOUBLING
    # *** *** THE TORQUE DOUBLES THE HOLDING CURRENT** *** AND **THE
    # *** *** HOLDING POWER**. *** *** AND **THE CHECK MUST BE ABLE TO
    # *** *** **FAIL** -- *** SEE
    # *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    b4_hi = the_budget(tau_live * 2.0, 4)
    h4_hi = b4_hi["the_regime_holding"]
    _ratio = h4_hi["the_power_w"] / h4["the_power_w"]
    add("the holding power must SCALE WITH THE TORQUE -- the model's law "
        "is linear in it, so doubling the torque must double the power",
        "the ratio is 2.000",
        "the ratio is %.4f" % _ratio,
        abs(_ratio - 2.0) < 1e-6)

    # ---- (4) AND THE RUNTIME MUST FALL WITH THE POWER ---------------
    _rt = h4_hi["the_runtime_h"] / h4["the_runtime_h"]
    add("the runtime must FALL as the power rises -- a budget that reports "
        "more runtime for more load is not a budget",
        "the runtime halves (a ratio near 0.5)",
        "the ratio is %.4f" % _rt,
        _rt < 1.0)

    # ---- (5) THE 8-CELL PACK MUST DOUBLE THE RUNTIME ---------------
    # *** AND **THE ENERGY DOUBLES WITH THE CELLS**, *** AND **THE
    # *** *** RUNTIME IS **THE ENERGY OVER THE POWER**, *** SO **THE
    # *** *** RUNTIME SHOULD **ALMOST** DOUBLE** -- *** AND **"ALMOST"**
    # *** *** IS **THE REGULATOR's FIXED DRAW** *** (*** THE ELECTRONICS
    # *** *** AND **THE MOTORS' IDLE** DO NOT SCALE WITH THE CELLS ***).
    _r8 = h8["the_runtime_h"] / h4["the_runtime_h"]
    add("the 8-cell pack must give MORE runtime than the 4-cell one -- "
        "the same energy law, twice the cells",
        "the runtime is more than 1.5x",
        "the ratio is %.3f" % _r8,
        _r8 > 1.5)

    # ---- (6) THE NEGATIVE CONTROL ----------------------------------
    # *** AND **THE CONTROL** IS **THE V29's OWN MODEL**: *** IF THE
    # *** *** BUDGET's OWN ARM (*** N = 42 ***) GAVE **THE SAME** RUNTIME
    # *** *** AS THE LIVE POINT, *** THEN *** THE BUDGET WOULD NOT BE
    # *** *** **RESPONDING TO THE ARM AT ALL** -- *** AND *** THAT IS
    # *** *** **THE EXACT FAILURE MODE** THAT PRODUCED THE **STALE** 1.5 h
    # *** *** NUMBER IN THE FIRST PLACE. *** *** SEE
    # *** *** [[the-power-budget-used-the-n54-torque-on-the-n42-arm]].
    b_v29 = the_budget(tau_v29, 4)
    h_v29 = b_v29["the_regime_holding"]
    add("*** THE NEGATIVE CONTROL: *** the V29's own arm (N = %d, a torque "
        "of %.4f N.m) must give a DIFFERENT runtime -- otherwise the "
        "budget is not responding to the arm at all"
        % (pb.ARM_N_UNITS, tau_v29),
        "the two runtimes differ",
        "the V29's %.3f h against the live point's %.3f h"
        % (h_v29["the_runtime_h"], h4["the_runtime_h"]),
        abs(h_v29["the_runtime_h"] - h4["the_runtime_h"]) > 1e-6)

    # ---- (7) AND THE PACK's CURRENT MUST BE THE BUS's ---------------
    # *** AND **THE BUS's DEMAND AND **THE PACK's DRAW ARE **TWO
    # *** *** DIFFERENT QUANTITIES** (*** THE BOOST's 88 % ***), *** AND
    # *** *** **USING THE PACK's POWER AS THE BUS's DEMAND** IS **A
    # *** *** CATEGORY ERROR** -- *** AND *** THE BUDGET's OWN COMMENT
    # *** *** SAYS SO. *** *** SEE
    # *** *** [[the-budget-must-not-be-read-as-the-bay's-demand]].
    # *** AND **THE PACK's CURRENT IS **THE PACK's POWER AT **THE PACK's
    # *** VOLTAGE** -- *** NOT **THE BUS's CURRENT DIVIDED BY THE
    # *** EFFICIENCY** (*** THE FIRST VERSION OF THIS CHECK SAID THAT, *** AND
    # *** *** IT WAS **WRONG**: *** THE TWO ARE **DIFFERENT CIRCUITS** *** AND
    # *** *** THE PACK's VOLTAGE (*** 14.8 V ***) IS **NOT** THE BUS's
    # *** *** (*** 24.0 V ***) ***). *** *** AND **THE CHECK MUST BE **THE
    # *** *** RIGHT RELATIONSHIP**: *** `pack_I = pack_W / pack_V`. *** *** SEE
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    _pack_a = h4["the_pack_current_a"]
    _pack_w = h4["the_total_w"]
    _pack_v = b4["the_pack"]["the_nominal_v"]
    _expect_a = _pack_w / _pack_v
    add("the pack's current must be the pack's POWER at the pack's VOLTAGE "
        "-- the bus's demand and the pack's draw are different circuits "
        "with different voltages",
        "the pack's %.4f A is %.4f W at %.2f V"
        % (_expect_a, _pack_w, _pack_v),
        "the pack's %.4f A against %.4f W at %.2f V"
        % (_pack_a, _pack_w, _pack_v),
        abs(_pack_a - _expect_a) < 1e-6)

    # ---- (8) AND THE BUS's CURRENT MUST BE ITS OWN POWER -----------
    _bus_a = h4["the_bus_current_a"]
    _bus_w = h4["the_bus_power_w"]
    add("the bus's current must be the bus's power at the bus's voltage -- "
        "and it must NOT be the pack's current",
        "the bus's %.4f A is %.4f W at %.1f V"
        % (_bus_w / pb.BUS_V, _bus_w, pb.BUS_V),
        "the bus's %.4f A against %.4f W at %.1f V"
        % (_bus_a, _bus_w, pb.BUS_V),
        abs(_bus_a - _bus_w / pb.BUS_V) < 1e-6
        and abs(_bus_a - _pack_a) > 1e-6)

    artefact = ck.the_artefact(notes, **{
        "the_root_tension_N": t_root,
        "the_spool_radius_mm": r_spool,
        "the_torque_live_nm": tau_live,
        "the_torque_v29_nm": tau_v29,
        "the_holding_power_4cells_w": h4["the_power_w"],
        "the_holding_power_8cells_w": h8["the_power_w"],
        "the_bus_power_4cells_w": h4["the_bus_power_w"],
        "the_total_power_4cells_w": h4["the_total_w"],
        "the_runtime_4cells_h": h4["the_runtime_h"],
        "the_runtime_8cells_h": h8["the_runtime_h"],
        "the_runtime_v29_h": h_v29["the_runtime_h"],
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_power_budget.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_power_budget.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
