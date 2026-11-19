"""Guard the financing workbook record and the independent monthly loan rebuild."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import financing_workbooks as financing
from xlsx_reader import column_letters, column_number, is_typed, read_workbook

ORIGINALS = ROOT / 'source-docs/originals/More_Penuelas_Investment_model_and_permits'


class XlsxReaderTests(unittest.TestCase):
    def test_column_letters_round_trip(self):
        for number, letters in [(1, 'A'), (26, 'Z'), (27, 'AA'), (38, 'AL'), (59, 'BG')]:
            self.assertEqual(column_letters(number), letters)
            self.assertEqual(column_number(letters), number)

    def test_typed_values_are_told_apart_from_shared_formulas(self):
        cells = read_workbook(ROOT / financing.MODELS['phase2']['file'])['Loan & Cash Flow']
        self.assertEqual(cells['G9']['formula'], '($D$9-$F$9)*G3')
        self.assertFalse(is_typed(cells['G9']))
        self.assertEqual(cells['H9']['formula_attributes'].get('t'), 'shared')
        self.assertFalse(is_typed(cells['H9']))
        self.assertTrue(is_typed(cells['J9']))
        self.assertEqual(cells['J9']['value'], 235691)


class RollForwardTests(unittest.TestCase):
    def model(self):
        spec = {'interest_row': 9}
        model = {'columns': ['F', 'G', 'H', 'I'], 'months': ['a', 'b', 'c', 'd'], 'rate': 0.12,
                 'release_price': 100.0, 'withheld_share': 0.1, 'closings': [0, 0, 1, 2],
                 'lines': [{'row': 7, 'draws': [100.0, 50.0, 0.0, 0.0]},
                           {'row': 9, 'draws': [999.0, 999.0, 999.0, 999.0]}]}
        return model, spec

    def test_interest_accrues_on_last_month_positive_balance_only(self):
        model, spec = self.model()
        rebuilt = financing.roll_forward(model, spec)
        for actual, expected in zip(rebuilt['interest'], [0.0, 1.0, 1.51, 0.6251], strict=True):
            self.assertAlmostEqual(actual, expected)
        self.assertAlmostEqual(rebuilt['balance'][2], 100 + 51 + 1.51 - 90)
        self.assertLess(rebuilt['balance'][3], 0)
        self.assertAlmostEqual(rebuilt['withheld'], 30)

    def test_replacement_changes_only_the_named_row(self):
        model, spec = self.model()
        rebuilt = financing.roll_forward(model, spec, {7: [100.0, 0.0, 0.0, 0.0]})
        self.assertEqual(rebuilt['draws'][:2], [100.0, 1.0])


class WorkbookRecordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = financing.build()
        cls.books = cls.record['workbooks']

    def test_record_is_current(self):
        saved = json.loads((ROOT / financing.RECORD).read_text(encoding='utf-8'))
        self.assertEqual(saved, self.record)

    def test_workbooks_are_preserved_and_match_the_originals(self):
        originals = {'phase1': 'Proposed Structure - 27 Units (Dec 2026 land, Dec 2027 close out).xlsx',
                     'phase2': 'Cash Flow Projection - Phase 2 151 units (Dec 2026 start).xlsx'}
        for key, book in self.books.items():
            digest = hashlib.sha256((ROOT / book['file']).read_bytes()).hexdigest()
            self.assertEqual(digest, book['sha256'], key)
            self.assertEqual(hashlib.sha256((ORIGINALS / originals[key]).read_bytes()).hexdigest(), digest, key)

    def test_loan_peaks_and_their_months(self):
        self.assertEqual(self.books['phase1']['peak'], {'amount': 3698527.13, 'month': '2027-06', 'cell': 'L'})
        self.assertEqual(self.books['phase2']['peak'], {'amount': 6470677.85, 'month': '2027-09', 'cell': 'O'})

    def test_phase_2_overdraw_is_explained_line_by_line(self):
        book = self.books['phase2']
        lines = {line['label']: line for line in book['lines_drawn_off_budget']}
        self.assertEqual(set(lines), {'NEW SITE IMPROVEMENTS', 'BANK INSPECTIONS', 'CONSULTANT FEES'})
        self.assertEqual(lines['NEW SITE IMPROVEMENTS']['drawn_minus_loan'], 400618.5)
        self.assertEqual(lines['NEW SITE IMPROVEMENTS']['typed_draws'], ['J9', 'K9', 'L9'])
        self.assertEqual(lines['CONSULTANT FEES']['drawn_minus_loan'], 75000)
        self.assertEqual(lines['BANK INSPECTIONS']['drawn_minus_loan'], -17500)
        self.assertAlmostEqual(sum(l['drawn_minus_loan'] for l in lines.values()), book['advanced_minus_loan'], places=2)

    def test_existing_site_work_is_equity_in_both_phases_and_counted_once_combined(self):
        for book in self.books.values():
            self.assertEqual(book['site_in_place_equity'], 350695)
        combined = self.record['combined']
        self.assertEqual(combined['equity_as_listed'], self.books['phase1']['equity'] + self.books['phase2']['equity'])
        self.assertEqual(combined['equity'], combined['equity_as_listed'] - 350695)

    def test_reproduces_the_november_13_consultant_scenario(self):
        """The handoff's consultant-only figures also reset the bank commission to 1.5% of the peak."""
        spec = financing.MODELS['phase2']
        model = financing.read_model(spec)
        both = financing.scenario(model, spec, 'check', '', '', fee_at_peak=True,
                                  replace=financing.consultant_fees_at_budget(model))
        self.assertEqual(round(both['peak']['amount']), 6433183)
        self.assertEqual(round(both['workbook_profit']), 15505085)

    def test_site_draws_keep_the_typed_months_and_total_the_loan(self):
        spec = financing.MODELS['phase2']
        model = financing.read_model(spec)
        site = financing.find_line(model, 'NEW SITE IMPROVEMENTS')
        (row, draws), = financing.site_draws_at_budget(model)[0].items()
        self.assertEqual(row, 9)
        self.assertAlmostEqual(sum(draws), site['loan'], places=6)
        june = model['months'].index('2027-06')
        self.assertEqual(draws[:june + 1], site['draws'][:june + 1])
        self.assertEqual(draws[june - 2:june + 1], [235691] * 3)
        self.assertTrue(all(new < old for new, old in zip(draws[june + 1:], site['draws'][june + 1:])))

    def test_adopted_models(self):
        phase1 = {s['id']: s for s in self.books['phase1']['scenarios']}['adopted']
        phase2 = {s['id']: s for s in self.books['phase2']['scenarios']}
        self.assertEqual(phase1['peak'], self.books['phase1']['peak'])
        self.assertLess(self.books['phase1']['peak']['month'], self.books['phase1']['first_closing'])
        self.assertGreater(phase1['workbook_profit'], self.books['phase1']['workbook_profit'] + 27 * 15000 * 0.9875 * 0.9)
        self.assertEqual(phase2['adopted']['peak'], {'amount': 6341620.69, 'month': '2027-09', 'cell': 'O'})
        for s in phase2.values():
            self.assertLess(s['peak']['amount'], self.books['phase2']['peak']['amount'], s['id'])
            self.assertEqual(s['peak']['month'], '2027-09', s['id'])
        self.assertLess(phase2['adopted']['total_advanced'], self.books['phase2']['loan'])

    def test_decisions_are_recorded(self):
        for key in ('phase1', 'phase2'):
            self.assertTrue(self.books[key]['decisions'], key)
        self.assertTrue(self.record['combined']['decisions'])

    def test_combined_loans_do_not_net_one_phase_surplus_against_the_other(self):
        for name in ('loans_outstanding_peak_as_saved', 'loans_outstanding_peak_adopted'):
            peak = self.record['combined'][name]
            self.assertAlmostEqual(peak['amount'], peak['phase1'] + peak['phase2'], places=2)
            self.assertGreaterEqual(peak['phase1'], 0)
            self.assertGreaterEqual(peak['phase2'], 0)
        adopted = self.record['combined']['loans_outstanding_peak_adopted']
        self.assertEqual(adopted['month'], '2027-06')
        self.assertLess(adopted['amount'], 0.4 * 24714973)  # the viewer's phase-block "peak cash"

    def test_peak_fee_scenarios_charge_one_and_a_half_percent_of_their_own_peak(self):
        for key, book in self.books.items():
            s = {s['id']: s for s in book['scenarios']}['adopted-with-peak-fee']
            self.assertAlmostEqual(s['peak_fee'], 0.015 * s['peak']['amount'], delta=0.01, msg=key)

    def test_closings_and_monthly_balances_are_complete(self):
        for key, book in self.books.items():
            adopted = {s['id']: s for s in book['scenarios']}['adopted']
            self.assertEqual(sum(m['closings'] for m in book['monthly']), book['units'], key)
            self.assertEqual(max(m['balance'] for m in book['monthly']), book['peak']['amount'], key)
            self.assertEqual(max(m['adopted_balance'] for m in book['monthly']), adopted['peak']['amount'], key)
            self.assertLess(book['monthly'][-1]['balance'], 0, key)

    def test_a_changed_draw_fails_reproduction(self):
        spec = financing.MODELS['phase2']
        model = financing.read_model(spec)
        model['lines'][2]['draws'][5] += 1000
        with self.assertRaises(ValueError):
            financing.check_reproduction('phase2', spec, model, financing.roll_forward(model, spec))


if __name__ == '__main__':
    unittest.main()
