---
title: PIX Traded
sidebar_position: 3
---

```sql real_fiat
select month, transactions, volume_usd from pixflow.real_fiat_monthly order by month
```

```sql real_mix
select rail, share_of_volume_pct, take_rate_pct, share_of_revenue_pct from pixflow.real_method_mix order by ord
```

```sql real_weekday
select day, share_pct, is_peak from pixflow.real_weekday_sep2025 order by ord
```

```sql pf
select user_id, direction, amount_brl, fee_brl, status, created_at::timestamp as created_at
from pixflow.pix_transactions
where created_at::date between '${inputs.period.start}'::date and '${inputs.period.end}'::date
  and ('${inputs.status.value}' = 'All' or status = '${inputs.status.value}')
  and amount_brl between ${inputs.amount_min} and ${inputs.amount_max}
```

```sql pd
select * from ${pf} where '${inputs.direction}' = 'Combined' or direction = '${inputs.direction}'
```

```sql p_kpi
select coalesce(sum(amount_brl), 0) as volume, coalesce(sum(fee_brl), 0) as fees,
       coalesce(sum(amount_brl) / nullif(count(*), 0), 0) as ticket, count(*) as n,
       corr(amount_brl, fee_brl) as r
from ${pd}
```

```sql p_monthly_all
select strftime(created_at, '%Y-%m') as month, direction, sum(amount_brl) as vol
from ${pf} group by 1, 2 order by 1, 2
```

```sql p_monthly_dir
select strftime(created_at, '%Y-%m') as month, sum(amount_brl) as vol from ${pd} group by 1 order by 1
```

```sql p_yearly
select month(created_at) as month_num, year(created_at) as year, sum(amount_brl) as vol
from ${pd} group by 1, 2 order by 2, 1
```

```sql p_yearly_same
select month(created_at) as month_num, year(created_at) as year, sum(amount_brl) as vol
from ${pd}, (select least('${inputs.period.end}'::date, '2026-03-17'::date) as e) p
where not (month(created_at) = month(p.e) and day(created_at) > day(p.e) and day(p.e) < day(last_day(p.e)))
group by 1, 2 order by 2, 1
```

```sql p_high
select user_id, direction, amount_brl, fee_brl, status, strftime(created_at, '%Y-%m-%d %H:%M:%S') as created_at
from ${pd}
where amount_brl > (select quantile_cont(amount_brl, 0.97) from ${pd})
order by amount_brl desc limit 50
```

```sql p_sample
select amount_brl, fee_brl from ${pd} using sample reservoir(3000 rows) repeatable (42)
```

