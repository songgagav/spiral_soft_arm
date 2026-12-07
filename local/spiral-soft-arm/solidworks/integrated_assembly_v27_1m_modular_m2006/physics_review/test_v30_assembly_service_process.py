"""THE **PROCESS **DOCUMENT's **REGRESSION **TESTS**.

WHAT THESE PROTECT
------------------
  1. THE ACCEPTANCE CRITERIA ARE PRESENT AND MEASURED. The tool list
     says what to use; the acceptance table says what to measure and
     what passes. A document with tools but no acceptance criteria
     cannot be used to accept a rebuild.

  2. EVERY THRESHOLD IS A MEASURED NUMBER, NOT A ROUNDED FIGURE. A
     threshold written by hand is a guess with a decimal point, and it
     belongs to no candidate in particular.

  3. A MISSING MEASUREMENT DOES NOT BECOME A ZERO. A row whose
     measurement is absent is left out, not printed as "0.000".

  4. THE CRITERIA SURVIVE THE DOCUMENT. A section that is computed and
     then dropped by the writer is a section nobody has.

  5. THE NEGATIVE CONTROL FIRES. An audit with a clearance removed must
     lose that row, so the table cannot report a threshold it does
     not have.

Run: python test_v30_assembly_service_process.py
"""
from __future__ import annotations

import copy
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

import v30_assembly_service_process as proc  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402


def _the_audit(candidate: str = "v27") -> dict:
    contract = kit.the_contract(candidate)
    return proc._load_audit(contract)


# *** AND *** **THE **DOCUMENT **IS **BUILT **ONCE** *** *** *** *** *** --
# *** **IT **TAKES **MINUTES, *** **AND **TWO **TESTS **WANT **IT** *** *** *** *** ***.
_THE_DOCUMENTS = {}


def _the_document(candidate: str = "v27") -> str:
    """THE **PROCESS **DOCUMENT**, *** **BUILT **ONCE **PER **CANDIDATE**
    *** *** *** *** ***.
    """
    if candidate not in _THE_DOCUMENTS:
        contract = kit.the_contract(candidate)
        _THE_DOCUMENTS[candidate] = proc.the_process_document(contract)
    return _THE_DOCUMENTS[candidate]


class TestTheAcceptanceCriteria(unittest.TestCase):
    """THE **ACCEPTANCE **CRITERIA **MUST **EXIST **AND **BE **MEASURED**
    *** *** *** *** ***.
    """

    def test_the_criteria_are_not_empty(self) -> None:
        """THE **TABLE **MUST **HAVE **ROWS** *** *** *** *** ***.
        """
        rows = proc._the_acceptance_criteria(_the_audit())
        self.assertGreaterEqual(
            len(rows), 6,
            "the acceptance criteria have only %d rows -- a tool list "
            "without acceptance criteria cannot be used to accept a "
            "rebuild" % len(rows))

    def test_every_row_has_all_four_parts(self) -> None:
        """EVERY **ROW **MUST **SAY **WHAT **TO **DO**, **WHAT **TO
        *** **MEASURE**, **WHAT **PASSES**, **AND **WITH **WHAT**
        *** *** *** *** ***.
        """
        for row in proc._the_acceptance_criteria(_the_audit()):
            self.assertEqual(len(row), 4,
                             "the row %r does not have four parts" % (row,))
            for part in row:
                self.assertTrue(str(part).strip(),
                                "the row %r has an empty part" % (row,))

    def test_every_threshold_carries_a_number(self) -> None:
        """EVERY **THRESHOLD **MUST **CARRY **A **NUMBER** *** *** *** *** *** --
        *** **A **THRESHOLD **WITHOUT **A **NUMBER **IS **A **VERDICT
        *** **WITHOUT **A **CRITERION** *** *** *** *** ***.
        """
        import re
        for row in proc._the_acceptance_criteria(_the_audit()):
            self.assertIsNotNone(
                re.search(r"[0-9]+\.[0-9]+", str(row[2])),
                "the threshold %r carries no measured number" % row[2])

    def test_a_missing_measurement_drops_the_row(self) -> None:
        """A **MISSING **MEASUREMENT **MUST **DROP **THE **ROW**, *** **NOT
        *** **PRINT **A **ZERO** *** *** *** *** ***.
        """
        audit = copy.deepcopy(_the_audit())
        audit["service"]["arm_removal_sweep"]["minimum_clearance_mm"] = None
        rows = proc._the_acceptance_criteria(audit)
        for row in rows:
            self.assertNotIn("臂体与护罩", str(row[1]),
                             "the row survived a missing measurement")
        for row in rows:
            self.assertNotIn("0.000", str(row[2]),
                             "a missing measurement became a zero: %r" % (row,))


