<script lang="ts">
	import { appState, type AppView } from '$lib/stores/app.svelte';
	import { 
		Network, 
		Kanban, 
		Lightbulb, 
		Database, 
		PanelLeftClose, 
		PanelLeftOpen
	} from 'lucide-svelte';

	interface NavItem {
		id: AppView;
		label: string;
		icon: any;
		badge?: number | string;
		color?: string;
	}

	const exploreNav: NavItem[] = $derived([
		{
			id: 'ideas',
			label: 'Ideas Matrix',
			icon: Lightbulb,
			badge: appState.ideas.length || undefined,
			color: '#f59e0b'
		},
		{
			id: 'kanban',
			label: 'Task Board',
			icon: Kanban,
			badge: appState.tasks.length || undefined,
			color: '#ec4899'
		},
		{
			id: 'graph',
			label: 'Graph Canvas',
			icon: Network,
			badge: appState.totalNodes || undefined,
			color: '#38bdf8'
		}
	]);

	const systemNav: NavItem[] = $derived([
		{
			id: 'system',
			label: 'System & DB',
			icon: Database,
			badge: appState.health ? 'Online' : 'Offline'
		}
	]);

	function selectView(view: AppView) {
		appState.setActiveView(view);
	}
</script>

<aside class="sidebar {appState.sidebarCollapsed ? 'collapsed' : ''}">
	<!-- Brand Header -->
	<div class="sidebar-header">
		<button class="brand-btn" onclick={() => appState.setActiveView('ideas')}>
			<div class="brand-logo">
				<Lightbulb size={20} class="brand-icon" />
			</div>
			{#if !appState.sidebarCollapsed}
				<div class="brand-text">
					<span class="brand-title">Knowledge Matrix</span>
					<span class="brand-badge">FastAPI v1</span>
				</div>
			{/if}
		</button>
	</div>

	<!-- Navigation Groups -->
	<div class="sidebar-nav-container">
		<div class="nav-group">
			{#if !appState.sidebarCollapsed}
				<div class="nav-group-title">WORKSPACE</div>
			{/if}
			<nav class="nav-list">
				{#each exploreNav as item (item.id)}
					{@const Icon = item.icon}
					<button
						class="nav-item {appState.activeView === item.id ? 'active' : ''}"
						onclick={() => selectView(item.id)}
						title={appState.sidebarCollapsed ? item.label : undefined}
					>
						<div class="item-icon">
							<Icon size={18} />
						</div>
						{#if !appState.sidebarCollapsed}
							<span class="item-label">{item.label}</span>
							{#if item.badge !== undefined}
								<span class="item-badge">{item.badge}</span>
							{/if}
						{/if}
					</button>
				{/each}
			</nav>
		</div>

		<div class="nav-group">
			{#if !appState.sidebarCollapsed}
				<div class="nav-group-title">INFRASTRUCTURE</div>
			{/if}
			<nav class="nav-list">
				{#each systemNav as item (item.id)}
					{@const Icon = item.icon}
					<button
						class="nav-item {appState.activeView === item.id ? 'active' : ''}"
						onclick={() => selectView(item.id)}
						title={appState.sidebarCollapsed ? item.label : undefined}
					>
						<div class="item-icon">
							<Icon size={18} />
						</div>
						{#if !appState.sidebarCollapsed}
							<span class="item-label">{item.label}</span>
							{#if item.badge !== undefined}
								<span class="item-badge {item.badge === 'Online' ? 'online' : 'offline'}">
									{item.badge}
								</span>
							{/if}
						{/if}
					</button>
				{/each}
			</nav>
		</div>
	</div>

	<!-- Bottom Section / Status & Collapse Toggle -->
	<div class="sidebar-footer">
		{#if !appState.sidebarCollapsed}
			<div class="db-status-pill">
				{#if appState.health}
					<span class="status-dot online"></span>
					<div class="status-info">
						<span class="status-name">Neo4j Database</span>
						<span class="status-meta">{appState.health.node_count} nodes</span>
					</div>
				{:else}
					<span class="status-dot offline"></span>
					<div class="status-info">
						<span class="status-name">Disconnected</span>
						<span class="status-meta">Connecting...</span>
					</div>
				{/if}
			</div>
		{/if}

		<button
			class="btn-icon collapse-toggle"
			onclick={() => appState.setSidebarCollapsed(!appState.sidebarCollapsed)}
			title={appState.sidebarCollapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
		>
			{#if appState.sidebarCollapsed}
				<PanelLeftOpen size={16} />
			{:else}
				<PanelLeftClose size={16} />
			{/if}
		</button>
	</div>
</aside>

<style>
	.sidebar {
		width: var(--sidebar-width);
		height: 100vh;
		background: var(--bg-sidebar);
		border-right: 1px solid var(--border-subtle);
		display: flex;
		flex-direction: column;
		flex-shrink: 0;
		transition: width var(--transition-base);
		user-select: none;
		z-index: 40;
	}

	.sidebar.collapsed {
		width: var(--sidebar-collapsed-width);
	}

	.sidebar-header {
		height: var(--header-height);
		display: flex;
		align-items: center;
		padding: 0 16px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.brand-btn {
		display: flex;
		align-items: center;
		gap: 12px;
		background: transparent;
		border: none;
		color: var(--text-primary);
		cursor: pointer;
		padding: 0;
		text-align: left;
		width: 100%;
	}

	.brand-logo {
		width: 36px;
		height: 36px;
		border-radius: var(--radius-md);
		background: linear-gradient(135deg, rgba(56, 189, 248, 0.2), rgba(14, 165, 233, 0.4));
		border: 1px solid rgba(56, 189, 248, 0.4);
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--primary);
		flex-shrink: 0;
	}

	.brand-text {
		display: flex;
		flex-direction: column;
		min-width: 0;
	}

	.brand-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
		letter-spacing: -0.01em;
		white-space: nowrap;
	}

	.brand-badge {
		font-size: 10px;
		color: var(--primary);
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.05em;
	}

	.sidebar-nav-container {
		flex: 1;
		overflow-y: auto;
		padding: 8px 12px;
		display: flex;
		flex-direction: column;
		gap: 20px;
	}

	.nav-group-title {
		font-size: 10px;
		font-weight: 700;
		color: var(--text-muted);
		letter-spacing: 0.08em;
		padding: 6px 12px;
	}

	.nav-list {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.nav-item {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 9px 12px;
		border-radius: var(--radius-md);
		background: transparent;
		border: 1px solid transparent;
		color: var(--text-secondary);
		cursor: pointer;
		font-size: 13px;
		font-weight: 500;
		transition: all var(--transition-fast);
		width: 100%;
		text-align: left;
	}

	.collapsed .nav-item {
		justify-content: center;
		padding: 10px 0;
	}

	.nav-item:hover {
		background: var(--bg-surface-hover);
		color: var(--text-primary);
	}

	.nav-item.active {
		background: rgba(56, 189, 248, 0.12);
		border-color: rgba(56, 189, 248, 0.25);
		color: var(--primary);
		font-weight: 600;
	}

	.item-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.item-label {
		flex: 1;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.item-badge {
		font-size: 11px;
		padding: 2px 7px;
		border-radius: var(--radius-full);
		background: var(--bg-surface-elevated);
		color: var(--text-muted);
		font-weight: 600;
	}

	.item-badge.online {
		background: rgba(16, 185, 129, 0.15);
		color: var(--success);
	}
	.item-badge.offline {
		background: rgba(239, 68, 68, 0.15);
		color: var(--danger);
	}

	.sidebar-footer {
		padding: 14px 16px;
		border-top: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}

	.collapsed .sidebar-footer {
		justify-content: center;
		padding: 14px 8px;
	}

	.db-status-pill {
		display: flex;
		align-items: center;
		gap: 10px;
		min-width: 0;
	}

	.status-dot {
		width: 8px;
		height: 8px;
		border-radius: var(--radius-full);
		flex-shrink: 0;
	}
	.status-dot.online {
		background: var(--success);
		box-shadow: 0 0 8px var(--success);
	}
	.status-dot.offline {
		background: var(--danger);
	}

	.status-info {
		display: flex;
		flex-direction: column;
		min-width: 0;
	}

	.status-name {
		font-size: 11px;
		font-weight: 600;
		color: var(--text-primary);
		line-height: 1.2;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.status-meta {
		font-size: 10px;
		color: var(--text-muted);
	}

	.collapse-toggle {
		flex-shrink: 0;
	}
</style>
