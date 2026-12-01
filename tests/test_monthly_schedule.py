"""Pin the private monthly schedule: adopted balances, permit milestones, timing checks, delays and the draft JV."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import monthly_schedule as schedule

FINANCING = json.loads((ROOT / 'scripts/data/financing-workbooks.json').read_text(encoding='utf-8'))
REGISTER = json.loads((ROOT / 'scripts/data/permit-register.json').read_text(encoding='utf-8'))


class MonthlyScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = schedule.build()
        cls.phases = cls.record['phases']
        cls.milestones = {m['id']: m for m in cls.record['milestones']}
        cls.checks = {c['id']: c for c in cls.record['checks']}

    def test_record_is_current(self):
        text = json.dumps(self.record, indent=1, ensure_ascii=False) + '\n'
        self.assertEqual((ROOT / schedule.RECORD).read_text(encoding='utf-8'), text,
                         'Run python scripts/monthly_schedule.py and review the change')

    def test_record_is_marked_private(self):
        self.assertIs(self.record['private'], True)
        self.assertIn('Keep out of the public build', self.record['note'])

    def test_each_phase_reproduces_the_adopted_balances_to_the_cent(self):
        for key, phase in self.phases.items():
            recorded = FINANCING['workbooks'][key]['monthly']
            self.assertEqual([r['month'] for r in phase['months']], [r['month'] for r in recorded], key)
            self.assertEqual([r['balance'] for r in phase['months']], [r['adopted_balance'] for r in recorded], key)
            self.assertEqual([r['closings'] for r in phase['months']], [r['closings'] for r in recorded], key)

    def test_the_adopted_figures_are_unchanged(self):
        self.assertEqual(self.phases['phase1']['events']['peak'], {'amount': 3698527.13, 'month': '2027-06'})
        self.assertEqual(self.phases['phase2']['events']['peak'], {'amount': 6341620.69, 'month': '2027-09'})
        for key in ('phase1', 'phase2'):
            adopted = next(s for s in FINANCING['workbooks'][key]['scenarios'] if s['id'] == 'adopted')
            self.assertEqual(self.phases[key]['events']['peak']['amount'], adopted['peak']['amount'])
        self.assertEqual(FINANCING['combined']['loans_outstanding_peak_adopted']['amount'], 9643087.0)

    def test_draws_by_cost_group_add_up_to_each_month(self):
        groups = [g['id'] for g in self.record['groups']]
        for key, phase in self.phases.items():
            for row in phase['months']:
                self.assertEqual(list(row['draws']), groups)
                self.assertAlmostEqual(sum(row['draws'].values()) + row['interest'], row['drawn'], delta=0.03,
                                       msg=f"{key} {row['month']}")
                self.assertAlmostEqual(row['receipts'], row['closings'] * phase['release_price'], delta=0.01)
            self.assertEqual(sum(r['closings'] for r in phase['months']), phase['homes'])
        # Phase 1's only land draw is the loan's share at the land closing.
        self.assertEqual(self.phases['phase1']['months'][0]['draws']['land'], 480000.0)
        self.assertEqual(self.phases['phase2']['months'][3]['draws']['fee'], 110250.0)

    def test_one_milestone_per_register_item(self):
        self.assertEqual(list(self.milestones), [item['id'] for item in REGISTER['items']])

    def test_milestone_status_and_dates_are_never_invented(self):
        for item in REGISTER['items']:
            m = self.milestones[item['id']]
            self.assertIn(m['status'], {'historical', 'owner-reported', 'verified'})
            if m['status'] == 'verified':
                self.assertTrue(m['status_date'])
            if m['status'] == 'owner-reported':
                self.assertIn(m['status_date'], {a['date'] for a in item['owner']})
            # An actual date only ever comes from a dated verification, and none exists yet.
            self.assertEqual(m['actual'], item['verified']['date'] if item['verified'] else None)
            self.assertIsNone(m['actual'])
            self.assertEqual(m['follow_up_by'], item['follow_up_by'])
            self.assertEqual(m['follow_up_by'], 'Land owner / developer')
            self.assertEqual(m['follow_ups'], item['open'])
            self.assertEqual(m['source']['id'], item['historical'][0]['source'])
            self.assertTrue((ROOT / m['source']['file']).exists(), m['source']['file'])
            self.assertTrue(m['prerequisite'])

    def test_milestones_take_their_months_from_the_register_and_the_workbooks(self):
        expected = {'development-permit': ('both', '2027-01'), 'phase-1-pui': ('phase1', '2027-06'),
                    'phase-2-commencement': ('phase2', '2027-01'), 'phase-2-trees': ('phase2', '2027-01'),
                    'traffic-study': ('phase2', '2027-01'), 'endorsements': ('both', None),
                    'kahlua-model': ('both', None), 'lot-registration': ('both', '2027-07'), 'lot-count': ('both', None)}
        self.assertEqual({k: (m['phase'], m['planned_month']) for k, m in self.milestones.items()}, expected)

    def test_a_planned_start_still_shows_its_follow_ups(self):
        planned = [m for m in self.record['milestones'] if m['planned_month']]
        self.assertEqual(len(planned), 6)
        for m in planned:
            self.assertTrue(m['follow_up_needed'], m['id'])
            self.assertTrue(m['follow_ups'], m['id'])

    def test_phase_1_pui_expires_before_phase_1_work_ends(self):
        check = self.checks['phase1-pui-expiry']
        self.assertEqual(check['result'], 'conflict')
        self.assertEqual(check['expires'], '2027-06-22')
        self.assertEqual(check['source'], 'permit-summary')
        self.assertEqual(check['last_construction_draw'], '2027-10')
        self.assertEqual(check['after_expiry'], {'construction': 795125.0, 'site': 69045.0, 'closings': 27,
                                                 'months': ['2027-07', '2027-08', '2027-09', '2027-10']})
        self.assertEqual(check['jv_last_construction'], {'workbook': '2027-09', 'proposal': '2027-10'})
        self.assertTrue(check['follow_ups'])

    def test_phase_2_starts_with_five_items_open(self):
        check = self.checks['phase2-start-open-items']
        self.assertEqual(check['result'], 'open')
        self.assertEqual(check['start'], '2027-01')
        self.assertEqual([(i['item'], i['still_open']) for i in check['items']], [
            ('151-lot permit payment', True), ("CFSE workers' compensation policy", True), ('Phase 2 PUI', True),
            ('Tree inventory and mitigation', True), ('Traffic study or written waiver', True)])
        self.assertEqual(check['draws_in_start_month'], {'site': 83578.5, 'homes': 405000.0, 'all': 559534.65})

    def test_a_closed_item_drops_out_of_the_phase_2_check(self):
        register = json.loads(json.dumps(REGISTER))
        trees = next(item for item in register['items'] if item['id'] == 'phase-2-trees')
        trees['open'] = []
        check = schedule.phase2_start_check(register, self.phases['phase2'])
        self.assertEqual([i['item'] for i in check['items'] if not i['still_open']], ['Tree inventory and mitigation'])
        self.assertEqual(check['result'], 'open')

    def test_a_register_date_out_of_step_with_the_workbooks_is_refused(self):
        register = json.loads(json.dumps(REGISTER))
        next(item for item in register['items'] if item['id'] == 'lot-registration')['schedule']['first_closings'] = '2027-08'
        with self.assertRaisesRegex(ValueError, 'first_closings'):
            schedule.milestones(register, self.phases)

    def test_a_name_in_the_register_reaches_the_milestones_and_checks(self):
        register = json.loads(json.dumps(REGISTER))
        items = {item['id']: item for item in register['items']}
        for item in register['items']:
            item['follow_up_by'] = ''
        items['phase-2-commencement']['follow_up_by'] = '  Project manager '
        items['phase-1-pui']['follow_up_by'] = 'Permit consultant'
        found = {m['id']: m['follow_up_by'] for m in schedule.milestones(register, self.phases)}
        self.assertEqual(found['phase-2-commencement'], 'Project manager')
        self.assertEqual(found['traffic-study'], '')
        check = schedule.phase2_start_check(register, self.phases['phase2'])
        self.assertEqual([i['follow_up_by'] for i in check['items']], ['Project manager'] * 3 + ['', ''])
        jv = self.record['jv']
        self.assertEqual(schedule.pui_check(register, self.phases['phase1'], jv)['follow_up_by'], 'Permit consultant')
        items['traffic-study']['follow_up_by'] = None
        with self.assertRaisesRegex(ValueError, 'follow_up_by'):
            schedule.milestones(register, self.phases)

    def test_milestones_follow_their_workbook_dates(self):
        self.assertEqual(self.milestones['lot-registration']['tied_to'],
                         [{'phase': 'phase1', 'event': 'first_closing'}, {'phase': 'phase2', 'event': 'first_closing'}])
        self.assertEqual(self.milestones['phase-1-pui']['tied_to'], [])
        planned = schedule.planned_months(self.record['milestones'], {k: p['events'] for k, p in self.phases.items()})
        self.assertEqual(planned, {k: m['planned_month'] for k, m in self.milestones.items() if m['tied_to']})

    def test_a_zero_month_start_delay_is_the_adopted_baseline(self):
        for key, phase in self.phases.items():
            _, _, _, rolled = schedule.start_delayed(phase, 0)
            self.assertEqual([schedule.money(r['balance']) for r in rolled], [r['balance'] for r in phase['months']], key)

    def test_delaying_phase_2s_start(self):
        three = self.phases['phase2']['start_delays'][2]
        self.assertEqual((three['delay'], three['work_starts']), (3, '2027-04'))
        self.assertEqual(three['peak'], {'amount': 6379949.32, 'month': '2027-12'})
        # Phase 2's borrowing no longer stacks on Phase 1's, so the two loans together peak lower.
        self.assertEqual(three['both_loans'], {'amount': 7609028.52, 'month': '2027-09'})
        self.assertEqual(round(three['interest'] - self.phases['phase2']['events']['interest'], 2), 40555.21)
        self.assertEqual((three['first_closing'], three['loan_repaid']), ('2027-10', '2028-08'))
        self.assertEqual(three['milestones_moved'], {'phase-2-commencement': '2027-04', 'phase-2-trees': '2027-04',
                                                     'traffic-study': '2027-04'})
        self.assertEqual(len(self.phases['phase2']['start_delays']), 6)

    def test_delaying_phase_1s_start(self):
        three = self.phases['phase1']['start_delays'][2]
        self.assertEqual(three['both_loans'], {'amount': 10056720.65, 'month': '2027-09'})
        self.assertEqual(three['last_construction_draw'], '2028-01')
        # Phase 2 still closes in July 2027 and still starts in January 2027, so no milestone moves.
        self.assertEqual(three['milestones_moved'], {})
        self.assertEqual([d['peak']['amount'] > 3698527.13 for d in self.phases['phase1']['start_delays']], [True] * 6)

    def test_a_joint_venture_start_delay_moves_its_peak_later_without_raising_it(self):
        for key, case in self.record['jv']['cases'].items():
            for found in self.record['jv']['start_delays'][key]:
                self.assertEqual(found['peak']['amount'], case['events']['peak']['amount'])
                self.assertEqual(found['peak']['month'], schedule.add_months(case['events']['peak']['month'], found['delay']))

    def test_a_zero_month_delay_is_the_adopted_baseline(self):
        for key, phase in self.phases.items():
            months, _, _, rolled = schedule.delayed(phase, phase['batches'][0]['month'], 0)
            self.assertEqual([schedule.money(r['balance']) for r in rolled], [r['balance'] for r in phase['months']], key)

    def test_a_delay_moves_money_later_without_losing_any(self):
        for key, phase in self.phases.items():
            for batch in phase['batches'][:2] + phase['batches'][-1:]:
                months, construction, closings, rolled = schedule.delayed(phase, batch['month'], 3)
                self.assertAlmostEqual(sum(construction), sum(phase['calc']['construction']), delta=0.01)
                self.assertEqual(sum(closings), phase['homes'])
                self.assertEqual(closings[months.index(schedule.add_months(batch['month'], 3))] >= batch['homes'], True)
                extra_interest = sum(r['interest'] for r in rolled) - phase['events']['interest']
                self.assertAlmostEqual(-rolled[-1]['balance'], phase['events']['end_position'] - extra_interest, delta=0.02)

    def test_delaying_phase_1s_first_batch(self):
        delays = {(d['batch'], d['delay']): d for d in self.phases['phase1']['delays']}
        one = delays[('2027-07', 1)]
        self.assertEqual(one['peak'], {'amount': 4087540.68, 'month': '2027-07'})
        self.assertEqual(one['interest'], 167833.27)
        self.assertEqual(one['first_closing'], '2027-08')
        self.assertEqual(one['last_construction_draw'], '2027-11')
        # Phase 2 is still borrowing that month, so the two loans together peak above the adopted $9,643,087.
        self.assertEqual(one['both_loans'], {'amount': 10163521.06, 'month': '2027-07'})
        phase2 = {(d['batch'], d['delay']): d for d in self.phases['phase2']['delays']}
        self.assertEqual(phase2[('2027-07', 1)]['both_loans'], {'amount': 10382497.27, 'month': '2027-07'})
        self.assertEqual(max(d['both_loans']['amount'] for d in phase2.values()), 10382497.27)
        three = delays[('2027-07', 3)]
        self.assertEqual(three['last_construction_draw'], '2028-01')
        self.assertEqual(three['months'], 14)
        self.assertEqual(len(self.phases['phase1']['delays']), 6 * 6)
        self.assertEqual(len(self.phases['phase2']['delays']), 24 * 6)

    def test_joint_venture_peaks(self):
        jv = self.record['jv']
        self.assertEqual(jv['batches'], [{'month': '2027-03', 'homes': 9}, {'month': '2027-05', 'homes': 9},
                                         {'month': '2027-07', 'homes': 9}])
        workbook, proposal = jv['cases']['workbook'], jv['cases']['proposal']
        self.assertEqual((workbook['build_months'], workbook['events']['peak']), (3, {'amount': 2520000.0, 'month': '2027-05'}))
        self.assertEqual((proposal['build_months'], proposal['events']['peak']), (4, {'amount': 2685000.0, 'month': '2027-06'}))
        self.assertEqual(jv['peak_difference'], 165000.0)
        self.assertEqual((workbook['events']['last_closing'], proposal['events']['last_closing']), ('2027-10', '2027-11'))
        self.assertEqual(workbook['events']['profit'], proposal['events']['profit'])
        self.assertEqual(proposal['events']['profit'], 1284000.0)

    def test_joint_venture_stays_apart_from_the_bank_model(self):
        self.assertNotIn('jv', self.phases)
        self.assertIn('Kept as a separate scenario beside the bank loan model, which stays adopted', self.record['jv']['status'])
        self.assertEqual(self.record['jv']['homes'], 27)

    def test_the_owner_chose_the_three_month_build(self):
        jv = self.record['jv']
        self.assertEqual({k: jv['chosen'][k] for k in ('case', 'build_months', 'date')},
                         {'case': 'workbook', 'build_months': 3, 'date': '2026-11-30'})
        self.assertEqual(jv['cases']['workbook']['label'], '3-month build, chosen Nov 30, 2026')
        self.assertEqual(jv['cases']['proposal']['label'], '4-month build, as the proposal states')
        self.assertEqual(jv['cases'][jv['chosen']['case']]['events']['peak'], {'amount': 2520000.0, 'month': '2027-05'})
        # The workbook is already saved at the chosen build time.
        self.assertEqual(schedule.jv_inputs()[0]['build_months'], jv['chosen']['build_months'])

    def test_joint_venture_workbook_reproduces_its_saved_cash_flow(self):
        jv, saved = schedule.jv_inputs()
        rows = schedule.jv_roll(jv, jv['build_months'])
        self.assertEqual([round(r['position'], 2) for r in rows], [round(v, 2) for v in saved['position']])
        self.assertEqual(saved['peak_month'], '2027-05')

    def test_the_proposal_states_a_four_month_build(self):
        import re
        import zipfile
        with zipfile.ZipFile(ROOT / schedule.JV_PROPOSAL) as z:
            text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', z.read('word/document.xml').decode('utf-8')))
        self.assertIn('takes four months to build', text)
        self.assertIn('three batches of 9 that start in March, May and July 2027', text)
        self.assertIn('$2,685,000 in June 2027', text)


if __name__ == '__main__':
    unittest.main()
