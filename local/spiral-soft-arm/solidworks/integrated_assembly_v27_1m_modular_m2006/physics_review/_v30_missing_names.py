"""THE **PROBE**: *** **EVERY **COMPONENT **THAT **HAS **NO **CHINESE
*** **NAME** *** *** *** *** ***.

*** AND (2026-12-18) *** **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.
*** AND *** **THE **DOCUMENT **REFUSES **TO **PRINT **A **RAW **PART
*** **IDENTIFIER**, *** **AND **IT **HAS **BEEN **FAILING **ONE **NAME
*** **AT **A **TIME** *** **-- **SO **THIS **PROBE **FINDS **THEM
*** **ALL **AT **ONCE** *** *** *** *** ***.

Run:  python.exe -X utf8 _v30_missing_names.py
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_service_steps_zh as zh  # noqa: E402
import v30_assembly_service_process as asp  # noqa: E402
import v30_machine_contract as machine  # noqa: E402
import model_contract as mct  # noqa: E402


def main() -> int:
    contract = mct.load_contract(mct.PARAMETERS_PATH,
                                 overlay=machine.the_v30_machine_contract())
    components = asp._the_components(contract)
    print("  the components: %d" % len(components))
    missing = []
    for name in sorted(components):
        try:
            zh.the_component(name)
        except KeyError:
            missing.append(name)
    print("  the components without a Chinese name: %d" % len(missing))
    for name in missing:
        print("    %s" % name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
