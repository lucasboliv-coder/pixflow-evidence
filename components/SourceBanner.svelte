<script>
	/** kind: 'real' (masked real data) | 'synthetic' (modeled activity) */
	export let kind = 'real';
	export let title = '';
</script>

<div class="pf-source {kind}">
	<span class="dot"></span>
	<span>{title}</span>
</div>

<style>
	.pf-source {
		display: flex;
		align-items: center;
		gap: 10px;
		margin: 34px 0 12px;
		padding: 11px 16px;
		border-radius: 12px;
		font-weight: 650;
		font-size: 1.02rem;
		letter-spacing: 0.01em;
	}
	.pf-source .dot {
		width: 9px;
		height: 9px;
		border-radius: 50%;
	}
	.pf-source.real {
		color: #ede9fe;
		background: linear-gradient(90deg, rgba(139, 92, 246, 0.28), rgba(139, 92, 246, 0.06));
		border: 1px solid rgba(139, 92, 246, 0.45);
	}
	.pf-source.real .dot { background: #c084fc; box-shadow: 0 0 10px #c084fc; }
	.pf-source.synthetic {
		color: #dbe1ea;
		background: linear-gradient(90deg, rgba(100, 116, 139, 0.30), rgba(100, 116, 139, 0.06));
		border: 1px solid rgba(148, 163, 184, 0.35);
	}
	.pf-source.synthetic .dot { background: #94a3b8; }
</style>
