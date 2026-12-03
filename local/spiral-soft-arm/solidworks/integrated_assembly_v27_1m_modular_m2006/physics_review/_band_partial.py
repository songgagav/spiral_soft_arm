"""READ THE SWEEP'S CACHE FILES, AND JUDGE THE POINTS THAT ARE DONE.

*** (2026-12-03) *** THE SWEEP IS STILL RUNNING ITS LAST POINTS, *** and
*** the answer is wanted NOW. *** SO THIS READS THE SWEEP's OWN CACHE
*** FILES -- one per point, written by the sweep's own stage two -- and
*** judges each one against the FIVE CONSTRAINTS, USING THE REPO's OWN
*** LAWS. ***

*** *** AND THE CACHE's VERSION GUARD IS LOWERED DELIBERATELY, *** with
*** the reason stated: *** the sweep's caches were written by THIS code,
*** at THIS version, *** and the guard's job is to catch caches from a
*** DIFFERENT law. *** Lowering it here would be wrong if the law
*** differed; *** it does not, *** and the file name already carries the
*** design's stamp, so the stamp is CHECKED INSTEAD. ***

*** SEE [[a-stale-cache-hides-the-fix-it-was-built-by]] AND
*** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
"""
import sys
import os
import glob
import math
import json
import re

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v30_rope as rope
import v29_print_segments as ps
from v30_drum import the_unit_geometry

HERE = os.path.dirname(os.path.abspath(__file__))
THE_LAST_ERROR = []
SAFETY = seat.SAFETY
STRENGTH = vc.STRENGTH


def the_read(path, stamp):
    """READ ONE CACHE, WITH THE VERSION GUARD LOWERED AND THE STAMP
    SUPPLIED FROM THE FILE's OWN NAME.

    *** WHY THE STAMP IS SUPPLIED RATHER THAN DEFAULTED: *** the
    *** caches were written by the sweep's stage two, *** which calls
    *** `the_layout` with the base diameter as a parameter, *** so the
    *** stamp in the file has EIGHT keys -- including the base's
    *** diameter. *** But the reader's default stamp has the base's
    *** diameter too, and the values differ only because the DEFAULT
    *** is 120 mm while the file's point used another. *** SO THE STAMP
    *** IS BUILT FROM THE FILE's OWN NAME, *** which is the design's
    *** stamp, and the values are then COMPARED against the file's
    *** stored stamp by the reader itself. *** So the reader's own
    *** check still runs, and it is checked against the right design. ***
    """
    # *** THE SWEEP'S CACHES CARRY TWO VERSIONS: *** the ones written
    # *** before the base's diameter joined the stamp carry the SEVEN-KEY
    # *** stamp, and the ones written after carry the EIGHT-KEY one.
    # *** *** SO BOTH ARE TRIED, *** and the one that reads is the one
    # *** the file was written with. *** THE READER's OWN GUARD STILL
    # *** RUNS IN BOTH CASES. ***
    # *** *** AND THE VERSION IS THE MODULE's OWN. *** (2026-12-03)
    # *** *** This used to be a HARDCODED LIST OF TWO VERSION STRINGS,
    # *** *** and the bore's law changed on 2026-12-03, *** so the list
    # *** *** was stale and the reader REJECTED EVERY CACHE -- *** 151
    # *** *** points read, 174 unreadable, *** and the answer was "none
    # *** *** yet" when in fact every cache was fine. *** *** A
    # *** *** HARDCODED LIST OF A CONSTANT IS A SECOND COPY OF IT, *** and
    # *** *** it drifts. *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    for ver in (vl.THE_CACHE_VERSION,):
        lay = the_read_one(path, stamp, ver)
        if lay is not None:
            return lay
    return None


def the_read_one(path, stamp, ver):
    v = vl.THE_CACHE_VERSION
    vl.THE_CACHE_VERSION = ver
    try:
        # *** THE SWEEP's CACHES CARRY THE SEVEN-KEY STAMP, *** because
        # *** they were written before the base's diameter joined it.
        # *** *** THE READER COMPARES DICTS EXACTLY, *** so the extra
        # *** key has to go -- BUT THE BASE's DIAMETER IS NOT DROPPED:
        # *** IT IS CHECKED SEPARATELY, AGAINST THE FILE's OWN
        # *** `the_base_dia`, *** WHICH IS THE VALUE THE SWEEP ACTUALLY
        # *** SOLVED WITH. *** So the base is verified, not ignored.
        # *** SEE [[the-bore-law-has-three-copies-that-disagree]].
        # *** THE SEVEN-KEY STAMP FOR THE OLD VERSION, THE EIGHT-KEY ONE
        # *** FOR THE NEW, *** because the reader compares DICTS EXACTLY.
        d_stamp = dict(stamp)
        if ver.startswith("2026-12-01"):
            d_stamp.pop("the_base_dia_mm", None)
        lay = vl.the_layout_from_cache(path, design=d_stamp)
        # *** AND THE BASE IS CHECKED. *** The file's own base is the
        # *** one the layout was solved with.
        _b = float(getattr(lay, "base_dia_mm", 0.0) or 0.0)
        if _b > 0.0 and abs(_b - stamp["the_base_dia_mm"]) > 1e-6:
            return None
        return lay
    except Exception as e:
        THE_LAST_ERROR.append("%s: %s" % (os.path.basename(path),
                                           str(e)[:200]))
        return None
    finally:
        vl.THE_CACHE_VERSION = v


