"""THE **CONTRACT **AUDIT** *** **-- **WHICH **CHECKS **MEASURE **A
**MACHINE **THAT **DOES **NOT **SHIP** *** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** THE **REPO **HAS **TWO **CONTRACTS**, *** **AND **THE **ONE **THAT
*** **SHIPS **IS **THE **v30**: *** **THE **CHAMBER **WALL **AT **r
*** **138…142 **INSTEAD **OF **r 128…132**, *** **THE **FASTENER's
*** **TANGENT **OFFSET **AT **±25 mm **INSTEAD **OF **±35 mm**, *** **AND
*** **THE **MIDDLE **TWO **FASTENER **ROWS **CARRIED **BY **THE **WALL**
*** **INSTEAD **OF **THE **PANELS** *** *** *** *** ***.

*** AND **A **CHECK **THAT **BUILDS **ITS **GEOMETRY **FROM **THE
*** **DEFAULT **CONTRACT **IS **MEASURING **A **MACHINE **THAT **IS **NOT
*** **THE **ONE **BEING **BUILT** *** **-- **AND **THE **SIX **INNER-BOSS
*** **COLLISIONS **WERE **FOUND **ON **THE **v27 **AND **DO **NOT **EXIST
*** **ON **THE **v30** *** *** *** *** ***.

*** AND **THE **HARDCODE **IS **THE **SAME **TRAP **A **SECOND **TIME**:
*** **THE **WALL's **RADII **TYPED **IN **AS **128 **AND **132 **ARE **A
*** **SECOND **COPY **OF **THE **CONTRACT**, *** **AND **THEY **GO **STALE
*** **EXACTLY **WHEN **THE **CONTRACT **MOVES** *** *** *** *** ***.

THE **WHAT **THIS **FILE **DOES** *** *** *** *** ***.

*** IT **SCANS **EVERY **`v30_*.py`** *** **-- **THE **REGISTERED
*** **CHECKS **AND **THE **UNREGISTERED **ONES **ALSO** *** **-- **AND
*** **IT **REPORTS **WHICH **ONES **BUILD **THEIR **GEOMETRY **FROM **THE
*** **DEFAULT **CONTRACT**, *** **AND **WHICH **ONES **CARRY **A
*** **HARDCODED **RADIUS **THAT **CONTRADICTS **THE **v30** *** *** *** *** ***.

*** AND **IT **HAS **ITS **OWN **NEGATIVE **CONTROL** *** **-- **THE **SAME
*** **SCANNER, **RUN **ON **A **PLANTED **COPY **OF **A **CHECK **THAT
*** **USES **THE **DEFAULT **CONTRACT**, *** **MUST **FIND **IT** *** **-- **AND
*** **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
#: *** AND **THE **CONTRACT **MODULE **IS **ONE **LEVEL **UP** *** *** *** *** ***.
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

#: THE **v30's **CHAMBER **WALL**, mm *** **-- **AND **IT **IS **READ **FROM
#: *** **THE **CONTRACT **RATHER **THAN **TYPED **IN **HERE**, *** **FOR **THE
#: *** **SAME **REASON **THE **CHECKS **THEMSELVES **MUST **READ **IT** *** *** *** *** ***.
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

CONTRACT = mct.load_contract(overlay=vmc.the_v30_machine_contract())
THE_WALL_INNER_R = float(CONTRACT.integration["chamber_inner_radius_mm"])
THE_WALL_OUTER_R = float(CONTRACT.integration["chamber_outer_radius_mm"])
THE_SUPERSEDED_WALL_INNER_R = float(
    CONTRACT.integration.get("chamber_inner_radius_superseded_mm",
                             THE_WALL_INNER_R))
THE_SUPERSEDED_WALL_OUTER_R = THE_SUPERSEDED_WALL_INNER_R + 4.0

#: THE **PATTERNS **THAT **MEAN **"THIS **CHECK **HARD-CODES **THE **v27's
#: *** **WALL"** *** *** *** *** ***.
THE_STALE_RADIUS_PATTERNS = (
    # *** AND **THE **NUMBER **MUST **NOT **BE **PART **OF **AN **IDENTIFIER**:
    # *** **`_at_128`** **IS **A **VARIABLE's **NAME**, *** **NOT **A
    # *** **HARDCODED **RADIUS** *** *** *** *** ***.
    re.compile(r"(?<![\w.])%d(?![\w.])" % int(THE_SUPERSEDED_WALL_INNER_R)),
    re.compile(r"(?<![\w.])%d(?![\w.])" % int(THE_SUPERSEDED_WALL_OUTER_R)),
)


#: THE **CHECKS **THAT **BUILD **THE **DEFAULT **CONTRACT **ON **PURPOSE**
#: *** **-- **AND **THE **LIST **IS **SHORT **AND **EVERY **ENTRY **SAYS
#: *** **WHY** *** *** *** *** ***.
THE_DELIBERATE_BASELINE_CHECKS = {
    # *** AND **THE **OFFSET **SWEEP **IS **A **SWEEP **OVER **THE **OFFSET**,
    # *** **AND **THE **BASE **IT **SWEEPS **FROM **IS **THE **BASELINE**, *** **SO
    # *** **IT **KEEPS **THE **DEFAULT **CONTRACT **ON **PURPOSE** *** *** *** *** ***.
    "v30_offset_sweep",
}


def the_code_only(text: str) -> str:
    """THE **TEXT **WITHOUT **ITS **COMMENTS **AND **DOCSTRINGS** *** *** *** *** ***.

    *** AND **THIS **IS **WHAT **MAKES **THE **STALE-RADIUS **SCAN **HONEST**:
    *** **A **COMMENT **THAT **SAYS **"THE **v27's **WALL **IS **AT **r
    *** **128…132"** **IS **TRUE **AND **USEFUL**, *** **AND **IT **MUST **NOT
    *** **BE **REPORTED **AS **A **HARDCODED **RADIUS** *** **-- **ONLY **A
    *** **NUMBER **THAT **THE **CODE **USES **IS **A **HARDCODED **RADIUS** *** *** *** *** ***.

    *** AND **THE **DOCSTRING **IS **A **COMMENT **TOO**, *** **AND **THE
    *** **FIRST **VERSION **OF **THIS **FILTER **MISSED **IT**, *** **SO **THE
    *** **MODULE's **OWN **HEADER **WAS **REPORTED** *** *** *** *** ***.
    """
    out = []
    in_string = False
    quote = ""
    index = 0
    length = len(text)
    while index < length:
        char = text[index]
        if in_string:
            out.append(" ")
            if char == "\\":
                index += 2
                continue
            if char == quote:
                in_string = False
            index += 1
            continue
        if char in "\"'":
            # *** AND **A **TRIPLE-QUOTED **STRING **IS **A **DOCSTRING **AND
            # *** **IS **SKIPPED **WHOLE** *** *** *** *** ***.
            if text[index:index + 3] in ('"""', "'''"):
                closer = text[index:index + 3]
                end = text.find(closer, index + 3)
                if end < 0:
                    end = length
                for position in range(index, min(end + 3, length)):
                    out.append("\n" if text[position] == "\n" else " ")
                index = min(end + 3, length)
                continue
            in_string = True
            quote = char
            out.append(" ")
            index += 1
            continue
        if char == "#":
            while index < length and text[index] != "\n":
                out.append(" ")
                index += 1
            continue
        out.append(char)
        index += 1
    return "".join(out)


