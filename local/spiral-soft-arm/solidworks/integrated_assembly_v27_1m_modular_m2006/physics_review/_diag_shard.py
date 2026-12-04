"""REPRODUCE THE SILENT FAILURE IN THE SHARDS.

*** (2026-12-01) *** Two shards wrote "0 rows" with NO "FAILED" line
*** at all -- so the exception was swallowed, not caught by the
*** sweep's own handler. *** A shard that reports nothing and a shard
*** that reports "no solution" look IDENTICAL in the log, and only
*** one of them is a finding. *** This module finds out which.
"""
import sys
import math
import traceback

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
import v30_spine
from v30_drum import the_unit_geometry


def the_eval(n, tip, length):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length)
    theta = math.radians(lay.dtheta_deg)
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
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
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    return {"the_core_mpa": max(sig), "the_balanced": worst_bal}


for n, tip, length in ((22, 7.0, 1800), (26, 8.0, 1300), (22, 8.0, 2000)):
    try:
        r = the_eval(n, tip, length)
        print("n=%2d the len %5.0f the tip %4.1f: OK the core %.4f the "
              "balanced %.4f" % (n, length, tip, r["the_core_mpa"],
                                 r["the_balanced"]))
    except Exception:
        print("n=%2d the len %5.0f the tip %4.1f: FAILED"
              % (n, length, tip))
        traceback.print_exc()
        print()