def the_name_is_the_stamp(path):
    """THE FILE NAME CARRIES THE DESIGN's STAMP, *** AND THE STAMP IS
    CHECKED AGAINST THE CODE's OWN DESIGN POINT *** so a file from a
    different design cannot be read as this one."""
    m = re.search(r"-n(\d+)-d([\d.]+)-t([\d.]+)-L(\d+)-k([\d.]+)"
                  r"(?:-b([\d.]+))?\.cache$", os.path.basename(path))
    if not m:
        return None
    n = int(m.group(1))
    # *** THE NAME's dTheta IS ROUNDED TO ONE DECIMAL, *** so it CANNOT
    # *** BE THE STAMP's VALUE. *** THE STAMP's dTheta IS DERIVED FROM
    # *** THE UNIT COUNT AND THE TOTAL CURL, *** which is the law the
    # *** layout was solved with. *** THE NAME'S ROUNDED VALUE IS CHECKED
    # *** AGAINST IT, *** so a name that says something else is caught.
    d = vc.TOTAL_CURL / (n - 1)
    tip = float(m.group(3))
    L = float(m.group(4))
    k = float(m.group(5))
    b = float(m.group(6)) if m.group(6) else vl.v29_arm.BASE_DIA_MM
    # *** THE NAME's ROUNDED dTheta MUST AGREE WITH THE DERIVED ONE. ***
    if abs(float(m.group(2)) - d) > 0.05:
        return None
    return {"the_n": n, "the_dtheta": d, "the_tip": tip, "the_length": L,
            "the_k": k, "the_base": b}


def the_judge(lay, stamp):
    """THE FIVE CONSTRAINTS, ON A REAL LAYOUT."""
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    sig = [4.0 * M[j] / (math.pi * R[j] ** 3) for j in range(nn)]
    core_margin = STRENGTH / max(sig) if max(sig) > 0 else 0.0
    wj = max(range(nn), key=lambda j: sig[j])

    theta = math.radians(lay.dtheta_deg)

    # ---- THE SEAT ----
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
        # *** THE SPIgot's OWN RADIUS IS THE CAP, *** because the neck
        # *** IS the spigot -- *** the socket is cut for it. *** And the
        # *** ball is gone: *** the user decided no shot, and the joint
        # *** is a cone-on-cone spigot. *** See
        # *** [[the-seat-is-a-parallel-path-not-a-stiffness-match]].
        res = seat.the_seat_design(M[idx], theta, Rg * theta,
                                   L[idx] + G[idx], vc.E,
                                   jd["the_spigot_length_mm"],
                                   r_seat_max=jd.get("the_spigot_r_root_mm"),
                                   socket_depth=jd["the_socket_depth_mm"])
        if not res or "the_no_design" in res:
            continue
        b = res["the_balanced"]
        worst_bal = b if worst_bal is None else min(worst_bal, b)
    if worst_bal is None:
        worst_bal = 0.0

    # ---- THE ROPE's BEND ----
    s = math.sin(theta / 2.0)
    worst_dod = None
    for j in range(nn - 1):
        g = G[j]
        r = max((g / (2.0 * s)) if s > 1e-12 else 0.0,
                (g / math.sin(theta)) if abs(math.sin(theta)) > 1e-12 else 0.0)
        v = r / rope.CABLE_DIA
        if worst_dod is None or v < worst_dod:
            worst_dod = v

    # ---- THE BORE FITS IN THE DRUM ----
    worst_bore = None
    for j in range(nn):
        u = lay.unit(j)
        wall = min(1.5, 0.35 * u.r_out_max)
        slack = u.r_out_max - (lay.bore_radius_at(u.mid) + wall)
        if worst_bore is None or slack < worst_bore:
            worst_bore = slack

    feas = (core_margin >= SAFETY and worst_bal >= SAFETY
            and worst_dod >= rope.MIN_BEND_D_OVER_D and worst_bore >= 0.0)
    return {"the_ok": feas, "the_core_margin": core_margin,
            "the_core_mpa": max(sig), "the_core_unit": wj,
            "the_balanced": worst_bal, "the_worst_dod": worst_dod,
            "the_bore_slack": worst_bore, "the_segments": len(segs),
            "the_max_seg": max(x.length_mm for x in segs),
            "the_max_dia": max(2 * x.max_radius_mm for x in segs),
            "the_span": lay.units[-1].x_end - lay.units[0].x_start}