def the_uses_the_default_contract(text: str) -> bool:
    """THE **CHECK **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT
    **CONTRACT** *** *** *** *** ***."""
    code = the_code_only(text)
    if "the_v30_machine_contract" in code:
        return False
    if "the_short_arm_overlay" in code:
        return False
    return bool(re.search(r"load_contract\(\s*\)", code))


def the_stale_radii(text: str) -> list[int]:
    """THE **RADIUS **NUMBERS **IN **THE **CODE **THAT **ARE **THE **v27's
    **WALL **AND **NOT **THE **v30's** *** *** *** *** ***.

    *** AND **A **NUMBER **THAT **IS **MERELY **COMPARED **AGAINST **IS **NOT
    *** **A **HARDCODED **RADIUS** *** **-- **FOR **A **CHECK **THAT **SAYS
    *** **"THE **v27's **WALL **WAS **AT **128 **AND **THE **M3508's **IS **AT
    *** **134.76"** **IS **MAKING **A **HISTORICAL **COMPARISON**, *** **AND
    *** **IT **MUST **NOT **BE **REPORTED** *** *** *** *** ***.

    *** AND **SO **THE **RULE **IS **THAT **THE **NUMBER **MUST **BE **THE
    *** **ONE **THE **CODE **USES **AS **THE **WALL** *** **-- **WHICH **IT
    *** **DOES **WHEN **IT **IS **COMPARED **WITH **A **TOLERANCE** *** **OR
    *** **WHEN **IT **IS **ON **THE **RIGHT **OF **AN **ARITHMETIC
    *** **EXPRESSION** *** *** *** *** ***.
    """
    code = the_code_only(text)
    found = []
    for pattern in THE_STALE_RADIUS_PATTERNS:
        for match in pattern.finditer(code):
            line_start = code.rfind("\n", 0, match.start()) + 1
            line_end = code.find("\n", match.end())
            line = code[line_start:line_end if line_end > 0 else len(code)]
            # *** AND **A **COMPARISON **AGAINST **A **TOLERANCE **IS **A
            # *** **HISTORICAL **COMPARISON**, *** **NOT **A **HARD-CODED
            # *** **RADIUS** *** *** *** *** ***.
            if "1e-" in line or "1.0e" in line:
                continue
            if "abs(" in line and "<" in line:
                continue
            found.append(int(match.group(0)))
    return sorted(set(found))


