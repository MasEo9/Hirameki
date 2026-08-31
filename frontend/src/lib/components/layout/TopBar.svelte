<script lang="ts">
	import { appState } from '$lib/stores/app.svelte';
	import { 
		Search, 
		RefreshCw
	} from 'lucide-svelte';

	let isActionsOpen = $state(false);

	const viewTitles: Record<string, { title: string; subtitle: string }> = {
		ideas: { title: 'Ideas Matrix & Journal', subtitle: 'Research notes, thesis statements & idea evolution' },
		kanban: { title: 'Task Workflow', subtitle: 'Interactive Kanban board' },
		graph: { title: 'Graph Canvas', subtitle: 'Force-directed knowledge explorer' },
		system: { title: 'System & Database', subtitle: 'Neo4j metrics & administration' }
	};

	let currentViewInfo = $derived(
		viewTitles[appState.activeView] || { title: 'Workspace', subtitle: 'Knowledge Base' }
	);
</script>

<header class="topbar">
	<div class="topbar-left">
		<div class="view-header">
			<h2 class="view-title">{currentViewInfo.title}</h2>
			<span class="view-subtitle">{currentViewInfo.subtitle}</span>
		</div>
	</div>

	<div class="topbar-center">
		<!-- Global search trigger -->
		<button class="search-trigger" onclick={() => (appState.isCommandPaletteOpen = true)}>
			<Search size={15} class="search-icon" />
			<span class="search-placeholder">Quick search ideas, tasks, projects...</span>
			<div class="search-shortcut">
				<kbd>⌘</kbd><kbd>I</kbd>
			</div>
		</button>
	</div>

	<div class="topbar-right">
		<!-- Refresh Button -->
		<button
			class="btn-icon"
			onclick={() => appState.loadAllData()}
			disabled={appState.loading}
			title="Sync with Neo4j"
		>
			<RefreshCw size={15} class={appState.loading ? 'spin' : ''} />
		</button>
	</div>
</header>

<style>
	.topbar {
		height: var(--header-height);
		background: var(--bg-header);
		backdrop-filter: blur(12px);
		border-bottom: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0 24px;
		gap: 16px;
		position: sticky;
		top: 0;
		z-index: 30;
		user-select: none;
	}

	.topbar-left {
		display: flex;
		align-items: center;
		min-width: 200px;
	}

	.view-header {
		display: flex;
		flex-direction: column;
	}

	.view-title {
		font-size: 15px;
		font-weight: 700;
		color: var(--text-primary);
		line-height: 1.2;
		letter-spacing: -0.01em;
	}

	.view-subtitle {
		font-size: 11px;
		color: var(--text-muted);
	}

	.topbar-center {
		flex: 1;
		max-width: 480px;
	}

	.search-trigger {
		width: 100%;
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 8px 14px;
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		color: var(--text-muted);
		cursor: pointer;
		font-family: var(--font-sans);
		font-size: 13px;
		transition: all var(--transition-fast);
	}

	.search-trigger:hover {
		background: var(--bg-surface-elevated);
		border-color: var(--border-medium);
		color: var(--text-secondary);
	}

	.search-placeholder {
		flex: 1;
		text-align: left;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.search-shortcut {
		display: flex;
		align-items: center;
		gap: 2px;
	}

	.search-shortcut kbd {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-sm);
		padding: 2px 5px;
		font-size: 10px;
		font-weight: 600;
		color: var(--text-secondary);
		font-family: var(--font-mono);
	}

	.topbar-right {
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
