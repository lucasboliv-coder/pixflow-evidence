---
title: Users & Ticket
sidebar_position: 2
---

```sql real_users
select month, active_users, yoy_pct from pixflow.real_users_monthly order by month
```

```sql real_funnel
select month, new_users, kyc_completed, kyc_rate_pct from pixflow.real_funnel_2025 order by month
```

```sql real_ticket
select month, ticket_in_usd, ticket_out_usd from pixflow.real_fiat_monthly order by month
```

```sql pix_f
select user_id, direction, amount_brl, fee_brl, status, created_at::timestamp as created_at
from pixflow.pix_transactions
where created_at::date between '${inputs.period.start}'::date and '${inputs.period.end}'::date
```

```sql u_kpi
select count(distinct case when direction = 'In' then user_id end) as active_in,
       count(distinct case when direction = 'Out' then user_id end) as active_out,
       count(distinct user_id) as active_total,
       coalesce(sum(amount_brl) / nullif(count(*), 0), 0) as ticket
from ${pix_f}
```

```sql u_monthly
select strftime(created_at, '%Y-%m') as month, direction,
       count(distinct user_id) as users, avg(amount_brl) as avg_ticket, count(*) as n, sum(amount_brl) as vol
from ${pix_f} group by 1, 2 order by 1, 2
```

```sql u_yoy
select month(created_at) as month_num, year(created_at) as year, count(distinct user_id) as users
from ${pix_f} group by 1, 2 order by 2, 1
```

```sql u_yoy_same
select month(created_at) as month_num, year(created_at) as year, count(distinct user_id) as users
from ${pix_f}, (select least('${inputs.period.end}'::date, '2026-03-17'::date) as e) p
where not (month(created_at) = month(p.e) and day(created_at) > day(p.e) and day(p.e) < day(last_day(p.e)))
group by 1, 2 order by 2, 1
```

```sql u_ticket_pooled
select direction, sum(amount_brl) / count(*) as ticket from ${pix_f} group by 1
```

```sql u_meta
select unique_wallets from pixflow.meta
```

```sql u_raw_in
select user_id, direction, amount_brl, fee_brl, status, strftime(created_at, '%Y-%m-%d %H:%M:%S') as created_at
from ${pix_f} where direction = 'In' order by created_at limit 200
```

