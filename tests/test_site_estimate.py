"""Guard the Phase 2 site estimate: Phase 1 reproduces, each line keeps its basis, measurements are calibrated."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import read_water_sheet
import site_estimate
from data_tolerance import differences


class SiteEstimateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = site_estimate.build()
        cls.rows = {row['row']: row for row in cls.record['rows']}

    def test_record_is_current(self):
        saved = json.loads((ROOT / site_estimate.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(site_estimate.differences(saved, self.record), [])

    def test_check_tolerates_roundoff_but_not_changes(self):
        saved = json.loads((ROOT / site_estimate.RECORD).read_text(encoding='utf-8'))
        nudged = json.loads(json.dumps(saved))
        nudged['measured']['2']['street_m'] += 0.1
        self.assertEqual(site_estimate.differences(saved, nudged), [])
        for change in (lambda r: r['rows'][0].update(basis='lot frontage'),
                       lambda r: r['rows'][5].update(phase2_quantity=r['rows'][5]['phase2_quantity'] + 1),
                       lambda r: r.update(phase2_total=r['phase2_total'] + 1000.0)):
            changed = json.loads(json.dumps(saved))
            change(changed)
            self.assertTrue(site_estimate.differences(saved, changed))

    def test_phase_1_lines_reproduce_the_workbook_total(self):
        self.assertAlmostEqual(self.record['phase1_total'], self.record['phase1_total_in_workbook'], places=2)
        self.assertEqual(self.record['phase1_total'], 555863)

    def test_every_priced_line_has_a_basis(self):
        source = json.loads((ROOT / site_estimate.SOURCE).read_text(encoding='utf-8'))['cells']
        priced = {int(ref[1:]) for ref in source if ref.startswith('F') and ref[1:].isdigit()
                  and isinstance(source[ref]['value'], (int, float)) and 'SUM' not in (source[ref]['formula'] or '')}
        self.assertEqual(priced - {6}, set(self.rows))  # F6 is a sub-total

    def test_per_home_lines_are_one_per_home(self):
        for row in (2, 9, 11, 12, 16, 46, 48, 49, 50):
            self.assertEqual(self.rows[row]['phase2_quantity'], 151, self.rows[row]['item'])
        self.assertEqual(self.rows[51]['phase2_quantity'], 17)  # 3 transformers per 27 homes, rounded up

    def test_measured_lines_follow_the_measured_ratios(self):
        measured = self.record['measured']
        frontage = measured['2']['frontage_m'] / measured['1']['frontage_m']
        street = measured['2']['street_m'] / measured['1']['street_m']
        for row in (17, 18):
            self.assertAlmostEqual(self.rows[row]['phase2_quantity'], 1872 * frontage, delta=0.01)
        for row, phase1_count in ((20, 3), (52, 5)):
            self.assertEqual(self.rows[row]['phase2_quantity'], math.ceil(phase1_count * street))

    def test_water_lines_follow_the_sheet_18_takeoff(self):
        water = self.record['water_network']
        self.assertEqual((water['sheet'], water['page']), ('PS102', 18))
        self.assertEqual((water['main_m'], water['hydrants']), (1781.9, 11))
        for row in (24, 29):
            self.assertEqual(self.rows[row]['basis'], 'water main')
            self.assertEqual(self.rows[row]['phase2_quantity'], water['main_m'])
        self.assertEqual(self.rows[25]['basis'], 'water hydrants')
        self.assertEqual(self.rows[25]['phase2_quantity'], water['hydrants'])
        ratio = water['main_m'] / self.rows[24]['phase1_quantity']
        for row in (26, 27, 28):
            line = self.rows[row]
            self.assertEqual(line['basis'], 'water main ratio')
            quantity = line['phase1_quantity'] * ratio
            if line['unit'] in site_estimate.COUNTED_UNITS:
                quantity = math.ceil(quantity)
            self.assertAlmostEqual(line['phase2_quantity'], quantity, delta=0.01)
        self.assertEqual(self.rows[26]['unit'], 'ml')  # retain the workbook's unconfirmed fittings unit
        self.assertIn('Shared potable water approach (112.7 m from sheet 18, phase allocation open)', self.record['unpriced'])

    def test_water_takeoff_rebuilds_from_the_reviewed_drawing(self):
        saved = json.loads((ROOT / read_water_sheet.RECORD).read_text(encoding='utf-8'))
        takeoff = read_water_sheet.build()
        self.assertEqual(differences(saved, takeoff, read_water_sheet.TOLERANCE), [])
        self.assertEqual(takeoff['fit']['matches'], 100)
        self.assertAlmostEqual(takeoff['fit']['sheet18_match_bounds_pt'][1][0], 1541.04, places=2)
        self.assertEqual(takeoff['drawn_hydrant_count'], 15)
        self.assertEqual(takeoff['printed_materials']['hydrants'], 13)

    def test_sewer_lines_follow_the_sheet_17_network(self):
        sewer = self.record['sewer_network']
        pipe = sewer['2']['pipe_m']
        self.assertTrue(all(self.rows[row]['basis'] == 'sewer network' for row in range(32, 38)))
        self.assertEqual(self.rows[32]['phase2_quantity'], sewer['2']['manholes'])
        for row in (33, 34):
            self.assertEqual(self.rows[row]['phase2_quantity'], pipe)
        # excavation, misc parts and air vents keep the workbook's amount per metre of its 262 m of pipe
        self.assertAlmostEqual(self.rows[35]['phase2_quantity'], 181 * pipe / 262, delta=0.01)
        self.assertEqual(self.rows[36]['phase2_quantity'], math.ceil(24 * pipe / 262))
        self.assertEqual(self.rows[37]['phase2_quantity'], math.ceil(pipe / 262))

    def test_each_sewer_run_is_counted_once(self):
        sewer = self.record['sewer_network']
        network = json.loads((ROOT / site_estimate.SEWER).read_text(encoding='utf-8'))
        drawn = sum(run['measured_m'] for run in network['runs'])
        self.assertAlmostEqual(sewer['1']['pipe_m'] + sewer['2']['pipe_m'] + sewer['east_trunk_m'], drawn, delta=0.3)
        self.assertEqual(sewer['1']['runs'] + sewer['2']['runs'], 41)  # the other 7 runs are the east trunk
        self.assertEqual((sewer['2']['runs'], sewer['2']['manholes'], sewer['2']['unlabelled_m']), (34, 33, 12.7))

    def test_cut_and_fill_uses_step_2_volumes_at_the_phase_1_rate(self):
        earth = json.loads((ROOT / site_estimate.EARTHWORK).read_text(encoding='utf-8'))['totals_m3']
        moved = {ph: earth[f'phase_{ph}']['cut'] + earth[f'phase_{ph}']['fill'] for ph in (1, 2)}
        row = self.rows[10]
        self.assertEqual((row['unit'], row['phase1_quantity'], row['phase1_cost']), ('ea', 27, 113400))
        self.assertEqual(row['phase2_unit'], 'm3')
        self.assertAlmostEqual(row['phase2_quantity'], moved[2], places=1)
        self.assertAlmostEqual(row['phase2_cost'], moved[2] * 113400 / moved[1], delta=0.01)
        self.assertEqual(self.record['earthwork']['phase2_surplus_cut_m3'],
                         round(earth['phase_2']['cut'] - earth['phase_2']['fill'], 1))
        self.assertTrue(any(item.startswith("Hauling Phase 2's surplus cut") for item in self.record['unpriced']))

    def test_cut_and_fill_is_a_range_between_its_two_prices(self):
        # Phase 1's lots are mostly fill and Phase 2's mostly cut, and no source prices the two apart,
        # so the line carries both the per-home price and the volume price.
        row = self.rows[10]
        per_home = 151 * 4200
        self.assertEqual(row['phase2_cost_range'], {'per_home': per_home, 'by_volume': row['phase2_cost']})
        span = self.record['phase2_range']
        self.assertEqual(span['high'], self.record['phase2_total'])
        self.assertAlmostEqual(span['low'], self.record['phase2_total'] - (row['phase2_cost'] - per_home), places=2)
        self.assertAlmostEqual(span['low_per_home'], span['low'] / 151, places=2)
        self.assertEqual(span['high_per_home'], self.record['phase2_per_home'])
        self.assertIn('Not a contractor quote', span['note'])
        comparison = self.record['comparison']
        self.assertAlmostEqual(comparison['low_minus_budget'], span['low'] - comparison['workbook_site_budget'], places=2)

    def test_measurements_are_calibrated_against_phase_1(self):
        checks, ratios = self.record['checks'], self.record['ratios']
        # Phase 1's measured frontage is within 5% of the workbook's sidewalk and curb length.
        self.assertLess(abs(checks['phase1_frontage_ft'] / checks['phase1_workbook_sidewalk_ft'] - 1), 0.05)
        # The traced sewer routes scale like the streets.
        self.assertLess(abs(checks['sewer_trace_ratio'] / ratios['street length'] - 1), 0.05)
        # Sheet 17 draws more sewer past Phase 1's lots than the workbook prices: 356 m and 8 manholes
        # against 262 m and 4. Phase 1's streets also serve east-section lots outside the deal.
        self.assertEqual((checks['phase1_workbook_sewer_m'], checks['phase1_workbook_manholes']), (262, 4))
        self.assertGreater(checks['phase1_drawn_sewer_m'], checks['phase1_workbook_sewer_m'])
        self.assertGreater(checks['phase1_drawn_manholes'], checks['phase1_workbook_manholes'])
        measured = self.record['measured']
        self.assertEqual((measured['1']['lots'], measured['2']['lots']), (27, 151))

    def test_unestimated_and_unpriced_lines_stay_out_of_the_total(self):
        for row in self.record['rows']:
            if row['basis'] in ('not estimated', 'unpriced'):
                self.assertIsNone(row['phase2_cost'], row['item'])
            if row['basis'] == 'not estimated':
                self.assertTrue(row['reason'], row['item'])
        self.assertEqual(set(self.record['not_estimated']), {'Retention Pond', 'Pocetos de 4.5 (H)'})
        costs = sum(row['phase2_cost'] for row in self.record['rows'] if row['phase2_cost'] is not None)
        self.assertAlmostEqual(costs, self.record['phase2_total'], places=2)
        self.assertAlmostEqual(sum(self.record['phase2_by_confidence'].values()), self.record['phase2_total'], places=2)

    def test_comparison_with_the_workbook_budget(self):
        comparison = self.record['comparison']
        self.assertEqual(comparison['workbook_site_budget'], 151 * 20500)
        self.assertAlmostEqual(comparison['estimate_minus_budget'],
                               self.record['phase2_total'] - comparison['workbook_site_budget'], places=2)


if __name__ == '__main__':
    unittest.main()
