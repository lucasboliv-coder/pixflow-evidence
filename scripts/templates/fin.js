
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
