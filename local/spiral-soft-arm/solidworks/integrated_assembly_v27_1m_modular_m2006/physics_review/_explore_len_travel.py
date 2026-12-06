"""SCRATCH: the travel and the spool, as the arm's length grows.

The question: if the arm's length changes, does the SPOOL change with it?

The spool is fixed to the base, in the wet chamber. So "swap the arm
without the spool" is possible only if the new arm's TRAVEL still fits
the spool that is already there.

    the travel  = the open path minus the shorter packed path
    the spool   = 3 slots (one per cable), core r 15.0, effective r 15.25
    the wraps   = travel / (2*pi*15.25)
    the width   = 3 slots x wraps x 0.525 pitch

The grasp is HELD FIXED at 3.8908 N -- it is the task, not a property
of the machine -- so the motor's torque grows with the arm's length,
and the core's law (which is sized from the tension) is recomputed
self-consistently for each length.
"""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import v29_arm, _v29_drive as drive

MU = 0.12
DTH_DEG = 30.0
DTH = math.radians(DTH_DEG)
T_TIP = 3.8908
P42 = 0.470515
CABLE_PITCH = 0.525
R_EFF = 15.25
POD_WIDTH = 7.00

def span_for(n, p):
    o1, o2 = v29_arm.N_UNITS, v29_arm.LENGTH_MM
    try:
        v29_arm.N_UNITS = n; v29_arm.LENGTH_MM = 1.0e9
        b = math.log(v29_arm.BASE_DIA_MM / v29_arm.TIP_DIA_MM) / ((n - 1) * DTH)
        sh = v29_arm._layout_shapes(1.0, b, p, DTH_DEG, n)
        a = (v29_arm.TIP_DIA_MM / 2.0) / sh[0]["h_j"]
        rows, s, _, _, _, _ = v29_arm._build(b, p, a, None, None)
        return s
    finally:
        v29_arm.N_UNITS, v29_arm.LENGTH_MM = o1, o2

def law_maker(t_tip, n, e, box):
    """The core's law, with the tip's tension FIXED (the task)."""
    tensions = [t_tip * math.exp(MU * DTH * j) for j in range(n)]
    def law(lengths, hole_rs=None):
        if hole_rs is None:
            lay = box["lay"]
            hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]
        return [(4.0 * tensions[j] * hole_rs[j] * lengths[j]
                 / (math.pi * e * DTH)) ** 0.25 for j in range(n)]
    return law

def layout_for(n, L, t_tip):
    import v29_core
    e = v29_core.CORE_E_MPA
    o1, o2 = v29_arm.N_UNITS, v29_arm.LENGTH_MM
    try:
        v29_arm.N_UNITS = n; v29_arm.LENGTH_MM = L
        lay = v29_arm.solve(verbose=False)
        box = {"lay": lay}
        for _ in range(12):
            law = law_maker(t_tip, n, e, box)
            lay = v29_arm.solve(verbose=False, core_law=law)
            box["lay"] = lay
        return lay
    finally:
        v29_arm.N_UNITS, v29_arm.LENGTH_MM = o1, o2

def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("  N    L(mm)   travel   wraps  width/3slot  cap(mm)  margin  tau_req  M2006%  M3508%", flush=True)
    for n in [42, 44, 46, 48, 50, 52, 54, 56, 58, 60]:
        L = span_for(n, P42)
        lay = layout_for(n, L, T_TIP)
        po = drive.open_path(lay)
        pp, _ = drive.packed_path(lay, DTH, 1)
        pm, _ = drive.packed_path(lay, DTH, -1)
        travel = po - min(pp, pm)
        wraps = travel / (2 * math.pi * R_EFF)
        slots = math.ceil(wraps)
        width = 3 * slots * CABLE_PITCH
        cap = slots * 2 * math.pi * R_EFF
        growth = math.exp(MU * DTH * (n - 1))
        tau = T_TIP * growth * R_EFF / 1000.0
        print("  %-3d %8.1f %8.1f %7.3f %9.3f %9.1f %7.3f %8.4f %7.1f%% %7.1f%%"
              % (n, L, travel, wraps, width, cap, cap / travel, tau,
                 100 * tau / 0.78, 100 * tau / 2.50), flush=True)
    print()
    print("  the pod's cavity: %.2f mm wide.  3 slots x 4 wraps = %.3f mm" % (POD_WIDTH, 3 * 4 * CABLE_PITCH))
    print("  the ceiling: 4 wraps x %.3f mm = %.1f mm of travel per cable" % (2 * math.pi * R_EFF, 4 * 2 * math.pi * R_EFF))

if __name__ == "__main__":
    main()
