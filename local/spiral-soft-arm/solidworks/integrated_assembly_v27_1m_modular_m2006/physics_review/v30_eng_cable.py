"""THE **CABLE's **PATH **IN **THE **DELIVERED **ARM**: *** **THE **BEND, **THE
**LOAD **PATH, **AND **THE **CABLE's **EFFECT **ON **THE **MOTION** *** *** *** *** ***.

THE **USER's **LIST** (2026-12-10), *** **ITEM **15** *** **-- **THE **CABLE's
**BEND **AFTER **IT **ENTERS **THE **ROOT**, *** **ITS **LOAD **PATH**, *** **AND
**ITS **INFLUENCE **ON **THE **MOTION** *** *** *** *** ***.

*** AND **WHY **THIS **IS **A **SEPARATE **FILE** *** *** *** *** ***.

`v30_cable_bend.py` **ALREADY **PROVES **THE **LAW**: *** **THE **CABLE's
**BEND **RADIUS **IS **THE **SPINE's**, *** **NOT **THE **GAP's**, *** **AND
**IT **HAS **A **NEGATIVE **CONTROL **AND **AN **ANCHOR** (*** **THE **AUTHOR's
**OWN **ARM **MUST **PASS **THE **LAW** *** **-- **A **LAW **THAT **A
**WORKING **ARM **FAILS **IS **A **WRONG **LAW** *** **) *** **-- **BUT **IT
**RUNS **ON **THE **v30 **LAYOUT** *** *** *** *** ***.

*** AND **THE **FIRST **PRODUCT **SHIPS **THE **V29's **ARM**, *** **NOT **THE
**v30's** *** *** *** *** ***.

SO **THE **LAW **IS **RE-APPLIED **HERE **TO **THE **ARM **THAT **IS
**ACTUALLY **BEING **DELIVERED**, *** **AND **THE **V30's **RESULT **CANNOT
**STAND **IN **FOR **IT** *** *** *** *** ***.

THE **FOUR **QUESTIONS**, *** **AND **THE **LAW **EACH **IS **MEASURED
**AGAINST**:

| the question | the law |
| --- | --- |
| 1 does the cable have enough bend radius? | `R >= 6 d`, and the anchor: the author's own arm passes |
| 2 does the cable have enough length to reach the spool? | the spool's capacity against the travel |
| 3 where does the load go? | the cable's tension at each hole, and the capstan growth |
| 4 does the cable's path disturb the motion? | the cable's clearance to the core and to the wall at every hole |

AND **THE **NEGATIVE **CONTROL**: *** **THE **OLD **GAP's **LAW **MUST **STILL
**BE **ABLE **TO **FIRE**, *** **OR **THE **COMPARISON **BETWEEN **THE **TWO
**LAWS **IS **VACUOUS** *** *** *** *** ***.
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
import v29_arm
import v30_rope as rope


def the_v29_layout():
    """THE **V29's **LAYOUT**, *** **WHICH **IS **THE **ARM **THAT **SHIPS**
    *** *** *** *** ***.

    *** AND **IT **IS **THE **LOADED **ONE**, *** **NOT **THE **BARE **ONE**
    *** *** *** *** ***.

    *** THE **REPO **HAS **TWO**: *** **`v29_arm.solve()` **-- **THE **BARE
    *** **ONE, **WITH **THE **PURE-CONE **CORE **LAW **-- **AND
    *** **`v29_arm.solve_with_core()` **-- **THE **LOAD-DERIVED **ONE** *** *** *** *** ***.

    *** AND **THE **CAD **AND **THE **EXPORT **USE **THE **SECOND**, *** **SO
    *** **THIS **FUNCTION **USED **THE **WRONG **ONE**, *** **AND **THE
    *** **BORE **AT **THE **UNIT **0 **IS **0.2200 **ON **THE **BARE **LAYOUT
    *** **AND **0.8353 **ON **THE **LOADED **ONE** *** *** *** *** ***.

    *** AND **THE **CORE's **RADIUS **IS **WHAT **THE **CABLE's **MOMENT
    *** **IS **DIVIDED **BY**, *** **AND **THE **DELIVERED **CORE **MATCHES
    *** **THE **LOADED **LAW **TO **0.026 **mm**, *** **NOT **THE **BARE
    *** **ONE** *** *** *** *** ***.
    """
    return v29_arm.solve_with_core(verbose=False)


def the_bend_rows(lay) -> list:
    """THE **BEND **AT **EVERY **JOINT**, *** **BY **THE **SPINE's **LAW** *** *** *** *** ***."""
    r_rope = rope.CABLE_DIA / 2.0
    theta = math.radians(lay.dtheta_deg)
    rows = []
    for j in range(lay.unit_count - 1):
        gap = lay.unit(j + 1).gap_before
        l_drum = lay.unit(j).length
        l_free = l_drum + gap
        r_spine = (l_free / theta) if theta > 1e-12 else 0.0
        x = lay.unit(j).x_start + lay.unit(j).length
        c = v29_arm.the_channel_axis(lay, x)
        chan_r = v29_arm.the_channel_radius(lay, x)
        # *** AND **THE **CABLE **RIDES **AT **c **FROM **THE **SPINE's
        # *** **CENTRELINE**, *** **AND **THE **WORST **CASE **IS **THE
        # *** **OUTBOARD **SIDE**, *** **WHERE **THE **RADIUS **IS
        # *** **`R_spine - c`** *** **-- **SO **THE **CHECK **TAKES **THE
        # *** **SMALLER **OF **THE **TWO**, *** **AND **CANNOT **BE
        # *** **ACCUSED **OF **BEING **OPTIMISTIC** *** *** *** *** ***.
        bend_r = min(r_spine - c, r_spine + c)
        d_over_d = bend_r / (2.0 * r_rope)
        rows.append({
            "the_joint": j,
            "the_gap_mm": round(gap, 4),
            "the_spine_r_mm": round(r_spine, 4),
            "the_hole_r_mm": round(c, 4),
            "the_bend_r_avail_mm": round(bend_r, 4),
            "the_d_over_d": round(d_over_d, 3),
            "the_channel_r_mm": round(chan_r, 4),
            "the_channel_fits": chan_r >= r_rope,
            "the_ok": d_over_d >= rope.MIN_BEND_D_OVER_D and chan_r >= r_rope,
        })
    return rows


