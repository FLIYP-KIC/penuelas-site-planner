"""Check proposed electrical routes against the original PDF and registered project lots."""
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import read_electrical_sheets as electrical
from data_tolerance import differences


class ElectricalNetworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.network = electrical.build()

    def test_record_rebuilds_from_the_pinned_plan(self):
        saved = json.loads((ROOT / electrical.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(differences(saved, self.network, .000001), [])

    def test_primary_traces_cover_the_project_poles(self):
        primary = self.network['primary']
        self.assertEqual(len({row['path'] for row in primary}), 38)
        poles = {int(n) for row in primary for n in re.findall(r'P(\d+)', row['poles'])}
        self.assertEqual(poles, set(range(3, 44)))
        self.assertAlmostEqual(sum(row['drawn_m'] for row in primary), 1538.4, delta=.1)
        self.assertEqual(self.network['summary']['primary_drawn_m'], 1538.4)

    def test_each_service_starts_inside_its_own_lot(self):
        candidates = json.loads((ROOT / electrical.CANDIDATES).read_text(encoding='utf-8'))
        lots = {r['lot']: r for r in candidates['lots']}
        services = self.network['services']
        self.assertEqual([r['lot'] for r in services], sorted(lots))
        self.assertEqual(len({r['arrow_path'] for r in services}), 178)
        self.assertEqual(Counter(r['phase'] for r in services), {1: 27, 2: 151})
        for r in services:
            with self.subTest(lot=r['lot']):
                lot = lots[r['lot']]
                self.assertEqual(r['phase'], lot['phase'])
                self.assertTrue(Polygon(lot['poly']).contains(Point(r['coordinates'][0])))
                self.assertEqual(r['paths'][0], r['arrow_path'] + 5)

    def test_traced_services_end_on_a_drawn_pedestal(self):
        paths = electrical.load_drawings(ROOT, [27])[27]
        ground, _ = electrical.sheet_to_ground(ROOT, 27)
        services = self.network['services']
        partial = {r['lot'] for r in services if r['pedestal_path'] is None}
        self.assertEqual(partial, {27, 86, 87, 188, 189, 192, 193})
        self.assertEqual(self.network['summary']['traced_to_pedestal'], 171)
        for r in services:
            if r['lot'] in partial:
                continue
            marker = paths[r['pedestal_path']]
            parts = electrical.path_parts(marker)
            if marker['closePath']:
                parts[0].append(parts[0][0])
            boundary = LineString(electrical.locate(parts, ground)[0])
            with self.subTest(lot=r['lot']):
                # .55 page points is about 0.2 m, or two millionths of a degree here.
                self.assertLess(boundary.distance(Point(r['coordinates'][-1])), .0000021)

    def test_feeders_preserve_each_printed_dash(self):
        feeders = self.network['feeders']
        self.assertEqual(len(feeders), 39)
        indices = set()
        for row in feeders:
            first, last = row['paths']
            ids = set(range(first, last + 1))
            self.assertTrue(indices.isdisjoint(ids))
            self.assertEqual(len(ids), len(row['parts']))
            self.assertTrue(all(len(dash) == 2 for dash in row['parts']))
            indices.update(ids)
        self.assertEqual(len(indices), 282)
