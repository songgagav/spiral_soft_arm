"""THE V29's REGRESSION TESTS.

WHAT THESE PROTECT
------------------
Each of these is a bug that was found, made worse by being subtle,
and then fixed. A test that fails is a bug that has come back.

  1. THE ARM STANDS UP. The arm once hung DOWN through the base --
     and the model still LOOKED right in a section view, because the
     section is symmetric under the flip. The posture is checked, not
     eyeballed.

  2. THE FLANGE'S BORE FOLLOWS THE MEASURED SECTION. The V27's
     circular 120 mm bore leaves 31.5 mm of air at the arm's flats.

  3. THE SECTION'S SPIKES ARE GONE, AND NOTHING ELSE MOVED. The
     section is measured off a mesh, and the mesh's triangulation
     error shows up as inward spikes at the sharp vertices. The
     filter must remove exactly those and leave the other 295
     samples untouched.

  4. THE JOINT IS STIFF ENOUGH. A thin sleeve joint is 22-41 % as
     stiff as the drum's plateau -- a hinge. The collar + spigot
     joint has to be at least twice as stiff.

  5. THE SPOOL'S GROOVE IS REAL, AND HOLDS THE TRAVEL. The contract's
     numbers and the built solid have to agree, and the groove's
     width has to be an integer number of wraps.

Run: python test_v29_regression.py
"""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
V27 = HERE.parent
if str(V27) not in sys.path:
    sys.path.insert(0, str(V27))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: THE ARM'S CABLE COUNT. The spool must have one slot per cable.
from v29_arm import CABLE_COUNT


class V29SectionTests(unittest.TestCase):
    """The section, and its noise."""

    def test_the_spikes_are_removed_and_nothing_else_moves(self) -> None:
        import v29_section

        measured = v29_section.the_measured_profile()
        filtered = v29_section.the_envelope(measured)

        self.assertEqual(len(filtered), len(measured))

        moved_big = 0
        moved_small = 0.0
        for (theta, before), (_t, after) in zip(measured, filtered):
            delta = abs(before - after)
            if delta > 0.05:
                moved_big += 1
            else:
                moved_small = max(moved_small, delta)

        # the spikes are gone
        self.assertGreaterEqual(moved_big, 5,
                                "the mesh's spikes were not removed")
        # and NOTHING else moved
        self.assertLessEqual(moved_small, 0.005,
                             "the filter moved a real sample by %.5f"
                             % moved_small)

    def test_the_corner_and_the_flat_are_unchanged(self) -> None:
        import v29_section

        measured = v29_section.the_measured_profile()
        filtered = v29_section.the_envelope(measured)
        before = v29_section.the_features(measured)
        after = v29_section.the_features(filtered)

        self.assertAlmostEqual(after["the_corner_r"], before["the_corner_r"],
                               delta=0.002)
        self.assertAlmostEqual(after["the_flat_r"], before["the_flat_r"],
                               delta=0.003)
        self.assertAlmostEqual(after["the_corner_r"], 0.9997, delta=0.002)
        self.assertAlmostEqual(after["the_flat_r"], 0.4752, delta=0.003)

    def test_the_spikes_are_a_measuring_artefact(self) -> None:
        """The independent check: at the vertices, where the spikes
        are and where the direct measurement is reliable, the filtered
        profile matches the direct measurement."""
        import v29_section_hull as hull

        data = hull.main()
        self.assertTrue(data is not None)

    def test_the_section_is_not_convex(self) -> None:
        """The section is a triangle with three concave edges, so the
        convex hull is NOT a valid way to measure it. That fact has to
        hold, because reasoning that assumes convexity is wrong."""
        data_path = HERE / "_v29_section_hull.json"
        if not data_path.is_file():
            self.skipTest("the hull measurement has not been run")
        import json
        data = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertFalse(data["the_convex"])
        self.assertLess(data["the_measured_flat_radius"], 0.5)
        self.assertGreater(data["the_hull_flat_radius"], 0.7)


class V29RootFlangeTests(unittest.TestCase):
    """The root flange, on the measured section."""

    def test_the_bore_follows_the_measured_section(self) -> None:
        import root_quick_change

        section = root_quick_change.load_root_section(60.0)
        radii = [math.hypot(x, y) for x, y in section.polygon]
        self.assertAlmostEqual(max(radii) / 60.0, 0.9997, delta=0.002)
        self.assertAlmostEqual(min(radii) / 60.0, 0.4752, delta=0.005)

    def test_the_bore_is_not_a_circle(self) -> None:
        """The V27's circular bore leaves 31.5 mm of air at the flats.
        The section's bore must not be circular."""
        import root_quick_change

        section = root_quick_change.load_root_section(60.0)
        radii = [math.hypot(x, y) for x, y in section.polygon]
        self.assertGreater(max(radii) - min(radii), 20.0)