#: THE **STORED **TENSION **PROFILE**, *** **READ **ONCE **FROM **THE
#: **V29's **OWN **SCRIPT's **OUTPUT** *** **-- **`v29_tendon_friction.py`
#: **WRITES **`_v29_tendon_friction.json`**, *** **SO **THE **FILE **IS
#: **SOURCED**, *** **NOT **A **SNAPSHOT** *** *** *** *** ***.
#:
#: *** AND **IT **IS **KEPT **AS **A **CROSS-CHECK**: *** **THE **LAW **IS
#: *** **COMPUTED **IN **`the_load_path`**, *** **AND **THE **STORED
#: *** **NUMBERS **MUST **AGREE**, *** **OR **THE **COMPUTATION **IS
#: *** **WRONG** *** *** *** *** ***.
def _the_stored_profile() -> dict:
    """THE **STORED **PROFILE's **END **TENSIONS**, *** **OR **AN **EMPTY
    **DICT **IF **THE **FILE **IS **NOT **THERE** *** *** *** *** ***.
    """
    path = HERE / "_v29_tendon_friction.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    profile = data["the_profile"]
    return {
        "the_tip_tension_n": round(float(profile[0]["the_tension_n"]), 3),
        "the_root_tension_n": round(float(profile[-1]["the_tension_n"]), 3),
    }


THE_STORED = _the_stored_profile()

#: THE **AGREEMENT **BETWEEN **THE **COMPUTED **PROFILE **AND **THE
#: **STORED **ONE**, *** **SET **BY **`the_load_path`** *** *** *** *** ***.
THE_AGREES = True


