"""Street centerlines must sit midway between the lot frontages that define the right-of-way."""
import math
import sys
import unittest
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from street_midlines import boundary_edges, connect_ends, midline, through_point, trim_close_ends

METRES = 1.0
NORTH_ROW = box(-100, -30, 100, -5.5)
SOUTH_ROW = box(-100, 5.5, 100, 30)


def edges(*shapes):
    return boundary_edges(list(shapes))


class MidlineTests(unittest.TestCase):
    def test_rough_trace_moves_to_the_middle_of_the_street(self):
        line = midline(LineString([(-50, 3), (50, 3)]), edges(NORTH_ROW, SOUTH_ROW), 5.5, METRES)
        self.assertTrue(all(abs(z) < .05 for _, z in line.coords))

    def test_street_with_lots_on_one_side_keeps_half_its_width_from_them(self):
        line = midline(LineString([(-50, 3), (50, 3)]), edges(NORTH_ROW), 6.5, METRES)
        self.assertTrue(all(abs(z-1) < .05 for _, z in line.coords))

    def test_trace_with_no_lots_nearby_is_left_alone(self):
        guide = LineString([(-50, 90), (50, 90)])
        self.assertTrue(midline(guide, edges(NORTH_ROW, SOUTH_ROW), 5.5, METRES).equals(guide))

    def test_correction_carries_across_a_side_street_opening(self):
        west, east = box(-100, 5.5, -8, 30), box(8, 5.5, 100, 30)
        north_w, north_e = box(-100, -30, -8, -5.5), box(8, -30, 100, -5.5)
        line = midline(LineString([(-50, 3), (50, 3)]), edges(west, east, north_w, north_e), 5.5, METRES)
        self.assertTrue(all(abs(z) < .05 for _, z in line.coords))

    def test_trace_follows_a_bend_in_the_street(self):
        inside = box(5.5, 5.5, 100, 100)
        guide = LineString([(3, 80), (3, 3), (80, 3)])
        line = midline(guide, edges(inside), 5.5, METRES)
        for x, z in line.coords:
            self.assertGreaterEqual(math.hypot(max(5.5-x, 0), max(5.5-z, 0)), 3.0)

    def test_rounded_lot_corners_at_a_side_street_do_not_pull_the_street_sideways(self):
        # Lots on one side only, with a side street opening between two cut corners.
        south = Polygon([(-100, 6.5), (-11, 6.5), (-7, 10.5), (-7, 40), (-100, 40)])
        north = Polygon([(100, 6.5), (11, 6.5), (7, 10.5), (7, 40), (100, 40)])
        line = midline(LineString([(-60, 0), (60, 0)]), edges(south, north), 6.5, METRES)
        self.assertLess(max(abs(z) for _, z in line.coords), .05)

    def test_midline_keeps_the_trace_direction(self):
        line = midline(LineString([(-50, 3), (50, 3)]), edges(NORTH_ROW, SOUTH_ROW), 5.5, METRES)
        self.assertLess(line.coords[0][0], line.coords[-1][0])


class EndTests(unittest.TestCase):
    def test_tail_that_runs_up_against_a_lot_is_trimmed(self):
        lot = box(40, 1, 60, 20)
        line = LineString([(0, 0), (50, 0)])
        trimmed = trim_close_ends(line, lot, 3.0, METRES)
        self.assertLess(trimmed.coords[-1][0], 38)
        self.assertEqual(trimmed.coords[0], (0, 0))

    def test_street_clear_of_lots_is_not_trimmed(self):
        line = LineString([(0, 0), (50, 0)])
        self.assertTrue(trim_close_ends(line, box(0, 9, 50, 30), 3.0, METRES).equals(line))

    def test_street_that_is_close_to_lots_everywhere_is_left_whole(self):
        line = LineString([(0, 0), (50, 0)])
        self.assertTrue(trim_close_ends(line, box(0, 1, 50, 20), 3.0, METRES).equals(line))

    def test_line_bends_gently_to_pass_through_a_junction_point(self):
        line = LineString([(0, i*2.0) for i in range(41)])
        moved = through_point(line, Point(1.7, 40), METRES)
        self.assertEqual(moved.distance(Point(1.7, 40)), 0)
        points = list(moved.coords)
        turns = [abs(math.degrees(math.atan2(b[0]-a[0], b[1]-a[1])-math.atan2(c[0]-b[0], c[1]-b[1])))
                 for a, b, c in zip(points, points[1:], points[2:])]
        self.assertLess(max(turns), 12)
        self.assertEqual(points[0], (0, 0))
        self.assertEqual(points[-1], (0, 80))

    def test_street_end_is_joined_to_the_street_it_meets(self):
        lines = {'Main': LineString([(0, -50), (0, 50)]), 'Side': LineString([(6, 0), (60, 0)])}
        joined = connect_ends(lines, 9.0, METRES)
        self.assertEqual(joined['Side'].coords[0], (0, 0))
        self.assertEqual(len(joined['Main'].coords), 2)

    def test_distant_street_end_is_not_joined(self):
        lines = {'Main': LineString([(0, -50), (0, 50)]), 'Side': LineString([(30, 0), (60, 0)])}
        self.assertEqual(connect_ends(lines, 9.0, METRES)['Side'].coords[0], (30, 0))


if __name__ == '__main__':
    unittest.main()
