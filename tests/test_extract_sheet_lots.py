import importlib.util
import sys
import unittest
from pathlib import Path

from shapely.geometry import LineString

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import extract_sheet_lots as sheet

# A standard lot is 13 m wide and 24 m deep. At 1:1000 that is 36.85 by 68.03 points.
LOT_WIDTH_PT = 13 / sheet.METRES_PER_POINT
LOT_DEPTH_PT = 24 / sheet.METRES_PER_POINT


def row_of_lots(count, gap):
    """Front and rear lines with side lines that stop `gap` points short of both, as on the sheet."""
    width = count * LOT_WIDTH_PT
    lines = [LineString([(0, 0), (width, 0)]), LineString([(0, LOT_DEPTH_PT), (width, LOT_DEPTH_PT)])]
    lines += [LineString([(i * LOT_WIDTH_PT, gap), (i * LOT_WIDTH_PT, LOT_DEPTH_PT - gap)]) for i in range(count + 1)]
    return lines


class ScaleTests(unittest.TestCase):
    def test_one_point_on_a_1_to_1000_sheet_is_about_35_centimetres(self):
        self.assertAlmostEqual(sheet.METRES_PER_POINT, 0.35278, places=5)


class CurveTests(unittest.TestCase):
    def test_flattened_curve_starts_and_ends_on_its_end_points(self):
        points = sheet.flatten_curve((0, 0), (0, 10), (10, 10), (10, 0))
        self.assertEqual(points[0], (0, 0))
        self.assertEqual(points[-1], (10, 0))

    def test_flattened_curve_bulges_towards_its_control_points(self):
        points = sheet.flatten_curve((0, 0), (0, 10), (10, 10), (10, 0))
        self.assertAlmostEqual(max(y for _, y in points), 7.5, places=6)


class SubpathTests(unittest.TestCase):
    def test_runs_that_join_end_to_start_form_one_ring(self):
        rings = sheet.split_subpaths([[(0, 0), (5, 0)], [(5, 0), (5, 5)], [(5, 5), (0, 0)]])
        self.assertEqual(rings, [[(0, 0), (5, 0), (5, 5), (0, 0)]])

    def test_a_jump_starts_a_new_ring(self):
        rings = sheet.split_subpaths([[(0, 0), (5, 0)], [(5, 0), (0, 0)], [(20, 20), (25, 20)], [(25, 20), (20, 20)]])
        self.assertEqual(len(rings), 2)
        self.assertEqual(rings[1][0], (20, 20))


class CentrelineTests(unittest.TestCase):
    def test_thin_filled_strip_becomes_the_line_down_its_middle(self):
        line = sheet.centreline([(0, 0), (100, 0), (100, 0.5), (0, 0.5)])
        self.assertAlmostEqual(line.length, 100, places=1)
        self.assertTrue(all(abs(y - 0.25) < 0.26 for _, y in line.coords))

    def test_strip_with_pointed_ends_runs_tip_to_tip(self):
        # Frontage lines on the sheet are six-sided: two long edges and a two-edge cap at each end.
        line = sheet.centreline([(0, 0.25), (1, 0), (99, 0), (100, 0.25), (99, 0.5), (1, 0.5)])
        self.assertAlmostEqual(line.length, 100, places=1)

    def test_bent_strip_follows_the_bend(self):
        line = sheet.centreline([(0, 0), (50, 0), (50, 50), (49.5, 50), (49.5, 0.5), (0, 0.5)])
        self.assertAlmostEqual(line.length, 99.5, delta=1.0)

    def test_fat_filled_shape_is_not_a_line(self):
        self.assertIsNone(sheet.centreline([(0, 0), (100, 0), (100, 5), (0, 5)]))

    def test_short_strip_such_as_a_digit_stroke_is_ignored(self):
        self.assertIsNone(sheet.centreline([(0, 0), (4, 0), (4, 0.5), (0, 0.5)]))

    def test_folded_strip_is_ignored_rather_than_cut_across(self):
        # A U-shaped band: its farthest-apart corners are not its two ends.
        outer = [(0, 0), (50, 0), (50, 50), (0, 50)]
        inner = [(0, 49.5), (49.5, 49.5), (49.5, 0.5), (0, 0.5)]
        self.assertIsNone(sheet.centreline(outer + inner))

    def test_self_crossing_ring_is_ignored_rather_than_guessed(self):
        self.assertIsNone(sheet.centreline([(0, 0), (100, 0.5), (100, 0), (0, 0.5)]))


