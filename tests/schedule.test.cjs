const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/loans.js'), 'utf8'), context);
const { scheduleDelay, scheduleBothLoans, jvRoll, jvEvents, jvDelay, scheduleSeries, scheduleMoves, scheduleFlags, scheduleHtml,
  scheduleResultHtml, addMonths, signedDollars, axisDollars, loanSummary } = context;
const read = (file) => JSON.parse(fs.readFileSync(path.resolve(__dirname, '..', file), 'utf8'));
const record = read('scripts/data/monthly-schedule.json');
const financing = read('scripts/data/financing-workbooks.json');
const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 0.006, `${msg}: ${a} against ${b}`);
const plain = (value) => JSON.parse(JSON.stringify(value));

test('month and money helpers', () => {
  assert.equal(addMonths('2027-11', 3), '2028-02');
  assert.equal(addMonths('2026-12', 1), '2027-01');
  assert.equal(signedDollars(-92737.48), '−$92,737');
  assert.equal(signedDollars(3698527.13), '$3,698,527');
  assert.deepEqual([0, 500000, 2000000, 2500000].map(axisDollars), ['$0', '$500K', '$2M', '$2.5M']);
});

test('with no delay, each phase reproduces its adopted month-end balances to the cent', () => {
  for (const key of ['phase1', 'phase2']) {
    const phase = record.phases[key];
    const run = scheduleDelay(phase, phase.batches[0].month, 0);
    const recorded = financing.workbooks[key].monthly;
    assert.deepEqual(plain(run.months), recorded.map((r) => r.month));
    run.rolled.forEach((r, m) => near(r.balance, recorded[m].adopted_balance, `${key} ${recorded[m].month}`));
    assert.deepEqual(plain(run.events.peak), { amount: run.rolled.reduce((a, r) => Math.max(a, r.balance), 0), month: phase.events.peak.month });
    near(run.events.peak.amount, phase.events.peak.amount, `${key} peak`);
    const both = scheduleBothLoans(record, key, run.months, run.rolled.map((r) => r.balance));
    const adopted = financing.combined.loans_outstanding_peak_adopted;
    assert.equal(both.month, adopted.month);
    near(both.amount, adopted.amount, `${key} both loans`);
  }
});

test('every delay the viewer offers matches the script', () => {
  let count = 0;
  for (const key of ['phase1', 'phase2']) {
    const phase = record.phases[key];
    for (const pinned of phase.delays) {
      const run = scheduleDelay(phase, pinned.batch, pinned.delay);
      const e = run.events, label = `${key} ${pinned.batch} +${pinned.delay}`;
      assert.equal(run.months.length, pinned.months, label);
      for (const name of ['last_construction_draw', 'first_closing', 'last_closing', 'loan_repaid']) assert.equal(e[name], pinned[name], `${label} ${name}`);
      assert.equal(e.peak.month, pinned.peak.month, label);
      near(e.peak.amount, pinned.peak.amount, `${label} peak`);
      near(e.interest, pinned.interest, `${label} interest`);
      near(e.end_position, pinned.end_position, `${label} end`);
      const both = scheduleBothLoans(record, key, run.months, run.rolled.map((r) => r.balance));
      assert.equal(both.month, pinned.both_loans.month, `${label} both loans`);
      near(both.amount, pinned.both_loans.amount, `${label} both loans`);
      count++;
    }
  }
  assert.equal(count, (6 + 24) * 6);
});

test('the draft JV peaks where the workbook and the proposal say', () => {
  const calc = record.jv.calc;
  const three = jvEvents(jvRoll(calc, 3)), four = jvEvents(jvRoll(calc, 4));
  assert.deepEqual(plain(three.peak), { amount: 2520000, month: '2027-05' });
  assert.deepEqual(plain(four.peak), { amount: 2685000, month: '2027-06' });
  assert.equal(four.peak.amount - three.peak.amount, 165000);
  assert.equal(record.jv.peak_difference, 165000);
  for (const [key, pinned] of Object.entries(record.jv.delays)) {
    const build = record.jv.cases[key].build_months;
    for (const p of pinned) {
      const e = jvDelay(record.jv, build, p.batch, p.delay).events, label = `${key} ${p.batch} +${p.delay}`;
      for (const name of ['last_construction_draw', 'first_closing', 'last_closing']) assert.equal(e[name], p[name], `${label} ${name}`);
      assert.equal(e.peak.month, p.peak.month, label);
      near(e.peak.amount, p.peak.amount, `${label} peak`);
      near(e.profit, p.profit, `${label} profit`);
    }
  }
});

