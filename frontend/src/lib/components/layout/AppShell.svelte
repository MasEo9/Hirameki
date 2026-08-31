<script lang="ts">
	import type { Snippet } from 'svelte';
	import Sidebar from './Sidebar.svelte';
	import TopBar from './TopBar.svelte';
	import CommandPalette from './CommandPalette.svelte';
	import ToastContainer from '$lib/components/common/ToastContainer.svelte';
	import IdeaEditorModal from '$lib/components/IdeaEditorModal.svelte';
	import TaskEditorModal from '$lib/components/TaskEditorModal.svelte';
	import ProjectEditorModal from '$lib/components/ProjectEditorModal.svelte';
	import NodeDetailsDrawer from '$lib/components/NodeDetailsDrawer.svelte';
	import { appState } from '$lib/stores/app.svelte';

	interface Props {
		children?: Snippet;
	}

	let { children }: Props = $props();
</script>

<div class="app-layout">
	<Sidebar />

	<div class="main-wrapper">
		<TopBar />

		<main class="content-area">
			{#if children}
				{@render children()}
			{/if}
		</main>
	</div>

	<!-- Modals, Overlays & Drawers -->
	<CommandPalette />
	<ToastContainer />

	<IdeaEditorModal
		isOpen={appState.isIdeaModalOpen}
		initialData={appState.editingIdea}
		metadata={appState.metadata}
		onClose={() => {
			appState.isIdeaModalOpen = false;
			appState.editingIdea = null;
			appState.presetIdeaStatus = undefined;
		}}
		onSave={(payload) => appState.saveIdea(payload)}
	/>

	<TaskEditorModal
		isOpen={appState.isTaskModalOpen}
		initialData={appState.editingTask}
		presetProject={appState.presetTaskProject}
		metadata={appState.metadata}
		onClose={() => {
			appState.isTaskModalOpen = false;
			appState.editingTask = null;
			appState.presetTaskProject = undefined;
		}}
		onSave={(payload) => appState.saveTask(payload)}
	/>

	<ProjectEditorModal
		isOpen={appState.isProjectModalOpen}
		initialData={appState.editingProject}
		presetArea={appState.presetProjectArea}
		presetIdeaId={appState.presetProjectIdeaId}
		ideas={appState.ideas}
		metadata={appState.metadata}
		onClose={() => {
			appState.isProjectModalOpen = false;
			appState.editingProject = null;
			appState.presetProjectArea = undefined;
			appState.presetProjectIdeaId = undefined;
		}}
		onSave={(payload) => appState.saveProject(payload)}
		onDelete={(name) => appState.removeProject(name)}
	/>

	<NodeDetailsDrawer
		node={appState.selectedNode}
		graphData={appState.graphData}
		onClose={() => (appState.selectedNode = null)}
		onSelectNode={(node: any) => (appState.selectedNode = node)}
		onEditIdea={(idea: any) => appState.openEditIdeaModal(idea)}
		onDeleteIdea={(id: string) => appState.removeIdea(id)}
		onAddEntry={(ideaId: string, content: string) => appState.appendIdeaEntry(ideaId, content)}
		onDeleteEntry={(ideaId: string, entryId: string) => appState.removeIdeaEntry(ideaId, entryId)}
		onUpdateStatus={(ideaId: string, status: any) => appState.changeIdeaStatus(ideaId, status)}
		onUpdateTaskStatus={(taskId: string, status: any) => appState.changeTaskStatus(taskId, status)}
		onDeleteTask={(taskId: string) => appState.removeTask(taskId)}
	/>
</div>

<style>
	.app-layout {
		display: flex;
		width: 100vw;
		height: 100vh;
		background: var(--bg-canvas);
		overflow: hidden;
	}

	.main-wrapper {
		flex: 1;
		display: flex;
		flex-direction: column;
		height: 100vh;
		min-width: 0;
		overflow: hidden;
		position: relative;
	}

	.content-area {
		flex: 1;
		position: relative;
		overflow: hidden;
		display: flex;
		flex-direction: column;
	}
</style>
