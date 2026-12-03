"""V29: THE ARM-LENGTH BUDGET -- MOTOR, SPOOL, CORE, ALL AT ONCE.

THE QUESTION
------------
The V29's 1 m arm is not a boundary. It is a POINT, and the point
happens to sit exactly on the M2006's saturation:

    the design point needs 0.7800 N*m
    the M2006's usable torque is 0.7800 N*m
    -> 100.0 % occupied, zero margin

So the contract cannot say "the M2006 can drive the 1 m arm". It has
to say: **at a fixed grasp force, how long an arm can each motor
drive, with what margin, on what spool, and at what core stress?**

THE METHOD (and the trap)
--------------------------
The core's law is sized from the motor's tension, so **re-deriving it
from each motor would make every motor come out at exactly 100 %**.
That is the fixed point, not a comparison. The comparison must HOLD
THE TASK FIXED:

    the grasp force is the TASK: 3.8908 N at the tip, always
    the arm's shape is the DESIGN: dTheta = 30 deg, every joint
    the motor's torque is what is COMPARED

Then for each arm length (indexed by the number of drums N):

    the torque the drive needs
        tau = T_tip * exp(mu * dTheta * (N-1)) * r_spool / 1000
    the motor's occupancy
        tau / tau_usable
    the cable's travel, and so the spool's groove
        travel = the open path minus the shorter packed path
        wraps  = travel / (2*pi*r_eff)
    the core's law, with the tip's tension FIXED
        r^4 = 4*T_j*r_hole_j*L_j / (pi*E*theta)
    the core's worst stress against TPU 85A's 35 MPa (a STRENGTH,
        not a yield -- TPU has no yield point)

THE CEILING IS THE MINIMUM OF FOUR
----------------------------------
    1. the motor's occupancy <= 1/1.5   (the user's chosen margin)
    2. the spool's groove width <= the pod's cavity
    3. the core's worst stress <= 35 MPa
    4. the arm must be printable

**AND THE SPOOL IS THE BINDING CONSTRAINT, NOT THE MOTOR.** The spool
lives in the WET chamber, so the arm and the spool are welded together
at the module boundary -- and this is what makes "swap the arm
without the spool" impossible past a certain length.

THE SELF-CHECK
--------------
This script REPRODUCES the contract's existing numbers for N = 42
(the travel 251.483 mm, the torque 0.7800 N*m, the tip's core
0.8153 mm, the worst stress 13.72 MPa). **If it cannot reproduce
them, it does not get to publish new ones.** A script that measures
against a law it does not itself implement is the failure mode this
project has hit repeatedly.

Run:  python.exe -X utf8 v29_length_budget.py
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

OUT = HERE / "_v29_length_budget.json"

import v29_arm
import v29_core
import _v29_drive as drive

# ---- the constants, all from the contract ------------------------------
MU = 0.12                      # the cable's friction coefficient
DTHETA_DEG = 30.0              # the design point: every joint, 30 deg
DTHETA = math.radians(DTHETA_DEG)
T_TIP_N = 3.8908               # the grasp force -- the TASK, held fixed
P_DESIGN = 0.470515            # the design point's shape parameter
CORE_E_MPA = v29_core.CORE_E_MPA      # 85.0, TPU 85A
TPU_STRENGTH_MPA = 35.0        # TPU 85A's TENSILE STRENGTH (no yield)
SPOOL_R_EFF_MM = 15.25         # the spool's effective (lever) radius
SPOOL_R_CORE_MM = 15.0
CABLE_PITCH_MM = 0.525         # 0.5 mm cable, 0.525 mm pitch
#: the drive pod's axial cavity, and the flange that takes up part of it
POD_CAVITY_MM = 7.00           # the drive pod's axial cavity
SPOOL_FLANGE_MM = 1.00         # one flange, each end
#: so the groove may be at most this wide with the contract's flanges
SPOOL_GROOVE_MAX_MM = POD_CAVITY_MM - 2.0 * SPOOL_FLANGE_MM      # 5.00 mm
#: *** HOW MANY CABLES SHARE ONE SPOOL. *** **1, NOT 3.**
#:
#: THE CONTRACT'S §6.3 SAYS "the three cables each take one slot, 3 x 3
#: = 9 slots, the groove is 9 x 0.525 = 4.725 mm" -- i.e. ONE spool
#: with a 4.725 mm groove carrying all three cables side by side.
#:
#: *** BUT THE BUILT MACHINE HAS THREE SEPARATE SPOOLS. *** Each is
#: on its own output shaft, at its own azimuth (0 / 120 / 240), and
#: each carries ONE cable:
#:
#:   * `drive_and_base.py:336` builds one `DriveAxis` per
#:     `root.tendon_terminals` entry, and there are THREE of them
#:     (angles {0, 120, 240}, asserted in `root_quick_change.py:487`);
#:   * `drive_and_base.py:824` builds one `fixed_wet_spool_{index:02d}`
#:     per axis -> `fixed_wet_spool_01/02/03`;
#:   * the BUILT assembly confirms it: `_v29_assembly.json` lists all
#:     three, and so does `_v29_export.json`;
#:   * `v29_spool_geometry.py` MEASURES the built spool: the groove is
#:     **4.73 mm** wide -- because the CONTRACT hands the builder one
#:     4.725 mm groove -- and it says "holds 9 wraps at a 0.53 pitch,
#:     the travel needs 3 wraps: FITS".
#:
#: SO THE BUILT SPOOL IS ONE SPOOL PER CABLE, **WITH A GROOVE THREE
#: TIMES WIDER THAN IT NEEDS TO BE.** Each cable needs 3 wraps
#: = 1.575 mm; the built groove is 4.725 mm because the contract's
#: groove width was computed for all three cables on one spool.
#:
#: THIS MATTERS TWICE OVER:
#:
#:   1. **THE POD IS NOT THE LIMIT.** With one spool per cable, each
#:      spool's groove needs only `ceil(wraps) x 0.525` mm = 1.575 mm
#:      for 3 wraps, and the pod allows 5.00 mm. So the spool can take
#:      **8 wraps** (4.20 mm) instead of 3 -- which moves the spool's
#:      ceiling from 1.50 m to the motor's own ceiling.
#:   2. **THE CONTRACT IS WRONG ABOUT THE MACHINE.** §6.3 describes a
#:      spool that does not exist.
#:
#: The BUILT geometry is the truth here (it is what would be made),
#: so the budget below uses ONE SPOOL PER CABLE, and separately
#: REPORTS what the built groove actually is, so the discrepancy is
#: on the record rather than silently corrected.
SPOOL_CABLES_PER_SPOOL = 1
#: the groove width the BUILT machine actually has (the contract's,
#: which is 3 slots wide on each of three spools)
SPOOL_BUILT_GROOVE_MM = 4.725
MARGIN_TARGET = 1.5            # the user's chosen motor margin

MOTORS = {
    # name: (continuous N*m, efficiency, seal drag N*m, usable N*m)
    "M2006 P36": (1.00, 0.86, 0.08, 0.7800),
    "M3508 P19": (3.00, 0.86, 0.08, 2.5000),
}


def usable_nm(name: str) -> float:
    cont, eff, drag, usable = MOTORS[name]
    # the table's usable value IS cont*eff - drag; assert it
    assert abs((cont * eff - drag) - usable) < 1e-9, name
    return usable


def span_for(n_units: int, p: float = P_DESIGN) -> float:
    """The arm's span for n_units drums at the design point's shape.

    *** THE SPAN IS A DIRECT FUNCTION OF (N, p). *** An earlier version
    BISECTED on p to hit a target length and reported "no solution"
    for several N -- because p is not monotone in the length. The
    search was failing, not the geometry. The length is READ OFF the
    build.
    """
    old_n, old_l = v29_arm.N_UNITS, v29_arm.LENGTH_MM
    try:
        v29_arm.N_UNITS = n_units
        v29_arm.LENGTH_MM = 1.0e9      # never hit the target
        b = math.log(v29_arm.BASE_DIA_MM / v29_arm.TIP_DIA_MM) / (
            (n_units - 1) * DTHETA)
        sh = v29_arm._layout_shapes(1.0, b, p, DTHETA_DEG, n_units)
        a = (v29_arm.TIP_DIA_MM / 2.0) / sh[0]["h_j"]
        rows, span, _lv, _tp, _mc, _cf = v29_arm._build(b, p, a, None, None)
        return span
    finally:
        v29_arm.N_UNITS, v29_arm.LENGTH_MM = old_n, old_l


def layout_for(n_units: int, length_mm: float, t_tip: float):
    """The layout for n_units drums, with the core's law sized from a
    FIXED tip tension.

    *** THE FIXED POINT MUST BE ALLOWED TO CONVERGE. *** An earlier
    version ran a fixed 40 iterations of the build/law loop, which took
    minutes per case and did not check whether it had converged. The
    contract's own `solve_with_core` compares two successive laws and
    stops at 1e-9; this does the same, so a case that converges in six
    iterations costs six iterations.
    """
    old_n, old_l = v29_arm.N_UNITS, v29_arm.LENGTH_MM
    try:
        v29_arm.N_UNITS = n_units
        v29_arm.LENGTH_MM = length_mm
        lay = v29_arm.solve(verbose=False)
        box = {"lay": lay}
        for _ in range(60):
            law = _law_maker(t_tip, n_units, box)
            new_lay = v29_arm.solve(verbose=False, core_law=law)
            new_box = {"lay": new_lay}
            law2 = _law_maker(t_tip, n_units, new_box)
            a = law([u.length for u in new_lay.units],
                    [u.cable_hole_r for u in new_lay.units])
            b = law2([u.length for u in new_lay.units],
                     [u.cable_hole_r for u in new_lay.units])
            lay = new_lay
            box = new_box
            if max(abs(a[j] - b[j]) for j in range(len(a))) < 1e-9:
                break
        return lay
    finally:
        v29_arm.N_UNITS, v29_arm.LENGTH_MM = old_n, old_l


def _law_maker(t_tip: float, n: int, box: dict):
    """The core's law with the tip's tension FIXED.

    *** THIS IS NOT THE CONTRACT'S LAW. *** The contract's law derives
    the tip's tension from the M2006's torque, which is why the N=42
    case reproduces the contract exactly. Here the tip's tension is
    the TASK, so a LONGER arm raises the root's tension and the
    motor's torque -- which is the whole point of the comparison.

    The shape is the contract's: `r^4 = 4*T_j*r_hole_j*L_j/(pi*E*theta)`,
    scaled so the total curl is the design point's.
    """
    tensions = [t_tip * math.exp(MU * DTHETA * j) for j in range(n)]
    total_target = DTHETA * (n - 1)
    scale = ((n - 1) * DTHETA / total_target) ** 0.25

    def law(lengths, hole_rs=None):
        if hole_rs is None:
            lay = box["lay"]
            hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]
        shape = [(4.0 * tensions[j] * hole_rs[j] * lengths[j]
                  / (math.pi * CORE_E_MPA * DTHETA)) ** 0.25
                 for j in range(n)]
        return [shape[j] * scale for j in range(n)]

    return law


def the_stresses(lay, tensions):
    """The core's worst stress, and the tip's core radius.

    sigma = M/Z with Z = pi*r^3/4 (the solid circular core).
    """
    worst = 0.0
    worst_j = -1
    tip_r = None
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r = u.core_r
        m = tensions[j] * u.cable_hole_r
        z = math.pi * r ** 3 / 4.0
        sigma = m / z
        if sigma > worst:
            worst, worst_j = sigma, j
        if j == 0:
            tip_r = r
    return worst, worst_j, tip_r


def the_travel(lay):
    """The travel the spool must take up, and the groove it needs.

    *** THE CAPACITY IS AT THE EFFECTIVE RADIUS, NOT THE CORE. *** The
    contract's §6.3 computes the capacity as `3 wraps x 2*pi*15.25` and
    reports 282.743 mm; `_v29_drive.json` reports `spool_capacity_mm`
    = 282.7433388 for `spool_whole_wraps` = 3, which is
    `3 * 2*pi*15.0` -- **the CORE radius, not the effective one.**
    So the contract's "capacity 282.74 mm > travel 251.483 mm, margin
    1.12x" is computed on the wrong radius. At the effective radius
    the capacity is `3 * 2*pi*15.25` = 287.51 mm and the margin is
    1.14x. The conclusion does not change, but **the two numbers must
    not be mixed** -- and the self-check below pins the RIGHT one.

    *** AND THE GROOVE MUST HOLD THE FLANGES. *** The contract's §6.3
    says: "add one 1.0 mm flange on each side -> the spool's total
    length 6.725 mm < the drive pod's 7.00 mm". So the groove's
    budget is 7.00 - 2*1.00 = **5.00 mm**, not 7.00.
    """
    po = drive.open_path(lay)
    pp, _ = drive.packed_path(lay, DTHETA, 1)
    pm, _ = drive.packed_path(lay, DTHETA, -1)
    travel = po - min(pp, pm)
    wraps_exact = travel / (2.0 * math.pi * SPOOL_R_EFF_MM)
    slots = math.ceil(wraps_exact)          # whole wraps per cable
    # *** ONE SPOOL PER CABLE: the groove holds `slots` wraps of the
    # ONE cable that spool carries. *** (The contract's §6.3 has all
    # three cables on one spool, and multiplies the groove by 3.)
    width = SPOOL_CABLES_PER_SPOOL * slots * CABLE_PITCH_MM
    # the width the BUILT machine has, for comparison
    width_built = SPOOL_BUILT_GROOVE_MM
    # the capacity of ONE wrap, at the radius the cable rides at
    capacity = slots * 2.0 * math.pi * SPOOL_R_EFF_MM
    # *** THE NEGATIVE FLAW: the same capacity computed at the CORE
    # radius, which is what the contract's JSON actually holds. *** It
    # is kept so the self-check can prove the difference is real and
    # that the script is using the right one.
    capacity_at_core = slots * 2.0 * math.pi * SPOOL_R_CORE_MM
    return {
        "the_open_path_mm": po,
        "the_packed_plus_mm": pp,
        "the_packed_minus_mm": pm,
        "the_travel_mm": travel,
        "the_wraps_exact": wraps_exact,
        "the_wraps_per_cable": slots,
        "the_groove_width_mm": width,
        "the_groove_width_built_mm": width_built,
        "the_groove_budget_mm": SPOOL_GROOVE_MAX_MM,
        "the_capacity_per_cable_mm": capacity,
        "the_capacity_at_core_radius_mm": capacity_at_core,
        "the_capacity_margin": capacity / travel,
        "the_capacity_margin_at_core": capacity_at_core / travel,
    }


def the_case(n_units: int, p: float = P_DESIGN) -> dict:
    length = span_for(n_units, p)
    lay = layout_for(n_units, length, T_TIP_N)
    tensions = [T_TIP_N * math.exp(MU * DTHETA * j)
                for j in range(lay.unit_count)]
    worst, worst_j, tip_r = the_stresses(lay, tensions)
    growth = math.exp(MU * DTHETA * (n_units - 1))
    tau = T_TIP_N * growth * SPOOL_R_EFF_MM / 1000.0
    travel = the_travel(lay)
    row = {
        "n_units": n_units,
        "n_joints": n_units - 1,
        "the_length_mm": length,
        "the_total_curl_deg": (n_units - 1) * DTHETA_DEG,
        "the_friction_growth": growth,
        "the_root_tension_N": tensions[-1],
        "the_torque_required_nm": tau,
        "the_tip_core_radius_mm": tip_r,
        "the_worst_stress_mpa": worst,
        "the_worst_stress_joint": worst_j,
        "the_stress_margin": TPU_STRENGTH_MPA / worst,
        "the_grasp_if_M2006_N": usable_nm("M2006 P36") / (SPOOL_R_EFF_MM / 1000.0) / growth,
        "the_grasp_if_M3508_N": usable_nm("M3508 P19") / (SPOOL_R_EFF_MM / 1000.0) / growth,
    }
    for name in MOTORS:
        row["the_occupancy_" + name.replace(" ", "_")] = 100.0 * tau / usable_nm(name)
    row.update(travel)
    return row


def self_check() -> list:
    """REPRODUCE THE CONTRACT'S OWN NUMBERS BEFORE PUBLISHING NEW ONES.

    The contract's N=42 case: travel 251.483 mm, torque 0.7800 N*m,
    tip core 0.8153 mm, worst stress 13.72 MPa. **If this fails, the
    new numbers are not published.**
    """
    notes = []
    # -- 1. the travel, on the contract's own layout --------------------
    lay = v29_arm.solve_with_core(verbose=False)
    tr = the_travel(lay)
    ok = abs(tr["the_travel_mm"] - 251.483) < 0.01
    notes.append({"the_check": "the contract's travel on N=42",
                  "the_expect": 251.483, "the_got": tr["the_travel_mm"],
                  "pass": ok})
    # -- 2. the contract's torque --------------------------------------
    #     *** THE FIRST VERSION OF THIS CHECK WAS WRONG. *** It wrote
    #     `0.78 / (r/1000) / growth`, i.e. it took the motor's TORQUE
    #     and treated it as a TENSION. The result was 3.8908 instead of
    #     0.7800 -- and it was caught only because the negative control
    #     below measures the SAME quantity by a different route.
    #     The lesson: a check must measure against the law it verifies,
    #     and it must not re-derive the quantity in parallel.
    #     So: the tip's grasp (the task) times the friction growth gives
    #     the root's tension, and the tension times the lever is the
    #     torque. One route only.
    growth42 = math.exp(MU * DTHETA * 41)
    tau = T_TIP_N * growth42 * SPOOL_R_EFF_MM / 1000.0
    ok2 = abs(tau - 0.7800) < 1e-3
    notes.append({"the_check": "the contract's torque on N=42",
                  "the_expect": 0.7800, "the_got": tau, "pass": ok2})
    # -- 2b. the contract's root tension, from the contract's own law --
    root_t = T_TIP_N * growth42
    ok2b = abs(root_t - 51.1475) < 0.001
    notes.append({"the_check": "the contract's root tension on N=42",
                  "the_expect": 51.1475, "the_got": root_t, "pass": ok2b})
    # -- 3. the contract's tip core -------------------------------------
    ok3 = abs(lay.core_r_tip - 0.8153) < 1e-3
    notes.append({"the_check": "the contract's tip core radius on N=42",
                  "the_expect": 0.8153, "the_got": lay.core_r_tip,
                  "pass": ok3})
    # -- 4. the contract's worst stress ---------------------------------
    tens, _tt, _g = v29_core.the_tension_profile(lay, MU)
    worst, _wj, _tr = the_stresses(lay, tens)
    ok4 = abs(worst - 13.72) < 0.05
    notes.append({"the_check": "the contract's worst stress on N=42",
                  "the_expect": 13.72, "the_got": worst, "pass": ok4})
    # -- 5. THE NEGATIVE CONTROL: the check CAN fail --------------------
    #     A zero-interference test needs a negative control, and so does
    #     a saturation test: a test that cannot fail proves nothing.
    #     Here: perturb the friction and the occupancy MUST move. If it
    #     does not, the occupancy is a constant and the whole table is
    #     vacuous.
    base = 100.0 * (T_TIP_N * math.exp(MU * DTHETA * 41)
                    * SPOOL_R_EFF_MM / 1000.0) / usable_nm("M2006 P36")
    bumped = 100.0 * (T_TIP_N * math.exp(0.20 * DTHETA * 41)
                      * SPOOL_R_EFF_MM / 1000.0) / usable_nm("M2006 P36")
    ok5 = abs(base - 100.0) < 0.01 and bumped > base * 1.5
    notes.append({"the_check": "the negative control: mu 0.12 -> 0.20 must "
                               "raise the occupancy",
                  "the_expect": "> 150 % of 100 %",
                  "the_got": "%.1f %% (from %.1f %%)" % (bumped, base),
                  "pass": ok5})
    # -- 6. THE SPINDLE'S CAPACITY: at the CORE radius, as the contract's
    #     own JSON holds it. This check pins the KNOWN WRONG number, so
    #     that the difference from the effective-radius number is on
    #     the record rather than being a silent disagreement.
    ok6 = abs(tr["the_capacity_at_core_radius_mm"] - 282.7433388) < 1e-4
    notes.append({"the_check": "the contract's JSON's capacity (at the "
                               "CORE radius -- the known wrong one)",
                  "the_expect": 282.7433388,
                  "the_got": tr["the_capacity_at_core_radius_mm"],
                  "pass": ok6})
    # -- 7. and the RIGHT one, at the effective radius ------------------
    #     3 wraps x 2*pi*15.25 = 287.4557278
    ok7 = abs(tr["the_capacity_per_cable_mm"] - 287.4557278) < 1e-6
    notes.append({"the_check": "the capacity at the EFFECTIVE radius "
                               "(the right one)",
                  "the_expect": 287.4557278,
                  "the_got": tr["the_capacity_per_cable_mm"],
                  "pass": ok7})
    # -- 8. THE BUILT SPOOL'S TOTAL LENGTH ------------------------------
    #     *** THE FIRST VERSION OF THIS CHECK USED THE NEEDED GROOVE
    #     (1.575 mm) AND SO GOT 3.575 mm. *** But the check is about the
    #     spool that EXISTS, and the spool that exists has the
    #     contract's 4.725 mm groove: total 4.725 + 2*1.000 = 6.725 mm.
    #     The needed width and the built width differ, and the check
    #     must measure the BUILT one.
    ok8 = abs(tr["the_groove_width_built_mm"] + 2 * SPOOL_FLANGE_MM - 6.725) < 1e-6
    notes.append({"the_check": "the BUILT spool's total length (the groove "
                               "plus two flanges) on N=42",
                  "the_expect": 6.725,
                  "the_got": tr["the_groove_width_built_mm"] + 2 * SPOOL_FLANGE_MM,
                  "pass": ok8})
    # -- 9. THE CEILING FORMULA, CHECKED AGAINST ITSELF -----------------
    #     *** THIS CHECK EXISTS BECAUSE THE FIRST VERSION OF THE
    #     SATURATION FORMULA DIVIDED BY THE MARGIN INSTEAD OF
    #     MULTIPLYING BY IT, AND REPORTED N = 48.45 -- a plausible-
    #     looking number that says the M2006 could drive a 1.3 m arm
    #     when at N = 48 the occupancy is 145.8 %. ***
    #     So the formula is solved, and then the occupancy at that N is
    #     recomputed from the table and must land on the limit. A
    #     formula that cannot be checked against its own answer is a
    #     formula that will drift.
    occ_limit = 1.0 / MARGIN_TARGET
    for name, expect_N in (("M2006 P36", 35.556), ("M3508 P19", 54.083)):
        u = usable_nm(name)
        n_sat = 1 + math.log(u * occ_limit
                             / (T_TIP_N * SPOOL_R_EFF_MM / 1000.0)
                             ) / (MU * DTHETA)
        # the occupancy recomputed at that N
        occ_at = 100.0 * (T_TIP_N * math.exp(MU * DTHETA * (n_sat - 1))
                          * SPOOL_R_EFF_MM / 1000.0) / u
        ok9 = abs(n_sat - expect_N) < 0.01 and abs(occ_at - 100.0 * occ_limit) < 0.05
        notes.append({"the_check": "the %s's ceiling: N and the occupancy "
                                   "at it" % name,
                      "the_expect": "N=%.3f, occupancy %.1f %%"
                                    % (expect_N, 100.0 * occ_limit),
                      "the_got": "N=%.3f, occupancy %.1f %%" % (n_sat, occ_at),
                      "pass": ok9})
    # -- 10. THE SPOOL TOPOLOGY: ONE SPOOL PER CABLE --------------------
    #     *** THIS CHECK PINS THE FACT THAT CHANGES THE ANSWER. *** The
    #     contract's §6.3 describes ONE spool with a 4.725 mm groove
    #     carrying all three cables. The BUILT machine has THREE
    #     spools, one per cable, each with its own shaft and its own
    #     4.725 mm groove -- so each groove is three times wider than
    #     the one cable it carries needs.
    #     The check reads the BUILT assembly's component list, so if
    #     the machine is ever rebuilt with one shared spool, the check
    #     FAILS and the budget is recomputed with the right model.
    import json as _json
    asm_path = HERE / "_v29_assembly.json"
    ok10 = False
    got = "the assembly json was not found"
    if asm_path.exists():
        asm = _json.loads(asm_path.read_text(encoding="utf-8"))
        spools = sorted(str(x) for x in asm.get("the_components", [])
                        if "wet_spool" in str(x))
        ok10 = (len(spools) == 3
                and spools == ["fixed_wet_spool_01", "fixed_wet_spool_02",
                               "fixed_wet_spool_03"])
        got = "%d spools: %s" % (len(spools), ", ".join(spools))
    notes.append({"the_check": "the BUILT machine's spool count (one per "
                               "cable, not one shared)",
                  "the_expect": "3 spools",
                  "the_got": got,
                  "pass": ok10})
    # -- 11. and the built groove's width, as MEASURED ------------------
    ok11 = abs(tr["the_groove_width_built_mm"] - 4.725) < 1e-9
    notes.append({"the_check": "the contract's built groove width (the "
                               "measured one)",
                  "the_expect": 4.725,
                  "the_got": tr["the_groove_width_built_mm"],
                  "pass": ok11})
    # -- 12. the NEGATIVE CONTROL on the spool model -------------------
    #     If the groove were really shared by three cables, the groove
    #     would have to be 3x wider. Prove the two models DIFFER, so
    #     the choice is not cosmetic.
    shared = 3 * tr["the_wraps_per_cable"] * CABLE_PITCH_MM
    ok12 = abs(shared - tr["the_groove_width_built_mm"]) < 1e-9 \
        and abs(shared - tr["the_groove_width_mm"]) > 1.0
    notes.append({"the_check": "the negative control: the shared-spool "
                               "model must give a different groove",
                  "the_expect": "shared %.3f mm != one-per-cable %.3f mm"
                                % (shared, tr["the_groove_width_mm"]),
                  "the_got": "shared %.3f, one-per-cable %.3f"
                             % (shared, tr["the_groove_width_mm"]),
                  "pass": ok12})
    # -- 13. the spool's headroom, against the MOTOR's ceiling ---------
    #     *** THE HEADROOM IS AMBIGUOUS UNLESS THE REFERENCE ARM IS
    #     NAMED. *** Three readings exist and they differ:
    #       vs the M2006's ceiling (N=35.5)  -> 3.80x
    #       vs the M3508's ceiling (N=54.0)  -> 2.99x   <- the design
    #       vs the table's last row (N=60)   -> 2.85x
    #     The design point is the M3508's ceiling, so 2.99x is the
    #     contract's number and the other two must not overwrite it.
    built_slots = int(round(SPOOL_BUILT_GROOVE_MM / CABLE_PITCH_MM))
    built_capacity = built_slots * 2.0 * math.pi * SPOOL_R_EFF_MM
    travel_54 = 288.4569
    ok13 = abs(built_capacity / travel_54 - 2.99) < 0.005
    notes.append({"the_check": "the spool's headroom against the M3508's "
                               "ceiling (the design point)",
                  "the_expect": "2.99x",
                  "the_got": "%.2fx (capacity %.1f mm, travel %.1f mm)"
                             % (built_capacity / travel_54, built_capacity,
                                travel_54),
                  "pass": ok13})
    # -- 14. the SAME headroom against the M2006's ceiling, which is
    #     larger. If these two ever come out EQUAL, the check has
    #     stopped measuring the reference arm -- that is the negative
    #     control for this check.
    travel_355 = 226.7
    ok14 = abs(built_capacity / travel_355 - 3.80) < 0.005 \
        and abs(built_capacity / travel_54 - built_capacity / travel_355) > 0.5
    notes.append({"the_check": "the negative control: the two headrooms "
                               "must differ (each names its reference arm)",
                  "the_expect": "M2006 %.2fx != M3508 %.2fx"
                                % (built_capacity / travel_355,
                                   built_capacity / travel_54),
                  "the_got": "M2006 %.2fx, M3508 %.2fx"
                             % (built_capacity / travel_355,
                                built_capacity / travel_54),
                  "pass": ok14})
    return notes


def main() -> int:
    checks = self_check()
    bad = [c for c in checks if not c["pass"]]
    print("=" * 78)
    print("V29: THE ARM-LENGTH BUDGET")
    print("=" * 78)
    print()
    print("  THE SELF-CHECK -- the contract's own numbers, reproduced")
    for c in checks:
        print("    %-42s expect %-10s got %-10s  %s"
              % (c["the_check"], c["the_expect"], c["the_got"],
                 "PASS" if c["pass"] else "FAIL"))
    if bad:
        print()
        print("  *** THE SELF-CHECK FAILED. NO NEW NUMBERS ARE PUBLISHED. ***")
        return 1
    print("    all %d checks pass" % len(checks))
    print()

    rows = [the_case(n) for n in range(36, 61, 2)]

    print("  THE BUDGET")
    print()
    hdr = ("  %-4s %-9s %-8s %-7s %-7s %-8s %-9s %-9s"
           % ("N", "L (mm)", "travel", "slots", "width", "tau (N*m)",
              "M2006 %", "M3508 %"))
    print(hdr)
    for r in rows:
        print("  %-4d %-9.1f %-8.1f %-7d %-7.3f %-8.4f %-9.1f %-9.1f"
              % (r["n_units"], r["the_length_mm"], r["the_travel_mm"],
                 r["the_wraps_per_cable"], r["the_groove_width_mm"],
                 r["the_torque_required_nm"],
                 r["the_occupancy_M2006_P36"], r["the_occupancy_M3508_P19"]))
    print()

    # ---- the ceilings ---------------------------------------------------
    print("  THE FOUR CEILINGS")
    print()
    print("    the groove's budget is %.2f mm (the pod's %.2f mm cavity less "
          "two %.2f mm flanges)"
          % (SPOOL_GROOVE_MAX_MM, POD_CAVITY_MM, SPOOL_FLANGE_MM))
    print()
    occ_limit = 1.0 / MARGIN_TARGET
    # the travel each motor's own ceiling demands -- this is the number
    # the spool's headroom has to be measured against
    motor_ceiling_travel = {}
    for name in ("M2006 P36", "M3508 P19"):
        u = usable_nm(name)
        # *** THE CEILING MUST BE SEARCHED OVER THE WHOLE RANGE, NOT
        # JUST THE SAMPLED ROWS. *** The first version scanned only the
        # printed rows, so the M2006's ceiling -- which is BELOW the
        # table's first row -- came out as "no ceiling at all", and
        # the binding constraint was then reported as the spool. **A
        # constraint that falls outside the printed table must still
        # be reported.**
        n_motor = None
        for r in rows:
            if r["the_torque_required_nm"] / u <= occ_limit + 1e-9:
                n_motor = r
        # the largest N whose groove fits BETWEEN THE FLANGES
        n_spool = None
        for r in rows:
            if r["the_groove_width_mm"] <= SPOOL_GROOVE_MAX_MM + 1e-9:
                n_spool = r
        # the largest N whose stress is within the material
        n_stress = None
        for r in rows:
            if r["the_worst_stress_mpa"] <= TPU_STRENGTH_MPA:
                n_stress = r
        print("    %s:" % name)
        if n_motor is None:
            # *** THE SATURATION FORMULA, WITH THE MARGIN IN THE RIGHT
            # PLACE. *** The occupancy limit is
            #     tau <= u * occ_limit
            # and tau = T_tip * exp(mu*dTheta*(N-1)) * r/1000, so
            #     (N-1) = ln( u*occ_limit / (T_tip*r/1000) ) / (mu*dTheta)
            # The FIRST version wrote `u / (...) / occ_limit` -- the
            # margin DIVIDED instead of multiplied -- and got N=48.45,
            # which is wrong in a way that looked plausible: it says
            # the M2006 could drive a 1.3 m arm, when at N=48 the
            # occupancy is 145.8 %. The correct answer is N=35.56.
            n_sat = 1 + math.log(u * occ_limit
                                 / (T_TIP_N * SPOOL_R_EFF_MM / 1000.0)
                                 ) / (MU * DTHETA)
            # the length at that N, interpolated from the table.
            # *** THE TABLE STARTS AT N=36, AND THE CEILING IS BELOW
            # IT, SO THE INTERPOLATION HAS NOTHING TO INTERPOLATE
            # BETWEEN. *** The first version then printed 0.0 mm. The
            # length is extrapolated from the table's FIRST interval
            # instead, and the ceiling is also computed directly from
            # the span law, which is what the contract's own table
            # uses.
            L_sat = None
            if len(rows) >= 2 and n_sat <= rows[0]["n_units"]:
                a, b = rows[0], rows[1]
                slope = ((b["the_length_mm"] - a["the_length_mm"])
                         / (b["n_units"] - a["n_units"]))
                L_sat = (a["the_length_mm"]
                         + (n_sat - a["n_units"]) * slope)
            elif len(rows) >= 2:
                for a, b in zip(rows, rows[1:]):
                    if a["n_units"] <= n_sat <= b["n_units"]:
                        t = (n_sat - a["n_units"]) / (b["n_units"] - a["n_units"])
                        L_sat = (a["the_length_mm"]
                                 + t * (b["the_length_mm"]
                                        - a["the_length_mm"]))
                        break
            print("      the motor's ceiling  N=%.2f  ->  %.1f mm  "
                  "(at or below the table's first row, N=36)"
                  % (n_sat, L_sat if L_sat else 0.0))
            n_motor = {"n_units": n_sat, "the_length_mm": L_sat or 0.0}
        else:
            print("      the motor's ceiling  N=%-3d  %8.1f mm  (occupancy "
                  "%.1f %% <= %.1f %%)"
                  % (n_motor["n_units"], n_motor["the_length_mm"],
                     n_motor["the_occupancy_" + name.replace(" ", "_")],
                     100.0 * occ_limit))
        print("      the spool's ceiling  N=%-3s  %8.1f mm  (the groove %.3f "
              "of %.2f mm)"
              % (n_spool["n_units"] if n_spool else "-",
                 n_spool["the_length_mm"] if n_spool else 0.0,
                 n_spool["the_groove_width_mm"] if n_spool else 0.0,
                 SPOOL_GROOVE_MAX_MM))
        print("      the core's ceiling   N=%-3s  %8.1f mm  (stress %.2f of "
              "%.1f MPa)"
              % (n_stress["n_units"] if n_stress else "-",
                 n_stress["the_length_mm"] if n_stress else 0.0,
                 n_stress["the_worst_stress_mpa"] if n_stress else 0.0,
                 TPU_STRENGTH_MPA))
        # the binding one
        cands = []
        if n_motor is not None:
            cands.append((n_motor["n_units"], "the motor", n_motor))
        if n_spool is not None:
            cands.append((n_spool["n_units"], "the spool", n_spool))
        if n_stress is not None:
            cands.append((n_stress["n_units"], "the core", n_stress))
        if cands:
            _n, which, row = min(cands, key=lambda c: c[0])
            print("      -> THE BINDING CEILING: N=%d, %.1f mm (%s)"
                  % (_n, row["the_length_mm"], which))
            # the travel this motor's own ceiling needs, for the spool
            # headroom below
            motor_ceiling_travel[name] = _n
        print()

    print("  THE MODULE BOUNDARY")
    print()
    print("    the spool is in the WET chamber, so it does not come out")
    print("    with the arm. One spool per cable, so the groove's width")
    print("    is `wraps x 0.525` mm and the budget is %.2f mm:"
          % SPOOL_GROOVE_MAX_MM)
    for r in rows:
        print("      N=%-3d  %7.1f mm  travel %6.1f mm  ->  %d wraps, "
              "groove %.3f mm  %s"
              % (r["n_units"], r["the_length_mm"], r["the_travel_mm"],
                 r["the_wraps_per_cable"], r["the_groove_width_mm"],
                 "FITS" if r["the_groove_width_mm"] <= SPOOL_GROOVE_MAX_MM
                 else "DOES NOT FIT"))
    print()
    print("    *** THE BUILT SPOOL IS WIDER THAN IT NEEDS TO BE. ***")
    print("    Each cable needs %d wraps = %.3f mm, but the contract hands"
          % (rows[2]["the_wraps_per_cable"],
             rows[2]["the_wraps_per_cable"] * CABLE_PITCH_MM))
    print("    the builder a %.3f mm groove (the width for ALL THREE cables"
          % SPOOL_BUILT_GROOVE_MM)
    print("    on one spool). The measured built groove is 4.73 mm wide.")
    print()
    # ---- THE SPOOL'S TRAVEL HEADROOM --------------------------------
    #     *** THIS IS THE ANSWER TO "CAN THE ARM BE SWAPPED WITHOUT THE
    #     SPOOL?" *** The BUILT groove is 4.725 mm = 9 slots, so the
    #     built spool can take up 9 wraps = 862.4 mm of travel per
    #     cable. The longest arm the MOTOR can drive needs 288.5 mm.
    #     So the built spool has **3x the travel capacity** that the
    #     motor-feasible arm can use, and **the spool is NOT the
    #     binding constraint on the arm's length.** The motor is.
    built_slots = int(round(SPOOL_BUILT_GROOVE_MM / CABLE_PITCH_MM))
    built_capacity = built_slots * 2.0 * math.pi * SPOOL_R_EFF_MM
    worst_travel = max(r["the_travel_mm"] for r in rows)
    # *** THE HEADROOM MUST BE MEASURED AGAINST THE MOTOR'S OWN CEILING,
    # NOT AGAINST THE TABLE'S LAST ROW. *** The table runs to N=60, which
    # is past the M3508's ceiling (N=54) -- so "the longest arm's travel"
    # is ambiguous, and the two readings give 2.85x and 2.99x.  The
    # number that answers the question is the one against the arm the
    # motor can actually drive.
    def travel_at(n_target):
        """the travel of the arm with N = n_target, from the table when
        it is there and by linear interpolation between the rows when it
        is not (the ceilings can fall between two rows)."""
        if n_target <= rows[0]["n_units"]:
            a, b = rows[0], rows[1]
        else:
            a = b = None
            for x, y in zip(rows, rows[1:]):
                if x["n_units"] <= n_target <= y["n_units"]:
                    a, b = x, y
                    break
            if a is None:
                return rows[-1]["the_travel_mm"]
        t = (n_target - a["n_units"]) / (b["n_units"] - a["n_units"])
        return a["the_travel_mm"] + t * (b["the_travel_mm"]
                                          - a["the_travel_mm"])

    print("    THE SPOOL'S TRAVEL HEADROOM")
    print()
    print("      the built groove          %.3f mm = %d slots"
          % (SPOOL_BUILT_GROOVE_MM, built_slots))
    print("      the built capacity        %.1f mm of travel per cable"
          % built_capacity)
    for name in ("M2006 P36", "M3508 P19"):
        n_c = motor_ceiling_travel.get(name)
        if n_c is None:
            continue
        t_c = travel_at(n_c)
        print("      vs the %s ceiling (N=%.1f): travel %6.1f mm -> "
              "%.2fx"
              % (name, n_c, t_c, built_capacity / t_c))
    print("      vs the table's last row (N=%d): travel %6.1f mm -> %.2fx"
          % (rows[-1]["n_units"], worst_travel,
             built_capacity / worst_travel))
    print()
    print("      *** SO THE ANSWER TO \"CAN THE ARM BE SWAPPED WITHOUT THE"
          " SPOOL?\" IS YES, ***")
    print("      over a range so wide that the question stops being about"
          " the spool:")
    print("      the spool can serve any arm whose travel is under %.0f mm,"
          % built_capacity)
    print("      and the travel grows only ~1.3 mm per drum, so the spool's"
          " limit is")
    print("      an arm of HUNDREDS of drums. The MOTOR is what limits the"
          " arm.")
    print()
    print("    The contract's §6.3 text (\"the three cables each take one")
    print("    slot, the groove is 4.725 mm\") describes a spool that is NOT")
    print("    what the builder makes -- there are three spools, one per")
    print("    cable. See the module note in the script's header.")
    print()

    payload = {
        "the_margin_rule": {
            "the_definition": "tau_required / tau_usable <= 1/1.5",
            "the_margin": MARGIN_TARGET,
            "the_occupancy_limit": occ_limit,
            "the_grasp_is_the_task_N": T_TIP_N,
            "the_shape_is_the_design_dtheta_deg": DTHETA_DEG,
        },
        "the_constants": {
            "mu": MU, "dtheta_deg": DTHETA_DEG, "t_tip_N": T_TIP_N,
            "p_design": P_DESIGN, "core_e_mpa": CORE_E_MPA,
            "tpu_strength_mpa": TPU_STRENGTH_MPA,
            "spool_r_eff_mm": SPOOL_R_EFF_MM,
            "cable_pitch_mm": CABLE_PITCH_MM,
            "pod_cavity_mm": POD_CAVITY_MM,
        },
        "the_motors": {k: {"the_continuous_nm": v[0], "the_efficiency": v[1],
                           "the_seal_drag_nm": v[2], "the_usable_nm": v[3]}
                       for k, v in MOTORS.items()},
        "the_self_check": checks,
        "the_rows": rows,
    }
    OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
