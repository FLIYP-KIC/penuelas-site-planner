"""Check the source-backed lot summaries and map coverage boundaries."""
import json
import sys
import unittest
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import read_lot_utilities as utility
from data_tolerance import differences


class LotUtilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = utility.build()
        cls.lots = cls.record['lots']

    def test_reproducible_record_covers_the_recovered_lots(self):
        saved = json.loads((ROOT / utility.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(differences(saved, self.record, .000001), [])
        plan = utility.read(ROOT, utility.CANDIDATES)
        self.assertEqual(set(map(int, self.lots)), {row['lot'] for row in plan['lots']})
        for number, row in self.lots.items():
            with self.subTest(lot=number):
                self.assertTrue({'easements', 'power', 'sewer', 'storm', 'water'} <= row.keys())
                self.assertEqual(row['field_observations'], [])
                self.assertGreaterEqual(len(row['driveway']), 1)

    def test_supported_outlines_and_unknown_width(self):
        features = self.record['easements']
        self.assertEqual([f['id'] for f in features if f['width_m'] is None], ['E-01'])
        self.assertEqual(len([f for f in features if f['width_m'] == 3.048]), 10)
        self.assertEqual(features[0]['width_m'], 30.48)
        entrance = next(f for f in features if f['id'] == 'E-01')
        self.assertIn('P6', entrance['location'])
        self.assertIsNone(entrance['length_m'])
        for f in features:
            points = [utility.ground(*p) for p in f['coordinates']]
            shape = Polygon(points) if f['width_m'] is not None else LineString(points)
            self.assertTrue(shape.is_valid)
            self.assertIsNone(f['recorded_reference'])
        self.assertEqual(self.record['summary']['lots_with_easements'], 20)
        self.assertEqual(self.record['summary']['homes_with_crossings'], 10)
        self.assertEqual(self.record['summary']['driveways_with_crossings'], 0)

    def test_crossing_screen_identifies_home_and_driveway_separately(self):
        lot = Polygon([(168000, 225000), (168010, 225000), (168010, 225010), (168000, 225010)])
        easement = Polygon([(168002, 225000), (168004, 225000), (168004, 225010), (168002, 225010)])
        home = Polygon([(168003, 225004), (168006, 225004), (168006, 225008), (168003, 225008)])
        driveway = Polygon([(168003, 225000), (168006, 225000), (168006, 225004), (168003, 225004)])
        hit, = utility.review_crossings(lot, home, driveway, [(easement, {'id': 'test', 'width_m': 2})])
        self.assertEqual((hit['lot_m2'], hit['home_m2'], hit['driveway_m2']), (20, 4, 4))
        self.assertEqual(len(hit['crossings']), 2)

    def test_calle_4_drawings_and_fit_boundary(self):
        for number, sewer_path, water_status in [('53', 3371, 'drawn'), ('54', 3373, 'partial')]:
            row = self.lots[number]
            self.assertEqual(row['street'], 'Calle 4')
            self.assertEqual(row['easements'], [])
            self.assertEqual(row['power']['secondary']['pedestal_path'], 5424)
            self.assertEqual(row['sewer']['service']['source_paths'], [sewer_path])
            self.assertEqual(row['sewer']['service']['main'], 'Calle 4 · MH 17–7')
            self.assertIsNone(row['storm']['nearby'])
            basin = row['storm']['catchment']
            self.assertEqual((basin['id'], basin['inlet'], basin['next_inlet']), ('7A', '7A', '7'))
            self.assertEqual((basin['street_grade_pct'], basin['downhill_toward']), (2.25, 'Calle 1'))
            self.assertEqual(row['water']['coverage'], 'outside')
            self.assertEqual(row['water']['service']['status'], water_status)
        self.assertEqual(self.lots['54']['water']['service']['fitting'], '4-inch drilled cast-iron cap')
        self.assertEqual({n for n, row in self.lots.items() if 'catchment' in row['storm']}, {'53', '54'})

    def test_traced_and_partial_power_endpoints_are_preserved(self):
        partial = {int(k) for k, r in self.lots.items() if r['power']['secondary']['status'] == 'partial'}
        self.assertEqual(partial, {27, 86, 87, 188, 189, 192, 193})
        self.assertEqual(self.lots['187']['power']['secondary']['pedestal_path'], 9718)
        self.assertIsNone(self.lots['188']['power']['secondary']['pedestal_path'])
        for number in ('187', '188'):
            hit, = self.lots[number]['easements']
            self.assertEqual(hit['id'], 'DG-08')
            self.assertGreater(hit['lot_m2'], 13)
            self.assertEqual(len(hit['lot_overlap']), 1)
            self.assertEqual(self.lots[number]['water']['coverage'], 'outside_east')

    def test_water_overlay_stays_inside_fit_and_shared_feed_is_separate(self):
        water = self.record['water']
        hull = Polygon([utility.ground(*p) for p in water['coverage_boundary']]).buffer(.002)
        for route in water['mains']:
            for part in route['parts']:
                self.assertTrue(hull.covers(LineString([utility.ground(*p) for p in part])))
        self.assertEqual(len(water['hydrants']), 9)
        for hydrant in water['hydrants']:
            self.assertTrue(hull.covers(Point(utility.ground(*hydrant['point']))))
        shared = water['shared_approach']
        self.assertEqual(shared['length_m'], 112.7)
        self.assertEqual(shared['coverage'], 'outside_fit')
        self.assertNotIn('coordinates', shared)


if __name__ == '__main__':
    unittest.main()
