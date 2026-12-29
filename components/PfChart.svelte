<script>
	/**
	 * ECharts wrapper with the PixFlow dark theme (same tokens as theme/charts.py):
	 * no x grid, faint y grid, no axis lines, muted axis labels, dark tooltip.
	 * `option` is a plain ECharts option; theme defaults are merged under it.
	 */
	import { onMount, onDestroy } from 'svelte';
	import * as echarts from 'echarts';
	let el;
	let chart;
	let ro;
	export let option = {};
	export let height = 340;
	export let title = undefined;

	const INK2 = '#c9c4dc';
	const MUTED = '#8f8aa6';
	const GRID = 'rgba(255,255,255,0.06)';

	function axis(a, isX) {
		const base = {
			axisLine: { show: false },
			axisTick: { show: false },
			axisLabel: { color: MUTED, fontSize: 11 },
			splitLine: { show: !isX, lineStyle: { color: GRID } },
			nameTextStyle: { color: MUTED, fontSize: 11 }
		};
		const merge = (x) => ({
			...base,
			...x,
			axisLabel: { ...base.axisLabel, ...(x?.axisLabel || {}) },
			splitLine: { ...base.splitLine, ...(x?.splitLine || {}) }
		});
		return Array.isArray(a) ? a.map(merge) : merge(a || {});
	}

	$: themed = {
		backgroundColor: 'transparent',
		animationDuration: 500,
		textStyle: { fontFamily: 'Inter, system-ui, sans-serif', color: INK2 },
		color: ['#8b5cf6', '#e5673a', '#0fa396', '#c98a10', '#db4f9a', '#4f8de0'],
		grid: { left: 8, right: 18, top: title ? 46 : 30, bottom: 8, containLabel: true, ...(option.grid || {}) },
		legend: option.legend === false ? { show: false } : {
			top: title ? 22 : 0, right: 0, icon: 'roundRect', itemWidth: 12, itemHeight: 8,
			textStyle: { color: INK2, fontSize: 12 }, ...(option.legend || {})
		},
		tooltip: {
			trigger: 'axis', backgroundColor: 'rgba(20,17,28,0.96)', borderColor: 'rgba(139,92,246,0.45)',
			textStyle: { color: '#ece9f6', fontSize: 12 }, axisPointer: { type: 'line', lineStyle: { color: 'rgba(196,181,253,0.45)' } },
			...(option.tooltip || {})
		},
		title: title ? { text: title, left: 0, top: 0, textStyle: { color: '#ece9f6', fontSize: 14, fontWeight: 600 } } : undefined,
		...Object.fromEntries(Object.entries(option).filter(([k]) => !['grid', 'legend', 'tooltip', 'xAxis', 'yAxis'].includes(k))),
		xAxis: axis(option.xAxis, true),
		yAxis: axis(option.yAxis, false)
	};

	onMount(() => {
		chart = echarts.init(el, null, { renderer: 'svg' });
		chart.setOption(themed, true);
		ro = new ResizeObserver(() => chart && chart.resize());
		ro.observe(el);
	});
	onDestroy(() => {
		ro && ro.disconnect();
		chart && chart.dispose();
	});
	$: if (chart && themed) chart.setOption(themed, true);
</script>

<div class="pf-panel">
	<div bind:this={el} style="width:100%;height:{height}px"></div>
</div>
