"""ONE POINT, JUDGED, WITH THE PRINT SEGMENTATION. *** THE PROBE. ***

*** (2026-12-03) *** THE SWEEP TAKES MINUTES PER POINT, *** so a probe
*** *** that answers ONE point in seconds is what makes the search
*** *** practical. *** *** AND THE PROBE MUST USE THE SAME LAWS *** or it
*** *** answers a different question. *** See
*** *** [[a-check-must-measure-against-the-law-it-verifies]].
"""

import sys
import os
import math
import json

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

SAFETY = seat.SAFETY


def the_probe(n, tip, base, length, verbose=True):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length, base_dia_mm=base, use_cache=True)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    core_margin = vc.STRENGTH / max(sig)
    theta = math.radians(lay.dtheta_deg)
    segs, _bx, _by = ps.the_segments(lay)
    joints = ps.the_joints(lay, segs)
    worst_bal = None
    for jd in joints:
        x = jd["the_x_mm"]
        idx = None
        for k in range(nn):
            u = lay.unit(k)
            if u.x_start <= x <= u.x_start + u.length:
                idx = k
                break
        if idx is None:
            continue
        Rg, _a1, _sag = the_unit_geometry(L[idx], G[idx], B[idx], theta)
        res = seat.the_seat_design(M[idx], theta, Rg * theta,
                                   L[idx] + G[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   r_seat_max=jd.get("the_spigot_r_root_mm"),
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
        b = res["the_balanced"]
        if worst_bal is None or b < worst_bal:
            worst_bal = b
    if worst_bal is None:
        worst_bal = 0.0
    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        v = r / rope.CABLE_DIA
        if worst_dod is None or v < worst_dod:
            worst_dod = v
    worst_bore = None
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack
    out = {"the_n": n, "the_tip": tip, "the_base": base,
           "the_length": length, "the_dtheta": lay.dtheta_deg,
           "the_core_margin": core_margin, "the_balanced": worst_bal,
           "the_worst_dod": worst_dod, "the_bore_slack": worst_bore,
           "the_segments": len(segs),
           "the_max_seg": max(s.length_mm for s in segs),
           "the_max_dia": max(2 * s.max_radius_mm for s in segs),
           "the_span": lay.units[-1].x_end - lay.units[0].x_start}
    out["the_ok"] = (core_margin >= SAFETY and worst_bal >= SAFETY
                     and worst_dod >= rope.MIN_BEND_D_OVER_D
                     and worst_bore >= 0.0)
    if verbose:
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d %8.1f %8.1f %s"
              % (length, tip, base, n, core_margin, worst_bal, worst_dod,
                 worst_bore, len(segs), out["the_max_seg"], out["the_max_dia"],
                 "*** FEASIBLE ***" if out["the_ok"] else ""), flush=True)
    return out


if __name__ == "__main__":
    print("THE PROBE: the len, the tip, the base, n, the core, the bal, "
          "the d/D, the bore, the segs, the max seg, the max dia", flush=True)
    import itertools
    for n, tip, base, length in itertools.product(
            (44, 50, 56, 62), (11.0, 13.0, 15.0), (45.0, 70.0),
            (1000.0, 1400.0)):
        try:
            the_probe(n, tip, base, length)
        except Exception as e:
            print("  %6.0f %6.1f %6.1f %4d   NO SOLUTION: %s"
                  % (length, tip, base, n, str(e)[:50]), flush=True)
