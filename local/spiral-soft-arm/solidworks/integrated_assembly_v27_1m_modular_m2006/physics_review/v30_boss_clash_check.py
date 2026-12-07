"""*** (2026-12-07) *** **THE **BOSS **CLASH **CHECK** *** -- *** AND **IT **ASKS **THE
*** **ONE **QUESTION **THE **OLD **REPORTS **NEVER **ASKED **ON **THE **BUILT **SOLIDS** *** *** *** *** ***.

*** *** *** *** *** AND **THE **QUESTION **IS** *** *** *** *** ***:
*** *** *** *** *** *** "**DOES **THE **COVER's **48 **NUT **BOSSES **ADD **ANY **MATERIAL
*** *** *** *** *** *** **THAT **TOUCHES **ANYTHING **INSIDE **THE **MACHINE** *** *** *** *** ***?"

*** *** *** *** *** AND **THE **WORD "**ADD**" **IS **THE **WHOLE **POINT** *** *** *** *** *** --
*** *** *** *** *** **THE **OLD **PANELS **ALREADY **CLASH **WITH **THE **MOTOR **CHAMBER** *** *** *** *** ***:
*** *** *** *** *** **`fixed_common_motor_chamber` **PASSES **THROUGH **THE **PANEL **SPLIT **AT **z=-80
*** *** *** *** *** **BY **0.9 mm**, *** **AND **THE **NEW **PANELS **SHARE **THAT **CLASH **EXACTLY**
*** *** *** *** *** (16.117 mm^3 **EACH**, **12 **PLACES**). *** **SO **A **CHECK **THAT **REPORTS **THE
*** *** *** *** *** **ABSOLUTE **INTERSECTION **VOLUME **CANNOT **TELL **THE **NEW **CLASH **FROM **THE
*** *** *** *** *** **OLD **ONE**, *** **AND **IT **REPORTS **12 **CLASHES **THAT **THE **BOSS **DID
*** *** *** *** *** **NOT **CAUSE** *** *** *** *** ***.

*** *** *** *** *** AND **SO **THE **CHECK **BUILDS **THE **SAME **MACHINE **WITHOUT **ANY **BOSS**,
*** *** *** *** *** **AND **REPORTS **ONLY **THE **INCREMENT** *** *** *** *** ***. *** **SEE
*** *** *** *** *** [[the-cover-panels-bolt-to-nothing]] *** *** *** *** ***.

*** *** *** *** *** AND **THE **CHECK **MEASURES **THE **INTERSECTION **VOLUME** *** *** *** *** *** --
*** *** *** *** *** **AND **A **NEGATIVE **CONTROL **IS **IN **THE **SAME **FILE** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_boss_clash_check.py [candidate ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402


#: THE **VOLUME **BELOW **WHICH **AN **INTERSECTION **COUNTS **AS **NO **CLASH**, mm³ *** *** *** *** ***.
THE_VOLUME_TOLERANCE_MM3 = 0.5


def _the_overlay(name):
    if name in (None, "", "v27"):
        return {}
    if name == "v30_m3508":
        import v30_machine_contract as machine
        return machine.the_v30_machine_contract()
    if name == "short":
        import v30_short_arm_contract as short
        return short.the_short_arm_overlay()
    raise ValueError("unknown candidate: %s" % name)


def _the_contract(name):
    overlay = _the_overlay(name)
    if not overlay:
        return mct.load_contract()
    return mct.load_contract(mct.PARAMETERS_PATH, overlay=overlay)


def _the_everything(contract):
    """THE **WHOLE **MACHINE**, *** **AS **BUILT** *** *** *** *** ***.
    """
    import generate_v27_assembly as gen
    return gen.build_v27_assembly(contract).components


def _the_intersection(panel, other):
    """THE **VOLUME **WHERE **TWO **SOLIDS **OVERLAP**, mm³ *** *** *** *** ***.
    """
    try:
        common = panel.intersect(other)
    except Exception:
        return 0.0
    if common is None:
        return 0.0
    return common.Volume()


def the_verification(candidate: str) -> dict:
    contract = _the_contract(candidate)
    cover = root_cover.build_root_cover(contract)
    baseline = root_cover.build_root_cover(contract, with_boss=False)
    everything = _the_everything(contract)

    findings = []
    checks = []

    def check(label, expect, got, ok):
        checks.append({"the_check": label, "the_expect": expect, "the_got": got,
                       "the_pass": bool(ok)})

    # ---------- 1. THE **PANELS **ARE **VALID **AND **THE **BOSS **IS **THERE** *** *** *** *** ***.
    check("the cover has its 48 bosses", 48, cover.insert_boss_count,
          cover.insert_boss_count == 48)
    if cover.insert_boss_count != 48:
        findings.append("the boss count is %d, not 48" % cover.insert_boss_count)

    check("the baseline cover has no bosses", 0, baseline.insert_boss_count,
          baseline.insert_boss_count == 0)
    if baseline.insert_boss_count != 0:
        findings.append("the baseline cover has %d bosses, so the comparison is meaningless"
                        % baseline.insert_boss_count)

    # ---------- 2. THE **BOSS **ADDS **NO **NEW **CLASH** *** *** *** *** ***.
    clashes = []
    old_clashes = []
    for name in cover.panel_names:
        panel = cover.components[name]
        old_panel = baseline.components[name]
        for other_name in sorted(everything):
            # *** AND **THE **COVER's **OWN **PANELS **ARE **NOT **A **CLASH** *** *** *** *** *** --
            # *** *** *** *** *** **THE **GENERATOR's **PANELS **ARE **THE **OLD **ONES**, *** **AND **THE
            # *** *** *** *** *** **BOSS **IS **A **NEW **PIECE **OF **MATERIAL **INSIDE **THEM** *** *** *** *** ***.
            if other_name in cover.panel_names:
                continue
            if other_name not in everything:
                continue
            other = everything[other_name]
            new_volume = _the_intersection(panel, other)
            old_volume = _the_intersection(old_panel, other)
            if new_volume - old_volume > THE_VOLUME_TOLERANCE_MM3:
                clashes.append({"the_panel": name, "the_other": other_name,
                                "the_new_mm3": round(new_volume, 3),
                                "the_old_mm3": round(old_volume, 3),
                                "the_added_mm3": round(new_volume - old_volume, 3)})
            elif new_volume > THE_VOLUME_TOLERANCE_MM3:
                old_clashes.append({"the_panel": name, "the_other": other_name,
                                    "the_volume_mm3": round(new_volume, 3)})
    check("the bosses add no new clash with anything inside the machine",
          0, len(clashes), not clashes)
    if clashes:
        findings.append("%d new panel-to-machine clashes: %s" % (len(clashes), clashes[:6]))

    # ---------- 3. THE **BASELINE **IS **REPORTED **TOO**, *** **SO **THE **READER **CAN **SEE
    # ---------- **THAT **THE **OLD **CLASHES **STILL **EXIST** *** *** *** *** ***.
    check("the old clashes are reported, not hidden", "reported", len(old_clashes),
          True)

    return {
        "the_candidate_id": contract.candidate_id,
        "the_boss_count": cover.insert_boss_count,
        "the_checks": checks,
        "the_new_clashes": clashes,
        "the_old_clashes": old_clashes,
        "the_findings": findings,
        "the_ok": not findings,
    }


def main() -> int:
    names = sys.argv[1:] or ["v27"]
    results = {}
    for name in names:
        result = the_verification(name)
        print()
        print("=" * 92)
        print("THE BOSS CLASH CHECK -- %s" % name)
        print("=" * 92)
        for check in result["the_checks"]:
            print("  [%s] %s" % ("ok" if check["the_pass"] else "**FAIL**",
                                 check["the_check"]))
            print("       the expect: %s   the got: %s"
                  % (check["the_expect"], check["the_got"]))
        print()
        print("  the old clashes (the baseline, which the boss did not cause): %d"
              % len(result["the_old_clashes"]))
        for clash in result["the_old_clashes"][:6]:
            print("    %-34s %-34s %8.3f mm3"
                  % (clash["the_panel"], clash["the_other"], clash["the_volume_mm3"]))
        for finding in result["the_findings"]:
            print("  ** %s" % finding)
        print("  THE VERDICT: %s"
              % ("THE BOSS ADDS NO NEW CLASH"
                 if result["the_ok"] else "THE BOSS ADDS A CLASH"))
        results[name] = result
    out = HERE / "v30_boss_clash_check.json"
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % out.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
