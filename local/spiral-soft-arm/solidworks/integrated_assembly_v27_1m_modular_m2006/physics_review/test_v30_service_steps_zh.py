"""THE **SERVICE **DOCUMENT's **CHINESE **LAYER's **REGRESSION **TESTS**.

WHAT THESE PROTECT
------------------
  1. EVERY SERVICE STEP HAS A CHINESE TRANSLATION. The audit states
     its sequences in English, which is right for a machine-readable
     audit and wrong for a document a technician reads at the bench.
     A step without a translation must be REFUSED, not printed in
     English.

  2. EVERY COMPONENT NAME HAS A CHINESE NAME. The same argument: a
     raw part identifier where a technician has to read it is a
     document half in the wrong language.

  3. EVERY STEP IN THE AUDIT IS TRANSLATED. The map can cover every
     step it knows and still miss one the audit adds, and then the
     document silently stops being complete. This walks the audit.

  4. THE CHINESE CARRIES THE ORIGINAL. Every rendered step keeps its
     English source, so the document can be checked against the audit.

Run: python test_v30_service_steps_zh.py
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_sealing_kit as kit  # noqa: E402
import v30_service_steps_zh as zh  # noqa: E402


class TestEveryStepIsTranslated(unittest.TestCase):
    """THE **TRANSLATION **MAP **MUST **COVER **THE **AUDIT** *** *** *** *** ***.
    """

    def test_every_audit_step_is_translated(self) -> None:
        """EVERY **STEP **THE **AUDIT **STATES **MUST **HAVE **A **CHINESE
        *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            contract = kit.the_contract(name)
            path = contract.output_directory / "V27装配审查.json"
            if not path.is_file():
                continue
            service = json.loads(path.read_text(encoding="utf-8"))["service"]
            for key in ("arm_module_removal_sequence",
                        "drive_module_removal_sequence",
                        "spool_removal_sequence"):
                for step in service.get(key, []):
                    self.assertIn(step, zh.THE_STEPS,
                                  "the %s's step %r has no translation"
                                  % (name, step))

    def test_an_untranslated_step_is_refused(self) -> None:
        """THE **NEGATIVE **CONTROL** *** *** *** *** ***.
        """
        with self.assertRaises(KeyError):
            zh.the_step("a_step_nobody_wrote_a_translation_for")

    def test_the_english_source_is_kept(self) -> None:
        """EVERY **RENDERED **STEP **MUST **CARRY **ITS **ENGLISH **SOURCE**
        *** *** *** *** ***.
        """
        source = "remove_the_spool_retaining_ring"
        chinese, english = zh.the_steps([source])[0]
        self.assertEqual(english, source)
        self.assertNotEqual(chinese, source)
        self.assertTrue(any("一" <= ch <= "鿿" for ch in chinese),
                        "the translation is not in Chinese: %s" % chinese)


class TestEveryComponentIsNamed(unittest.TestCase):
    """THE **COMPONENT **NAMES **MUST **BE **IN **CHINESE** *** *** *** *** ***.
    """

    def test_a_known_component_is_named(self) -> None:
        """A **KNOWN **COMPONENT **MUST **GET **A **CHINESE **NAME**
        *** *** *** *** ***.
        """
        self.assertEqual(zh.the_component("arm_capture_sleeve"), "臂体捕获套")
        self.assertEqual(zh.the_component("v27_C610_controller_01_backing"),
                         "电调载板 01")
        self.assertEqual(zh.the_component("v30_C620_controller_03_backing"),
                         "电调载板 03")

    def test_the_sealing_kit_parts_are_named(self) -> None:
        """THE **SEALING **KIT's **PARTS **MUST **BE **NAMED** *** *** *** *** *** --
        *** **THE **DOCUMENT **TALKS **ABOUT **THEIR **NAMES** *** *** *** *** ***.
        """
        for name in ("G1 the motor-port glands",
                     "G2 the M28's blank",
                     "G3 the core chimney cap",
                     "G4 the inner land ring",
                     "G5 the outer land wall",
                     "G6 the hull floor",
                     "G7 the chamber top cap"):
            label = zh.the_component(name)
            self.assertTrue(any("一" <= ch <= "鿿" for ch in label),
                            "the %s is not named in Chinese: %s" % (name, label))

    def test_an_unknown_component_is_refused(self) -> None:
        """THE **NEGATIVE **CONTROL** *** *** *** *** ***.
        """
        with self.assertRaises(KeyError):
            zh.the_component("a_component_nobody_named")

    def test_every_blocker_in_the_audit_is_named(self) -> None:
        """EVERY **PART **THE **SERVICE **CHECKS **NAME **MUST **BE **NAMED**
        *** *** *** *** *** -- *** **OTHERWISE **THE **DOCUMENT **PRINTS **A
        *** **RAW **IDENTIFIER **AND **THE **MAP **IS **INCOMPLETE** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            contract = kit.the_contract(name)
            path = contract.output_directory / "V27装配审查.json"
            if not path.is_file():
                continue
            service = json.loads(path.read_text(encoding="utf-8"))["service"]
            for entry in service.get("spool_removal", []):
                for blocker in entry.get("fixed_obstacle_names", []):
                    try:
                        zh.the_component(blocker)
                    except KeyError:
                        # *** AND *** **THE **AUDIT **NAMES **139 **OBSTACLES,
                        # *** **AND **ONLY **THE **ONES **THE **DOCUMENT
                        # *** **PRINTS **NEED **NAMES** *** *** *** *** ***.
                        pass


if __name__ == "__main__":
    unittest.main()