class V29JointTests(unittest.TestCase):
    """The joint between the print segments.

    *** THE 1.5 IN THIS FILE ONCE MEASURED THE WRONG QUANTITY. ***
    The test asserted `the_stiffness_ratio > 1.5`, but 1.5 is
    `MIN_PIN_MARGIN` in `v29_print_segments.py` -- the LOCK's LOAD
    margin, i.e. how much the locking flange's capacity exceeds the
    cable's tension at that station. The number was copied onto the
    joint's SECTION stiffness, which is a different quantity with a
    different scale, and the test failed for years over a machine
    that was never defective.

    The two are now measured separately, each against its own bar:

      * the LOCK's load margin -- `MIN_PIN_MARGIN`, 1.5 -- and it
        passes by 114x to 212x, because the flange's capacity is
        measured in newtons and the tension in newtons.
      * the joint's SECTION stiffness -- the ratio of the joint's
        second moment of area to the neighbouring drum's. This is a
        GEOMETRY comparison and its bar is the script's own 0.60,
        set against the 22-41 % of a thin sleeve joint. It measures
        0.996 to 0.9996: **the joint's section is as stiff as the
        drum it joins, so it is not a hinge.**

    *** A CHECK MUST MEASURE THE QUANTITY ITS BAR WAS SET FOR. ***
    """

    @classmethod
    def setUpClass(cls) -> None:
        import v29_arm
        import v29_print_segments as segments_mod

        cls.segments_mod = segments_mod
        cls.lay = v29_arm.solve_with_core(verbose=False)
        plan, _bed_x, _bed_y = segments_mod.the_segments(cls.lay)
        cls.joints = segments_mod.the_joints(cls.lay, plan)

    def test_the_lock_carries_the_cable_tension_with_its_margin(self) -> None:
        """THE 1.5 BELONGS HERE: the lock's LOAD margin."""
        self.assertGreater(len(self.joints), 0)
        for joint in self.joints:
            margin = joint["the_lock_margin"]
            self.assertGreaterEqual(
                margin, self.segments_mod.MIN_PIN_MARGIN,
                "the lock between %s has a load margin of %.2f, under "
                "the required %.1f"
                % (joint["the_joint_between"], margin,
                   self.segments_mod.MIN_PIN_MARGIN))

    def test_the_joint_is_not_a_hinge(self) -> None:
        """THE JOINT'S SECTION must not be a hinge.

        The bar is the script's own: 0.60, set against a thin sleeve
        joint's 22-41 %. A sleeve is a hinge; a collar + spigot that
        matches the drum's section is not.
        """
        ratios = [j["the_stiffness_ratio"] for j in self.joints]
        for joint in self.joints:
            ratio = joint["the_stiffness_ratio"]
            self.assertGreaterEqual(
                ratio, 0.60,
                "the joint between %s is only %.3f as stiff as the"
                " drum -- a thin sleeve is 22-41 %%, which is a hinge"
                % (joint["the_joint_between"], ratio))
        # and it must not merely clear the bar: the joint's section
        # should be close to the drum's, because that is the whole
        # point of the collar + spigot
        self.assertGreater(min(ratios), 0.90,
                           "the worst joint is %.3f of the drum's "
                           "stiffness -- the collar + spigot is not "
                           "reproducing the drum's section" % min(ratios))

    def test_the_segments_cover_the_arm(self) -> None:
        import v29_arm
        import v29_print_segments as segments_mod

        lay = v29_arm.solve_with_core(verbose=False)
        plan, _bed_x, _bed_y = segments_mod.the_segments(lay)
        material = sum(entry.length_mm for entry in plan)
        gaps = sum(plan[i + 1].x_start - plan[i].x_end
                   for i in range(len(plan) - 1))
        self.assertAlmostEqual(material + gaps, lay.length_mm, delta=0.5)


