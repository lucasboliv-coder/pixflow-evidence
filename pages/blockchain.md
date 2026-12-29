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

<SourceBanner kind="real" title={"Real data — masked"} />

<p>Aggregated from the real transaction records of the group's crypto-payments company. Volumes and counts are masked (see Home); <strong>percentages are the real ones</strong>. Values in US$ (USDT). The filters further down don't apply to this block.</p>

<p><strong>How the flow works.</strong> A user funds the account in BRL (via PIX), buys crypto, and then either keeps it on the platform or sends it out. Sending out takes one of two routes: a <strong>direct blockchain transfer</strong> on the asset's own network, or a <strong>bridge</strong>, which moves the asset to a different network first — one extra hop, and the platform charges for it. Money also runs the other way: users send crypto <em>in</em> to sell it for BRL. In industry terms the platform is both an <strong>on-ramp</strong> (fiat → crypto) and an <strong>off-ramp</strong> (crypto → fiat); the on-chain data below shows which side dominates, what the bridge earns per dollar moved, and how reliably both routes settle.</p>

<KpiGrid cards={[{"label": "Bridge take rate (volume-weighted)", "value": "0.52%"}, {"label": "Bridge share of on-chain US$", "value": "8.2%"}, {"label": "Success rate — blockchain", "value": "99.4%"}, {"label": "Success rate — bridge", "value": "97.7%"}]} />

<h2>Bridge — monthly volume and take rate</h2>

<div class="pf-grid2">
<PfChart option={opt_bvol} height={320} title="Bridge volume (US$, masked)" />
<PfChart option={opt_btake} height={320} title="Bridge take rate (real)" />
</div>

<p>In Jan–Jul 2025, bridge volume peaks in <strong>2025-03</strong>. By Dec 2025–Jan 2026 the average month runs <strong>+205%</strong> against the Jan–Jul 2025 average. The take rate ranges from <strong>0.31%</strong> (2025-07) to <strong>0.76%</strong> (2025-02) — <strong>0.52%</strong> weighted by volume.</p>

<p class="pf-caption">Aug, Sep, Nov 2025 come from the gap rule used across the app — volume takes the higher of the real-month median and the constant-growth path between the neighboring months (capped between them); the take rate takes the real-month median — checked against internal records. The figures in the text use the months with a direct record.</p>

<h2>Unit economics — what moves bridge revenue</h2>

<div class="pf-grid32">
<PfChart option={opt_wf} height={340} title="Bridge revenue, 2025-12 = 100" />
<div>

<KpiGrid cards={[{"label": "Revenue per US$ 1,000 bridged", "value": "US$ 5.17"}, {"label": "Revenue change, 2025-12 → 2026-01", "value": "-17%", "positive": false}]} />

</div>
</div>

<p>Bridge revenue is volume × take rate — at the weighted rate, <strong>US$ 5.17 for every US$ 1,000 bridged</strong>. That identity lets a month-over-month change be split exactly: from 2025-12 to 2026-01, lower volume alone would have moved revenue <strong>-44%</strong>, and the higher rate added <strong>+26</strong> points back, for <strong>-17%</strong> in total. Volume, not the rate, drove most of the change — though monthly totals can't say whether the rate moved because pricing changed or because the mix shifted toward routes or sizes that carry higher fees.</p>

<h2>On-chain snapshot — 2025-12 to 2026-01</h2>

<div class="pf-grid2">
<PfChart option={opt_sym} height={320} title="Transactions by symbol" />
<PfChart option={opt_split} height={320} title="Share of US$ value" />
</div>

<p><strong>Concentration.</strong> USDT carries <strong>88%</strong> of transfers, the group's own token (PFT) 10% and BTC 2%. On the Herfindahl-Hirschman index — the sum of squared shares, where 1.0 means a single asset and antitrust practice treats anything above 0.25 as highly concentrated — the mix scores <strong>0.78</strong>. This is a stablecoin rail: the mix points to users treating the platform as a way to hold dollars more than as a way to take crypto exposure. The flip side is dependency — liquidity, pricing and regulatory risk on USDT land on almost the whole business at once.</p>