class TestTheCriteriaReachTheDocument(unittest.TestCase):
    """THE **CRITERIA **MUST **SURVIVE **INTO **THE **DOCUMENT** *** *** *** *** ***.
    """

    def test_the_document_prints_the_section(self) -> None:
        """THE **DOCUMENT **MUST **CARRY **THE **SECTION** *** *** *** *** ***.
        """
        text = _the_document()
        self.assertIn("## 6b. 合格判据", text,
                      "the document does not carry the acceptance criteria")

    def test_the_document_prints_the_measured_thresholds(self) -> None:
        """THE **DOCUMENT **MUST **PRINT **THE **MEASURED **THRESHOLDS** *** *** *** *** ***.
        """
        audit = _the_audit()
        text = _the_document()
        rows = proc._the_acceptance_criteria(audit)
        for row in rows:
            self.assertIn(str(row[2]), text,
                          "the document does not print the threshold %r"
                          % row[2])


class TestTheNegativeControl(unittest.TestCase):
    """THE **CHECKS **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    """

    def test_the_threshold_check_can_distinguish(self) -> None:
        """THE **"THE **DOCUMENT **PRINTS **THE **THRESHOLD" **CHECK **MUST
        *** **BE **ABLE **TO **REJECT** *** *** *** *** ***.
        """
        # *** AND *** **A **CONTROL **THAT **ONLY **CHECKS **A **STRING
        # *** **AGAINST **ITSELF **CAN **NEVER **FAIL** *** *** *** *** *** --
        # *** **SO **THE **CONTROL **IS **A **PERTURBED **THRESHOLD**, *** **AND
        # *** **THE **PREDICATE **MUST **SAY **NO** *** *** *** *** ***.
        audit = _the_audit()
        text = _the_document()
        rows = proc._the_acceptance_criteria(audit)
        thresholds = [str(row[2]) for row in rows]
        self.assertTrue(thresholds, "there are no thresholds to check")
        for threshold in thresholds:
            self.assertIn(threshold, text)
            # *** AND *** **NOW **THE **PERTURBED **VALUE** *** *** *** *** ***.
            perturbed = threshold.replace("0", "9", 1)
            if perturbed == threshold:
                perturbed = threshold + "9"
            self.assertNotIn(
                perturbed, text,
                "the threshold check cannot tell %r from %r"
                % (threshold, perturbed))

    def test_the_missing_measurement_control_fires(self) -> None:
        """THE **"A **MISSING **MEASUREMENT **DROPS **THE **ROW" **CHECK
        *** **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
        """
        # *** AND *** **THE **CONTROL **IS **THE **DAMAGED **AUDIT** *** *** *** *** *** --
        # *** **AND **IT **MUST **ACTUALLY **CHANGE **THE **RESULT** *** *** *** *** ***.
        audit = copy.deepcopy(_the_audit())
        before = len(proc._the_acceptance_criteria(audit))
        audit["service"]["arm_removal_sweep"]["minimum_clearance_mm"] = None
        after = len(proc._the_acceptance_criteria(audit))
        self.assertLess(
            after, before,
            "removing a measurement did not remove a row -- the check "
            "cannot fire")


if __name__ == "__main__":
    unittest.main()