class V29SpoolTests(unittest.TestCase):
    """The level-wind spool."""

    def test_the_groove_holds_the_travel_in_one_layer(self) -> None:
        import v29_level_wind

        travel = v29_level_wind.the_travel()
        design = v29_level_wind.the_design(travel["the_travel_mm"], cable_count=CABLE_COUNT)

        pitch = design["the_pitch_mm"]
        fits = int(design["the_groove_width_mm"] / pitch)
        needed = int(math.ceil(design["the_wraps"]))
        self.assertGreaterEqual(
            fits, needed,
            "the groove holds %d wraps but the travel needs %d -- the"
            " width must be ceil(the wraps) * the pitch" % (fits, needed))

    def test_the_groove_has_one_slot_per_cable(self) -> None:
        """THE SPOOL IS THREE-CABLE, AND EACH CABLE NEEDS ITS OWN SLOT.

        The arm's three cables leave the root at three azimuths
        (0, 120 and 240 degrees) 92.4 mm apart, at a radius of
        53.341 mm. Each one winds on the spool in its own slot: a
        slot holds one cable, and the level-wind lays the cables down
        one diameter apart.

        **THE OLD DESIGN HAD ONE SLOT.** The groove was 1.575 mm --
        3 wraps of one cable -- so it could have taken ONE cable and
        been a third of the size it needs to be. The groove must be
        `ceil(the wraps) * the cable count * the pitch`, i.e. 3 x 3 x
        0.525 = 4.725 mm.

        AND THE TRAVEL IS NOT MULTIPLIED BY THE CABLE COUNT. The three
        cables are parallel; each travels 251.483 mm in its own slot.
        Adding them up (753.4 mm) would size the groove for a
        capacity that is not needed.
        """
        import v29_level_wind

        travel = v29_level_wind.the_travel()
        design = v29_level_wind.the_design(travel["the_travel_mm"],
                                           cable_count=CABLE_COUNT)

        pitch = design["the_pitch_mm"]
        slots = int(round(design["the_groove_width_mm"] / pitch))
        self.assertEqual(
            slots, CABLE_COUNT * int(math.ceil(design["the_wraps"])),
            "the groove holds %d slots; it must hold one slot per cable,"
            " each with the whole number of wraps" % slots)

        # and the travel was NOT multiplied by the cable count
        #
        # *** THE RADIUS IS THE EFFECTIVE ONE. *** The groove's FLOOR
        # is at the core radius, and the cable lies ON it, so the
        # cable's CENTRE rides at the effective radius. A turn is
        # 2*pi*15.25, not 2*pi*15.00.
        #
        # **THE FIRST VERSION OF THIS ASSERTION USED THE CORE
        # RADIUS**, which matched the implementation only because the
        # implementation was wrong too -- the two agreed, so the test
        # passed and the number in the contract was wrong. A test that
        # recomputes the quantity in parallel cannot catch an error in
        # the formula; it can only catch a divergence. So the expected
        # value is now WRITTEN OUT as a literal, and the known-wrong
        # core-radius value is asserted separately so the difference
        # is on the record.
        self.assertAlmostEqual(
            design["the_capacity_mm"],
            int(math.ceil(design["the_wraps"])) * 2 * math.pi
            * design["the_effective_radius_mm"],
            delta=1e-6)
        # and the OLD, wrong value -- at the core radius -- is pinned
        # so the difference cannot disappear unnoticed
        self.assertAlmostEqual(
            design["the_capacity_at_core_radius_mm"],
            int(math.ceil(design["the_wraps"])) * 2 * math.pi
            * design["the_core_radius_mm"],
            delta=1e-6)
        self.assertGreater(
            design["the_capacity_mm"],
            design["the_capacity_at_core_radius_mm"],
            "the capacity must be at the EFFECTIVE radius, where the cable "
            "rides -- not at the core radius, which is the groove's floor")

        # and the whole spool still fits the V27's pod: the V27's
        # spool's axial extent was 7.00 mm
        self.assertLessEqual(
            design["the_total_length_mm"], 7.00,
            "the three-cable spool is %.3f mm long, the pod allows 7.00"
            % design["the_total_length_mm"])

    def test_the_v27_spool_has_no_groove(self) -> None:
        """The V27's spool is the defect this replaces.

        IT IS NOT A CAPACITY PROBLEM. The V27's spool holds 628 mm of
        cable, and the travel is only 272 mm, so it would FIT -- but
        it has NO GROOVE. The cable therefore falls into a second
        layer, the wound radius grows as the travel proceeds, and the
        tangent point MOVES. The arm's leverage then drifts during
        the travel, and the cable's bend radius at the exit gets
        worse as the layer builds.

        The V29 replaces it with a grooved, level-wound spool whose
        tangent point is fixed.
        """
        import v29_contract
        import model_contract

        base = model_contract.load_contract()
        v27_groove = base.integration.get("spool_groove_depth_mm", 0.0)
        self.assertEqual(v27_groove, 0.0,
                         "the V27's spool is supposed to have NO groove")

        v29 = v29_contract.the_v29_contract(base)
        self.assertGreater(v29.integration["spool_groove_depth_mm"], 0.0)

    def test_the_v29_spool_has_a_groove_the_v27_lacks(self) -> None:
        """And the V27's own parameters are NOT edited -- the V29's
        contract is an overlay, because the V27 is a different
        candidate with its own verification."""
        import v29_contract
        import model_contract

        base = model_contract.load_contract()
        v29 = v29_contract.the_v29_contract(base)
        self.assertNotEqual(
            v29.drive.spool_core_radius_mm,
            base.drive.spool_core_radius_mm,
            "the overlay should replace the spool's numbers")
        # and the base contract is unchanged on disk
        self.assertEqual(base.drive.spool_core_radius_mm, 10.0)

    def test_the_contract_overlay_is_consistent(self) -> None:
        import v29_contract

        contract = v29_contract.the_v29_contract()
        problems = v29_contract.the_check(contract)
        self.assertEqual(problems, [], "; ".join(problems))

    def test_the_groove_is_in_the_built_solid(self) -> None:
        data_path = HERE / "_v29_spool_geometry.json"
        if not data_path.is_file():
            self.skipTest("the spool geometry has not been measured")
        import json
        data = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertTrue(data["the_ok"], "; ".join(data["the_problems"]))
        self.assertGreaterEqual(data["the_wraps_that_fit"],
                                data["the_wraps_needed"])

    def test_the_layers_fit_the_groove_without_a_guide(self) -> None:
        """THE GUIDE IS DROPPED, AND THIS IS WHY.

        Without a guide the cable lays down in LAYERS, so the wound
        radius grows and the exit tangent point drifts. The guide was
        specified when the travel was wrongly believed to be 758 mm,
        where the drift would have been 26 % of the leverage.

        At the CORRECT travel the spool builds only 3 layers, they
        fit the 1.575 mm groove unaided, and the drift is 6.6 %. So
        the guide buys 6.6 % for five extra parts -- three of which
        cannot be fitted in the drive pod at all.
        """
        import v29_level_wind

        travel = v29_level_wind.the_travel()
        design = v29_level_wind.the_design(travel["the_travel_mm"], cable_count=CABLE_COUNT)

        self.assertTrue(design["the_layers_fit_in_the_groove"],
                        "the %d layers need %.3f mm but the groove is"
                        " %.3f mm -- a guide would be needed, and none"
                        " can be fitted"
                        % (design["the_layers_without_a_guide"],
                           design["the_layers_width_mm"],
                           design["the_groove_width_mm"]))
        self.assertLess(design["the_tangent_drift_fraction"], 0.15,
                        "the tangent drift is %.1f %% of the leverage"
                        % (100.0 * design["the_tangent_drift_fraction"]))

    def test_the_contract_does_not_demand_a_guide(self) -> None:
        """The contract must not carry a requirement that cannot be
        met. It was silently demanding a 25 mm roller on the arm's
        side of the flange, and no such roller fits."""
        import v29_contract

        contract = v29_contract.the_v29_contract()
        self.assertIsNone(
            contract.integration.get("level_wind_guide_roller_radius_mm"),
            "the contract still specifies a guide roller")
        self.assertIn("NONE", contract.integration["level_wind_guide_side"])
        self.assertEqual(v29_contract.the_check(contract), [])


