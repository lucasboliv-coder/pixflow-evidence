---
title: Blockchain
sidebar_position: 4
---

```sql real_bridge
select month, volume_plot, take_rate_plot, estimated from pixflow.real_bridge_monthly order by month
```

```sql real_wf
select step, base, size, kind, label from pixflow.real_bridge_waterfall order by ord
```

```sql real_symbols
select symbol, share_pct from pixflow.real_symbol_mix
```

```sql real_split
select split, part, pct from pixflow.real_value_split
```

```sql cf
select tx_hash, type, symbol, value, tx_fee, fee_value, status, timestamp::timestamp as ts
from pixflow.chain_transactions
where timestamp::date between '${inputs.period.start}'::date and '${inputs.period.end}'::date
  and ('${inputs.symbol.value}' = 'All' or symbol = '${inputs.symbol.value}')
  and ('${inputs.type.value}' = 'All' or type = '${inputs.type.value}')
  and ('${inputs.status.value}' = 'All' or status = '${inputs.status.value}')
```

```sql c_kpi
select coalesce(sum(value), 0) as total, coalesce(sum(value) / nullif(count(*), 0), 0) as avg_value,
       coalesce(fsum(tx_fee), 0) as network_fee, coalesce(fsum(fee_value), 0) as bridge_fee, count(*) as n,
       corr(value, tx_fee) as r
from ${cf}
```

```sql c_monthly
select strftime(ts, '%Y-%m') as month, type, sum(value) as value from ${cf} group by 1, 2 order by 1, 2
```

```sql c_pix_out
select strftime(created_at::timestamp, '%Y-%m') as month, sum(amount_brl) as pix_out
from pixflow.pix_transactions
where direction = 'Out' and created_at::date between '${inputs.period.start}'::date and '${inputs.period.end}'::date
group by 1 order by 1
```

```sql c_symbol
select symbol, sum(value) as value from ${cf} group by 1 order by 2 desc
```

```sql c_yearly
select type, month(ts) as month_num, year(ts) as year, sum(value) as value from ${cf} group by 1, 2, 3 order by 1, 3, 2
```

```sql c_yearly_same
select type, month(ts) as month_num, year(ts) as year, sum(value) as value
from ${cf}, (select least('${inputs.period.end}'::date, '2026-03-17'::date) as e) p
where not (month(ts) = month(p.e) and day(ts) > day(p.e) and day(p.e) < day(last_day(p.e)))
group by 1, 2, 3 order by 1, 3, 2
```

```sql c_status
select status, count(*) as n from ${cf} group by 1 order by 2 desc
```

```sql c_by_type
select type, avg(case when status = 'FAILED' then 1 else 0 end) * 100 as fail_pct,
       sum(tx_fee) as tx_fee, sum(fee_value) as fee_value, sum(value) as value
from ${cf} group by 1
```

```sql c_sample
select value, tx_fee from ${cf} using sample reservoir(3000 rows) repeatable (42)
```

```sql c_raw
select tx_hash, type, symbol, value, tx_fee, fee_value, status, strftime(ts, '%Y-%m-%d %H:%M:%S') as timestamp
from ${cf} order by ts limit 300
```

