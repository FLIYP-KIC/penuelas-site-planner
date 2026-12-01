"""Guard the private Phase 2 bid sheet: it reproduces the published estimate, prices change only through
sourced designations, quantity and price changes stay apart, and shared or bundled work is counted once."""
import copy
import csv
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import bid_sheet
import site_estimate


def designation(line, rate, unit, **extra):
    return {'line': line, 'rate': rate, 'unit': unit, 'source': 'Test quote, rows 1-3', 'source_date': '2026-11-20',
            'phase': 'Phase 2', 'inclusions': 'Test inclusions', **extra}


class BidSheetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = bid_sheet.build()
        cls.lines = {line['id']: line for line in cls.record['lines']}
        cls.estimate = json.loads((ROOT / bid_sheet.ESTIMATE).read_text(encoding='utf-8'))

    def priced(self, prices=(), revisions=()):
        doc = {'prices': list(prices), 'quantity_revisions': list(revisions)}
        record = bid_sheet.build(prices_doc=doc)
        return record, {line['id']: line for line in record['lines']}

    def test_saved_files_are_current(self):
        self.assertEqual(bid_sheet.stale(), [])

    def test_the_published_baseline_is_reproduced_exactly(self):
        totals = self.record['totals']
        self.assertEqual(totals['published_reproduced'], {'low': True, 'high': True})
        self.assertEqual((totals['low']['published'], totals['high']['published']), (2906702.66, 3078122.85))
        self.assertEqual((totals['low']['published_dollars'], totals['high']['published_dollars']), (2906703, 3078123))
        self.assertEqual(totals['workbook_site_budget'], 3095500)
        self.assertEqual({s: round(3095500 - totals[s]['published'], 2) for s in ('low', 'high')},
                         {'low': 188797.34, 'high': 17377.15})
        span = self.estimate['phase2_range']
        self.assertEqual((totals['low']['published'], totals['high']['published']), (span['low'], span['high']))

    def test_every_published_line_keeps_its_quantity_rate_and_amount(self):
        rows = {row['row']: row for row in self.estimate['rows'] if row['phase2_cost'] is not None}
        for number, row in rows.items():
            line = self.lines['W10-m3' if number == 10 else f'W{number:02d}']
            self.assertEqual(line['baseline']['amount'], row['phase2_cost'], number)
            self.assertEqual(line['quantity'], row['phase2_quantity'], number)
            self.assertEqual(line['amount'], row['phase2_cost'], number)
            self.assertAlmostEqual(line['quantity'] * line['selected_rate']['rate'], line['amount'], delta=0.005 * line['selected_rate']['rate'] + 0.01)
        self.assertEqual(self.lines['W10-home']['amount'], 151 * 4200)
        self.assertEqual([(a, b) for _, a, b in bid_sheet.SECTIONS], site_estimate.SECTIONS)

    def test_only_the_workbook_rates_anita_designated_are_applied(self):
        # November 30, 2026: Anita confirmed the 27-home site workbook as the current price source. Its rates are
        # designated only where the published estimate did not use them and the workbook has a usable rate.
        handoff = self.record['pricing_handoff']
        self.assertEqual((handoff['received'], handoff['prices_designated'], handoff['quantities_revised']),
                         ('2026-11-30', 4, 0))
        cells = json.loads((ROOT / bid_sheet.WORKBOOK).read_text(encoding='utf-8'))['cells']
        designated = {'W40': 40, 'WS-1': 24, 'WS-2': 29, 'WS-3': 28}
        for line in self.record['lines']:
            rate = line['selected_rate']
            if line['id'] in designated:
                row = designated[line['id']]
                self.assertEqual(rate['status'], 'designated')
                self.assertEqual(rate['rate'], cells[f'F{row}']['value'], line['id'])
                self.assertIn(f'CONSTRUCTION COST - SITE (1).xlsx, sheet "Descripcion  site", row {row}', rate['source'])
                self.assertEqual(rate['source_date'], 'unknown')
                self.assertIn('confirmed current by Anita on November 30, 2026', rate['note'])
            elif line['baseline']:
                self.assertEqual(rate['rate'], line['previous_rate']['rate'], line['id'])
                self.assertEqual(rate['status'], 'published estimate')
            else:
                self.assertIsNone(rate, line['id'])
                self.assertIsNone(line['amount'], line['id'])
        # Cut and fill is not designated: the range stays open until Anita answers.
        self.assertEqual((self.lines['W10-home']['amount'], self.lines['W10-m3']['amount']), (634200, 805620.19))
        totals = self.record['totals']
        self.assertEqual((totals['low']['bid_sheet'], totals['high']['bid_sheet']), (2957702.66, 3129122.85))
        self.assertEqual((totals['low']['bid_sheet_dollars'], totals['high']['bid_sheet_dollars']), (2957703, 3129123))
        for side in ('low', 'high'):
            self.assertEqual((totals[side]['price_changes'], totals[side]['quantity_changes']), (0, 51000))
        self.assertEqual(totals['budget_minus_bid_sheet'], {'low': 137797.34, 'high': -33622.85})

    def test_anitas_november_30_decisions_are_recorded(self):
        decisions = {d['words']: d for d in self.record['pricing_handoff']['decisions']}
        self.assertEqual(set(decisions), {'Keep the range as an esitmate', '27', 'We would be the contractor'})
        self.assertNotIn('open_questions', self.record['pricing_handoff'])
        # The cut-and-fill range stays as the estimate: neither end is designated.
        for line_id in ('W10-home', 'W10-m3'):
            self.assertEqual(self.lines[line_id]['selected_rate']['status'], 'published estimate')
        # 27 pads and fills in Phase 1, at the workbook's own rates; the workbook itself is not edited.
        cells = json.loads((ROOT / bid_sheet.WORKBOOK).read_text(encoding='utf-8'))['cells']
        self.assertEqual((cells['D11']['value'], cells['D12']['value']), (26, 26))
        self.assertEqual(decisions['27']['phase1_site_total_with_27_pads'],
                         round(cells['D54']['value'] + cells['F11']['value'] + cells['F12']['value'], 2))
        # Phase 2 already counts one pad and one additional fill per home, so it does not change.
        for line_id, amount in (('W11', 151 * 550), ('W12', 151 * 650)):
            self.assertEqual((self.lines[line_id]['quantity'], self.lines[line_id]['amount']), (151, amount))

    def test_every_rate_has_a_source_date_and_phase(self):
        for line in self.record['lines']:
            for rate in (line['previous_rate'], line['selected_rate']):
                if rate:
                    self.assertTrue(rate['source'] and rate['source_date'] and rate['phase'], line['id'])
            self.assertTrue(line['inclusions'] and line['quantity_source'], line['id'])

    def test_storm_drainage_from_sheet_12(self):
        storm = self.record['storm']
        self.assertEqual((storm['inlets'], storm['junction_boxes'], storm['headwalls']), (15, 1, 2))
        self.assertAlmostEqual(storm['pipe_m'], 482, delta=0.1)
        sizes = {k: v['drawn_m'] for k, v in storm['pipe_by_diameter_in'].items()}
        self.assertEqual(sizes, {'18': 24.32, '24': 124.5, '30': 68.17, '36': 253.0, 'unread': 11.96})
        self.assertEqual(len(storm['unread_diameter_runs']), 2)
        self.assertEqual([o['id'] for o in storm['outfalls']], [23, 24])
        self.assertEqual(sum(o['lots_nearest'] for o in storm['outfalls']), 151)
        self.assertTrue(all(o['retention_basin_distance_m'] > 300 for o in storm['outfalls']))
        unpriced = {u['line'] for u in self.record['unpriced_phase2']}
        for line_id, quantity in (('ST-1', 1), ('ST-2', 2), ('W41-18in', 24.32), ('W41-24in', 124.5),
                                  ('W41-30in', 68.17), ('W41-36in', 253.0), ('W41-unread', 11.96), ('W42', 481.95)):
            self.assertEqual(self.lines[line_id]['quantity'], quantity, line_id)
            self.assertIn(line_id, unpriced)
        inlets = self.lines['W40']
        self.assertEqual((inlets['quantity'], inlets['amount'], inlets['counts']), (15, 15 * 3400, 'both'))
        self.assertNotIn('W40', unpriced)
        self.assertFalse(inlets['previous_rate']['used_in_published_estimate'])
        self.assertTrue(any('detention' in q for q in self.record['engineer_questions']))
        self.assertIn('Centre outfall', (ROOT / bid_sheet.BID_PLAN).read_text(encoding='utf-8'))

    def test_net_cut_is_not_used_as_a_haul_quantity(self):
        earth = self.record['earthwork']
        self.assertEqual(earth['phase2_net_cut_m3'], 69518.6)
        for line_id in ('EW-3', 'EW-4', 'EW-5'):
            self.assertIsNone(self.lines[line_id]['quantity'], line_id)
            self.assertEqual(self.lines[line_id]['counts'], 'both')
        for line_id in ('EW-1', 'EW-2'):  # itemized cut and fill, an alternative to row 10
            self.assertEqual(self.lines[line_id]['counts'], 'alternate')
        self.assertEqual(self.lines['EW-1']['quantity'] - self.lines['EW-2']['quantity'], 69518.6)

    def test_the_shared_water_approach_is_listed_once_outside_both_phases(self):
        shared = [line for line in self.record['lines'] if line['scope'] == bid_sheet.SHARED_SCOPE]
        self.assertEqual([line['id'] for line in shared], ['W23', 'WS-1', 'WS-2', 'WS-3'])
        self.assertTrue(all(line['counts'] == 'shared' for line in shared))
        self.assertEqual(self.lines['WS-1']['quantity'], 112.73)
        self.assertEqual(sum(1 for line in self.record['lines'] if line['id'] == 'W23'), 1)
        self.assertEqual({u['line'] for u in self.record['unpriced_shared']}, {'W23'})  # the tap
        self.assertEqual([self.lines[i]['amount'] for i in ('WS-1', 'WS-2', 'WS-3')], [3945.55, 112.73, 2982.0])
        self.assertEqual(self.record['totals']['shared_outside_phase_totals'], 7040.28)
        for section in self.record['totals']['sections']:  # the shared amount is in neither phase total
            if section['section'] == bid_sheet.SHARED_SECTION:
                self.assertEqual((section['low']['bid_sheet'], section['high']['bid_sheet'], section['shared']),
                                 (0, 0, 7040.28))

    def test_designated_prices_split_price_and_quantity_changes(self):
        prices = [designation('W33', 35.0, 'ml', includes=['W35']),  # sewer pipe priced with its trench
                  designation('W41-36in', 150.0, 'ml'),
                  designation('EW-4', 12.0, 'm3')]
        revisions = [{'line': 'EW-4', 'quantity': 60000, 'unit': 'm3', 'source': 'Test haul takeoff',
                      'source_date': 'unknown'}]
        record, lines = self.priced(prices, revisions)
        self.assertEqual(lines['W35']['status'], 'included in W33')
        self.assertIsNone(lines['W35']['amount'])
        self.assertEqual(lines['W33']['amount'], round(1799.6 * 35, 2))
        for side in ('low', 'high'):
            totals = record['totals'][side]
            self.assertAlmostEqual(totals['price_changes'], 1799.6 * 35 - 53988 - 74594.11, places=2)
            self.assertAlmostEqual(totals['quantity_changes'], 253.0 * 150 + 60000 * 12, places=2)
            self.assertAlmostEqual(totals['bid_sheet'], totals['published'] + totals['price_changes'] + totals['quantity_changes'],
                                   places=2)
        self.assertEqual(lines['EW-4']['quantity_revision']['source'], 'Test haul takeoff')
        self.assertEqual(lines['W33']['previous_rate']['rate'], 30)  # the earlier rate stays beside the new one

    def test_cut_and_fill_is_counted_once(self):
        record, lines = self.priced([designation('W10-m3', 9.0, 'm3')])
        self.assertEqual(lines['W10-home']['status'], 'superseded by W10-m3')
        low, high = record['totals']['low'], record['totals']['high']
        self.assertEqual(low['bid_sheet'], high['bid_sheet'])
        self.assertAlmostEqual(low['price_changes'], 100830.4 * 9 - 634200, places=2)
        self.assertEqual(low['quantity_changes'], 0)
        record, lines = self.priced([designation('EW-1', 6.0, 'm3'), designation('EW-2', 9.0, 'm3')])
        self.assertTrue(lines['W10-m3']['status'].startswith('superseded'))
        self.assertAlmostEqual(record['totals']['high']['bid_sheet'] - record['totals']['high']['published'],
                               85174.5 * 6 + 15655.9 * 9 - 805620.19, places=2)
        with self.assertRaises(ValueError):
            self.priced([designation('W10-m3', 9.0, 'm3'), designation('W10-home', 4000.0, 'ea')])

    def test_unsourced_mismatched_or_house_prices_are_refused(self):
        missing = designation('W40', 3400.0, 'ea')
        missing['source'] = ''
        bad = [[missing], [designation('W40', 3400.0, 'm3')], [designation('W40', 3400.0, 'ea', source_date='Nov 2026')],
               [designation('W40', 0, 'ea')], [designation('W33', 35.0, 'ml', includes=['W34']), designation('W34', 1.0, 'ml')]]
        for prices in bad:
            with self.assertRaises(ValueError):
                self.priced(prices)
        with self.assertRaisesRegex(ValueError, 'per-home model'):
            self.priced([designation('HOUSE-1', 100000.0, 'ea')])

    def test_whole_dollars_round_half_up_like_the_viewer(self):
        self.assertEqual([bid_sheet.whole_dollars(v) for v in (0.5, 2.5, 2906702.66, 3078122.85, -17377.5, -17377.15)],
                         [1, 3, 2906703, 3078123, -17377, -17377])

    def test_the_sheets_match_the_record(self):
        sheet = list(csv.DictReader(io.StringIO((ROOT / bid_sheet.SHEET).read_text(encoding='utf-8-sig'))))
        self.assertEqual([row['Line'] for row in sheet], [line['id'] for line in self.record['lines']])
        for row in sheet:
            line = self.lines[row['Line']]
            self.assertEqual(row['Amount at selected rate'], '' if line['amount'] is None else f"{line['amount']:.2f}")
            self.assertEqual(row['Selected rate'] == 'unpriced', line['selected_rate'] is None)
            self.assertTrue(all(row[c] == '' for c in bid_sheet.SHEET_COLUMNS if c.startswith('Contractor')))
        form_text = (ROOT / bid_sheet.FORM).read_text(encoding='utf-8-sig')
        form = list(csv.DictReader(io.StringIO(form_text)))
        self.assertNotIn('W10-home', [row['Line'] for row in form])
        self.assertFalse({'Previous rate', 'Selected rate', 'Amount at selected rate'} & set(form[0]))
        for owner_rate in ('7.9899', '3400', '4200'):
            self.assertNotIn(owner_rate, form_text)

    def test_only_the_private_dashboard_can_read_the_bid_record(self):
        self.assertEqual(self.record['privacy'], 'private bid sheet')
        manifest = json.loads((ROOT / 'src/build-manifest.json').read_text(encoding='utf-8'))
        record = bid_sheet.RECORD
        self.assertIn(record, manifest['fragments'].values())
        self.assertIn(f'@@FILE:{record}@@', (ROOT / 'src/money.js').read_text(encoding='utf-8'))
        for name in ('src/build-manifest.json', 'src/index.html', 'src/money.js', 'scripts/build_public.py'):
            text = (ROOT / name).read_text(encoding='utf-8')
            for private in ('bid-prices', 'bid-form', 'bid-plan'):
                self.assertNotIn(private, text, name)
        self.assertNotIn(record, (ROOT / 'scripts/build_public.py').read_text(encoding='utf-8'))

    def test_check_notices_a_changed_amount(self):
        saved = json.loads((ROOT / bid_sheet.RECORD).read_text(encoding='utf-8'))
        changed = copy.deepcopy(saved)
        changed['totals']['high']['bid_sheet'] += 1
        self.assertTrue(bid_sheet.differences(saved, changed, bid_sheet.TOLERANCE))
        plan = (ROOT / bid_sheet.BID_PLAN).read_text(encoding='utf-8')
        self.assertEqual(bid_sheet.plan_differences(plan, plan.replace('x="20"', 'x="20.1"', 1)), [])
        self.assertTrue(bid_sheet.plan_differences(plan, plan.replace('x="20"', 'x="21"', 1)))


if __name__ == '__main__':
    unittest.main()