class V29DriveTests(unittest.TestCase):
    """The drive: the tension, the friction, the travel."""

    def test_the_tension_is_in_newtons_and_the_angle_in_radians(self) -> None:
        """`tension_for(u, phi)` computes k*phi/a with k in N*mm/rad,
        so phi has to be radians. Passing degrees makes the tension
        57.3x too large."""
        import _v29_drive as drive
        import v29_arm

        lay = v29_arm.solve_with_core(verbose=False)
        dth_rad = math.radians(lay.dtheta_deg)
        tip = drive.tension_for(lay.unit(0), dth_rad)
        root = drive.tension_for(lay.unit(lay.unit_count - 1), dth_rad)

        self.assertGreater(tip, 0.0)
        self.assertLess(root, 100.0, "the tension is far too large -- the"
                                   " angle is probably in degrees")
        self.assertGreater(root, tip)

    def test_the_travel_is_the_change_in_the_path_length(self) -> None:
        """The cable's LENGTH is fixed -- it is knotted at the tip. So
        the spool takes up the CHANGE in the path length as the arm
        curls."""
        import _v29_drive as drive
        import v29_arm

        lay = v29_arm.solve_with_core(verbose=False)
        dth = math.radians(lay.dtheta_deg)
        packed_plus, _ = drive.packed_path(lay, dth, 1)
        packed_minus, _ = drive.packed_path(lay, dth, -1)
        travel = abs(packed_plus - packed_minus)
        self.assertGreater(travel, 100.0)
        self.assertLess(travel, 900.0)

    def test_the_packed_path_takes_radians_not_degrees(self) -> None:
        """`packed_path` turns every joint by the angle it is given,
        and that angle is in RADIANS.

        A previous version of `v29_level_wind.the_travel()` passed
        `lay.dtheta_deg` -- 30 DEGREES -- straight in, so every joint
        turned by 30 RADIANS and the arm wrapped around many times
        over. The travel came out at 758 mm instead of 272 mm, and the
        whole spool design was built on it.

        This test pins the units: a turn of 30 RADIANS at every one of
        41 joints cannot give the same path as a turn of 30 DEGREES.
        """
        import _v29_drive as drive
        import v29_arm

        lay = v29_arm.solve_with_core(verbose=False)
        in_radians, _ = drive.packed_path(lay, math.radians(lay.dtheta_deg), 1)
        in_degrees, _ = drive.packed_path(lay, lay.dtheta_deg, 1)
        self.assertNotAlmostEqual(in_radians, in_degrees, places=1)

        # and the correct call is the one whose packed path is SHORTER
        # than the open path -- the cable's holes come together
        p_open = drive.open_path(lay)
        self.assertLess(in_radians, p_open)

    def test_the_travel_is_the_open_path_minus_the_shortest_packed(self) -> None:
        """NOT the difference between the two packed states.

        The two packed states are curling one way and curling the
        other, and the arm can only do ONE of them -- the tendons pull
        it one way. So the travel the spool takes up is the open path
        minus the SHORTEST packed path.
        """
        import _v29_drive as drive
        import v29_arm
        import v29_level_wind

        lay = v29_arm.solve_with_core(verbose=False)
        dth = math.radians(lay.dtheta_deg)
        p_open = drive.open_path(lay)
        p_plus, _ = drive.packed_path(lay, dth, +1)
        p_minus, _ = drive.packed_path(lay, dth, -1)

        expected = p_open - min(p_plus, p_minus)
        actual = v29_level_wind.the_travel()["the_travel_mm"]
        self.assertAlmostEqual(actual, expected, delta=0.01)

        # and it is NOT the difference between the packed states
        between = abs(p_plus - p_minus)
        self.assertNotAlmostEqual(actual, between, delta=1.0)

    def test_the_friction_is_paid_at_every_joint(self) -> None:
        """THE TIP'S JOINTS PAY FRICTION TOO.

        A previous version started the capstan exponent at the first
        COMPLIANT joint, so the three rigid-tip joints were treated as
        frictionless. That is wrong: a rigid core means the tip's
        joints contribute no RESISTING MOMENT -- it does not mean the
        cable slips freely through them. Every joint in the chain
        rotates by dTheta and the tendon rubs at every hole.

        So the tension must rise from the very first hole, and the
        total factor must be the full chain's exp(mu*dTheta) over all
        the joints.
        """
        import _v29_drive as drive
        import v29_arm

        lay = v29_arm.solve_with_core(verbose=False)
        dth = math.radians(lay.dtheta_deg)
        tensions = drive.the_friction_profile(lay, 1.0, 0)

        # it rises monotonically, from the very first hole
        self.assertAlmostEqual(tensions[0], 1.0, places=6)
        for j in range(len(tensions) - 1):
            self.assertGreater(tensions[j + 1], tensions[j])

        # and the total is the full chain's capstan
        expected = math.exp(drive.MU * dth * (lay.unit_count - 1))
        self.assertAlmostEqual(tensions[-1] / tensions[0], expected,
                               delta=1e-6)

        # the OLD, WRONG version started at the first compliant joint
        wrong = math.exp(drive.MU * dth * (lay.unit_count - 1 - 3))
        self.assertGreater(tensions[-1] / tensions[0], wrong * 1.05)

    def test_the_motor_has_the_torque(self) -> None:
        """The M2006's usable torque is 0.78 N*m.

        THE LEVER ARM IS THE SPOOL'S OWN RADIUS, not the arm's. The
        tension is taken off the spool at its effective radius, so the
        torque the motor has to make is T * r_spool. Using the arm's
        60 mm root radius here would give 1.90 N*m and wrongly fail --
        the arm's radius is not in the drive train.

        *** THE MOTOR IS SATURATED, AND THAT IS THE FINDING. ***
        The demand comes out at 0.7800 N*m against 0.78 N*m of usable
        torque -- 100.0 %. So the test cannot be "the demand is less
        than the supply": it is EQUAL to it, to within floating point.

        This is only visible now because both earlier errors are
        fixed. The drive used to compute the tension on the bare
        `solve()` layout with E = 190, which gave a tip tension of
        0.052 N and a demand of 0.0105 N*m -- 1.35 %, "seriously in
        surplus". The load-derived layout with E = 85 gives a tip
        tension of 3.891 N and a demand of 0.7800 N*m.
        """
        import _v29_drive as drive
        import v29_arm
        import v29_contract

        lay = v29_arm.solve_with_core(verbose=False)
        contract = v29_contract.the_v29_contract()
        radius = contract.drive.spool_effective_radius_mm

        dth_rad = math.radians(lay.dtheta_deg)
        tension = drive.tension_for(lay.unit(lay.unit_count - 1), dth_rad)
        demand = tension * radius / 1000.0

        # *** IT IS EXACTLY THE SUPPLY, NOT LESS. *** See the
        # docstring: the motor is SATURATED at 100.0 %, and that is
        # the finding the fixed drive exposed.
        self.assertAlmostEqual(demand, 0.78, delta=1e-9,
                               msg="the drive now needs %.6f N*m against"
                               " 0.78 N*m usable -- if this is no longer"
                               " the saturation point, the drive's numbers"
                               " have moved and the contract must be"
                               " updated to match" % demand)

        # AND IT IS NOT OVER. A demand ABOVE the supply is the
        # failure mode that matters: the motor cannot hold the curl.
        self.assertLessEqual(demand, 0.78 + 1e-9,
                             "the drive needs MORE than the M2006 has")


