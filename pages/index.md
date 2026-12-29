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

<h2>About the Author</h2>

<p><strong>Lucas Bastos</strong> — Data Analyst focused on ETL, data modeling and revenue analytics. Currently the first data hire at a crypto-payments fintech, building pipelines and dashboards for PIX, crypto and banking transactions from the ground up; previously in EdTech planning/forecasting and manufacturing BI. This app is a portfolio piece built to showcase that kind of work end-to-end — data generation, modeling, and dashboard design. Each product dashboard (Users, PIX, Blockchain) opens with a block of real operating data, mathematically masked, followed by a synthetic transaction-level history calibrated to it; Financial Projections runs on real financial models, masked the same way (see the disclaimer below).</p>

</div>
<div class="pf-links">
{#each LINKS as [label, url]}
<a href={url} target="_blank" rel="noopener">{label}</a>
{/each}
</div>
</div>

<hr/>

<h1>PixFlow Analytics — PixFlow & NovaPay Finance</h1>

<p>Data Analyst portfolio project — product and financial dashboards for two fictional companies of a payments/crypto fintech group, <strong>PixFlow</strong> and <strong>NovaPay Finance</strong>.</p>

<PfCallout kind="info"><p><strong>Two different kinds of "not real" in this app — worth telling apart.</strong> The transaction-level views on Users, PIX and Blockchain are synthetic: generated algorithmically (<code>data_gen/generator.py</code>, fixed seed). PixFlow itself is a fictional brand created for this portfolio. <strong>Each of those pages opens with a block of real data</strong> — monthly aggregates only, with counts and dollar amounts masked and growth rates, shares and conversion rates kept real. <strong>Financial Projections</strong> is different: it's real data. Company names are fictionalized, and every figure has been run through a random, per-company mathematical operation — generated once and never recorded, including by me — before publishing. Growth rates and cost/revenue ratios closely track the real model (aside from rounding); the absolute numbers can't be reverse-engineered from what's published. See that page for details.</p></PfCallout>

<h2>Synthetic dataset overview</h2>

<KpiGrid cards={[{"label": "Registered users", "value": "11,182"}, {"label": "PIX volume (in + out)", "value": "R$ 78,138,871"}, {"label": "On-chain volume", "value": "US$ 3,553,305"}, {"label": "Total transactions", "value": "196,187"}]} />

<p><strong>Simulated period:</strong> 01/01/2024 — 03/17/2026</p>

<h2>Dashboards</h2>

<div class="pf-dash">
{#each DASH as [href, t, d, note]}
<a {href}><span class="t">{t}</span><span class="d">{d} <em>({note})</em></span><span class="go">Open dashboard →</span></a>
{/each}
</div>

<hr/>

<p class="pf-caption">Stack: Evidence.dev + DuckDB + ECharts, data prepared in Python (pandas/numpy). <a href="https://github.com/lucasboliv-coder/pix-analytics-portfolio" target="_blank" rel="noopener">Source code on GitHub</a>.</p>
