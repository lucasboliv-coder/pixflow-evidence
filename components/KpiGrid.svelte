<script>
	/** cards: [{ label, value, delta?, positive? }] — same fields as theme.style.kpi_grid */
	export let cards = [];
</script>

<div class="pf-kpis" style="--n:{Math.min(cards.length, 5)}">
	{#each cards as c}
		<div class="pf-kpi">
			<div class="pf-kpi-label">{c.label}</div>
			<div class="pf-kpi-value" class:pos={c.positive === true || c.positive === 'True'}
				class:neg={c.positive === false || c.positive === 'False'}>{c.value}</div>
			{#if c.delta}<div class="pf-kpi-delta">{c.delta}</div>{/if}
		</div>
	{/each}
</div>

<style>
	.pf-kpis {
		display: grid;
		grid-template-columns: repeat(var(--n), minmax(0, 1fr));
		gap: 14px;
		margin: 18px 0 22px;
	}
	@media (max-width: 900px) {
		.pf-kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
	}
	.pf-kpi {
		position: relative;
		overflow: hidden;
		padding: 16px 18px 15px;
		border-radius: 14px;
		background: linear-gradient(160deg, rgba(139, 92, 246, 0.10), rgba(23, 19, 31, 0.92) 55%);
		border: 1px solid rgba(139, 92, 246, 0.22);
		box-shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
	}
	.pf-kpi::before {
		content: '';
		position: absolute;
		inset: 0 0 auto 0;
		height: 2px;
		background: linear-gradient(90deg, #8b5cf6, #c084fc);
		opacity: 0.85;
	}
	.pf-kpi-label {
		font-size: 0.74rem;
		letter-spacing: 0.04em;
		text-transform: uppercase;
		color: #a7a1c2;
		line-height: 1.35;
	}
	.pf-kpi-value {
		margin-top: 8px;
		font-size: clamp(1.1rem, 1.9vw, 1.55rem);
		font-weight: 650;
		color: #f4f2fb;
		font-variant-numeric: tabular-nums;
		line-height: 1.15;
	}
	.pf-kpi-value.pos { color: #4ade80; }
	.pf-kpi-value.neg { color: #f87171; }
	.pf-kpi-delta {
		margin-top: 4px;
		font-size: 0.8rem;
		color: #c4b5fd;
	}
</style>