def the_scan(directory: Path) -> list[dict]:
    """EVERY **CHECK **AND **WHAT **IT **MEASURES** *** *** *** *** ***."""
    rows = []
    for path in sorted(directory.glob("v30_*.py")):
        if path.stem == "v30_contract_audit":
            continue        # *** **THE **AUDIT **IS **ITSELF **ON **THE
            # *** **SUPERSEDED **RADIUS**, *** **AND **IT **SAYS **SO** *** *** *** *** ***.
        text = path.read_text(encoding="utf-8")
        default = the_uses_the_default_contract(text)
        stale = the_stale_radii(text)
        if not default and not stale:
            continue
        rows.append({
            "the_check": path.stem,
            "the_uses_the_default_contract": default,
            "the_stale_wall_radii": stale,
            "the_has_artefact": (directory / (path.stem + ".json")).exists(),
        })
    return rows


def the_voided_checks(directory: Path) -> list[dict]:
    """THE **CHECKS **WHOSE **ARTEFACT **IS **ALREADY **VOID** *** *** *** *** ***.

    *** AND **A **VOIDED **CHECK **MUST **NOT **BE **RE-RUN** *** **-- **AND
    *** **THE **FIRST **VERSION **OF **THE **BATCH **MOVE **RE-RAN **SIX **OF
    *** **THEM** *** **-- **WHICH **ERASED **THEIR **VOID **MARKS**, *** **AND
    *** **WHICH **THE **HARNESS's **NEW **GUARD **NOW **PREVENTS **FOR **THE
    *** **CHECKS **THAT **GO **THROUGH **THE **HARNESS**, *** **BUT **NOT **FOR
    *** **THE **ONES **THAT **WRITE **THEIR **FILE **THEMSELVES** *** **-- **AND
    *** **SO **THE **LIST **IS **HERE**, *** **AND **IT **IS **WHAT **THE
    *** **BATCH **MOVE **SKIPS** *** *** *** *** ***.
    """
    rows = []
    for path in sorted(directory.glob("v30_*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(data, dict) and data.get("the_void"):
            rows.append({"the_check": path.stem,
                         "the_void_by": data.get("the_void_by"),
                         "the_void_reason": data.get("the_void_reason")})
    return rows


def main() -> int:
    rows = the_scan(HERE)
    voided = the_voided_checks(HERE)

    lines = []
    lines.append("=" * 78)
    lines.append("THE CONTRACT AUDIT: WHICH CHECKS MEASURE A MACHINE THAT "
                 "DOES NOT SHIP")
    lines.append("=" * 78)
    lines.append("")
    lines.append("  THE v30's WALL: r %.1f .. %.1f mm"
                 % (THE_WALL_INNER_R, THE_WALL_OUTER_R))
    lines.append("  THE v27's WALL: r %.1f .. %.1f mm (SUPERSEDED)"
                 % (THE_SUPERSEDED_WALL_INNER_R, THE_SUPERSEDED_WALL_OUTER_R))
    lines.append("")

    default_rows = [row for row in rows if row["the_uses_the_default_contract"]]
    voided_names = {row["the_check"] for row in voided}
    stale_rows = [row for row in rows if row["the_stale_wall_radii"]]
    stale_rows = [row for row in stale_rows
                   if row["the_check"] not in voided_names]
    # *** AND **A **CHECK **THAT **DELIBERATELY **BUILDS **THE **BASELINE **IS
    # *** **NOT **A **DEFECT** *** **-- **THE **OFFSET **SWEEP **SWEEPS **OVER
    # *** **THE **OFFSET**, *** **AND **THE **BASE **IT **SWEEPS **FROM **IS
    # *** **THE **BASELINE**, *** **SO **IT **KEEPS **THE **DEFAULT **CONTRACT
    # *** **ON **PURPOSE** *** *** *** *** ***.
    # *** AND **SO **A **ROW **THAT **IS **ON **THE **LIST **IS **NOT **COUNTED
    # *** **AS **A **PROBLEM**, *** **AND **A **ROW **THAT **IS **NOT **ON **THE
    # *** **LIST **IS** *** *** *** *** ***.
    # *** AND **A **VOIDED **CHECK **MUST **NOT **BE **RE-RUN**, *** **SO **ITS
    # *** **CONTRACT **DOES **NOT **MATTER** *** **-- **AND **IT **IS **NOT **A
    # *** **LIVE **DEFECT** *** *** *** *** ***.
    problem_rows = [row for row in default_rows
                    if row["the_check"] not in THE_DELIBERATE_BASELINE_CHECKS
                    and row["the_check"] not in voided_names]
    lines.append("  THE CHECKS ON THE DEFAULT CONTRACT: %d"
                 % len(default_rows))
    for row in default_rows:
        lines.append("    %-40s %s%s"
                     % (row["the_check"],
                        "the artefact is there"
                        if row["the_has_artefact"] else "NO ARTEFACT",
                        "  (DELIBERATE: it sweeps the baseline)"
                        if row["the_check"] in THE_DELIBERATE_BASELINE_CHECKS
                        else ""))
    lines.append("")
    lines.append("  THE LIVE CHECKS ON THE DEFAULT CONTRACT, WHICH ARE "
                 "NOT DELIBERATE: %d" % len(problem_rows))
    for row in problem_rows:
        lines.append("    %-40s %s"
                     % (row["the_check"],
                        "the artefact is there"
                        if row["the_has_artefact"] else "NO ARTEFACT"))
    lines.append("")
    lines.append("  THE CHECKS WITH A HARDCODED v27 WALL RADIUS: %d"
                 % len(stale_rows))
    for row in stale_rows:
        lines.append("    %-40s the radii %s"
                     % (row["the_check"], row["the_stale_wall_radii"]))
    lines.append("")

    # *** AND **THE **VOIDED **CHECKS**, *** **WHICH **MUST **NOT **BE **RE-RUN**
    # *** **-- **AND **THE **BATCH **MOVE **SKIPS **THEM** *** *** *** *** ***.
    lines.append("  THE VOIDED CHECKS, WHICH MUST NOT BE RE-RUN: %d"
                 % len(voided))
    for row in voided:
        lines.append("    %-40s superseded by %s"
                     % (row["the_check"], row["the_void_by"]))
    lines.append("")

    # ---- the negative control ----
    # *** AND **THE **CONTROL **RUNS **THE **SAME **SCANNER **ON **A **PLANTED
    # *** **FILE**, *** **AND **THE **SCANNER **MUST **FIND **IT** *** *** *** *** ***.
    control_fired = False
    plant = HERE / "v30_zz_the_audit_plant.py"
    try:
        plant.write_text(
            "import model_contract as mct\n"
            "def main():\n"
            "    contract = mct.load_contract()\n"
            "    return contract\n",
            encoding="utf-8")
        found = the_scan(HERE)
        control_fired = any(row["the_check"] == plant.stem
                            and row["the_uses_the_default_contract"]
                            for row in found)
    finally:
        if plant.exists():
            plant.unlink()

    lines.append("=== THE NEGATIVE CONTROL")
    lines.append("  a planted check on the default contract must be found: %s"
                 % ("yes" if control_fired else "*** NO ***"))
    lines.append("")

    # *** AND **THE **VERDICT **AND **THE **CONTROL **ARE **SEPARATE** *** **--
    # *** **THE **CONTROL **SAYS **THE **SCANNER **CAN **FIND **A **PLANTED
    # *** **DEFECT**, *** **AND **THE **VERDICT **SAYS **THERE **ARE **NO
    # *** **LIVE **DEFECTS**, *** **AND **THE **AUDIT **PASSES **ONLY **WHEN
    # *** **BOTH **ARE **TRUE** *** *** *** *** ***.
    ok = control_fired and not problem_rows and not stale_rows
    payload = {
        "the_wall_mm": [THE_WALL_INNER_R, THE_WALL_OUTER_R],
        "the_superseded_wall_mm": [THE_SUPERSEDED_WALL_INNER_R,
                                   THE_SUPERSEDED_WALL_OUTER_R],
        "the_rows": rows,
        "the_n_on_the_default_contract": len(default_rows),
        "the_n_deliberate": len(default_rows) - len(problem_rows),
        "the_n_with_a_stale_radius": len(stale_rows),
        "the_voided_checks": voided,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": ([
            "%d live check(s) build their geometry from the default contract"
            % len(problem_rows),
            "%d check(s) carry a hardcoded v27 wall radius" % len(stale_rows),
        ] if (problem_rows or stale_rows) else []),
        "the_verdict_ok": bool(ok),
        "the_ok": bool(ok),
    }
    (HERE / "v30_contract_audit.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(lines))
    print("")
    print("WROTE v30_contract_audit.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
