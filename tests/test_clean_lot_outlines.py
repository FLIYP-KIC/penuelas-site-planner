"""Dimension marks drawn over a lot boundary must not change the lot's shape."""
import math
import sys
import unittest
from pathlib import Path

from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from clean_lot_outlines import clean_outline, remove_thin_marks, repair_corners

# These shapes are drawn directly in metres, so one sheet unit is one metre.
METRES = 1.0
LOT = box(0, 0, 13, 24)


def rounded_corner(radius=3.5, steps=12):
    """A 13 x 24 lot whose corner at (13, 24) is a true drawn arc."""
    cx, cy = 13-radius, 24-radius
    arc = [(cx+radius*math.cos(math.pi/2*i/steps), cy+radius*math.sin(math.pi/2*i/steps)) for i in range(steps+1)]
    return [(0, 0), (13, 0)]+arc+[(0, 24)]


class ThinMarkTests(unittest.TestCase):
    def test_clean_lot_is_unchanged(self):
        self.assertAlmostEqual(remove_thin_marks(LOT, METRES).symmetric_difference(LOT).area, 0, places=6)

    def test_narrow_cut_into_the_boundary_is_filled(self):
        cut = Polygon([(0, 0), (6, 0), (6, 3), (6.4, 3), (6.4, 0), (13, 0), (13, 24), (0, 24)])
        self.assertAlmostEqual(remove_thin_marks(cut, METRES).area, LOT.area, places=6)

    def test_narrow_spike_past_the_boundary_is_removed(self):
        spike = Polygon([(0, 0), (6, 0), (6, -3), (6.4, -3), (6.4, 0), (13, 0), (13, 24), (0, 24)])
        self.assertAlmostEqual(remove_thin_marks(spike, METRES).area, LOT.area, places=6)

    def test_wide_feature_is_kept(self):
        step = Polygon([(0, 0), (5, 0), (5, 3), (9, 3), (9, 0), (13, 0), (13, 24), (0, 24)])
        self.assertAlmostEqual(remove_thin_marks(step, METRES).area, step.area, places=6)


class CornerRepairTests(unittest.TestCase):
    def test_corner_cut_by_a_tick_mark_is_restored(self):
        cut = Polygon([(0, 0), (11.3, 0), (12.6, 0.5), (13, 0.3), (13, 24), (0, 24)])
        repaired, fixes = repair_corners(cut, METRES)
        self.assertEqual(fixes, 1)
        self.assertAlmostEqual(repaired.area, LOT.area, places=6)

    def test_corner_cut_straight_across_by_a_tick_mark_is_restored(self):
        cut = Polygon([(0, 0), (11.3, 0), (13, 1.7), (13, 24), (0, 24)])
        repaired, fixes = repair_corners(cut, METRES)
        self.assertEqual(fixes, 1)
        self.assertAlmostEqual(repaired.area, LOT.area, places=6)

    def test_long_drawn_corner_cut_is_kept(self):
        drawn = Polygon([(0, 0), (9, 0), (13, 4), (13, 24), (0, 24)])
        repaired, fixes = repair_corners(drawn, METRES)
        self.assertEqual(fixes, 0)
        self.assertAlmostEqual(repaired.area, drawn.area, places=6)

    def test_true_arc_at_a_corner_is_kept(self):
        arc = Polygon(rounded_corner())
        repaired, fixes = repair_corners(arc, METRES)
        self.assertEqual(fixes, 0)
        self.assertAlmostEqual(repaired.area, arc.area, places=6)

    def test_arrowhead_on_an_arc_is_removed_and_the_arc_stays(self):
        clean = rounded_corner()
        marked = clean[:8]+[(clean[8][0]-1.2, clean[8][1]-1.6)]+clean[8:]
        repaired, fixes = repair_corners(Polygon(marked), METRES)
        self.assertEqual(fixes, 1)
        self.assertAlmostEqual(repaired.area, Polygon(clean).area, delta=.05)

    def test_jog_along_a_straight_edge_is_removed(self):
        jog = Polygon([(0, 0), (6, 0), (6.4, 1.2), (6.9, 1.2), (7.3, 0), (13, 0), (13, 24), (0, 24)])
        repaired, fixes = repair_corners(jog, METRES)
        self.assertEqual(fixes, 1)
        self.assertAlmostEqual(repaired.area, LOT.area, places=6)

    def test_straight_edge_with_nothing_to_remove_is_not_counted_as_a_repair(self):
        split = Polygon([(0, 0), (6, 0), (6.5, .9), (7, 0), (13, 0), (13, 24), (0, 24)])
        self.assertEqual(repair_corners(split, METRES)[1], 1)
        straight = Polygon([(0, 0), (6, 0), (9, .3), (13, 0), (13, 24), (0, 24)])
        self.assertEqual(repair_corners(straight, METRES)[1], 0)

    def test_plain_lot_is_not_touched(self):
        repaired, fixes = repair_corners(LOT, METRES)
        self.assertEqual(fixes, 0)
        self.assertAlmostEqual(repaired.symmetric_difference(LOT).area, 0, places=6)

    def test_shape_without_three_long_edges_is_returned_as_it_is(self):
        small = box(0, 0, 2, 2)
        repaired, fixes = repair_corners(small, METRES)
        self.assertEqual(fixes, 0)
        self.assertTrue(repaired.equals(small))


class CleanOutlineTests(unittest.TestCase):
    def test_outline_does_not_depend_on_where_the_ring_starts(self):
        points = rounded_corner()
        first, _ = clean_outline(Polygon(points), METRES)
        second, _ = clean_outline(Polygon(points[5:]+points[:5]), METRES)
        self.assertEqual(list(first.exterior.coords), list(second.exterior.coords))

    def test_result_is_valid_and_reports_the_repairs(self):
        cut = Polygon([(0, 0), (11.3, 0), (12.6, 0.5), (13, 0.3), (13, 24), (0, 24)])
        cleaned, fixes = clean_outline(cut, METRES)
        self.assertTrue(cleaned.is_valid)
        self.assertEqual(fixes, 1)
        self.assertAlmostEqual(cleaned.area, LOT.area, places=4)


if __name__ == '__main__':
    unittest.main()
