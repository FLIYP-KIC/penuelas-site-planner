"""Verify that the new site-cost source and extracted record remain traceable."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SiteCostSourceTests(unittest.TestCase):
    def test_joint_venture_documents_are_preserved_byte_for_byte(self):
        record = json.loads((ROOT / 'scripts/data/jv-proposal-sources.json').read_text())
        for source in record['files'] + record['same_as_archived']:
            self.assertEqual(hashlib.sha256((ROOT / source['file']).read_bytes()).hexdigest(), source['sha256'], source['file'])

    def test_source_archive_and_budget_reconcile(self):
        source = json.loads((ROOT / 'scripts/data/site-cost-source.json').read_text())
        self.assertEqual(hashlib.sha256((ROOT / source['file']).read_bytes()).hexdigest(), source['sha256'])
        cells = source['cells']
        totals = ['G6','G14','G21','G30','G38','G43','G53']
        self.assertAlmostEqual(sum(cells[c]['value'] for c in totals), cells['D54']['value'], places=6)
        for lo, hi, total in [(2,5,'G6'),(8,13,'G14'),(16,20,'G21'),(23,29,'G30'),(32,37,'G38'),(40,42,'G43'),(45,52,'G53')]:
            calculated = sum(cells[f'D{row}']['value'] * cells[f'F{row}']['value'] for row in range(lo,hi+1))
            self.assertAlmostEqual(calculated, cells[total]['value'], places=6)
        self.assertAlmostEqual(cells['D55']['value'], cells['D54']['value']/27, places=6)
        self.assertEqual(cells['D11']['value'], 26)
        self.assertEqual(cells['D12']['value'], 26)
