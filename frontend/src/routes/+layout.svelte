<script lang="ts">
	import '../app.css';
	let { children } = $props();
</script>

<svelte:head>
	<title>Neo4j Graph Explorer</title>
	<meta name="description" content="Interactive Neo4j Knowledge Graph & Idea Matrix Beta" />
</svelte:head>

{@render children()}