test('delaying Phase 1\'s July batch by a month says what moved', () => {
  const state = { view: 'phase1', batch: '2027-07', delay: 1, build: 4 };
  const lines = scheduleMoves(record, state, scheduleSeries(record, state));
  assert.equal(lines[0], 'Loan peak: <b>$4,087,541</b> in Jul 2027, against $3,698,527 in Jun 2027 (+$389,014).');
  assert.equal(lines[1], 'Both loans at once: <b>$10,163,521</b> in Jul 2027, against $9,643,087 in Jun 2027 (+$520,434).');
  assert.ok(lines.includes('First closing moves from Jul 2027 to Aug 2027.'));
  assert.ok(lines.includes('Last home-construction draw moves from Oct 2027 to Nov 2027.'));
  assert.ok(lines.some((l) => l.startsWith('The lot registration plan is still needed by Jul 2027')));
  assert.ok(lines.some((l) => l.includes('Phase 1 PUI:</span> construction now runs to Nov 2027')));
});

test('an outstanding permit keeps a visible follow-up beside a planned start', () => {
  const flags = scheduleFlags(record, 'phase2');
  assert.deepEqual(plain(flags['2027-01']).sort(), ['Development and construction permit', 'Phase 2 prerequisites',
    'Phase 2 tree inventory and mitigation (DRNA)', 'Traffic study (DTOP)'].sort());
  const html = scheduleResultHtml(record, { view: 'phase2', batch: '', delay: 1, build: 4 });
  const summary = html.match(/<summary>Phase 2 prerequisites<span class="scheduleWhen">([^<]*)<\/span>(<span[^>]*>[^<]*<\/span>)/);
  assert.ok(summary, 'Phase 2 prerequisites milestone');
  assert.equal(summary[1], 'Jan 2027 · Phase 2 site work and home construction start; Phase 2 draws its first CFSE payment');
  assert.equal(summary[2], '<span class="scheduleFlag">⚑ Follow-up needed</span>');
  assert.ok(html.includes('class="scheduleFlagMark">⚑</text>'), 'The chart marks the month');
  assert.ok(html.includes('Phase 2 starts in Jan 2027. Which of its prerequisites are still open?'));
  // Every milestone and the timing check name who follows up, blank until someone is named.
  const shown = record.milestones.filter((m) => m.phase === 'phase2' || m.phase === 'both');
  assert.equal(shown.length, 8);
  assert.equal((html.match(/Follow-up by: not yet named/g) || []).length, shown.length + 1);
});

test('the schedule never changes the adopted figures', () => {
  const before = JSON.stringify(financing);
  const summary = plain(loanSummary(financing));
  for (const view of ['phase1', 'phase2', 'jv']) {
    const batches = view === 'jv' ? record.jv.batches : record.phases[view].batches;
    scheduleHtml(record, { view, batch: batches[0].month, delay: 6, build: 3 });
  }
  assert.equal(JSON.stringify(financing), before);
  assert.deepEqual(plain(loanSummary(financing)), summary);
  assert.equal(summary.both.amount, 9643087);
});

test('the block carries its private label and every control', () => {
  const html = scheduleHtml(record, { view: 'jv', batch: '', delay: 1, build: 4 });
  assert.ok(html.includes('SCHEDULE · PRIVATE'));
  assert.ok(html.includes('<option value="4" selected>4-month build, as the proposal states</option>'));
  assert.ok(html.includes('<select data-schedule="delay" disabled>'));
  assert.ok(html.includes('aria-pressed="true">JV draft</button>'));
  assert.ok(html.includes('Peak Developer funding <b>$2,685,000</b> in Jun 2027'));
});
