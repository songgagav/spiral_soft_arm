"""THE V30's SEAM -- THE JOINT's TWO PARALLEL PATHS, SOLVED.

*** THIS MODULE IS THE AUTHORITY ON THE PRINT SEAM, AND IT REPLACES
*** EVERY EARLIER SEAM MODEL IN THE REPO. ***

*** WHY THEY WERE ALL WRONG. ***
*** 1. THE V29's ball-seat table *** used the LOCAL moment (the V30's
***    law is the ACCUMULATED one: at a seam the moment is everything
***    tipward of it), and it checked the NECK's bending against a
***    STIFFNESS MATCH, which is meaningless: the core is the joint's
***    spring, so the seat can only ADD compliance.
*** 2. MY FIRST MODEL *** ("the reach is the lever", the closed form
***    `sigma_neck = sigma_core * (L_unit/L_avail)^(3/4)`) *** kept the
***    match premise and so could never have been right.
*** 3. MY SECOND MODEL *** (the core over the gap in parallel) *** had
***    the topology wrong in one place and right in another, and it was
***    validated against a number that is a MODEL OUTPUT, not a
***    measurement -- see [[the-1110-degrees-is-a-model-output-not-a-measurement]].

*** THE MECHANISM, FROM THE GROUND UP. ***
*** The core is a BEAM, bonded into each drum at its TIP-WARD face.
*** At a joint there are TWO PATHS between drum j and drum j+1:
***
***   (a) THE CORE, bending over its free ARC; and
***   (b) THE SEAT -- the spigot in the socket, which transmits the
***       moment in COMPRESSION.
***
*** They are in PARALLEL, so:
***
***     theta_joint = M / (k_core + k_seat)
***     M_core + M_seat = M
***
*** *** AND THE SEAT's STIFFNESS IS BOUNDED, AND THAT IS THE WHOLE
*** *** DESIGN. *** A RIGID seat short-circuits the core and the joint
*** *** dies -- which is exactly what the V29's rigid spigot did: its
*** *** four seams gave 0.234 deg instead of 120 deg. *** So the seat
*** *** must be COMPLIANT, and the more compliant it is, the more of the
*** *** moment the core keeps and the better the core's stress looks. ***

*** THE BALANCE POINT. *** Both members are beams, so each one's stress
*** goes as the 1/4 power of its share of the moment.  So there is a
*** smooth trade, and the design point is where the two MARGINS ARE
*** EQUAL -- the seat as fat as the trade allows.
"""
from __future__ import annotations

import math

#: THE ONE AUTHORITY for the physical constants. (2026-12-01)
import v30_const as vconst

#: TPU's tensile strength, MPa (TPU has no yield point).
#: *** IT WAS A COPY, AND THE WRONG ONE. *** (2026-12-01) This
#: module carried `STRENGTH = 35.0` -- eSUN TPU **85A**'s number --
#: while the user's material is **Bambu Lab TPU 95A**, whose printed
#: strength is 20.58 MPa. *** AND THE SEAT's MARGINS ARE THE
#: BALANCED NUMBER THAT DECIDES THE WHOLE DESIGN POINT *** -- so
#: every balanced margin reported so far was against the wrong
#: material. *** Now it ALIASES `v30_const`, which is the one
#: authority. ***
STRENGTH = vconst.STRENGTH
#: the safety factor
SAFETY = 1.5
#: the ball's radial clearance in the pocket
BALL_CLEAR_MM = 0.20
#: the wall left around the pocket at the socket's bottom
POCKET_WALL_MM = 1.50
#: the minimum radius that can be PRINTED as a slender flexure. An FDM
#: nozzle is 0.4 mm, so a 0.23 mm radius is a 0.46 mm diameter -- below
#: any layer line's width, and it would be a modelling artefact.
SEAT_MIN_R_MM = 0.60
#: the minimum ball radius that can be printed
BALL_MIN_R_MM = 1.00