<script>
@@COMMON@@

	const TYPE_LABEL = { BLOCKCHAIN: 'Blockchain', BRIDGE: 'Bridge' };
	const TYPE_COLOR = { BLOCKCHAIN: C.violet, BRIDGE: C.teal };

	// ---------------- real block
	$: rb = R(real_bridge);
	const bridgeChart = (rows, col, color, hover, yAxis) => ({
		legend: false,
		xAxis: { type: 'category', data: rows.map((r) => r.month) },
		yAxis,
		tooltip: { formatter: (p) => `${p[0].axisValue}<br>${hover(p[0].value)}` },
		series: [{ type: 'line', data: rows.map((r) => r[col]), symbolSize: 8, itemStyle: { color }, lineStyle: { width: 2.5, color } }]
	});
	$: opt_bvol = bridgeChart(rb, 'volume_plot', C.teal, (v) => `Volume: US$ ${num(v)}`, { type: 'value', name: 'US$ (masked)', nameLocation: 'middle', nameGap: 52, min: 0 });
	$: opt_btake = bridgeChart(rb, 'take_rate_plot', C.yellow, (v) => `Take rate: ${num(v, 2)}%`, { type: 'value', name: 'Take rate (real)', nameLocation: 'middle', nameGap: 40, min: 0, max: 1, axisLabel: { formatter: (v) => v.toFixed(1) + '%' } });

	$: wf = R(real_wf);
	const WF_COLOR = { total: C.teal, up: C.violet, down: C.orange };
	$: opt_wf = {
		legend: false,
		xAxis: { type: 'category', data: wf.map((r) => r.step) },
		yAxis: { type: 'value', min: 0 },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${wf[p.dataIndex]?.label}` },
		series: [
			{ type: 'bar', stack: 'wf', data: wf.map((r) => r.base), itemStyle: { color: 'transparent' }, tooltip: { show: false }, emphasis: { disabled: true } },
			{ type: 'bar', stack: 'wf', data: wf.map((r) => ({ value: r.size, itemStyle: { color: WF_COLOR[r.kind], borderRadius: 4 } })),
				label: { show: true, position: 'top', color: '#c9c4dc', formatter: (p) => wf[p.dataIndex]?.label } }
		]
	};

	$: sy = R(real_symbols);
	$: opt_sym = {
		legend: { bottom: 0, top: 'auto', left: 'center' },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${num(p.value, 1)}% of transactions` },
		series: [{ type: 'pie', radius: ['55%', '78%'], center: ['50%', '50%'], itemStyle: { borderColor: SURFACE, borderWidth: 2 },
			label: { color: '#c9c4dc', formatter: (p) => `${p.name} ${num(p.value, 1)}%` },
			data: sy.map((r) => ({ name: r.symbol, value: r.share_pct, itemStyle: { color: SYMBOL_COLORS[r.symbol] } })) }]
	};

	$: sp = R(real_split);
	const SPLIT_COLOR = { In: C.violet, Out: C.orange, Blockchain: C.violet, Bridge: C.teal };
	$: splits = ['Direction (blockchain)', 'Route'];
	$: opt_split = {
		legend: false,
		xAxis: { type: 'value', min: 0, max: 100, axisLabel: { formatter: '{value}%' } },
		yAxis: { type: 'category', data: splits, splitLine: { show: false } },
		tooltip: { trigger: 'item', formatter: (p) => `${p.seriesName}: ${num(p.value, 1)}% of US$ value` },
		series: sp.map((r) => ({ name: r.part, type: 'bar', stack: 'split', barWidth: '45%',
			data: splits.map((s) => (s === r.split ? r.pct : null)), itemStyle: { color: SPLIT_COLOR[r.part], borderColor: SURFACE, borderWidth: 2 },
			label: { show: r.pct >= 15, position: 'inside', color: '#ffffff', formatter: () => `${r.part} ${num(r.pct)}%` } }))
	};
	$: outShare = sp.find((r) => r.part === 'Out')?.pct ?? 0;

	// ---------------- modeled block
	$: pStart = inputs.period?.start ?? DATASET_START;
	$: pEnd = inputs.period?.end ?? DATASET_END;
	$: statusSel = inputs.status?.value ?? 'All';
	$: periodLabel = `${usDate(pStart)} — ${usDate(pEnd)}`;
	$: k = R(c_kpi)[0] ?? {};
	$: kpis_main = [
		{ label: 'Total value', value: usd0(k.total ?? 0) },
		{ label: 'Average value', value: 'US$ ' + num(k.avg_value ?? 0, 2) },
		{ label: 'Total network fee', value: 'US$ ' + num(k.network_fee ?? 0, 2) },
		{ label: 'Bridge platform fee', value: 'US$ ' + num(k.bridge_fee ?? 0, 2) },
		{ label: 'Transactions', value: num(k.n ?? 0) }
	];

	$: cm = R(c_monthly);
	$: cmMonths = [...new Set(cm.map((r) => r.month))];
	$: typesPresent = ['BLOCKCHAIN', 'BRIDGE'].filter((t) => cm.some((r) => r.type === t));
	$: opt_monthly = {
		legend: { top: 0, left: 'center' },
		xAxis: { type: 'category', data: cmMonths },
		yAxis: { type: 'value' },
		tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: US$ ${num(s.value)}`)]) },
		series: typesPresent.map((t) => lineSeries(TYPE_LABEL[t], cmMonths.map((m) => cm.find((r) => r.month === m && r.type === t)?.value ?? null), TYPE_COLOR[t], true))
	};
	$: stories = typesPresent
		.map((t) => { const rows = cm.filter((r) => r.type === t); return rows.length >= 2 ? [t, ...seriesStory(rows.map((r) => r.month), rows.map((r) => r.value), pEnd, usd0)] : null; })
		.filter(Boolean);
	$: kpis_stories = stories.map(([t, , g]) => ({ label: `${TYPE_LABEL[t]} — total change`, value: num(g) + '%', positive: g >= 0 }));
	$: bridgeShareText = (() => {
		const total = cm.reduce((a, r) => a + r.value, 0);
		if (typesPresent.length !== 2 || !total) return '';
		const share = (cm.filter((r) => r.type === 'BRIDGE').reduce((a, r) => a + r.value, 0) / total) * 100;
		const read = share < 50 ? 'most value settles directly on its native chain, with bridging as the secondary route.' : 'bridging is the main route here, ahead of direct on-chain transfers.';
		return `Bridges carry ${b(num(share) + '%')} of the value moved — ${read}`;
	})();
	$: modelLinkText = (() => {
		const chainM = {};
		cm.forEach((r) => { chainM[r.month] = (chainM[r.month] ?? 0) + r.value; });
		const cutM = cutoffOf(pEnd).slice(0, 7);
		const pairs = R(c_pix_out).filter((r) => r.month in chainM && !(isPartial(pEnd) && r.month === cutM)).map((r) => [chainM[r.month], r.pix_out]);
		if (!['All', 'CONFIRMED'].includes(statusSel) || pairs.length < 6) return '';
		const r = pearson(pairs.map((p) => p[0]), pairs.map((p) => p[1]));
		const strength = r >= 0.7 ? 'closely' : r >= 0.4 ? 'loosely' : 'barely';
		return `${b('Model link:')} modeled on-chain volume tracks ${b(strength)} with PIX Out withdrawals (correlation ${b(num(r, 2))} over ${pairs.length} months). That's by design — the model assumes BRL leaving through PIX lands on-chain, which the real outbound share above (${num(outShare)}% of direct-transfer value) is consistent with.`;
	})();

	$: cs = R(c_symbol);
	$: opt_symbol = {
		legend: false,
		xAxis: { type: 'category', data: cs.map((r) => r.symbol), name: 'Symbol', nameLocation: 'middle', nameGap: 26 },
		yAxis: { type: 'value', name: 'Value (US$)', nameLocation: 'middle', nameGap: 60 },
		grid: { bottom: 26 },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: US$ ${num(p.value)}` },
		series: [{ type: 'bar', data: cs.map((r) => ({ value: r.value, itemStyle: { color: SYMBOL_COLORS[r.symbol], borderRadius: [4, 4, 0, 0] } })) }]
	};
	$: symbolText = (() => {
		const total = cs.reduce((a, r) => a + r.value, 0);
		if (cs.length < 3 || !total) return '';
		const sh = cs.map((r) => [r.symbol, (r.value / total) * 100]);
		const [top, second, small] = [sh[0], sh[1], sh[sh.length - 1]];
		return `${b(top[0])} leads with ${b(num(top[1]) + '%')} of the value, and together with ${b(second[0])} the top two account for ${b(num(top[1] + second[1]) + '%')}. ${b(small[0])} is the smallest slice at ${num(small[1])}%.`;
	})();

	$: cy = R(c_yearly);
	$: cys = R(c_yearly_same);
	$: yoyBlocks = ['BLOCKCHAIN', 'BRIDGE'].filter((t) => cy.some((r) => r.type === t)).map((t) => {
		const piv = pivotYear(cy.filter((r) => r.type === t), 'value');
		const years = Object.keys(piv).map(Number).sort();
		const opt = {
			title: { text: `${TYPE_LABEL[t]} — monthly value by year` },
			legend: { top: 22, right: 0 },
			xAxis: { type: 'category', data: MON },
			yAxis: { type: 'value' },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: US$ ${num(s.value)}`)]) },
			series: years.map((y, i) => ({ name: String(y), type: 'line', symbolSize: 7, data: MON.map((_, m) => piv[y]?.[m + 1] ?? 0), itemStyle: { color: Object.values(C)[i % 6] }, lineStyle: { width: 2.5, color: Object.values(C)[i % 6] } }))
		};
		let text = '';
		if (years.length >= 2) {
			const yPrev = years[years.length - 2], yCurr = years[years.length - 1];
			const same = pivotYear(cys.filter((r) => r.type === t), 'value');
			const cutYear = parseD(cutoffOf(pEnd)).y;
			let note = sameDaysNote(pEnd, years.includes(cutYear));
			const curr = same[yCurr] ?? {}, prev = same[yPrev] ?? {};
			const covered = Object.keys(curr).map(Number).filter((m) => curr[m] > 0).sort((a, b2) => a - b2);
			if (covered.length && covered[covered.length - 1] < 12) {
				const f = MON[covered[0] - 1], l = MON[covered[covered.length - 1] - 1];
				note = ` Same months only: ${f === l ? f : f + '–' + l} of each year.` + note;
			}
			const currSum = Object.values(curr).reduce((a, v) => a + v, 0);
			const prevCovered = covered.reduce((a, m) => a + (prev[m] ?? 0), 0);
			if (currSum && prevCovered) text = `${b(TYPE_LABEL[t] + ':')} ` + yoyStory(prev, curr, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], yPrev, yCurr, usd0) + note;
		}
		return { t, opt, text };
	});

	$: st = R(c_status);
	$: opt_status = {
		legend: { bottom: 0, top: 'auto', left: 'center' },
		tooltip: { trigger: 'item', formatter: (p) => `${p.name}: ${num(p.value)} (${num(p.percent, 1)}%)` },
		series: [{ type: 'pie', radius: ['55%', '78%'], itemStyle: { borderColor: SURFACE, borderWidth: 2 },
			label: { color: '#c9c4dc', formatter: (p) => `${num(p.percent, 1)}%` },
			data: st.map((r) => ({ name: r.status, value: r.n, itemStyle: { color: STATUS[r.status] } })) }]
	};
	$: smp = R(c_sample).map((r) => [r.value, r.tx_fee]);
	$: opt_corr = {
		legend: false,
		xAxis: { type: 'value', name: 'Value (US$)', nameLocation: 'middle', nameGap: 28, splitLine: { show: true, lineStyle: { color: 'rgba(255,255,255,0.06)' } } },
		yAxis: { type: 'value', name: 'Fee (US$)', nameLocation: 'middle', nameGap: 40 },
		grid: { bottom: 30 },
		tooltip: { trigger: 'item', formatter: (p) => `Value: US$ ${num(p.value[0], 2)}<br>Fee: US$ ${num(p.value[1], 3)}` },
		series: [
			{ type: 'scatter', data: smp, symbolSize: 6, itemStyle: { color: C.violet, opacity: 0.5 } },
			{ type: 'line', data: olsLine(smp), symbol: 'none', lineStyle: { color: '#ece9f6', width: 2 }, tooltip: { show: false } }
		]
	};
	$: bt = Object.fromEntries(R(c_by_type).map((r) => [r.type, r]));
	$: statusText = (() => {
		if (statusSel !== 'All') return `The filter is set to ${b(statusSel)} only, so the status split above is a single slice — set Status back to <em>All</em> to compare success and failure rates.`;
		const n = (k.n ?? 0);
		if (!n) return '';
		const share = (s) => ((st.find((r) => r.status === s)?.n ?? 0) / n) * 100;
		let line = `${b(num(share('CONFIRMED'), 1) + '%')} of transactions confirm; ${num(share('PENDING'), 1)}% are still pending and ${b(num(share('FAILED'), 1) + '%')} failed.`;
		const types = Object.keys(bt);
		if (types.length === 2) {
			const [hi, lo] = types.sort((a, b2) => bt[b2].fail_pct - bt[a].fail_pct);
			if (bt[hi].fail_pct - bt[lo].fail_pct < 0.5) line += ` Failures run ${num(bt[hi].fail_pct, 1)}% on ${TYPE_LABEL[hi].toLowerCase()} vs. ${num(bt[lo].fail_pct, 1)}% on ${TYPE_LABEL[lo].toLowerCase()} — close enough that the route isn't what drives failures.`;
			else line += ` Failures concentrate on ${b(TYPE_LABEL[hi].toLowerCase())} (${num(bt[hi].fail_pct, 1)}% vs. ${num(bt[lo].fail_pct, 1)}%).`;
		}
		return line;
	})();
	$: feeText = (() => {
		if ((k.n ?? 0) < 2 || !k.total) return '';
		let line = `In the modeled data, network fees scale with the amount moved (correlation ${b(num(k.r, 2))}) — a percentage of value rather than a flat charge.`;
		const ch = bt.BLOCKCHAIN, br = bt.BRIDGE;
		if (ch?.value && br?.value) {
			const cr = (ch.tx_fee / ch.value) * 100, brr = ((br.tx_fee + br.fee_value) / br.value) * 100;
			line += ` A modeled direct transfer costs about ${b(num(cr, 2) + '%')} of value; a bridge adds its own fee on top (drawn from the real take-rate range above), bringing the all-in cost to ${b(num(brr, 2) + '%')} — roughly ${b(num(brr / cr, 1) + '×')} as expensive per unit moved.`;
		}
		return line;
	})();
