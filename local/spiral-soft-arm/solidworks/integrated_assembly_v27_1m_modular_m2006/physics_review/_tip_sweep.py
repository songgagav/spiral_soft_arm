"""THE TIP's DIAMETER IS THE LEVER ON THE CORE's MARGIN.

*** (2026-12-01) *** The sweep's answer was: the CORE's margin is the
*** binding constraint (1.248x at the best candidate, against a 1.5x
*** requirement), and the core's worst stress is at UNIT 3 -- the TIP
*** region, not the root. *** That is the opposite of the V29's
*** finding, and the reason is geometric: *** the tip's drums are only
*** 3-6 mm long, so the core's arc there is short, so the law makes the
*** core THIN, and the moment there is small but not zero. ***

*** *** AND THE TIP's DIAMETER IS THE LEVER. *** The tip's diameter
*** sets the tip drum's radius, and the drum's radius sets the cable
*** hole's radius (0.60 of it), and the hole's radius sets the moment
*** arm (M = T x r_hole), and the drum's length sets the arc. *** So a
*** fatter tip gives: a smaller moment arm (good), a longer arc (good),
*** and more room for the core (good). *** The cost is the tip's
*** bluntness -- the arm's last few mm are fatter.
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
from v30_drum import the_unit_geometry

STRENGTH = vc.STRENGTH
SAFETY = seat.SAFETY

# *** THE TIP's DIAMETER IS A PARAMETER HERE, NOT A CONSTANT. ***
TIP_DIAS = [5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
UNITS = [22, 24, 26, 28, 30]


def the_try(tip_dia, n):
    """One point: the tip's diameter and the unit count."""
    # *** THE TIP's DIAMETER IS PASSED AS A PARAMETER. *** (2026-12-01)
    # *** The first version of this sweep MUTATED `v29_arm.TIP_DIA_MM`,
    # *** and the layout's cache is blind to a global -- so all
    # *** thirty rows read the same cached layout and came back
    # *** identical. *** Now it is a parameter, and the cache's file
    # *** name AND its stamp carry it. ***
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta,
                        tip_dia_mm=tip_dia)
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    worst_core = max(4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
                     for j in range(n))
    wj = max(range(n), key=lambda j: 4.0 * m_acc[j]
             / (math.pi * radii[j] ** 3))
    segs, _, _ = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    seat_rows = []
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(n):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        if idx is None:
            continue
        R, a1, sag = the_unit_geometry(lengths[idx], gaps[idx],
                                       bonds[idx], theta)
        res = seat.the_seat_design(m_acc[idx], theta, R * theta,
                                   lengths[idx] + gaps[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   socket_depth=jd["the_socket_depth_mm"])
        seat_rows.append((idx, jd, res))
    ok = [r for r in seat_rows if r[2] and "the_no_design" not in r[2]]
    worst_bal = min((r[2]["the_balanced"] for r in ok), default=0.0)
    worst_seat = max((r[2]["the_sigma_seat"] for r in ok), default=0.0)
    # *** THE BORE MUST FIT IN THE TIP DRUM. ***
    bore_ok = True
    for j in range(n):
        u = lay.unit(j)
        sag = vl.the_sags(lay)[j]
        rb = radii[j] + sag + vc.CLEAR
        if min(u.outer_radius(0.0), u.outer_radius(u.length)) < rb:
            bore_ok = False
    return {
        "the_tip_dia": tip_dia, "the_n": n,
        "the_dtheta": lay.dtheta_deg,
        "the_core_mpa": worst_core,
        "the_core_margin": STRENGTH / worst_core,
        "the_core_unit": wj,
        "the_seat_mpa": worst_seat,
        "the_balanced": worst_bal,
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_max_dia": max(2 * s.max_radius_mm for s in segs),
        "the_tip_drum_len": lengths[0],
        "the_bore_ok": bore_ok,
    }


print("=" * 118)
print("THE TIP's DIAMETER x THE UNIT COUNT")
print("=" * 118)
print()
print("  %-6s %-5s %-10s %-9s %-10s %-10s %-10s %-9s %-7s"
      % ("the tip", "n", "the turn", "the core", "core_m",
         "the seat", "BALANCED", "the segs", "bore"))
rows = []
for d in TIP_DIAS:
    for n in UNITS:
        try:
            r = the_try(d, n)
        except Exception as e:
            print("  the tip %.1f, n = %d: FAILED: %s" % (d, n, e))
            continue
        rows.append(r)
        print("  %-6.1f %-5d %-10.4f %-9.3f %-10.4f %-10.3f %-10.4f %-9d %-7s"
              % (r["the_tip_dia"], r["the_n"], r["the_dtheta"],
                 r["the_core_mpa"], r["the_core_margin"],
                 r["the_seat_mpa"], r["the_balanced"],
                 r["the_segments"],
                 "OK" if r["the_bore_ok"] else "BREAKS OUT"))
    print()

print()
print("  THE FEASIBLE POINTS (the core's margin >= %.2fx AND the bore fits):"
      % SAFETY)
print()
print("  %-6s %-5s %-10s %-9s %-10s %-10s %-10s %-9s %-9s"
      % ("the tip", "n", "the turn", "the core", "core_m",
         "the seat", "BALANCED", "the segs", "the max seg"))
feas = [r for r in rows
        if r["the_core_margin"] >= SAFETY and r["the_bore_ok"]
        and r["the_balanced"] >= SAFETY]
for r in sorted(feas, key=lambda r: -min(r["the_core_margin"],
                                         r["the_balanced"])):
    print("  %-6.1f %-5d %-10.4f %-9.3f %-10.4f %-10.3f %-10.4f %-9d %-9.1f"
          % (r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_mpa"], r["the_core_margin"],
             r["the_seat_mpa"], r["the_balanced"],
             r["the_segments"], r["the_max_seg"]))
if not feas:
    print("     *** NONE ***")
else:
    best = max(feas, key=lambda r: min(r["the_core_margin"],
                                        r["the_balanced"]))
    print()
    print("  *** THE BEST: the tip %.1f mm, n = %d, the turn %.4f deg, "
          "the core %.4fx, the balanced %.4fx ***"
          % (best["the_tip_dia"], best["the_n"], best["the_dtheta"],
             best["the_core_margin"], best["the_balanced"]))

with open("_v30_tip_sweep.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_tip_sweep.json")