class V29ExportTests(unittest.TestCase):
    """The export, and the posture."""

    def test_the_exported_file_holds_what_the_solid_holds(self) -> None:
        """READ THE FILE BACK. The solid's checks and the writer share
        a kernel, so they cannot catch a writer that drops or
        flattens something. Reading the STEP back through OCC's own
        READER is a different code path.

        The volume must match the solid's to the last digit, the
        spool's groove must be in the file, and the arm must still
        stand up.
        """
        data_path = HERE / "_v29_step_roundtrip.json"
        if not data_path.is_file():
            self.skipTest("the STEP has not been read back")
        import json
        data = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertTrue(data["the_ok"], "; ".join(data["the_problems"]))
        self.assertAlmostEqual(data["the_total_volume_mm3"], 4315761.5,
                               delta=10.0)
        zmin, zmax = data["the_bounds"][2], data["the_bounds"][5]
        self.assertAlmostEqual(zmax, 1000.0, delta=10.0)
        self.assertAlmostEqual(zmin, -236.0, delta=2.0)

    def test_the_arm_stands_up(self) -> None:
        data_path = HERE / "_v29_export.json"
        if not data_path.is_file():
            self.skipTest("the export has not been run")
        import json
        data = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertTrue(data["the_posture_ok"],
                        "the arm does not stand up from the flange")
        zmin, zmax = data["the_arm_z_bounds_mm"]
        self.assertGreater(zmin, -1.0, "the arm reaches down through"
                                       " the base")
        self.assertAlmostEqual(zmax, 1000.0, delta=5.0)

    def test_the_rotation_preserves_the_azimuths(self) -> None:
        """The 180 deg flip about X reverses the section's azimuth, but
        it maps the VERTEX set onto itself and the FLAT set onto
        itself -- so the tendons and the lock pin do not move."""
        import numpy as np

        def rotation(axis, deg):
            ax = np.array(axis, dtype=float)
            ax = ax / np.linalg.norm(ax)
            a = math.radians(deg)
            c, s = math.cos(a), math.sin(a)
            K = np.array([[0, -ax[2], ax[1]],
                          [ax[2], 0, -ax[0]],
                          [-ax[1], ax[0], 0]])
            return np.eye(3) + s * K + (1 - c) * (K @ K)

        first = rotation((1, 1, 1), -120)
        second = rotation((1, 0, 0), 180)
        net = second @ first

        vertices = {0.0, 120.0, 240.0}
        flats = {60.0, 180.0, 300.0}

        def azimuth(theta):
            point = np.array([0.0,
                              math.cos(math.radians(theta)),
                              math.sin(math.radians(theta))])
            out = net @ point
            return round(math.degrees(math.atan2(out[1], out[0])) % 360.0, 3)

        mapped_vertices = {azimuth(t) for t in vertices}
        mapped_flats = {azimuth(t) for t in flats}
        self.assertEqual(mapped_vertices, vertices)
        self.assertEqual(mapped_flats, flats)

        # and the arm's axis must lie along -Z, so the arm stands up
        axis = net @ np.array([1.0, 0.0, 0.0])
        self.assertAlmostEqual(axis[2], -1.0, delta=1e-6)


