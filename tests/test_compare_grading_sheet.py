"""Compare screening pads with the elevations printed on grading sheet 4."""
import json
import sys
import unittest
from pathlib import Path

from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from compare_grading_sheet import (
    AGREEMENT_LIMIT_M,
    OUTPUT,
    REBUILD_TOLERANCE,
    build,
    classify,
    compare_lot,
    labels_around,
    sheet_grade,
)
from data_tolerance import differences

LOT = box(0, 0, 12, 26)
HOME = Point(6, 13)


def label(value, easting, northing):
    return {'value': value, 'easting': easting, 'northing': northing}


CORNERS = [label(90.0, 0, 0), label(90.0, 12, 0), label(92.0, 0, 26), label(92.0, 12, 26)]


class LabelTests(unittest.TestCase):
    def test_labels_on_or_just_beside_the_lot_belong_to_it(self):
        near = [label(90.0, 6, 26.5), label(90.0, 6, 13)]
        self.assertEqual(labels_around(LOT, near), near)

    def test_labels_across_a_rear_line_belong_to_the_next_lot(self):
        self.assertEqual(labels_around(LOT, [label(90.0, 6, 27.5)]), [])

    def test_sheet_grade_is_weighted_toward_the_labels_closest_to_the_home(self):
        self.assertAlmostEqual(sheet_grade(CORNERS, HOME), 91.0)
        closer = [label(90.0, 6, 11), label(92.0, 6, 25)]
        self.assertLess(sheet_grade(closer, HOME), 91.0)


class ClassifyTests(unittest.TestCase):
    def test_a_pad_within_the_limit_agrees(self):
        self.assertEqual(classify(AGREEMENT_LIMIT_M), 'agrees')
        self.assertEqual(classify(-AGREEMENT_LIMIT_M), 'agrees')

    def test_differences_beyond_the_limit_say_which_way(self):
        self.assertEqual(classify(AGREEMENT_LIMIT_M+0.01), 'pad_higher')
        self.assertEqual(classify(-AGREEMENT_LIMIT_M-0.01), 'pad_lower')


class CompareLotTests(unittest.TestCase):
    def test_labels_surrounding_the_home_give_a_full_comparison(self):
        result = compare_lot(7, LOT, HOME, 91.2, CORNERS)
        self.assertEqual(result, {'lot': 7, 'sheet_grade_m': 91.0, 'difference_m': 0.2, 'status': 'agrees',
                                  'label_count': 4, 'surrounds_home': True})

    def test_labels_on_one_side_of_the_home_are_marked(self):
        result = compare_lot(7, LOT, HOME, 91.2, CORNERS[:2])
        self.assertFalse(result['surrounds_home'])

    def test_a_lot_without_labels_is_reported_as_not_compared(self):
        result = compare_lot(7, LOT, HOME, 91.2, [])
        self.assertEqual(result['status'], 'not_compared')
        self.assertIsNone(result['difference_m'])


class SavedComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((ROOT/OUTPUT).read_text())

    def test_every_lot_has_a_result(self):
        self.assertEqual(len(self.saved['lots']), 178)
        self.assertEqual(len({lot['lot'] for lot in self.saved['lots']}), 178)

    def test_summary_counts_add_up(self):
        counts = self.saved['summary']['counts']
        self.assertEqual(sum(counts.values()), 178)

    def test_labels_that_could_not_be_read_are_listed(self):
        self.assertEqual(len(self.saved['summary']['labels_set_aside']), 3)

    def test_saved_comparison_can_be_reproduced(self):
        self.assertEqual(differences(self.saved, build(ROOT), REBUILD_TOLERANCE), [])


if __name__ == '__main__':
    unittest.main()
