"""THE CANDIDATES, COMPARED ON EVERYTHING THE SWEEP DID NOT MEASURE.

*** (2026-12-01) *** The sweep measured STRESS.  But the unit count is
*** not chosen on stress alone: it also decides how hard each joint has
*** to turn, how long each drum is, how many print segments the arm
*** needs, how deep the sockets can be, and whether the seat can be
*** printed at all. *** So the candidates are compared on ALL of it,
*** and the choice is made with the whole picture visible. ***
"""
import sys
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
from v30_drum import the_unit_geometry

STRENGTH = vc.STRENGTH
SAFETY = seat.SAFETY

CANDIDATES = [18, 20, 22, 24, 26, 28, 30, 32, 34]

rows = []
for n in CANDIDATES:
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta)
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    worst_core = max(4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
                     for j in range(n))
    worst_core_j = max(range(n),
                        key=lambda j: 4.0 * m_acc[j]
                        / (math.pi * radii[j] ** 3))

    segs, bed_x, bed_y = ps.the_segments(lay)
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
        R, a1, sag = the_unit_geometry(lengths[idx], gaps[idx], bonds[idx], theta)
        res = seat.the_seat_design(m_acc[idx], theta, R * theta,
                                   lengths[idx] + gaps[idx], vc.E,
                                   jd["the_spigot_length_mm"])
        seat_rows.append({
            "the_unit": idx,
            "the_reach_mm": jd["the_spigot_length_mm"],
            "the_socket_depth_mm": jd["the_socket_depth_mm"],
            "the_socket_r_mouth_mm": jd["the_socket_r_tip_mm"],
            "the_design": res,
        })

    worst_bal = min((r["the_design"]["the_balanced"]
                      for r in seat_rows if r["the_design"]), default=0.0)
    worst_seat = max((r["the_design"]["the_sigma_seat"]
                       for r in seat_rows if r["the_design"]), default=0.0)

    # ---- the seat's PRINTABILITY -------------------------------------
    # the ball must be printable: its radius must clear the nozzle
    # twice over, and the pocket's depth must exceed the ball's
    # diameter so the ball can be seated.
    r_balls = [max(r["the_design"]["the_r_seat"], seat.BALL_MIN_R_MM)
               for r in seat_rows if r["the_design"]]
    min_ball = min(r_balls) if r_balls else 0.0
    pockets_ok = all(r["the_socket_depth_mm"] >= 2.0 * r["the_design"]["the_r_seat"]
                     for r in seat_rows if r["the_design"])
    # the seat's neck must be printable: the radius must exceed the
    # nozzle's width by 2x
    necks = [r["the_design"]["the_r_seat"]
             for r in seat_rows if r["the_design"]]
    min_neck = min(necks) if necks else 0.0

    rows.append({
        "the_n": n,
        "the_dtheta": lay.dtheta_deg,
        "the_core_mpa": worst_core,
        "the_core_margin": STRENGTH / worst_core,
        "the_core_unit": worst_core_j,
        "the_seat_mpa": worst_seat,
        "the_seat_margin": STRENGTH / worst_seat,
        "the_balanced": worst_bal,
        "the_segments": len(segs),
        "the_seg_lengths": [s.length_mm for s in segs],
        "the_max_seg_dia": max(2 * s.max_radius_mm for s in segs),
        "the_drum_len_min": min(lengths),
        "the_drum_len_max": max(lengths),
        "the_gap_min": min(gaps),
        "the_gap_max": max(gaps),
        "the_total_gap": sum(gaps),
        "the_tip_core_r": radii[0],
        "the_root_core_r": radii[-1],
        "the_min_ball_r": min_ball,
        "the_min_neck_r": min_neck,
        "the_pocket_ok": pockets_ok,
        "the_socket_depth_min": min(r["the_socket_depth_mm"]
                                     for r in seat_rows),
        "the_reach_min": min(r["the_reach_mm"] for r in seat_rows),
        "the_reach_max": max(r["the_reach_mm"] for r in seat_rows),
    })

print("=" * 118)
print("THE CANDIDATES, ON EVERYTHING")
print("=" * 118)
print()
print("  %-4s %-10s %-8s %-8s %-9s %-5s %-9s %-9s %-8s %-8s"
      % ("n", "the turn", "the core", "core_m", "BALANCED", "segs",
         "the gap", "the tip r", "min ball", "min neck"))
for r in rows:
    print("  %-4d %-10.4f %-8.3f %-8.4f %-9.4f %-5d %-9.3f %-9.4f %-8.3f %-8.3f"
          % (r["the_n"], r["the_dtheta"], r["the_core_mpa"],
             r["the_core_margin"], r["the_balanced"], r["the_segments"],
             r["the_total_gap"], r["the_tip_core_r"],
             r["the_min_ball_r"], r["the_min_neck_r"]))
print()
print("  %-4s %-14s %-14s %-10s %-10s %-9s"
      % ("n", "the drum's len", "the segment's len", "the socket d",
         "the reach", "the pocket"))
for r in rows:
    print("  %-4d %-14s %-14s %-10.2f %-10.2f %-9s"
          % (r["the_n"],
             "%.1f .. %.1f" % (r["the_drum_len_min"], r["the_drum_len_max"]),
             " ".join("%.0f" % v for v in r["the_seg_lengths"]),
             r["the_socket_depth_min"],
             r["the_reach_min"],
             "OK" if r["the_pocket_ok"] else "TOO SHALLOW"))
print()
print("  the bed: %.0f x %.0f mm (usable), so a segment must fit BOTH"
      % (bed_x, bed_y))
for r in rows:
    over = [i for i, v in enumerate(r["the_seg_lengths"]) if v > bed_x]
    print("     n = %2d: %d segments, the max %.0f mm, the max dia %.1f mm"
          % (r["the_n"], r["the_segments"], max(r["the_seg_lengths"]),
             r["the_max_seg_dia"]))

with open("_v30_candidates.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_candidates.json")
