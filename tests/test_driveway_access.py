"""Screening checks for the driveway from each concept carport to its street."""
import json
import math
import sys
import unittest
from pathlib import Path

from shapely.geometry import LineString, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from driveway_access import (CARPORT_WIDTH_M, DRIVEWAY_WIDTH_M, SKEW_REVIEW_DEG, check_driveway,  # noqa: E402
                             summarise_access)

# Viewer frame: x east, z south. The test lot fronts a street that runs along its south side.
LOT = box(0, 0, 13, 24)
CARPORT_FRONT = (6.5, 20.5)
SOUTH = (0.0, 1.0)
STREET = ('Calle', LineString([(-50, 30), (60, 30)]))


def check(*, start=CARPORT_FRONT, direction=SOUTH, neighbours=(), street=STREET):
    return check_driveway(start, direction, LOT, list(neighbours), street[0], street[1])


class DrivewayTests(unittest.TestCase):
    def test_open_frontage_is_clear_and_measured(self):
        result = check()
        self.assertEqual(result['status'], 'clear')
        self.assertEqual(result['issues'], [])
        self.assertEqual(result['street'], 'Calle')
        self.assertAlmostEqual(result['on_lot_m'], 3.5, places=2)
        self.assertAlmostEqual(result['lot_line_to_street_m'], 6.0, places=2)
        self.assertAlmostEqual(result['skew_deg'], 0.0, places=1)
        self.assertTrue(result['full_carport_width_clear'])

    def test_a_lot_directly_ahead_blocks_the_driveway(self):
        result = check(neighbours=[box(0, 24, 13, 48)])
        self.assertEqual(result['status'], 'review')
        self.assertIn('blocked_by_lot', result['issues'])

    def test_a_street_beyond_reach_needs_review(self):
        result = check(street=('Far', LineString([(-50, 60), (60, 60)])))
        self.assertEqual(result['status'], 'review')
        self.assertIn('street_out_of_reach', result['issues'])

    def test_a_centerline_that_stops_short_of_the_driveway_still_counts(self):
        result = check(street=('Stub', LineString([(10, 30), (60, 30)])))
        self.assertEqual(result['status'], 'clear')
        self.assertAlmostEqual(result['lot_line_to_street_m'], math.hypot(3.5, 6), places=2)

    def test_a_lot_between_the_lot_line_and_the_street_blocks_the_link(self):
        result = check(neighbours=[box(0, 26.5, 13, 29)])
        self.assertEqual(result['status'], 'review')
        self.assertIn('street_link_blocked', result['issues'])

    def test_a_lot_clipping_the_lane_beyond_the_apron_blocks_the_link(self):
        result = check(neighbours=[box(7.5, 26.5, 20, 29)])
        self.assertEqual(result['status'], 'review')
        self.assertIn('street_link_blocked', result['issues'])

    def test_a_lane_can_fit_where_the_full_carport_width_does_not(self):
        result = check(neighbours=[box(9, 24, 20, 26)])
        self.assertEqual(result['status'], 'clear')
        self.assertFalse(result['full_carport_width_clear'])
        self.assertIn('full_width_conflict', result['notes'])

    def test_a_driveway_meeting_the_lot_line_at_an_angle_is_noted(self):
        turn = math.radians(SKEW_REVIEW_DEG+10)
        result = check(direction=(math.sin(turn), math.cos(turn)))
        self.assertAlmostEqual(result['skew_deg'], SKEW_REVIEW_DEG+10, places=1)
        self.assertIn('skewed_at_lot_line', result['notes'])

    def test_a_carport_outside_its_lot_needs_review(self):
        result = check(start=(6.5, 30.0))
        self.assertEqual(result['status'], 'review')
        self.assertEqual(result['issues'], ['starts_outside_lot'])

    def test_the_lane_is_narrower_than_the_carport(self):
        self.assertLess(DRIVEWAY_WIDTH_M, CARPORT_WIDTH_M)


class SummaryTests(unittest.TestCase):
    def test_summary_lists_each_kind_of_result(self):
        homes = [
            {'lot': 1, 'access': {'status': 'clear', 'notes': []}},
            {'lot': 2, 'access': {'status': 'review', 'notes': []}},
            {'lot': 3, 'access': {'status': 'clear', 'notes': ['full_width_conflict']}},
            {'lot': 4, 'access': {'status': 'clear', 'notes': ['skewed_at_lot_line']}},
        ]
        self.assertEqual(summarise_access(homes), {'clear': 3, 'review': [2], 'full_width_conflict': [3],
                                                   'skewed_at_lot_line': [4]})


class SavedAccessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT/'src/data/aligned_homes.json').read_text())

    def test_every_home_records_an_access_result(self):
        for home in self.data['homes']:
            self.assertIn(home['access']['status'], {'clear', 'review'}, home['lot'])
            self.assertEqual(home['access']['street'], home['street'], home['lot'])

    def test_summary_agrees_with_the_saved_homes(self):
        self.assertEqual(self.data['summary']['access'], summarise_access(self.data['homes']))

    def test_every_home_reaches_its_street(self):
        self.assertEqual(self.data['summary']['access']['review'], [])
        self.assertEqual(self.data['summary']['access']['clear'], 178)


if __name__ == '__main__':
    unittest.main()
