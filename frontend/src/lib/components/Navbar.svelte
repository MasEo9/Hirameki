<script lang="ts">
	import type { HealthStatus } from '$lib/types';
	import { 
		Network, 
		FolderTree, 
		LayoutGrid, 
		Plus, 
		Database, 
		Trash2, 
		RefreshCw,
		Search,
		CheckCircle2,
		AlertCircle
	} from 'lucide-svelte';

	interface Props {
		activeView?: 'graph' | 'tree' | 'grid';
		searchQuery?: string;
		health?: HealthStatus | null;
		loading?: boolean;
		onOpenNewIdea?: () => void;
		onSeedDemo?: () => void;
		onClearDb?: () => void;
		onRefresh?: () => void;
	}

	let {
		activeView = $bindable<'graph' | 'tree' | 'grid'>('graph'),
		searchQuery = $bindable<string>(''),
		health = null,
		loading = false,
		onOpenNewIdea = () => {},
		onSeedDemo = () => {},
		onClearDb = () => {},
		onRefresh = () => {}
	}: Props = $props();
</script>

<header class="app-header">
	<div class="header-left">
		<div class="brand">
			<div class="brand-icon">
				<Network size={20} class="brand-svg" />
			</div>
			<div class="brand-info">
				<h1 class="brand-title">Neo4j Graph Matrix</h1>
				<div class="status-indicator">
					{#if health}
						<span class="status-dot online"></span>
						<span class="status-text">
							Connected ({health.node_count} nodes, {health.rel_count} links)
						</span>
					{:else}
						<span class="status-dot offline"></span>
						<span class="status-text">Connecting...</span>
					{/if}
				</div>
			</div>
		</div>

		<!-- View Switcher -->
		<nav class="view-nav" aria-label="View Navigation">
			<button
				class="nav-tab {activeView === 'graph' ? 'active' : ''}"
				onclick={() => (activeView = 'graph')}
				title="Interactive Graph Visualizer"
			>
				<Network size={16} />
				<span>Graph Canvas</span>
			</button>

			<button
				class="nav-tab {activeView === 'tree' ? 'active' : ''}"
				onclick={() => (activeView = 'tree')}
				title="Hierarchy Tree View"
			>
				<FolderTree size={16} />
				<span>Area & Project Tree</span>
			</button>

			<button
				class="nav-tab {activeView === 'grid' ? 'active' : ''}"
				onclick={() => (activeView = 'grid')}
				title="Idea Cards Grid"
			>
				<LayoutGrid size={16} />
				<span>Ideas Board</span>
			</button>
		</nav>
	</div>

	<div class="header-right">
		<!-- Search Input -->
		<div class="search-box">
			<Search size={15} class="search-icon" />
			<input
				type="text"
				placeholder="Search ideas, areas, tags..."
				bind:value={searchQuery}
				class="search-input"
			/>
			{#if searchQuery}
				<button class="clear-search" onclick={() => (searchQuery = '')} aria-label="Clear search">
					×
				</button>
			{/if}
		</div>

		<!-- Action Buttons -->
		<button class="btn btn-primary" onclick={onOpenNewIdea}>
			<Plus size={16} />
			<span>New Idea</span>
		</button>

		<div class="btn-group">
			<button
				class="btn btn-secondary btn-icon"
				title="Refresh data from Neo4j"
				onclick={onRefresh}
				disabled={loading}
			>
				<RefreshCw size={15} class={loading ? 'animate-spin' : ''} />
			</button>

			<button
				class="btn btn-secondary btn-icon"
				title="Seed Sample Payloads"
				onclick={onSeedDemo}
			>
				<Database size={15} />
			</button>

			<button
				class="btn btn-ghost btn-icon btn-danger-hover"
				title="Clear Graph"
				onclick={onClearDb}
			>
				<Trash2 size={15} />
			</button>
		</div>
	</div>
</header>

<style>
	.app-header {
		height: 64px;
		background: var(--bg-surface);
		border-bottom: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0 20px;
		gap: 16px;
		z-index: 50;
		position: sticky;
		top: 0;
	}

	.header-left {
		display: flex;
		align-items: center;
		gap: 28px;
	}

	.brand {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.brand-icon {
		width: 36px;
		height: 36px;
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-md);
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--primary);
	}

	.brand-title {
		font-size: 15px;
		font-weight: 700;
		letter-spacing: -0.01em;
		color: var(--text-primary);
		line-height: 1.2;
	}

	.status-indicator {
		display: flex;
		align-items: center;
		gap: 6px;
		margin-top: 1px;
	}

	.status-dot {
		width: 6px;
		height: 6px;
		border-radius: 50%;
	}
	.status-dot.online {
		background-color: var(--success);
		box-shadow: 0 0 8px rgba(16, 185, 129, 0.6);
	}
	.status-dot.offline {
		background-color: var(--danger);
	}

	.status-text {
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.view-nav {
		display: flex;
		align-items: center;
		gap: 4px;
		background: var(--bg-canvas);
		padding: 3px;
		border-radius: var(--radius-md);
		border: 1px solid var(--border-subtle);
	}

	.nav-tab {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 6px 12px;
		font-size: 12px;
		font-weight: 600;
		color: var(--text-secondary);
		background: transparent;
		border: none;
		border-radius: var(--radius-sm);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.nav-tab:hover {
		color: var(--text-primary);
	}

	.nav-tab.active {
		background: var(--bg-surface-elevated);
		color: var(--primary);
		box-shadow: var(--shadow-sm);
	}

	.header-right {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.search-box {
		position: relative;
		display: flex;
		align-items: center;
		width: 240px;
	}

	:global(.search-icon) {
		position: absolute;
		left: 10px;
		color: var(--text-muted);
		pointer-events: none;
	}

	.search-input {
		width: 100%;
		background: var(--bg-input);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 7px 28px 7px 32px;
		font-size: 12px;
		color: var(--text-primary);
		outline: none;
		transition: border-color var(--transition-fast);
	}

	.search-input:focus {
		border-color: var(--border-focus);
	}

	.clear-search {
		position: absolute;
		right: 8px;
		background: transparent;
		border: none;
		color: var(--text-muted);
		font-size: 16px;
		cursor: pointer;
		padding: 0 4px;
	}

	.btn-group {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.btn-danger-hover:hover {
		color: var(--danger);
		background: var(--danger-bg);
	}

	:global(.animate-spin) {
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		from { transform: rotate(0deg); }
		to { transform: rotate(360deg); }
	}

	@media (max-width: 900px) {
		.brand-info {
			display: none;
		}
		.search-box {
			width: 160px;
		}
	}
</style>