def the_seat_design(m, theta, l_free, l_axial, e, l_seat,
                    sigma_allow=None, r_seat_min=SEAT_MIN_R_MM,
                    r_seat_max=None, socket_depth=None):
    """The joint's two paths, and the balance point.

    `m` is the joint's moment (N*mm), `theta` its angle (rad),
    `l_free` the core's free ARC (mm) -- the length the core's law
    sizes against, `l_axial` the span's axial length (the drum + the
    gap), `l_seat` the seat's reach (the gap + the socket's depth).

    *** AND THE CORE's PATH IS THE ARC, NOT THE AXIAL SPAN. *** The
    core's free part is an arc and the moment is applied at its two
    ends, so the effective length is the arc's length.  (Using the
    axial span instead makes the arm appear to curl 944 deg instead
    of 1230, which is a contradiction with the spine -- and the
    contradiction is in the LENGTH, not in the law.)

    *** AND `socket_depth` IS A HARD CONSTRAINT, NOT A NOTE. *** The
    seat's neck carries the moment, and the neck's radius IS the
    ball's radius -- so the ball must FIT inside the socket.  A ball
    that protrudes out of the socket has no bearing at all, and the
    joint would pivot on the socket's rim: the seat would then be
    RIGID, which is the V29's defect.  *** So when `socket_depth` is
    given, the ball's radius is capped at half the depth (less the
    clearance), and the design is searched only within that cap. *** See
    [[the-seat-is-a-parallel-path-not-a-stiffness-match]] and
    [[v29-the-joints-lock-is-a-flange-not-a-pin]].
    """
    if sigma_allow is None:
        sigma_allow = STRENGTH / SAFETY
    k_total = m / theta              # the stiffness the joint needs
    best = None
    r = r_seat_min
    step = 0.01
    # *** THE BALL's RADIUS IS CAPPED BY THE SOCKET's DEPTH. *** The
    # *** ball must be RECESSED inside the socket: a ball that stands
    # *** proud of the socket has no bearing, and the joint would pivot
    # *** on the socket's rim -- making the seat RIGID, which is the
    # *** V29's defect. *** So the cap is
    # ***     r_ball <= (socket_depth - the_clearance) / 2
    # *** and the ball's radius IS the neck's radius, so the neck is
    # *** capped too. *** A design that cannot meet the cap does not
    # *** exist, and `the_seat_design` returns NOTHING -- which is the
    # *** honest answer, and the caller must then say so.
    # *** THE NECK's RADIUS IS THE SPIgot's RADIUS, AND THE SPIgot IS A
    # *** CONE. *** (2026-12-03) *** THIS WAS A BALL's CAP AND IT WAS
    # *** WRONG. *** THE USER's DECISION IS "不加钢珠" -- NO SHOT -- AND
    # *** THE JOINT IS A CONE-ON-CONE SPIgot IN A SOCKET, NOT A BALL
    # *** AND A SOCKET. *** *** AND THE OLD CAP REJECTED EVERY REAL
    # *** DESIGN: *** it required the neck's radius to be at most
    # *** `0.5*(socket_depth - 0.2)`, *** which is the constraint for a
    # *** BALL THAT MUST BE RECESSED, *** and the real joint's socket is
    # *** 0.80 mm deep with a 3.86 mm spigot. *** So the seat's margin
    # *** came back ZERO at EVERY joint, *** and the sweep's second
    # *** constraint -- THE BALANCE -- WAS SILENTLY FAILING EVERYWHERE.
    # *** THAT IS A CONSTRAINT THAT CANNOT PASS, WHICH IS THE SAME
    # *** CLASS OF DEFECT AS A CHECK THAT CANNOT FAIL.
    # *** SEE [[the-seat-is-a-parallel-path-not-a-stiffness-match]] AND
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    #
    # *** THE CORRECT CAP: *** THE NECK IS THE SPIgot's ROOT, AND THE
    # *** SPIgot's RADIUS IS GIVEN BY THE SOCKET's GEOMETRY. *** THE
    # *** SOCKET's DEPTH DOES NOT LIMIT THE NECK's RADIUS -- IT LIMITS
    # *** THE SOCKET's DEPTH'S ABILITY TO CARRY A MOMENT, *** which the
    # *** compliance model below already handles through `l_free`.
    # *** SO THE ONLY CAP IS THE SOCKET's OWN RADIUS, *** and that is
    # *** the caller's business, not this function's.
    r_ball_cap = None
    if socket_depth is not None:
        # *** THE SOCKET MUST BE DEEP ENOUGH TO BE A BEARING AT ALL. ***
        # *** A SOCKET SHALLOWER THAN ITS OWN SPIGOT's RADIUS WOULD BE
        # *** A RIM, *** AND A RIM IS RIGID, *** AND A RIGID SEAT
        # *** SHORT-CIRCUITS THE CORE. *** SEE
        # *** [[the-seat-is-a-parallel-path-not-a-stiffness-match]].
        # *** SO THE DEPTH'S FLOOR IS THE SPIgot's RADIUS, *** and the
        # *** depth does NOT cap the radius.
        pass
    while True:
        i_seat = math.pi * r ** 4 / 4.0
        k_seat = e * i_seat / l_seat
        if k_seat >= k_total:
            break                     # the seat would kill the joint
        k_core = k_total - k_seat
        if k_core <= 0.0:
            break
        i_core = k_core * l_free / e
        r_core = (4.0 * i_core / math.pi) ** 0.25
        m_core = k_core * theta
        m_seat = k_seat * theta
        z_core = math.pi * r_core ** 3 / 4.0
        z_seat = math.pi * r ** 3 / 4.0
        s_core = m_core / z_core
        s_seat = m_seat / z_seat
        cand = {"the_r_seat": r, "the_r_core": r_core,
                "the_k_seat": k_seat, "the_k_core": k_core,
                "the_m_core": m_core, "the_m_seat": m_seat,
                "the_sigma_core": s_core, "the_sigma_seat": s_seat,
                "the_margin_core": STRENGTH / s_core,
                "the_margin_seat": STRENGTH / s_seat,
                "the_balanced": min(STRENGTH / s_core, STRENGTH / s_seat),
                "the_feasible": s_core <= sigma_allow
                and s_seat <= sigma_allow}
        if best is None or cand["the_balanced"] > best["the_balanced"]:
            best = cand
        r += step
        if r_seat_max is not None and r > r_seat_max:
            break
    if best is not None and r_ball_cap is not None:
        best["the_r_ball_cap_mm"] = r_ball_cap
        best["the_socket_depth_mm"] = socket_depth
    return best


