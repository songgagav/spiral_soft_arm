"""THE SEALING KIT's REGRESSION TESTS.

WHAT THESE PROTECT
------------------
Each of these is a bug that was found, made worse by being silent, and
then fixed. A test that fails is a bug that has come back.

  1. AN ANNULUS WITH r_outer < r_inner IS REFUSED. The chamber's four
     cylindrical faces were sorted and taken in the wrong order, so
     the "ceiling" was an annulus from r 40 to r 72 -- 56 mm of open
     chamber over the motor. OCC does not raise: it silently returns a
     DISC. The kit looked plausible and the chamber stayed open.

  2. THE PORTS ARE THREE, AT 0 / 120 / 240. The ports are the union of
     a hole in the canister's wall and a hole in the chamber's inner
     face. Merging them by averaging their azimuths put one port at
     az 180 -- a port that does not exist -- and split the az 0 port
     in two.

  3. THE GLAND COVERS THE PORT'S TRUE EDGES. The first method scanned
     the free space on a grid and found the port at z -80..-72, while
     the hole's own wire says z -83.5..-68.5. A gland built on the
     scan's band leaves a hairline at each end.

  4. EACH CANDIDATE'S BOUNDARY IS CLOSED, AND THE CONTROL FIRES. The
     v27 and the short arm were both open at the chamber; the M3508
     was closed. A kit that closes one machine and not the others is
     a kit for one machine.

Run: python test_v30_sealing_kit.py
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

import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402


def _the_candidate(name):
    """THE **CONTRACT **FOR **ONE **CANDIDATE** *** *** *** *** ***.
    """
    import v30_sealing_kit as _kit
    return _kit.the_contract(name)


class TestTheAnnulusRefusesToBeADisc(unittest.TestCase):
    """THE **ANNULUS **MUST **REFUSE **AN **INVERTED **RANGE** *** *** *** *** ***.
    """

    def test_the_inverted_annulus_is_refused(self) -> None:
        """THE **NEGATIVE **CONTROL** *** *** *** *** ***.
        """
        with self.assertRaises(ValueError):
            kit.annulus(128.0, 72.0, -8.0, 0.0)

    def test_the_normal_annulus_is_a_ring(self) -> None:
        """A **CORRECT **ANNULUS **IS **AN **ANNULUS** *** *** *** *** ***.
        """
        ring = kit.annulus(100.0, 120.0, 0.0, 10.0)
        volume = ring.Volume()
        expected = 3.14159265358979 * (120.0 ** 2 - 100.0 ** 2) * 10.0
        self.assertAlmostEqual(volume, expected, delta=expected * 0.001)


class TestThePortsAreThree(unittest.TestCase):
    """THE **PORTS **MUST **BE **THE **REAL **ONES** *** *** *** *** ***.
    """

    def test_the_v27_has_three_ports_at_0_120_240(self) -> None:
        """THE **PORTS **ARE **AT **0 / 120 / 240** *** *** *** *** ***.
        """
        contract = _the_candidate("v27")
        result = gen.build_v27_assembly(contract)
        ports = kit.the_ports(result.components)
        self.assertEqual(len(ports), 3,
                         "the ports were %s" % [p["the_azimuth_deg"]
                                                for p in ports])
        for port, expected in zip(ports, (0.0, 120.0, 240.0)):
            delta = abs(port["the_azimuth_deg"] - expected) % 360.0
            delta = min(delta, 360.0 - delta)
            self.assertLess(delta, 1.0,
                            "the port at %s is not at %s"
                            % (port["the_azimuth_deg"], expected))

    def test_no_port_sits_at_the_far_side(self) -> None:
        """A **PORT **AT **az 180 **IS **A **MERGING **ARTEFACT** *** *** *** *** ***.
        """
        contract = _the_candidate("v27")
        result = gen.build_v27_assembly(contract)
        for port in kit.the_ports(result.components):
            delta = abs(port["the_azimuth_deg"] - 180.0) % 360.0
            delta = min(delta, 360.0 - delta)
            self.assertGreater(delta, 20.0,
                               "a port appeared at az 180")

    def test_the_port_spans_the_hole_and_not_the_scan(self) -> None:
        """THE **PORT's **z **BAND **MUST **BE **THE **HOLE's **OWN** *** *** *** *** ***.
        """
        contract = _the_candidate("v27")
        result = gen.build_v27_assembly(contract)
        for port in kit.the_ports(result.components):
            self.assertLess(port["the_z_min_mm"], -81.0)
            self.assertGreater(port["the_z_max_mm"], -71.0)


class TestEachCandidateIsClosed(unittest.TestCase):
    """EVERY **CANDIDATE **MUST **BE **CLOSED, **AND **THE **CONTROL **MUST **FIRE**
    *** *** *** *** ***.
    """

    def test_each_candidate_is_closed(self) -> None:
        """THE **THREE **CANDIDATES** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            contract = _the_candidate(name)
            result = gen.build_v27_assembly(contract)
            base = [result.components[key]
                    for key in sorted(result.components)]
            closures, _geometry = kit.the_kit(result.components)
            everything = []
            for value in closures.values():
                everything.extend(value if isinstance(value, list) else [value])
            outcome = kit.evaluate(base, everything)
            self.assertFalse(outcome["the_bay_reaches_the_sea"],
                             "the %s's bay reached the sea" % name)
            self.assertFalse(outcome["the_chamber_reaches_the_sea"],
                             "the %s's chamber reached the sea" % name)
            self.assertGreater(outcome["the_trapped_L"], 4000.0,
                               "the %s trapped only %s L"
                               % (name, outcome["the_trapped_L"]))

    def test_the_control_fires_for_each_candidate(self) -> None:
        """THE **NEGATIVE **CONTROL** *** *** *** *** ***.
        """
        for name in ("v27", "v30_m3508", "short"):
            contract = _the_candidate(name)
            result = gen.build_v27_assembly(contract)
            base = [result.components[key]
                    for key in sorted(result.components)]
            closures, _geometry = kit.the_kit(result.components)
            everything = []
            for value in closures.values():
                everything.extend(value if isinstance(value, list) else [value])
            fired = False
            for tag, value in closures.items():
                parts = value if isinstance(value, list) else [value]
                reduced = [solid for solid in everything
                           if not any(solid is part for part in parts)]
                outcome = kit.evaluate(base, reduced)
                if (outcome["the_bay_reaches_the_sea"]
                        or outcome["the_chamber_reaches_the_sea"]):
                    fired = True
                    break
            self.assertTrue(fired,
                            "the %s's negative control did not fire" % name)


if __name__ == "__main__":
    unittest.main()
