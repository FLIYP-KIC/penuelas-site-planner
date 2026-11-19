"""Guard the sewer sheet reading: characters, network, label pairing and the length and slope checks."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import read_sewer_sheet as sewer
from data_tolerance import differences


class ParseTests(unittest.TestCase):
    def test_label_forms(self):
        self.assertEqual(sewer.parse('D=60.00'), ('length', ('60.00',)))
        self.assertEqual(sewer.parse('S=.02558'), ('slope', ('02558',)))
        self.assertEqual(sewer.parse('S=0.00424'), ('slope', ('00424',)))
        self.assertEqual(sewer.parse('D=42.00S=.01357'), ('length_and_slope', ('42.00', '01357')))
        self.assertEqual(sewer.parse('59.00'), ('bare_length', ('59.00',)))
        self.assertEqual(sewer.parse('MH.N0.16'), ('number', ('16',)))  # the font draws O and 0 alike
        self.assertEqual(sewer.parse('N0.6'), ('number', ('6',)))
        self.assertEqual(sewer.parse('T=99.23'), ('top', ('99.23',)))
        self.assertEqual(sewer.parse('I=97.23'), ('invert', ('97.23',)))
        self.assertEqual(sewer.parse('3=T1..1/'), (None, ()))


class SlopeCheckTests(unittest.TestCase):
    def test_results(self):
        run = {'from': 0, 'to': 1, 'length': 50.0, 'slope': 0.02}
        self.assertEqual(sewer.slope_check(run, {0: 95.0, 1: 94.0})['result'], 'consistent')
        self.assertEqual(sewer.slope_check(run, {0: 94.0, 1: 95.0})['upstream'], 1)
        self.assertIn('possible drop', sewer.slope_check(run, {0: 95.0, 1: 93.5})['result'])
        self.assertEqual(sewer.slope_check(run, {0: 95.0, 1: 94.5})['result'], 'inverts fall less than the slope')
        self.assertEqual(sewer.slope_check({**run, 'slope': 0.1924}, {0: 95.0, 1: 94.0})['result'], 'printed slope implausible')
        self.assertIsNone(sewer.slope_check(run, {0: 95.0}))


class SewerNetworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = sewer.build()
        cls.summary = cls.record['summary']

    def test_record_is_current(self):
        saved = json.loads((ROOT / sewer.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(differences(saved, self.record, sewer.REBUILD_TOLERANCE), [])

    def test_templates_come_from_this_drawing(self):
        config = json.loads((ROOT / sewer.TEMPLATES_FILE).read_text(encoding='utf-8'))
        self.assertEqual(config['sha256'], hashlib.sha256((ROOT / config['source_pdf']).read_bytes()).hexdigest())
        self.assertEqual(config['page'], 17)
        self.assertTrue(set('0123456789.=DSTIMHN') <= {t['char'] for t in config['templates']})
        self.assertTrue(all(len(t['samples']) >= 2 for t in config['templates']))

    def test_network(self):
        self.assertEqual(self.summary['manholes'], 48)
        self.assertEqual(self.summary['runs'], 48)
        self.assertAlmostEqual(self.summary['drawn_main_m'], 2526.6, delta=2)
        for run in self.record['runs']:
            self.assertGreaterEqual(run['cover'], sewer.RUN_COVER)
            self.assertNotEqual(run['from'], run['to'])

    def test_printed_lengths_match_the_drawn_runs(self):
        self.assertGreaterEqual(self.summary['runs_with_length'], 47)
        self.assertGreaterEqual(self.summary['lengths_within_0_5_m'], 45)
        self.assertGreaterEqual(self.summary['runs_with_slope'], 44)

    def test_manhole_labels_are_consistent(self):
        manholes = [m for m in self.record['manholes'] if 'top' in m]
        self.assertGreaterEqual(len(manholes), 30)
        for m in manholes:
            if 'invert' in m:
                self.assertTrue(0.5 < m['top'] - m['invert'] < 4, m)
            if m['grade_gap_m'] is not None:
                self.assertLess(m['grade_gap_m'], 0.5, m)

    def test_slope_checks_confirm_the_readings(self):
        checks = self.summary['slope_checks']
        self.assertGreaterEqual(checks.get('consistent', 0), 5)
        implausible = [r for r in self.record['runs'] if r.get('slope_check', {}).get('result') == 'printed slope implausible']
        self.assertEqual({r['slope'] for r in implausible}, {0.1924})


if __name__ == '__main__':
    unittest.main()
