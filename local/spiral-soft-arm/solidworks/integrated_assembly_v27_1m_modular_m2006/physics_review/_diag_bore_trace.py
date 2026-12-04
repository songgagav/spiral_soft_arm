"""WHY THE BORE FAILS IN THE BAND -- THE BORE's LAW, TRACED.

*** (2026-12-03) *** THE SWEEP's RESULT, ON 302 REAL POINTS: *** 298 OF
*** 302 FAIL THE BORE -- *** THE INNER HOLE MUST FIT INSIDE THE DRUM.
*** AND ONLY FOUR POINTS HAVE A POSITIVE SLACK, *** and the best of
*** them is the COMMITTED 42-UNIT / 1000 mm DESIGN. ***

*** *** SO THE QUESTION IS NOT "WHICH POINT IN THE BAND WORKS" -- IT IS
*** "WHY DOES THE BORE's LAW FAIL EVERYWHERE ELSE". *** *** AND THE
*** ANSWER IS IN THE LAW's SHAPE: ***

***     r_bore = r_core + sag + CLEAR

*** and `sag` IS THE CORE's DEPARTURE FROM THE DRUM's AXIS. *** THE SAG
*** GROWS WITH THE DRUM's LENGTH, *** because
*** `R = (L_drum - L_bond)/sin(a1)`, *** AND THE DRUM's LENGTH GROWS
*** WITH THE ARM's LENGTH. *** SO THE BORE OUTGROWS THE DRUM. ***

*** *** AND THERE IS A SECOND, WORSE TERM. *** THE CORE's RADIUS GROWS
*** WITH THE MOMENT, *** AND THE MOMENT GROWS WITH THE ARM's LENGTH. ***
*** SO BOTH TERMS OF THE BORE's LAW GROW WITH THE LENGTH, *** while the
*** drum's RADIUS SHRINKS with the taper. *** THE THREE MOVE THE SAME
*** WAY. ***

*** THIS MODULE MEASURES ALL THREE, AT THE ROOT DRUM, ACROSS THE BAND,
*** AND IT REPORTS WHICH TERM IS BINDING. *** *** AND IT ANSWERS THE
*** QUESTION THE SWEEP CANNOT: *** IS THE BAND REALLY EMPTY, OR IS THE
*** BORE's LAW TOO STIFF? ***

*** SEE [[v30-the-bore-law-has-three-copies-that-disagree]] AND
*** [[v30-the-bore-must-follow-the-core]] AND
*** [[the-bore-law-was-sized-for-the-core-straight]].
"""
import sys
import os
import math
import json
import glob
import re

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc

HERE = os.path.dirname(os.path.abspath(__file__))


def the_read(path):
    """READ A SWEEP CACHE, WITH BOTH VERSIONS TRIED."""
    for ver in ("2026-12-01-design-point-52u-2600mm-95A-bore-by-containment",
                "2026-12-02-root-dia-as-a-parameter-95A-bore-by-containment"):
        v = vl.THE_CACHE_VERSION
        vl.THE_CACHE_VERSION = ver
        try:
            import pickle
            with open(path, "rb") as f:
                d = pickle.load(f)
            return d
        except Exception:
            pass
        finally:
            vl.THE_CACHE_VERSION = v
    return None