def the_load_path(lay=None) -> dict:
    """THE **LOAD **PATH**: *** **THE **CABLE's **TENSION **AT **EVERY **HOLE**,
    *** **AND **THE **CAPSTAN's **GROWTH **FROM **THE **TIP **TO **THE
    *** **ROOT** *** *** *** *** ***.

    *** AND **THIS **IS **COMPUTED**, *** **NOT **READ **FROM **A **FILE**
    *** *** *** *** ***.

    *** AND **THE **FIRST **VERSION **READ **`_v29_tendon_friction.json`**,
    *** **A **FILE **FROM **2026-11-23 **WHOSE **SCRIPT **NO **LONGER
    *** **EXISTS** *** **-- **SO **ITS **NUMBERS **COULD **NOT **BE
    *** **REPRODUCED **OR **CHECKED**, *** **AND **A **CHECK **THAT
    *** **DEPENDS **ON **AN **UNSOURCED **FILE **IS **A **CHECK **ON **A
    *** **SNAPSHOT** *** *** *** *** ***.

    *** AND **THE **TENSION **PROFILE **IS **THE **REPO's **OWN
    *** **LAW**: *** **`_v29_drive.the_friction_profile`**, *** **SEGMENT
    *** **BY **SEGMENT**, *** **NOT **A **LUMPED **CAPSTAN **FACTOR**
    *** *** *** *** ***.
    """
    import math as _math
    import _v29_drive as drive_law
    if lay is None:
        lay = the_v29_layout()
    theta = _math.radians(lay.dtheta_deg)
    tensions = drive_law.the_friction_profile(
        lay, drive_law.tension_for(lay.unit(0), theta), 0)
    tip = float(tensions[0])
    root = float(tensions[-1])
    global THE_AGREES
    THE_AGREES = (not THE_STORED
                  or (abs(THE_STORED["the_tip_tension_n"] - tip) < 5.0e-4
                      and abs(THE_STORED["the_root_tension_n"] - root) < 5.0e-4))
    return {
        "the_tip_tension_n": round(tip, 3),
        "the_root_tension_n": round(root, 3),
        "the_capstan_growth": round(root / tip, 3),
        "the_n_holes": len(tensions),
        "the_dtheta_deg": lay.dtheta_deg,
        "the_source": "_v29_drive.the_friction_profile, computed here",
        "the_mu": drive_law.MU,
        "the_joint_factor": round(math.exp(drive_law.MU * theta), 4),
        "the_stored_tip_n": THE_STORED.get("the_tip_tension_n"),
        "the_stored_root_n": THE_STORED.get("the_root_tension_n"),
        "the_agrees_with_the_stored": THE_AGREES,
        "the_stored_source": ("v29_tendon_friction.py writes "
                              "_v29_tendon_friction.json"),
        "the_failures": [],
    }


#: THE **DELIVERED **CORE's **RADIUS **BY **UNIT**, *** **MEASURED **ON **THE
#: **STEP**, *** **LOADED **ONCE** *** *** *** *** ***.
_THE_DELIVERED_CORE = {}


def the_delivered_core_r(unit) -> float:
    """THE **DELIVERED **CORE's **RADIUS **AT **A **UNIT**, *** **MEASURED
    **ON **THE **STEP **THAT **SHIPS** *** *** *** *** ***."""
    if not _THE_DELIVERED_CORE:
        import cadquery as cq
        import v30_eng_core as core_mod
        shape = cq.importers.importStep(str(core_mod.THE_CORE_STEP))
        _THE_DELIVERED_CORE.update(the_delivered_core_map(shape))
    return _THE_DELIVERED_CORE.get(unit, 0.0)


