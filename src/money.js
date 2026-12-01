/* Private dashboard. The standalone public builder never includes this script or its data. */
(function () {
  const bid = @@FILE:scripts/data/bid-sheet.json@@;
  const spanish = @@FILE:src/data/money-spanish.json@@;
  const page = document.getElementById('money');
  const el = id => document.getElementById(id);
  const safe = scheduleEscape;
  const colors = {phase1:'#296eaf', phase2:'#9a591f', combined:'#18735c', delay:'#9f407c', costs:'#80713a',
    spending:'#c6d8cd', closings:'#326c89', permits:'#895719'};
  const fundingRows = scheduleCombinedMonths(SCHEDULE.phases.phase1.months, SCHEDULE.phases.phase2.months);
  const state = {view:'phase1', batch:'', delay:1, build:SCHEDULE.jv.chosen.build_months};
  const mapTitle = document.title;
  const chosenMonths = new Map();
  let language = 'en';
  let previousFocus;
  let usd, cents, compact, numbers, monthFormat, dateFormat;
  let chartBindings = [];
  let printing = false;

  const tr = key => language === 'es' ? (spanish.labels[key] ?? key) : key;
  const text = (en, es) => language === 'es' ? es : en;
  const month = value => value ? monthFormat.format(new Date(value + '-01T12:00:00Z')) : '—';
  function date(value) {
    if (!value) return '—';
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return tr(value);
    const parsed = new Date(value + 'T12:00:00Z');
    return Number.isFinite(parsed.getTime()) ? dateFormat.format(parsed) : value;
  }
  const cash = value => Number.isFinite(value) ? usd.format(value) : '—';
  const exact = value => Number.isFinite(value) ? cents.format(value) : '—';
  const large = value => Number.isFinite(value) ? compact.format(value) : '—';

  function setLocale(next) {
    language = next === 'es' ? 'es' : 'en';
    document.documentElement.lang = page.hidden ? 'en' : language;
    document.title = page.hidden ? mapTitle : 'Sagrado Corazón II — ' + tr('Money');
    const locale = language === 'es' ? 'es-PR' : 'en-US';
    const moneyFormat = {style:'currency', currency:'USD', maximumFractionDigits:0};
    usd = new Intl.NumberFormat(locale, {...moneyFormat, minimumFractionDigits:0});
    cents = new Intl.NumberFormat(locale, {style:'currency',currency:'USD',minimumFractionDigits:2,maximumFractionDigits:2});
    compact = new Intl.NumberFormat(locale, {...moneyFormat, notation:'compact', maximumFractionDigits:2});
    numbers = new Intl.NumberFormat(locale, {maximumFractionDigits:1});
    monthFormat = new Intl.DateTimeFormat(locale, {month:'short', year:'numeric', timeZone:'UTC'});
    dateFormat = new Intl.DateTimeFormat(locale, {dateStyle:'medium', timeZone:'UTC'});
    document.querySelectorAll('[data-money-copy]').forEach(node => {
      node.textContent = tr(node.dataset.moneyCopy);
      if (!page.contains(node)) node.lang = language;
    });
    document.querySelectorAll('[data-money-aria]').forEach(node => {
      node.setAttribute('aria-label', tr(node.dataset.moneyAria));
      if (!page.contains(node)) node.lang = language;
    });
    const button = el('moneyLanguage');
    button.textContent = language === 'es' ? 'English' : 'Español';
    button.lang = language === 'es' ? 'en' : 'es';
    button.setAttribute('aria-label', language === 'es' ? 'Switch to English' : 'Cambiar a español');
    page.querySelectorAll('.mt input').forEach(input => {
      const field = input.closest('tr').querySelector('th').textContent;
      input.setAttribute('aria-label', field + ' · ' + tr('Phase ' + input.id.at(-1)));
    });
  }

  function table(title, headings, rows) {
    const header = headings.map(label => '<th scope="col">'+safe(label)+'</th>').join('');
    const content = rows.map(row => '<tr>'+row.map((value,i) => i === 0
      ? '<th scope="row">'+safe(value)+'</th>' : '<td>'+safe(value)+'</td>').join('')+'</tr>').join('');
    return '<details class="moneyDetail"><summary>'+safe(title)+'</summary><div class="moneyScroll" role="region" aria-label="'+safe(title)+'" tabindex="0">'
      +'<table><thead><tr>'+header+'</tr></thead><tbody>'+content+'</tbody></table></div></details>';
  }

  function summaryCard(label, value, note = '') {
    return '<div class="moneySummaryCard"><span>'+safe(label)+'</span><strong>'+safe(value)+'</strong>'
      +(note ? '<small>'+safe(note)+'</small>' : '')+'</div>';
  }

  function renderPeaks() {
    const peaks = [
      [tr('Combined loan peak'), LOANS.both.amount, LOANS.both.month],
      ...LOANS.phases.map(p => [tr('Phase '+p.phase), p.peak, p.month]),
    ];
    el('loanOut').innerHTML = peaks.map(([label,amount,when]) =>
      '<div class="moneyPeak"><span>'+safe(label)+'</span><strong title="'+safe(cash(amount))+'">'+safe(large(amount))
      +'</strong><small>'+safe(month(when))+'</small></div>').join('');
    const holder = el('loanOut');
    let note = holder.nextElementSibling;
    if (!note?.classList.contains('moneyPeaksDetails')) {
      note = document.createElement('p');
      note.className = 'moneyPeaksDetails';
      holder.after(note);
    }
    note.textContent = tr('Adopted monthly workbooks')+' · '+tr('Equity, existing site work counted once')+' '+cash(LOANS.equity)
      +' · '+tr('Decisions through')+' '+date(LOANS.decidedThrough);
  }

  function chartLegend(series) {
    return series.map(line => '<span><i class="moneyDot" style="--series:'+line.color+'"></i>'+safe(line.label)+'</span>').join('');
  }

  function drawChart(canvas, rows, series, selected, timeline) {
    const width = canvas.clientWidth, height = canvas.clientHeight;
    if (!width || !height) return null;
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    const ctx = canvas.getContext('2d');
    if (!ctx) return null;
    ctx.scale(ratio, ratio);
    const chart = {left:width < 450 ? 55 : 70, right:width-24, top:13, bottom:height-(timeline?62:30)};
    const max = Math.max(1, ...rows.flatMap(row => row.values.filter(Number.isFinite)), ...(timeline?.spending ?? []));
    const power = 10 ** Math.floor(Math.log10(max/4));
    const step = Math.ceil(max/4/power) * power;
    const ceiling = 4 * step;
    const x = i => chart.left + i * (chart.right-chart.left) / Math.max(rows.length-1,1);
    const y = value => chart.bottom - value * (chart.bottom-chart.top) / ceiling;
    ctx.font = '11px system-ui, sans-serif';
    ctx.fillStyle = '#456257';
    ctx.strokeStyle = '#d7e2dc';
    ctx.textAlign = 'right';
    for (let i=0; i<=4; i++) {
      const level = y(i * step);
      ctx.beginPath(); ctx.moveTo(chart.left,level); ctx.lineTo(chart.right,level); ctx.stroke();
      ctx.fillText(large(i*step), chart.left-7, level+4);
    }
    ctx.textAlign = 'center';
    const tickCount = width < 480 ? 3 : 6;
    for (const index of new Set(Array.from({length:tickCount}, (_,i) => Math.round((rows.length-1)*i/(tickCount-1))))) {
      ctx.fillText(month(rows[index].month), Math.max(34,Math.min(width-35,x(index))), chart.bottom+20);
    }
    if (timeline) {
      ctx.fillStyle = colors.spending;
      const barWidth = Math.min(18, (chart.right-chart.left)/rows.length*.7);
      timeline.spending.forEach((n,i) => ctx.fillRect(x(i)-barWidth/2,y(n),barWidth,chart.bottom-y(n)));
      const closingsY = chart.bottom+35, permitsY = chart.bottom+51;
      const maxClosings = Math.max(1,...timeline.closings);
      ctx.textAlign = 'right';
      ctx.fillStyle = '#456257';
      ctx.fillText(tr('Closings'),chart.left-6,closingsY+2);
      ctx.fillText(tr('Permits'),chart.left-6,permitsY+2);
      ctx.textAlign = 'center';
      timeline.closings.forEach((count,i) => {
        if (count > 0) {
          ctx.fillStyle = colors.closings;
          if (x(1)-x(0)>=16) ctx.fillText(numbers.format(count),x(i),closingsY+2);
          else {
            const mark = Math.max(2,count/maxClosings*8);
            ctx.fillRect(x(i)-barWidth/2,closingsY-mark+2,barWidth,mark);
          }
        }
        if (timeline.permits.has(rows[i].month)) {
          ctx.fillStyle = colors.permits;
          ctx.beginPath(); ctx.arc(x(i),permitsY-1,3,0,2*Math.PI); ctx.fill();
        }
      });
    }
    series.forEach((line,index) => {
      ctx.lineWidth = line.emphasis ? 3.3 : 2.2;
      ctx.strokeStyle = line.color;
      ctx.setLineDash(line.dashed ? [6,4] : []);
      let linked = false;
      ctx.beginPath();
      rows.forEach((r,i) => {
        const value = r.values[index];
        if (!Number.isFinite(value)) { linked=false; return; }
        if (linked) ctx.lineTo(x(i),y(value));
        else ctx.moveTo(x(i),y(value));
        linked=true;
      });
      ctx.stroke();
    });
    ctx.setLineDash([]);
    ctx.lineWidth = 1;
    ctx.strokeStyle = '#6b857a';
    ctx.beginPath(); ctx.moveTo(x(selected),chart.top); ctx.lineTo(x(selected),chart.bottom); ctx.stroke();
    series.forEach((line,i) => {
      if (!Number.isFinite(rows[selected].values[i])) return;
      ctx.beginPath(); ctx.fillStyle=line.color;
      ctx.arc(x(selected),y(rows[selected].values[i]),4,0,2*Math.PI); ctx.fill();
    });
    return chart;
  }

  function attachChart(target, key, description, rows, series, defaultMonth, timeline) {
    const selectedMonth = chosenMonths.get(key) || defaultMonth;
    let index = Math.max(0, rows.findIndex(row => row.month === selectedMonth));
    target.innerHTML = '<figure class="moneyFigure"><figcaption class="moneyLegends">'+chartLegend(series)
      +(timeline ? chartLegend([{label:tr('Draws / spending'),color:colors.spending},
        {label:tr('Closings'),color:colors.closings},{label:tr('Permit follow-up'),color:colors.permits}]) : '')+'</figcaption>'
      +'<canvas class="moneyCanvas" role="img" aria-label="'+safe(description)+'"></canvas>'
      +'<label>'+safe(tr('Inspect month'))+' <select>'+rows.map(r => '<option value="'+safe(r.month)+'">'+safe(month(r.month))+'</option>').join('')
      +'</select></label><div class="moneyValues" aria-live="polite"></div></figure>';
    const canvas = target.querySelector('canvas'), select = target.querySelector('select'), values = target.querySelector('.moneyValues');
    let chart;
    function paint() {
      select.value = rows[index].month;
      values.innerHTML = '<strong>'+safe(month(rows[index].month))+'</strong>'
        +series.map((line,i) => '<span><i class="moneyDot" style="--series:'+line.color+'"></i>'
          +safe(line.label)+' <strong>'+safe(exact(rows[index].values[i]))+'</strong></span>').join('')
        +(timeline ? '<span>'+safe(tr('Draws / spending'))+' <strong>'+safe(exact(timeline.spending[index]))
          +'</strong></span><span>'+safe(tr('Closings'))+' <strong>'+safe(numbers.format(timeline.closings[index]))+'</strong></span>' : '');
      const permits = timeline?.permits.get(rows[index].month);
      if (permits) values.innerHTML += '<span class="moneyWarn">'+safe(tr('Permit follow-up'))+' · '+safe(permits.join(' · '))+'</span>';
      chart = drawChart(canvas,rows,series,index,timeline);
    }
    function choose(next) {
      if (index === next || next < 0) return;
      index = next;
      chosenMonths.set(key, rows[index].month);
      paint();
    }
    select.onchange = () => choose(rows.findIndex(row => row.month === select.value));
    const selectAt = event => {
      if (!chart || printing) return;
      const progress = (event.clientX - canvas.getBoundingClientRect().left - chart.left) / (chart.right - chart.left);
      choose(Math.max(0,Math.min(rows.length-1,Math.round(progress*(rows.length-1)))));
    };
    canvas.onpointermove = event => { if(event.pointerType === 'mouse') selectAt(event); };
    canvas.onclick = selectAt;
    chartBindings = chartBindings.filter(binding => binding.key !== key);
    chartBindings.push({key,paint,canvas});
    paint();
  }

  function renderFunding() {
    const series = [
      {label:tr('Phase 1'), color:colors.phase1}, {label:tr('Phase 2'), color:colors.phase2, dashed:true},
      {label:tr('Combined'), color:colors.combined, emphasis:true},
    ];
    const container = el('moneyFundingChart');
    container.innerHTML = '<div class="moneyPlot"></div>'+table(tr('Exact monthly loan balances'),
      [tr('Month'), ...series.map(s=>s.label)], fundingRows.map(row => [month(row.month),...row.amounts.map(exact)]));
    attachChart(container.firstElementChild,'funding',tr('Adopted loan balances by month'),fundingRows.map(r=>({month:r.month,values:r.amounts})),series,LOANS.both.month);
  }

  function horizontalBars(items) {
    const min = Math.min(0,...items.map(item=>item.value)), max = Math.max(1,...items.map(item=>item.value));
    const span = max - min;
    return '<div class="moneyBars">'+items.map(item => {
      const start=Math.min(item.value,0), end=Math.max(item.value,0);
      return '<div class="moneyBarRow"><span>'+safe(item.label)+'</span><span class="moneyTrack" aria-hidden="true"><i class="moneyBar" style="--series:'
        +item.color+';left:'+((start-min)/span*100)+'%;width:'+((end-start)/span*100)+'%"></i></span><strong>'+safe(cash(item.value))+'</strong></div>';
    }).join('')+'</div>';
  }

  function renderEconomics(figures = moneyVals()) {
    const costKeys = [['land','Land'], ['site','Site work'], ['homes','Home construction'], ['soft','Soft costs']];
    const rows = [1,2].map(i => {
      const p=figures[i], margin=p.s ? numbers.format(100*p.p/p.s)+'%' : '—';
      return [tr('Phase '+i),cash(p.s),cash(p.c),cash(p.p),margin,...costKeys.map(([key])=>cash(p.groups[key]))];
    });
    const items = [1,2].flatMap(i => [['Sales','s',colors.phase1],['Costs','c',colors.costs],['Projected profit','p',colors.combined]]
      .map(([label,field,color]) => ({label:tr('Phase '+i)+' · '+tr(label),value:figures[i][field],color})))
      .filter(item=>Number.isFinite(item.value));
    el('mOut').innerHTML = '<div class="moneyGrid">'+summaryCard(tr('Total sales'),cash(figures.totS))
      +summaryCard(tr('Total costs'),cash(figures.totC))+summaryCard(tr('Total projected profit'),cash(figures.totS-figures.totC))+'</div>'
      +horizontalBars(items)+table(tr('Phase totals and cost breakdown'),
        ['Phase','Sales','Costs','Projected profit','Margin',...costKeys.map(([,name])=>name)].map(tr), rows);
    el('moneyExposure').textContent = tr('Phase-block cash exposure')+' · '+cash(figures.peak)+'. '
      +tr('Screening measure that models all phase costs before its sales. Use the monthly schedules for loan and equity requirements.');
    [['scD',.9],['scB',1],['scU',1.1]].forEach(([id,factor]) => {
      const active=[figures[1].price,figures[2].price].every((price,i)=>price===Math.round([250000,275000][i]*factor));
      el(id).setAttribute('aria-pressed',String(active));
    });
  }
  window.refreshMoneyDashboard = figures => { if (!page.hidden) renderEconomics(figures); };

  function option(value, label, chosen) {
    return '<option value="'+safe(value)+'"'+(String(value) === String(chosen) ? ' selected' : '')+'>'+safe(label)+'</option>';
  }

  function scheduleControls() {
    const jv = state.view === 'jv';
    const batches = jv ? SCHEDULE.jv.batches : SCHEDULE.phases[state.view].batches;
    const views = [['phase1','Phase 1'],['phase2','Phase 2'],['jv','JV draft']];
    const buttons = views.map(([key,title]) => '<button type="button" data-schedule-view="'+key+'" aria-pressed="'+(key===state.view)+'">'+safe(tr(title))+'</button>').join('');
    const build = jv ? '<label>'+safe(tr('Build duration'))+'<select data-schedule="build">'
      +Object.values(SCHEDULE.jv.cases).map(c=>option(c.build_months, tr(c.label), state.build)).join('')+'</select></label>' : '';
    const batchOpts = batches.map(b => option(b.month,numbers.format(b.homes)+' '+tr(jv?'homes starting':'homes closing')+' · '+month(b.month), state.batch)).join('');
    const delays = SCHEDULE_DELAYS.map(n=>option(n,n+' '+tr(n===1?'month':'months'),state.delay)).join('');
    return '<div class="moneyControls" role="group" aria-label="'+safe(tr('Scenario view'))+'">'+buttons+'</div>'
      +'<div class="moneyControls moneyScenarioInputs">'+build+'<label>'+safe(tr('Change to model'))+'<select data-schedule="batch">'
      +option('',tr('No delay'),state.batch)+option('start',tr('Delay the start of work'),state.batch)+'<optgroup label="'
      +safe(tr('Delay one batch'))+'">'+batchOpts+'</optgroup></select></label><label>'+safe(tr('Delay duration'))+'<select data-schedule="delay"'
      +(state.batch?'':' disabled')+'>'+delays+'</select></label></div>';
  }

  function scenarioDelta(now, base) {
    if (Math.round((now-base)*100) === 0) return tr('Same as baseline');
    return (now>base?'+':'−')+cash(Math.abs(now-base))+' '+tr('from baseline');
  }

  function milestoneTitle(milestone) {
    return (language==='es' ? spanish.milestones[milestone.id]?.title : null) || milestone.item;
  }

  function milestonesHtml(series) {
    const items = scheduleMilestones(SCHEDULE,state.view);
    const milestones = items.map(m => {
      const translated = language==='es' ? spanish.milestones[m.id] : null;
      const title = milestoneTitle(m);
      const needed = translated?.needed || m.needed_for;
      const prerequisite = translated?.prerequisite || m.prerequisite;
      const follows = translated?.follow || m.follow_ups;
      const status = tr(m.status === 'verified' ? 'Verified' : m.status === 'owner-reported' ? 'Owner-reported · verification pending' : 'Historical document · verification pending');
      const planned=series.planned[m.id] ?? m.planned_month;
      const owner = tr(m.follow_up_by || 'Unassigned');
      return '<details class="moneyDetail"><summary>'+safe(title)+' · '+safe(month(planned))
        +(m.follow_up_needed?' <span class="moneyWarn">· '+safe(tr('Follow-up needed'))+'</span>':'')+'</summary>'
        +'<p>'+safe(status)+(m.status_date?' · '+safe(date(m.status_date)):'')+'</p>'
        +(planned!==m.planned_month ? '<p>'+safe(tr('Baseline'))+' · '+safe(month(m.planned_month))+'</p>' : '')
        +(needed ? '<p>'+safe(tr('Milestone'))+' · '+safe(needed)+'</p>' : '')+'<p>'+safe(prerequisite)+'</p>'
        +'<ul>'+follows.map(next=>'<li>'+safe(next)+'</li>').join('')+'</ul><p class="moneySource">'
        +safe(tr('Follow-up by'))+' · '+safe(owner)+' · '+safe(tr('Actual date'))+' '+safe(date(m.actual))
        +'<br>'+safe(tr('Source'))+' · <span lang="en">'+safe(m.source.description)+'</span> · '+safe(date(m.source.date))+'</p></details>';
    }).join('');
    const check=SCHEDULE.checks.find(c=>c.id===(state.view==='phase2'?'phase2-start-open-items':'phase1-pui-expiry'));
    const openItems = check.items?.filter(item => item.still_open);
    const message = openItems
      ? text('Phase 2 prerequisites that need evidence before the start of work.','Requisitos de la Fase 2 que necesitan evidencia antes del inicio de las obras.')
      : text('The permit summary gives a Phase 1 PUI expiration of ','El resumen de permisos indica que el PUI de la Fase 1 vence el ')
        +date(check.expires)+'. '+text('Home construction draws continue through ','Los desembolsos de construcción de viviendas continúan hasta ')
        +month(series.events.last_construction_draw)+'.';
    const notice = '<div class="moneyNotice"><strong>'+safe(tr('Permit timing'))+'</strong><p>'+safe(message)+'</p>'
      +(openItems ? '<ul>'+openItems.map(i=>'<li>'+safe(tr(i.item))+'</li>').join('')+'</ul>' : '')+'</div>';
    return (openItems?.length===0 ? '' : notice)
      +'<details class="moneyDetail"><summary>'+safe(tr('Permits and evidence'))+'</summary>'+milestones+'</details>';
  }

  function renderSchedule() {
    const root = el('scheduleOut');
    root.innerHTML = scheduleControls()+'<div id="moneyScenarioResult"></div>';
    renderScheduleResult();
  }

  function renderScheduleResult() {
    const root = el('moneyScenarioResult');
    chartBindings = chartBindings.filter(binding => !binding.key.startsWith('schedule-'));
    const series = scheduleSeries(SCHEDULE,state), jv = series.kind==='jv';
    const base = series.baseEvents, current = series.events;
    const peakLabel = tr(jv?'Developer funding peak':'Loan peak');
    const peakNote = month(current.peak.month)+(series.delay?' · '+scenarioDelta(current.peak.amount,base.peak.amount):'');
    const metrics = [summaryCard(peakLabel,cash(current.peak.amount),peakNote)];
    if (!jv) {
      metrics.push(summaryCard(tr('Combined loan peak'),cash(series.both.amount),month(series.both.month)
        +(series.delay?' · '+scenarioDelta(series.both.amount,series.bothBase.amount):'')));
      metrics.push(summaryCard(tr('Interest'),cash(current.interest),series.delay?scenarioDelta(current.interest,base.interest):''));
    }
    const plannedStart = jv ? SCHEDULE.jv.calc.months[1] : base.work_starts;
    const scenarioStart = series.start ? addMonths(plannedStart,series.delay) : plannedStart;
    metrics.push(summaryCard(tr('Start of work'),month(scenarioStart),series.start?tr('Baseline')+' · '+month(plannedStart):''));
    metrics.push(summaryCard(tr('Home closings'),month(current.first_closing)+' – '+month(current.last_closing),
      series.delay ? tr('Baseline')+' · '+month(base.first_closing)+' – '+month(base.last_closing) : ''));
    metrics.push(summaryCard(tr('Last construction draw'),month(current.last_construction_draw),
      series.delay ? tr('Baseline')+' · '+month(base.last_construction_draw) : ''));
    if (!jv) metrics.push(summaryCard(tr('Loan repaid'),month(current.loan_repaid),series.delay?tr('Baseline')+' · '+month(base.loan_repaid):''));

    const definitions = [{label:tr('Baseline'),color:jv?colors.combined:colors.phase1}];
    if (series.delay) definitions.push({label:tr('With delay'),color:colors.delay,dashed:true,emphasis:true});
    const chartRows = series.moved.map((row,i) => ({month:row.month,values:[
      series.base[i] ? Math.max(0,series.base[i].balance) : null,
      ...(series.delay ? [Math.max(0,row.balance)] : []),
    ]}));
    // Signed monthly balances distinguish outstanding debt or funding from cash after repayment.
    const tableRows = series.moved.map((row,i) => [month(row.month),exact(row.spent),numbers.format(row.closings),
      exact(jv ? -series.base[i]?.balance : series.base[i]?.balance),
      ...(series.delay ? [exact(jv ? -row.balance : row.balance)] : []),
    ]);
    const detail = table(tr('Month-by-month details'),[tr('Month'),tr(jv?'Spent':'Drawn'),tr('Closings'),tr(jv?'Baseline cash position':'Baseline month-end balance'),
      ...(series.delay?[tr(jv?'Adjusted cash position':'Adjusted month-end balance')]:[])],tableRows);
    const phaseName = state.view === 'phase2' ? 'Phase 2' : 'Phase 1';
    const scenarioName = tr(jv ? Object.values(SCHEDULE.jv.cases).find(c=>c.build_months===state.build).label : phaseName);
    const delayName = tr(series.delay?(series.start?'Delay the start of work':'Delay one batch'):'No delay')
      +(series.start || !series.delay ? '' : ' · '+month(state.batch))
      +(series.delay ? ' · '+numbers.format(series.delay)+' '+tr(series.delay===1?'month':'months') : '');
    root.innerHTML = '<p class="moneyPrintScenario">'+safe(scenarioName)+' · '+safe(delayName)+'</p>'
      +'<div class="moneyGrid">'+metrics.join('')+'</div>'
      +(jv?'<div id="moneyJVComparison"></div>':'')
      +'<h3>'+safe(tr(jv?'JV monthly detail':'Phase monthly detail'))+'</h3><div class="moneyPlot"></div>'
      +'<p class="moneySource">'+safe(tr(jv
        ? 'The line shows outstanding developer funding. The table shows signed developer cash.'
        : 'The lines show amounts owed. Negative balances in the table are cash after loan repayment.'))+'</p>'
      +detail+milestonesHtml(series)
      +'<details class="moneyDetail"><summary>'+safe(tr('How the model works'))+'</summary>'
      +'<p>'+safe(tr(jv
        ? 'The JV is a separate scenario. The land month stays fixed when the start is delayed. A batch delay moves that batch’s start, building and closing.'
        : 'A start delay holds land in its original month and shifts subsequent draws and closings. A batch delay shifts the batch’s share of construction draws and closings. The model recalculates interest and uses the workbook fees.'))+'</p>'
      +'<p>'+safe(tr('Source'))+' · <span lang="en">'+safe(jv ? SCHEDULE.jv.cases.workbook.source : SCHEDULE.phases[state.view].workbook)+'</span></p></details>';
    if (jv) renderJVComparison();
    else chartBindings=chartBindings.filter(binding=>binding.key!=='jv');
    const permits = new Map();
    for (const milestone of scheduleMilestones(SCHEDULE,state.view)) {
      const needed = series.planned[milestone.id] ?? milestone.planned_month;
      if (!needed || !milestone.follow_up_needed) continue;
      if (!permits.has(needed)) permits.set(needed,[]);
      permits.get(needed).push(milestoneTitle(milestone));
    }
    const timeline = {spending:series.moved.map(r=>r.spent),closings:series.moved.map(r=>r.closings),permits};
    attachChart(root.querySelector(':scope > .moneyPlot'),'schedule-'+state.view,
      tr(jv?'Developer funding by month':'Phase loan balances by month'),chartRows,definitions,current.peak.month,timeline);
  }

  function renderJVComparison() {
    const cases = Object.values(SCHEDULE.jv.cases);
    const models = cases.map(c => ({
      label:tr(c.label),
      events:c.events, rows:jvRoll(SCHEDULE.jv.calc,c.build_months),
    }));
    const points = [...new Set(models.flatMap(c=>c.rows.map(r=>r.month)))].sort();
    const positions = models.map(c=>new Map(c.rows.map(r=>[r.month,Math.max(0,-r.position)])));
    const rows = points.map(month=>({month,values:positions.map(p=>p.get(month) ?? null)}));
    const chart = el('moneyJVComparison');
    chart.innerHTML = '<h3>'+safe(tr('Build duration comparison'))+'</h3><div class="moneyGrid">'
      +models.map(c => summaryCard(c.label,cash(c.events.peak.amount),month(c.events.peak.month)+' · '+tr('Last closing')+' '+month(c.events.last_closing))).join('')
      +summaryCard(tr('Difference in peak funding'),cash(SCHEDULE.jv.peak_difference))+'</div>'
      +'<div class="moneyPlot"></div>'+table(tr('Compare monthly developer funding'),
        [tr('Month'),...models.map(c=>c.label)],rows.map(r=>[month(r.month),...r.values.map(exact)]));
    attachChart(chart.querySelector('.moneyPlot'),'jv',tr('Developer funding by month'),rows,
      models.map((c,i)=>({label:c.label,color:i?colors.delay:colors.combined,dashed:Boolean(i)})),models[0].events.peak.month);
  }

  function renderSite() {
    const totals = bid.totals;
    const planned = [totals.low.published,totals.high.published], quoted = [totals.low.bid_sheet,totals.high.bid_sheet];
    const cap = totals.workbook_site_budget;
    const range = values => values.map(cash).join('–');
    const diff = quoted[1]-cap;
    // Compare the two estimate intervals around the budget on a labelled, focused axis.
    const min = Math.floor(Math.min(planned[0],quoted[0],cap)/100000)*100000;
    const max = Math.ceil(Math.max(planned[1],quoted[1],cap)/100000)*100000;
    const position = value => 100*(value-min)/(max-min);
    const ranges = [[tr('Planning estimate'),planned,colors.phase1],[tr('Contractor bid estimate'),quoted,colors.combined]];
    const visual = '<div class="moneyBars">'+ranges.map(([label,values,color]) =>
      '<div class="moneyBarRow"><span>'+safe(label)+'</span><span class="moneyTrack" aria-hidden="true"><i class="moneyBar" style="--series:'
      +color+';left:'+position(values[0])+'%;width:'+(position(values[1])-position(values[0]))
      +'%"></i><i class="moneyMarker" style="left:'+position(cap)+'%"></i></span><strong>'+safe(range(values))+'</strong></div>').join('')
      +'</div><p class="moneySource">'+safe(tr('Vertical marker · Phase 2 workbook budget'))+' '+safe(cash(cap))
      +' · '+safe(tr('Chart scale'))+' '+safe(range([min,max]))+'</p>';
    const unpriced = [...bid.unpriced_phase2,...bid.unpriced_shared].map(item => [
      item.line, (language==='es'?spanish.bid[item.line]:null) || item.item,
      item.quantity===null?'—':numbers.format(item.quantity)+' '+tr(item.unit),
      tr(item.status==='not estimated'?'Not estimated':'Unpriced'),
    ]);
    el('siteEstimateOut').innerHTML = '<div class="moneyGrid">'+summaryCard(tr('Planning estimate'),range(planned))
      +summaryCard(tr('Contractor bid estimate'),range(quoted))+summaryCard(tr('Workbook budget'),cash(cap))+'</div>'
      +visual+'<p>'+safe(tr('Storm inlets added'))+' · '+safe(cash(totals.high.quantity_changes))+'<br>'
      +safe(tr('Bid estimate per home'))+' · '+safe(range([totals.per_home.low,totals.per_home.high]))+'<br>'
      +safe(tr(diff>=0?'High bid above budget':'High bid below budget'))+' · '+safe(cash(Math.abs(diff)))+'<br>'
      +safe(tr('Shared water approach, outside phase totals'))+' · '+safe(exact(totals.shared_outside_phase_totals))+'</p>'
      +'<p class="moneyNotice">'+safe(tr('The range reflects unresolved cut-and-fill rates. The bid estimate covers priced work and uses rates from the 27-home site workbook.'))+'</p>'
      +table(tr('Unpriced work and open items'),[tr('Line'),tr('Item'),tr('Quantity'),tr('Status')],unpriced)
      +'<p class="moneySource">'+safe(tr('Source'))+' · '+safe(tr('Phase 2 contractor bid sheet and Phase 2 loan workbook'))+'</p>';
  }

  function render() {
    renderPeaks();
    renderFunding();
    renderEconomics();
    renderSchedule();
    renderSite();
  }

  const mapIds = ['app','panel','layers','tabs','readout','lotcard','planKey','bottombar','planDrawer','permitDrawer'];
  const params = () => new URLSearchParams(location.hash.slice(1));
  function applyRoute() {
    const route = params();
    const active = route.get('view')==='money';
    const wasActive = !page.hidden;
    if (active && !wasActive) previousFocus=document.activeElement;
    page.hidden=!active;
    document.body.classList.toggle('moneyMode', active);
    mapIds.forEach(id=>{ el(id).inert=active; });
    el('tabMoney').setAttribute('aria-expanded',String(active));
    setLocale(route.get('lang') ?? history.state?.moneyLanguage ?? language);
    if (active) {
      if (!wasActive) page.scrollTop=0;
      render();
      if (!wasActive) el('moneyTitle').focus({preventScroll:true});
    } else if (wasActive) {
      chartBindings=[];
      const target=previousFocus?.isConnected && previousFocus!==document.body ? previousFocus : el('tabMoney');
      if (target.getClientRects().length) target.focus({preventScroll:true});
      else el('togglePanel').focus({preventScroll:true});
    }
  }

  el('tabMoney').setAttribute('aria-controls','money');
  el('tabMoney').onclick=()=>{
    history.pushState({fromMoneyMap:true},'', '#view=money&lang='+language);
    applyRoute();
  };
  el('moneyBack').onclick=()=>{
    if(history.state?.fromMoneyMap) {
      history.back();
    } else {
      history.replaceState({moneyLanguage:language},'',location.pathname+location.search);
      applyRoute();
    }
  };
  el('moneyLanguage').onclick=()=>{
    const next=language==='es'?'en':'es';
    history.replaceState({...history.state,moneyLanguage:next},'', '#view=money&lang='+next);
    applyRoute();
  };
  el('moneyPrint').onclick=()=>window.print();
  page.querySelectorAll('[data-money-jump]').forEach(button=>button.onclick=()=>{
    const heading=el(button.dataset.moneyJump+'Title');
    heading.focus({preventScroll:true});
    heading.closest('section').scrollIntoView({block:'start'});
  });
  el('scheduleOut').addEventListener('click',event=>{
    const button=event.target.closest('[data-schedule-view]');
    if (!button || state.view===button.dataset.scheduleView) return;
    state.view=button.dataset.scheduleView;
    state.batch='';
    renderSchedule();
    el('scheduleOut').querySelector('[data-schedule-view="'+state.view+'"]').focus();
  });
  el('scheduleOut').addEventListener('change',event=>{
    const key=event.target.dataset.schedule;
    if(!key) return;
    state[key]=key==='batch'?event.target.value:Number(event.target.value);
    el('scheduleOut').querySelector('[data-schedule="delay"]').disabled=!state.batch;
    renderScheduleResult();
  });
  window.addEventListener('resize',()=>{
    if(!page.hidden) chartBindings.filter(binding=>binding.canvas.isConnected).forEach(binding=>binding.paint());
  });
  window.addEventListener('beforeprint',()=>{ printing=true; });
  window.addEventListener('afterprint',()=>{ printing=false; });
  window.addEventListener('popstate',applyRoute);
  window.addEventListener('hashchange',applyRoute);
  applyRoute();
})();