<p><strong>Flow and ticket.</strong> Of the value moved directly on-chain, <strong>58%</strong> leaves the platform and <strong>42%</strong> arrives — a net outflow of 17 points. The platform works mainly as an <strong>on-ramp</strong>: BRL comes in through PIX and leaves as crypto; the off-ramp side (crypto in, sold for BRL) is real but smaller. From December to January direct transfers move <strong>+54%</strong> in count and <strong>-20%</strong> in value, so the average ticket changes by <strong>-48%</strong> — more transfers, each smaller. One plausible reading, not tested here: year-end income (the 13th salary, bonuses) inflates December tickets, and January returns to smaller, more frequent transfers.</p>

<p><strong>Reliability.</strong> 99.4% of direct transfers and 97.7% of bridges settle. Put per 1,000 operations, that's about <strong>6</strong> direct transfers and <strong>23</strong> bridges that don't — a bridge is <strong>3.8×</strong> as likely to need follow-up. That's expected of the extra hop: a bridge depends on two networks confirming and on liquidity being available on the destination side, and every unsettled operation turns into support time or a refund — a cost the take rate has to cover.</p>

<h2>What this data can't tell</h2>

<ul>
<li><strong>Seasonality.</strong> Two full months of on-chain snapshot and 10 months of bridge history aren't enough to separate a trend from a seasonal swing.</li>
<li><strong>Absolute scale.</strong> Volumes and counts are masked; compare them over time within this block, not against other sources.</li>
<li><strong>Causality.</strong> The take-rate and ticket readings above describe what moved together, not why — there's no pricing experiment or user-level data behind them.</li>
<li><strong>Aug, Sep, Nov 2025.</strong> Filled on the chart with the gap rule and checked against internal records; the figures in this block use the months with a direct record.</li>
</ul>

<hr/>

<SourceBanner kind="synthetic" title={"Modeled activity — synthetic"} />

<p>A longer, transaction-level history generated algorithmically (Jan 2024 – Mar 2026), with its route split, symbol mix, success rates and bridge take rate calibrated to the real snapshot above. The filters apply from here down.</p>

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

<h2>Monthly volume — Blockchain vs Bridge</h2>

<p>On-chain value moved each month, split by route: a direct <strong>blockchain</strong> transfer, or a <strong>bridge</strong> that moves the asset across networks first.</p>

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

<h2>Volume by symbol</h2>

<PfChart option={opt_symbol} height={320} />

