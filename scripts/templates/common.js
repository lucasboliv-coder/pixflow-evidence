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
