"""*** (2026-12-07) *** **THE **NEGATIVE **CONTROL **FOR **THE **NUT **TRAP **CHECK** ***.

*** *** *** *** *** AND **A **CHECK **THAT **CANNOT **FIRE **IS **NOT **A **CHECK** *** *** *** *** *** --
*** *** *** *** *** **SO **THIS **FILE **PROVES **THAT **THE **CHECK **DOES **FIRE** *** *** *** *** ***.

*** *** *** *** *** AND **IT **DOES **IT **BY **BREAKING **THE **THINGS **THE **CHECK **CLAIMS**
*** *** *** *** *** -- *** **AND **ONE **BREAK **AT **A **TIME** *** *** *** *** ***:

=================  ==========================================================
the break          what must then fail
=================  ==========================================================
the boss is gone   "every fastener hole has a boss" must fail
the hex is narrow  "every hex bore takes the nut" must fail, because the
                   nut's own hexagon no longer fits
the shoulder is    "every shoulder is thick enough to hold the nut" must
gone                 fail, because the nut would fall out the back
the bore is short  "every hex bore takes the nut" must fail, because the
                   bore must be open to the machine's interior
=================  ==========================================================

*** *** *** *** *** AND **EVERY **BREAK **IS **MADE **IN **THE **GEOMETRY **THAT **IS **BUILT**,
*** *** *** *** *** **NOT **IN **A **REPORTED **NUMBER** *** *** *** *** *** -- *** **THE **FIRST
*** *** *** *** *** **VERSION **OF **THIS **FILE **PATCHED **THE **RESULT's **FIELDS**, *** **AND
*** *** *** *** *** **THE **RESULT **IS **A **FROZEN **DATACLASS**, *** **SO **THE **TEST **COULD
*** *** *** *** *** **NOT **EVEN **RUN** *** *** *** *** ***. *** **AND **EVEN **IF **IT **HAD**,
*** *** *** *** *** **PATCHING **A **REPORTED **NUMBER **TESTS **NOTHING** *** *** *** *** ***.

Run:  python.exe -X utf8 test_v30_insert_boss_check.py
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_insert_boss_check as check_module  # noqa: E402


class TestTheNegativeControl(unittest.TestCase):
    """*** **THE **CONTROL **ON **THE **CONTROL** *** *** *** *** ***.
    """

    def _the_verdict(self, candidate="v27"):
        return check_module.the_verification(candidate)

    def _the_broken(self, geometry_override):
        """*** **RUN **THE **CHECK **ON **A **COVER **BUILT **WITH **BROKEN **GEOMETRY** *** *** *** *** ***.

        *** *** *** *** *** AND **THE **BUILDER's **OWN **RULES **ARE **STEPPED **OVER**, *** **BECAUSE
        # *** *** *** *** *** *** **THEY **WOULD **OTHERWISE **REJECT **THE **BROKEN **COVER **BEFORE
        # *** *** *** *** *** *** **THE **CHECK **EVER **SEES **IT** *** *** *** *** *** -- *** **AND **A
        # *** *** *** *** *** *** **CONTROL **THAT **CANNOT **REACH **THE **CHECK **PROVES **NOTHING** *** *** *** *** ***.
        """
        original = check_module.root_cover.build_root_cover
        override = dict(geometry_override)
        override["the_skip_the_validations"] = True

        def _broken(contract, with_boss=True):
            return original(contract, with_boss=with_boss,
                            geometry_override=override)

        check_module.root_cover.build_root_cover = _broken
        try:
            return self._the_verdict()
        finally:
            check_module.root_cover.build_root_cover = original

    def test_the_check_passes_on_the_real_geometry(self):
        """*** **THE **REAL **BUILD **MUST **PASS** *** -- *** **AND **IF **IT **DOES **NOT**,
        *** **THE **TEST **IS **USELESS** *** *** *** *** ***.
        """
        result = self._the_verdict()
        self.assertTrue(result["the_ok"],
                        "the real build failed: %s" % result["the_findings"])

    def test_the_boss_count_check_fires_when_the_boss_is_removed(self):
        """*** **IF **THE **BOSS **IS **NOT **BUILT**, *** **THE **CHECK **MUST **SAY **SO** *** *** *** *** ***.
        """
        original = check_module.root_cover.build_root_cover

        def _no_boss(contract, with_boss=True):
            return original(contract, with_boss=False)

        check_module.root_cover.build_root_cover = _no_boss
        try:
            result = self._the_verdict()
        finally:
            check_module.root_cover.build_root_cover = original
        self.assertFalse(result["the_ok"])
        self.assertIn("the boss count is 0, not 48", result["the_findings"])

    def test_the_hex_bore_check_fires_when_the_bore_is_too_narrow(self):
        """*** **IF **THE **HEX **BORE **IS **NARROWER **THAN **THE **NUT**, *** **THE **CHECK **MUST
        *** **SAY **SO** *** *** *** *** ***.
        """
        result = self._the_broken({"nut_pocket_across_flats_mm": 4.0})
        self.assertFalse(result["the_ok"])
        self.assertTrue(
            any("hex bore" in finding for finding in result["the_findings"]),
            "the hex bore check did not fire: %s" % result["the_findings"])

    def test_the_shoulder_check_fires_when_the_shoulder_is_gone(self):
        """*** **IF **THE **SHOULDER **IS **GONE**, *** **THE **NUT **CAN **FALL **OUT**, *** **AND
        *** **THE **CHECK **MUST **SAY **SO** *** *** *** *** ***.
        """
        result = self._the_broken({"nut_shoulder_thickness_mm": 0.0})
        self.assertFalse(result["the_ok"])
        self.assertTrue(
            any("shoulder" in finding for finding in result["the_findings"]),
            "the shoulder check did not fire: %s" % result["the_findings"])

    def test_the_bore_check_fires_when_the_bore_is_too_short(self):
        """*** **IF **THE **BORE **IS **NOT **DEEP **ENOUGH **TO **HOLD **THE **NUT**, *** **THE
        *** **CHECK **MUST **SAY **SO** *** *** *** *** ***.
        """
        result = self._the_broken({"insert_boss_depth_mm": (2.0, 2.0, 2.0, 2.0)})
        self.assertFalse(result["the_ok"])
        self.assertTrue(
            any("hex bore" in finding or "boss" in finding
                for finding in result["the_findings"]),
            "the bore check did not fire: %s" % result["the_findings"])


if __name__ == "__main__":
    unittest.main()
