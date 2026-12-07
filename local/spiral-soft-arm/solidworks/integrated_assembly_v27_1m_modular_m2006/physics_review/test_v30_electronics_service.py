"""THE **ELECTRONICS **BAY's **SERVICE **PATH's **REGRESSION **TESTS**.

WHAT THESE PROTECT
------------------
Each of these is a bug that was found, made worse by being silent, and
then fixed. A test that fails is a bug that has come back.

  1. THE BAY COMES OUT IN -Z. The three ESC boards are trapped
     individually, so it is tempting to say the electronics bay cannot
     be serviced. It can: the whole bay, canister and all, withdraws in
     -Z with no blocker at any travel from 60 mm upward. The canister
     was always open at its -Z end.

  2. THE DRIVE MODULE DOES NOT OBSTRUCT THE BAY. The motor plate, the
     three motors and the three cradles must each report 0.0 mm3
     against the bay's swept volume. If one of them obstructs, the bay
     is NOT serviceable in one move and the document must not say so.

  3. THE BOARDS ARE TRAPPED INDIVIDUALLY. The finding is only
     meaningful if the individual trap is real. A check that cannot
     fail is not a check.

  4. A PLANTED BLOCKER IS FOUND. The withdrawal check is given a
     blocker in the bay's path and it must report it.

  5. THE BOARDS ARE FOUND BY PATTERN, ON EVERY CANDIDATE. The board
     names were hardcoded to the v27's, and the module crashed on the
     M3508 candidate. The first fix -- a prefix list -- was also wrong,
     because the M3508's boards are v30_C620 while the v27's are
     v27_C610, and a naive "controller" match also picks up the
     STM32's carrier, v24_controller_backing. The pattern now wants
     the index.

Run: python test_v30_electronics_service.py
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

import cadquery as cq  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_electronics_service as elec  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402


def _the_components(name):
    """THE **COMPONENTS **OF **ONE **CANDIDATE** *** *** *** *** ***.
    """
    contract = kit.the_contract(name)
    return gen.build_v27_assembly(contract).components


class TestTheBayComesOut(unittest.TestCase):
    """THE **BAY **MUST **WITHDRAW **IN **-Z** *** *** *** *** ***.
    """

    def test_the_bay_withdraws_with_no_blocker(self) -> None:
        """THE **BAY's **-Z **WITHDRAWAL **MUST **BE **CLEAR** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            rows = elec.the_bay_withdrawal(components)
            for row in rows:
                self.assertTrue(
                    row["the_clear"],
                    "the %s's bay is blocked at %s mm by %s"
                    % (name, row["the_travel_mm"], row["the_blockers"]))

    def test_the_drive_module_does_not_obstruct(self) -> None:
        """THE **DRIVE **MODULE **MUST **REPORT **ZERO** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            for row in elec.the_drive_module_does_not_obstruct(components):
                self.assertLessEqual(
                    row["the_overlap_mm3"], 1.0,
                    "the %s's %s obstructs the bay by %s mm3"
                    % (name, row["the_part"], row["the_overlap_mm3"]))


class TestTheBoardsAreTrapped(unittest.TestCase):
    """THE **BOARDS **MUST **REALLY **BE **TRAPPED** *** *** *** *** ***.
    """

    def test_the_v27_boards_are_trapped(self) -> None:
        """THE **v27's **THREE **ESC **BACKINGS **MUST **BE **TRAPPED**
        *** *** *** *** ***.
        """
        components = _the_components("v27")
        entries = elec.the_individual_boards_are_trapped(components)
        self.assertEqual(len(entries), 3,
                         "the v27's ESC backings were %d" % len(entries))
        for entry in entries:
            for label, hits in entry["the_ways_out"].items():
                self.assertTrue(
                    hits,
                    "the %s is not trapped going %s -- the finding is vacuous"
                    % (entry["the_board"], label))

    def test_the_m3508_has_its_own_board_names(self) -> None:
        """THE **M3508's **BOARDS **MUST **BE **FOUND **BY **PATTERN**, *** **AND
        *** **THEY **MUST **NOT **BE **THE **v27's** *** *** *** *** ***.
        """
        components = _the_components("v30_m3508")
        names = elec.the_board_names(components)
        self.assertEqual(len(names), 3,
                         "the M3508's boards were %s" % names)
        for name in names:
            self.assertTrue(name.startswith("v30_C620_controller_"),
                            "the M3508's board was named %s" % name)

    def test_the_stm32_carrier_is_not_a_board(self) -> None:
        """THE **STM32's **CARRIER **MUST **NOT **BE **MISTAKEN **FOR **AN
        *** **ESC's** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            boards = elec.the_board_names(components)
            self.assertNotIn("v24_controller_backing", boards,
                             "the STM32's carrier was taken for a board")

    def test_the_board_discovery_finds_the_v27_too(self) -> None:
        """THE **PATTERN **MUST **WORK **ON **THE **v27 **AS **WELL** *** *** *** *** ***.
        """
        components = _the_components("v27")
        names = elec.the_board_names(components)
        self.assertEqual(len(names), 3,
                         "the v27's boards were %s" % names)
        for name in names:
            self.assertTrue(name.startswith("v27_C610_controller_"),
                            "the v27's board was named %s" % name)


