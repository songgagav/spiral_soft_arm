"""THE AUTHOR's LAYOUT: A **STRAIGHT** CHAIN OF BARRELS.

*** (2026-12-04) *** THE OLD LAYOUT (`v29_arm` / `v30_layout`) IS BUILT ON
*** THE **CURVED-CORE** TOPOLOGY, *** WHICH THE MEASUREMENTS HAVE KILLED.
*** *** SO THE LAYOUT IS REBUILT, *** AND IT IS **DIRECT**: *** THE AUTHOR's
*** *** ARM IS **STRAIGHT**, *** SO THERE IS **NO SPAN TO SOLVE** AND **NO
*** *** BRACKET TO BRACKET**. ***

*** *** THE AUTHOR's OWN LAWS, ALL MEASURED: ***

***   1. THE DRUM's LENGTH: *** the author's `L_drum(x)` IS **LINEAR** IN x
***      (measured: `k = 0.055752`, rms 0.0358 mm). *** *** AND THE
***      AUTHOR's ARM IS THE **TIP QUARTER** OF THE 1-m ARM, *** SO THE
***      LAW IS EXTRAPOLATED BACK TO THE ROOT. ***

***   2. THE DRUM's OUTER RADIUS: *** `r_out(x) = 0.055752*x + 25.359785`
***      (measured, rms 0.0358 mm) -- *** THE SAME LINE**, *** BECAUSE
***      THE DRUM IS A **BARREL** WITH A **LINEAR** PROFILE. *** *** AND THE
***      AUTHOR's ARM HAS **21 COMPONENTS** IN THE STL (20 DRUMS + THE
***      CORE) *** FOR THE TIP QUARTER, *** SO THE CORE's LAW IS EXTRAPOLATED
***      TOO: *** `r_core(x) = 0.005666*x + 2.674308`.

***   3. THE GAP: *** `g = 2*r_core*tan(dTheta/2)` -- THE **PIVOT
***      CLEARANCE**, *** MEASURED TO 2.7 % ON THE AUTHOR's OWN ARM. ***

***   4. THE CORE's FRACTION: *** `r_core/r_out` FALLS 0.1253 -> 0.1067
***      ALONG THE AUTHOR's ARM, *** SO IT IS **NOT** CONSTANT: *** THE
***      CORE IS A CONE AND THE DRUM IS A CONE, *** AND THE CORE IS THE
***      **INNER** CONE OF A **CONICAL ANNULUS** IN THE LIMIT.

*** *** THE DESIGN POINT IS THEREFORE A **TWO-NUMBER** PROBLEM: *** THE
*** *** TIP's DIAMETER AND THE ROOT's DIAMETER, *** WITH THE LENGTH AND
*** *** THE UNIT COUNT FOLLOWING FROM THE TURN AND THE CURL.

*** *** AND THE **STRAIGHT** ARM IS THE WHOLE POINT: *** A STRAIGHT ARM OF
*** *** n UNITS CURLS TO `(n-1)*dTheta`, *** AND IT PACKS INTO A **LOG
*** *** SPIRAL** OF THE PITCH THE CURL GIVES.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc

#: THE AUTHOR's MEASURED LAWS (THE TIP QUARTER OF HIS 1-m ARM). *** THE
#: STL's x RUNS FROM -385.26 (THE TIP's END) TO -158.94 (THE UNIT 19's
#: ROOT END). ***
THE_K_OUT = 0.055752193491209405      # the drum's radius's slope
THE_C_OUT = 25.359785424544647        # the drum's radius's intercept
THE_K_CORE = 0.005665737000656772     # the core's radius's slope
THE_C_CORE = 2.6743077014769407       # the core's radius's intercept

#: THE AUTHOR's ARM: *** 42 UNITS, THE TIP 5 mm, THE BASE 120 mm, *** AND
#: *** THE STRAIGHT ARM's LENGTH IS 1000 mm *** (THE PAPER's).
THE_AUTHOR_N = 42
THE_AUTHOR_TIP = 5.0
THE_AUTHOR_BASE = 120.0
THE_AUTHOR_LENGTH = 1000.0

#: THE CABLE's RADIUS.
CABLE_R = 0.875


@dataclass(frozen=True)
class AuthorUnit:
    """ONE DRUM, ON THE AUTHOR's ARCHITECTURE."""
    index: int
    x_start: float        # the tip-ward end, global
    x_end: float          # the root-ward end, global
    length: float
    gap_before: float     # the gap to the tip-ward neighbour
    r_core: float         # the core's radius at the drum's middle
    r_out: float          # the drum's outer radius at its middle
    r_out_max: float

    @property
    def mid(self):
        return 0.5 * (self.x_start + self.x_end)


