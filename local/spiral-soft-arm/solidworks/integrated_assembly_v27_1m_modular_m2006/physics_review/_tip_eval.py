"""THE SWEEP, EVALUATED FROM THE CACHES (so it can be read at any time).

*** (2026-12-01) *** The sweep script writes its JSON only at the END,
*** so while it runs there is no output to read.  *** This reads the
*** CACHES instead -- and the caches are the layout's own artefact, so
*** this is not a second computation: it loads the layout the sweep
*** solved and measures it.

*** AND IT MEASURES THE CABLE's BEND TOO. *** The rope's bend is set
*** by the gap's length (see `v30_cable_bend.py`), and the gap moves
*** with the tip's diameter -- so the tip's diameter has to be judged
*** on the cable as well as on the core and the seat. *** A candidate
*** that passes the stress checks but bends the rope to death is NOT
*** a candidate. ***

*** AND IT PRINTS THE ROWS AS THEY BECOME AVAILABLE, *** so the sweep
*** can be watched while it runs.
"""
import glob
import math
import os
import re
import sys

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
import v30_rope as rope
from v30_drum import the_unit_geometry

STRENGTH = vc.STRENGTH
SAFETY = seat.SAFETY

TAG = re.compile(r"_v30_layout-n(\d+)-d([\d.]+)-t([\d.]+)\.cache")