</script>

@@EV:chain:6-10@@

<div class="pf-grid2">
<PfChart option={opt_bvol} height={320} title="Bridge volume (US$, masked)" />
<PfChart option={opt_btake} height={320} title="Bridge take rate (real)" />
</div>

@@EV:chain:13-15@@

<div class="pf-grid32">
<PfChart option={opt_wf} height={340} title="Bridge revenue, 2025-12 = 100" />
<div>

@@EVF:chain:17@@

</div>
</div>

@@EV:chain:18-19@@

<div class="pf-grid2">
<PfChart option={opt_sym} height={320} title="Transactions by symbol" />
<PfChart option={opt_split} height={320} title="Share of US$ value" />
</div>

@@EV:chain:22-29@@

<div class="pf-filters">
<Dropdown name=symbol title="Symbol" defaultValue="All">
<DropdownOption value="All" />
<DropdownOption value="BTC" />
<DropdownOption value="PFT" />
<DropdownOption value="USDT" />
</Dropdown>
<Dropdown name=type title="Type" defaultValue="All">
<DropdownOption value="All" />
<DropdownOption value="BLOCKCHAIN" />
<DropdownOption value="BRIDGE" />
</Dropdown>
<Dropdown name=status title="Status" defaultValue="All">
<DropdownOption value="All" />
<DropdownOption value="CONFIRMED" />
<DropdownOption value="FAILED" />
<DropdownOption value="PENDING" />
</Dropdown>
<DateRange name=period title="Date range" start="2024-01-01" end="2026-03-17" />
</div>