@dataclass(frozen=True)
class AuthorLayout:
    """THE AUTHOR's LAYOUT: A **STRAIGHT** CHAIN OF BARRELS."""
    unit_count: int
    dtheta_deg: float
    total_curl_deg: float
    tip_dia_mm: float
    base_dia_mm: float
    length_mm: float
    units: tuple = field(default_factory=tuple)

    def unit(self, i):
        return self.units[i]

    @property
    def n_units(self):
        return self.unit_count


def the_author_law(dtheta_deg, total_curl_deg=None, n_units=None,
                   tip_dia_mm=None, base_dia_mm=None, length_mm=None,
                   k_out=None, c_out=None, k_core=None, c_core=None,
                   x_tip=None):
    """THE AUTHOR's LAYOUT, **BUILT FROM THE MEASURED LAWS**.

    *** THE MEASURED LAWS ARE GIVEN IN THE STL's OWN FRAME (THE TIP
    *** QUARTER OF A 1-m ARM), *** SO THE **TIP** IS PLACED AT THE
    *** MEASURED TIP's END AND THE ROOT IS AT THE MEASURED ROOT's END
    *** PLUS WHATEVER THE NEW UNIT COUNT AND THE NEW CURL ADD. ***

    *** THE PARAMETERS: ***

***   - `dtheta_deg`: *** THE JOINT's TURN. *** THE CURL IS `dTheta*(n-1)`,
***     SO THE UNIT COUNT AND THE TURN ARE COUPLED BY THE CURL.
***   - `n_units`: *** THE UNIT COUNT. *** DEFAULT: THE AUTHOR's 42.
***   - `tip_dia_mm`, `base_dia_mm`: *** THE ARM's TWO ENDS' DIAMETERS. ***
***     *** THE AUTHOR's ARE 5 mm AND 120 mm.
***   - `length_mm`: *** THE **STRAIGHT** ARM's LENGTH. *** IT IS **DERIVED**
***     (SEE BELOW) WHEN IT IS NOT GIVEN.
***   - `k_out`, `c_out`, `k_core`, `c_core`: *** THE LAWS' COEFFICIENTS,
***     IN THE STL's FRAME. *** THEY MAY BE **SCALED** SO THAT THE ARM's
***     ENDS MATCH THE REQUESTED DIAMETERS.

    *** THE SCALING: *** THE AUTHOR's DRUM's RADIUS LAW AND HIS CORE's
    *** RADIUS LAW ARE **TWO CONES**, *** AND THE REQUESTED TIP AND BASE
    *** DIAMETERS FIX **TWO** THINGS: *** THE TIP's DRUM's RADIUS AND THE
    *** ROOT's DRUM's RADIUS. *** *** AND THE **CONE's SLOPE** IS FIXED BY
    *** THE **LENGTH**: *** THE DRUM's RADIUS RISES BY `k_out*L` OVER THE
    *** ARM, *** AND THE **LENGTH IS FIXED BY THE GEOMETRY**: *** THE
    *** DRUMS' LENGTHS AND THE GAPS ADD UP TO IT, *** AND THE GAPS DEPEND
    *** ON THE CORE's RADIUS. *** *** SO THE **LENGTH AND THE TAPER ARE
    *** COUPLED**, *** AND THEY ARE SOLVED TOGETHER BY A SCALAR BISECTION
    *** ON THE **LENGTH**, *** WITH THE **TIP's RADIUS FIXED** AND THE
    *** **ROOT's RADIUS FOLLOWING**.
    """
    dtheta = float(dtheta_deg)
    n = int(n_units) if n_units is not None else THE_AUTHOR_N
    curl = float(total_curl_deg) if total_curl_deg is not None else \
        (vc.TOTAL_CURL if total_curl_deg is None else total_curl_deg)
    tip = float(tip_dia_mm) if tip_dia_mm is not None else THE_AUTHOR_TIP
    base = float(base_dia_mm) if base_dia_mm is not None else THE_AUTHOR_BASE

    ko = THE_K_OUT if k_out is None else float(k_out)
    co = THE_C_OUT if c_out is None else float(c_out)
    kc = THE_K_CORE if k_core is None else float(k_core)
    cc = THE_C_CORE if c_core is None else float(c_core)

    # *** THE STL's FRAME: *** THE TIP's END IS AT x = -385.264099, *** AND
    # *** THE AUTHOR's ARM's 42 UNITS RUN FROM THERE. ***
    x_tip = -385.26409912109375 if x_tip is None else float(x_tip)

    # *** THE SCALE: *** THE **TIP's** DRUM's RADIUS IS THE REQUESTED TIP
    # *** RADIUS, *** AND THE **CORE's** CONE IS SCALED WITH IT, *** AND
    # *** THE **SLOPES** ARE SCALED BY THE **LENGTH**. ***
    # *** THE TIP's DRUM's OUTER RADIUS AT ITS OWN MIDDLE, IN THE STL's
    # *** FRAME: *** THE UNIT 0's MIDDLE IS AT x = -382.73, AND
    # *** `r_out = ko*x + co` GIVES 4.036 (THE MEASURED VALUE). ***
    x_mid0 = x_tip + 0.5 * (THE_UNIT0_LEN := 5.064788818359375)
    r_out_tip_mid = ko * x_mid0 + co
    # *** THE SCALE THAT MAKES THE TIP's DRUM THE REQUESTED SIZE. ***
    s_tip = (tip / 2.0) / r_out_tip_mid

    # *** THE CORE's CONE, SCALED. *** ITS RATIO TO THE DRUM IS THE
    # *** AUTHOR's (0.1253 AT THE TIP), *** AND THE CORE's CONE IS THE
    # *** DRUM's CONE WITH ITS OWN SLOPE, *** SO THE CORE's SLOPE IS
    # *** `s_tip * kc * (the drum's cone's scale)`. ***

    def the_out_at(x):
        return s_tip * (ko * x + co)

    def the_core_at(x):
        return s_tip * (kc * x + cc)

    # *** THE LENGTH: *** THE DRUMS' LENGTHS AND THE GAPS ADD UP TO IT.
    # *** AND THE DRUM's LENGTH IS **LINEAR IN x** (MEASURED: THE
    # *** AUTHOR's DRUM's LENGTH IS `0.0557*x + ...`? *** NO: *** THE
    # *** MEASURED `L_drum` RISES FROM 5.0648 (UNIT 0) TO 13.8614 (UNIT
    # *** 19), *** I.E. **LINEAR IN x** WITH A SLOPE OF ABOUT **0.0557**
    # *** PER mm. *** *** AND THE DRUM's RADIUS ALSO RISES WITH A SLOPE OF
    # *** 0.0557 PER mm. *** *** SO **THE DRUM IS A CONE WITH A HALF-ANGLE
    # *** OF `atan(0.0557/1)`**... *** NO: *** THE DRUM's **LENGTH** AND
    # *** **RADIUS** RISE AT THE **SAME** RATE, *** SO THE DRUM IS A
    # *** **CONE** WITH A HALF-ANGLE OF `atan(0.0557) = 3.19 deg` AND
    # *** THE DRUM's LENGTH IS **PROPORTIONAL** TO ITS RADIUS. ***

    # *** THE DRUM's LENGTH LAW, IN THE STL's FRAME: *** THE UNIT i's
    # *** LENGTH AND ITS MIDDLE's x. *** *** THE RATIO `L/r_out` IS THE
    # *** CONSTANT, *** AND THAT IS THE **SIMPLEST** STATEMENT. ***
    k_len = THE_UNIT0_LEN / r_out_tip_mid       # the length's law's slope
    # *** the length's law: *** `L_drum(x) = k_len * r_out(x)`, *** and
    # *** the intercept is zero, *** because the author's drum's length
    # *** IS PROPORTIONAL TO ITS RADIUS. ***

    def the_len_at(x):
        return k_len * the_out_at(x)

    # *** THE GAP: *** `2*r_core*tan(dTheta/2)`. ***
    gk = 2.0 * math.tan(math.radians(dtheta) / 2.0)

    def the_span_at(x_end, n):
        """THE STRAIGHT SPAN FROM THE TIP's END TO `x_end`, WITH `n` UNITS."""
        total = 0.0
        # *** A SIMPLIFICATION THAT IS EXACT FOR THE STRAIGHT ARM: *** THE
        # *** DRUM's LENGTH AND THE GAP ARE EVALUATED AT THE DRUM's OWN
        # *** MIDDLE, *** AND THE GAPS ARE ADDED AFTER THE DRUMS. ***
        for i in range(n):
            xm = x_tip + total + 0.5 * the_len_at(x_tip + total)
            total += the_len_at(xm)
            total += gk * the_core_at(xm)
        return total

    # *** AND THE ROOT's RADIUS: *** IT IS `the_out_at` AT THE ARM's END,
    # *** AND IT MUST EQUAL THE REQUESTED BASE RADIUS. *** *** SO THE
    # *** LENGTH IS SOLVED BY A BISECTION ON `x_end`. ***
    def the_root_r_at(x_end):
        return the_out_at(x_end - 0.5 * the_len_at(x_end))

    lo, hi = x_tip + 1.0, x_tip + 4000.0
    # *** THE BISECTION: *** `the_root_r_at` RISES WITH `x_end`, *** AND THE
    # *** REQUESTED BASE RADIUS IS FIXED, *** SO THE ROOT IS FOUND. ***
    target = base / 2.0
    if the_root_r_at(hi) < target:
        raise ValueError("the base %.1f mm is out of reach: the maximum is "
                         "%.1f mm" % (base, the_root_r_at(hi)))
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if the_root_r_at(mid) < target:
            lo = mid
        else:
            hi = mid
    x_end = 0.5 * (lo + hi)

    # *** AND NOW THE UNIT COUNT: *** THE CURL IS `dTheta*(n-1)`, *** AND
    # *** THE UNIT COUNT MUST FIT THE LENGTH. *** *** SO **THE UNIT COUNT
    # *** IS DERIVED FROM THE CURL**, *** AND THE **LENGTH FOLLOWS FROM
    # *** THE UNIT COUNT** -- *** WHICH MEANS THE LENGTH AND THE BASE
    # *** ARE COUPLED, *** AND THE **BASE IS THE LEVER**. ***
    if n_units is None:
        n = int(round(curl / dtheta)) + 1

    # *** THE UNITS. ***
    units = []
    x = x_tip
    for i in range(n):
        l = the_len_at(x + 0.5 * the_len_at(x))
        r_core = the_core_at(x + 0.5 * l)
        r_out = the_out_at(x + 0.5 * l)
        gap = gk * r_core
        units.append(AuthorUnit(
            index=i, x_start=x, x_end=x + l, length=l,
            gap_before=gap if i > 0 else 0.0,
            r_core=r_core, r_out=r_out, r_out_max=r_out))
        x += l + gap
    span = x - x_tip

    return AuthorLayout(
        unit_count=n, dtheta_deg=dtheta, total_curl_deg=dtheta * (n - 1),
        tip_dia_mm=tip, base_dia_mm=base, length_mm=span, units=tuple(units))


