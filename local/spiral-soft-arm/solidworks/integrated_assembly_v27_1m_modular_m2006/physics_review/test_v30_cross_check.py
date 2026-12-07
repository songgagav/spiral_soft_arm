"""THE **CROSS-CHECK's **REGRESSION **TESTS**.

WHAT THESE PROTECT
------------------
  1. THE THREE DOCUMENTS AGREE ON EVERY SHARED NUMBER. The three
     deliveries are generated separately, one per candidate, by the same
     generator. A literal that is right for the v27 and wrong for the
     M3508 is invisible inside each document, because each one is
     internally consistent. Only a comparison finds it.

  2. A PLANTED INCONSISTENCY IS FOUND. Otherwise the comparison is a
     check that cannot fail.

  3. THE COMPARISON READS THE FINISHED DOCUMENT. A cross-validation
     that reads the module which wrote the file compares the module to
     itself, and the file may have been edited or stale.

  4. A MISSING DOCUMENT IS A FAILURE, NOT A SKIP. A cross-check that
     quietly ignores a candidate it cannot read reports a pass it did
     not earn.

  5. THE CANDIDATE-SPECIFIC NUMBERS REALLY DIFFER. If the v27's and the
     M3508's G2 blocked volume became the same number, the generator
     would be carrying a literal again, and the shared-number check
     would not see it.

Run: python test_v30_cross_check.py
"""
from __future__ import annotations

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

import v30_cross_check as cross  # noqa: E402


class TestTheDocumentsAgree(unittest.TestCase):
    """THE **THREE **FINISHED **DOCUMENTS **MUST **AGREE **ON **THE
    *** **SHARED **NUMBERS** *** *** *** *** ***.
    """

    def test_the_shared_numbers_agree(self) -> None:
        """EVERY **SHARED **NUMBER **MUST **BE **THE **SAME **ON **ALL
        *** **THREE **CANDIDATES** *** *** *** *** ***.
        """
        result = cross.the_cross_check()
        self.assertEqual(
            result["the_n_findings"], 0,
            "the three documents disagree: %s" % result["the_findings"])

    def test_every_shared_number_is_printed(self) -> None:
        """EVERY **NUMBER **THE **CHECK **LOOKS **FOR **MUST **ACTUALLY
        *** **APPEAR **IN **EVERY **DOCUMENT** *** *** *** *** *** --
        *** **A **PATTERN **THAT **STOPPED **MATCHING **IS **A **MISSING
        *** **NUMBER**, *** **NOT **A **SKIP** *** *** *** *** ***.
        """
        for name in cross.CANDIDATES:
            numbers = cross.the_shared_numbers(name)
            for key, _pattern, label in cross.THE_SHARED_PATTERNS:
                self.assertIsNotNone(
                    numbers[key],
                    "the %s's document does not print %s" % (name, label))

    def test_the_candidate_specific_numbers_differ(self) -> None:
        """THE **G2's **BLOCKED **VOLUME **MUST **DIFFER **BETWEEN **THE
        *** **v27 **AND **THE **M3508** *** *** *** *** *** -- *** **IF **IT
        *** **DID **NOT, **THE **GENERATOR **WOULD **BE **CARRYING **A
        *** **LITERAL **AGAIN** *** *** *** *** ***.
        """
        numbers = cross.the_shared_numbers("v27")
        m3508 = cross.the_shared_numbers("v30_m3508")
        self.assertNotEqual(numbers["the_g2_block_mm3"],
                            m3508["the_g2_block_mm3"],
                            "the two candidates carry the same G2 volume -- "
                            "that is a literal, not a measurement")

    def test_every_candidate_specific_number_is_printed(self) -> None:
        """EVERY **CANDIDATE-SPECIFIC **NUMBER **MUST **APPEAR **IN
        *** **EVERY **DOCUMENT** *** *** *** *** *** -- *** **AND **A
        *** **NUMBER **THAT **IS **MISSING **MUST **NOT **BE **SKIPPED
        *** **SILENTLY** *** *** *** *** ***.
        """
        for name in cross.CANDIDATES:
            numbers = cross.the_shared_numbers(name)
            for key, _pattern, label in cross.THE_CANDIDATE_SPECIFIC_PATTERNS:
                self.assertIsNotNone(
                    numbers[key],
                    "the %s's document does not print %s" % (name, label))

    def test_the_dovetail_lock_counts_differ(self) -> None:
        """THE **DOVETAIL **LOCK **COUNT **MUST **DIFFER **BETWEEN **THE
        *** **v27 **AND **THE **M3508** *** *** *** *** *** -- *** **THE
        *** **M3508's **ARM **IS **LONGER **AND **HAS **MORE **SEGMENTS**
        *** *** *** *** ***.
        """
        numbers = cross.the_shared_numbers("v27")
        m3508 = cross.the_shared_numbers("v30_m3508")
        self.assertNotEqual(numbers["the_dovetail_lock_count"],
                            m3508["the_dovetail_lock_count"],
                            "the two candidates carry the same dovetail lock "
                            "count -- that is a literal, not a measurement")

    def test_the_dovetail_pin_counts_differ(self) -> None:
        """THE **DOVETAIL **CROSS-PIN **COUNT **MUST **DIFFER **BETWEEN **THE
        *** **v27 **AND **THE **M3508** *** *** *** *** *** -- *** **IT **IS
        *** **THE **SEGMENT **COUNT **MINUS **ONE**, *** **AND **THE
        *** **M3508's **ARM **IS **LONGER** *** *** *** *** ***.
        """
        numbers = cross.the_shared_numbers("v27")
        m3508 = cross.the_shared_numbers("v30_m3508")
        self.assertNotEqual(numbers["the_dovetail_pin_count"],
                            m3508["the_dovetail_pin_count"],
                            "the two candidates carry the same dovetail pin "
                            "count -- that is a literal, not a measurement")

    def test_the_document_matches_the_cad(self) -> None:
        """THE **DOCUMENT's **DOVETAIL **LOCK **COUNT **MUST **EQUAL **THE
        *** **CAD's** *** *** *** *** *** -- *** **THIS **IS **THE **CHECK
        *** **THAT **COMPARES **A **DOCUMENT **AGAINST **THE **GEOMETRY
        *** **IT **DESCRIBES**, *** **NOT **AGAINST **ANOTHER **DOCUMENT**
        *** *** *** *** ***.
        """
        result = cross.the_cross_check()
        self.assertEqual(
            result["the_n_findings"], 0,
            "the documents and the CAD disagree: %s" % result["the_findings"])