<script>
	// ---- shared helpers: a JS port of theme/narrative.py + theme/charts.py tokens
	const R = (q) => (q && q.length ? Array.from(q) : []);
	const DATASET_START = '2024-01-01';
	const DATASET_END = '2026-03-17';
	const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
	const MONTH_NAME = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
	const C = { violet: '#8b5cf6', orange: '#e5673a', teal: '#0fa396', yellow: '#c98a10', magenta: '#db4f9a', blue: '#4f8de0' };
	const IN = C.violet, OUT = C.orange, MUTED = '#8f8aa6', SURFACE = '#14111c';
	const STATUS = { CONFIRMED: '#0ca30c', PENDING: '#fab219', FAILED: '#d03b3b' };
	const SYMBOL_COLORS = { USDT: C.teal, PFT: C.violet, BTC: C.yellow };
	const b = (s) => `<strong>${s}</strong>`;
	// Formats like Python's f"{v:,.{d}f}" (rounds the exact binary value, as toFixed does)
	const num = (v, d = 0) => {
		const s = Math.abs(Number(v)).toFixed(d);
		const [i, f] = s.split('.');
		const out = i.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (f ? '.' + f : '');
		return (Number(v) < 0 && Number(s) !== 0 ? '-' : '') + out;
	};
	const sgn = (v, d = 0) => (v >= 0 ? '+' : '-') + num(Math.abs(v), d);
	const brl0 = (v) => 'R$ ' + num(v, 0);
	const usd0 = (v) => 'US$ ' + num(v, 0);
	const parseD = (s) => { const [y, m, d] = String(s).slice(0, 10).split('-').map(Number); return { y, m, d }; };
	const dim = (y, m) => new Date(y, m, 0).getDate();
	const usDate = (s) => { const p = parseD(s); return `${String(p.m).padStart(2, '0')}/${String(p.d).padStart(2, '0')}/${p.y}`; };
	const cutoffOf = (end) => (end && end < DATASET_END ? String(end).slice(0, 10) : DATASET_END);
	const isPartial = (end) => { const c = parseD(cutoffOf(end)); return c.d < dim(c.y, c.m); };
	const tip = (rows) => rows.join('<br>');
	// round an axis maximum up to a 1-2-2.5-5 step so the top tick reads cleanly
	const niceMax = (v) => { if (!(v > 0)) return 1; const p = 10 ** Math.floor(Math.log10(v)); const m = v / p; return (m <= 1 ? 1 : m <= 1.5 ? 1.5 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 3 ? 3 : m <= 4 ? 4 : m <= 5 ? 5 : m <= 6 ? 6 : m <= 8 ? 8 : 10) * p; };

	// drop_partial_trailing_month
	function dropPartial(months, values, end) {
		if (months.length < 2) return [months, values];
		const [ly, lm] = months[months.length - 1].split('-').map(Number);
		const c = parseD(cutoffOf(end));
		const partial = c.y === ly && c.m === lm && c.d < dim(ly, lm);
		return partial ? [months.slice(0, -1), values.slice(0, -1)] : [months, values];
	}

	// monthly_series_story — returns [html, total_growth]
	function seriesStory(months, values, end, fmt, unit = '') {
		[months, values] = dropPartial(months, values, end);
		if (!values.length) return ['', 0];
		const first = values[0], last = values[values.length - 1];
		const g = first ? (last / first - 1) * 100 : 0;
		let pi = 0;
		values.forEach((v, i) => { if (v > values[pi]) pi = i; });
		if (pi === values.length - 1) {
			const pace = g >= 0 ? 'still climbing' : 'still declining';
			return unit
				? [`grows from ${num(first)} ${unit} in ${months[0]} to ${num(last)} by ${months[months.length - 1]} — a ${num(g)}% increase, ${pace} as of the latest month.`, g]
				: [`goes from ${fmt(first)} in ${months[0]} to ${fmt(last)} by ${months[months.length - 1]} — a ${num(g)}% change, ${pace} as of the latest month.`, g];
		}
		const offPeak = values[pi] ? (last / values[pi] - 1) * 100 : 0;
		return unit
			? [`peaks at ${num(values[pi])} ${unit} in ${months[pi]}, then settles to ${num(last)} by ${months[months.length - 1]} (${sgn(offPeak)}% off the peak).`, g]
			: [`peaks at ${fmt(values[pi])} in ${months[pi]}, then settles to ${fmt(last)} by ${months[months.length - 1]} (${sgn(offPeak)}% off the peak).`, g];
	}

	// yoy_story — prev/curr: {month_num: value}; months = the months present in the data
	function yoyStory(prev, curr, monthsPresent, py, cy, fmt) {
		let idx = [...monthsPresent].sort((a, b2) => a - b2);
		const nz = idx.filter((m) => (curr[m] || 0) > 0);
		const lastM = nz.length ? Math.max(...nz) : Math.max(...idx);
		idx = idx.filter((m) => m <= lastM);
		const tp = idx.reduce((s, m) => s + (prev[m] || 0), 0);
		const tc = idx.reduce((s, m) => s + (curr[m] || 0), 0);
		const g = tp ? (tc / tp - 1) * 100 : 0;
		const dir = g >= 0 ? 'ahead of' : 'behind';
		let best = idx[0], bestV = -Infinity;
		idx.forEach((m) => { const p = prev[m] || 0, c = curr[m] || 0; const d = p ? (c / p - 1) * 100 : 0; if (d > bestV) { bestV = d; best = m; } });
		return `${b(cy)} closes ${b(`${num(Math.abs(g))}% ${dir} ${py}`)} overall (${fmt(tc)} vs ${fmt(tp)}), led by ${b(MONTH_NAME[best - 1])} (${sgn(bestV)}% year-over-year).`;
	}

	// note returned by same_days_window (the trimming itself runs in SQL)
	function sameDaysNote(end, hasRowsInEndYear = true) {
		const c = parseD(cutoffOf(end));
		if (c.d === dim(c.y, c.m) || !hasRowsInEndYear) return '';
		const m = MON[c.m - 1];
		return ` Same days in both years: ${m} 1–${c.d}, ${c.y} vs ${m} 1–${c.d}, ${c.y - 1}, since ${MONTH_NAME[c.m - 1]} ${c.y} is still partial (the chart shows full months).`;
	}

	function pivotYear(rows, valueCol) {
		const out = {};
		rows.forEach((r) => { (out[r.year] ??= {})[r.month_num] = r[valueCol]; });
		return out;
	}

	function pearson(xs, ys) {
		const n = xs.length; if (n < 2) return NaN;
		const mx = xs.reduce((a, v) => a + v, 0) / n, my = ys.reduce((a, v) => a + v, 0) / n;
		let sxy = 0, sxx = 0, syy = 0;
		for (let i = 0; i < n; i++) { const dx = xs[i] - mx, dy = ys[i] - my; sxy += dx * dy; sxx += dx * dx; syy += dy * dy; }
		return sxy / Math.sqrt(sxx * syy);
	}

	function olsLine(pts) {
		const n = pts.length; if (n < 2) return [];
		const mx = pts.reduce((a, p) => a + p[0], 0) / n, my = pts.reduce((a, p) => a + p[1], 0) / n;
		let sxy = 0, sxx = 0;
		pts.forEach((p) => { sxy += (p[0] - mx) * (p[1] - my); sxx += (p[0] - mx) ** 2; });
		const k = sxy / sxx, c0 = my - k * mx;
		const xmin = Math.min(...pts.map((p) => p[0])), xmax = Math.max(...pts.map((p) => p[0]));
		return [[xmin, c0 + k * xmin], [xmax, c0 + k * xmax]];
	}

	const lineSeries = (name, data, color, area = false) => ({
		name, type: 'line', smooth: 0.3, symbolSize: 6, data, itemStyle: { color }, lineStyle: { width: 2.5, color },
		...(area ? { areaStyle: { color, opacity: 0.08 } } : {})
	});
	const barLabel = (fmt, pos = 'top') => ({ show: true, position: pos, color: '#c9c4dc', fontSize: 11, formatter: (p) => fmt(p.value) });


	// ---------------- real block
	$: rf = R(real_fiat);
	$: opt_rv = {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: rf.map((r) => r.month) },
		yAxis: [
			{ type: 'value', name: 'Volume (US$, masked)', nameLocation: 'middle', nameGap: 64 },
			{ type: 'value', name: 'Transactions (masked)', nameLocation: 'middle', nameGap: 44, splitLine: { show: false }, axisLabel: { formatter: (v) => (v >= 1000 ? v / 1000 + 'k' : v) } }
		],
		tooltip: { formatter: (p) => { const r = rf[p[0].dataIndex]; return tip([r.month, `Transactions: ${num(r.transactions)}`, `Volume: US$ ${num(r.volume_usd)}`]); } },
		series: [
			{ name: 'Transactions', type: 'bar', yAxisIndex: 1, data: rf.map((r) => r.transactions), itemStyle: { color: 'rgba(229,103,58,0.33)', borderRadius: [4, 4, 0, 0] } },
			{ ...lineSeries('Volume (US$)', rf.map((r) => r.volume_usd), IN), z: 3 }
		]
	};

	$: mx = R(real_mix);
	$: opt_mix = {
		legend: { bottom: 0, top: 'auto', left: 'center' },
		grid: { bottom: 34 },
		xAxis: { type: 'value', min: 0, max: 115, axisLabel: { formatter: '{value}%' } },
		yAxis: { type: 'category', data: mx.map((r) => r.rail), inverse: true, splitLine: { show: false } },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${num(p.value, 1)}% · ${p.seriesName}` },
		series: [
			{ name: 'Share of volume', type: 'bar', data: mx.map((r) => r.share_of_volume_pct), itemStyle: { color: IN, borderRadius: [0, 4, 4, 0] }, label: barLabel((v) => num(v, 1) + '%', 'right') },
			{ name: 'Share of revenue', type: 'bar', data: mx.map((r) => r.share_of_revenue_pct), itemStyle: { color: C.teal, borderRadius: [0, 4, 4, 0] }, label: barLabel((v) => num(v, 1) + '%', 'right') }
		]
	};
	$: maxTake = Math.max(...mx.map((r) => r.take_rate_pct), 0);
	$: opt_take = {
		legend: false,
		xAxis: { type: 'category', data: mx.map((r) => r.rail) },
		yAxis: { type: 'value', min: 0, max: niceMax(maxTake * 1.3), axisLabel: { formatter: (v) => v + '%' } },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${num(p.value, 2)}% of volume` },
		series: [{ type: 'bar', data: mx.map((r) => r.take_rate_pct), itemStyle: { color: IN, borderRadius: [4, 4, 0, 0] }, label: barLabel((v) => num(v, 2) + '%') }]
	};

	$: wd = R(real_weekday);
	$: maxWd = Math.max(...wd.map((r) => r.share_pct), 0);
	$: opt_wd = {
		legend: false,
		xAxis: { type: 'category', data: wd.map((r) => r.day) },
		yAxis: { type: 'value', min: 0, max: niceMax(maxWd * 1.3), axisLabel: { formatter: (v) => v + '%' } },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${num(p.value, 1)}% of the week's value` },
		series: [{ type: 'bar', data: wd.map((r) => ({ value: r.share_pct, itemStyle: { color: r.is_peak ? OUT : IN, borderRadius: [4, 4, 0, 0] } })), label: barLabel((v) => num(v, 1) + '%') }]
	};

	// ---------------- modeled block
	$: pStart = inputs.period?.start ?? DATASET_START;
	$: pEnd = inputs.period?.end ?? DATASET_END;
	$: dir = inputs.direction ?? 'Combined';
	$: periodLabel = `${usDate(pStart)} — ${usDate(pEnd)}`;
	$: k = R(p_kpi)[0] ?? {};
	$: kpis_main = [
		{ label: 'Total volume', value: brl0(k.volume ?? 0) },
		{ label: 'Total fees', value: brl0(k.fees ?? 0) },
		{ label: 'Average ticket', value: 'R$ ' + num(k.ticket ?? 0, 2) },
		{ label: 'Transactions', value: num(k.n ?? 0) }
	];

	$: ma = R(p_monthly_all);
	$: maMonths = [...new Set(ma.map((r) => r.month))];
	$: maIn = ma.filter((r) => r.direction === 'In');
	$: maOut = ma.filter((r) => r.direction === 'Out');
	$: md_ = R(p_monthly_dir);
	const volTip = (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: R$ ${num(s.value)}`)]);
	$: opt_vol = dir === 'Combined' ? {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: maMonths },
		yAxis: { type: 'value' },
		tooltip: { formatter: volTip },
		series: [
			lineSeries('In', maMonths.map((m) => maIn.find((r) => r.month === m)?.vol ?? null), IN, true),
			lineSeries('Out', maMonths.map((m) => maOut.find((r) => r.month === m)?.vol ?? null), OUT, true)
		]
	} : {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: md_.map((r) => r.month) },
		yAxis: { type: 'value' },
		tooltip: { formatter: volTip },
		series: [lineSeries(dir, md_.map((r) => r.vol), dir === 'In' ? IN : OUT, true)]
	};
	$: [storyIn, gIn] = seriesStory(maIn.map((r) => r.month), maIn.map((r) => r.vol), pEnd, brl0);
	$: [storyOut, gOut] = seriesStory(maOut.map((r) => r.month), maOut.map((r) => r.vol), pEnd, brl0);
	$: [storyDir] = seriesStory(md_.map((r) => r.month), md_.map((r) => r.vol), pEnd, brl0);
	$: kpis_change = [
		{ label: 'PIX In — total change', value: num(gIn) + '%', positive: gIn >= 0 },
		{ label: 'PIX Out — total change', value: num(gOut) + '%', positive: gOut >= 0 }
	];

	$: net = maMonths.map((m) => ({ month: m, net: (maIn.find((r) => r.month === m)?.vol ?? 0) - (maOut.find((r) => r.month === m)?.vol ?? 0) }));
	$: opt_net = {
		legend: false,
		xAxis: { type: 'category', data: net.map((r) => r.month) },
		yAxis: { type: 'value' },
		tooltip: { formatter: (p) => `${p[0].axisValue}<br>Net flow: R$ ${num(p[0].value)}` },
		series: [{ type: 'bar', data: net.map((r) => ({ value: r.net, itemStyle: { color: r.net >= 0 ? IN : OUT, borderRadius: r.net >= 0 ? [4, 4, 0, 0] : [0, 0, 4, 4] } })),
			markLine: { silent: true, symbol: 'none', label: { show: false }, lineStyle: { color: 'rgba(255,255,255,0.18)', type: 'solid' }, data: [{ yAxis: 0 }] } }]
	};
	$: netText = (() => {
		const [months, values] = dropPartial(net.map((r) => r.month), net.map((r) => r.net), pEnd);
		if (!values.length) return '';
		const total = values.reduce((a, v) => a + v, 0);
		let bi = 0, wi = 0;
		values.forEach((v, i) => { if (v > values[bi]) bi = i; if (v < values[wi]) wi = i; });
		const role = total >= 0 ? 'net recipient' : 'net payer';
		return `Over the period, the operation is a ${b(`${role} of R$ ${num(Math.abs(total))}`)} overall. Strongest net inflow: ${b(months[bi])} (R$ ${sgn(values[bi])}); weakest: ${b(months[wi])} (R$ ${sgn(values[wi])}).`;
	})();

	$: py = R(p_yearly);
	$: pyYears = [...new Set(py.map((r) => r.year))].sort();
	$: pyMonths = [...new Set(py.map((r) => r.month_num))].sort((a, b2) => a - b2);
	$: pyPiv = pivotYear(py, 'vol');
	$: opt_yearly = {
		title: { text: 'Monthly volume by year' },
		legend: { top: 22, right: 0 },
		xAxis: { type: 'category', data: pyMonths.map((m) => MON[m - 1]) },
		yAxis: { type: 'value' },
		tooltip: { formatter: volTip },
		series: pyYears.map((y, i) => ({ name: String(y), type: 'line', symbolSize: 7, data: pyMonths.map((m) => pyPiv[y]?.[m] ?? 0), itemStyle: { color: Object.values(C)[i % 6] }, lineStyle: { width: 2.5, color: Object.values(C)[i % 6] } }))
	};
	$: ps = R(p_yearly_same);
	$: psPiv = pivotYear(ps, 'vol');
	$: psMonths = [...new Set(ps.map((r) => r.month_num))];
	$: yoyText = pyYears.length >= 2 ? yoyStory(psPiv[pyYears[pyYears.length - 2]] ?? {}, psPiv[pyYears[pyYears.length - 1]] ?? {}, psMonths, pyYears[pyYears.length - 2], pyYears[pyYears.length - 1], brl0) + sameDaysNote(pEnd) : '';

	$: smp = R(p_sample).map((r) => [r.amount_brl, r.fee_brl]);
	$: opt_corr = {
		legend: false,
		xAxis: { type: 'value', name: 'Amount (R$)', nameLocation: 'middle', nameGap: 28, splitLine: { show: true, lineStyle: { color: 'rgba(255,255,255,0.06)' } } },
		yAxis: { type: 'value', name: 'Fee (R$)', nameLocation: 'middle', nameGap: 44 },
		grid: { bottom: 30 },
		tooltip: { trigger: 'item', formatter: (p) => `Amount: R$ ${num(p.value[0], 2)}<br>Fee: R$ ${num(p.value[1], 2)}` },
		series: [
			{ type: 'scatter', data: smp, symbolSize: 6, itemStyle: { color: IN, opacity: 0.5 } },
			{ type: 'line', data: olsLine(smp), symbol: 'none', lineStyle: { color: '#ece9f6', width: 2 }, tooltip: { show: false } }
		]
	};
	$: corrText = `Correlation (Pearson): ${k.r == null ? 'n/a' : num(k.r, 2)}`;
</script>

<SourceBanner kind="real" title={"Real data — masked"} />

<p>Aggregated from the real records of the group's crypto-payments company. Counts and dollar amounts are masked (see Home); <strong>growth rates, shares and take rates are the real ones</strong>. Values in US$. The filters further down don't apply to this block.</p>

<p><strong>How to read it.</strong> Every crypto purchase or sale starts or ends in BRL, and the BRL leg runs on one of three <strong>fiat rails</strong>: <strong>PIX</strong> (Brazil's instant payment system, 24/7), <strong>boleto</strong> (a bank slip that settles in a day or two) and <strong>ATM</strong> cash. The platform charges a fee on that leg, so its fiat revenue is simply <em>volume × take rate</em> on each rail. The block looks at how volume grew, where it runs, what each rail earns, and when in the week the money moves.</p>

<KpiGrid cards={[{"label": "Fiat volume, YoY (2025-12)", "value": "+49%", "positive": true}, {"label": "PIX share of volume (Jan–Jul 2025)", "value": "96.6%"}, {"label": "Blended take rate (Jan–Jul 2025)", "value": "1.16%"}, {"label": "Refund rate (Sep 2025)", "value": "2.5%"}]} />

<h2>Fiat volume and transactions by month</h2>

<PfChart option={opt_rv} height={360} />

<p>Two different growth modes show up. <strong>2024 grows by size</strong>: volume jumps <strong>3.0×</strong> from July to August 2024 — the same month the withdrawal ticket steps up (see Users &amp; Ticket) — while transaction counts rise steadily. <strong>2025 grows by frequency</strong>: from January to December transactions move <strong>+244%</strong> and volume <strong>+43%</strong>, so the average ticket changes by <strong>-58%</strong> — and with active users only <strong>+12%</strong>, the extra transactions come from the same people transacting more often: <strong>3.1×</strong> as many transactions per active user by year-end. Users splitting their flows into more, smaller operations is a sign of habit — the platform becoming part of routine money movement — but it's harder on unit economics, since each transaction carries roughly the same processing and support cost however small it is.</p>

<h2>Rails — where volume runs and what each earns (Jan–Jul 2025)</h2>

<div class="pf-grid2">
<PfChart option={opt_mix} height={300} title="Share of volume vs. share of revenue" />
<PfChart option={opt_take} height={300} title="Take rate by rail" />
</div>

<p>PIX carries <strong>96.6%</strong> of the volume and, even at the lowest take rate (1.13%), <strong>94%</strong> of the fiat revenue. The ordering matches what each rail typically costs to operate in Brazil: boleto (2.05%) involves bank-slip fees and slower settlement, ATM (3.17%) cash handling. Those rails earn more per dollar but move too little to matter to the total — so the blended take rate (<strong>1.16%</strong>) is effectively the PIX rate, and any pressure on PIX pricing hits nearly all fiat revenue at once.</p>

<h2>When the money moves — share of value by weekday (Sep 2025)</h2>

<PfChart option={opt_wd} height={300} />

<p>PIX runs 24/7, yet <strong>90%</strong> of the value moves Monday to Friday and <strong>Fri</strong> alone carries <strong>29%</strong> — 2.1× an even share. Money here follows business routines, not the rail's availability. Operationally, the peak day sets the BRL liquidity and the support staffing the platform needs; a weekly average would understate both. Over the same four weeks, <strong>49%</strong> of the value came in and 51% went out — close to balanced, with inflows and outflows largely offsetting each other over the month.</p>

<h2>What this data can't tell</h2>

<ul>
<li><strong>The rail mix over time.</strong> Rail shares and take rates cover Jan–Jul 2025 only.</li>
<li><strong>A typical week.</strong> The weekday pattern is four weeks of one month; a single large client can move it.</li>
<li><strong>Why the ticket fell.</strong> The 2025 ticket decline is read from monthly totals, without user-level data.</li>
<li><strong>Absolute scale.</strong> Counts and US$ amounts are masked — compare them over time, not against other sources.</li>
</ul>

<hr/>

<SourceBanner kind="synthetic" title={"Modeled activity — synthetic"} />

<p>A transaction-level PIX history generated algorithmically (Jan 2024 – Mar 2026), used for the direction, status and correlation views below. It runs in R$, the currency PIX itself settles in. The filters apply from here down.</p>

<div class="pf-filters">
<DateRange name=period title="Date range" start="2024-01-01" end="2026-03-17" />
<Dropdown name=status title="Status" defaultValue="All">
<DropdownOption value="All" />
<DropdownOption value="CONFIRMED" />
<DropdownOption value="FAILED" />
<DropdownOption value="PENDING" />
</Dropdown>
<Slider name=amount_min title="Amount from (R$)" min={20} max={60000} step={10} defaultValue={20} fmt="num0" />
<Slider name=amount_max title="Amount up to (R$)" min={20} max={60000} step={10} defaultValue={60000} fmt="num0" />
</div>

<span class="pf-period">{periodLabel}</span>

<ButtonGroup name=direction title="Direction" color="#8b5cf6">
<ButtonGroupItem valueLabel="Combined" value="Combined" default />
<ButtonGroupItem valueLabel="In" value="In" />
<ButtonGroupItem valueLabel="Out" value="Out" />
</ButtonGroup>

<KpiGrid cards={kpis_main} />

<Tabs>
<Tab label="Overview">

<h2>Volume traded by month</h2>

<p>Total PIX volume moved each month, by direction — the base trend the KPIs above roll up from.</p>

<PfChart option={opt_vol} height={380} />

{#if dir === 'Combined'}
<KpiGrid cards={kpis_change} />

<div class="pf-grid2">
<p>{@html b('PIX In') + ' ' + storyIn}</p>
<p>{@html b('PIX Out') + ' ' + storyOut}</p>
</div>
{:else}
<p>{@html b('PIX ' + dir) + ' ' + storyDir}</p>
{/if}

<h2>Net flow by month</h2>

<p>Incoming volume minus outgoing, per month — positive means the operation is a net recipient of funds that month, negative means more moved out than in.</p>

<PfChart option={opt_net} height={340} />

<p>{@html netText}</p>

</Tab>
<Tab label="Time & Yearly">

<h2>Year-over-year comparison</h2>

<PfChart option={opt_yearly} height={380} />

<p>{@html yoyText}</p>

</Tab>
<Tab label="Transactions">

<h2>High-value transactions</h2>

<DataTable data={p_high} rows=15>
<Column id=user_id />
<Column id=direction />
<Column id=amount_brl fmt="#,##0.00" />
<Column id=fee_brl fmt="#,##0.00" />
<Column id=status />
<Column id=created_at />
</DataTable>

</Tab>
<Tab label="Correlation">

<h2>Amount × Fee</h2>

<PfChart option={opt_corr} height={400} />

<p class="pf-caption">{corrText}</p>

</Tab>
</Tabs>


<section class="pf-end">
<h2>Behind this page</h2>
<p class="pf-end-source"><strong>Data:</strong> Real block: monthly aggregates, amounts masked, shares and take rates kept real. Modeled block: synthetic transactions (fixed seed).</p>
<details class="pf-details pf-sql-all"><summary>SQL queries (12) — DuckDB, run in your browser</summary>
<details class="pf-sql"><summary><code>real_fiat</code></summary><pre>select month, transactions, volume_usd from pixflow.real_fiat_monthly order by month</pre></details>
<details class="pf-sql"><summary><code>real_mix</code></summary><pre>select rail, share_of_volume_pct, take_rate_pct, share_of_revenue_pct from pixflow.real_method_mix order by ord</pre></details>
<details class="pf-sql"><summary><code>real_weekday</code></summary><pre>select day, share_pct, is_peak from pixflow.real_weekday_sep2025 order by ord</pre></details>
<details class="pf-sql"><summary><code>pf</code></summary><pre>select user_id, direction, amount_brl, fee_brl, status, created_at::timestamp as created_at
from pixflow.pix_transactions
where created_at::date between '&#36;&#123;inputs.period.start&#125;'::date and '&#36;&#123;inputs.period.end&#125;'::date
  and ('&#36;&#123;inputs.status.value&#125;' = 'All' or status = '&#36;&#123;inputs.status.value&#125;')
  and amount_brl between &#36;&#123;inputs.amount_min&#125; and &#36;&#123;inputs.amount_max&#125;</pre></details>
<details class="pf-sql"><summary><code>pd</code></summary><pre>select * from &#36;&#123;pf&#125; where '&#36;&#123;inputs.direction&#125;' = 'Combined' or direction = '&#36;&#123;inputs.direction&#125;'</pre></details>
<details class="pf-sql"><summary><code>p_kpi</code></summary><pre>select coalesce(sum(amount_brl), 0) as volume, coalesce(sum(fee_brl), 0) as fees,
       coalesce(sum(amount_brl) / nullif(count(*), 0), 0) as ticket, count(*) as n,
       corr(amount_brl, fee_brl) as r
from &#36;&#123;pd&#125;</pre></details>
<details class="pf-sql"><summary><code>p_monthly_all</code></summary><pre>select strftime(created_at, '%Y-%m') as month, direction, sum(amount_brl) as vol
from &#36;&#123;pf&#125; group by 1, 2 order by 1, 2</pre></details>
<details class="pf-sql"><summary><code>p_monthly_dir</code></summary><pre>select strftime(created_at, '%Y-%m') as month, sum(amount_brl) as vol from &#36;&#123;pd&#125; group by 1 order by 1</pre></details>
<details class="pf-sql"><summary><code>p_yearly</code></summary><pre>select month(created_at) as month_num, year(created_at) as year, sum(amount_brl) as vol
from &#36;&#123;pd&#125; group by 1, 2 order by 2, 1</pre></details>
<details class="pf-sql"><summary><code>p_yearly_same</code></summary><pre>select month(created_at) as month_num, year(created_at) as year, sum(amount_brl) as vol
from &#36;&#123;pd&#125;, (select least('&#36;&#123;inputs.period.end&#125;'::date, '2026-03-17'::date) as e) p
where not (month(created_at) = month(p.e) and day(created_at) &gt; day(p.e) and day(p.e) &lt; day(last_day(p.e)))
group by 1, 2 order by 2, 1</pre></details>
<details class="pf-sql"><summary><code>p_high</code></summary><pre>select user_id, direction, amount_brl, fee_brl, status, strftime(created_at, '%Y-%m-%d %H:%M:%S') as created_at
from &#36;&#123;pd&#125;
where amount_brl &gt; (select quantile_cont(amount_brl, 0.97) from &#36;&#123;pd&#125;)
order by amount_brl desc limit 50</pre></details>
<details class="pf-sql"><summary><code>p_sample</code></summary><pre>select amount_brl, fee_brl from &#36;&#123;pd&#125; using sample reservoir(3000 rows) repeatable (42)</pre></details>
</details>
<nav class="pf-pager">
<a href="/users-and-ticket"><span>← Previous</span><strong>Users &amp; Ticket</strong></a>
<a class="next" href="/blockchain"><span>Next →</span><strong>Blockchain</strong></a>
</nav>
<p class="pf-caption pf-foot">PixFlow Analytics · Lucas Bastos · Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python. <a href="https://github.com/lucasboliv-coder/pix-analytics-portfolio" target="_blank" rel="noopener">Source code on GitHub</a>.</p>
</section>