```sql u_raw_out
select user_id, direction, amount_brl, fee_brl, status, strftime(created_at, '%Y-%m-%d %H:%M:%S') as created_at
from ${pix_f} where direction = 'Out' order by created_at limit 200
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


	// ---------------- real block charts
	$: ru = R(real_users);
	$: opt_active = {
		legend: false,
		xAxis: { type: 'category', data: ru.map((r) => r.month), boundaryGap: false },
		yAxis: { type: 'value' },
		tooltip: { formatter: (p) => { const r = ru[p[0].dataIndex]; return tip([r.month, `Active users: ${num(r.active_users)}`, `YoY: ${r.yoy_pct == null ? '—' : sgn(r.yoy_pct) + '%'}`]); } },
		series: [lineSeries('Active users', ru.map((r) => r.active_users), IN, true)]
	};

	$: rf = R(real_funnel);
	$: opt_funnel = {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: rf.map((r) => r.month) },
		yAxis: [{ type: 'value' }, { type: 'value', min: 0, max: 30, interval: 5, splitLine: { show: false }, axisLabel: { formatter: '{value}%' } }],
		tooltip: { formatter: (p) => { const r = rf[p[0].dataIndex]; return tip([r.month, `Sign-ups: ${num(r.new_users)}`, `KYC completed: ${num(r.kyc_completed)}`, `KYC ÷ sign-ups: ${num(r.kyc_rate_pct, 1)}%`]); } },
		series: [
			{ name: 'New sign-ups', type: 'bar', barGap: '-100%', barWidth: '55%', data: rf.map((r) => r.new_users), itemStyle: { color: 'rgba(139,92,246,0.40)', borderRadius: [4, 4, 0, 0] } },
			{ name: 'KYC completed', type: 'bar', barWidth: '55%', data: rf.map((r) => r.kyc_completed), itemStyle: { color: IN, borderRadius: [4, 4, 0, 0] } },
			{ name: 'KYC ÷ sign-ups (%)', type: 'line', yAxisIndex: 1, data: rf.map((r) => r.kyc_rate_pct), symbolSize: 8, itemStyle: { color: C.yellow }, lineStyle: { color: C.yellow, width: 2, type: 'dotted' } }
		]
	};

	$: rt = R(real_ticket);
	$: opt_ticket = {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: rt.map((r) => r.month) },
		yAxis: { type: 'value', name: 'US$ (masked)', nameLocation: 'middle', nameGap: 52 },
		tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: US$ ${num(s.value)}`)]) },
		series: [lineSeries('In (BRL deposits)', rt.map((r) => r.ticket_in_usd), IN), lineSeries('Out (BRL withdrawals)', rt.map((r) => r.ticket_out_usd), OUT)]
	};

	// ---------------- modeled block (reacts to the period filter)
	$: pStart = inputs.period?.start ?? DATASET_START;
	$: pEnd = inputs.period?.end ?? DATASET_END;
	$: k = R(u_kpi)[0] ?? {};
	$: um = R(u_monthly);
	$: mIn = um.filter((r) => r.direction === 'In');
	$: mOut = um.filter((r) => r.direction === 'Out');
	$: months = [...new Set(um.map((r) => r.month))];
	const byMonth = (rows, col) => Object.fromEntries(rows.map((r) => [r.month, r[col]]));
	const growthHover = (rows) => rows.map((r, i) => (i === 0 || !rows[i - 1].users ? 0 : (r.users / rows[i - 1].users - 1) * 100));

	$: opt_trend = {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: months },
		yAxis: { type: 'value' },
		tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => { const rows = s.seriesName === 'PIX In' ? mIn : mOut; const g = growthHover(rows)[rows.findIndex((r) => r.month === s.axisValue)] ?? 0; return `${s.marker}${s.seriesName}: ${num(s.value)} active users · MoM ${sgn(g, 1)}%`; })]) },
		series: [
			lineSeries('PIX In', months.map((m) => byMonth(mIn, 'users')[m] ?? null), IN),
			lineSeries('PIX Out', months.map((m) => byMonth(mOut, 'users')[m] ?? null), OUT)
		]
	};
	$: [storyIn, gIn] = seriesStory(mIn.map((r) => r.month), mIn.map((r) => r.users), pEnd, null, 'active users');
	$: [storyOut, gOut] = seriesStory(mOut.map((r) => r.month), mOut.map((r) => r.users), pEnd, null, 'active users');
	$: faster = gIn >= gOut ? 'In' : 'Out';
	$: slower = faster === 'In' ? 'Out' : 'In';

	$: yy = R(u_yoy);
	$: years = [...new Set(yy.map((r) => r.year))].sort();
	$: yPrev = years[years.length - 2];
	$: yCurr = years[years.length - 1];
	$: yPiv = pivotYear(yy, 'users');
	$: monthsPresent = [...new Set(yy.map((r) => r.month_num))].sort((a, b2) => a - b2);
	$: opt_yoy = years.length >= 2 ? {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: monthsPresent.map((m) => MON[m - 1]) },
		yAxis: { type: 'value' },
		tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: ${num(s.value)}`)]) },
		series: [
			{ name: String(yPrev), type: 'bar', data: monthsPresent.map((m) => yPiv[yPrev]?.[m] ?? 0), itemStyle: { color: MUTED, borderRadius: [4, 4, 0, 0] } },
			{ name: String(yCurr), type: 'bar', data: monthsPresent.map((m) => yPiv[yCurr]?.[m] ?? 0), itemStyle: { color: IN, borderRadius: [4, 4, 0, 0] } }
		]
	} : null;
	$: ys = R(u_yoy_same);
	$: ysPiv = pivotYear(ys, 'users');
	$: ysMonths = [...new Set(ys.map((r) => r.month_num))];
	$: yoyText = years.length >= 2 ? yoyStory(ysPiv[yPrev] ?? {}, ysPiv[yCurr] ?? {}, ysMonths, yPrev, yCurr, (v) => num(v)) + sameDaysNote(pEnd) : '';

	$: opt_tk = {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: months },
		yAxis: { type: 'value' },
		tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => { const r = (s.seriesName === 'PIX In' ? mIn : mOut).find((x) => x.month === s.axisValue); return r ? `${s.marker}${s.seriesName}: avg R$ ${num(r.avg_ticket, 2)} · ${num(r.n)} tx · R$ ${num(r.vol)}` : ''; })]) },
		series: [
			lineSeries('PIX In', months.map((m) => byMonth(mIn, 'avg_ticket')[m] ?? null), IN),
			lineSeries('PIX Out', months.map((m) => byMonth(mOut, 'avg_ticket')[m] ?? null), OUT)
		]
	};
	$: tp = Object.fromEntries(R(u_ticket_pooled).map((r) => [r.direction, r.ticket]));
	$: avgIn = tp.In ?? 0;
	$: avgOut = tp.Out ?? 0;
	$: higher = avgIn >= avgOut ? 'In' : 'Out';
	$: lower = higher === 'In' ? 'Out' : 'In';
	$: diffPct = Math.min(avgIn, avgOut) ? (Math.abs(avgIn - avgOut) / Math.min(avgIn, avgOut)) * 100 : 0;
	$: wallets = R(u_meta)[0]?.unique_wallets ?? 0;
	$: periodLabel = `${usDate(pStart)} — ${usDate(pEnd)}`;
	$: kpis_main = [
		{ label: 'Active — PIX In', value: num(k.active_in ?? 0) },
		{ label: 'Active — PIX Out', value: num(k.active_out ?? 0) },
		{ label: 'Unique users (total)', value: num(k.active_total ?? 0) },
		{ label: 'Average ticket', value: 'R$ ' + num(k.ticket ?? 0, 2) }
	];
	$: kpis_growth = [
		{ label: 'PIX In — total growth', value: num(gIn) + '%', positive: gIn >= 0 },
		{ label: 'PIX Out — total growth', value: num(gOut) + '%', positive: gOut >= 0 }
	];
	$: takeaway = `${b('Takeaway:')} both directions move the same way over the period, but ${b('PIX ' + faster)} grows faster (${num(faster === 'In' ? gIn : gOut)}% vs. ${num(faster === 'In' ? gOut : gIn)}% for PIX ${slower}).`;
	$: ticketText = `Across the period, the average PIX ${b(higher)} ticket (R$ ${num(Math.max(avgIn, avgOut), 2)}) runs ${b(num(diffPct) + '% higher')} than PIX ${b(lower)} (R$ ${num(Math.min(avgIn, avgOut), 2)}).`;
	$: kpis_data = [
		{ label: 'Unique wallets', value: num(wallets) },
		{ label: 'Analyzed period', value: `${usDate(pStart)} – ${usDate(pEnd)}` }
	];
</script>


<SourceBanner kind="real" title={"Real data — masked"} />

<p>Aggregated from the real records of the group's crypto-payments company. Counts and dollar amounts are masked (see Home); <strong>growth rates, conversion rates and ratios are the real ones</strong>. Values in US$. The filters further down don't apply to this block.</p>

<p><strong>How to read it.</strong> A user moves through three stages: <strong>sign-up</strong> (acquisition), <strong>KYC</strong> — identity verification, required before moving money (activation) — and <strong>transacting</strong> in a given month (an <em>active user</em>, the engagement metric). Growth that only shows up in sign-ups is marketing; growth that reaches active users is product. The block follows users down that path, then looks at how much each of them moves.</p>

<KpiGrid cards={[{"label": "Active users, YoY (2025-12)", "value": "+49%", "positive": true}, {"label": "Active users, 2024 → 2025", "value": "3.7×"}, {"label": "KYC completed ÷ sign-ups (Jan–Jul 2025)", "value": "16.7%"}, {"label": "Out ÷ in ticket (2025-12)", "value": "10.0×"}]} />

<h2>Active users by month</h2>

<PfChart option={opt_active} height={340} />

<p>2024 is a build-up year: active users grow <strong>2.5×</strong> from January to December. 2025 opens with a step up and then <strong>flattens</strong> — it peaks in <strong>2025-08</strong> and ends the year -12% off that peak. The year-over-year rate tells the same story from another angle: <strong>+230%</strong> in Jan 2025, <strong>+49%</strong> by 2025-12. The base is still growing, but decelerating — the typical S-curve of a product that has captured its early, easy-to-reach users and now needs a new channel or segment to keep compounding.</p>

<h2>Sign-up → KYC — Jan to Jul 2025</h2>

<PfChart option={opt_funnel} height={360} />

<p>January and February bring <strong>3.0×</strong> the sign-ups of the months that follow — but only <strong>14%</strong> of them complete KYC, against <strong>20%</strong> from March on. That's the classic signature of a volume push: the extra sign-ups are lower-intent, so the funnel widens at the top and leaks more below: 3.0× the sign-ups at 14% instead of 20% yields about <strong>2.0×</strong> the verified users, not 3.0×. The lesson for any acquisition budget is to judge a channel by <strong>cost per verified user</strong>, not cost per sign-up. After the spike, conversion settles in a stable ~19–24% band.</p>

<h2>Average ticket — money in vs. money out</h2>

<PfChart option={opt_ticket} height={340} />

<p>Until mid-2024 the two tickets sit close together (out ÷ in averages <strong>1.3×</strong>). In <strong>August 2024</strong> the withdrawal ticket steps up <strong>5.3×</strong> in a single month and never comes back down: from then on a withdrawal averages <strong>4.4×</strong> a deposit. Deposits stay small and frequent; withdrawals turn large and lumpy. A step change this sharp usually means a <strong>new kind of user</strong> rather than existing users changing habits — for example higher-balance clients who sell crypto in large blocks. That's a hypothesis the monthly totals can't confirm, but the implication holds either way: larger, lumpier withdrawals now set how much BRL the platform must keep on hand, so liquidity planning has to cover the size of the biggest days, not just the monthly average.</p>

<h2>What this data can't tell</h2>

<ul>
<li><strong>Cohorts.</strong> KYC completed in a month isn't only that month's sign-ups — users verify later — so the KYC rate is a period ratio, not a true cohort conversion.</li>
<li><strong>Retention.</strong> Monthly active counts can't separate new users from returning ones.</li>
<li><strong>Who the large tickets are.</strong> The out-ticket break is read from averages; there's no user-level data behind it here.</li>
<li><strong>Absolute scale.</strong> Counts and US$ amounts are masked — compare them over time, not against other sources.</li>
</ul>

<hr/>

<SourceBanner kind="synthetic" title={"Modeled activity — synthetic"} />

<p>A transaction-level history generated algorithmically (Jan 2024 – Mar 2026), used for the cohort-style views below that monthly real totals can't support. The filters apply from here down.</p>

<div class="pf-filters">
<DateRange name=period title="Period (created_at)" start="2024-01-01" end="2026-03-17" />
</div>

<span class="pf-period">{periodLabel}</span>

<KpiGrid cards={kpis_main} />

<Tabs>
<Tab label="Monthly Trend">

<h2>Active users by month — PIX In vs PIX Out</h2>

<PfChart option={opt_trend} height={380} />

<h2>What the trend shows</h2>

<KpiGrid cards={kpis_growth} />

<div class="pf-grid2">
<p><strong>PIX In</strong> {storyIn}</p>
<p><strong>PIX Out</strong> {storyOut}</p>
</div>

<p>{@html takeaway}</p>

</Tab>
<Tab label="Year-over-Year">

<h2>Year-over-year comparison — active users</h2>

{#if opt_yoy}
<PfChart option={opt_yoy} height={360} />

<p>{@html yoyText}</p>
{:else}
<PfCallout>More than one year in the selected period is needed to compare.</PfCallout>
{/if}

</Tab>
<Tab label="Avg Ticket">

<h2>Average ticket by month — PIX In vs PIX Out</h2>

<PfChart option={opt_tk} height={380} />

<p>{@html ticketText}</p>

</Tab>
<Tab label="Data">

<h2>General data</h2>

<KpiGrid cards={kpis_data} />

<h2>Raw data (sample)</h2>

<details class="pf-details"><summary>Active users — In</summary>

<DataTable data={u_raw_in} rows=10 />

</details>

<details class="pf-details"><summary>Active users — Out</summary>

<DataTable data={u_raw_out} rows=10 />

</details>

</Tab>
</Tabs>


<section class="pf-end">
<h2>Behind this page</h2>
<p class="pf-end-source"><strong>Data:</strong> Real block: monthly aggregates, counts masked, rates kept real. Modeled block: synthetic transactions (fixed seed).</p>
<details class="pf-details pf-sql-all"><summary>SQL queries (12) — DuckDB, run in your browser</summary>
<details class="pf-sql"><summary><code>real_users</code></summary><pre>select month, active_users, yoy_pct from pixflow.real_users_monthly order by month</pre></details>
<details class="pf-sql"><summary><code>real_funnel</code></summary><pre>select month, new_users, kyc_completed, kyc_rate_pct from pixflow.real_funnel_2025 order by month</pre></details>
<details class="pf-sql"><summary><code>real_ticket</code></summary><pre>select month, ticket_in_usd, ticket_out_usd from pixflow.real_fiat_monthly order by month</pre></details>
<details class="pf-sql"><summary><code>pix_f</code></summary><pre>select user_id, direction, amount_brl, fee_brl, status, created_at::timestamp as created_at
from pixflow.pix_transactions
where created_at::date between '&#36;&#123;inputs.period.start&#125;'::date and '&#36;&#123;inputs.period.end&#125;'::date</pre></details>
<details class="pf-sql"><summary><code>u_kpi</code></summary><pre>select count(distinct case when direction = 'In' then user_id end) as active_in,
       count(distinct case when direction = 'Out' then user_id end) as active_out,
       count(distinct user_id) as active_total,
       coalesce(sum(amount_brl) / nullif(count(*), 0), 0) as ticket
from &#36;&#123;pix_f&#125;</pre></details>
<details class="pf-sql"><summary><code>u_monthly</code></summary><pre>select strftime(created_at, '%Y-%m') as month, direction,
       count(distinct user_id) as users, avg(amount_brl) as avg_ticket, count(*) as n, sum(amount_brl) as vol
from &#36;&#123;pix_f&#125; group by 1, 2 order by 1, 2</pre></details>
<details class="pf-sql"><summary><code>u_yoy</code></summary><pre>select month(created_at) as month_num, year(created_at) as year, count(distinct user_id) as users
from &#36;&#123;pix_f&#125; group by 1, 2 order by 2, 1</pre></details>
<details class="pf-sql"><summary><code>u_yoy_same</code></summary><pre>select month(created_at) as month_num, year(created_at) as year, count(distinct user_id) as users
from &#36;&#123;pix_f&#125;, (select least('&#36;&#123;inputs.period.end&#125;'::date, '2026-03-17'::date) as e) p
where not (month(created_at) = month(p.e) and day(created_at) &gt; day(p.e) and day(p.e) &lt; day(last_day(p.e)))
group by 1, 2 order by 2, 1</pre></details>
<details class="pf-sql"><summary><code>u_ticket_pooled</code></summary><pre>select direction, sum(amount_brl) / count(*) as ticket from &#36;&#123;pix_f&#125; group by 1</pre></details>
<details class="pf-sql"><summary><code>u_meta</code></summary><pre>select unique_wallets from pixflow.meta</pre></details>
<details class="pf-sql"><summary><code>u_raw_in</code></summary><pre>select user_id, direction, amount_brl, fee_brl, status, strftime(created_at, '%Y-%m-%d %H:%M:%S') as created_at
from &#36;&#123;pix_f&#125; where direction = 'In' order by created_at limit 200</pre></details>
<details class="pf-sql"><summary><code>u_raw_out</code></summary><pre>select user_id, direction, amount_brl, fee_brl, status, strftime(created_at, '%Y-%m-%d %H:%M:%S') as created_at
from &#36;&#123;pix_f&#125; where direction = 'Out' order by created_at limit 200</pre></details>
</details>
<nav class="pf-pager">
<a href="/"><span>← Previous</span><strong>Home</strong></a>
<a class="next" href="/pix-traded"><span>Next →</span><strong>PIX Traded</strong></a>
</nav>
<p class="pf-caption pf-foot">PixFlow Analytics · Lucas Bastos · Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python. <a href="https://github.com/lucasboliv-coder/pix-analytics-portfolio" target="_blank" rel="noopener">Source code on GitHub</a>.</p>
</section>