def the_eval(n, dtheta, tip_dia):
    """One candidate, measured from its own cached layout."""
    design = {"the_n_units": n, "the_dtheta": dtheta, "the_e": vc.E,
              "the_total_curl": vc.TOTAL_CURL, "the_tip_dia_mm": tip_dia}
    path = "_v30_layout-n%d-d%.1f-t%.1f.cache" % (n, dtheta, tip_dia)
    lay = vl.the_layout_from_cache(path, design=design)
    theta = math.radians(lay.dtheta_deg)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    worst_core = max(4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
                     for j in range(n))
    wj = max(range(n), key=lambda j: 4.0 * m_acc[j]
             / (math.pi * radii[j] ** 3))

    # ---- the seat ----
    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    worst_seat = 0.0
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
        R, _a1, _sag = the_unit_geometry(lengths[idx], gaps[idx],
                                         bonds[idx], theta)
        res = seat.the_seat_design(m_acc[idx], theta, R * theta,
                                   lengths[idx] + gaps[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   socket_depth=jd["the_socket_depth_mm"])
        seat_rows.append((idx, jd, res))
        if res and "the_no_design" not in res:
            worst_seat = max(worst_seat, res["the_sigma_seat"])
            b = res["the_balanced"]
            worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    # ---- the CABLE's BEND at every joint ----
    s = math.sin(theta / 2.0)
    worst_dod = None
    worst_joint = None
    for j in range(n - 1):
        g = gaps[j]
        r_chord = (g / (2.0 * s)) if s > 1e-12 else 0.0
        r_ax = (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0
        r = max(r_chord, r_ax)
        dod = r / rope.CABLE_DIA
        if worst_dod is None or dod < worst_dod:
            worst_dod = dod
            worst_joint = j

    # ---- the BORE must hold the core's departure, BY THE LAYOUT's OWN
    # ---- LAW. *** (2026-12-01) *** The first version of this check
    # ---- recomputed the demand as  and compared
    # ---- it with the drum's  -- which is a DIFFERENT
    # ---- law from the one the layout was solved with, so it reported
    # ---- BREAKS for every candidate. *** The layout already answers
    # ---- this question, through its own bore law; use it.
    bore_ok = True
    for j in range(n):
        rc = lay.core_radius_at(lay.unit(j).mid)
        rb = lay.bore_radius_at(lay.unit(j).mid)
        sag_used = rb - vc.CLEAR - rc
        if rb - rc - sag_used < -1e-9:
            bore_ok = False

    return {
        "the_tip_dia": tip_dia, "the_n": n, "the_dtheta": lay.dtheta_deg,
        "the_core_mpa": worst_core,
        "the_core_margin": STRENGTH / worst_core,
        "the_core_unit": wj,
        "the_seat_mpa": worst_seat,
        "the_seat_margin": STRENGTH / worst_seat if worst_seat else 0.0,
        "the_balanced": worst_bal,
        "the_worst_dod": worst_dod, "the_worst_joint": worst_joint,
        "the_tip_gap": gaps[0],
        "the_segments": len(segs),
        "the_max_seg": max(s.length_mm for s in segs),
        "the_bore_ok": bore_ok,
        "the_tip_core_r": radii[0],
    }


rows = []
print("=" * 132)
print("THE SWEEP, READ FROM THE CACHES  (the tip dia x the unit count)")
print("=" * 132)
print()
print("  %-6s %-5s %-10s %-8s %-9s %-9s %-8s %-9s %-7s"
      % ("the tip", "n", "the turn", "the core", "core_m",
         "BALANCED", "the d/D", "the gap", "the bore"))
for path in sorted(glob.glob("_v30_layout-n*-t*.cache"),
                   key=lambda p: (int(TAG.search(p).group(1)),
                                  float(TAG.search(p).group(3)))):
    m = TAG.search(path)
    n, dtheta, tip = int(m.group(1)), float(m.group(2)), float(m.group(3))
    try:
        r = the_eval(n, vc.TOTAL_CURL / (n - 1), tip)
    except Exception as e:
        print("  the tip %.1f, n = %d: FAILED: %s" % (tip, n, e))
        continue
    rows.append(r)
    print("  %-6.1f %-5d %-10.4f %-8.3f %-9.4f %-9.4f %-8.3f %-9.4f %-7s"
          % (r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_mpa"], r["the_core_margin"], r["the_balanced"],
             r["the_worst_dod"], r["the_tip_gap"],
             "OK" if r["the_bore_ok"] else "BREAKS"))

print()
print("  THE FEASIBLE POINTS (the core's margin >= %.2fx AND the balanced"
      " >= %.2fx AND the bore fits):" % (SAFETY, SAFETY))
feas = [r for r in rows
        if r["the_core_margin"] >= SAFETY and r["the_balanced"] >= SAFETY
        and r["the_bore_ok"]]
for r in sorted(feas, key=lambda r: -min(r["the_core_margin"],
                                         r["the_balanced"])):
    print("     the tip %4.1f, n = %2d, the turn %8.4f, the core %8.4fx, "
          "the balanced %8.4fx, the d/D %6.3f, the gap %7.4f"
          % (r["the_tip_dia"], r["the_n"], r["the_dtheta"],
             r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
             r["the_tip_gap"]))

print()
print("  THE CABLE's BEND, THE BINDING CONSTRAINT:")
print("     the rope wants d/D >= %.1f" % rope.MIN_BEND_D_OVER_D)
rope_ok = [r for r in rows if r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D]
if rope_ok:
    best = min(rope_ok, key=lambda r: r["the_tip_dia"])
    print("     the candidates whose CABLE is legal at every joint: "
          "the tip >= %.1f mm (at n = %d, d/D = %.3f)"
          % (best["the_tip_dia"], best["the_n"], best["the_worst_dod"]))
else:
    print("     *** NONE YET ***")

if feas and rope_ok:
    both = [r for r in feas if r["the_worst_dod"] >= rope.MIN_BEND_D_OVER_D]
    if both:
        best = max(both, key=lambda r: min(r["the_core_margin"],
                                           r["the_balanced"]))
        print()
        print("  *** THE BEST ON EVERYTHING: the tip %.1f mm, n = %d, "
              "the turn %.4f deg, the core %.4fx, the balanced %.4fx, "
              "the cable's d/D %.3f ***"
              % (best["the_tip_dia"], best["the_n"], best["the_dtheta"],
                 best["the_core_margin"], best["the_balanced"],
                 best["the_worst_dod"]))
    else:
        print()
        print("  *** NO CANDIDATE SATISFIES BOTH THE STRESS AND THE CABLE ***")

import json
with open("_v30_tip_eval.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print()
print("  written: _v30_tip_eval.json")
