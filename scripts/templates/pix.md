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
@@COMMON@@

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

@@EV:pix:5-9@@

<PfChart option={opt_rv} height={360} />

@@EV:pix:11-12@@

<div class="pf-grid2">
<PfChart option={opt_mix} height={300} title="Share of volume vs. share of revenue" />
<PfChart option={opt_take} height={300} title="Take rate by rail" />
</div>

@@EV:pix:15-16@@

<PfChart option={opt_wd} height={300} />

@@EV:pix:18-23@@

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

@@EV:pix:27-28@@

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

@@EV:pix:33-34@@

<PfChart option={opt_net} height={340} />

<p>{@html netText}</p>

</Tab>
<Tab label="Time & Yearly">

@@EV:pix:37@@

<PfChart option={opt_yearly} height={380} />

<p>{@html yoyText}</p>

</Tab>
<Tab label="Transactions">

@@EV:pix:40@@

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

@@EV:pix:42@@

<PfChart option={opt_corr} height={400} />

<p class="pf-caption">{corrText}</p>

</Tab>
</Tabs>
