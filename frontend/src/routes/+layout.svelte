<script lang="ts">
	import '../app.css';
	import { onMount } from 'svelte';
	import { appState } from '$lib/stores/app.svelte';
	import AppShell from '$lib/components/layout/AppShell.svelte';

	let { children } = $props();

	onMount(() => {
		appState.loadAllData();
	});
</script>

<svelte:head>
	<title>Knowledge Matrix | Neo4j Explorer</title>
	<meta name="description" content="Production-grade Knowledge Graph & Workflow Matrix" />
</svelte:head>

<AppShell>
	{@render children()}
</AppShell>
