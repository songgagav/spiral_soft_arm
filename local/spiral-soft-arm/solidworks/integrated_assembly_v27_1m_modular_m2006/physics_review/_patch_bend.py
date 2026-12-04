"""PATCH: the cable's bend is in the CHANNEL's PASSAGE, not at the hole's AXIS.

*** (2026-12-01) *** The first version of `v30_cable_bend.py` used
*** `unit.cable_hole_r` as the bend radius.  That is the hole's AXIS
*** RADIUS -- the MOMENT ARM (0.60 of the arm's radius, so 1.5 mm at
*** the tip).  The rope does not bend there.  The rope runs in the
*** CHANNEL, whose RADIUS is `v29_arm.the_channel_radius(x)`: the
*** paper's diameter law, 1.0 mm at the tip blending to 3.0 mm at the
*** base.  So the tip's passage radius is 0.5 mm, and the rope's
*** centreline bends at `0.5 - 0.25 = 0.25 mm` -- a d/D of **1.0**,
*** not the 2.0 I first measured.
***
*** So the defect is TWICE as bad as I first reported, and the fix is
*** the CHANNEL's diameter: 3.5 mm at the tip, not 3.0.
"""
import ast

P = "v30_cable_bend.py"
src = open(P, "rb").read().decode("utf-8")
nl = "\r\n" if "\r\n" in src else "\n"


def sub(old, new):
    global src
    old = old.replace("\n", nl)
    new = new.replace("\n", nl)
    assert src.count(old) == 1, "the anchor (%d): %r" % (src.count(old), old[:70])
    src = src.replace(old, new)


# ---------------------------------------------------------------- the rows
OLD_ROWS = '''    r_rope = rope.CABLE_DIA / 2.0
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r_hole = u.cable_hole_r
        r_bend = max(r_hole - r_rope, 1e-9)
        rows.append({
            "the_unit": j,
            "the_x_mm": u.mid,
            "the_hole_r": r_hole,
            "the_bend_r": r_bend,
            "the_d_over_d": 2.0 * r_bend / rope.CABLE_DIA,
            "the_ok": 2.0 * r_bend / rope.CABLE_DIA >= rope.MIN_BEND_D_OVER_D,
        })
    return rows'''

NEW_ROWS = '''    import v29_arm
    r_rope = rope.CABLE_DIA / 2.0
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r_pass = v29_arm.the_channel_radius(lay, u.mid)
        r_bend = max(r_pass - r_rope, 1e-9)
        rows.append({
            "the_unit": j,
            "the_x_mm": u.mid,
            "the_axis_r": u.cable_hole_r,
            "the_passage_r": r_pass,
            "the_bend_r": r_bend,
            "the_d_over_d": 2.0 * r_bend / rope.CABLE_DIA,
            "the_ok": 2.0 * r_bend / rope.CABLE_DIA >= rope.MIN_BEND_D_OVER_D,
        })
    return rows'''

sub(OLD_ROWS, NEW_ROWS)

# ------------------------------------------------------- the docstring
OLD_DOC = '''    *** THE BEND RADIUS IS THE HOLE's RADIUS, MINUS THE ROPE's OWN
    *** RADIUS. *** The rope lies against the hole's wall, so the
    *** centreline's bend radius is `r_hole - r_rope`, not `r_hole`.
    *** That correction is 25 % of the radius at the tip -- it is not
    *** a detail, it is the difference between d/D 2.0 and d/D 1.5.
    """'''

NEW_DOC = '''    *** THE BEND IS IN THE CHANNEL's PASSAGE, NOT AT THE HOLE's AXIS.
    *** *** (2026-12-01) *** The first version of this check used
    *** `unit.cable_hole_r` -- and that is the hole's AXIS RADIUS, the
    *** MOMENT ARM (0.60 of the arm's radius, so 1.5 mm at the tip).
    *** The rope does not bend there. *** The rope runs in the
    *** CHANNEL, whose RADIUS is `v29_arm.the_channel_radius(x)`: the
    *** paper's diameter law, 1.0 mm at the tip blending to 3.0 mm at
    *** the base. *** So the tip's passage radius is **0.5 mm**, and
    *** the rope's centreline bends at `0.5 - 0.25 = 0.25 mm` -- a
    *** d/D of **1.0**, not the 2.0 I first measured. ***

    *** THE ROPE's CENTRELINE BENDS AT `r_passage - r_rope`. *** The
    *** rope lies against the passage's wall, so its centreline's
    *** radius is that much smaller. *** At the tip that is half the
    *** passage's radius -- the correction is not a detail.
    """'''

sub(OLD_DOC, NEW_DOC)

# --------------------------------------------------------- the table
OLD_TBL = '''    print("     %-5s %-9s %-9s %-9s %-7s"
          % ("unit", "the hole r", "the bend r", "d/D", "the verdict"))
    for r in rows:
        if r["the_unit"] < 6 or r["the_unit"] >= lay.unit_count - 3 \\
                or not r["the_ok"]:
            print("     %-5d %-9.4f %-9.4f %-9.3f %-7s"
                  % (r["the_unit"], r["the_hole_r"], r["the_bend_r"],
                     r["the_d_over_d"], "OK" if r["the_ok"] else "TOO TIGHT"))'''

