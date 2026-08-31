<script lang="ts">
	import { appState } from '$lib/stores/app.svelte';
	import IdeasGrid from '$lib/components/IdeasGrid.svelte';
	import KanbanBoard from '$lib/components/KanbanBoard.svelte';
	import GraphVisualizer from '$lib/components/GraphVisualizer.svelte';
	import SystemView from '$lib/components/views/SystemView.svelte';
	import { AlertCircle, RefreshCw } from 'lucide-svelte';
</script>

<div class="page-container">
	{#if appState.error && !appState.health}
		<div class="connection-error-banner">
			<div class="error-content">
				<AlertCircle size={18} />
				<span>Unable to connect to Neo4j backend. Verify that the FastAPI server and Neo4j are running.</span>
			</div>
			<button class="btn btn-secondary btn-sm" onclick={() => appState.loadAllData()}>
				<RefreshCw size={13} class={appState.loading ? 'spin' : ''} />
				<span>Retry</span>
			</button>
		</div>
	{/if}

	<!-- Render only the currently selected workspace view (Ideas Matrix is primary) -->
	{#if appState.activeView === 'ideas'}
		<div class="view-panel animate-fade-in">
			<IdeasGrid
				ideas={appState.ideas}
				tasks={appState.tasks}
				metadata={appState.metadata}
				searchQuery={appState.searchQuery}
				bind:selectedArea={appState.ideasSelectedArea}
				bind:selectedTag={appState.ideasSelectedTag}
				bind:selectedStatus={appState.ideasSelectedStatus}
				onEditIdea={(idea) => appState.openEditIdeaModal(idea)}
				onDeleteIdea={(id) => appState.removeIdea(id)}
				onLocateInGraph={(nodeId) => appState.locateNodeInGraph(nodeId)}
				onUpdateStatus={(id, s) => appState.changeIdeaStatus(id, s)}
				onAddEntry={(id, c) => appState.appendIdeaEntry(id, c)}
				onDeleteEntry={(id, eid) => appState.removeIdeaEntry(id, eid)}
				onEditEntry={(id, eid, c) => appState.editIdeaEntry(id, eid, c)}
				onMergeEntries={(id, eids, c) => appState.mergeIdeaEntries(id, eids, c)}
				onUpdateTaskStatus={(id, s) => appState.changeTaskStatus(id, s)}
			/>
		</div>
	{:else if appState.activeView === 'kanban'}
		<div class="view-panel animate-fade-in">
			<KanbanBoard
				tasks={appState.tasks}
				projects={appState.projects}
				ideas={appState.ideas}
				metadata={appState.metadata}
				searchQuery={appState.searchQuery}
				bind:collapsedSwimlanes={appState.kanbanCollapsedSwimlanes}
				bind:layoutMode={appState.kanbanLayoutMode}
				bind:selectedArea={appState.kanbanSelectedArea}
				bind:selectedProject={appState.kanbanSelectedProject}
				bind:selectedTag={appState.kanbanSelectedTag}
				onUpdateTaskStatus={(id, s) => appState.changeTaskStatus(id, s)}
				onUpdateProjectStatus={(p, s) => appState.changeProjectStatus(p, s)}
				onAddTask={(t) => appState.saveTask(t)}
				onEditTask={(t) => appState.openEditTaskModal(t)}
				onDeleteTask={(id) => appState.removeTask(id)}
				onLocateInGraph={(nodeId) => appState.locateNodeInGraph(nodeId)}
			/>
		</div>
	{:else if appState.activeView === 'graph'}
		<div class="view-panel animate-fade-in">
			<GraphVisualizer
				graphData={appState.graphData}
				searchQuery={appState.searchQuery}
				selectedNode={appState.selectedNode}
				bind:visibleTypes={appState.graphVisibleTypes}
				bind:isPaused={appState.graphIsPaused}
				onNodeSelect={(node) => (appState.selectedNode = node)}
			/>
		</div>
	{:else if appState.activeView === 'system'}
		<div class="view-panel animate-fade-in">
			<SystemView />
		</div>
	{/if}
</div>

<style>
	.page-container {
		width: 100%;
		height: 100%;
		display: flex;
		flex-direction: column;
		position: relative;
		overflow: hidden;
	}

	.view-panel {
		width: 100%;
		height: 100%;
		flex: 1;
		position: relative;
		overflow: hidden;
		display: flex;
		flex-direction: column;
	}

	.connection-error-banner {
		background: rgba(239, 68, 68, 0.15);
		border-bottom: 1px solid rgba(239, 68, 68, 0.3);
		padding: 10px 20px;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		z-index: 20;
		color: #fca5a5;
		font-size: 13px;
	}

	.error-content {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	:global(.spin) {
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		from { transform: rotate(0deg); }
		to { transform: rotate(360deg); }
	}
</style>
