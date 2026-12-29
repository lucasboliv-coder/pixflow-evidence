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
@@COMMON@@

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


@@EV:users:3-6@@

@@EV:users:7@@

<PfChart option={opt_active} height={340} />

@@EV:users:9-10@@

<PfChart option={opt_funnel} height={360} />

@@EV:users:12-13@@

<PfChart option={opt_ticket} height={340} />

@@EV:users:15-17@@

<hr/>

@@EV:users:19-20@@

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