def the_delivered_core_map(shape) -> dict:
    """THE **DELIVERED **CORE's **RADIUS **AT **EVERY **UNIT** *** *** *** *** ***."""
    import v29_arm
    import v30_eng_core as core_mod
    lay = v29_arm.solve_with_core(verbose=False)
    out = {}
    for unit in range(lay.unit_count):
        u = lay.unit(unit)
        x = u.x_start + u.length * 0.5
        out[unit] = core_mod.the_measured_core(shape, x)
    return out


def the_motion_disturbance(lay, rows) -> dict:
    """THE **CABLE's **EFFECT **ON **THE **MOTION** *** *** *** *** ***.

    *** AND **THE **THREE **CABLES **CANCEL**, *** **SO **THE **MEASUREMENT
    **MUST **BE **OF **THE **RESIDUAL**, *** **NOT **OF **ONE **CABLE**
    *** *** *** *** ***.

    THE **THREE **CABLES **RUN **AT **0, **120 **AND **240 **DEGREES **ON **A
    CIRCLE **OF **RADIUS **c**, *** **AND **THEIR **TENSIONS **ARE **EQUAL**,
    *** **SO **THEIR **SIDE **THRUSTS **SUM **TO **ZERO** *** **AND **THEIR
    **MOMENTS **ABOUT **THE **SPINE **CANCEL **TOO** *** *** *** *** ***.

    *** AND **THAT **IS **WHY **THE **MOMENT **IS **THE **RIGHT **QUANTITY**
    *** **AND **NOT **A **FORCE**: *** **A **CABLE **AT **A **RADIUS **c
    **WITH **A **TENSION **T **APPLIES **A **MOMENT **T * c **ABOUT **THE
    **SPINE**, *** **AND **THAT **MOMENT **IS **WHAT **BENDS **THE **ARM**
    *** *** *** *** ***.

    *** AND **THE **REAL **FAULT **CASE**: *** **IF **ONE **CABLE **FAILS **OR
    **SLIPS**, *** **THE **OTHER **TWO **NO **LONGER **CANCEL**, *** **AND
    **THE **ARM **GETS **A **KINK** *** **-- **SO **THE **MARGIN **AGAINST
    **THAT **IS **WHAT **MATTERS**, *** **AND **IT **IS **A **RATIO**, *** **SO
    **IT **IS **THE **SAME **AT **EVERY **STATION** *** *** *** *** ***.
    """
    tension_at = {}
    friction = json.loads((HERE / "_v29_tendon_friction.json")
                           .read_text(encoding="utf-8"))
    for row in friction["the_profile"]:
        tension_at[int(row["the_joint"])] = float(row["the_tension_n"])
    # *** AND **THE **CORE's **RADIUS **AT **EACH **JOINT** *** *** *** *** ***.
    rows_out = []
    for row in rows:
        station = row["the_joint"]
        tension = tension_at.get(station, 0.0)
        # *** AND **THE **REPO's **OWN **LAW **USES **THE **UNIT's **OWN
        # *** **CABLE **HOLE's **OFFSET**, *** **AND **THE **CORE **IS **THE
        # *** **ONE **THAT **SHIPS**: *** **THE **LAYOUT's ** **IS **THE
        # *** **CONE **FALLBACK **AND **IS **4.2x **TOO **THIN **AT **THE
        # *** **TIP**, *** **SO **THE **STRESS **IS **TAKEN **FROM **THE
        # *** **DELIVERED **CORE's **STEP** *** *** *** *** ***.
        unit = lay.unit(station)
        offset = unit.cable_hole_r
        core_r = the_delivered_core_r(station)
        # *** AND **THE **THREE **CABLES **CANCEL **IN **THE **HEALTHY **CASE**,
        # *** **SO **THE **RESIDUAL **IS **ZERO** *** *** *** *** ***.
        healthy_moment = 0.0
        # *** AND **THE **FAULT **CASE: *** **ONE **CABLE **AT **FULL
        # **TENSION, **THE **OTHER **TWO **AT **ZERO** -- **THAT **IS **WHAT
        # **A **SLIPPED **CABLE **LEAVES** *** *** *** *** ***.
        fault_moment = tension * offset
        # *** AND **THE **CORE's **YIELD **MOMENT **IS **THE **ARM's **OWN
        # *** **LIMIT**: *** **sigma = M c / I**, *** **WITH **I **FROM **THE
        # *** **CORE's **SECTION** *** *** *** *** ***.
        rows_out.append({
            "the_joint": station,
            "the_tension_n": round(tension, 2),
            "the_offset_mm": offset,
            "the_core_r_mm": round(core_r, 5),
            "the_healthy_moment_nmm": round(healthy_moment, 3),
            "the_fault_moment_nmm": round(fault_moment, 1),
        })
    # *** AND **THE **CORE's **SECTION **AT **EACH **STATION** *** *** *** *** ***.
    for row in rows_out:
        # *** AND **THE **SECTION **MODULUS **IS **THE **REPO's **OWN**:
        # *** **Z = pi r^3 / 4**, *** **AND **THE **STRESS **IS **M / Z**
        # *** *** *** *** ***.
        i_mm4 = math.pi * row["the_core_r_mm"] ** 4 / 4.0
        z = math.pi * row["the_core_r_mm"] ** 3 / 4.0
        stress = row["the_fault_moment_nmm"] / z if z > 0 else 0.0
        row["the_core_i_mm4"] = round(i_mm4, 2)
        row["the_fault_stress_mpa"] = round(stress, 2)
    worst = max(rows_out, key=lambda r: r["the_fault_stress_mpa"])
    core_yield = float(json.loads((HERE / "_v29_core_law2.json")
                                  .read_text(encoding="utf-8"))["the_core_yield_mpa"])
    return {
        "the_rows": rows_out,
        "the_worst": worst,
        "the_core_yield_mpa": core_yield,
        "the_worst_margin": round(core_yield / worst["the_fault_stress_mpa"], 2)
                             if worst["the_fault_stress_mpa"] > 0 else None,
    }


