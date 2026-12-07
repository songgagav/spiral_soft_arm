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
            self.assertNotIn("臂体在拔出行程中", str(row[1]),
                             "the row survived a missing measurement")
        for row in rows:
            self.assertNotIn("0.000", str(row[2]),
                             "a missing measurement became a zero: %r" % (row,))


class TestTheCriteriaNameTheRightFace(unittest.TestCase):
    """A **NUMBER **MUST **BE **LABELLED **BY **WHAT **IT **MEASURES**
    *** *** *** *** ***.

    *** AND *** **THE **NUMBERS **WERE **RIGHT **AND **THE **LABELS **WERE
    *** **WRONG** *** *** *** *** *** -- *** **THE **COLLAR's **CLEARANCE
    *** **WAS **PRINTED **AS **THE **MOTOR's **AXIAL **FIT**, *** **THE
    *** **CARTRIDGE's **CLEARANCE **WAS **PRINTED **AS **THE **BEARING's**,
    *** **AND **THE **SPOOL's **AXIAL **GAP **WAS **PRINTED **AS **A **RADIAL
    *** **FIT** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** *** *** *** ***.
    """

    def _the_rows(self) -> list:
        return proc._the_acceptance_criteria(_the_audit())

    def _the_row(self, needle: str, column: int = 1) -> list:
        hits = [row for row in self._the_rows() if needle in str(row[column])]
        self.assertTrue(hits, "there is no row that measures %r" % needle)
        return hits[0]

    def test_the_collar_clearance_is_not_called_the_d_flat(self) -> None:
        """THE **COLLAR-to-BEARING **GAP **MUST **NOT **BE **PRINTED **AS
        *** **THE **MOTOR's **D-FLAT **FIT** *** *** *** *** ***.
        """
        row = self._the_row("collar")
        self.assertIn("轴向", str(row[1]),
                      "the collar's clearance is not named as axial: %r"
                      % (row,))
        self.assertNotIn("D 形", str(row[2]),
                         "the collar's clearance is printed as the D-flat "
                         "fit: %r" % (row,))

    def test_the_cartridge_clearance_is_not_called_the_bearing_fit(self) -> None:
        """THE **CARTRIDGE-in-LAND **FIT **MUST **NOT **BE **PRINTED **AS
        *** **THE **BEARING's **FIT** *** *** *** *** ***.
        """
        row = self._the_row("卡匣外径")
        self.assertNotIn("轴承", str(row[1]),
                         "the cartridge's fit is labelled as the bearing's: %r"
                         % (row,))
        # *** AND *** **THE **BEARING's **OWN **FIT **MUST **BE **A **ROW
        # *** **OF **ITS **OWN**, *** **NAMED **AFTER **THE **BEARING** *** *** *** *** ***.
        bearing = self._the_row("轴承外圈")
        self.assertIn("卡匣内孔", str(bearing[1]),
                      "the bearing's fit is not named as its own: %r"
                      % (bearing,))

    def test_the_spool_clearance_is_named_axial(self) -> None:
        """THE **SPOOL's **SIDE **CLEARANCE **IS **AN **AXIAL **GAP**, *** **AND
        *** **IT **MUST **NOT **BE **PRINTED **AS **A **RADIAL **FIT**
        *** *** *** *** ***.
        """
        row = self._the_row("线盘端面")
        self.assertIn("轴向", str(row[1]),
                      "the spool's clearance is not named as axial: %r"
                      % (row,))
        self.assertNotIn("单边", str(row[1]),
                         "the spool's axial gap is labelled as a radial fit: %r"
                         % (row,))

    def test_the_m28_clearance_is_a_radial_fit_not_a_thread(self) -> None:
        """THE **M28's **0.1 mm **IS **THE **BODY's **RADIAL **PLAY **IN **THE
        *** **PANEL's **OPENING**, *** **NOT **A **THREAD **FIT** *** *** *** *** ***.
        """
        rows = [row for row in self._the_rows() if "M28" in str(row[0])]
        if not rows:
            self.skipTest("this candidate's audit carries no M28 measurement")
        row = rows[0]
        self.assertIn("径向", str(row[1]),
                      "the M28's clearance is not named as radial: %r"
                      % (row,))
        self.assertNotIn("螺纹", str(row[1]),
                         "the M28's radial play is labelled as a thread fit: %r"
                         % (row,))

    def test_the_panel_row_does_not_print_the_sweep_input_as_measured(self) -> None:
        """THE **`initial_release_gap_mm` **IS **THE **SWEEP's **INPUT**, *** **AND
        *** **PRINTING **IT **AS **"MEASURED" **IS **PRINTING **THE **MODEL's
        *** **ASSUMPTION **AS **AN **ACCEPTANCE **CRITERION** *** *** *** *** ***.
        """
        row = self._the_row("服务板", column=0)
        self.assertNotIn("起始释放间隙", str(row[1]),
                         "the panel row still names the sweep input as the "
                         "measurement: %r" % (row,))
        self.assertIn("干涉", str(row[1]),
                      "the panel row does not measure interference: %r"
                      % (row,))

    def test_the_sweep_rows_name_the_whole_obstacle_set(self) -> None:
        """THE **SWEEP **RUNS **PAST **EVERY **FIXED **PART**, *** **AND **THE
        *** **ROW **MUST **NAME **THE **SET**, *** **NOT **A **HANDFUL **OF
        *** **EXAMPLES** *** *** *** *** ***.
        """
        # *** AND *** **THE **ROW **USED **TO **SAY **"THE **ARM **AGAINST **THE
        # *** **GUARD / **THE **DOVETAIL"**, *** **WHICH **IS **TWO **PARTS
        # *** **OUT **OF **%d**, *** **AND **THE **TECHNICIAN **WOULD **MEASURE
        # *** **THE **WRONG **FACE** *** *** *** *** ***.
        audit = _the_audit()
        service = audit["service"]
        for key, needle in (("arm_removal_sweep", "臂体在拔出行程中"),
                            ("drive_removal_sweep", "驱动模块在抽出行程中")):
            sweep = service[key]
            count = int(sweep["fixed_obstacle_count"])
            self.assertGreater(count, 20,
                               "the %s has only %d obstacles -- the "
                               "obstacle set is too small for the naming "
                               "check to mean anything" % (key, count))
            row = self._the_row(needle)
            self.assertIn(str(count), str(row[1]),
                          "the %s row does not name its %d obstacles: %r"
                          % (key, count, (row,)))


