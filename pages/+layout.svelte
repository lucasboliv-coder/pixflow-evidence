<script>
	import '@evidence-dev/tailwind/fonts.css';
	import '../app.css';
	import { EvidenceDefaultLayout } from '@evidence-dev/core-components';
	import { showQueries } from '@evidence-dev/component-utilities/stores';
	export let data;
	// The SQL is listed at the end of each page ("Behind this page"), not inline at the top.
	showQueries.set(false);
</script>

<svelte:head>
	<meta name="color-scheme" content="dark" />
	<meta name="darkreader-lock" />
	<link rel="stylesheet" href="/pixflow.css" />
</svelte:head>

<EvidenceDefaultLayout
	{data}
	title="PixFlow Analytics"
	logo="/logo.svg"
	maxWidth={1240}
	homePageName="Home"
	githubRepo="https://github.com/lucasboliv-coder/pix-analytics-portfolio"
	builtWithEvidence={false}
	hideTOC={true}
	neverShowQueries={true}
>
	<slot slot="content" />
</EvidenceDefaultLayout>

