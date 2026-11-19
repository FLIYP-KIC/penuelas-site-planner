"""Guard the storm sheet reading: labels, structures, network, flow and the length, invert and size checks."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import read_storm_sheet as storm
from data_tolerance import differences


class ParseTests(unittest.TestCase):
    def test_label_forms(self):
        self.assertEqual(storm.parse('D=59.00'), ('length', ('59.00',)))
        self.assertEqual(storm.parse('D=2217'), ('length_without_point', ('22', '17')))
        self.assertEqual(storm.parse('21.50'), ('bare_length', ('21.50',)))
        self.assertEqual(storm.parse('18ø'), ('diameter', ('18',)))
        self.assertEqual(storm.parse('POCETONO.7A'), ('inlet', ('7A',)))
        self.assertEqual(storm.parse('POCETONO.20'), ('inlet', ('20',)))
        self.assertEqual(storm.parse("REGISTRO''A''"), ('registro', ('A',)))
        self.assertEqual(storm.parse('T=96.90'), ('top', ('96.90',)))
        self.assertEqual(storm.parse('I=95.60'), ('invert', ('95.60',)))
        self.assertEqual(storm.parse('36/'), (None, ()))

    def test_a_stray_stroke_at_the_end_of_a_label_is_dropped(self):
        line = {'text': 'D=31.58H', 'scores': [0.9, 0.95, 0.9, 0.9, 0.99, 0.9, 0.9, 0.36]}
        self.assertEqual(storm.trim_weak_ends(line)['text'], 'D=31.58')
        self.assertEqual(storm.trim_weak_ends({**line, 'scores': [0.9]*8})['text'], 'D=31.58H')  # a clear character stays
        self.assertEqual(storm.trim_weak_ends({'text': 'D=59.00', 'scores': [0.3]*7})['text'], 'D=59.00')


class CheckTests(unittest.TestCase):
    def test_flow_is_traced_to_the_outfall(self):
        found = [{'kind': 'inlet'}, {'kind': 'inlet'}, {'kind': 'headwall'}, {'kind': 'inlet'}]
        runs = [{'from': 0, 'to': 1}, {'from': 2, 'to': 1}, {'from': 3, 'to': 1}]
        outfall, flow = storm.trace_flow(found, runs)
        self.assertEqual(outfall, {0: 2, 1: 2, 2: 2, 3: 2})
        self.assertEqual(flow, {0: (0, 1), 1: (1, 2), 2: (3, 1)})

    def test_inverts_along_the_flow(self):
        run = {'measured_m': 50.2, 'length': 50.0}
        self.assertEqual(storm.invert_check(run, 0, 1, {0: 95.0, 1: 94.0}),
                         {'invert_drop_m': 1.0, 'slope': 0.02, 'result': 'falls toward the outfall'})
        self.assertEqual(storm.invert_check(run, 0, 1, {0: 94.0, 1: 94.9})['result'], 'rises toward the outfall')
        self.assertEqual(storm.invert_check(run, 0, 1, {0: 94.0, 1: 94.0})['result'], 'level')
        self.assertIsNone(storm.invert_check(run, 0, 1, {0: 94.0}))

    def test_a_pipe_smaller_than_one_flowing_into_it_is_flagged(self):
        runs = [{'diameter_in': 24}, {'diameter_in': 18}, {'diameter_in': 30}]
        flow = {0: (0, 1), 1: (1, 2), 2: (3, 1)}
        self.assertEqual(storm.diameter_check(1, runs, flow), 'smaller than a pipe flowing into it')
        self.assertIsNone(storm.diameter_check(0, runs, flow))


class StormNetworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = storm.build()
        cls.summary = cls.record['summary']
        cls.structures = cls.record['structures']
        cls.name = {s['id']: s.get('name', 'headwall %d' % s['id']) for s in cls.structures}
        cls.runs = {(cls.name[r['upstream']], cls.name[r['downstream']]): r for r in cls.record['runs']}

    def test_record_is_current(self):
        saved = json.loads((ROOT / storm.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(differences(saved, self.record, storm.REBUILD_TOLERANCE), [])

    def test_templates_come_from_this_drawing(self):
        config = json.loads((ROOT / storm.TEMPLATES_FILE).read_text(encoding='utf-8'))
        self.assertEqual(config['sha256'], hashlib.sha256((ROOT / config['source_pdf']).read_bytes()).hexdigest())
        self.assertEqual(config['page'], 12)
        self.assertTrue(set("0123456789.=POCETNIRGSA'") <= {t['char'] for t in config['bold']['templates']})
        self.assertEqual(config['pen']['reuses'], 'scripts/data/sheet17-character-templates.json')
        self.assertEqual({t['char'] for t in config['pen']['templates']}, {'ø'})

    def test_structures(self):
        self.assertEqual(self.summary['structures'], {'headwall': 3, 'inlet': 21, 'junction box': 1})
        names = sorted(s['name'] for s in self.structures if s['kind'] != 'headwall')
        self.assertEqual(names, sorted([str(n) for n in range(1, 21)]+['7A', 'Registro A']))

    def test_every_label_block_reaches_one_structure(self):
        self.assertEqual(self.summary['structures_with_label_block'], 22)
        self.assertEqual(self.record['unpaired_label_blocks'], [])
        for s in self.structures:
            if s['kind'] != 'headwall':
                self.assertTrue(0.4 < s['top']-s['invert'] < 3, s)
                self.assertLess(s['grade_gap_m'], 0.5, s)

    def test_network(self):
        self.assertEqual(self.summary['runs'], 22)
        self.assertAlmostEqual(self.summary['drawn_pipe_m'], 693.6, delta=2)
        self.assertEqual(self.summary['runs_not_draining_to_an_outfall'], 0)
        for run in self.record['runs']:
            self.assertGreaterEqual(run['cover'], storm.reader.RUN_COVER)

    def test_printed_lengths_and_sizes(self):
        self.assertGreaterEqual(self.summary['runs_with_length'], 18)
        self.assertGreaterEqual(self.summary['lengths_within_0_5_m'], 14)
        self.assertEqual(self.summary['runs_with_diameter'], 20)
        self.assertEqual(set(self.summary['pipe_m_by_diameter_in']), {'18', '24', '30', '36'})
        self.assertNotIn('smaller than a pipe flowing into it', self.summary['diameter_checks'])
        # the drawn run between pocetos 18 and 19 is 4 m shorter than its label
        self.assertAlmostEqual(self.runs[('18', '19')]['length_minus_measured_m'], 4.13, delta=0.1)
        self.assertEqual(self.runs[('7', '8')]['diameter_in'], 24)

    def test_slopes_from_the_inverts_match_the_profile_sheet(self):
        # sheet 13 prints S=0.00424 from poceto 2 to the headwall, S=0.02667 from 7 to 8 and S=0.00508 from 8 to 12
        for pair, slope in ((('2', '3'), 0.00424), (('3', '4'), 0.00424), (('4', '5'), 0.00424),
                            (('7', '8'), 0.02667), (('8', '10'), 0.00508), (('10', '12'), 0.00508)):
            self.assertAlmostEqual(self.runs[pair]['invert_check']['slope'], slope, delta=0.00002, msg=pair)

    def test_only_the_registro_inverts_rise(self):
        rising = [pair for pair, run in self.runs.items() if run.get('invert_check', {}).get('result') != 'falls toward the outfall'
                  and 'invert_check' in run]
        self.assertEqual(rising, [('12', 'Registro A')])

    def test_only_pocetos_1_to_6_reach_the_retention_basin(self):
        headwalls = [s for s in self.structures if s['kind'] == 'headwall']
        basin = [h for h in headwalls if h['receives'] == 'retention basin']
        self.assertEqual(len(basin), 1)
        self.assertEqual(sorted(self.name[k] for k in basin[0]['serves']), ['1', '2', '3', '4', '5', '6'])
        for h in headwalls:
            if h is not basin[0]:
                self.assertGreater(h['retention_basin_distance_m'], 300)

    def test_phase_2_lots_drain_away_from_the_basin(self):
        basin = str(next(s['id'] for s in self.structures if s.get('receives') == 'retention basin'))
        phases = self.record['phases']
        self.assertEqual(phases['1']['lots_by_outfall_of_nearest_inlet'], {basin: 27})
        self.assertNotIn(basin, phases['2']['lots_by_outfall_of_nearest_inlet'])
        self.assertEqual(sum(phases['2']['lots_by_outfall_of_nearest_inlet'].values()), 151)
        self.assertGreater(phases['2']['nearest_lot_to_retention_basin_m'], 180)


if __name__ == '__main__':
    unittest.main()
