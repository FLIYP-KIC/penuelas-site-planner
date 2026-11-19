"""Screening pads and cut/fill for the recovered lots."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from calculate_earthwork import (
    REBUILD_TOLERANCE,
    Terrain,
    build,
    cell_coverage,
    decode_heights,
    encode_heights,
    lot_volumes,
    median_ground,
)
from data_tolerance import differences
from design_grades import fit_surface
from validate_earthwork import HOMES_FILE, validate_earthwork


def sloped_terrain(size=40, slope=0.1):
    """A plane rising eastward. Cell centers sit at half metres from the west edge."""
    east = np.arange(size)+0.5
    return Terrain(heights=np.tile(100+slope*east, (size, 1)), west=0.0, north=float(size), cell_m=1.0)


class TerrainTests(unittest.TestCase):
    def test_heights_survive_storage_to_the_centimetre(self):
        heights = np.array([[91.234, 148.03], [79.08, 100.0]])
        self.assertTrue(np.allclose(decode_heights(encode_heights(heights)), np.round(heights, 2)))

    def test_missing_heights_cannot_be_stored(self):
        with self.assertRaises(ValueError):
            encode_heights(np.array([[91.0, -9999.0]]))

    def test_partly_covered_cells_count_by_their_covered_share(self):
        _, _, shares = cell_coverage(box(10.5, 10, 12, 11), sloped_terrain())
        self.assertAlmostEqual(float(shares.sum()), 1.5)
        self.assertAlmostEqual(float(shares.min()), 0.5)

    def test_a_shape_outside_the_terrain_is_refused(self):
        with self.assertRaises(ValueError):
            cell_coverage(box(35, 35, 45, 45), sloped_terrain())


def level(height):
    return fit_surface([{'value': height, 'easting': 0.0, 'northing': 0.0}])


class GroundTests(unittest.TestCase):
    def test_existing_ground_is_the_median_under_the_home(self):
        self.assertAlmostEqual(median_ground(box(10, 10, 20, 20), sloped_terrain()), 101.5)


class VolumeTests(unittest.TestCase):
    def test_ground_already_at_the_design_surface_needs_no_earthwork(self):
        flat = Terrain(heights=np.full((40, 40), 95.0), west=0.0, north=40.0, cell_m=1.0)
        self.assertEqual(lot_volumes(box(5, 5, 25, 25), level(95.0), flat), (0.0, 0.0))

    def test_ground_above_the_design_surface_is_cut_and_ground_below_is_fill(self):
        cut, fill = lot_volumes(box(10, 10, 20, 20), level(101.5), sloped_terrain())
        self.assertAlmostEqual(cut, 12.5)
        self.assertAlmostEqual(fill, 12.5)

    def test_a_design_surface_above_the_ground_only_needs_fill(self):
        cut, fill = lot_volumes(box(10, 10, 20, 20), level(103.0), sloped_terrain())
        self.assertEqual(cut, 0.0)
        self.assertAlmostEqual(fill, 150.0)

    def test_a_sloped_design_surface_matching_the_ground_needs_no_earthwork(self):
        labels = [{'value': 100+0.1*east, 'easting': east, 'northing': north}
                  for east, north in ((5.0, 5.0), (30.0, 5.0), (5.0, 30.0), (30.0, 30.0))]
        cut, fill = lot_volumes(box(10, 10, 20, 20), fit_surface(labels), sloped_terrain())
        self.assertAlmostEqual(cut, 0.0)
        self.assertAlmostEqual(fill, 0.0)


class SavedEarthworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((ROOT/'src/data/aligned_earthwork.json').read_text())
        cls.lots = json.loads((ROOT/'src/data/registered_candidates.json').read_text())['lots']

    def test_saved_estimate_covers_every_lot_and_meets_the_contract(self):
        digest = hashlib.sha256((ROOT/HOMES_FILE).read_bytes()).hexdigest()
        self.assertEqual(self.saved['status'], 'screening_estimate')
        self.assertEqual(validate_earthwork(self.saved, {lot['lot']: lot['phase'] for lot in self.lots}, digest), [])

    def test_pads_follow_the_engineers_grades_and_keep_the_existing_ground(self):
        for record in self.saved['lots']:
            self.assertIsInstance(record['existing_ground_m'], float, record['lot'])
            self.assertGreaterEqual(record['label_count'], 1, record['lot'])
        self.assertIn('sheet 4', self.saved['method'])

    def test_saved_estimate_reports_true_one_metre_terrain(self):
        self.assertEqual(self.saved['dem']['resolution_m'], 1.0)
        self.assertIn('PR_PuertoRicoUSVI_D24', self.saved['dem']['source'])

    def test_saved_estimate_can_be_reproduced(self):
        self.assertEqual(differences(self.saved, build(ROOT), REBUILD_TOLERANCE), [])


if __name__ == '__main__':
    unittest.main()
