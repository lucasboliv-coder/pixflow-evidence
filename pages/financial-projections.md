---
title: Financial Projections
sidebar_position: 5
---



```sql fin_trend
select * from pixflow.fin_trend
```

```sql fin_scenario_index
select * from pixflow.fin_scenario_index
```

```sql fin_scenario_margin
select * from pixflow.fin_scenario_margin
```

```sql fin_costs
select * from pixflow.fin_costs
```

```sql fin_cost_share
select * from pixflow.fin_cost_share
```

```sql fin_clients_index
select * from pixflow.fin_clients_index
```

```sql fin_multiples
select * from pixflow.fin_multiples
```

```sql fin_plan_vs_actual
select * from pixflow.fin_plan_vs_actual order by ord
```

```sql fin_yearly_pivot
select kpi,
  max(case when year = 2025 then value end) as "2025", max(case when year = 2026 then value end) as "2026",
  max(case when year = 2027 then value end) as "2027", max(case when year = 2028 then value end) as "2028",
  max(case when year = 2029 then value end) as "2029"
from pixflow.fin_yearly where company = '${inputs.data_company.value}' group by kpi order by kpi
```

```sql fin_scenario_pivot
select kpi,
  max(case when scenario = 'Conservative' then value end) as Conservative,
  max(case when scenario = 'Pessimistic' then value end) as Pessimistic,
  max(case when scenario = 'Optimistic' then value end) as Optimistic
from pixflow.fin_scenario where company = '${inputs.data_company.value}' group by kpi order by kpi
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

	// ---------------- financial projections charts (all data is small: filter in JS)
	const COMPANIES = ['PixFlow', 'NovaPay Finance'];
	const CO_COLOR = { PixFlow: C.violet, 'NovaPay Finance': C.teal };
	const SC_COLOR = { Pessimistic: C.orange, Conservative: MUTED, Optimistic: C.violet };
	const SC_SYMBOL = { Pessimistic: ['triangle', 180], Conservative: ['circle', 0], Optimistic: ['triangle', 0] };
	const ORDINAL = ['Pessimistic', 'Conservative', 'Optimistic'];
	const CAT = [C.violet, C.orange, C.teal, C.yellow, C.magenta, C.blue];
	const money = (v) => { const s = v < 0 ? '-' : ''; v = Math.abs(v); return v >= 1e9 ? `${s}$${num(v / 1e9, 2)}B` : v >= 1e6 ? `${s}$${num(v / 1e6, 2)}M` : v >= 1e3 ? `${s}$${num(v / 1e3, 1)}K` : `${s}$${num(v)}`; };
	const vline = (x, label, extra = {}) => ({ silent: true, symbol: 'none', lineStyle: { color: 'rgba(255,255,255,0.35)', type: 'dotted', width: 1 },
		label: { show: !!label, formatter: label ?? '', color: '#c9c4dc', position: 'insideEndTop' }, data: [{ xAxis: x }], ...extra });
	const hline = (y, label, color = 'rgba(255,255,255,0.3)', type = 'dotted', width = 1) => ({ silent: true, symbol: 'none', lineStyle: { color, type, width },
		label: { show: !!label, formatter: label ?? '', color: '#c9c4dc', position: 'insideEndBottom' }, data: [{ yAxis: y }] });
	const lastLabel = (fmt) => ({ show: true, position: 'right', color: '#c9c4dc', formatter: (p) => (p.dataIndex === p.data?.last ? fmt(p.value[1] ?? p.value) : '') });

	$: ftr = R(fin_trend);
	$: optTrend = (kpi) => {
		const isMargin = kpi === 'Estimated EBITDA';
		const rows = ftr.filter((r) => r.kpi === kpi);
		const years = [...new Set(rows.map((r) => r.year))].sort();
		return {
			legend: { bottom: 0, top: 'auto', left: 'center' },
			grid: { bottom: 34, right: 50 },
			xAxis: { type: 'category', data: years.map(String), boundaryGap: false },
			yAxis: { type: 'value', axisLabel: { formatter: (v) => (isMargin ? v + '%' : v) } },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: ${isMargin ? num(s.value, 1) + '% margin' : num(s.value) + ` (${years[0]} = 100)`}`)]) },
			series: COMPANIES.map((c, ci) => {
				const d = years.map((y) => rows.find((r) => r.company === c && r.year === y)?.shown ?? null);
				return { name: c, type: 'line', data: d, symbolSize: 8, itemStyle: { color: CO_COLOR[c] }, lineStyle: { width: 3, color: CO_COLOR[c] },
					label: { show: true, position: 'right', color: '#c9c4dc', formatter: (p) => (p.dataIndex === d.length - 1 ? num(p.value) + (isMargin ? '%' : '') : '') },
					...(ci === 0 ? { markLine: isMargin ? hline(0, 'break-even', 'rgba(255,255,255,0.35)') : hline(100, null, 'rgba(255,255,255,0.25)') } : {}) };
			})
		};
	}
	$: optTrendYoy = (kpi) => {
		const isMargin = kpi === 'Estimated EBITDA';
		const rows = ftr.filter((r) => r.kpi === kpi && r.change != null);
		const labels = [...new Set(rows.map((r) => r.change_label))];
		const vals = rows.map((r) => r.change);
		const lo = Math.min(0, ...vals), hi = Math.max(...vals), pad = (hi - lo) * 0.18;
		const f = (v) => (isMargin ? sgn(v) + ' pts' : sgn(v) + '%');
		return {
			legend: { top: 0, left: 'center' },
			xAxis: { type: 'category', data: labels },
			yAxis: { type: 'value', min: lo < 0 ? -niceMax(-(lo - pad)) : 0, max: niceMax(hi + pad), axisLabel: { formatter: (v) => (isMargin ? v : v + '%') } },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: ${sgn(s.value, 1)}${isMargin ? ' pts' : '%'}`)]) },
			series: COMPANIES.map((c) => ({ name: c, type: 'bar', data: labels.map((l) => rows.find((r) => r.company === c && r.change_label === l)?.change ?? null),
				itemStyle: { color: CO_COLOR[c], borderColor: SURFACE, borderWidth: 2, borderRadius: [4, 4, 0, 0] }, label: barLabel(f) }))
		};
	}

	$: fsi = R(fin_scenario_index);
	$: dotMax = niceMax(Math.max(...fsi.map((r) => r.index), 1) * 1.12);
	$: optDots = (c) => {
		const rows = fsi.filter((r) => r.company === c);
		const labels = [...new Set(rows.sort((a, b2) => a.ord - b2.ord).map((r) => r.row))];
		return {
			legend: { bottom: 0, top: 'auto', left: 'center', data: ORDINAL },
			grid: { bottom: 64, left: 8 },
			xAxis: { type: 'value', min: 0, max: dotMax, name: 'Index, Conservative = 100', nameLocation: 'middle', nameGap: 26, splitLine: { show: true, lineStyle: { color: 'rgba(255,255,255,0.06)' } } },
			yAxis: { type: 'category', data: labels, inverse: true, splitLine: { show: false } },
			tooltip: { trigger: 'item', formatter: (p) => `${p.value[1]}<br>${p.seriesName}: ${num(p.value[0])} (Conservative = 100)` },
			series: [
				...labels.map((l) => { const v = rows.filter((r) => r.row === l).map((r) => r.index); return { type: 'line', data: [[Math.min(...v), l], [Math.max(...v), l]], symbol: 'none', lineStyle: { color: 'rgba(255,255,255,0.18)', width: 2 }, tooltip: { show: false }, silent: true }; }),
				...ORDINAL.map((s, i) => ({ name: s, type: 'scatter', symbol: SC_SYMBOL[s][0], symbolRotate: SC_SYMBOL[s][1], symbolSize: 13, z: 3,
					itemStyle: { color: SC_COLOR[s], borderColor: SURFACE, borderWidth: 2 },
					data: labels.map((l) => [rows.find((r) => r.row === l && r.scenario === s)?.index, l]),
					...(i === 0 ? { markLine: vline(100, null, { lineStyle: { color: 'rgba(255,255,255,0.35)', type: 'dotted', width: 1 } }) } : {}) }))
			]
		};
	}
	$: fsm = R(fin_scenario_margin);
	$: optMargin = (() => {
		const max = niceMax(Math.max(...fsm.map((r) => r.margin), 1) * 1.25);
		return {
			legend: { top: 0, left: 'center' },
			xAxis: { type: 'category', data: COMPANIES },
			yAxis: { type: 'value', min: 0, max, axisLabel: { formatter: '{value}%' } },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: ${num(s.value, 1)}% EBITDA margin`)]) },
			series: ORDINAL.map((s) => ({ name: s, type: 'bar', barGap: '8%', data: COMPANIES.map((c) => fsm.find((r) => r.company === c && r.scenario === s)?.margin ?? null),
				itemStyle: { color: SC_COLOR[s], borderColor: SURFACE, borderWidth: 2, borderRadius: [4, 4, 0, 0] }, label: barLabel((v) => num(v) + '%') }))
		};
	})();

	$: fco = R(fin_costs);
	$: optRevCost = (c) => {
		const rows = fco.filter((r) => r.company === c).sort((a, b2) => a.year - b2.year);
		const prof = rows.filter((r) => r.revenue > r.costs).map((r) => r.year);
		const first = prof.length && prof[0] !== rows[0].year ? String(prof[0]) : null;
		return {
			legend: { bottom: 0, top: 'auto', left: 'center' },
			grid: { bottom: 34 },
			xAxis: { type: 'category', data: rows.map((r) => String(r.year)) },
			yAxis: { type: 'value', min: 0, axisLabel: { formatter: (v) => '$' + (v >= 1e6 ? v / 1e6 + 'M' : v >= 1e3 ? v / 1e3 + 'k' : v) } },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName === 'Gross revenue' ? 'Revenue' : 'Costs'}: $${num(s.value)}`)]) },
			series: [
				{ name: 'Gross revenue', type: 'line', data: rows.map((r) => r.revenue), symbolSize: 8, itemStyle: { color: CO_COLOR[c] }, lineStyle: { width: 2.5, color: CO_COLOR[c] },
					...(first ? { markLine: vline(first, 'first profitable year') } : {}) },
				{ name: 'Total costs', type: 'line', data: rows.map((r) => r.costs), symbolSize: 8, itemStyle: { color: MUTED }, lineStyle: { width: 2.5, color: MUTED, type: 'dashed' } }
			]
		};
	}
	$: optRatio = (() => {
		const years = [...new Set(fco.map((r) => r.year))].sort();
		return {
			legend: { top: 0, left: 'center' },
			xAxis: { type: 'category', data: years.map(String) },
			yAxis: { type: 'value', min: 0, axisLabel: { formatter: '{value}%' } },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: costs = ${num(s.value)}% of revenue`)]) },
			series: COMPANIES.map((c, ci) => ({ name: c, type: 'line', symbolSize: 8, itemStyle: { color: CO_COLOR[c] }, lineStyle: { width: 2.5, color: CO_COLOR[c] },
				data: years.map((y) => fco.find((r) => r.company === c && r.year === y)?.ratio ?? null),
				label: { show: true, position: ci === 0 ? 'bottom' : 'top', color: '#c9c4dc', formatter: (p) => (p.dataIndex === 0 || p.dataIndex === years.length - 1 ? num(p.value) + '%' : '') },
				...(ci === 0 ? { markLine: hline(100, 'costs = revenue (break-even)', 'rgba(255,255,255,0.35)') } : {}) }))
		};
	})();
	$: fcs = R(fin_cost_share);
	$: optComp = (c) => {
		const rows = fcs.filter((r) => r.company === c);
		const years = [...new Set(rows.map((r) => r.year))].sort();
		const lines = [...new Set(rows.sort((a, b2) => a.ord - b2.ord).map((r) => r.line))];
		return {
			legend: { bottom: 0, top: 'auto', left: 'center' },
			grid: { bottom: 56 },
			xAxis: { type: 'category', data: years.map(String) },
			yAxis: { type: 'value', min: 0, max: 100, axisLabel: { formatter: '{value}%' } },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: ${num(s.value, 1)}% of costs`)]) },
			series: lines.map((l, i) => ({ name: l, type: 'bar', stack: 'c', data: years.map((y) => rows.find((r) => r.line === l && r.year === y)?.share ?? null),
				itemStyle: { color: l === 'Not itemized in the model' ? MUTED : CAT[i], borderColor: SURFACE, borderWidth: 2 } }))
		};
	}

	$: fci = R(fin_clients_index);
	$: optClients = (c) => {
		const rows = fci.filter((r) => r.company === c);
		const years = [...new Set(rows.map((r) => r.year))].sort();
		const series = [...new Set(rows.sort((a, b2) => a.ord - b2.ord).map((r) => r.series))];
		return {
			legend: { bottom: 0, top: 'auto', left: 'center' },
			grid: { bottom: 34, right: 40 },
			xAxis: { type: 'category', data: years.map(String), boundaryGap: false },
			yAxis: { type: 'value', min: 0 },
			tooltip: { formatter: (p) => tip([p[0].axisValue, ...p.map((s) => `${s.marker}${s.seriesName}: ${num(s.value)} (${years[0]} = 100)`)]) },
			series: series.map((s, i) => { const d = years.map((y) => rows.find((r) => r.series === s && r.year === y)?.ix ?? null); return { name: s, type: 'line', data: d, symbolSize: 8,
				itemStyle: { color: CAT[i] }, lineStyle: { width: 2.5, color: CAT[i] }, label: { show: true, position: 'right', color: '#c9c4dc', formatter: (p) => (p.dataIndex === d.length - 1 ? num(p.value) : '') } }; })
		};
	}
	$: fmu = R(fin_multiples);
	$: optMult = (() => {
		const metrics = [...new Set([...fmu].sort((a, b2) => a.ord - b2.ord).map((r) => r.metric))];
		return {
			legend: { top: 0, left: 'center' },
			grid: { right: 50 },
			xAxis: { type: 'log', logBase: 2, min: 0.25, max: 8, name: 'Multiple (log scale)', nameLocation: 'middle', nameGap: 26, axisLabel: { formatter: (v) => v + '×' }, splitLine: { show: true, lineStyle: { color: 'rgba(255,255,255,0.06)' } } },
			yAxis: { type: 'category', data: metrics, inverse: true, splitLine: { show: false } },
			tooltip: { trigger: 'item', formatter: (p) => `${p.name}<br>${p.seriesName}: ${num(p.value, 2)}× (2026 → 2029)` },
			series: COMPANIES.map((c, ci) => ({ name: c, type: 'bar', data: metrics.map((m) => fmu.find((r) => r.company === c && r.metric === m)?.mult ?? null),
				itemStyle: { color: CO_COLOR[c], borderColor: SURFACE, borderWidth: 2, borderRadius: [0, 4, 4, 0] }, label: barLabel((v) => num(v, 2) + '×', 'right'),
				...(ci === 0 ? { markLine: vline(1, null) } : {}) }))
		};
	})();

	$: fpv = R(fin_plan_vs_actual);
	$: optPva = (() => {
		const months = fpv.map((r) => r.month);
		const max = niceMax(Math.max(...fpv.map((r) => r.value), 1) * 1.25);
		const pick = (kinds) => fpv.map((r) => (kinds.includes(r.kind) ? r.value : null));
		return {
			legend: { bottom: 0, top: 'auto', left: 'center', data: ['Seeded (matches by construction)', 'Realized'] },
			grid: { bottom: 34 },
			xAxis: { type: 'category', data: months },
			yAxis: { type: 'value', min: 0, max },
			tooltip: { trigger: 'item', formatter: (p) => (p.seriesName.startsWith('Seeded') ? `${p.name}<br>Seeded from realized figures: 100 by construction` : `${p.name}<br>${p.seriesName === 'Realized' ? 'Realized: ' : ''}${num(p.value)} (plan = 100)`) },
			series: [
				{ type: 'line', data: fpv.map((r) => r.value), symbol: 'none', lineStyle: { color: C.violet, width: 1.5, type: 'dotted' }, silent: true, tooltip: { show: false },
					markLine: { silent: true, symbol: 'none', data: [
						{ yAxis: 100, lineStyle: { color: MUTED, type: 'dashed', width: 2 }, label: { formatter: 'plan (Conservative) = 100', color: '#c9c4dc', position: 'insideEndBottom' } },
						{ xAxis: '2025-11', lineStyle: { color: 'rgba(255,255,255,0.35)', type: 'dotted', width: 1 }, label: { formatter: 'model built →', color: '#c9c4dc', position: 'insideStartTop' } }
					] } },
				{ name: 'Seeded (matches by construction)', type: 'scatter', symbol: 'rect', symbolSize: 9, data: pick(['Seeded (matches by construction)']), itemStyle: { color: MUTED } },
				{ name: 'Realized', type: 'scatter', symbolSize: 13, data: pick(['Realized', 'Gap rule']), z: 3, itemStyle: { color: C.violet, borderColor: SURFACE, borderWidth: 2 },
					label: { show: true, position: 'top', color: '#c9c4dc', formatter: (p) => num(p.value) } }
			]
		};
	})();
</script>


<PfCallout kind="info"><p><strong>Unlike the rest of this app, this page is not synthetic — it's real data, mathematically masked.</strong> It's derived from real multi-year financial models I built professionally for the two companies of a payments/fintech group. Company names and product lines are fictionalized, and every figure has additionally been run through a random, per-company mathematical operation — generated once and never recorded — before publishing, so growth rates and cost/revenue ratios closely track the real model (aside from rounding), but the absolute dollar and client-count values can't be reverse-engineered from what's published.</p></PfCallout>

<div class="pf-filters">
<Dropdown name=fin_company title="Company (KPI cards)" defaultValue="PixFlow">
<DropdownOption value="PixFlow" />
<DropdownOption value="NovaPay Finance" />
</Dropdown>
</div>

{#if inputs.fin_company.value === "PixFlow"}

<h2>PixFlow — 2025 → 2029 (base forecast)</h2>

<KpiGrid cards={[{"label": "Gross Revenue (2029)", "value": "$1.86M", "delta": "656% vs 2025", "positive": true}, {"label": "Estimated EBITDA (2029)", "value": "$1.07M"}, {"label": "Retail Clients (2029)", "value": "49.9K"}, {"label": "Scenarios modeled", "value": "Conservative / Pessimistic / Optimistic"}]} />

{:else if inputs.fin_company.value === "NovaPay Finance"}

<h2>NovaPay Finance — 2025 → 2029 (base forecast)</h2>

<KpiGrid cards={[{"label": "Gross Revenue (2029)", "value": "$14.50M", "delta": "18% vs 2025", "positive": true}, {"label": "Estimated EBITDA (2029)", "value": "$7.53M"}, {"label": "Retail Clients (2029)", "value": "1.74M"}, {"label": "Scenarios modeled", "value": "Conservative / Pessimistic / Optimistic"}]} />
{/if}

<Tabs>
<Tab label="Scenario Comparison">

<h2>Three scenarios around one base case — 2025-2029</h2>

<p><strong>Conservative is the base case</strong>: its 5-year totals match the base forecast on the 5-Year Trend tab (within 0.1%). The other two flex the one input the model is built on — the <strong>client base</strong>: Pessimistic lands at <strong>0.41×</strong> Conservative's end-2029 clients, Optimistic at <strong>2.61×</strong>. Volume, revenue and costs then follow from the model's per-client assumptions. That's what makes the comparison useful: when a scenario's revenue doesn't move with its clients, the model is saying something about how each client is monetized.</p>

<KpiGrid cards={[{"label": "PixFlow — 5-yr revenue, downside → upside (base = 100)", "value": "41 → 98"}, {"label": "NovaPay Finance — 5-yr revenue, downside → upside (base = 100)", "value": "33 → 208"}, {"label": "PixFlow — 5-yr EBITDA margin, lowest–highest case", "value": "22–28%"}, {"label": "NovaPay Finance — 5-yr EBITDA margin, lowest–highest case", "value": "36–51%"}]} />

<h2>Range of outcomes — Conservative = 100</h2>

<div class="pf-grid2" style="--cols:2"><div>
<PfChart option={optDots("PixFlow")} height={390} title={"PixFlow"} />
</div><div>
<PfChart option={optDots("NovaPay Finance")} height={390} title={"NovaPay Finance"} />
</div></div>

<p><strong>PixFlow</strong> — growth without monetization. The Optimistic case brings <strong>2.6×</strong> the clients but only <strong>0.98×</strong> the revenue, so revenue per client (5-year) falls to <strong>38%</strong> of Conservative's, and with costs still rising, EBITDA lands at <strong>75</strong> — below the base case. In this model, more clients are a cost before they're a revenue line: the Optimistic case is missing a monetization assumption (revenue per client that holds as the base grows), which is the first thing to revisit before treating it as upside.</p>

<p><strong>NovaPay Finance</strong> — the scenarios scale coherently. Clients <strong>0.41×</strong> / <strong>2.61×</strong> carry revenue to <strong>0.33×</strong> / <strong>2.08×</strong> and EBITDA to <strong>0.24×</strong> / <strong>2.17×</strong>. EBITDA swings further than revenue because costs and revenue don't move together: in the downside costs fall to <strong>0.41×</strong> while revenue falls to 0.33×, squeezing the margin; in the upside costs rise only <strong>2.00×</strong> against revenue's 2.08×, widening it. Revenue per client (5-year) slips in both flexed cases (80 and 80), so neither scenario is a pure multiple of the base.</p>

<h2>Profitability by scenario — 5-year EBITDA margin</h2>

<PfChart option={optMargin} height={340} />

<p><strong>PixFlow</strong> keeps a <strong>22–28%</strong> margin across all three cases (7 points of spread) and is most profitable in the <strong>Conservative</strong> case. <strong>NovaPay Finance</strong> keeps a <strong>36–51%</strong> margin across all three cases (15 points of spread) and is most profitable in the <strong>Optimistic</strong> case. Every scenario stays profitable over the five years for both companies — the downside is a smaller business, not a loss-making one. That's the useful property of a scenario set: it bounds the size of the outcome while showing that the unit economics survive the bad case.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>The downside is the better-defined case.</strong> In the Pessimistic case revenue falls to 0.33–0.41× the base across the two companies, with clients, volume and costs all moving down together.</li>
<li><strong>PixFlow's upside is under-modeled, not absent.</strong> Its Optimistic case adds clients and volume without revenue per client (5-year) to match. The Plan vs. Actual tab points the same way: realized bridge revenue already runs well above plan. Both are signals to revisit monetization assumptions, not to discount growth.</li>
<li><strong>Paid acquisition isn't in any case.</strong> All three scenarios are organic — the spread is what the model says the existing growth engine can do, not a ceiling.</li>
</ul>

<p class="pf-caption">Scenario totals are cumulative 2025-2029; client counts are end-2029 levels; revenue per client (5-year) is 5-year revenue over end-2029 clients. Scenarios are the model's alternatives, not weighted by probability. Full scenario figures are on the Data tab.</p>

</Tab>
<Tab label="5-Year Trend">

<h2>Base forecast — how each company's trajectory is shaped</h2>

<p>The base forecast is the model's central path — the same figures the Conservative scenario adds up to. <strong>Each company is masked with its own factor</strong>, so their <em>levels</em> can't be compared with each other; their <em>trajectories</em> can. Everything here is therefore indexed (first year = 100) or expressed as a rate, which the masking doesn't touch.</p>

<div class="pf-filters">
<Dropdown name=trend_kpi title="KPI" defaultValue="Gross Revenue">
<DropdownOption value="Gross Revenue" />
<DropdownOption value="Total Costs" />
<DropdownOption value="Estimated EBITDA" />
<DropdownOption value="Volume Processed" />
<DropdownOption value="Retail Clients (EoP)" />
<DropdownOption value="Institutional Clients (EoP)" />
</Dropdown>
</div>

{#if inputs.trend_kpi.value === "Gross Revenue"}

<KpiGrid cards={[{"label": "PixFlow — CAGR 2025–2029", "value": "65.8%/yr"}, {"label": "NovaPay Finance — CAGR 2025–2029", "value": "4.2%/yr"}, {"label": "PixFlow — growth, first year → last year", "value": "+136% → +32%"}, {"label": "NovaPay Finance — growth, first year → last year", "value": "+4% → +4%"}]} />

<PfChart option={optTrend("Gross Revenue")} height={380} title={"Gross Revenue, indexed (2025 = 100)"} />

<h2>Year-over-year change — gross revenue</h2>

<PfChart option={optTrendYoy("Gross Revenue")} height={320} />

<h2>What the gross revenue trajectory shows</h2>

<div class="pf-grid2" style="--cols:2"><div>
<p><strong>PixFlow</strong> climbs from $246.0K in 2025 to $1.86M in 2029 — a 656% increase, compounding at roughly 65.8% a year, with growth easing from +136% in the first year to +32% in the last as the base gets larger.</p>
</div><div>
<p><strong>NovaPay Finance</strong> climbs from $12.30M in 2025 to $14.50M in 2029 — a 18% increase, compounding at roughly 4.2% a year, at a steady pace across the window.</p>
</div></div>

<p><strong>Comparing the two.</strong> On Gross Revenue, <strong>PixFlow</strong> compounds at <strong>65.8%/yr</strong> against <strong>4.2%/yr</strong> for NovaPay Finance. The year-over-year bars show the shape behind those averages: PixFlow's growth slows sharply (+136% in the first year, +32% in the last), NovaPay Finance's holds steady (+4% → +4%). The average growth rate alone would hide that shape — a steep early climb and a steady path can average out to similar numbers and mean very different things.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Read shapes, not sizes.</strong> The two companies are masked separately, so a taller line on a raw chart would say nothing about which business is bigger — only growth rates, indices and margins compare.</li>
<li><strong>Early growth fades by design.</strong> High first-year rates come off small bases; the later, slower years are the better guide to the run-rate the model expects.</li>
<li><strong>All of it is organic.</strong> Neither company runs paid acquisition in this model — the base forecast is what the existing channels deliver, not a ceiling (see Scenario Comparison for the spread around it).</li>
</ul>

{:else if inputs.trend_kpi.value === "Total Costs"}

<KpiGrid cards={[{"label": "PixFlow — CAGR 2025–2029", "value": "3.6%/yr"}, {"label": "NovaPay Finance — CAGR 2025–2029", "value": "1.3%/yr"}, {"label": "PixFlow — growth, first year → last year", "value": "+2% → +4%"}, {"label": "NovaPay Finance — growth, first year → last year", "value": "+1% → +1%"}]} />

<PfChart option={optTrend("Total Costs")} height={380} title={"Total Costs, indexed (2025 = 100)"} />

<h2>Year-over-year change — total costs</h2>

<PfChart option={optTrendYoy("Total Costs")} height={320} />

<h2>What the total costs trajectory shows</h2>

<div class="pf-grid2" style="--cols:2"><div>
<p><strong>PixFlow</strong> climbs from $688.0K in 2025 to $794.0K in 2029 — a 15% increase, compounding at roughly 3.6% a year, and the pace is still building — the strongest year-over-year gain lands at the end of the window.</p>
</div><div>
<p><strong>NovaPay Finance</strong> climbs from $6.62M in 2025 to $6.97M in 2029 — a 5% increase, compounding at roughly 1.3% a year, at a steady pace across the window.</p>
</div></div>

<p><strong>Comparing the two.</strong> On Total Costs, <strong>PixFlow</strong> compounds at <strong>3.6%/yr</strong> against <strong>1.3%/yr</strong> for NovaPay Finance. The year-over-year bars show the shape behind those averages: PixFlow's growth picks up (+2% in the first year, +4% in the last), NovaPay Finance's holds steady (+1% → +1%). The average growth rate alone would hide that shape — a steep early climb and a steady path can average out to similar numbers and mean very different things.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Read shapes, not sizes.</strong> The two companies are masked separately, so a taller line on a raw chart would say nothing about which business is bigger — only growth rates, indices and margins compare.</li>
<li><strong>Early growth fades by design.</strong> High first-year rates come off small bases; the later, slower years are the better guide to the run-rate the model expects.</li>
<li><strong>All of it is organic.</strong> Neither company runs paid acquisition in this model — the base forecast is what the existing channels deliver, not a ceiling (see Scenario Comparison for the spread around it).</li>
</ul>

{:else if inputs.trend_kpi.value === "Estimated EBITDA"}

<KpiGrid cards={[{"label": "PixFlow — EBITDA margin, 2025 → 2029", "value": "-180% → 57%"}, {"label": "NovaPay Finance — EBITDA margin, 2025 → 2029", "value": "46% → 52%"}, {"label": "PixFlow — margin change", "value": "+237 pts"}, {"label": "NovaPay Finance — margin change", "value": "+6 pts"}]} />

<PfChart option={optTrend("Estimated EBITDA")} height={380} title={"Estimated EBITDA margin (EBITDA ÷ revenue)"} />

<p class="pf-caption">Estimated EBITDA = Gross Revenue − Total Costs; not an audited P&amp;L line.</p>

<h2>Year-over-year change — estimated ebitda</h2>

<PfChart option={optTrendYoy("Estimated EBITDA")} height={320} />

<h2>What the estimated ebitda trajectory shows</h2>

<div class="pf-grid2" style="--cols:2"><div>
<p><strong>PixFlow</strong> swings from a loss of $442.0K in 2025 to a profit of $1.07M by 2029 — the clearest sign in the model that the underlying unit economics work once the business reaches scale.</p>
</div><div>
<p><strong>NovaPay Finance</strong> climbs from $5.68M in 2025 to $7.53M in 2029 — a 33% increase, compounding at roughly 7.3% a year, at a steady pace across the window.</p>
</div></div>

<p><strong>Comparing the two.</strong> Margins are a real, like-for-like measure. <strong>PixFlow</strong> gains the most — <strong>+237 points</strong> — as revenue outgrows its cost base, while <strong>NovaPay Finance</strong> moves +6 points from an already-high 46%. By 2029 they sit at 57% and 52%.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Read shapes, not sizes.</strong> The two companies are masked separately, so a taller line on a raw chart would say nothing about which business is bigger — only growth rates, indices and margins compare.</li>
<li><strong>Early growth fades by design.</strong> High first-year rates come off small bases; the later, slower years are the better guide to the run-rate the model expects.</li>
<li><strong>All of it is organic.</strong> Neither company runs paid acquisition in this model — the base forecast is what the existing channels deliver, not a ceiling (see Scenario Comparison for the spread around it).</li>
</ul>

{:else if inputs.trend_kpi.value === "Volume Processed"}

<KpiGrid cards={[{"label": "PixFlow — CAGR 2025–2029", "value": "42.7%/yr"}, {"label": "NovaPay Finance — CAGR 2025–2029", "value": "4.0%/yr"}, {"label": "PixFlow — growth, first year → last year", "value": "+64% → +28%"}, {"label": "NovaPay Finance — growth, first year → last year", "value": "+3% → +5%"}]} />

<PfChart option={optTrend("Volume Processed")} height={380} title={"Volume Processed, indexed (2025 = 100)"} />

<h2>Year-over-year change — volume processed</h2>

<PfChart option={optTrendYoy("Volume Processed")} height={320} />

<h2>What the volume processed trajectory shows</h2>

<div class="pf-grid2" style="--cols:2"><div>
<p><strong>PixFlow</strong> climbs from 79.80M in 2025 to 331.00M in 2029 — a 315% increase, compounding at roughly 42.7% a year, with growth easing from +64% in the first year to +28% in the last as the base gets larger.</p>
</div><div>
<p><strong>NovaPay Finance</strong> climbs from 1,570.00M in 2025 to 1,840.00M in 2029 — a 17% increase, compounding at roughly 4.0% a year, and the pace is still building — the strongest year-over-year gain lands at the end of the window.</p>
</div></div>

<p><strong>Comparing the two.</strong> On Volume Processed, <strong>PixFlow</strong> compounds at <strong>42.7%/yr</strong> against <strong>4.0%/yr</strong> for NovaPay Finance. The year-over-year bars show the shape behind those averages: PixFlow's growth slows sharply (+64% in the first year, +28% in the last), NovaPay Finance's picks up (+3% → +5%). The average growth rate alone would hide that shape — a steep early climb and a steady path can average out to similar numbers and mean very different things.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Read shapes, not sizes.</strong> The two companies are masked separately, so a taller line on a raw chart would say nothing about which business is bigger — only growth rates, indices and margins compare.</li>
<li><strong>Early growth fades by design.</strong> High first-year rates come off small bases; the later, slower years are the better guide to the run-rate the model expects.</li>
<li><strong>All of it is organic.</strong> Neither company runs paid acquisition in this model — the base forecast is what the existing channels deliver, not a ceiling (see Scenario Comparison for the spread around it).</li>
</ul>

{:else if inputs.trend_kpi.value === "Retail Clients (EoP)"}

<KpiGrid cards={[{"label": "PixFlow — CAGR 2026–2029", "value": "1.2%/yr"}, {"label": "NovaPay Finance — CAGR 2026–2029", "value": "50.6%/yr"}, {"label": "PixFlow — growth, first year → last year", "value": "+16% → -5%"}, {"label": "NovaPay Finance — growth, first year → last year", "value": "+74% → +33%"}]} />

<PfChart option={optTrend("Retail Clients (EoP)")} height={380} title={"Retail Clients (EoP), indexed (2026 = 100)"} />

<h2>Year-over-year change — retail clients (eop)</h2>

<PfChart option={optTrendYoy("Retail Clients (EoP)")} height={320} />

<h2>What the retail clients (eop) trajectory shows</h2>

<div class="pf-grid2" style="--cols:2"><div>
<p><strong>PixFlow</strong> builds to a peak of 55.8K in 2027, then settles to 49.9K by 2029 (-11% off the peak) — the curve flattens out instead of compounding to the end of the window.</p>
</div><div>
<p><strong>NovaPay Finance</strong> climbs from 509.0K in 2026 to 1.74M in 2029 — a 242% increase, compounding at roughly 50.6% a year, with growth easing from +74% in the first year to +33% in the last as the base gets larger.</p>
</div></div>

<p><strong>Comparing the two.</strong> On Retail Clients (EoP), <strong>NovaPay Finance</strong> compounds at <strong>50.6%/yr</strong> against <strong>1.2%/yr</strong> for PixFlow. The year-over-year bars show the shape behind those averages: NovaPay Finance's growth slows sharply (+74% in the first year, +33% in the last), PixFlow's slows sharply (+16% → -5%). The average growth rate alone would hide that shape — a steep early climb and a steady path can average out to similar numbers and mean very different things.</p>

<p class="pf-caption">The 2025 client count is the actual balance when the model was built; 2026–2029 are year-end projections. Growth is measured from 2026 so every year compares year-end to year-end.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Read shapes, not sizes.</strong> The two companies are masked separately, so a taller line on a raw chart would say nothing about which business is bigger — only growth rates, indices and margins compare.</li>
<li><strong>Early growth fades by design.</strong> High first-year rates come off small bases; the later, slower years are the better guide to the run-rate the model expects.</li>
<li><strong>All of it is organic.</strong> Neither company runs paid acquisition in this model — the base forecast is what the existing channels deliver, not a ceiling (see Scenario Comparison for the spread around it).</li>
</ul>

{:else if inputs.trend_kpi.value === "Institutional Clients (EoP)"}

<KpiGrid cards={[{"label": "PixFlow — CAGR 2026–2029", "value": "71.7%/yr"}, {"label": "NovaPay Finance — CAGR 2026–2029", "value": "71.6%/yr"}, {"label": "PixFlow — growth, first year → last year", "value": "+116% → +50%"}, {"label": "NovaPay Finance — growth, first year → last year", "value": "+115% → +50%"}]} />

<PfChart option={optTrend("Institutional Clients (EoP)")} height={380} title={"Institutional Clients (EoP), indexed (2026 = 100)"} />

<h2>Year-over-year change — institutional clients (eop)</h2>

<PfChart option={optTrendYoy("Institutional Clients (EoP)")} height={320} />

<h2>What the institutional clients (eop) trajectory shows</h2>

<div class="pf-grid2" style="--cols:2"><div>
<p><strong>PixFlow</strong> climbs from 1.7K in 2026 to 8.4K in 2029 — a 406% increase, compounding at roughly 71.7% a year, with growth easing from +116% in the first year to +50% in the last as the base gets larger.</p>
</div><div>
<p><strong>NovaPay Finance</strong> climbs from 1.1K in 2026 to 5.6K in 2029 — a 405% increase, compounding at roughly 71.6% a year, with growth easing from +115% in the first year to +50% in the last as the base gets larger.</p>
</div></div>

<p><strong>Comparing the two.</strong> On Institutional Clients (EoP), the two companies move almost identically — <strong>71.7%/yr</strong> and <strong>71.6%/yr</strong>, with the same year-over-year shape (+116% → +50%). Matching paths like this usually mean both lines were built from the same growth assumption rather than company-specific drivers.</p>

<p class="pf-caption">The 2025 client count is the actual balance when the model was built; 2026–2029 are year-end projections. Growth is measured from 2026 so every year compares year-end to year-end.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Read shapes, not sizes.</strong> The two companies are masked separately, so a taller line on a raw chart would say nothing about which business is bigger — only growth rates, indices and margins compare.</li>
<li><strong>Early growth fades by design.</strong> High first-year rates come off small bases; the later, slower years are the better guide to the run-rate the model expects.</li>
<li><strong>All of it is organic.</strong> Neither company runs paid acquisition in this model — the base forecast is what the existing channels deliver, not a ceiling (see Scenario Comparison for the spread around it).</li>
</ul>
{/if}

</Tab>
<Tab label="Cost Breakdown">

<h2>Costs — when the model turns profitable</h2>

<ButtonGroup name=cost_company title="Company" color="#8b5cf6">
<ButtonGroupItem valueLabel="PixFlow" value="PixFlow" default />
<ButtonGroupItem valueLabel="NovaPay Finance" value="NovaPay Finance" />
</ButtonGroup>

{#if inputs.cost_company === "PixFlow"}

<KpiGrid cards={[{"label": "Costs as % of revenue, 2025 → 2029", "value": "280% → 43%"}, {"label": "First profitable year", "value": "2027"}, {"label": "Revenue vs. cost growth", "value": "66% vs 4%/yr"}, {"label": "EBITDA margin, 2029", "value": "57%"}]} />

<PfChart option={optRevCost("PixFlow")} height={360} title={"PixFlow — revenue vs. costs"} />

<p>For <strong>PixFlow</strong>, costs run at <strong>280%</strong> of revenue in 2025 — a margin of -180% — and the lines cross in <strong>2027</strong>, after which the margin widens to <strong>57%</strong> by 2029. The mechanism is the gap between the two growth rates: revenue compounds at <strong>66%/yr</strong> while costs grow <strong>4%/yr</strong>. When most of the cost base doesn't scale with activity, every extra dollar of revenue falls mostly to profit — <em>operating leverage</em>. It cuts both ways: the same structure that widens the margin on the way up would compress it just as fast if revenue fell short.</p>

<h2>Cost-to-revenue ratio — both companies</h2>

<PfChart option={optRatio} height={340} />

<p>The two companies sit at different points of the same curve. <strong>PixFlow</strong> is early: its ratio falls <strong>237 points</strong> over the window as revenue catches up with a cost base built ahead of it. <strong>NovaPay Finance</strong> is already mature — its ratio moves only <strong>6 points</strong>, from 54% to 48%, because revenue and costs now grow at similar speeds. A young company's case rests on the slope; a mature one's on the level.</p>

<h2>Where PixFlow's costs go</h2>

<p>The model itemizes a single line for PixFlow: <strong>Customer Support Expenses</strong>, a steady <strong>11%</strong> of costs every year. <strong>89%</strong> of PixFlow's costs aren't broken out at this summary level, so this covers only part of the base.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Profitability here is a question of scale, not of pricing.</strong> Both companies' margins improve because revenue outgrows a slow-moving cost base, not because costs are cut.</li>
<li><strong>PixFlow's case depends on the growth actually arriving</strong> — the break-even year moves if revenue lands below plan, since the costs are committed either way. The Plan vs. Actual tab is the first check on that.</li>
<li><strong>The itemized lines are a partial view</strong> — read the composition as a guide to the named lines, not the full cost structure.</li>
</ul>

{:else if inputs.cost_company === "NovaPay Finance"}

<KpiGrid cards={[{"label": "Costs as % of revenue, 2025 → 2029", "value": "54% → 48%"}, {"label": "First profitable year", "value": "already in 2025"}, {"label": "Revenue vs. cost growth", "value": "4% vs 1%/yr"}, {"label": "EBITDA margin, 2029", "value": "52%"}]} />

<PfChart option={optRevCost("NovaPay Finance")} height={360} title={"NovaPay Finance — revenue vs. costs"} />

<p>For <strong>NovaPay Finance</strong>, the business is profitable across the whole window, with costs going from <strong>54%</strong> to <strong>48%</strong> of revenue and the margin from 46% to <strong>52%</strong>. The mechanism is the gap between the two growth rates: revenue compounds at <strong>4%/yr</strong> while costs grow <strong>1%/yr</strong>. When most of the cost base doesn't scale with activity, every extra dollar of revenue falls mostly to profit — <em>operating leverage</em>. It cuts both ways: the same structure that widens the margin on the way up would compress it just as fast if revenue fell short.</p>

<h2>Cost-to-revenue ratio — both companies</h2>

<PfChart option={optRatio} height={340} />

<p>The two companies sit at different points of the same curve. <strong>PixFlow</strong> is early: its ratio falls <strong>237 points</strong> over the window as revenue catches up with a cost base built ahead of it. <strong>NovaPay Finance</strong> is already mature — its ratio moves only <strong>6 points</strong>, from 54% to 48%, because revenue and costs now grow at similar speeds. A young company's case rests on the slope; a mature one's on the level.</p>

<h2>Where NovaPay Finance's costs go</h2>

<PfChart option={optComp("NovaPay Finance")} height={340} />

<p>The largest itemized line is <strong>Operations Expenses</strong> at <strong>21%</strong> of 2029 costs; the fastest-growing from 2026 is <strong>People Expenses</strong> at 2.1%/yr. Sales &amp; marketing shrinks from <strong>3.2%</strong> to <strong>1.0%</strong> of costs — the model assumes growth without paid acquisition, which is why its client curve is an organic floor. <strong>63%</strong> of NovaPay Finance's costs aren't broken out at this summary level (the gray block), so this covers only part of the base.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Profitability here is a question of scale, not of pricing.</strong> Both companies' margins improve because revenue outgrows a slow-moving cost base, not because costs are cut.</li>
<li><strong>PixFlow's case depends on the growth actually arriving</strong> — the break-even year moves if revenue lands below plan, since the costs are committed either way. The Plan vs. Actual tab is the first check on that.</li>
<li><strong>The itemized lines are a partial view</strong> — read the composition as a guide to the named lines, not the full cost structure.</li>
</ul>
{/if}

</Tab>
<Tab label="Clients & Volume">

<h2>Clients & volume — where the growth comes from</h2>

<p>Volume grows either because there are <strong>more clients</strong> or because <strong>each client moves more</strong> — and the two mean very different businesses. This tab splits the forecast along that line. The 2025 client count is the actual balance when the model was built, and 2026–2029 are year-end projections — so growth is measured from <strong>2026</strong>, comparing year-end to year-end.</p>

<ButtonGroup name=cv_company title="Company" color="#8b5cf6">
<ButtonGroupItem valueLabel="PixFlow" value="PixFlow" default />
<ButtonGroupItem valueLabel="NovaPay Finance" value="NovaPay Finance" />
</ButtonGroup>

{#if inputs.cv_company === "PixFlow"}

<KpiGrid cards={[{"label": "Retail clients, 2026 → 2029", "value": "1.04×"}, {"label": "Institutional clients, 2026 → 2029", "value": "5.06×"}, {"label": "Volume per client", "value": "2.16×"}, {"label": "Revenue per client (yearly)", "value": "2.74×"}]} />

<PfChart option={optClients("PixFlow")} height={360} title={"PixFlow — indexed, 2026 = 100"} />

<p><strong>PixFlow</strong> grows by <strong>depth, not breadth.</strong> Retail clients peak in <strong>2027</strong> and then ease back, ending at 1.04× 2026, while institutional clients multiply <strong>5.1×</strong> — their share of the base rises from 3% to <strong>14%</strong>. Each client moves <strong>2.2×</strong> as much and brings <strong>2.7×</strong> the revenue, with the take rate itself +27%. Total clients only grow 1.17×, so the model is describing a change of mix — toward larger, business clients — rather than a bigger base.</p>

<h2>Both companies side by side — 2026 → 2029 multiple</h2>

<PfChart option={optMult} height={340} />

<p>Volume = clients × volume per client, so each company's volume growth splits cleanly into the two bars above. <strong>PixFlow</strong>: 1.17× clients × 2.16× per client = <strong>2.53×</strong> volume. <strong>NovaPay Finance</strong>: 3.42× clients × 0.33× per client = <strong>1.14×</strong> volume. The two companies reach growth from opposite ends — one by deepening each relationship, the other by adding relationships that are each worth less. Neither is better on its own: depth concentrates revenue in fewer accounts, breadth dilutes it but spreads the risk.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Client count alone misreads both companies.</strong> One grows revenue with a flat-to-falling retail base; the other grows its base far faster than its revenue.</li>
<li><strong>Revenue per client (yearly) is the metric to watch.</strong> It's where the two strategies diverge, and where the Scenario Comparison tab shows the model is thinnest.</li>
<li><strong>All of it is organic.</strong> Neither company has run paid acquisition in this model, so the client curves are what the existing channels deliver, not a ceiling.</li>
</ul>

<p class="pf-caption">Clients = retail + institutional, end of period. Per-client figures divide the year's volume or revenue by end-of-year clients. Measured from 2026, year-end to year-end.</p>

{:else if inputs.cv_company === "NovaPay Finance"}

<KpiGrid cards={[{"label": "Retail clients, 2026 → 2029", "value": "3.42×"}, {"label": "Institutional clients, 2026 → 2029", "value": "5.05×"}, {"label": "Volume per client", "value": "0.33×"}, {"label": "Revenue per client (yearly)", "value": "0.33×"}]} />

<PfChart option={optClients("NovaPay Finance")} height={360} title={"NovaPay Finance — indexed, 2026 = 100"} />

<p><strong>NovaPay Finance</strong> grows by <strong>breadth.</strong> Retail clients multiply <strong>3.4×</strong> and carry almost all of it — institutional clients stay at 0.3% of the base. Each client moves less as the base widens (volume per client <strong>0.33×</strong>), and with the take rate unchanged, revenue per client (yearly) follows it down to <strong>0.33×</strong>. That's the mass-market pattern: newer clients are smaller than the early ones, so growth comes from count.</p>

<h2>Both companies side by side — 2026 → 2029 multiple</h2>

<PfChart option={optMult} height={340} />

<p>Volume = clients × volume per client, so each company's volume growth splits cleanly into the two bars above. <strong>PixFlow</strong>: 1.17× clients × 2.16× per client = <strong>2.53×</strong> volume. <strong>NovaPay Finance</strong>: 3.42× clients × 0.33× per client = <strong>1.14×</strong> volume. The two companies reach growth from opposite ends — one by deepening each relationship, the other by adding relationships that are each worth less. Neither is better on its own: depth concentrates revenue in fewer accounts, breadth dilutes it but spreads the risk.</p>

<h2>What to take from this</h2>

<ul>
<li><strong>Client count alone misreads both companies.</strong> One grows revenue with a flat-to-falling retail base; the other grows its base far faster than its revenue.</li>
<li><strong>Revenue per client (yearly) is the metric to watch.</strong> It's where the two strategies diverge, and where the Scenario Comparison tab shows the model is thinnest.</li>
<li><strong>All of it is organic.</strong> Neither company has run paid acquisition in this model, so the client curves are what the existing channels deliver, not a ceiling.</li>
</ul>

<p class="pf-caption">Clients = retail + institutional, end of period. Per-client figures divide the year's volume or revenue by end-of-year clients. Measured from 2026, year-end to year-end.</p>
{/if}

</Tab>
<Tab label="Plan vs. Actual">

<h2>PixFlow Bridge revenue — first out-of-sample check</h2>

<p>A projection is only as good as its first contact with reality. PixFlow's revenue model was built in <strong>2025-11</strong>, seeded with realized figures through <strong>2025-07</strong> — so those months match by construction and prove nothing. The honest test is the months <em>after</em> it was built: <strong>2025-12</strong> and <strong>2026-01</strong>, for <strong>Bridge revenue</strong>, against the <strong>Conservative</strong> scenario. <strong>2025-10</strong> is real too — after the seed, before the model was built — and shown for context. Every point is indexed to that month's plan = 100, so the chart shows real ratios — no absolute figure is published.</p>

<KpiGrid cards={[{"label": "Actual ÷ plan, 2025-12", "value": "2.8×"}, {"label": "Actual ÷ plan, 2026-01", "value": "2.4×"}, {"label": "Bridge volume vs. Jan–Jul 2025 avg", "value": "3.0×"}, {"label": "Bridge take rate vs. Jan–Jul 2025", "value": "-13%"}]} />

<PfChart option={optPva} height={380} title={"Bridge revenue, indexed to plan = 100"} />

<p class="pf-caption">Aug 2025, Sep 2025, Nov 2025 come from the gap rule used across the app — the higher of the real-month median and the constant-growth path between the neighboring months, capped between them — checked against internal records. The reading below uses the months with a direct record.</p>

<p><strong>Reading.</strong> After the model was built, realized bridge revenue came in at <strong>2.4× to 2.8×</strong> the Conservative plan — above it in both months, <strong>2.6×</strong> on average. 2025-10, before the model was built, already ran at <strong>2.3×</strong> — the gap opened before the plan was even written.</p>

<p><strong>Why the gap.</strong> The real bridge data on the Blockchain page explains it almost exactly. Against its Jan–Jul 2025 average, bridge <strong>volume</strong> in the post-build months ran <strong>3.0×</strong> higher while the take rate moved -13%, so bridge <strong>revenue</strong> ran <strong>2.6×</strong> higher — close to the 2.6× gap to plan. In other words, the model carried bridge revenue forward at roughly its first-half level, while the business had already grown its bridge volume severalfold. The miss is a volume assumption, not a pricing one.</p>

<p><strong>What it means.</strong> A conservative case is meant to be beaten, so the direction is right — but a 2.6× gap on the first out-of-sample months says the bridge line's growth assumption needs updating, not celebrating, especially since the higher level was already visible in the data before the model was built. It's also consistent with the Scenario Comparison tab, where the model's upside looks under-monetized.</p>

<p><strong>Limits.</strong> 2 post-build months, one product, one scenario. Bridge revenue is volatile month to month, so a few points can't separate a structural shift from a strong stretch. The other product lines have no realized figure for these months reliable enough to compare. The check gets stronger as realized months accumulate.</p>

</Tab>
<Tab label="Data">

<h2>Raw data</h2>

<div class="pf-filters">
<Dropdown name=data_company title="Company" defaultValue="PixFlow">
<DropdownOption value="PixFlow" />
<DropdownOption value="NovaPay Finance" />
</Dropdown>
</div>

<p><strong>2025-2029 base forecast</strong></p>

<DataTable data={fin_yearly_pivot} rows=20>
<Column id=kpi />
<Column id="2025" fmt="#,##0" />
<Column id="2026" fmt="#,##0" />
<Column id="2027" fmt="#,##0" />
<Column id="2028" fmt="#,##0" />
<Column id="2029" fmt="#,##0" />
</DataTable>

<p><strong>5-year scenarios</strong></p>

<DataTable data={fin_scenario_pivot} rows=20>
<Column id=kpi />
<Column id=Conservative fmt="#,##0" />
<Column id=Pessimistic fmt="#,##0" />
<Column id=Optimistic fmt="#,##0" />
</DataTable>

</Tab>
</Tabs>


<section class="pf-end">
<h2>Behind this page</h2>
<p class="pf-end-source"><strong>Data:</strong> Real financial models, company names fictionalized and every figure run through a random per-company operation before publishing.</p>
<details class="pf-details pf-sql-all"><summary>SQL queries (10) — DuckDB, run in your browser</summary>
<details class="pf-sql"><summary><code>fin_trend</code></summary><pre>select * from pixflow.fin_trend</pre></details>
<details class="pf-sql"><summary><code>fin_scenario_index</code></summary><pre>select * from pixflow.fin_scenario_index</pre></details>
<details class="pf-sql"><summary><code>fin_scenario_margin</code></summary><pre>select * from pixflow.fin_scenario_margin</pre></details>
<details class="pf-sql"><summary><code>fin_costs</code></summary><pre>select * from pixflow.fin_costs</pre></details>
<details class="pf-sql"><summary><code>fin_cost_share</code></summary><pre>select * from pixflow.fin_cost_share</pre></details>
<details class="pf-sql"><summary><code>fin_clients_index</code></summary><pre>select * from pixflow.fin_clients_index</pre></details>
<details class="pf-sql"><summary><code>fin_multiples</code></summary><pre>select * from pixflow.fin_multiples</pre></details>
<details class="pf-sql"><summary><code>fin_plan_vs_actual</code></summary><pre>select * from pixflow.fin_plan_vs_actual order by ord</pre></details>
<details class="pf-sql"><summary><code>fin_yearly_pivot</code></summary><pre>select kpi,
  max(case when year = 2025 then value end) as "2025", max(case when year = 2026 then value end) as "2026",
  max(case when year = 2027 then value end) as "2027", max(case when year = 2028 then value end) as "2028",
  max(case when year = 2029 then value end) as "2029"
from pixflow.fin_yearly where company = '&#36;&#123;inputs.data_company.value&#125;' group by kpi order by kpi</pre></details>
<details class="pf-sql"><summary><code>fin_scenario_pivot</code></summary><pre>select kpi,
  max(case when scenario = 'Conservative' then value end) as Conservative,
  max(case when scenario = 'Pessimistic' then value end) as Pessimistic,
  max(case when scenario = 'Optimistic' then value end) as Optimistic
from pixflow.fin_scenario where company = '&#36;&#123;inputs.data_company.value&#125;' group by kpi order by kpi</pre></details>
</details>
<nav class="pf-pager">
<a href="/blockchain"><span>← Previous</span><strong>Blockchain</strong></a>
<a class="next" href="/"><span>Next →</span><strong>Home</strong></a>
</nav>
<p class="pf-caption pf-foot">PixFlow Analytics · Lucas Bastos · Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python. <a href="https://github.com/lucasboliv-coder/pix-analytics-portfolio" target="_blank" rel="noopener">Source code on GitHub</a>.</p>
</section>
