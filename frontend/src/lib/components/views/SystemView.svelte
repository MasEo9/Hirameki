<script lang="ts">
	import { appState } from '$lib/stores/app.svelte';
	import StatCard from '$lib/components/common/StatCard.svelte';
	import Badge from '$lib/components/common/Badge.svelte';
	import { 
		Database, 
		Server, 
		Network, 
		Activity, 
		Sparkles, 
		Trash2, 
		RefreshCw, 
		CheckCircle2, 
		AlertTriangle, 
		Folder, 
		Lightbulb, 
		CheckSquare, 
		Tag, 
		Layers,
		Code2,
		ExternalLink,
		Edit3
	} from 'lucide-svelte';

	let isClearing = $state(false);
	let isSeeding = $state(false);
	let showClearConfirm = $state(false);

	// Count elements by label
	let areaCount = $derived(appState.hierarchy.areas.length || appState.metadata.areas.length);
	let projectCount = $derived(appState.projects.length);
	let ideaCount = $derived(appState.ideas.length);
	let taskCount = $derived(appState.tasks.length);
	let tagCount = $derived(appState.metadata.tags.length);
	let entryCount = $derived(
		appState.ideas.reduce((acc, i) => acc + (i.entries?.length || 0), 0)
	);

	async function handleSeed() {
		isSeeding = true;
		try {
			await appState.seedData();
		} finally {
			isSeeding = false;
		}
	}

	async function handleClear() {
		isClearing = true;
		try {
			await appState.clearData();
			showClearConfirm = false;
		} finally {
			isClearing = false;
		}
	}
</script>