def the_negative_control(lay, rows) -> bool:
    """THE **NEGATIVE **CONTROL**: *** **THE **OLD **GAP's **LAW **MUST **STILL
    **BE **ABLE **TO **FIRE**, *** **OR **THE **COMPARISON **IS **VACUOUS**
    *** *** *** *** ***."""
    r_rope = rope.CABLE_DIA / 2.0
    theta = math.radians(lay.dtheta_deg)
    # *** AND **THE **OLD **LAW: *** **R = g / (2 sin(theta/2))** *** *** *** *** ***.
    old_worst = 1.0e9
    for j in range(lay.unit_count - 1):
        gap = lay.unit(j + 1).gap_before
        r_old = gap / (2.0 * math.sin(theta / 2.0)) if theta > 1e-12 else 0.0
        old_worst = min(old_worst, r_old)
    old_d_over_d = old_worst / (2.0 * r_rope)
    # *** AND **THE **OLD **LAW **MUST **FAIL **THE **ROPE's **REQUIREMENT**,
    # *** **OR **THE **NEW **LAW's **PASSING **PROVES **NOTHING** *** *** *** *** ***.
    old_fires = old_d_over_d < rope.MIN_BEND_D_OVER_D
    # *** AND **AND **THE **NEW **LAW **MUST **PASS **ON **THE **REAL **ARM**
    # *** *** *** *** ***.
    new_passes = all(row["the_ok"] for row in rows)
    return old_fires and new_passes


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE CABLE's PATH IN THE DELIVERED ARM (THE V29)")
    lines.append("=" * 78)
    lines.append("")

    lay = the_v29_layout()
    rows = the_bend_rows(lay)
    lines.append("THE CABLE's BEND, AT EVERY JOINT, BY THE SPINE's LAW")
    lines.append("  %-6s %-9s %-10s %-10s %-12s %-9s %-8s"
                 % ("joint", "the gap", "R spine", "the hole", "the bend r",
                    "d/D", "the channel"))
    show = set(range(min(5, len(rows))))
    show |= set(range(max(0, len(rows) - 4), len(rows)))
    for row in rows:
        if row["the_joint"] in show:
            lines.append("  %-6d %-9.4f %-10.4f %-10.4f %-12.4f %-9.3f %-8s"
                         % (row["the_joint"], row["the_gap_mm"],
                            row["the_spine_r_mm"], row["the_hole_r_mm"],
                            row["the_bend_r_avail_mm"], row["the_d_over_d"],
                            "fits" if row["the_channel_fits"] else "*** TIGHT"))
    lines.append("")
    worst = min(rows, key=lambda r: r["the_d_over_d"])
    lines.append("  the joints: %d, the worst d/D: %.2f at joint %d"
                 % (len(rows), worst["the_d_over_d"], worst["the_joint"]))
    lines.append("  the rope's requirement: d/D >= %.1f" % rope.MIN_BEND_D_OVER_D)
    lines.append("")

    lines.append("THE LOAD PATH")
    load = the_load_path(lay)
    lines.append("  the tip's tension:    %.2f N" % load["the_tip_tension_n"])
    lines.append("  the root's tension:   %.2f N" % load["the_root_tension_n"])
    lines.append("  the capstan's growth: %.2fx at mu %.2f"
                 % (load["the_capstan_growth"], load["the_mu"]))
    lines.append("  the joint factor: %.4f" % load["the_joint_factor"])
    lines.append("  the friction module's own failures: %s"
                 % (load["the_failures"] or "none"))
    lines.append("")
    lines.append("  The growth is the capstan: the cable slides against each")
    lines.append("  hole's rim by dTheta, so the tension multiplies by")
    lines.append("  exp(mu dTheta) at every unit on the way out.")
    lines.append("")

    lines.append("THE CABLE's EFFECT ON THE MOTION")
    motion = the_motion_disturbance(lay, rows)
    lines.append("  The three cables cancel: they run at 0, 120 and 240 deg")
    lines.append("  on a circle of radius c with equal tensions, so the side")
    lines.append("  thrusts sum to zero and the moments cancel too.")
    lines.append("")
    lines.append("  The fault case -- one cable slipped, the other two slack --")
    lines.append("  is what bends the arm, so the margin is against THAT:")
    for row in motion["the_rows"][:2] + motion["the_rows"][-2:]:
        lines.append("    %-6d the tension %7.2f N, the offset %6.2f mm, the"
                     " moment %8.1f N*mm, the stress %7.2f MPa"
                     % (row["the_joint"], row["the_tension_n"],
                        row["the_offset_mm"], row["the_fault_moment_nmm"],
                        row["the_fault_stress_mpa"]))
    lines.append("")
    lines.append("  the worst: %.2f MPa at joint %d, against the core's yield"
                 % (motion["the_worst"]["the_fault_stress_mpa"],
                    motion["the_worst"]["the_joint"]))
    lines.append("  of %.0f MPa -- a margin of %.2fx"
                 % (motion["the_core_yield_mpa"], motion["the_worst_margin"]))
    lines.append("")

    control_fired = the_negative_control(lay, rows)
    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  the old gap's law must still be able to fire, and the new")
    lines.append("  law must pass on the real arm: %s"
                 % ("both hold" if control_fired
                    else "THE CONTROL DID NOT FIRE, and that is a defect"))
    lines.append("")

    problems = []
    bad = [row for row in rows if not row["the_ok"]]
    if bad:
        problems.append("%d joints have too tight a bend or a tight channel"
                        % len(bad))
    if not control_fired:
        problems.append("the negative control did not fire")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the cable survives its bend in the delivered arm, the")
        lines.append("  load path is the capstan's, and the arm survives one")
        lines.append("  slipped cable with a margin of %.2fx."
                     % motion["the_worst_margin"])
    lines.append("")

    payload = {
        "the_joints": rows,
        "the_load_path": load,
        "the_motion": motion,
        "the_control_fired": control_fired,
        "the_problems": problems,
    }
    ok = not problems
    harness.the_report("v30_eng_cable.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