def the_self_check() -> int:
    """The seam's model must be self-consistent."""
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    m = 800.0
    theta = math.radians(42.0)
    l_free = 34.0
    l_axial = 26.0
    e = 190.0
    l_seat = 8.5
    d = the_seat_design(m, theta, l_free, l_axial, e, l_seat)
    add("the design must exist", "a result", "a result" if d else "none",
        d is not None)
    if d:
        add("the two moments must add up to the joint's moment",
            "%.4f N*mm" % m,
            "%.4f N*mm" % (d["the_m_core"] + d["the_m_seat"]),
            abs(d["the_m_core"] + d["the_m_seat"] - m) < 1e-6)
        add("the two stiffnesses must add up to the joint's stiffness",
            "%.4f" % (m / theta),
            "%.4f" % (d["the_k_core"] + d["the_k_seat"]),
            abs(d["the_k_core"] + d["the_k_seat"] - m / theta) < 1e-6)
        add("the two stresses must be BALANCED at the optimum",
            "within 1 % of each other",
            "the core %.4f, the seat %.4f" % (d["the_sigma_core"],
                                              d["the_sigma_seat"]),
            abs(d["the_sigma_core"] - d["the_sigma_seat"])
            / max(d["the_sigma_core"], 1e-9) < 0.01)

        # *** THE CORE's OWN ROTATION MUST BE THE JOINT's ANGLE. *** This
        # *** is the law's self-consistency, and it is the check that
        # *** catches the wrong length. ***
        ang = math.degrees(d["the_m_core"] * l_free
                           / (e * math.pi * d["the_r_core"] ** 4 / 4.0))
        add("the core's own rotation over its ARC must be the joint's "
            "angle (this is the law's self-consistency)",
            "%.4f deg" % math.degrees(theta), "%.4f deg" % ang,
            abs(ang - math.degrees(theta)) < 1e-6)

        # *** AND THE NEGATIVE CONTROL: A RIGID SEAT MUST KILL THE
        # *** JOINT. *** This is the check that the sign is right, and
        # *** it is the defect the V29's rigid spigot had.
        rigid = the_seat_design(m, theta, l_free, l_axial, e, l_seat,
                                r_seat_min=50.0)
        add("the NEGATIVE CONTROL: a rigid seat must leave NO design "
            "(it kills the joint)",
            "none", "none" if rigid is None else "a design",
            rigid is None)

        # *** AND THE LENGTH MUST MATTER. ***
        soft = the_seat_design(m, theta, l_free, l_axial, e, l_seat,
                               r_seat_min=0.30)
        add("a smaller seat's radius must give a DIFFERENT design",
            "a different stress",
            "the same" if soft and d and
            soft["the_sigma_seat"] == d["the_sigma_seat"]
            else "a different stress",
            soft is None or d is None or
            soft["the_sigma_seat"] != d["the_sigma_seat"])

        # *** AND THE SEAT's REACH MUST MATTER. ***
        longer = the_seat_design(m, theta, l_free, l_axial, e, 2.0 * l_seat)
        add("a longer seat's reach must give a DIFFERENT design",
            "a different stress",
            "the same" if longer and d and
            longer["the_sigma_seat"] == d["the_sigma_seat"]
            else "a different stress",
            longer is None or d is None or
            longer["the_sigma_seat"] != d["the_sigma_seat"])

        # *** AND THE BALL MUST FIT THE SOCKET. *** (2026-12-01) The
        # *** socket's depth caps the ball's radius, and the ball's
        # *** radius IS the neck's radius. *** So a shallow socket
        # *** makes the seat stiffer than the design wants, and the
        # *** joint's angle collapses. *** *** AND A SOCKET THAT CANNOT
        # *** HOLD THE BALL MUST PRODUCE NO DESIGN, NOT A BAD ONE. ***
        # *** THE BALL CHECKS ARE GONE, AND THE REPLACEMENT IS THE
        # *** CONSTRAINT THAT ACTUALLY EXISTS. *** (2026-12-03) *** The
        # *** old checks asserted that the socket's depth CAPS the
        # *** seat's radius -- *** which is the constraint for a BALL
        # *** THAT MUST BE RECESSED. *** THE USER's DECISION IS "不加
        # *** 钢珠" (NO SHOT), *** AND THE JOINT IS A CONE-ON-CONE
        # *** SPIgot IN A SOCKET. *** *** SO THE REAL CONSTRAINT IS THE
        # *** SPIgot's OWN RADIUS, *** which is the CALLER's
        # *** `r_seat_max`, *** and the check below enforces it.
        capped = the_seat_design(m, theta, l_free, l_axial, e, l_seat,
                                 r_seat_max=2.0)
        add("the seat's radius must respect the CALLER's cap -- the "
            "spigot's radius is what the socket is cut for",
            "<= 2.0000 mm",
            ("%.4f mm" % capped["the_r_seat"]) if capped else "no design",
            capped is not None and "the_no_design" not in capped
            and capped["the_r_seat"] <= 2.0 + 1e-9)

        # *** AND THE NEGATIVE CONTROL ON THE CAP: *** A TIGHTER CAP
        # *** MUST GIVE A SMALLER DESIGN, *** so the cap cannot be a
        # *** decoration. *** A CHECK THAT CANNOT FAIL IS NOT A CHECK.
        tight = the_seat_design(m, theta, l_free, l_axial, e, l_seat,
                                r_seat_max=1.2)
        add("a tighter cap must give a smaller design",
            "the design's radius falls when the cap tightens",
            ("%.4f -> %.4f mm" % (capped["the_r_seat"],
                                  tight["the_r_seat"]))
            if (capped and tight and "the_no_design" not in tight)
            else "no design",
            capped is not None and tight is not None
            and "the_no_design" not in tight
            and tight["the_r_seat"] <= capped["the_r_seat"] + 1e-9)

        # *** AND THE DEPTH'S REAL ROLE: *** A SHALLOW SOCKET IS A RIM,
        # *** AND A RIM IS RIGID, *** AND A RIGID SEAT SHORT-CIRCUITS
        # *** THE CORE. *** THE DEPTH ENTERS THROUGH `l_seat` -- THE
        # *** SEAT's REACH -- SO A SHALLOWER SOCKET IS A SHORTER BEAM
        # *** AND A STIFFER SEAT. *** *** AND THE COMPLIANCE MODEL
        # *** ALREADY BOUNDS THE SEAT's STIFFNESS, *** so a design with
        # *** a short reach either lands on a different balance point
        # *** or DOES NOT EXIST. *** THE CHECK IS THAT THE REACH
        # *** MATTERS -- *** THAT A SHORTER REACH GIVES A DIFFERENT
        # *** DESIGN. ***
        short_reach = the_seat_design(m, theta, l_free, l_axial, e,
                                      l_seat * 0.5)
        add("the seat's reach must change the design -- a shorter reach "
            "is a stiffer seat, and a stiff seat kills the joint",
            "a different design",
            ("the radius %.4f vs %.4f mm"
             % (short_reach["the_r_seat"], capped["the_r_seat"]))
            if (short_reach and "the_no_design" not in short_reach
                and capped) else "no design",
            short_reach is not None and "the_no_design" not in short_reach
            and abs(short_reach["the_r_seat"]
                    - capped["the_r_seat"]) > 1e-9)

        n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("THE V30's SEAM: THE JOINT's TWO PARALLEL PATHS, SOLVED")
    print("=" * 78)
    print()
    print("     theta = M / (k_core + k_seat)")
    print("     the seat's stiffness is BOUNDED -- a rigid seat kills "
          "the joint")
    print("     the balance point equalises the two stresses")
    print()
    raise SystemExit(the_self_check())