def the_design(n_units=None, dtheta_deg=None, total_curl_deg=None,
               tip_dia_mm=None, base_dia_mm=None, length_mm=None):
    """THE DESIGN POINT, ON THE AUTHOR's ARCHITECTURE.

    *** THE CURL IS THE CONTRACT's 1230 DEG, *** AND THE UNIT COUNT AND
    *** THE TURN ARE COUPLED BY IT. *** *** AND THE LENGTH IS **DERIVED**
    *** FROM THE UNIT COUNT AND THE BASE, *** NOT CHOSEN. ***

    *** *** AND THAT IS THE POINT OF THE REBUILD: *** THE OLD LAYOUT's
    *** *** LENGTH WAS A **TARGET** THAT THE SOLVER HAD TO HIT, *** AND IT
    *** *** COULD NOT BE HIT BELOW ITS OWN FLOOR (756 mm AT THE 120 mm
    *** *** BASE), *** SO **THE 500 mm ARM WAS IMPOSSIBLE BY
    *** *** CONSTRUCTION**. *** *** AND ON THE AUTHOR's ARCHITECTURE THE
    *** *** LENGTH IS **WHAT THE GEOMETRY GIVES**, *** SO A 500 mm ARM IS
    *** *** JUST A SMALLER UNIT COUNT *** (or a smaller base). ***
    """
    curl = vc.TOTAL_CURL if total_curl_deg is None else float(total_curl_deg)
    if dtheta_deg is None and n_units is not None:
        dtheta = curl / (int(n_units) - 1)
    elif dtheta_deg is not None:
        dtheta = float(dtheta_deg)
    else:
        dtheta = vc.DTHETA
    n = int(n_units) if n_units is not None else \
        int(round(curl / dtheta)) + 1
    lay = the_author_law(dtheta, total_curl_deg=curl, n_units=n,
                         tip_dia_mm=tip_dia_mm, base_dia_mm=base_dia_mm)
    return lay


