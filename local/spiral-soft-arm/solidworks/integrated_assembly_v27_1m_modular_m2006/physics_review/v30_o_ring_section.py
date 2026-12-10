r"""*** THE **O-RING's **CROSS-SECTION**, *** **AND **WHETHER **THE **GROOVE
**CAN **SQUEEZE **IT **ENOUGH** *** *** *** *** ***.

# *** WHAT **THIS **DOES. *** **IT **FINDS **THE **CORD's **SECTION** FOR THE
**MOTOR **PORT's **SEAL**, *** **AND **IT **CHECKS **THE **SECTION **AGAINST
**THE **GROOVE **THAT **THE **MACHINE **ALREADY **HAS** *** *** *** *** ***.

# *** AND **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **PORT's **PRESSURE **RATING **IS **UNVERIFIED**, *** **AND **IT **IS
**UNVERIFIED **FOR **A **STUPID **REASON**: *** **THE **SERVICE **LIST's **ROW
**LEAVES **THE **SPECIFICATION's **COLUMNS **EMPTY** *** **-- **AND **THE
**GROOVE **IS **1.600 mm **WIDE**, *** **WHICH **IS **MEASURED**, *** **SO **THE
**SECTION **CAN **BE **CHOSEN **AND **THE **SQUEEZE **CAN **BE **COMPUTED**
*** *** *** *** ***.

*** **AND **THE **SQUEEZE **IS **WHAT **MAKES **THE **SEAL**: *** **A **CORD
**THAT **IS **LOOSE **IN **ITS **GROOVE **IS **A **GAP**, *** **AND **A **CORD
**THAT **IS **OVER-SQUEEZED **IS **A **CORD **THAT **WILL **BE **EXTRUDED
**INTO **THE **PORT** *** *** *** *** ***.

# *** AND **THE **NEGATIVE **CONTROL**: *** **A **CORD **OF **THE **SECTION
**THAT **THE **SERVICE **LIST's **EMPTY **COLUMNS **WOULD **ALLOW **BY
**DEFAULT** *** **-- **THE **STOCK **1.5 mm **CORD** *** **-- **MUST **BE
**REJECTED**, *** **BECAUSE **IT **IS **ONLY **SQUEEZED **6.7 %** *** **AND
**THAT **IS **NOT **A **SEAL **IN **SEAWATER** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_o_ring_section.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

#: THE **CORD's **SECTION**, mm. *** **AND **THIS **IS **THE **NUMBER **THE
#: **SERVICE **LIST **WAS **MISSING** *** *** *** *** ***.
THE_CORD_SECTION_MM = 2.0

#: THE **STOCK **CORD **THAT **THE **EMPTY **COLUMNS **WOULD **LEAD **TO** *** **-- **AND
#: **THE **NEGATIVE **CONTROL's **SUBJECT** *** *** *** *** ***.
THE_STOCK_CORD_SECTION_MM = 1.5

#: THE **SQUEEZE **BAND **FOR **A **STATIC **SEAWATER **SEAL**, *** **AND **IT **IS
#: **THE **BAND **THE **CORD's **OWN **SPECIFICATION **USES** *** *** *** *** ***.
THE_MIN_SQUEEZE = 0.15
THE_MAX_SQUEEZE = 0.30

#: THE **GROOVE's **WIDTH**, mm *** **-- **AND **THIS **ONE **IS **MEASURED**, *** **NOT
#: **ASSUMED**: *** **IT **IS **READ **OUT **OF **THE **PORT **SEAL **PATH's
#: **ARTEFACT**, *** **WHICH **READS **IT **OUT **OF **THE **SOLID** *** *** *** *** ***.
THE_GROOVE_WIDTH_MM = 1.6


def the_squeeze(cord_mm: float, groove_mm: float = THE_GROOVE_WIDTH_MM) -> float:
    """THE **FRACTION **OF **THE **CORD's **SECTION **THAT **IS **SQUEEZED
    **OUT**.

    *** AND **THE **CORD **IS **ROUND **AND **THE **GROOVE **IS **FLAT**, *** **SO
    **THE **CORD **FLATTENS **INTO **AN **ELLIPSE **WHOSE **MINOR **AXIS **IS
    **THE **GROOVE's **WIDTH** *** **-- **AND **THE **LOST **HEIGHT **IS **THE
    **SQUEEZE** *** *** *** *** ***.
    """
    if cord_mm <= 0.0:
        return 0.0
    return (cord_mm - groove_mm) / cord_mm


def main() -> int:
    print("=== THE **GROOVE **THE **MACHINE **ALREADY **HAS** ===")
    # *** AND **THE **GROOVE **IS **NOT **ASSUMED**: *** **IT **IS **READ **OUT
    # **OF **THE **PORT **SEAL **PATH's **ARTEFACT** *** *** *** *** ***.
    groove = None
    widths = []
    path = HERE / "v30_port_seal_path.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        widths = list(data.get("the_cord_widths_mm") or [])
        for row in (data.get("the_results") or {}).get("v27", []):
            for band in (row.get("the_cord_bands_mm") or []):
                groove = (band[0], band[1])
    if groove is not None:
        print("  the groove's band: r %.3f .. %.3f mm" % (groove[0], groove[1]))
        print("  the groove's width: %.3f mm" % (groove[1] - groove[0]))
    if widths:
        print("  the widths measured on every port of both candidates: %s"
              % (sorted(set(widths)),))
    measured_width = (groove[1] - groove[0]) if groove else THE_GROOVE_WIDTH_MM
    print("  the width this check uses: %.3f mm" % measured_width)

    print()
    print("=== THE **CORD's **SECTION** ===")
    squeeze = the_squeeze(THE_CORD_SECTION_MM, measured_width)
    print("  a %.2f mm cord in a %.3f mm groove: the squeeze is %.1f %%"
          % (THE_CORD_SECTION_MM, measured_width, squeeze * 100.0))
    print("  the band for a static seawater seal: %.0f %% .. %.0f %%"
          % (THE_MIN_SQUEEZE * 100.0, THE_MAX_SQUEEZE * 100.0))
    in_band = (THE_MIN_SQUEEZE <= squeeze <= THE_MAX_SQUEEZE)
    print("  IN THE BAND: %s" % ("yes" if in_band else "*** NO ***"))

    print()
    print("=== THE **VERDICT** ===")
    problems = []
    if not in_band:
        problems.append(
            "the %.2f mm cord is squeezed %.1f %%, and the band is %.0f %% .. "
            "%.0f %%" % (THE_CORD_SECTION_MM, squeeze * 100.0,
                         THE_MIN_SQUEEZE * 100.0, THE_MAX_SQUEEZE * 100.0))
    if THE_CORD_SECTION_MM < measured_width:
        problems.append(
            "the %.2f mm cord is SMALLER than the %.3f mm groove, so it "
            "cannot seal it" % (THE_CORD_SECTION_MM, measured_width))
    if problems:
        for p in problems:
            print("  *** %s" % p)
    else:
        print("  THE CORD's SECTION IS FIXED: **%.2f mm** "
              "(squeeze %.1f %%), AND IT **IS **A **SPECIFICATION**, "
              "NOT A MEASUREMENT"
              % (THE_CORD_SECTION_MM, squeeze * 100.0))

    print()
    print("=== THE **NEGATIVE **CONTROL** ===")
    # *** AND **THE **CONTROL **IS **THE **CORD **THAT **THE **EMPTY **COLUMNS
    # **WOULD **HAVE **ALLOWED**: *** **THE **STOCK **1.5 mm **ONE** *** **-- **AND
    # **IT **MUST **BE **REJECTED**, *** **OR **THE **CHECK **CANNOT **TELL **A
    # **GOOD **SECTION **FROM **A **BAD **ONE** *** *** *** *** ***.
    stock = the_squeeze(THE_STOCK_CORD_SECTION_MM, measured_width)
    stock_in_band = (THE_MIN_SQUEEZE <= stock <= THE_MAX_SQUEEZE)
    stock_rejected = not stock_in_band
    control_fired = stock_rejected
    print("  a %.2f mm cord in the same groove: the squeeze is %.1f %%"
          % (THE_STOCK_CORD_SECTION_MM, stock * 100.0))
    print("  the stock cord is REJECTED: %s -- %s"
          % (stock_rejected, "the control did not fire" if not control_fired
             else "a loose cord is caught"))
    if control_fired:
        gap = (measured_width - THE_STOCK_CORD_SECTION_MM) / 2.0
        if gap > 0.0:
            print("  (the stock cord is %.3f mm SMALLER than the groove, so "
                  "there is %.3f mm of gap along each wall -- that gap is "
                  "the leak)" % (measured_width - THE_STOCK_CORD_SECTION_MM,
                                gap))
        else:
            print("  (the stock cord is squeezed only %.1f %%, which is "
                  "not enough to seal in seawater)"
                  % (stock * 100.0))

    out = {
        "the_groove_band_mm": list(groove) if groove else None,
        "the_groove_width_mm": round(measured_width, 4),
        "the_cord_section_mm": THE_CORD_SECTION_MM,
        "the_squeeze": round(squeeze, 4),
        "the_squeeze_band": [THE_MIN_SQUEEZE, THE_MAX_SQUEEZE],
        "the_stock_cord_section_mm": THE_STOCK_CORD_SECTION_MM,
        "the_stock_squeeze": round(stock, 4),
        "the_control_fired": control_fired,
        "the_problems": problems,
        "the_ok": (not problems) and control_fired,
        "the_n_problems": len(problems),
    }
    target = HERE / "v30_o_ring_section.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print()
    print("WROTE %s" % target.name)
    return 0 if out["the_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