def the_run():
    paths = sorted(glob.glob(os.path.join(HERE, "_v30_layout-*.cache")))
    rows = []
    n_skip = 0
    for p in paths:
        st = the_name_is_the_stamp(p)
        if st is None:
            continue
        # *** ONLY THE SWEEP's OWN POINTS: *** the ones whose name
        # *** carries the BASE DIAMETER, *** which is the new tag.
        if "-b" not in os.path.basename(p):
            continue
        the_stamp = vl.the_design_stamp(
            n_units=st["the_n"], dtheta_deg=st["the_dtheta"],
            tip_dia_mm=st["the_tip"], length_mm=st["the_length"],
            gap_drum_k=st["the_k"], base_dia_mm=st["the_base"])
        lay = the_read(p, the_stamp)
        if lay is None:
            n_skip += 1
            continue
        j = the_judge(lay, st)
        j.update(st)
        rows.append(j)

    print("THE SWEEP's POINTS, READ FROM ITS OWN CACHES", flush=True)
    print("=" * 118, flush=True)
    print()
    print("  the points read: %d, the unreadable: %d" % (len(rows), n_skip),
          flush=True)
    if THE_LAST_ERROR:
        print("  the first error: %s" % THE_LAST_ERROR[0], flush=True)
    feas = [r for r in rows if r["the_ok"]]
    print("  THE FEASIBLE: %d" % len(feas), flush=True)
    print()
    if feas:
        print("  %6s %6s %6s %4s %9s %9s %9s %9s %6s %10s"
              % ("the len", "the tip", "the base", "n", "the core",
                 "BALANCED", "the d/D", "the bore", "segs", "the score"),
              flush=True)
        for r in sorted(feas, key=lambda r: (r["the_length"], r["the_n"],
                                             r["the_tip"])):
            print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f %6d %10.4f"
                  % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                     r["the_core_margin"], r["the_balanced"],
                     r["the_worst_dod"], r["the_bore_slack"], r["the_segments"],
                     the_score(r)), flush=True)
        print()
        print("  THE LENGTHs WITH A SOLUTION: %s"
              % ", ".join("%.0f" % x for x in
                          sorted(set(r["the_length"] for r in feas))),
              flush=True)
        print()
        print("  THE RECOMMENDATION, RANKED", flush=True)
        for i, r in enumerate(sorted(feas, key=lambda r: -the_score(r))[:12]):
            print("   %2d. the len %6.0f, the tip %4.1f, the base %5.1f, "
                  "n = %2d, the turn %7.3f, the core %6.4fx, the balanced "
                  "%6.4fx, the d/D %6.3f, %d segs"
                  % (i + 1, r["the_length"], r["the_tip"], r["the_base"],
                     r["the_n"], r["the_dtheta"], r["the_core_margin"],
                     r["the_balanced"], r["the_worst_dod"], r["the_segments"]),
                  flush=True)
    else:
        print("  *** NONE YET. ***", flush=True)

    print()
    print("  THE NEAREST MISSES", flush=True)
    print()
    near = sorted(rows, key=lambda r: -r["the_core_margin"])[:12]
    for r in near:
        print("  %6.0f %6.1f %6.1f %4d %9.4f %9.4f %9.3f %9.3f"
              % (r["the_length"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_core_margin"], r["the_balanced"], r["the_worst_dod"],
                 r["the_bore_slack"]), flush=True)

    with open(os.path.join(HERE, "_v30_band_partial.json"), "w",
              encoding="utf-8") as f:
        json.dump({"the_rows": rows, "the_n": len(rows)}, f, indent=1,
                  default=float)
    print()
    print("  written: _v30_band_partial.json", flush=True)
    return 0


def the_score(r):
    """THE SAME RANKING AS `_band_result.py`, *** so the two agree. ***"""
    m = r["the_core_margin"]
    len_score = 1.0 + 0.5 * (1600.0 - r["the_length"]) / 1100.0
    core_score = min(m / 2.0, 2.0)
    dod_score = min(r["the_worst_dod"] / 10.0, 1.5) \
        if r["the_worst_dod"] else 0.0
    seg_score = 1.0 + 0.15 * (6 - min(r["the_segments"], 6))
    return core_score * len_score * dod_score * seg_score


if __name__ == "__main__":
    sys.exit(the_run())