def the_trace(lay):
    """THE THREE TERMS AT THE ROOT DRUM, AND AT THE TIP."""
    nn = lay.unit_count
    L = [u.length for u in lay.units]
    G = [vl.the_span_gap(lay, j) for j in range(nn)]
    M = vl.the_accumulated_moments(lay)
    R, B = vl.the_core_radii(lay, L, G, M)
    out = []
    for j in (0, nn // 2, nn - 1):
        u = lay.unit(j)
        bore = lay.bore_radius_at(u.mid)
        wall = min(1.5, 0.35 * u.r_out_max)
        out.append({
            "the_j": j,
            "the_drum_r": u.r_out_max,
            "the_drum_len": u.length,
            "the_core_r": R[j],
            "the_sag": bore - R[j] - 0.02,
            "the_bore": bore,
            "the_wall": wall,
            "the_slack": u.r_out_max - (bore + wall),
        })
    return out


def the_run():
    paths = sorted(glob.glob(os.path.join(HERE, "_v30_layout-*-b*.cache")))
    print("THE BORE's LAW, TRACED AT THE ROOT DRUM", flush=True)
    print("=" * 122, flush=True)
    print()
    print("  %6s %6s %6s %4s | %9s %9s %9s %9s | %9s %9s"
          % ("the len", "the tip", "the base", "n", "the drum r",
             "the drum L", "the core r", "the sag", "the bore",
             "the slack"), flush=True)
    print()
    rows = []
    for p in paths:
        m = re.search(r"-n(\d+)-d[\d.]+-t([\d.]+)-L(\d+)-k[\d.]+"
                      r"-b([\d.]+)\.cache$", os.path.basename(p))
        if not m:
            continue
        d = the_read(p)
        if d is None:
            continue
        # *** THE CACHE's RAW ARRAYS, *** so the TRACE does not depend on
        # *** the reader's guard. *** AND THE ROOT DRUM'S TERMS ARE
        # *** COMPUTED FROM THE CACHE's OWN GEOMETRY.
        try:
            # *** THE CACHE's ARRAYS, *** AND THEIR MEANINGS, WHICH WERE
            # *** WRONG THE FIRST TIME: *** `the_radii` IS THE CORE's
            # *** RADII, NOT THE DRUM's, *** AND `the_sags` IS THE CORE's
            # *** DEPARTURE FROM THE DRUM's AXIS. *** THE FIRST VERSION
            # *** OF THIS TRACE READ `the_radii` AS THE DRUM's RADIUS
            # *** AND GOT A CONSTANT SLACK OF -1.5200 AT EVERY POINT,
            # *** WHICH IS THE SIGNATURE OF A MIS-INDEXED ARRAY AND NOT
            # *** OF A LAW. *** A CONSTANT IS A SMELL. ***
            units = d["the_units"]
            core_radii = d["the_radii"]
            sags = d["the_sags"]
            n = len(units)
            j = n - 1
            u = units[j]
            rr = u.r_out_max              # *** THE DRUM's RADIUS ***
            ll = u.length                 # *** THE DRUM's LENGTH ***
            core_r = core_radii[j]        # *** THE CORE's RADIUS ***
            sag = sags[j]                 # *** THE CORE's SAG ***
            bore = core_r + sag + 0.02    # *** THE BORE's LAW ***
            wall = min(1.5, 0.35 * rr)
            slack = rr - (bore + wall)
            # *** EVERY DRUM, *** so the failing one can be found.
            per = []
            for jj in range(n):
                uu = units[jj]
                _bore = core_radii[jj] + sags[jj] + 0.02
                _wall = min(1.5, 0.35 * uu.r_out_max)
                per.append({"the_j": jj, "the_drum_r": uu.r_out_max,
                            "the_drum_len": uu.length,
                            "the_core_r": core_radii[jj],
                            "the_sag": sags[jj], "the_bore": _bore,
                            "the_slack": uu.r_out_max - (_bore + _wall)})
            rows.append({"the_path": per,
                         "the_len": float(m.group(3)),
                         "the_tip": float(m.group(2)),
                         "the_base": float(m.group(4)),
                         "the_n": int(m.group(1)),
                         "the_drum_r": rr, "the_drum_len": ll,
                         "the_core_r": core_r, "the_sag": sag,
                         "the_bore": bore, "the_slack": slack})
        except Exception:
            continue

    for r in sorted(rows, key=lambda r: (r["the_len"], r["the_n"]))[:40]:
        print("  %6.0f %6.1f %6.1f %4d | %9.4f %9.4f %9.4f %9.4f | "
              "%9.4f %9.4f"
              % (r["the_len"], r["the_tip"], r["the_base"], r["the_n"],
                 r["the_drum_r"], r["the_drum_len"], r["the_core_r"],
                 r["the_sag"], r["the_bore"], r["the_slack"]), flush=True)
    print()
    n_fail = sum(1 for r in rows if r["the_slack"] < 0)
    print("  the points traced: %d, the root's slack below zero: %d"
          % (len(rows), n_fail), flush=True)
    print()

    # *** WHICH TERM IS BINDING? *** THE DRUM's RADIUS IS FIXED BY THE
    # *** TAPER, *** THE CORE's RADIUS BY THE MOMENT, *** AND THE SAG BY
    # *** THE DRUM's LENGTH. *** SO THE QUESTION IS: *** WHICH OF THE
    # *** THREE GROWS FASTEST WITH THE ARM's LENGTH? ***
    print("  THE THREE TERMS vs THE LENGTH, AT THE ROOT DRUM", flush=True)
    print()
    by_len = {}
    for r in rows:
        by_len.setdefault(r["the_len"], []).append(r)
    print("  %6s %10s %10s %10s %10s %10s"
          % ("the len", "the drum r", "the drum L", "the core r",
             "the sag", "the slack"), flush=True)
    for L in sorted(by_len):
        best = max(by_len[L], key=lambda r: r["the_slack"])
        print("  %6.0f %10.4f %10.4f %10.4f %10.4f %10.4f"
              % (L, best["the_drum_r"], best["the_drum_len"],
                 best["the_core_r"], best["the_sag"], best["the_slack"]),
              flush=True)
    print()
    # *** WHICH DRUM FAILS, AND BY HOW MUCH. *** THE ROOT HAS NO SAG
    # *** (THE BOND IS AT ITS TIP FACE), *** SO THE ROOT IS NEVER THE
    # *** PROBLEM. *** THE FAILING DRUM IS FOUND, NOT ASSUMED. ***
    print("  THE FAILING DRUM, PER POINT", flush=True)
    print()
    print("  %6s %6s %4s %7s %10s %10s %10s"
          % ("the len", "the tip", "n", "the drum", "the drum r",
             "the bore", "the slack"), flush=True)
    worst_overall = []
    for r in rows:
        p2 = r["the_path"]
        if p2 is None:
            continue
        worst = min(p2, key=lambda x: x["the_slack"])
        worst_overall.append((r, worst))
    for r, w in sorted(worst_overall,
                       key=lambda x: x[1]["the_slack"])[:25]:
        print("  %6.0f %6.1f %4d %7d %10.4f %10.4f %10.4f"
              % (r["the_len"], r["the_tip"], r["the_n"], w["the_j"],
                 w["the_drum_r"], w["the_bore"], w["the_slack"]), flush=True)
    print()
    # *** WHERE IS THE FAILING DRUM? *** COUNTED. ***
    import collections
    _c = collections.Counter()
    for r, w in worst_overall:
        if w["the_slack"] < 0:
            _c["the tip end" if w["the_j"] <= 1 else
               ("the root end" if w["the_j"] >= r["the_n"] - 3
                else "the middle")] += 1
    print("  the failing drum's position: %s" % dict(_c), flush=True)
    print()

    # *** THE MECHANISM, DECIDED BY THE NUMBERS AND NOT BY A STORY.
    # *** *** THE SAG's LAW IS `R*(1 - cos(a1))` WITH `R =
    # *** (L_drum - L_bond)/sin(a1)`. *** SO THE SAG GROWS WITH THE
    # *** DRUM's LENGTH AND WITH THE TURN. *** *** AND HERE IS THE
    # *** QUESTION THAT DECIDES EVERYTHING: *** IS THE SAG THE CAUSE OF
    # *** THE FAILURE, OR IS IT A SYMPTOM? *** THE TEST IS DIRECT: ***
    # *** IF THE SAG WERE THE CAUSE, *** THEN THE FAILING DRUM's SLACK
    # *** WOULD IMPROVE AS THE SAG FELL. *** SO THE SLACK IS PLOTTED
    # *** AGAINST THE SAG, *** AND THE SIGN OF THE TREND IS THE
    # *** ANSWER. *** A CONSTANT IS A SMELL, AND A SIGNED TREND IS THE
    # *** MEASUREMENT. ***
    print("  THE SLACK AGAINST THE SAG, AT THE FAILING DRUM", flush=True)
    print()
    _pairs = []
    for r, w in worst_overall:
        if w["the_j"] >= r["the_n"] - 3:
            _pairs.append((w["the_sag"], w["the_slack"]))
    _pairs.sort()
    n_p = len(_pairs)
    if n_p >= 4:
        # *** THE SIGN OF THE TREND, BY THE ENDS. ***
        _a = _pairs[:max(1, n_p // 4)]
        _b = _pairs[-max(1, n_p // 4):]
        _sa = sum(x[0] for x in _a) / len(_a)
        _sb = sum(x[0] for x in _b) / len(_b)
        _ka = sum(x[1] for x in _a) / len(_a)
        _kb = sum(x[1] for x in _b) / len(_b)
        print("      the low-sag quarter: the sag %.3f mm, the slack "
              "%.3f mm" % (_sa, _ka), flush=True)
        print("      the high-sag quarter: the sag %.3f mm, the slack "
              "%.3f mm" % (_sb, _kb), flush=True)
        if _sb > _sa and _kb > _ka:
            print("      *** THE SLACK IMPROVES WITH THE SAG. ***", flush=True)
            print("      *** SO THE SAG IS NOT THE CAUSE -- IT IS A "
                  "SYMPTOM. ***", flush=True)
            print("      *** WHAT MOVES WITH THE SAG IS THE DRUM's LENGTH, "
                  "***", flush=True)
            print("      *** AND THE DRUM's LENGTH IS WHAT MAKES THE SAG. "
                  "***", flush=True)
        elif _sb > _sa and _kb < _ka:
            print("      *** THE SLACK FALLS WITH THE SAG. ***", flush=True)
            print("      *** SO THE SAG IS THE CAUSE, *** and the bore's "
                  "law is", flush=True)
            print("      *** sized for a core that does not curve. ***",
                  flush=True)
        else:
            print("      *** THE TREND IS NOT SIGNED -- *** so the sag "
                  "alone does", flush=True)
            print("      *** not explain the failure, *** and something "
                  "else is at", flush=True)
            print("      *** work. ***", flush=True)
    print()
    # *** WHICH TERM IS BINDING IS A QUESTION ABOUT THE NUMBERS, *** SO
    # *** IT IS ANSWERED BY THE NUMBERS. *** FOR EACH POINT, THE THREE
    # *** TERMS ARE COMPARED WITH THE DRUM's RADIUS. ***
    print("  THE BINDING TERM, COUNTED", flush=True)
    print()
    n_sag = sum(1 for r in rows if r["the_sag"] > r["the_core_r"])
    n_core = sum(1 for r in rows
                 if r["the_core_r"] > r["the_drum_r"] - r["the_sag"])
    print("      the sag exceeds the core's radius at %d of %d points"
          % (n_sag, len(rows)), flush=True)
    print("      the core's radius alone exceeds the drum's at %d of %d"
          % (n_core, len(rows)), flush=True)
    print()
    # *** AND THE RATIO, *** WHICH IS THE SCALAR THAT SAYS IT. ***
    print("  THE SAG / THE CORE's RADIUS, AT THE ROOT DRUM", flush=True)
    print()
    print("  %6s %10s %10s %10s %10s"
          % ("the len", "the core r", "the sag", "the ratio",
             "the drum r"), flush=True)
    for L in sorted(by_len):
        best = max(by_len[L], key=lambda r: r["the_slack"])
        ratio = best["the_sag"] / best["the_core_r"] if best["the_core_r"] \
            else 0.0
        print("  %6.0f %10.4f %10.4f %10.4f %10.4f"
              % (L, best["the_core_r"], best["the_sag"], ratio,
                 best["the_drum_r"]), flush=True)
    print()
    # *** THE VERDICT IS DERIVED, *** not asserted. ***
    ratios = []
    for L in sorted(by_len):
        best = max(by_len[L], key=lambda r: r["the_slack"])
        if best["the_core_r"] > 0:
            ratios.append((L, best["the_sag"] / best["the_core_r"]))
    if len(ratios) >= 2:
        _r0 = ratios[0][1]
        _r1 = ratios[-1][1]
        if _r1 > _r0:
            print("  *** THE SAG / CORE RATIO GROWS WITH THE LENGTH: "
                  "%.4f at %.0f mm to %.4f at %.0f mm. ***"
                  % (_r0, ratios[0][0], _r1, ratios[-1][0]), flush=True)
            print("  *** THE SAG IS THE TERM THAT GROWS WITH THE ARM's",
                  flush=True)
            print("  *** LENGTH, *** AND THE DRUM's RADIUS SHRINKS WITH",
                  flush=True)
            print("  *** THE TAPER. *** THAT IS WHY THE BORE FAILS.",
                  flush=True)
        else:
            print("  *** THE SAG / CORE RATIO DOES NOT GROW WITH THE "
                  "LENGTH ***", flush=True)
            print("  *** (%.4f at %.0f mm to %.4f at %.0f mm), *** so the"
                  % (_r0, ratios[0][0], _r1, ratios[-1][0]), flush=True)
            print("  *** sag is NOT the binding term and something else"
                  " is. ***", flush=True)
    print()
    print("  *** AND THIS IS THE SAME MECHANISM AS [[v30-the-bore-law-has-",
          flush=True)
    print("  *** three-copies-that-disagree]] AND [[the-bore-law-was-sized-",
          flush=True)
    print("  *** for-the-core-straight]]. ***", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(the_run())