<div class="system-view">
	<div class="view-container">
		<!-- Section: Health & Connection Banner -->
		<div class="health-banner {appState.health ? 'connected' : 'disconnected'}">
			<div class="banner-left">
				<div class="banner-icon">
					{#if appState.health}
						<Server size={24} class="icon-pulse" />
					{:else}
						<AlertTriangle size={24} />
					{/if}
				</div>
				<div class="banner-info">
					<div class="banner-title">
						{appState.health ? 'Neo4j Graph Database Connected' : 'Neo4j Connection Failed'}
					</div>
					<div class="banner-uri">
						Endpoint: <code>{appState.health?.uri || 'neo4j://localhost:7687'}</code>
					</div>
				</div>
			</div>

			<div class="banner-right">
				<button class="btn btn-secondary btn-sm" onclick={() => appState.loadAllData()} disabled={appState.loading}>
					<RefreshCw size={14} class={appState.loading ? 'spin' : ''} />
					<span>Check Health</span>
				</button>
			</div>
		</div>

		<!-- Section: Metrics Overview -->
		<div class="section-block">
			<h3 class="section-title">DATABASE METRICS</h3>
			<div class="stats-grid">
				<StatCard
					title="Total Nodes"
					value={appState.totalNodes}
					subtext="Active database entities"
					icon={Network}
					color="#38bdf8"
				/>
				<StatCard
					title="Relationships"
					value={appState.totalLinks}
					subtext="Directed graph edges"
					icon={Activity}
					color="#10b981"
				/>
				<StatCard
					title="Tasks Completed"
					value={`${appState.completedTasksCount} / ${appState.tasks.length}`}
					subtext="Kanban completion rate"
					icon={CheckSquare}
					color="#ec4899"
				/>
				<StatCard
					title="Semantic Tags"
					value={tagCount}
					subtext="Knowledge taxonomy"
					icon={Tag}
					color="#8b5cf6"
				/>
			</div>
		</div>

		<!-- Section: Entity Breakdown -->
		<div class="section-block">
			<h3 class="section-title">GRAPH ENTITY DISTRIBUTION</h3>
			<div class="distribution-card">
				<div class="dist-row">
					<div class="dist-item">
						<Badge variant="area" size="md">Area</Badge>
						<span class="dist-count">{areaCount}</span>
					</div>
					<div class="dist-item">
						<Badge variant="project" size="md">Project</Badge>
						<span class="dist-count">{projectCount}</span>
					</div>
					<div class="dist-item">
						<Badge variant="idea" size="md">Idea</Badge>
						<span class="dist-count">{ideaCount}</span>
					</div>
					<div class="dist-item">
						<Badge variant="task" size="md">Task</Badge>
						<span class="dist-count">{taskCount}</span>
					</div>
					<div class="dist-item">
						<Badge variant="tag" size="md">Tag</Badge>
						<span class="dist-count">{tagCount}</span>
					</div>
					<div class="dist-item">
						<Badge variant="entry" size="md">Entry</Badge>
						<span class="dist-count">{entryCount}</span>
					</div>
				</div>
			</div>
		</div>

		<!-- Section: Project Inventory & Management -->
		<div class="section-block">
			<div class="section-header-row">
				<h3 class="section-title">ACTIVE PROJECTS INVENTORY ({appState.projects.length})</h3>
			</div>

			<div class="projects-inventory-card">
				{#if appState.projects.length === 0}
					<div class="inventory-empty">No projects created yet.</div>
				{:else}
					<div class="inventory-table">
						{#each appState.projects as proj (proj.name)}
							<div class="inventory-row">
								<div class="inv-col-info">
									<Folder size={15} class="text-project" />
									<span class="inv-proj-name">{proj.name}</span>
									{#if proj.area}
										<Badge variant="area" size="sm">{proj.area}</Badge>
									{/if}
								</div>

								<div class="inv-col-stats">
									<span class="inv-stat-pill">{proj.tasks_count} tasks ({proj.tasks_completed_count} done)</span>
									<span class="inv-stat-pill">{proj.ideas_count} ideas</span>
									<Badge variant={proj.status as any} size="sm">{proj.status}</Badge>
								</div>

								<div class="inv-col-actions">
									<button
										class="btn-icon btn-xs"
										title="Edit Project"
										onclick={() => appState.openEditProjectModal(proj)}
									>
										<Edit3 size={12} />
									</button>
									<button
										class="btn-icon btn-xs danger"
										title="Delete Project"
										onclick={() => {
											if (confirm(`Are you sure you want to delete project "${proj.name}"?`)) {
												appState.removeProject(proj.name);
											}
										}}
									>
										<Trash2 size={12} />
									</button>
								</div>
							</div>
						{/each}
					</div>
				{/if}
			</div>
		</div>

		<!-- Section: Admin & Maintenance Actions -->
		<div class="section-block">
			<h3 class="section-title">ADMINISTRATION & MAINTENANCE</h3>
			<div class="actions-grid">
				<div class="action-card">
					<div class="action-header">
						<div class="action-icon seed-icon">
							<Sparkles size={20} />
						</div>
						<div class="action-info">
							<h4>Seed Sample Data</h4>
							<p>Insert demo areas, projects, ideas, tasks, evolution entries, and tags into Neo4j.</p>
						</div>
					</div>
					<button class="btn btn-primary" onclick={handleSeed} disabled={isSeeding || appState.loading}>
						<Sparkles size={16} />
						<span>{isSeeding ? 'Seeding...' : 'Run Seed Script'}</span>
					</button>
				</div>

				<div class="action-card danger">
					<div class="action-header">
						<div class="action-icon clear-icon">
							<Trash2 size={20} />
						</div>
						<div class="action-info">
							<h4>Clear Database</h4>
							<p>Permanently remove all nodes and relationships from the Neo4j graph.</p>
						</div>
					</div>
					{#if !showClearConfirm}
						<button class="btn btn-danger" onclick={() => (showClearConfirm = true)}>
							<Trash2 size={16} />
							<span>Clear Graph</span>
						</button>
					{:else}
						<div class="confirm-wrap">
							<button class="btn btn-danger" onclick={handleClear} disabled={isClearing}>
								{isClearing ? 'Purging...' : 'Confirm Delete All'}
							</button>
							<button class="btn btn-secondary" onclick={() => (showClearConfirm = false)}>
								Cancel
							</button>
						</div>
					{/if}
				</div>
			</div>
		</div>

		<!-- Section: API Docs & Resources -->
		<div class="section-block">
			<h3 class="section-title">FASTAPI BACKEND & DOCUMENTATION</h3>
			<div class="docs-card">
				<div class="docs-info">
					<div class="docs-title">FastAPI Version 1 REST API</div>
					<p class="docs-desc">Explore interactive Swagger and ReDoc documentation for the Neo4j Knowledge Graph backend.</p>
				</div>
				<div class="docs-links">
					<a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer" class="btn btn-secondary btn-sm">
						<Code2 size={14} />
						<span>Swagger UI</span>
						<ExternalLink size={12} />
					</a>
					<a href="http://127.0.0.1:8000/redoc" target="_blank" rel="noreferrer" class="btn btn-secondary btn-sm">
						<Code2 size={14} />
						<span>ReDoc</span>
						<ExternalLink size={12} />
					</a>
				</div>
			</div>
		</div>
	</div>
</div>

<style>
	.system-view {
		height: 100%;
		overflow-y: auto;
		padding: 24px;
	}

	.view-container {
		max-width: 1000px;
		margin: 0 auto;
		display: flex;
		flex-direction: column;
		gap: 28px;
	}

	.health-banner {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 20px 24px;
		border-radius: var(--radius-lg);
		border: 1px solid var(--border-medium);
		background: var(--bg-surface);
	}

	.health-banner.connected {
		border-color: rgba(16, 185, 129, 0.4);
		background: linear-gradient(135deg, rgba(16, 185, 129, 0.08), rgba(15, 23, 42, 0.9));
	}

	.health-banner.disconnected {
		border-color: rgba(239, 68, 68, 0.4);
		background: linear-gradient(135deg, rgba(239, 68, 68, 0.08), rgba(15, 23, 42, 0.9));
	}

	.banner-left {
		display: flex;
		align-items: center;
		gap: 16px;
	}

	.banner-icon {
		width: 48px;
		height: 48px;
		border-radius: var(--radius-md);
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--success);
	}

	.disconnected .banner-icon {
		color: var(--danger);
	}

	.banner-title {
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.banner-uri {
		font-size: 13px;
		color: var(--text-secondary);
		margin-top: 2px;
	}

	.banner-uri code {
		font-family: var(--font-mono);
		background: var(--bg-surface-elevated);
		padding: 2px 6px;
		border-radius: var(--radius-sm);
		color: var(--primary);
	}

	.section-title {
		font-size: 11px;
		font-weight: 700;
		color: var(--text-muted);
		letter-spacing: 0.08em;
		margin-bottom: 14px;
	}

	.section-header-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 14px;
	}

	.projects-inventory-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 12px;
	}

	.inventory-empty {
		padding: 24px;
		text-align: center;
		color: var(--text-muted);
		font-size: 13px;
	}

	.inventory-table {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.inventory-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 10px 14px;
		border-radius: var(--radius-md);
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		gap: 12px;
	}

	.inv-col-info {
		display: flex;
		align-items: center;
		gap: 10px;
		flex: 1;
		min-width: 0;
	}

	.inv-proj-name {
		font-size: 13.5px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.inv-col-stats {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.inv-stat-pill {
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.inv-col-actions {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.stats-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
		gap: 16px;
	}

	.distribution-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 20px;
	}

	.dist-row {
		display: flex;
		flex-wrap: wrap;
		gap: 20px;
	}

	.dist-item {
		display: flex;
		align-items: center;
		gap: 10px;
		background: var(--bg-surface-elevated);
		padding: 8px 14px;
		border-radius: var(--radius-md);
		border: 1px solid var(--border-subtle);
	}

	.dist-count {
		font-size: 16px;
		font-weight: 800;
		color: var(--text-primary);
		font-family: var(--font-mono);
	}

	.actions-grid {
		display: grid;
		grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
		gap: 16px;
	}

	.action-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 20px;
		display: flex;
		flex-direction: column;
		justify-content: space-between;
		gap: 20px;
	}

	.action-header {
		display: flex;
		gap: 14px;
	}

	.action-icon {
		width: 42px;
		height: 42px;
		border-radius: var(--radius-md);
		display: flex;
		align-items: center;
		justify-content: center;
		flex-shrink: 0;
	}

	.seed-icon {
		background: rgba(56, 189, 248, 0.12);
		color: var(--primary);
		border: 1px solid rgba(56, 189, 248, 0.3);
	}

	.clear-icon {
		background: var(--danger-bg);
		color: var(--danger);
		border: 1px solid var(--danger-border);
	}

	.action-info h4 {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
		margin-bottom: 4px;
	}

	.action-info p {
		font-size: 12px;
		color: var(--text-secondary);
		line-height: 1.4;
	}

	.confirm-wrap {
		display: flex;
		gap: 10px;
	}

	.docs-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 20px;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
	}

	.docs-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
		margin-bottom: 4px;
	}

	.docs-desc {
		font-size: 12px;
		color: var(--text-secondary);
	}

	.docs-links {
		display: flex;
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
