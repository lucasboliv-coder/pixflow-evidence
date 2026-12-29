---
title: PixFlow Analytics
hide_title: true
sidebar_position: 1
---

<script>
	const LINKS = [
		['Resume', 'https://raw.githubusercontent.com/lucasboliv-coder/pix-analytics-portfolio/master/docs/Lucas_Bastos_Resume.pdf'],
		['LinkedIn', 'https://www.linkedin.com/in/lucas-bastos-56756084/'],
		['GitHub', 'https://github.com/lucasboliv-coder'],
		['Email', 'mailto:lucasboliv@gmail.com']
	];
	const DASH = [
		['/users-and-ticket', 'Users & Avg Ticket', 'Active user growth, sign-up → KYC funnel and average ticket by direction.', 'real data, masked + synthetic history'],
		['/pix-traded', 'PIX Traded', 'Fiat volume, rail mix and take rates, weekday pattern, plus status and value×fee views.', 'real data, masked + synthetic history'],
		['/blockchain', 'Blockchain', 'On-chain and bridge activity, by symbol, with year-over-year comparison and status analysis.', 'real data, masked + synthetic history'],
		['/financial-projections', 'Financial Projections', "Revenue, costs and client growth for the group's two companies, projected through 2029 across 3 scenarios.", 'real data, mathematically masked']
	];
</script>

<div class="pf-hero">
<div>

@@EVF:home:0-1@@

</div>
<div class="pf-links">
{#each LINKS as [label, url]}
<a href={url} target="_blank" rel="noopener">{label}</a>
{/each}
</div>
</div>

@@EV:home:6-13@@

<div class="pf-dash">
{#each DASH as [href, t, d, note]}
<a {href}><span class="t">{t}</span><span class="d">{d} <em>({note})</em></span><span class="go">Open dashboard →</span></a>
{/each}
</div>

<hr/>

<p class="pf-caption">Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python (pandas/numpy). <a href="https://github.com/lucasboliv-coder/pix-analytics-portfolio" target="_blank" rel="noopener">Source code on GitHub</a>.</p>
