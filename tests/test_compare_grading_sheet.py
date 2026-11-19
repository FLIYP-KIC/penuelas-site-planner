"""How far the existing ground must move to reach the engineer's pads."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from compare_grading_sheet import (
    AGREEMENT_LIMIT_M,
    OUTPUT,
    REBUILD_TOLERANCE,
    build,
    classify,
    compare_lot,
)
from data_tolerance import differences


def record(pad, ground):
    return {'lot': 7, 'pad_elevation_m': pad, 'existing_ground_m': ground, 'cut_m3': 1.0, 'fill_m3': 2.0,
            'label_count': 4, 'surrounds_home': True}


class ClassifyTests(unittest.TestCase):
    def test_ground_within_the_limit_is_near_the_pad(self):
        self.assertEqual(classify(AGREEMENT_LIMIT_M), 'near_design')
        self.assertEqual(classify(-AGREEMENT_LIMIT_M), 'near_design')

    def test_a_pad_above_the_ground_means_raising_it(self):
        self.assertEqual(classify(AGREEMENT_LIMIT_M+0.01), 'raise_ground')

    def test_a_pad_below_the_ground_means_lowering_it(self):
        self.assertEqual(classify(-AGREEMENT_LIMIT_M-0.01), 'lower_ground')


class CompareLotTests(unittest.TestCase):
    def test_change_is_the_engineers_pad_minus_existing_ground(self):
        result = compare_lot(record(95.43, 97.66))
        self.assertEqual(result, {'lot': 7, 'design_pad_m': 95.43, 'existing_ground_m': 97.66, 'change_m': -2.23,
                                  'status': 'lower_ground', 'label_count': 4, 'surrounds_home': True})


class SavedComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((ROOT/OUTPUT).read_text())

    def test_every_lot_has_a_result(self):
        self.assertEqual(len({lot['lot'] for lot in self.saved['lots']}), 178)

    def test_summary_counts_add_up(self):
        self.assertEqual(sum(self.saved['summary']['counts'].values()), 178)

    def test_labels_that_could_not_be_read_are_listed(self):
        self.assertEqual(len(self.saved['summary']['labels_set_aside']), 3)

    def test_saved_comparison_can_be_reproduced(self):
        self.assertEqual(differences(self.saved, build(ROOT), REBUILD_TOLERANCE), [])


if __name__ == '__main__':
    unittest.main()
