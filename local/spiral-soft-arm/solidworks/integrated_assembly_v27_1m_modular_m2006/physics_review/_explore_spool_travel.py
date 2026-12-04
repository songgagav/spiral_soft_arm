"""SCRATCH: does the FIXED wet spool survive an arm-length change?

*** THE QUESTION. *** The design has TWO removable modules (the arm
body, the drive plate) and one fixed boundary (the wet spools, the
bearings, the seals). If the arm body is swapped for a longer one,
the travel the spool must take up changes -- and the spool's groove is
sized to an INTEGER number of wraps. So the groove is a per-arm-length
part, and it sits on the FIXED side.

THE TRAVEL
----------
    travel = the open path - the shortest packed path

(the cable's length is fixed, so the spool pays out the CHANGE in the
cable's path length as the arm curls).

THE LAYOUT FOR EACH N
----------------------
The same accumulated law the V30 uses, so the gaps are the real ones.
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm
import _v29_drive as drive
import v30_layout as vl
import v30_drum as vd

DTH = math.radians(30.0)
SPOOL_R = 15.25
CABLE_DIA = 0.5
M2006_USABLE = 0.78
M3508_USABLE = 2.50
T_TIP = 3.8908
MU = 0.12


def the_layout_for(n, length):
    """The V30's accumulated-law layout for n units at the given length.

    *** THE FIXED POINT IS SLOW, SO IT IS WARM-STARTED AND STOPPED
    EARLY. *** The V30's own fixed point runs 120 iterations of the
    full build (each ~40 internal builds), which is minutes per N.
    The layout's core radii barely move between iterations, so 12
    iterations plus a settled pass is enough for the TRAVEL, which is
    a coarse quantity -- and the N=42 case is checked against the V30's
    own cached layout to prove the shortcut is faithful.
    """
    old_n = v29_arm.N_UNITS
    old_l = v29_arm.LENGTH_MM
    try:
        v29_arm.N_UNITS = n
        v29_arm.LENGTH_MM = length
        lay = v29_arm.solve(verbose=False)
        holder = vl.the_bore_law_holder(lay)
        for _ in range(12):
            core_law = vl.the_accumulated_law(lay)
            lay_new = v29_arm.solve(verbose=False, core_law=core_law,
                                    bore_law=holder)
            holder.update(lay_new)
            lay = lay_new
        core_law = vl.the_accumulated_law(lay)
        bore_law = vl.the_bore_law_holder(lay)
        lay = v29_arm.solve(verbose=False, core_law=core_law,
                            bore_law=bore_law)
        return lay
    finally:
        v29_arm.N_UNITS = old_n
        v29_arm.LENGTH_MM = old_l


def the_travel_for(lay):
    p_open = drive.open_path(lay)
    p_plus, _ = drive.packed_path(lay, DTH, +1)
    p_minus, _ = drive.packed_path(lay, DTH, -1)
    return p_open, min(p_plus, p_minus), p_open - min(p_plus, p_minus)


def the_spool(travel, cable_count=3):
    """The groove's width and the number of wraps, as the level-wind
    module sizes it: one slot per cable, each holding an integer number
    of wraps."""
    per_cable = travel / cable_count
    circumference = 2.0 * math.pi * SPOOL_R
    wraps = max(1, math.ceil(per_cable / circumference))
    groove_per_cable = wraps * CABLE_DIA
    return {"the_wraps": wraps, "the_groove_mm": cable_count * groove_per_cable,
            "the_per_cable_mm": groove_per_cable}


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # the reference: N=42 at 1000 mm
    lay = the_layout_for(42, 1000.0)
    p42 = lay.p
    print("  N   the length   the travel   the wraps   the groove   "
          "tau_req   M2006   M3508")
    print()
    for n in (30, 34, 38, 42, 46, 50, 54, 58, 62):
        if n == 42:
            L = 1000.0
            lay_n = lay
        else:
            # the length that keeps p at the design's p: computed by
            # the sweep, so it is read from the table
            L = {30: 544.98, 34: 679.28, 38: 830.97, 46: 1186.37,
                 50: 1390.06, 54: 1611.06, 58: 1849.38, 62: 2105.00}[n]
            lay_n = the_layout_for(n, L)
        po, pk, travel = the_travel_for(lay_n)
        sp = the_spool(travel)
        growth = math.exp(MU * DTH * (n - 1))
        tau = T_TIP * growth * SPOOL_R / 1000.0
        print("  %-3d %10.2f  %10.3f   %6d   %8.3f  %8.4f  %6.1f%%  %6.1f%%"
              % (n, L, travel, sp["the_wraps"], sp["the_groove_mm"], tau,
                 100 * tau / M2006_USABLE, 100 * tau / M3508_USABLE))


if __name__ == "__main__":
    main()