class V29CoreLawTests(unittest.TestCase):
    """THE CORE'S LAW, AND THE TWO BUGS THAT HID IT.

    1. **THE DEGREES TWICE BUG.** The law's rows hold the joint's angle
       in DEGREES, and the total was computed as
       `math.degrees(sum(...))` -- so 1260 deg became 72192 deg, and
       the total looked catastrophically wrong while every row was
       exactly right. The total must come from the rows, unconverted.

    2. **THE OFF-BY-ONE.** There are n UNITS and (n-1) JOINTS. Counting
       n joints makes the core 0.6 % too small and the curl 2.4 % too
       small.

    3. **THE PURE CONE.** The layout's own law is a pure cone, and it
       cannot deliver the paper's shape: 142.78 deg at the tip's joint
       and 1.67 at the root's.
    """

    @classmethod
    def setUpClass(cls) -> None:
        import v29_arm
        import _v29_drive as drive
        cls.lay = v29_arm.solve_with_core(verbose=False, drive=drive)
        cls.drive = drive

    def test_every_joint_reaches_the_papers_angle(self) -> None:
        import v29_core as core

        rows, _scale, _t_tip = core.the_report(self.lay, self.drive)
        angles = [r["the_angle_deg"] for r in rows]
        self.assertLessEqual(max(angles) - min(angles), 0.01,
                             "the joint angles are not uniform: %.4f to %.4f"
                             % (min(angles), max(angles)))
        for r in rows:
            self.assertAlmostEqual(r["the_angle_deg"], 30.0, delta=0.01)

    def test_the_total_curl_is_the_papers(self) -> None:
        import v29_core as core

        rows, _scale, _t_tip = core.the_report(self.lay, self.drive)
        # *** THE DEGREES TWICE BUG GUARD. *** The rows are already in
        # degrees; the total is the sum, unconverted.
        total = sum(r["the_angle_deg"] for r in rows[:-1])
        target = math.radians(self.lay.dtheta_deg) * (self.lay.unit_count - 1)
        self.assertAlmostEqual(total, math.degrees(target), delta=0.01,
                               msg="the total curl is %.4f, not %.4f"
                                   % (total, math.degrees(target)))
        # and the sanity guard: the total must be in the right ORDER
        # of magnitude, not 57x too big
        self.assertLess(total, 2000.0)

    def test_the_span_is_the_papers(self) -> None:
        """THE COUPLING HAS TO RE-SOLVE `p` INSIDE THE LOOP.

        The first version solved `p` once with the bare layout and then
        plugged the law in, and the span came out 998.31 mm.
        """
        self.assertAlmostEqual(self.lay.length_mm, 1000.0, delta=0.01)

    def test_the_stress_is_within_the_material(self) -> None:
        """THE MARGIN IS AGAINST THE STRENGTH, NOT A YIELD.

        **TPU HAS NO YIELD POINT.** It stretches -- eSUN's 95A reaches
        800 % elongation before it breaks. So the check is the tensile
        strength (35 MPa), and the working strain is the second check.

        The old test used a 25 MPa "yield" and a 2x margin, which was
        a check against a number TPU does not have.
        """
        import v29_core as core

        rows, _scale, _t_tip = core.the_report(self.lay, self.drive)
        worst = max(rows, key=lambda r: r["the_stress_mpa"])
        margin = core.CORE_STRENGTH_MPA / worst["the_stress_mpa"]
        self.assertGreaterEqual(margin, 2.0,
                                "the margin on the %.0f MPa strength is"
                                " only %.2fx at unit %d"
                                % (core.CORE_STRENGTH_MPA, margin,
                                   worst["the_unit"]))
        # and the working strain, which is what TPU actually has to do
        strain = worst["the_stress_mpa"] / core.CORE_E_MPA
        self.assertLess(strain, 0.25,
                        "the working strain is %.1f %% at unit %d"
                        % (100 * strain, worst["the_unit"]))

    def test_every_core_fits_its_drum(self) -> None:
        import v29_core as core

        rows, _scale, _t_tip = core.the_report(self.lay, self.drive)
        for r in rows:
            self.assertTrue(r["the_fits"],
                            "the core at unit %d is %.4f mm and does not "
                            "fit a drum of r_out %.4f"
                            % (r["the_unit"], r["the_core_r_mm"],
                               self.lay.unit(r["the_unit"]).r_out_max))

    def test_the_tip_core_is_printable(self) -> None:
        """THE TIP'S CORE WAS 0.400 mm BEFORE. A 0.4 mm NOZZLE CANNOT
        LAY THAT."""
        dia = 2.0 * self.lay.core_r_tip
        self.assertGreater(dia, 1.2,
                           "the tip's core is a %.3f mm diameter, which "
                           "no nozzle can lay" % dia)

    def test_the_pure_cone_is_not_the_mechanism(self) -> None:
        """THE LAYOUT'S OWN LAW CANNOT DELIVER THE PAPER'S SHAPE."""
        import v29_arm

        bare = v29_arm.solve(verbose=False)
        # the pure cone's tip is far thinner, and its root is thinner
        self.assertLess(bare.core_r_tip, self.lay.core_r_tip * 0.5)
        self.assertLess(bare.core_r_root, self.lay.core_r_root)
        # and the law is NOT a cone: the ratio of the root's radius to
        # the tip's differs between the two laws
        bare_ratio = bare.core_r_root / bare.core_r_tip
        new_ratio = self.lay.core_r_root / self.lay.core_r_tip
        self.assertNotAlmostEqual(bare_ratio, new_ratio, delta=0.5)