<span class="pf-period">{periodLabel}</span>

<KpiGrid cards={kpis_main} />

<Tabs>
<Tab label="Overview">

@@EV:chain:32-33@@

<PfChart option={opt_monthly} height={380} />

{#if stories.length}
<KpiGrid cards={kpis_stories} />

<div class="pf-gridn" style="--cols:{stories.length}">
{#each stories as s}
<p>{@html b(TYPE_LABEL[s[0]]) + ' ' + s[1]}</p>
{/each}
</div>
{/if}

{#if bridgeShareText}<p>{@html bridgeShareText}</p>{/if}

{#if modelLinkText}<p>{@html modelLinkText}</p>{/if}

@@EV:chain:40@@

<PfChart option={opt_symbol} height={320} />

{#if symbolText}<p>{@html symbolText}</p>{/if}

</Tab>
<Tab label="Year-over-Year">

@@EV:chain:43@@

{#each yoyBlocks as y}
<PfChart option={y.opt} height={340} />

{#if y.text}<p>{@html y.text}</p>{/if}
{/each}

</Tab>
<Tab label="Status & Correlation">

<div class="pf-grid2">
<div>

@@EVF:chain:48@@

<PfChart option={opt_status} height={320} />

</div>
<div>

@@EVF:chain:50@@

<PfChart option={opt_corr} height={320} />

</div>
</div>

@@EV:chain:52@@

{#if statusText}<p>{@html statusText}</p>{/if}

{#if feeText}<p>{@html feeText}</p>{/if}

</Tab>
<Tab label="Data">

@@EV:chain:55@@

<DataTable data={c_raw} rows=15>
<Column id=tx_hash />
<Column id=type />
<Column id=symbol />
<Column id=value fmt="#,##0.00" />
<Column id=tx_fee fmt="#,##0.000" />
<Column id=fee_value fmt="#,##0.000" />
<Column id=status />
<Column id=timestamp />
</DataTable>

</Tab>
</Tabs>
