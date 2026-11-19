"""Printed elevations on the grading sheet, checked against labels read by eye."""
import json
import math
import sys
import unittest
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from data_tolerance import differences
from read_sheet4_grades import (
    GRADES_FILE,
    PLAN_PDF,
    REBUILD_TOLERANCE,
    build,
    read_grades,
)

# Value and position on the drawing of labels compared by eye with the sheet, at several rotations.
READ_BY_EYE = [(99.33, 424.3, 724.4), (99.94, 488.5, 671.6), (100.34, 489.5, 663.2), (97.21, 935.2, 676.4),
               (96.09, 933.0, 684.9), (98.56, 921.0, 458.2), (98.96, 912.2, 456.8), (99.46, 862.8, 448.8),
               (101.34, 851.6, 446.3), (98.93, 414.7, 775.5), (97.71, 451.7, 875.9), (98.11, 444.3, 881.6),
               (85.16, 1914.8, 410.4), (91.76, 1529.2, 180.1)]


class SheetFourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with pymupdf.open(ROOT/PLAN_PDF) as document:
            document[3].remove_rotation()
            cls.labels, cls.unread = read_grades(document[3].get_drawings())

    def nearest(self, x, y):
        return min(self.labels, key=lambda label: math.dist(label['center_pt'], (x, y)))

    def test_labels_read_by_eye_are_read_the_same(self):
        for value, x, y in READ_BY_EYE:
            label = self.nearest(x, y)
            self.assertLess(math.dist(label['center_pt'], (x, y)), 3, value)
            self.assertEqual(label['value'], value)

    def test_every_accepted_label_is_a_plausible_site_elevation(self):
        self.assertGreater(len(self.labels), 500)
        self.assertTrue(all(80 <= label['value'] <= 110 for label in self.labels))

    def test_doubtful_labels_are_set_aside_with_a_reason(self):
        self.assertEqual(sorted(label['text'] for label in self.unread), ['10.79', '191.09', '789.10'])
        self.assertTrue(all(label['reason'] for label in self.unread))


class SavedGradesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((ROOT/GRADES_FILE).read_text())

    def test_sheet_four_lines_up_with_sheet_three(self):
        offset = self.saved['sheet3_offset_pt']
        self.assertGreater(offset['matched_points'], 1000)
        self.assertLess(offset['rms_pt'], 0.2)

    def test_labels_have_survey_positions_on_the_site(self):
        for label in self.saved['labels']:
            self.assertTrue(167800 < label['easting'] < 169000 and 225300 < label['northing'] < 226400, label)

    def test_saved_grades_can_be_reproduced(self):
        self.assertEqual(differences(self.saved, build(ROOT), REBUILD_TOLERANCE), [])


if __name__ == '__main__':
    unittest.main()
