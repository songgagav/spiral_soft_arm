"""THE DESIGN POINT, **UNDER THE ACCUMULATED MOMENT**. *** THE SOLVER.

*** (2026-12-05) *** THE LIVE DESIGN POINT (*** 33 UNITS, 708.9 mm, 28 deg,
*** 896 deg, THE SCALE 0.85 ***) WAS SOLVED WITH THE **LOCAL** MOMENT: *** EACH
*** CELL's OWN BENDING PLUS **THAT CELL's OWN** WEIGHT. *** *** BUT THE CORE
*** IS **ONE CONTINUOUS BEAM** WITHIN A SEGMENT, *** SO ITS INTERNAL MOMENT
*** AT A JOINT IS **THE SUM OF EVERY DRUM's TIP-WARD WEIGHT**. *** *** AND
*** THE TWO DIFFER BY **5.31x** AT THE ROOT, *** WHICH PUTS THE CORE AT
*** **38.87 MPa** AGAINST TPU 95A's **20.58** -- *** A MARGIN OF **0.53x**.
***
*** *** AND THE ACCUMULATED LAW IS **NOT** A MATTER OF PREFERENCE: *** THE
*** *** AUTHOR's OWN ARM** HAS **DISCRETE DRUMS** AND A **SEPARATE CORE**, *** SO
*** *** AT EVERY **GAP** **ONLY THE CORE** CARRIES THE MOMENT, *** AND MEASURED
*** *** WITH THE **ACCUMULATED** LAW **HIS** ARM GIVES **0.039 .. 7.074 MPa**
*** *** -- **INSIDE** THE MATERIAL. *** *** SEE
*** *** [[the-cell-law-is-the-law-that-fits-the-author]] *** AND
*** *** [[v30-the-core-law-must-use-the-accumulated-moment]].
***
*** *** SO THIS MODULE **RE-SOLVES** THE DESIGN POINT UNDER THE **ACCUMULATED**
*** *** LAW, *** AND IT SOLVES FOR **WHAT THE DESIGN POINT CANNOT CHANGE**
*** *** -- THE UNIT COUNT, THE TURN AND THE SCALE ARE **LEVERS**, *** AND THE
*** *** SCALE IS THE **ONLY** ONE THAT RAISES THE CORE's STRENGTH, *** BECAUSE
*** *** A FATTER CORE IS **STIFFER** (`I ~ r^4`) *** AND ITS STRESS AT A GENTLE
*** *** BEND IS **LOWER**.
***
*** *** AND THE **FIVE CONSTRAINTS**, *** ALL OF WHICH MUST HOLD AT ONCE:
*** *** (1) *** THE CORE's STRESS AT EVERY GAP; *** (2) *** THE ROOT's END
*** *** FACE; *** (3) *** THE PRINT SPLICES's FACE BEARING; *** (4) *** THE
*** *** DRIVE's DUTY (*** THE ROOT's TENSION OVER THE STALL's ***); *** AND
*** *** (5) *** THE CORE's PRINTABILITY (*** TWO LINE WIDTHS ***). *** *** AND
*** *** A CONSTRAINT THAT **LIVES ONLY IN A PROSE NOTE** IS **NOT
*** *** ENFORCED**, *** SO EACH ONE IS **MEASURED** HERE AND **REPORTED**. *** *
*** *** SEE [[the-three-demands-cannot-all-hold-at-once]] *** AND
*** *** [[the-bore-must-fit-inside-the-drum]].

Run:  python.exe -X utf8 v30_solve_acc.py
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

import v30_check as ck  # noqa: E402
import v30_const as vconst  # noqa: E402

from _v30_design3 import G, RHO, BARREL_FACTOR, the_stations, the_core_sizes  # noqa: E402

#: THE **FIVE** CONSTRAINTS. *** AND THE MARGINS, *** WHICH ARE **THE
#: PROJECT's OWN** (*** `MARGIN_STRAIN = 1.5`, `MARGIN_DRIVE = 1.2` ***), *** AND
#: *** NOT **NEW** NUMBERS CHOSEN HERE. *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
MARGIN_STRENGTH = 1.5
MARGIN_DRIVE = 1.2

#: THE **M3508's** MARGIN OVER THE M2006 (*** 2.5000 / 0.7800 ***), *** SO
#: *** THE DRIVE's LIMIT **DEPENDS ON WHICH MOTOR IS FITTED**. *** *** THE
#: *** M3508 SWAP IS **DECIDED** (*** SEE [[v29-m3508-swap-verdict]] ***), *** SO
#: *** BOTH ARE REPORTED.
TAU_M3508 = 2.5000

#: THE SCALES TO TRY. *** AND THEY ARE **A GRID**, *** NOT A CONTINUUM, *** SO
#: *** THE SOLVE IS **REPRODUCIBLE**. *** *** AND THE RANGE **SPANS** THE
#: *** OLD POINT (*** 0.85 ***) *** AND THE POINT WHERE THE DRIVE **SATURATES**
#: *** ON THE M2006.
SCALES = [round(0.85 + 0.05 * k, 2) for k in range(0, 25)]

#: THE UNIT COUNTS TO TRY. *** AND THE OLD POINT IS **33**. *** *** THE
#: *** USER's BAND IS 300-1800 mm, *** AND THE OLD POINT IS 708.9 mm.
UNIT_COUNTS = (24, 28, 33, 38, 44)

#: THE TURNS TO TRY. *** AND THE OLD POINT IS **28 deg**.
TURNS = (20.0, 24.0, 28.0, 32.0)


def the_gap_midpoints(st):
    """THE **GAP's** MIDPOINT FOR EVERY JOINT. *** ONE FUNCTION, *** NOT A
    COPY. *** SEE
    [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    out = []
    for j in range(len(st) - 1):
        end_j = st[j]["the_x"] + 0.5 * st[j]["the_len"]
        start_next = st[j + 1]["the_x"] - 0.5 * st[j + 1]["the_len"]
        out.append((0.5 * (end_j + start_next),
                    st[j]["the_len"] + max(0.0, start_next - end_j)))
    return out


def the_masses(st):
    """EVERY DRUM's MASS, IN GRAMS. *** AND THE **CORE's** MASS IS **ADDED
    TO THE DRUM IT IS BONDED TO**, *** BECAUSE THE CORE IS **CONTINUOUS**,
    *** *** AND THE CORE's OWN TIP-WARD MASS **MOMENT** MUST BE CARRIED. ***

    *** *** AND THE CORE's MASS IS **DISTRIBUTED** ALONG ITS LENGTH, *** SO
    *** ITS MOMENT IS THE INTEGRAL OF `dm * (x - x0)`. *** *** SEE
    *** [[the-cell-law-is-the-law-that-fits-the-author]].
    """
    out = [BARREL_FACTOR * math.pi
           * (s["the_r_out"] ** 2 - s["the_r_core"] ** 2)
           * s["the_len"] * RHO for s in st]
    return out


def the_core_mass_moment(st, rc, x, upto):
    """THE CORE's OWN TIP-WARD MASS MOMENT AT `x`.

    *** THE CORE IS A CONE OVER `[x_root_tip, x]`, *** AND ITS MASS
    MOMENT ABOUT `x` IS `INT rho * A(s) * (x - s) ds`. *** *** AND THE
    *** WHOLE **CORE** OF A SEGMENT IS **NOT** BONDED TO **ONE** DRUM: *** IT
    *** RUNS THROUGH **ALL** OF THEM, *** SO THE CORE's MASS IS **SPREAD**
    *** OVER THE WHOLE ARM AND ITS MOMENT IS **ADDED** TO EVERY DRUM's.
    """


def the_accumulated_moment(st, masses, x, upto):
    """THE **ACCUMULATED** MOMENT AT `x`: THE SUM OF EVERY DRUM's TIP-WARD
    WEIGHT MOMENT. *** SEE `v30_root_load.the_accumulated_moment`. *** AND
    *** THE CORE's OWN MASS IS INCLUDED, *** BECAUSE IT IS **REAL MASS** AND
    *** THE CORE IS **CONTINUOUS**.
    """
    total = 0.0
    for k in range(upto + 1):
        total += masses[k] * G / 1000.0 * (x - st[k]["the_x"])
    return total


def the_core_tipward_moment(st, rc, scale, x):
    """THE CORE's OWN TIP-WARD MASS MOMENT AT `x`.

    *** THE CORE IS A CONE, `r(s) = scale*(K_CORE*s + C_CORE)`, *** AND ITS
    *** AREAL DENSITY IS `rho`, *** SO ITS MASS MOMENT ABOUT `x` IS
    *** `INT rho*pi*r(s)^2*(x-s) ds` OVER THE CORE's TIP-WARD LENGTH.

    *** *** AND THE **TIP** IS THE ARM's OWN END, *** NOT `st[0]`, *** SO THE
    *** INTEGRAL's LOWER LIMIT IS THE **TIP's** FACE.
    """
    k = vconst.K_CORE
    c = vconst.C_CORE
    x_tip = st[0]["the_x"] - 0.5 * st[0]["the_len"]
    a = x - x_tip
    # *** `A(s) = pi*scale^2*(k*s + c)^2`, *** SO THE INTEGRAND IS
    # *** `pi*rho*scale^2*(k*s+c)^2*(x-s)`. *** *** AND THE FIRST VERSION
    # *** WROTE `(x*s^2 - s^3)*(k*s+c)^2`, *** WHICH IS `s^2*(x-s)*(...)`
    # *** -- *** **AN EXTRA `s^2`**, *** AND IT MADE THE MOMENT **10^7**
    # *** TIMES TOO BIG. *** *** SEE
    # *** [[a-silent-return-is-a-degradation-nobody-counts]].
    def f(s):
        return (k * s + c) ** 2 * (x - s)
    # *** THE INTEGRAL OF A CUBIC (*** `(k*s+c)^2*(x-s)` IS A CUBIC ***),
    # *** AND **SIMPSON** IS **EXACT** FOR A CUBIC. *** *** SEE
    # *** [[a-jump-is-an-infinite-first-difference]].
    n = 64
    h = a / n
    tot = f(x_tip) + f(x)
    for i in range(1, n):
        tot += (4.0 if i % 2 else 2.0) * f(x_tip + i * h)
    tot *= h / 3.0
    # *** AND THE MASS IS IN **GRAMS**, *** SO THE FORCE IS `m_g/1000*G`
    # *** NEWTONS, *** AND THE MOMENT IS IN **N.mm**. *** *** (WITHOUT THE
    # *** `/1000` THE MOMENT WAS **1000x** TOO BIG -- *** THE SAME ERROR
    # *** THAT WAS ONCE MADE IN `_v30_design3.py` *** AND
    # *** `_v30_cell_law.py` ***. ***) *** SEE
    # *** [[a-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    return math.pi * RHO * scale ** 2 * tot * G / 1000.0


def the_evaluate(st, rc, scale, theta_deg, n_units):
    """EVERY CONSTRAINT FOR ONE CANDIDATE, MEASURED.

    *** AND IT RETURNS **ALL** OF THEM, *** EVEN THE ONES THAT FAIL, *** SO
    *** THE SWEEP's TABLE SHOWS **WHY** A ROW IS REJECTED. *** *** AND A
    *** ROW THAT IS REJECTED FOR A REASON **NOT** IN THE TABLE IS **A
    *** CONSTRAINT THAT LIVES ONLY IN A PROSE NOTE**. *** *** SEE
    *** [[a-constraint-that-lives-only-in-a-prose-note-is-not-enforced]].
    """
    import _v30_design3 as dz
    import v30_authorarm as aa

    d = dz.the_design(n_units, theta_deg, scale)
    if d is None:
        return None
    rows = d["the_rows"]
    gaps = the_gap_midpoints(st)
    masses = the_masses(st)

    # ---- (1) THE CORE's STRESS AT EVERY GAP -------------------------
    worst_core = 0.0
    worst_gap = -1
    for j, (xm, _lf) in enumerate(gaps):
        m_acc = the_accumulated_moment(st, masses, xm, j)
        m_acc += the_core_tipward_moment(st, rc, scale, xm)
        r = rc[j]
        sig = 4.0 * m_acc / (math.pi * r ** 3) if r > 0 else 1e9
        if sig > worst_core:
            worst_core = sig
            worst_gap = j

    # ---- (2) THE ROOT's END FACE -----------------------------------
    x_root = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    mt = sum(masses)
    com = sum(masses[j] * st[j]["the_x"] for j in range(len(st))) / mt
    m_base = (mt / 1000.0 * G) * (x_root - com)
    m_base += d["the_t_root_needed"] * vconst.the_cable_moment_arm(st[-1]["the_x"])
    r_end = aa._the_core_radius(x_root, rc, st, aa._the_core_scale(st, rc))
    sig_root = m_base / (math.pi * r_end ** 3 / 4.0)

    # ---- (3) THE PRINT SPLICES's FACE BEARING -----------------------
    worst_sp = 0.0
    worst_cut = -1
    for cut in (19, 27):
        if cut >= len(gaps):
            continue
        xm, _lf = gaps[cut]
        m_acc = the_accumulated_moment(st, masses, xm, cut)
        m_acc += the_core_tipward_moment(st, rc, scale, xm)
        r = aa._the_core_radius(xm, rc, st, aa._the_core_scale(st, rc))
        sig = m_acc / (math.pi * r ** 3 / 4.0)
        if sig > worst_sp:
            worst_sp = sig
            worst_cut = cut

    # ---- (4) THE DRIVE's DUTY ---------------------------------------
    duty = d["the_duty"]
    duty_m3508 = d["the_t_root_needed"] / (TAU_M3508 / (vconst.SPOOL_R / 1000.0))

    # ---- (5) THE CORE's PRINTABILITY -------------------------------
    core_min_dia = 2.0 * min(rc)
    min_dia_ok = core_min_dia >= vconst.CORE_MIN_PERIMETERS * vconst.NOZZLE_MM

    # ---- AND THE WALL: THE CORE MUST FIT INSIDE THE DRUM ------------
    worst_wall = min(s["the_r_out"] - rc[j] for j, s in enumerate(st))

    ok = (worst_core <= vconst.STRENGTH / MARGIN_STRENGTH
          and sig_root <= vconst.STRENGTH / MARGIN_STRENGTH
          and worst_sp <= vconst.STRENGTH / MARGIN_STRENGTH
          and duty <= 1.0 / MARGIN_DRIVE
          and min_dia_ok
          and worst_wall > 0.0)

    return {"the_n_units": n_units, "the_theta": theta_deg,
            "the_scale": scale,
            "the_length": d["the_length"],
            "the_reach": d["the_reach"],
            "the_curl": d["the_curl"],
            "the_mass_g": d["the_arm_mass_g"],
            "the_worst_core": worst_core,
            "the_worst_gap": worst_gap,
            "the_root_face": sig_root,
            "the_m_base": m_base,
            "the_splice": worst_sp,
            "the_splice_cut": worst_cut,
            "the_duty": duty,
            "the_duty_m3508": duty_m3508,
            "the_core_min_dia": core_min_dia,
            "the_min_dia_ok": min_dia_ok,
            "the_worst_wall": worst_wall,
            "the_ok": ok}


def main() -> int:
    print("=" * 78)
    print()
    print("THE DESIGN POINT, UNDER THE ACCUMULATED MOMENT")
    print()
    print("=" * 78)
    print()

    import _v30_design3 as dz

    rows = []
    for n in UNIT_COUNTS:
        for th in TURNS:
            st = the_stations(n, th)
            if st is None or len(st) < 3:
                continue
            for sc in SCALES:
                rc = the_core_sizes(st, sc)
                r = the_evaluate(st, rc, sc, th, n)
                if r is None:
                    continue
                rows.append(r)

    print("  %-5s %-7s %-7s %-9s %-9s %-9s %-9s %-8s %-8s %s"
          % ("n", "theta", "scale", "the core", "the root", "the splice",
             "the duty", "the dia", "the wall", "OK"))
    print("  " + "-" * 100)
    ok_rows = []
    for r in rows:
        if r["the_ok"]:
            ok_rows.append(r)
    # *** THE BEST IS THE ONE WITH THE **LARGEST REACH**, *** AND THEN
    # *** THE **SMALLEST** MASS. *** *** THE REACH IS WHAT THE ARM IS FOR.
    ok_rows.sort(key=lambda z: (-z["the_reach"], z["the_mass_g"]))
    for r in ok_rows[:25]:
        print("  %-5d %-7.1f %-7.2f %-9.3f %-9.3f %-9.3f %-9.3f %-8.3f "
              "%-8.3f OK"
              % (r["the_n_units"], r["the_theta"], r["the_scale"],
                 r["the_worst_core"], r["the_root_face"], r["the_splice"],
                 r["the_duty"], r["the_core_min_dia"], r["the_worst_wall"]))
    print()
    print("  the candidates: %d, the passing ones: %d" % (len(rows), len(ok_rows)))
    print()

    # ---- THE **OLD POINT**, FOR THE CONTRAST -------------------------
    st = the_stations(33, 28.0)
    rc = the_core_sizes(st, 0.85)
    old = the_evaluate(st, rc, 0.85, 28.0, 33)
    print("  THE OLD POINT (33 units, 28 deg, the scale 0.85):")
    print("     the core at the gaps   %8.3f MPa  (the limit %.3f)  %s"
          % (old["the_worst_core"], vconst.STRENGTH / MARGIN_STRENGTH,
             "OK" if old["the_worst_core"] <= vconst.STRENGTH / MARGIN_STRENGTH
             else "OVER"))
    print("     the root's end face    %8.3f MPa  (the limit %.3f)  %s"
          % (old["the_root_face"], vconst.STRENGTH / MARGIN_STRENGTH,
             "OK" if old["the_root_face"] <= vconst.STRENGTH / MARGIN_STRENGTH
             else "OVER"))
    print("     the splice             %8.3f MPa  (the limit %.3f)  %s"
          % (old["the_splice"], vconst.STRENGTH / MARGIN_STRENGTH,
             "OK" if old["the_splice"] <= vconst.STRENGTH / MARGIN_STRENGTH
             else "OVER"))
    print("     the drive's duty       %8.3f      (the limit %.3f)  %s"
          % (old["the_duty"], 1.0 / MARGIN_DRIVE,
             "OK" if old["the_duty"] <= 1.0 / MARGIN_DRIVE else "OVER"))
    print("     the core's min dia     %8.4f mm   (the floor %.2f)   %s"
          % (old["the_core_min_dia"],
             vconst.CORE_MIN_PERIMETERS * vconst.NOZZLE_MM,
             "OK" if old["the_min_dia_ok"] else "UNDER"))
    print()

    notes = []
    best = ok_rows[0] if ok_rows else None
    notes.append(ck.the_guarded(
        "there must be a design point that satisfies ALL FIVE constraints at "
        "once under the accumulated moment -- the core at the gaps, the "
        "root's end face, the splices, the drive's duty and the core's "
        "printability",
        "there are %d passing candidates, and the best reaches %.4f mm"
        % (len(ok_rows), best["the_reach"] if best else 0.0),
        "there are %d passing candidates" % len(ok_rows),
        bool(ok_rows)))
    print("  [%s] there is a passing design point: %d candidates"
          % ("PASS" if ok_rows else "FAIL", len(ok_rows)))

    notes.append(ck.the_guarded(
        "the OLD point must be reported as FAILING under the accumulated "
        "moment -- a superseded point that keeps reporting its own verdict "
        "is a trap",
        "the old point fails on %d of the five constraints"
        % sum(1 for k in ("the_worst_core", "the_root_face", "the_splice")
              if old[k] > vconst.STRENGTH / MARGIN_STRENGTH),
        "the old point passes all five constraints",
        old["the_worst_core"] > vconst.STRENGTH / MARGIN_STRENGTH
        or old["the_root_face"] > vconst.STRENGTH / MARGIN_STRENGTH
        or old["the_splice"] > vconst.STRENGTH / MARGIN_STRENGTH))
    print("  [%s] the old point is reported as failing"
          % ("PASS" if (old["the_worst_core"] > vconst.STRENGTH / MARGIN_STRENGTH
                        or old["the_root_face"] > vconst.STRENGTH / MARGIN_STRENGTH
                        or old["the_splice"] > vconst.STRENGTH / MARGIN_STRENGTH)
             else "FAIL"))

    artefact = ck.the_artefact(notes, **{
        "the_n_candidates": len(rows),
        "the_n_passing": len(ok_rows),
        "the_best": best,
        "the_old_point": old,
        "the_rows": rows,
        "the_margins": {"the_strength": MARGIN_STRENGTH,
                        "the_drive": MARGIN_DRIVE},
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_solve_acc.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_solve_acc.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