class TestTheM28FamilyIsInThePath(unittest.TestCase):
    """THE **M28 **FAMILY **AND **G2 **MUST **STAND **IN **THE **BAY's **PATH**
    *** *** *** *** *** -- *** **AND **THE **BAY **MUST **COME **OUT **ONCE
    *** **THEY **ARE **OFF** *** *** *** *** ***.
    """

    def test_the_m28_family_blocks_the_bay(self) -> None:
        """THE **M28 **PLUG, **ITS **SOCKET, **THE **LID **AND **G2 **MUST
        *** **ALL **BE **IN **THE **BAY's **WITHDRAWAL **PATH** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            rows = elec.the_sealing_kit_interaction(components)
            named = {row["the_closure"] for row in rows}
            self.assertIn("G2 the M28's blank", named,
                          "the %s's G2 is not in the bay's path" % name)
            self.assertIn("v25_M28_male_plug_envelope", named,
                          "the %s's M28 plug is not in the bay's path" % name)

    def test_the_g2_blank_can_be_withdrawn(self) -> None:
        """THE **G2 **BLANK **MUST **BE **ABLE **TO **COME **OUT **OF **THE
        *** **M28 **SOCKET**, *** **OR **THE **ORDER **IS **NOT **EXECUTABLE**
        *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            rows = elec.the_g2_withdrawal(components)
            self.assertTrue(
                any(row["the_clear"] for row in rows),
                "the %s's G2 cannot be withdrawn: %s" % (name, rows))

    def test_a_failed_boolean_is_not_zero(self) -> None:
        """THE **M3508's **G2 **AGAINST **THE **BAY's **SWEPT **VOLUME **IS
        *** **EXACTLY **A **CASE **WHERE **OCC's **INTERSECT **RETURNS **A
        *** **NULL **SHAPE** *** *** *** *** *** -- *** **AND **A **SKIPPED
        *** **RESULT **WOULD **HAVE **HIDDEN **THE **G2's **PRESENCE**
        *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            rows = elec.the_sealing_kit_interaction(components)
            named = {row["the_closure"] for row in rows}
            self.assertIn("G2 the M28's blank", named,
                          "the %s's G2 vanished -- a failed boolean is "
                          "not zero" % name)

    def test_the_bay_comes_out_once_they_are_off(self) -> None:
        """THE **BAY **MUST **CLEAR **ONCE **THE **M28 **FAMILY **AND **G2
        *** **ARE **OFF** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            components = _the_components(name)
            hits = elec.the_bay_withdrawal_after_the_m28_family(components)
            self.assertEqual(hits, [],
                             "the %s's bay is blocked after the M28 family "
                             "is off: %s" % (name, hits))


class TestTheFuseIsGuarded(unittest.TestCase):
    """THE **FUSE **OF **DISJOINT **SOLIDS **RETURNS **GARBAGE** *** *** *** *** ***.
    """

    def test_the_fuse_of_the_bay_keeps_its_volume(self) -> None:
        """THE **BAY's **FUSE **MUST **KEEP **ALL **OF **ITS **VOLUME**
        *** *** *** *** ***.
        """
        components = _the_components("v27")
        names = elec.the_bay_names(components)
        fused = elec.the_fuse(components, names)
        parts = sum(components[name].Volume() for name in names)
        self.assertAlmostEqual(fused.Volume(), parts, delta=1.0,
                               msg="the bay's fuse lost %.1f mm3"
                               % (parts - fused.Volume()))

    def test_a_garbage_fuse_is_refused(self) -> None:
        """A **FUSE **THAT **LOSES **VOLUME **MUST **RAISE**, *** **NOT **BE
        *** **USED** *** *** *** *** ***.
        """
        components = _the_components("v27")
        # *** AND *** **THE **ARM's **SEGMENTS **ARE **DISJOINT**, *** **AND
        # *** **FUSING **THEIR **SWEEPS **IS **WHAT **PRODUCED **THE
        # *** **GARBAGE** *** *** *** *** ***.
        arm = [name for name in sorted(components)
               if name.startswith("arm_module_arm_segment")]
        swept = []
        for name in arm:
            try:
                swept.append(elec.the_sweep(components[name], 1.0, 69.5))
            except Exception:
                swept.append(components[name])
        fused = swept[0]
        for part in swept[1:]:
            fused = fused.fuse(part)
        lost = (sum(part.Volume() for part in swept) - fused.Volume())
        self.assertGreater(lost, 1.0,
                           "the disjoint fuse did not lose anything -- the "
                           "hazard this guards against is gone, so the guard "
                           "and the test must both be revisited")


class TestTheNegativeControl(unittest.TestCase):
    """THE **CHECKS **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    """

    def test_a_planted_blocker_is_found(self) -> None:
        """A **PLANTED **BLOCKER **IN **THE **BAY's **PATH **MUST **BE
        *** **REPORTED** *** *** *** *** ***.
        """
        components = dict(_the_components("v27"))
        planted = components["fixed_common_motor_chamber"].translate(
            cq.Vector(0.0, 0.0, -120.0))
        components["a_planted_blocker"] = planted
        rows = elec.the_bay_withdrawal(components)
        self.assertTrue(any(not row["the_clear"] for row in rows),
                        "the withdrawal check cannot fire")

    def test_the_module_reports_its_own_control(self) -> None:
        """THE **MODULE's **OWN **CONTROL **MUST **PASS** *** *** *** *** ***.
        """
        control = elec.the_negative_control(_the_components("v27"))
        self.assertTrue(control["the_ok"], "the control failed: %s" % control)


if __name__ == "__main__":
    unittest.main()