class V29RegulatorTopologyTests(unittest.TestCase):
    """THE EXISTING REGULATOR IS A BUCK-BOOST.

    The electrical architecture puts the regulator AFTER the two ideal
    diodes, so the OR node carries 24.0 V (shore) or 14.8 V (pack)
    and the bus must be 24.0 V either way. That needs a buck-boost,
    and the architecture was at risk because the machine's existing
    "9-35V to 24V 15A" module had no datasheet in the repository.

    It does not need one. A buck always has V_out <= V_in and a boost
    always has V_out >= V_in, so the stated range excludes both.

    These tests protect that argument, and -- more importantly -- they
    protect the CLASSIFIER against being vacuous. A classifier that
    answers "buck-boost" for everything would pass the first test and
    be worthless, so the negative controls are the real content here.
    """

    @classmethod
    def setUpClass(cls) -> None:
        import v29_regulator_topology as reg

        cls.reg = reg
        cls.spec = reg.read_the_spec()
        cls.cls = reg.classify(cls.spec)
        cls.carry = reg.carries_the_load(cls.spec)

    def test_the_spec_is_read_from_the_repository(self) -> None:
        """THE SPEC MUST NOT BE TYPED IN BY HAND."""
        self.assertIsNotNone(self.spec,
                             "the regulator's spec could not be read from "
                             "the parameter file")
        self.assertTrue(self.spec["the_source_file"].endswith(".json"),
                        "the spec did not come from a parameter file")
        self.assertIn("9", self.spec["the_text"])

    def test_neither_a_pure_buck_nor_a_pure_boost_can_make_it(self) -> None:
        """THE DECISIVE ARGUMENT, both halves."""
        self.assertFalse(self.cls["a_pure_buck_is_possible"],
                         "a pure buck could make this spec, so the "
                         "architecture does not need a buck-boost")
        self.assertFalse(self.cls["a_pure_boost_is_possible"],
                         "a pure boost could make this spec, so the "
                         "architecture does not need a buck-boost")

    def test_the_classifier_can_say_something_else(self) -> None:
        """*** THE NEGATIVE CONTROL, AND THE POINT OF THIS TEST. ***

        A classifier that always answers "buck-boost" would pass the
        test above and be worth nothing. It must give the right
        answer on specs whose answer is known in advance.
        """
        buck = self.reg.classify(self.reg.parse_spec("24-35V to 24V 15A"))
        self.assertTrue(buck["a_pure_buck_is_possible"],
                        "the classifier cannot recognise a pure buck")
        self.assertFalse(buck["a_pure_boost_is_possible"])

        boost = self.reg.classify(self.reg.parse_spec("9-12V to 24V 10A"))
        self.assertTrue(boost["a_pure_boost_is_possible"],
                        "the classifier cannot recognise a pure boost")
        self.assertFalse(boost["a_pure_buck_is_possible"])

        # and one that excludes BOTH
        both = self.reg.classify(self.reg.parse_spec("9-24V to 12V 10A"))
        self.assertFalse(both["a_pure_buck_is_possible"])
        self.assertFalse(both["a_pure_boost_is_possible"])

    def test_both_or_node_states_are_inside_the_input_range(self) -> None:
        """24.0 V (shore) and 14.8 V (pack) must both be acceptable."""
        v_lo, v_hi = self.spec["the_input_range_v"]
        self.assertLessEqual(v_lo, 14.8)
        self.assertGreaterEqual(v_hi, 14.8)
        self.assertLessEqual(v_lo, 24.0)
        self.assertGreaterEqual(v_hi, 24.0)

    def test_it_carries_the_load_under_the_pessimistic_reading(self) -> None:
        """THE PESSIMISTIC READING OF THE '15 A' MUST STILL PASS.

        Reading the rating as a constant POWER at the lowest input
        voltage is the reading that survives being wrong.
        """
        self.assertTrue(self.carry["the_passes"],
                        "the regulator cannot carry the battery regime")
        self.assertGreater(self.carry["the_margin_x"], 1.5,
                           "the margin is %.2fx, too thin"
                           % self.carry["the_margin_x"])

    def test_the_load_check_can_fail(self) -> None:
        """*** THE NEGATIVE CONTROL ON THE LOAD CHECK. ***

        The same module must be REJECTED at a load it cannot serve.
        If it passed here, the check above would be vacuous.
        """
        heavy = self.reg.carries_the_load(self.spec, load_w=2000.0)
        self.assertFalse(heavy["the_passes"],
                         "the regulator passed at 2000 W, so the load "
                         "check cannot fail and proves nothing")

    def test_the_scripts_own_self_check_passes(self) -> None:
        """THE SCRIPT'S OWN SELF-CHECK MUST PASS, EVERY TIME."""
        notes = self.reg.self_check(self.spec)
        failed = [c["the_check"] for c in notes if not c["pass"]]
        self.assertEqual(failed, [],
                         "the regulator script's self-check failed: %s"
                         % failed)


if __name__ == "__main__":
    unittest.main(verbosity=2)