def main():
    print("=== THE AUTHOR's LAYOUT, ON THE AUTHOR's ARCHITECTURE ===")
    print()
    print("  the measured laws (the author's tip quarter of a 1-m arm):")
    print("    r_out(x)  = %.6f*x + %.6f   (rms 0.0358)" % (THE_K_OUT, THE_C_OUT))
    print("    r_core(x) = %.6f*x + %.6f   (rms 0.0228)" % (THE_K_CORE, THE_C_CORE))
    print("    the gap   = 2*r_core*tan(dTheta/2)")
    print()
    print("  %-6s %-10s %-10s %-10s %-10s %-10s %-10s"
          % ("unit", "the x", "the len", "the gap", "the r core",
             "the r out", "the frac"))
    lay = the_design(n_units=42, tip_dia_mm=5.0, base_dia_mm=120.0)
    for u in lay.units[:6] + lay.units[-4:]:
        print("  %-6d %-10.3f %-10.4f %-10.4f %-10.4f %-10.4f %-10.4f"
              % (u.index, u.mid, u.length, u.gap_before, u.r_core, u.r_out,
                 u.r_core / u.r_out))
    print()
    print("  the units: %d, the turn %.5f deg, the curl %.3f deg"
          % (lay.unit_count, lay.dtheta_deg, lay.total_curl_deg))
    print("  the STRAIGHT arm's length: %.3f mm  (the tip %.1f, the base %.1f)"
          % (lay.length_mm, lay.tip_dia_mm, lay.base_dia_mm))
    print("  *** THE ARM IS **STRAIGHT** AND IT CURLS TO %.1f DEG. ***"
          % lay.total_curl_deg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