{#if symbolText}<p>{@html symbolText}</p>{/if}

</Tab>
<Tab label="Year-over-Year">

<h2>Year-over-year comparison — value by type</h2>

{#each yoyBlocks as y}
<PfChart option={y.opt} height={340} />

{#if y.text}<p>{@html y.text}</p>{/if}
{/each}

</Tab>
<Tab label="Status & Correlation">

<div class="pf-grid2">
<div>

<h2>Status distribution</h2>

<PfChart option={opt_status} height={320} />

</div>
<div>

<h2>Value × Fee</h2>

<PfChart option={opt_corr} height={320} />

</div>
</div>

<h2>What status and fees show</h2>

{#if statusText}<p>{@html statusText}</p>{/if}

{#if feeText}<p>{@html feeText}</p>{/if}

</Tab>
<Tab label="Data">

<h2>Raw data (sample)</h2>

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


<section class="pf-end">
<h2>Behind this page</h2>
<p class="pf-end-source"><strong>Data:</strong> Real block: monthly aggregates, amounts masked, shares kept real. Modeled block: synthetic on-chain transactions (fixed seed).</p>
<details class="pf-details pf-sql-all"><summary>SQL queries (15) — DuckDB, run in your browser</summary>
<details class="pf-sql"><summary><code>real_bridge</code></summary><pre>select month, volume_plot, take_rate_plot, estimated from pixflow.real_bridge_monthly order by month</pre></details>
<details class="pf-sql"><summary><code>real_wf</code></summary><pre>select step, base, size, kind, label from pixflow.real_bridge_waterfall order by ord</pre></details>
<details class="pf-sql"><summary><code>real_symbols</code></summary><pre>select symbol, share_pct from pixflow.real_symbol_mix</pre></details>
<details class="pf-sql"><summary><code>real_split</code></summary><pre>select split, part, pct from pixflow.real_value_split</pre></details>
<details class="pf-sql"><summary><code>cf</code></summary><pre>select tx_hash, type, symbol, value, tx_fee, fee_value, status, timestamp::timestamp as ts
from pixflow.chain_transactions
where timestamp::date between '&#36;&#123;inputs.period.start&#125;'::date and '&#36;&#123;inputs.period.end&#125;'::date
  and ('&#36;&#123;inputs.symbol.value&#125;' = 'All' or symbol = '&#36;&#123;inputs.symbol.value&#125;')
  and ('&#36;&#123;inputs.type.value&#125;' = 'All' or type = '&#36;&#123;inputs.type.value&#125;')
  and ('&#36;&#123;inputs.status.value&#125;' = 'All' or status = '&#36;&#123;inputs.status.value&#125;')</pre></details>
<details class="pf-sql"><summary><code>c_kpi</code></summary><pre>select coalesce(sum(value), 0) as total, coalesce(sum(value) / nullif(count(*), 0), 0) as avg_value,
       coalesce(fsum(tx_fee), 0) as network_fee, coalesce(fsum(fee_value), 0) as bridge_fee, count(*) as n,
       corr(value, tx_fee) as r
from &#36;&#123;cf&#125;</pre></details>
<details class="pf-sql"><summary><code>c_monthly</code></summary><pre>select strftime(ts, '%Y-%m') as month, type, sum(value) as value from &#36;&#123;cf&#125; group by 1, 2 order by 1, 2</pre></details>
<details class="pf-sql"><summary><code>c_pix_out</code></summary><pre>select strftime(created_at::timestamp, '%Y-%m') as month, sum(amount_brl) as pix_out
from pixflow.pix_transactions
where direction = 'Out' and created_at::date between '&#36;&#123;inputs.period.start&#125;'::date and '&#36;&#123;inputs.period.end&#125;'::date
group by 1 order by 1</pre></details>
<details class="pf-sql"><summary><code>c_symbol</code></summary><pre>select symbol, sum(value) as value from &#36;&#123;cf&#125; group by 1 order by 2 desc</pre></details>
<details class="pf-sql"><summary><code>c_yearly</code></summary><pre>select type, month(ts) as month_num, year(ts) as year, sum(value) as value from &#36;&#123;cf&#125; group by 1, 2, 3 order by 1, 3, 2</pre></details>
<details class="pf-sql"><summary><code>c_yearly_same</code></summary><pre>select type, month(ts) as month_num, year(ts) as year, sum(value) as value
from &#36;&#123;cf&#125;, (select least('&#36;&#123;inputs.period.end&#125;'::date, '2026-03-17'::date) as e) p
where not (month(ts) = month(p.e) and day(ts) &gt; day(p.e) and day(p.e) &lt; day(last_day(p.e)))
group by 1, 2, 3 order by 1, 3, 2</pre></details>
<details class="pf-sql"><summary><code>c_status</code></summary><pre>select status, count(*) as n from &#36;&#123;cf&#125; group by 1 order by 2 desc</pre></details>
<details class="pf-sql"><summary><code>c_by_type</code></summary><pre>select type, avg(case when status = 'FAILED' then 1 else 0 end) * 100 as fail_pct,
       sum(tx_fee) as tx_fee, sum(fee_value) as fee_value, sum(value) as value
from &#36;&#123;cf&#125; group by 1</pre></details>
<details class="pf-sql"><summary><code>c_sample</code></summary><pre>select value, tx_fee from &#36;&#123;cf&#125; using sample reservoir(3000 rows) repeatable (42)</pre></details>
<details class="pf-sql"><summary><code>c_raw</code></summary><pre>select tx_hash, type, symbol, value, tx_fee, fee_value, status, strftime(ts, '%Y-%m-%d %H:%M:%S') as timestamp
from &#36;&#123;cf&#125; order by ts limit 300</pre></details>
</details>
<nav class="pf-pager">
<a href="/pix-traded"><span>← Previous</span><strong>PIX Traded</strong></a>
<a class="next" href="/financial-projections"><span>Next →</span><strong>Financial Projections</strong></a>
</nav>
<p class="pf-caption pf-foot">PixFlow Analytics · Lucas Bastos · Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python. <a href="https://github.com/lucasboliv-coder/pix-analytics-portfolio" target="_blank" rel="noopener">Source code on GitHub</a>.</p>
</section>
