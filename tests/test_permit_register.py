"""Keep the permit register traceable and its schedule dates in step with the workbooks."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import financing_workbooks as financing

REGISTER = json.loads((ROOT / 'scripts/data/permit-register.json').read_text(encoding='utf-8'))
ITEMS = {item['id']: item for item in REGISTER['items']}


def schedule(key):
    """First and last monthly draw per line, and the closing months, from one workbook.

    The first column holds amounts paid at the land closing, so work dates start from the second.
    """
    model = financing.read_model(financing.MODELS[key])
    months = model['months']
    draws = {}
    for line in model['lines']:
        used = [months[i] for i, d in enumerate(line['draws']) if i and d]
        if used:
            draws[line['label']] = (used[0], used[-1])
    closings = [m for m, n in zip(months, model['closings']) if n]
    return draws, (closings[0], closings[-1])


class PermitRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.phase1 = schedule('phase1')
        cls.phase2 = schedule('phase2')

    def test_sources_are_preserved(self):
        for name, source in REGISTER['sources'].items():
            digest = hashlib.sha256((ROOT / source['file']).read_bytes()).hexdigest()
            self.assertEqual(digest, source['sha256'], name)

    def test_entries_separate_documents_requirements_and_verification(self):
        for item in REGISTER['items']:
            self.assertTrue(item['historical'], item['id'])
            for entry in item['historical']:
                self.assertIn(entry['source'], REGISTER['sources'], item['id'])
            self.assertIsInstance(item['open'], list, item['id'])
            # Owner answers are recorded with who and when, apart from independent verification.
            for answer in item['owner']:
                self.assertEqual(set(answer), {'date', 'by', 'says'}, item['id'])
            # Nothing has been independently confirmed. A verified entry must say how and when.
            if item['verified'] is not None:
                self.assertTrue({'how', 'date', 'by'} <= set(item['verified']), item['id'])
        self.assertTrue(all(item['verified'] is None for item in REGISTER['items']))

    def test_phase_1_pui_expires_before_phase_1_work_ends(self):
        item = ITEMS['phase-1-pui']['schedule']
        draws, closings = self.phase1
        self.assertEqual(item['phase1_last_site_draw'], draws['NEW SITE IMPROVEMENTS'][1])
        self.assertEqual(item['phase1_last_construction_draw'], draws['UNITS CONSTRUCTION'][1])
        self.assertEqual(item['phase1_closings'], f'{closings[0]} to {closings[1]}')
        expiry_month = item['expires'][:7]
        self.assertLess(expiry_month, item['phase1_last_site_draw'])
        self.assertLess(expiry_month, closings[0])

    def test_phase_2_prerequisites_are_due_when_phase_2_work_starts(self):
        draws, _ = self.phase2
        item = ITEMS['phase-2-commencement']['schedule']
        self.assertEqual(item['phase2_site_and_construction_start'], draws['NEW SITE IMPROVEMENTS'][0])
        self.assertEqual(item['phase2_site_and_construction_start'], draws['UNITS CONSTRUCTION'][0])
        self.assertEqual(item['phase2_cfse_first_draw'], draws['CFSE (WORKERS COMP)'][0])
        for key in ('phase-2-trees', 'traffic-study'):
            start = next(iter(ITEMS[key]['schedule'].values()))
            self.assertEqual(start, draws['NEW SITE IMPROVEMENTS'][0], key)

    def test_restart_dates_and_first_closings(self):
        dev = ITEMS['development-permit']['schedule']
        self.assertEqual(dev['phase1_work_starts'], self.phase1[0]['NEW SITE IMPROVEMENTS'][0])
        self.assertEqual(dev['phase2_work_starts'], self.phase2[0]['NEW SITE IMPROVEMENTS'][0])
        first = min(self.phase1[1][0], self.phase2[1][0])
        self.assertEqual(ITEMS['lot-registration']['schedule']['first_closings'], first)

    def test_building_system_evidence(self):
        approval = (ROOT / REGISTER['sources']['kahlua-approval']['file'])
        import pymupdf
        text = ''.join(page.get_text() for page in pymupdf.open(approval))
        self.assertIn('Hormigón Armado y', text)
        self.assertIn('2021-APS-003847', text)
        self.assertNotIn('TIPS', text)
        claims = [e for e in ITEMS['kahlua-model']['historical'] if 'TIPS' in e['says']]
        self.assertEqual({e['source'] for e in claims}, {'one-pager', 'investment-summary'})

    def test_owner_answers_of_november_19(self):
        self.assertIn('within the 2-year period', ITEMS['development-permit']['owner'][0]['says'])
        self.assertIn('TIPS approval is being sought', ITEMS['kahlua-model']['owner'][0]['says'])
        # An owner answer does not close a requirement that needs a document.
        self.assertTrue(ITEMS['kahlua-model']['open'])
        self.assertEqual(len(ITEMS['phase-2-commencement']['open']), 3)


if __name__ == '__main__':
    unittest.main()