class TestTheNegativeControl(unittest.TestCase):
    """THE **CHECKS **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    """

    def test_a_planted_inconsistency_is_found(self) -> None:
        """A **PLANTED **INCONSISTENCY **MUST **BE **REPORTED** *** *** *** *** ***.
        """
        control = cross.the_negative_control()
        self.assertTrue(control["a_planted_inconsistency_is_found"],
                        "the cross-check cannot fire")

    def test_the_clean_check_passes(self) -> None:
        """THE **MODULE's **OWN **CONTROL **MUST **PASS** *** *** *** *** ***.
        """
        control = cross.the_negative_control()
        self.assertTrue(control["the_ok"], "the control failed: %s" % control)


class TestAMissingDocumentIsAFailure(unittest.TestCase):
    """A **CROSS-CHECK **THAT **SKIPS **A **CANDIDATE **IT **CANNOT
    *** **READ **REPORTS **A **PASS **IT **DID **NOT **EARN** *** *** *** *** ***.
    """

    def test_a_missing_document_raises(self) -> None:
        """A **MISSING **DELIVERY **DOCUMENT **MUST **RAISE** *** *** *** *** ***.
        """
        original = cross.THE_DELIVERY_DIRECTORIES["v27"]
        try:
            cross.THE_DELIVERY_DIRECTORIES["v27"] = HERE / "a_directory_that_is_not_there"
            with self.assertRaises(FileNotFoundError):
                cross.the_shared_numbers("v27")
        finally:
            cross.THE_DELIVERY_DIRECTORIES["v27"] = original


if __name__ == "__main__":
    unittest.main()
