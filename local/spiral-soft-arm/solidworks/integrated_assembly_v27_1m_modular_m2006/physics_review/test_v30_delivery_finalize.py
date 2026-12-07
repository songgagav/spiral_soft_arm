r"""*** (2026-12-07) *** **THE **TESTS **FOR **THE **DELIVERY **FINALIZER** *** -- *** AND
*** **EVERY **ONE **OF **THEM **IS **A **CHECK **THAT **CAN **FAIL** *** *** *** *** ***.

*** *** *** *** *** AND **THE **DEFECT **THIS **FILE **WAS **WRITTEN **FOR** *** *** *** *** *** --
*** **THE **MANIFEST **CARRIED **STALE **HASHES** *** *** *** *** ***. *** **THE **MANIFEST **ROW
*** **FOR **A **FILE **IN **A **SUBDIRECTORY** *** *** *** *** *** (*** THE **PHYSICS_REVIEW's
*** **OWN **MODULES** *** *** *** *** ***) *** **WAS **RESOLVED **BY **A **BASENAME**, *** **WHICH
*** **DOES **NOT **EXIST **IN **THE **DELIVERY **DIRECTORY** *** *** *** *** ***, *** **SO **IT
*** **WAS **NEVER **RE-HASHED** *** *** *** *** ***. *** **AND **A **ROW **THAT **IS **CARRIED
*** **FORWARD **WITHOUT **BEING **RE-HASHED** *** **KEEPS **THE **HASH **IT **HAD **WHEN **THE
*** **BUILD **WROTE **IT** *** *** *** *** ***. *** **AND **THE **NEGATIVE **CONTROL **ONLY
*** **CHECKED **MEMBERSHIP** *** *** *** *** ***, *** **NOT **THE **HASHES** *** *** *** *** ***.
*** **SO **THE **DELIVERY **PASSED **WITH **SIX **STALE **ROWS** *** *** *** *** ***. *** **SEE
*** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** *** *** *** ***.

Run:  python.exe -X utf8 -m unittest test_v30_delivery_finalize -v
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_delivery_finalize as fin  # noqa: E402


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class TestTheManifestIsTrue(unittest.TestCase):
    """THE **MANIFEST **MUST **HASH **WHAT **IS **ON **DISK** *** *** *** *** ***.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fin_test_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.delivery = (self.repo / "a" / "b" / "c" / "delivery")
        self.delivery.mkdir(parents=True)

    def _write(self, relative: str, text: str) -> Path:
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def _rows(self) -> list[dict]:
        with (self.delivery / fin.THE_MANIFEST_NAME).open(
                "r", encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_a_carried_forward_row_is_rehashed(self):
        """A **FILE **EDITED **AFTER **THE **BUILD **MUST **NOT **KEEP **ITS **OLD **HASH**."""
        target = self._write("a/b/c/delivery/thing.txt", "first")
        self._write("a/b/c/delivery/source.py", "x = 1")
        with (self.delivery / fin.THE_MANIFEST_NAME).open(
                "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fin.THE_MANIFEST_FIELDS,
                                    lineterminator="\n")
            writer.writeheader()
            for relative in ("a/b/c/delivery/thing.txt",
                             "a/b/c/delivery/source.py"):
                path = self.repo / relative
                writer.writerow({
                    "relative_path": relative,
                    "sha256": _sha256(path),
                    "size_bytes": str(path.stat().st_size),
                })

        target.write_text("second, and different", encoding="utf-8")

        fin._the_rewrite_manifest(self.delivery, [])

        rows = {r["relative_path"]: r["sha256"] for r in self._rows()}
        self.assertEqual(
            rows["a/b/c/delivery/thing.txt"], _sha256(target),
            "a carried-forward row kept a stale hash")

    def test_a_row_in_a_subdirectory_is_found(self):
        """A **ROW **NAMING **A **FILE **IN **A **SUBDIRECTORY **MUST **BE **RE-HASHED**."""
        module = self._write("a/b/c/delivery/physics_review/mod.py", "v = 1")
        with (self.delivery / fin.THE_MANIFEST_NAME).open(
                "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fin.THE_MANIFEST_FIELDS,
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerow({
                "relative_path": "a/b/c/delivery/physics_review/mod.py",
                "sha256": "0" * 64,
                "size_bytes": "5",
            })

        outputs = fin._the_build_outputs(self.delivery)
        self.assertIn(module.resolve(), [p.resolve() for p in outputs],
                      "the row in a subdirectory was not found")

    def test_a_row_whose_file_is_gone_is_dropped(self):
        """THE **MANIFEST **MUST **NOT **LIST **A **FILE **THAT **IS **NOT **ON **DISK**."""
        self._write("a/b/c/delivery/kept.txt", "k")
        with (self.delivery / fin.THE_MANIFEST_NAME).open(
                "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fin.THE_MANIFEST_FIELDS,
                                    lineterminator="\n")
            writer.writeheader()
            for relative, digest in (
                    ("a/b/c/delivery/kept.txt", _sha256(
                        self.repo / "a/b/c/delivery/kept.txt")),
                    ("a/b/c/delivery/gone.txt", "1" * 64)):
                writer.writerow({
                    "relative_path": relative,
                    "sha256": digest,
                    "size_bytes": "1",
                })

        fin._the_rewrite_manifest(self.delivery, [])

        names = {r["relative_path"] for r in self._rows()}
        self.assertIn("a/b/c/delivery/kept.txt", names)
        self.assertNotIn("a/b/c/delivery/gone.txt", names)

    def test_the_sidecar_is_hashed_after_it_is_written(self):
        """THE **MANIFEST **MUST **HASH **THE **SIDECAR **AS **IT **IS **ON **DISK**."""
        self._write("a/b/c/delivery/thing.txt", "t")
        (self.delivery / fin.THE_MANIFEST_NAME).write_text(
            "relative_path,sha256,size_bytes\n", encoding="utf-8")
        contract = type("C", (), {"candidate_id": "TEST"})()
        superseded = []
        sidecar = fin._the_sidecar(self.delivery, [], superseded, contract)
        fin._the_rewrite_manifest(self.delivery, [sidecar])

        rows = {r["relative_path"]: r["sha256"] for r in self._rows()}
        key = "a/b/c/delivery/" + fin.THE_SIDECAR_NAME
        self.assertIn(key, rows)
        self.assertEqual(rows[key], _sha256(sidecar),
                         "the sidecar's hash was taken before it was written")


class TestTheNegativeControlFires(unittest.TestCase):
    """THE **CONTROL **MUST **FIRE **ON **A **STALE **HASH** *** *** *** *** ***.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fin_ctl_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.delivery = (self.repo / "a" / "b" / "c" / "delivery")
        self.delivery.mkdir(parents=True)

    def _seed(self) -> Path:
        target = self.repo / "a/b/c/delivery/thing.txt"
        target.write_text("original", encoding="utf-8")
        (self.delivery / fin.THE_MANIFEST_NAME).write_text(
            "relative_path,sha256,size_bytes\n"
            "a/b/c/delivery/thing.txt,%s,8\n" % _sha256(target),
            encoding="utf-8")
        contract = type("C", (), {"candidate_id": "TEST"})()
        fin._the_sidecar(self.delivery, [], [], contract)
        return target

    def test_the_control_passes_on_an_honest_manifest(self):
        self._seed()
        result = fin.the_negative_control(self.delivery)
        self.assertTrue(result["the_ok"], result)

    def test_the_control_fires_on_a_stale_hash(self):
        """THIS **IS **THE **NEGATIVE **CONTROL** *** *** *** *** ***."""
        target = self._seed()
        target.write_text("tampered", encoding="utf-8")
        result = fin.the_negative_control(self.delivery)
        self.assertFalse(result["the_ok"],
                         "the control passed a manifest with a stale hash")
        self.assertIn("a/b/c/delivery/thing.txt",
                      result["the_manifest_rows_with_a_stale_hash"])

    def test_the_control_fires_on_a_missing_file(self):
        self._seed()
        (self.repo / "a/b/c/delivery/thing.txt").unlink()
        result = fin.the_negative_control(self.delivery)
        self.assertFalse(result["the_ok"])
        self.assertIn("a/b/c/delivery/thing.txt",
                      result["the_manifest_rows_whose_file_is_missing"])


class TestTheProductsAreNotVoid(unittest.TestCase):
    """THE **DELIVERY's **OWN **PRODUCT **MUST **NOT **BE **ON **THE **VOID **LIST**
    *** *** *** *** *** -- *** **AND **THIS **IS **THE **CHECK **THAT **FOUND **THE **STL
    *** **DEFECT** *** *** *** *** ***.
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fin_prod_"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.delivery = (self.repo / "a" / "b" / "c" / "delivery")
        self.delivery.mkdir(parents=True)

    def _seed(self, void_the_stl: bool):
        """THE **DELIVERY **ASKS **THE **SWEEPER **TO **CALL **THE **STL **VOID** *** *** *** *** ***.
        """
        stl = self.delivery / "SpiRobs_打印段01.stl"
        stl.write_text("solid", encoding="utf-8")
        record_path = self.delivery / "V27打印段导出.json"
        record = {
            "segments": [{"file": stl.name, "step_file": "SpiRobs_打印段01.step"}],
        }
        record_path.write_text(json.dumps(record, ensure_ascii=False),
                               encoding="utf-8")
        contract = type("C", (), {"candidate_id": "TEST"})()
        produced = [record_path] if void_the_stl else [record_path, stl]
        superseded = [stl] if void_the_stl else []
        fin._the_sidecar(self.delivery, produced, superseded, contract)
        # *** AND **THE **MANIFEST **MUST **LIST **WHAT **IS **ON **DISK**, *** **SO **THAT
        # *** **THE **MEMBERSHIP **CHECK **IS **SATISFIED** *** **AND **THE **DEFECT **UNDER
        # *** **TEST **IS **THE **VOID **LIST**, *** **NOT **THE **MEMBERSHIP** *** *** *** *** ***.
        rows = ["relative_path,sha256,size_bytes\n"]
        for path in (record_path, stl):
            relative = "a/b/c/delivery/" + path.name
            rows.append("%s,%s,%d\n" % (relative, _sha256(path),
                                        path.stat().st_size))
        (self.delivery / fin.THE_MANIFEST_NAME).write_text(
            "".join(rows), encoding="utf-8")
        return stl

    def test_the_control_passes_when_the_product_is_live(self):
        self._seed(void_the_stl=False)
        result = fin.the_negative_control(self.delivery)
        self.assertEqual(result["the_delivery_own_products_called_void"], [])
        self.assertTrue(result["the_ok"], result)

    def test_the_control_fires_when_the_product_is_called_void(self):
        """THIS **IS **THE **NEGATIVE **CONTROL** *** *** *** *** *** -- *** **THE **PRODUCT
        *** **IS **ON **DISK**, *** **IT **IS **ACCOUNTED **FOR**, *** **AND **THE **CHECK
        *** **STILL **MUST **FIRE** *** *** *** *** ***.
        """
        self._seed(void_the_stl=True)
        result = fin.the_negative_control(self.delivery)
        self.assertFalse(result["the_ok"],
                         "the control passed a delivery whose own product "
                         "was on the void list")
        self.assertIn("SpiRobs_打印段01.stl",
                      result["the_delivery_own_products_called_void"])

    def test_the_membership_check_alone_would_not_have_fired(self):
        """THE **MEMBERSHIP **CHECK **CANNOT **SEE **THIS **DEFECT** *** *** *** *** ***.
        """
        self._seed(void_the_stl=True)
        result = fin.the_negative_control(self.delivery)
        self.assertEqual(result["the_files_on_disk_not_live_or_void"], [],
                         "the file IS accounted for -- as void -- so membership "
                         "alone would have passed it")


class TestTheSidecarIsAVoidRecord(unittest.TestCase):
    """THE **SIDECAR **IS **A **VOID **RECORD, **NOT **A **DELIVERABLE** *** *** *** *** ***.
    """

    def test_the_sidecar_declares_itself_void(self):
        tmp = Path(tempfile.mkdtemp(prefix="fin_side_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        (tmp / "x.txt").write_text("x", encoding="utf-8")
        contract = type("C", (), {"candidate_id": "TEST"})()
        sidecar = fin._the_sidecar(tmp, [], [tmp / "x.txt"], contract)
        payload = json.loads(sidecar.read_text(encoding="utf-8"))
        self.assertTrue(payload["the_void"])
        self.assertFalse(payload["the_ok"])
        self.assertIn("VOID", payload["the_void_reason"])
        self.assertEqual(payload["the_void_files"], 1)
        self.assertEqual(payload["the_superseded_files"][0]["the_name"], "x.txt")

    def test_the_sidecar_is_a_void_record_even_with_nothing_superseded(self):
        """THE **SIDECAR **IS **ALWAYS **A **VOID **RECORD**, *** **NOT **A **DELIVERABLE**."""
        tmp = Path(tempfile.mkdtemp(prefix="fin_side2_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        contract = type("C", (), {"candidate_id": "TEST"})()
        sidecar = fin._the_sidecar(tmp, [], [], contract)
        payload = json.loads(sidecar.read_text(encoding="utf-8"))
        self.assertIn("VOID", payload["the_void_reason"])
        self.assertFalse(payload["the_ok"])


class TestThePrintJobSheetIsLive(unittest.TestCase):
    """THE **PRINT **JOB **SHEET **IS **A **DELIVERABLE**, *** **NOT **A **VOID **ARTEFACT** *** *** *** *** ***.
    """

    def test_the_job_sheet_is_written_and_reported_as_produced(self):
        """THE **JOB **SHEET **MUST **NOT **BE **SWEPT **AS **SUPERSEDED** *** *** *** *** ***."""
        import v30_print_job_sheet as jobsheet
        tmp = Path(tempfile.mkdtemp(prefix="fin_job_"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        # *** AND **THE **SWEEPER **VOIDS **ANYTHING **THAT **IS **NOT **REPORTED**
        stray = tmp / "打印作业单.md"
        stray.write_text("stale", encoding="utf-8")
        swept = fin._the_sweep(tmp, [])
        self.assertIn(stray.resolve(), [p.resolve() for p in swept],
                      "a file nobody reported is swept -- so the job sheet "
                      "must be reported as produced")
        # *** AND **THE **JOB **SHEET **CARRIES **THE **CANDIDATE's **OWN **NUMBERS** *** *** *** *** ***.
        text = jobsheet.the_job_sheet("short")
        self.assertIn("V30-SHORT-M2006", text)
        self.assertIn("543.856 mm", text)
        self.assertIn("Bambu X1C", text)

    def test_the_job_sheet_names_every_segment_file(self):
        """THE **JOB **SHEET **MUST **LIST **EVERY **PRINT **SEGMENT **BY **FILE** *** *** *** *** ***."""
        import v30_print_job_sheet as jobsheet
        for name in ("v27", "v30_m3508", "short"):
            contract = jobsheet._the_contract(name)
            directory = contract.delivery_directory
            text = jobsheet.the_job_sheet(name)
            for segment in jobsheet._the_segment_rows(directory):
                self.assertIn(segment["file"], text,
                              "the job sheet does not name %s" % segment["file"])

    def test_the_job_sheet_uses_the_x1c_bed(self):
        """THE **JOB **SHEET **MUST **USE **THE **REAL **BED**, *** **NOT **THE **OLD **350 **ONE** *** *** *** *** ***."""
        import v30_print_job_sheet as jobsheet
        text = jobsheet.the_job_sheet("v27")
        self.assertIn("256 × 256 × 256 mm", text)
        self.assertNotIn("350 × 350 × 320 mm 有效成型体积", text)


if __name__ == "__main__":
    unittest.main()