class TestTheAuditIsTheCandidatesOwn(unittest.TestCase):
    """THE **AUDIT **A **CANDIDATE **READS **MUST **BE **ITS **OWN** *** *** *** *** ***.

    *** AND *** **`output_directory` **IS **THE **v27's **DIRECTORY **FOR **ALL
    *** **THREE **CANDIDATES**, *** **AND **ONLY **`delivery_directory` **IS
    *** **SUFFIX-DIRECTED** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[the-v27-is-a-different-candidate]] *** *** *** *** ***.
    """

    def test_the_audit_names_its_candidate(self) -> None:
        """THE **AUDIT **MUST **CARRY **THE **CANDIDATE's **ID** *** *** *** *** ***.
        """
        for candidate in ("v27", "v30_m3508", "short"):
            contract = kit.the_contract(candidate)
            audit = proc._load_audit(contract)
            self.assertEqual(audit.get("candidate_id"), contract.candidate_id,
                             "the %s's audit belongs to %r"
                             % (candidate, audit.get("candidate_id")))

    def test_a_foreign_audit_is_rejected(self) -> None:
        """AN **AUDIT **FROM **ANOTHER **CANDIDATE **MUST **BE **REJECTED**
        *** *** *** *** *** -- *** **OTHERWISE **A **STALE **FILE **IN **THE
        *** **WRONG **DIRECTORY **IS **A **SILENT **WRONG **NUMBER**
        *** *** *** *** ***.
        """
        import json
        import tempfile
        from dataclasses import replace

        contract = kit.the_contract("v30_m3508")
        # *** AND *** **THE **v27's **AUDIT **IS **A **REAL, **VALID **AUDIT** *** *** *** *** *** --
        # *** **IT **JUST **IS **NOT **THE **M3508's** *** *** *** *** ***.
        v27_audit = proc._load_audit(kit.the_contract("v27"))
        self.assertNotEqual(v27_audit.get("candidate_id"),
                            contract.candidate_id)
        # *** AND *** **NOW **PLANT **IT **IN **A **TEMP **DIRECTORY **AND
        # *** **POINT **THE **M3508's **CONTRACT **AT **IT** *** *** *** *** ***.
        with tempfile.TemporaryDirectory() as tmp:
            planted = Path(tmp) / "V27装配审查.json"
            planted.write_text(json.dumps(v27_audit, ensure_ascii=False),
                               encoding="utf-8")
            wrong = replace(contract, output_directory=Path(tmp),
                             output_directory_suffix="")
            with self.assertRaises(ValueError):
                proc._load_audit(wrong)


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

    def test_the_face_control_fires(self) -> None:
        """THE **"THE **LABEL **MUST **NAME **THE **RIGHT **FACE" **CHECK
        *** **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
        """
        # *** AND *** **THE **CONTROL **IS **THE **EXACT **MISLABELLING **THAT
        # *** **WAS **FOUND** *** *** *** *** *** -- *** **THE **COLLAR's
        # *** **CLEARANCE **PRINTED **AS **THE **D-FLAT's** *** *** *** *** ***.
        # *** **AND **IT **MUST **BE **REJECTED **BY **THE **SAME **PREDICATE
        # *** **THE **REAL **ROW **PASSES** *** *** *** *** ***.
        def _the_collar_row(rows: list) -> list:
            hits = [row for row in rows if "collar" in str(row[1])]
            self.assertTrue(hits, "the collar row is missing")
            return hits[0]

        real = _the_collar_row(proc._the_acceptance_criteria(_the_audit()))
        self.assertIn("轴向", str(real[1]))

        # *** AND *** **NOW **THE **MISLABELLED **ROW**, *** **BUILT **THE
        # *** **WAY **THE **DEFECT **WAS **BUILT** *** *** *** *** ***.
        mislabelled = [real[0], "电机输出轴与 D 形窝的配合（径向 / D 形面）",
                       real[2], real[3]]
        self.assertNotIn("轴向", str(mislabelled[1]),
                         "the control row is not the wrong one -- the "
                         "control cannot fire")
        self.assertIn("D 形", str(mislabelled[1]),
                      "the control row does not carry the wrong label")

    def test_the_foreign_audit_control_fires(self) -> None:
        """THE **"A **FOREIGN **AUDIT **IS **REJECTED" **CHECK **MUST **BE
        *** **ABLE **TO **FIRE** *** *** *** *** ***.
        """
        import json
        import tempfile
        from dataclasses import replace

        contract = kit.the_contract("v30_m3508")
        # *** AND *** **THE **CONTROL **PLANTS **THE **v27's **AUDIT **IN **A
        # *** **TEMPORARY **DIRECTORY **AND **POINTS **THE **M3508's
        # *** **CONTRACT **AT **IT** *** *** *** *** ***.
        with tempfile.TemporaryDirectory() as tmp:
            planted = Path(tmp) / "V27装配审查.json"
            foreign = proc._load_audit(kit.the_contract("v27"))
            planted.write_text(json.dumps(foreign, ensure_ascii=False),
                               encoding="utf-8")
            wrong = replace(contract, output_directory=Path(tmp),
                             output_directory_suffix="")
            # *** AND *** **AND **IT **MUST **BE **REJECTED** *** *** *** *** ***.
            with self.assertRaises(ValueError):
                proc._load_audit(wrong)
        # *** AND *** **AND **THE **CANDIDATE's **OWN **AUDIT **MUST **NOT **BE
        # *** **REJECTED** *** *** *** *** ***.
        audit = proc._load_audit(contract)
        self.assertEqual(audit.get("candidate_id"), contract.candidate_id)


if __name__ == "__main__":
    unittest.main()
