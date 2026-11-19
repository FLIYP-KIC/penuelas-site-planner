"""The finished lot surface described by the elevations printed on grading sheet 4."""
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from design_grades import fit_surface, labels_around, lot_level_labels, surrounds_point


def label(value, easting, northing):
    return {'value': value, 'easting': easting, 'northing': northing}


LOT = box(0, 0, 12, 26)
CORNERS = [label(90.0, 0, 0), label(90.0, 12, 0), label(92.0, 0, 26), label(92.0, 12, 26)]


class LabelTests(unittest.TestCase):
    def test_labels_on_or_just_beside_the_lot_belong_to_it(self):
        near = [label(90.0, 6, 26.5), label(90.0, 6, 13)]
        self.assertEqual(labels_around(LOT, near), near)

    def test_labels_across_a_rear_line_belong_to_the_next_lot(self):
        self.assertEqual(labels_around(LOT, [label(90.0, 6, 27.5)]), [])

    def test_the_street_edge_value_of_a_stacked_pair_is_dropped(self):
        lot_grade, street_edge = label(95.59, 0, 3), label(95.19, 0, 0.5)
        self.assertEqual(lot_level_labels([street_edge, lot_grade]), [lot_grade])

    def test_labels_at_separate_corners_are_all_kept(self):
        self.assertEqual(lot_level_labels(CORNERS), CORNERS)


class SurfaceTests(unittest.TestCase):
    def test_surface_passes_through_the_printed_corners(self):
        surface = fit_surface(CORNERS)
        self.assertAlmostEqual(float(surface.height_at(np.array([6.0]), np.array([13.0]))[0]), 91.0)
        self.assertAlmostEqual(float(surface.height_at(np.array([0.0]), np.array([26.0]))[0]), 92.0)

    def test_surface_stays_within_the_printed_range(self):
        surface = fit_surface(CORNERS)
        heights = surface.height_at(np.array([6.0, 6.0]), np.array([-40.0, 80.0]))
        self.assertEqual(heights.tolist(), [90.0, 92.0])

    def test_two_labels_set_the_slope_along_their_line_only(self):
        surface = fit_surface([label(90.0, 0, 0), label(92.0, 0, 20)])
        near, far = surface.height_at(np.array([0.0, 30.0]), np.array([10.0, 10.0]))
        self.assertAlmostEqual(float(near), 91.0)
        self.assertAlmostEqual(float(far), 91.0)

    def test_one_label_gives_a_level_surface(self):
        surface = fit_surface([label(93.5, 4, 4)])
        self.assertEqual(surface.height_at(np.array([0.0, 50.0]), np.array([0.0, 50.0])).tolist(), [93.5, 93.5])

    def test_a_surface_needs_at_least_one_label(self):
        with self.assertRaises(ValueError):
            fit_surface([])


class CoverageTests(unittest.TestCase):
    def test_labels_on_all_sides_surround_the_home(self):
        self.assertTrue(surrounds_point(CORNERS, Point(6, 13)))

    def test_labels_on_one_side_do_not_surround_the_home(self):
        self.assertFalse(surrounds_point(CORNERS[:2], Point(6, 13)))


if __name__ == '__main__':
    unittest.main()
