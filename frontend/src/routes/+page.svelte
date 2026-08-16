<script lang="ts">
	import { onMount } from 'svelte';
	import type { 
		GraphData, 
		GraphNode, 
		Idea, 
		HierarchyData, 
		Metadata, 
		HealthStatus, 
		IdeaInput 
	} from '$lib/types';
	import { 
		fetchHealth, 
		fetchGraph, 
		fetchIdeas, 
		fetchHierarchy, 
		fetchMetadata, 
		createIdea, 
		updateIdea, 
		deleteIdea, 
		seedDemoData, 
		clearDatabase 
	} from '$lib/api';

	import Navbar from '$lib/components/Navbar.svelte';
	import GraphVisualizer from '$lib/components/GraphVisualizer.svelte';
	import HierarchyExplorer from '$lib/components/HierarchyExplorer.svelte';
	import IdeasGrid from '$lib/components/IdeasGrid.svelte';
	import IdeaEditorModal from '$lib/components/IdeaEditorModal.svelte';
	import NodeDetailsDrawer from '$lib/components/NodeDetailsDrawer.svelte';

	// App State
	let activeView = $state<'graph' | 'tree' | 'grid'>('graph');
	let searchQuery = $state('');
	let loading = $state(false);
	let error = $state<string | null>(null);
	let toastMessage = $state<string | null>(null);

	// Data States
	let health = $state<HealthStatus | null>(null);
	let graphData = $state<GraphData>({ nodes: [], links: [] });
	let ideas = $state<Idea[]>([]);
	let hierarchy = $state<HierarchyData>({ areas: [] });
	let metadata = $state<Metadata>({ areas: [], projects: [], tags: [] });

	// Interactive selection states
	let selectedNode = $state<GraphNode | null>(null);
	let isIdeaModalOpen = $state(false);
	let editingIdea = $state<Idea | null>(null);

	function showToast(msg: string) {
		toastMessage = msg;
		setTimeout(() => {
			if (toastMessage === msg) toastMessage = null;
		}, 3500);
	}

	async function loadAllData() {
		loading = true;
		error = null;
		try {
			const [healthRes, graphRes, ideasRes, hierRes, metaRes] = await Promise.all([
				fetchHealth().catch(() => null),
				fetchGraph().catch(() => ({ nodes: [], links: [] })),
				fetchIdeas().catch(() => []),
				fetchHierarchy().catch(() => ({ areas: [] })),
				fetchMetadata().catch(() => ({ areas: [], projects: [], tags: [] }))
			]);

			health = healthRes;
			graphData = graphRes;
			ideas = ideasRes;
			hierarchy = hierRes;
			metadata = metaRes;
		} catch (err: any) {
			error = err.message || 'Error connecting to Neo4j backend';
		} finally {
			loading = false;
		}
	}

	async function handleSaveIdea(payload: IdeaInput) {
		if (payload.id) {
			await updateIdea(payload.id, {
				content: payload.content,
				area: payload.area,
				project: payload.project,
				tags: payload.tags
			});
			showToast('Idea updated successfully!');
		} else {
			await createIdea(payload);
			showToast('New idea saved to Neo4j graph!');
		}
		await loadAllData();
	}

	async function handleDeleteIdea(id: string) {
		if (!confirm('Are you sure you want to delete this idea from the Neo4j graph?')) {
			return;
		}
		try {
			await deleteIdea(id);
			showToast('Idea deleted from graph.');
			if (selectedNode && (selectedNode.id === `idea:${id}` || selectedNode.properties?.id === id)) {
				selectedNode = null;
			}
			await loadAllData();
		} catch (err: any) {
			alert(err.message || 'Failed to delete idea');
		}
	}

	async function handleSeedDemo() {
		if (!confirm('Seed sample demo ideas into Neo4j graph?')) return;
		loading = true;
		try {
			await seedDemoData();
			showToast('Sample dataset loaded!');
			await loadAllData();
		} catch (err: any) {
			alert(err.message || 'Failed to seed sample data');
		} finally {
			loading = false;
		}
	}

	async function handleClearDb() {
		if (!confirm('⚠️ WARNING: This will detach and delete ALL nodes and relationships in Neo4j. Continue?')) {
			return;
		}
		loading = true;
		try {
			await clearDatabase();
			showToast('Graph cleared.');
			selectedNode = null;
			await loadAllData();
		} catch (err: any) {
			alert(err.message || 'Failed to clear graph');
		} finally {
			loading = false;
		}
	}

	function handleOpenNewIdea(presetArea = '', presetProject = '') {
		editingIdea = presetArea || presetProject ? {
			id: '',
			content: '',
			created_at: '',
			area: presetArea,
			project: presetProject,
			tags: []
		} : null;
		isIdeaModalOpen = true;
	}

	function handleEditIdea(idea: Idea) {
		editingIdea = idea;
		isIdeaModalOpen = true;
	}

	function handleLocateInGraph(nodeId: string) {
		activeView = 'graph';
		const target = graphData.nodes.find((n) => n.id === nodeId);
		if (target) {
			selectedNode = target;
		}
	}

	onMount(() => {
		loadAllData();
	});