class ExtendTests(unittest.TestCase):
    def test_line_grows_by_the_distance_at_both_ends(self):
        line = sheet.extend(LineString([(10, 0), (20, 0)]), 1.5)
        self.assertEqual(list(line.coords), [(8.5, 0.0), (21.5, 0.0)])


class FaceTests(unittest.TestCase):
    def test_side_lines_that_stop_short_still_close_into_lots(self):
        faces = sheet.candidate_faces(row_of_lots(3, gap=0.4))
        self.assertEqual(len(faces), 3)

    def test_without_gap_closing_those_lots_stay_open(self):
        self.assertEqual(sheet.candidate_faces(row_of_lots(3, gap=0.4), gap=0), [])

    def test_recovered_standard_lot_measures_312_square_metres(self):
        faces = sheet.candidate_faces(row_of_lots(1, gap=0.4))
        self.assertAlmostEqual(sheet.area_m2(faces[0]), 312.0, delta=0.5)

    def test_lot_number_circle_inside_a_lot_does_not_reduce_its_area(self):
        circle = LineString([(18, 34), (22, 30), (18, 26), (14, 30), (18, 34)])
        with_circle = sheet.lot_sized(sheet.candidate_faces(row_of_lots(1, gap=0.4) + [circle]))
        self.assertEqual(len(with_circle), 1)
        self.assertAlmostEqual(sheet.area_m2(with_circle[0]), 312.0, delta=0.5)

    def test_shape_that_encloses_another_lot_sized_shape_is_not_counted_as_a_lot(self):
        # A block outline with a single lot drawn inside it must give one lot, not two.
        block = LineString([(-20, -20), (60, -20), (60, 90), (-20, 90), (-20, -20)])
        lots = sheet.lot_sized(sheet.candidate_faces(row_of_lots(1, gap=0.4) + [block]))
        self.assertEqual([round(sheet.area_m2(lot)) for lot in lots], [312])

    def test_street_sized_and_sliver_faces_are_not_lots(self):
        sliver = [LineString([(0, 0), (30, 0)]), LineString([(30, 0), (30, 3)]), LineString([(30, 3), (0, 3)]), LineString([(0, 3), (0, 0)])]
        self.assertEqual(sheet.lot_sized(sheet.candidate_faces(sliver, gap=0)), [])


class TableMatchTests(unittest.TestCase):
    def test_area_within_one_percent_of_a_table_value_matches(self):
        self.assertEqual(sheet.count_table_matches([310.5], [312.0]), 1)

    def test_area_two_percent_off_does_not_match(self):
        self.assertEqual(sheet.count_table_matches([305.0], [312.0]), 0)

    def test_matching_finds_the_most_pairs_not_just_the_nearest(self):
        # 311 is nearest to 312, but must take 308.5 so that 314.5 can still have 312.
        self.assertEqual(sheet.count_table_matches([311.0, 314.5], [312.0, 308.5]), 2)

    def test_each_table_entry_is_matched_once(self):
        self.assertEqual(sheet.count_table_matches([312.0, 312.1, 311.9], [312.0, 312.0]), 2)


@unittest.skipUnless(importlib.util.find_spec('pymupdf'), 'PyMuPDF is needed to read the drawing set')
class RealSheetTests(unittest.TestCase):
    def test_known_recovery_baseline_for_the_lotification_sheet(self):
        summary = sheet.review_sheet(ROOT)['summary']
        self.assertEqual(summary, {'lot_sized_shapes': 188, 'matching_a_deal_lot_table_area': 145, 'deal_lots': 178},
                         'Recovery changed. If the code is unchanged, check the installed PyMuPDF version.')


if __name__ == '__main__':
    unittest.main()
