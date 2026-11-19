"""Guard the utility sheet registration and the sewer manhole check."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import register_utility_sheets as utility
from data_tolerance import differences


class SimilarityFitTests(unittest.TestCase):
    def test_recovers_scale_rotation_and_shift(self):
        rng = np.random.default_rng(0)
        source = rng.uniform(0, 2000, size=(50, 2))
        expected = (0.99937 * np.exp(1j * np.radians(0.01)), -184.1 + 2.5j)
        scale_rotation, shift = utility.fit_similarity(source, utility.apply(expected, source))
        self.assertAlmostEqual(abs(scale_rotation), 0.99937, places=9)
        self.assertAlmostEqual(np.degrees(np.angle(scale_rotation)), 0.01, places=7)
        self.assertAlmostEqual(shift, expected[1], places=6)


class UtilitySheetRegistrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = utility.build()
        cls.sheets = cls.record['sheets']

    def test_record_is_current(self):
        saved = json.loads((ROOT / utility.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(differences(saved, self.record, utility.REBUILD_TOLERANCE), [])

    def test_streets_stormwater_and_sewer_share_sheet_3_scale(self):
        for page in ('5', '12', '17'):
            sheet = self.sheets[page]
            self.assertLess(abs(sheet['scale'] - 1), 2e-5, page)
            self.assertLess(abs(sheet['rotation_deg']), 0.01, page)
            self.assertGreater(sheet['matched_points'], 1000, page)
            self.assertLess(sheet['rms_pt'], 0.2, page)
            self.assertGreater(min(sheet['matched_extent_share']), 0.7, page)

    def test_electrical_sheets_are_drawn_slightly_smaller(self):
        for page in ('26', '27', '30'):
            sheet = self.sheets[page]
            self.assertAlmostEqual(sheet['scale'], 0.99937, delta=5e-5)
            self.assertGreater(sheet['matched_points'], 350, page)
            self.assertLess(sheet['rms_pt'], 0.2, page)
            # A shift alone matched under half as many points.
            self.assertLess(sheet['shift_only']['matched_points'], sheet['matched_points'], page)

    def test_water_sheet_matches_only_part_of_the_sheet(self):
        sheet = self.sheets['18']
        self.assertGreaterEqual(sheet['matched_points'], 90)
        self.assertLess(sheet['rms_pt'], 0.2)
        self.assertLess(max(sheet['matched_extent_share']), 0.6)
        self.assertAlmostEqual(sheet['scale'], self.sheets['27']['scale'], delta=1e-4)

    def test_sewer_manholes_sit_on_the_existing_traces(self):
        manholes = self.record['sewer_manholes']
        self.assertEqual(manholes['count'], 48)
        self.assertLess(manholes['to_existing_trace_m']['median'], 1.0)
        near = [m for m in manholes['manholes'] if m['to_existing_trace_m'] < 1.5]
        self.assertGreaterEqual(len(near), 47)


if __name__ == '__main__':
    unittest.main()