</script>

<div class="app-layout">
	<!-- Navbar Header -->
	<Navbar
		bind:activeView
		bind:searchQuery
		{health}
		{loading}
		onOpenNewIdea={() => handleOpenNewIdea()}
		onSeedDemo={handleSeedDemo}
		onClearDb={handleClearDb}
		onRefresh={loadAllData}
	/>

	<!-- Toast Notification Banner -->
	{#if toastMessage}
		<div class="toast-banner" role="status">
			<span class="toast-dot"></span>
			<span>{toastMessage}</span>
		</div>
	{/if}

	<!-- Main Workspace View -->
	<main class="workspace-main">
		{#if activeView === 'graph'}
			<GraphVisualizer
				{graphData}
				{searchQuery}
				{selectedNode}
				onNodeSelect={(node) => (selectedNode = node)}
			/>
		{:else if activeView === 'tree'}
			<HierarchyExplorer
				{hierarchy}
				{searchQuery}
				onEditIdea={handleEditIdea}
				onDeleteIdea={handleDeleteIdea}
				onAddIdeaInProject={(area, project) => handleOpenNewIdea(area, project)}
				onLocateInGraph={handleLocateInGraph}
			/>
		{:else if activeView === 'grid'}
			<IdeasGrid
				{ideas}
				{metadata}
				{searchQuery}
				onEditIdea={handleEditIdea}
				onDeleteIdea={handleDeleteIdea}
				onLocateInGraph={handleLocateInGraph}
			/>
		{/if}
	</main>

	<!-- Slide-over details drawer for selected node -->
	<NodeDetailsDrawer
		node={selectedNode}
		{graphData}
		onClose={() => (selectedNode = null)}
		onSelectNode={(node) => (selectedNode = node)}
		onEditIdea={handleEditIdea}
		onDeleteIdea={handleDeleteIdea}
		onAddIdeaInProject={(area, project) => handleOpenNewIdea(area, project)}
	/>

	<!-- Idea Create & Edit Modal -->
	<IdeaEditorModal
		isOpen={isIdeaModalOpen}
		initialData={editingIdea}
		{metadata}
		onClose={() => {
			isIdeaModalOpen = false;
			editingIdea = null;
		}}
		onSave={handleSaveIdea}
	/>
</div>

<style>
	.app-layout {
		display: flex;
		flex-direction: column;
		height: 100vh;
		width: 100vw;
		background: var(--bg-canvas);
		overflow: hidden;
		position: relative;
	}

	.workspace-main {
		flex: 1;
		height: calc(100vh - 64px);
		position: relative;
		overflow: hidden;
	}

	.toast-banner {
		position: absolute;
		top: 76px;
		right: 24px;
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-medium);
		color: var(--text-primary);
		padding: 10px 16px;
		border-radius: var(--radius-md);
		font-size: 13px;
		font-weight: 600;
		box-shadow: var(--shadow-lg);
		z-index: 999;
		display: flex;
		align-items: center;
		gap: 8px;
		animation: toastSlide 0.25s cubic-bezier(0.16, 1, 0.3, 1);
	}

	.toast-dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: var(--success);
		box-shadow: 0 0 8px var(--success);
	}

	@keyframes toastSlide {
		from {
			opacity: 0;
			transform: translateY(-8px) scale(0.96);
		}
		to {
			opacity: 1;
			transform: translateY(0) scale(1);
		}
	}
</style>
