<script>
	/** A highlighted note (st.info / st.warning in the Streamlit app). Content goes in the slot. */
	export let kind = 'info';
</script>

<div class="pf-callout {kind}"><slot /></div>

<style>
	.pf-callout {
		margin: 16px 0 20px;
		padding: 14px 18px;
		border-radius: 12px;
		background: rgba(139, 92, 246, 0.08);
		border: 1px solid rgba(139, 92, 246, 0.22);
		border-left: 4px solid #8b5cf6;
		color: #dcd8ec;
		line-height: 1.6;
	}
	.pf-callout.warning { border-left-color: #c98a10; background: rgba(201, 138, 16, 0.07); border-color: rgba(201, 138, 16, 0.25); }
	.pf-callout :global(p) { margin: 0; }
</style>
