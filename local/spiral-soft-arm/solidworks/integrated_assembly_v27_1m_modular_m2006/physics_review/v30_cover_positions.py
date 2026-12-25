"""THE **COVER's **FASTENER **POSITIONS**, *** **IN **ONE **PLACE** *** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** THE **v30's **COVER **PUTS **HALF **ITS **FASTENERS **ON **THE **CHAMBER
*** **WALL**, *** **SO **THE **POSITIONS **LIVE **IN **TWO **LISTS**: *** **THE
*** **PANEL's **OWN **SEAT **BOSSES **AT **z -232 **AND **z +60**, *** **AND
*** **THE **WALL's **AT **z -84 **AND **z -76** *** *** *** *** ***.

*** AND **THIRTEEN **CHECKS **TOOK **ONLY **THE **FIRST **LIST**, *** **AND
*** **THEY **FOUND **THE **SAME **THING **THREE **TIMES**: *** **THE
*** **SELF-TAPPER **MEASURED **ZERO **POSITIONS **AND **REPORTED **A **CLEAN
*** **VERDICT**, *** **AND **THE **RAY **RECONCILE **AND **THE **RADIAL
*** *** **INTERVALS **DIED **ON **`KeyError: -84.0`** *** *** *** *** ***.

*** AND **THE **SIX **INNER-BOSS **COLLISIONS **WERE **THE **SAME **TRAP**:
*** **A **CHECK **THAT **MEASURES **THE **POSITIONS **OF **A **COVER **THAT
*** **IS **NOT **THE **ONE **THAT **SHIPS** *** *** *** *** ***.

*** AND **SO **THE **POSITIONS **ARE **HERE**, *** **IN **ONE **PLACE**, *** **AND
*** **EVERY **CHECK **TAKES **THEM **FROM **HERE** *** **-- **SO **THERE **IS
*** **ONE **PLACE **TO **FIX **WHEN **THE **COVER **CHANGES** *** *** *** *** ***.

THE **RULE** *** *** *** *** ***.

*** A **CHECK **MUST **MEASURE **THE **THING **THAT **SHIPS** *** **-- **AND
*** **THE **COVER **IS **A **DIFFERENT **PART **UNDER **THE **v27 **AND **THE
*** **v30** *** *** *** *** ***.
"""
from __future__ import annotations


def the_positions(cover) -> list[dict]:
    """**EVERY **FASTENER **POSITION **THE **COVER **ACTUALLY **HAS** *** *** *** *** ***.

    *** AND **IT **IS **BOTH **LISTS**, *** **BECAUSE **THE **v30 **PUTS
    *** **HALF **THE **FASTENERS **ON **THE **CHAMBER **WALL** *** *** *** *** ***.
    """
    out = list(getattr(cover, "nut_bosses", []) or [])
    out += list(getattr(cover, "wall_fastener_axes", []) or [])
    return out


def the_by_row(cover) -> dict[float, list[dict]]:
    """**THE **POSITIONS **GROUPED **BY **THEIR **ROW** *** *** *** *** ***."""
    rows: dict[float, list[dict]] = {}
    for position in the_positions(cover):
        z = position.get("the_row_z_mm")
        if z is None:
            continue
        rows.setdefault(float(z), []).append(position)
    return rows
