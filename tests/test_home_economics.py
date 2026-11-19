"""Guard the per-home cost, sale and profit: it must reproduce the adopted workbook profit to the cent."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import home_economics
from data_tolerance import differences


class HomeEconomicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = home_economics.build()
        cls.phases = cls.record['phases']
        cls.finance = json.loads((ROOT / 'scripts/data/financing-workbooks.json').read_text(encoding='utf-8'))

    def test_record_is_current(self):
        saved = json.loads((ROOT / home_economics.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(differences(saved, self.record, home_economics.REBUILD_TOLERANCE), [])

    def test_costs_reproduce_the_adopted_workbook_profit(self):
        for key, phase in self.phases.items():
            adopted = next(s for s in self.finance['workbooks'][f'phase{key}']['scenarios'] if s['id'] == 'adopted')
            self.assertAlmostEqual(phase['phase_profit'], adopted['workbook_profit'], places=2)
            self.assertAlmostEqual(phase['phase_sales_after_commission'] - phase['phase_cost'], phase['phase_profit'], delta=0.02)
            self.assertAlmostEqual(sum(item['phase_total'] for item in phase['items']), phase['phase_cost'], delta=0.02)
            self.assertAlmostEqual(phase['phase_profit'] / phase['homes'], phase['profit_per_home'], delta=0.01)

    def test_whole_dollars_add_up(self):
        for phase in self.phases.values():
            self.assertEqual(sum(item['shown'] for item in phase['items']), phase['cost_shown'])
            self.assertEqual(phase['cost_shown'], round(phase['cost_per_home']))
            self.assertEqual(phase['profit_shown'], round(phase['sale_price']) - phase['commission']['shown'] - phase['cost_shown'])
            self.assertEqual(phase['profit_shown'], round(phase['profit_per_home']))
            for item in phase['items']:
                self.assertLessEqual(abs(item['shown'] - item['per_home']), 1, item['name'])

    def test_each_phase_uses_its_adopted_terms(self):
        phase1, phase2 = self.phases['1'], self.phases['2']
        self.assertEqual((phase1['homes'], phase1['lots'], phase1['sale_price']), (27, [181, 207], 250000))
        self.assertEqual(phase1['commission']['shown'], 3125)  # the workbook's 1.25% real estate commission
        self.assertEqual((phase2['homes'], phase2['lots'], phase2['sale_price']), (151, [1, 151], 275000))
        self.assertEqual(phase2['commission']['shown'], 0)  # the workbook adds its commissions back to profit
        construction = {key: next(i for i in p['items'] if i['name'] == 'Home construction') for key, p in self.phases.items()}
        self.assertEqual((construction['1']['shown'], construction['2']['shown']), (135000, 99338))
        interest = next(i for i in phase1['items'] if i['name'] == 'Interest')
        self.assertNotEqual(interest['phase_total'], interest['budget'])  # the model's interest, not the reserve

    def test_the_notes_say_what_the_profit_leaves_in_and_out(self):
        phase2 = ' '.join(self.phases['2']['notes'])
        self.assertIn('adds its 1.5% sales commissions ($4,125 per home) back to profit', phase2)
        self.assertIn('Marketing is budgeted at $100,000', phase2)
        phase1 = ' '.join(self.phases['1']['notes'])
        self.assertIn('approved $250,000', phase1)
        self.assertIn('retainage', phase1)
        for phase in self.phases.values():
            self.assertTrue(any('equal share' in note for note in phase['notes']))

    def test_tips_build_estimate_reruns_phase_1(self):
        phase1, tips = self.phases['1'], self.phases['1']['tips_build_estimate']
        self.assertEqual(tips['construction_per_home'], 100000)
        interest_saved = tips['base_interest_per_home'] - tips['interest_per_home']
        self.assertGreater(interest_saved, 0)  # smaller draws, less interest
        self.assertAlmostEqual(phase1['cost_per_home'] - tips['cost_per_home'], 35000 + interest_saved, delta=0.02)
        self.assertAlmostEqual(tips['profit_per_home'] - phase1['profit_per_home'], 35000 + interest_saved, delta=0.02)
        self.assertIn('still being sought', tips['source'])


if __name__ == '__main__':
    unittest.main()