NEW_TBL = '''    print("     %-5s %-11s %-12s %-9s %-9s %-7s"
          % ("unit", "the axis r", "the passage r", "the bend r",
             "d/D", "the verdict"))
    for r in rows:
        if r["the_unit"] < 6 or r["the_unit"] >= lay.unit_count - 3 \\
                or not r["the_ok"]:
            print("     %-5d %-11.4f %-12.4f %-9.4f %-9.3f %-7s"
                  % (r["the_unit"], r["the_axis_r"], r["the_passage_r"],
                     r["the_bend_r"], r["the_d_over_d"],
                     "OK" if r["the_ok"] else "TOO TIGHT"))'''

sub(OLD_TBL, NEW_TBL)

# --------------------------------------------------------- the fix
OLD_FIX = '''    r_rope = rope.CABLE_DIA / 2.0
    r_hole_needed = (1.0 + rope.MIN_BEND_D_OVER_D) * r_rope
    # the tip's arm radius, from the layout's own unit 0
    r_arm = lay.unit(0).r_out_max
    pos = 0.60                      # v29_arm.TIP_HOLE_POS
    dia_needed = 2.0 * r_hole_needed / pos
    return {
        "the_bend_r_needed_mm": r_hole_needed,
        "the_tip_arm_r_mm": r_arm,
        "the_tip_hole_r_now_mm": lay.unit(0).cable_hole_r,
        "the_tip_hole_dia_needed_mm": dia_needed,
        "the_tip_hole_dia_now_mm": lay.unit(0).cable_hole_r * 2.0,
        # *** AND WHAT THAT COSTS: the hole must not exceed the
        # *** drum's own radius, or there is no wall left.
        "the_tip_wall_left_mm": lay.unit(0).r_out_max
                                - lay.unit(0).cable_hole_r,
        "the_arm_r_needed_mm": r_hole_needed / pos,
    }'''

NEW_FIX = '''    r_rope = rope.CABLE_DIA / 2.0
    r_pass_needed = (1.0 + rope.MIN_BEND_D_OVER_D) * r_rope
    dia_needed = 2.0 * r_pass_needed
    import v29_arm
    r_arm = lay.unit(0).r_out_max
    r_now = v29_arm.the_channel_radius(lay, lay.unit(0).mid)
    # *** THE CHANNEL's AXIS IS AT 0.60 OF THE ARM's RADIUS, so its
    # *** OUTER EDGE is at `0.60 * r_arm + r_pass`, and the wall left
    # *** is `r_arm - that`.
    wall = r_arm - (0.60 * r_arm + r_pass_needed)
    return {
        "the_bend_r_needed_mm": r_pass_needed - r_rope,
        "the_tip_arm_r_mm": r_arm,
        "the_tip_passage_r_now_mm": r_now,
        "the_tip_passage_dia_needed_mm": dia_needed,
        "the_tip_passage_dia_now_mm": 2.0 * r_now,
        "the_tip_wall_left_mm": wall,
        "the_arm_r_needed_mm": (r_pass_needed + 0.5) / 0.60,
    }'''

sub(OLD_FIX, NEW_FIX)

# --------------------------------------------------------- the checks
OLD_CHK = '''    add("the tip's hole must be opened to the rope's minimum bend "
        "radius -- and the fix must leave a wall in the drum",
        "a tip's hole dia of %.3f mm, with a wall left of > 0.5 mm"
        % fix["the_tip_hole_dia_needed_mm"],
        "a tip's hole dia of %.3f mm (now %.3f), the wall left %.4f mm"
        % (fix["the_tip_hole_dia_needed_mm"],
           fix["the_tip_hole_dia_now_mm"], fix["the_tip_wall_left_mm"]),
        fix["the_tip_hole_dia_needed_mm"]
        > fix["the_tip_hole_dia_now_mm"])

    # *** AND THE COST OF THE FIX, MEASURED: THE TIP's DRUM MUST GROW. ***
    add("the fix's cost: the tip's arm radius must grow to hold the "
        "hole, and the arm must still be able to reach 1000 mm",
        "the tip's arm r of %.3f mm" % fix["the_arm_r_needed_mm"],
        "%.3f mm (now %.3f)"
        % (fix["the_arm_r_needed_mm"], fix["the_tip_arm_r_mm"]),
        fix["the_arm_r_needed_mm"] > fix["the_tip_arm_r_mm"])'''

NEW_CHK = '''    add("the tip's CHANNEL must be opened to the rope's minimum bend "
        "radius -- and the fix must leave a wall in the drum",
        "a tip's passage dia of %.3f mm, with a wall left of > 0.5 mm"
        % fix["the_tip_passage_dia_needed_mm"],
        "a tip's passage dia of %.3f mm (now %.3f), the wall left %.4f mm"
        % (fix["the_tip_passage_dia_needed_mm"],
           fix["the_tip_passage_dia_now_mm"], fix["the_tip_wall_left_mm"]),
        fix["the_tip_passage_dia_needed_mm"]
        > fix["the_tip_passage_dia_now_mm"])

    # *** AND THE COST OF THE FIX, MEASURED: THE TIP's DRUM MUST GROW. ***
    add("the fix's cost: the tip's arm radius must grow to hold the "
        "channel, and the drum must still have a wall",
        "the tip's arm r of > %.3f mm, the wall > 0.5 mm"
        % (fix["the_tip_passage_dia_needed_mm"] / 2.0 / 0.60),
        "the arm r of %.3f mm, the wall left %.4f mm"
        % (fix["the_tip_arm_r_mm"], fix["the_tip_wall_left_mm"]),
        fix["the_tip_wall_left_mm"] > 0.5)'''

sub(OLD_CHK, NEW_CHK)

open(P, "wb").write(src.encode("utf-8"))
ast.parse(src)
print("%s is rewritten to measure the PASSAGE, and it parses" % P)
