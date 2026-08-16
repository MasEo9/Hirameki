<script lang="ts">
	import type { HierarchyData, HierarchyArea, HierarchyProject, HierarchyIdea, Idea } from '$lib/types';
	import { 
		ChevronDown, 
		ChevronRight, 
		Layers, 
		Folder, 
		Lightbulb, 
		Plus, 
		Edit3, 
		Trash2, 
		ExternalLink,
		Tag as TagIcon
	} from 'lucide-svelte';

	interface Props {
		hierarchy?: HierarchyData;
		searchQuery?: string;
		onEditIdea?: (idea: Idea) => void;
		onDeleteIdea?: (id: string) => void;
		onAddIdeaInProject?: (area: string, project: string) => void;
		onLocateInGraph?: (nodeId: string) => void;
	}

	let {
		hierarchy = { areas: [] },
		searchQuery = '',
		onEditIdea = () => {},
		onDeleteIdea = () => {},
		onAddIdeaInProject = () => {},
		onLocateInGraph = () => {}
	}: Props = $props();

	// Set of expanded keys
	let expandedAreas = $state<Record<string, boolean>>({});
	let expandedProjects = $state<Record<string, boolean>>({});

	// Initialize all expanded by default
	$effect(() => {
		for (const area of hierarchy.areas) {
			if (expandedAreas[area.name] === undefined) {
				expandedAreas[area.name] = true;
			}
			for (const proj of area.projects) {
				const key = `${area.name}::${proj.name}`;
				if (expandedProjects[key] === undefined) {
					expandedProjects[key] = true;
				}
			}
		}
	});

	function toggleArea(name: string) {
		expandedAreas[name] = !expandedAreas[name];
	}

	function toggleProject(areaName: string, projName: string) {
		const key = `${areaName}::${projName}`;
		expandedProjects[key] = !expandedProjects[key];
	}

	function expandAll() {
		for (const area of hierarchy.areas) {
			expandedAreas[area.name] = true;
			for (const proj of area.projects) {
				expandedProjects[`${area.name}::${proj.name}`] = true;
			}
		}
	}

	function collapseAll() {
		for (const area of hierarchy.areas) {
			expandedAreas[area.name] = false;
			for (const proj of area.projects) {
				expandedProjects[`${area.name}::${proj.name}`] = false;
			}
		}
	}

	// Filter hierarchy based on searchQuery
	let filteredAreas = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		if (!q) return hierarchy.areas;

		return hierarchy.areas
			.map((area) => {
				const areaMatches = area.name.toLowerCase().includes(q);
				const matchingProjects = area.projects
					.map((proj) => {
						const projMatches = proj.name.toLowerCase().includes(q);
						const matchingIdeas = proj.ideas.filter((idea) => {
							return (
								idea.content.toLowerCase().includes(q) ||
								idea.tags.some((t) => t.toLowerCase().includes(q))
							);
						});

						if (projMatches || matchingIdeas.length > 0) {
							return {
								...proj,
								ideas: projMatches ? proj.ideas : matchingIdeas
							};
						}
						return null;
					})
					.filter(Boolean) as HierarchyProject[];

				if (areaMatches || matchingProjects.length > 0) {
					return {
						...area,
						projects: areaMatches ? area.projects : matchingProjects
					};
				}
				return null;
			})
			.filter(Boolean) as HierarchyArea[];
	});

	function getTotalIdeas(area: HierarchyArea) {
		return area.projects.reduce((acc, p) => acc + p.ideas.length, 0);
	}
</script>

<div class="hierarchy-container">
	<!-- Toolbar -->
	<div class="tree-toolbar">
		<div class="tree-summary">
			<span class="summary-item">
				<strong>{filteredAreas.length}</strong> Areas
			</span>
			<span class="dot-sep">•</span>
			<span class="summary-item">
				<strong>{filteredAreas.reduce((acc, a) => acc + a.projects.length, 0)}</strong> Projects
			</span>
			<span class="dot-sep">•</span>
			<span class="summary-item">
				<strong>{filteredAreas.reduce((acc, a) => acc + getTotalIdeas(a), 0)}</strong> Ideas
			</span>
		</div>

		<div class="tree-actions">
			<button class="btn btn-ghost btn-xs" onclick={expandAll}>Expand All</button>
			<button class="btn btn-ghost btn-xs" onclick={collapseAll}>Collapse All</button>
		</div>
	</div>

	<!-- Tree View Content -->
	<div class="tree-content">
		{#if filteredAreas.length === 0}
			<div class="tree-empty">
				<p>No matching areas, projects, or ideas found.</p>
			</div>
		{/if}

		{#each filteredAreas as area (area.name)}
			<div class="area-branch">
				<!-- Area Node Header -->
				<!-- svelte-ignore a11y_click_events_have_key_events -->
				<div class="node-header area-header" onclick={() => toggleArea(area.name)} role="button" tabindex="0">
					<div class="header-main">
						<button class="expand-btn" aria-label="Toggle Area">
							{#if expandedAreas[area.name]}
								<ChevronDown size={16} />
							{:else}
								<ChevronRight size={16} />
							{/if}
						</button>
						<span class="node-icon area-icon"><Layers size={14} /></span>
						<span class="node-title area-title">{area.name}</span>
						<span class="badge badge-area">
							{area.projects.length} {area.projects.length === 1 ? 'project' : 'projects'}
						</span>
					</div>

					<div class="header-actions" onclick={(e) => e.stopPropagation()} role="presentation">
						<button
							class="action-btn"
							title="View Area in Graph"
							onclick={() => onLocateInGraph(`area:${area.name}`)}
						>
							<ExternalLink size={13} />
						</button>
					</div>
				</div>

				<!-- Projects Under Area -->
				{#if expandedAreas[area.name]}
					<div class="projects-list">
						{#each area.projects as proj (proj.name)}
							{@const projKey = `${area.name}::${proj.name}`}
							<div class="project-branch">
								<!-- Project Node Header -->
								<!-- svelte-ignore a11y_click_events_have_key_events -->
								<div
									class="node-header project-header"
									onclick={() => toggleProject(area.name, proj.name)}
									role="button"
									tabindex="0"
								>
									<div class="header-main">
										<button class="expand-btn" aria-label="Toggle Project">
											{#if expandedProjects[projKey]}
												<ChevronDown size={14} />
											{:else}
												<ChevronRight size={14} />
											{/if}
										</button>
										<span class="node-icon project-icon"><Folder size={13} /></span>
										<span class="node-title project-title">{proj.name}</span>
										<span class="badge badge-project">
											{proj.ideas.length} {proj.ideas.length === 1 ? 'idea' : 'ideas'}
										</span>
									</div>

									<div class="header-actions" onclick={(e) => e.stopPropagation()} role="presentation">
										<button
											class="action-btn"
											title="Add Idea to Project"
											onclick={() => onAddIdeaInProject(area.name, proj.name)}
										>
											<Plus size={13} />
										</button>
										<button
											class="action-btn"
											title="View Project in Graph"
											onclick={() => onLocateInGraph(`project:${proj.name}`)}
										>
											<ExternalLink size={13} />
										</button>
									</div>
								</div>

								<!-- Ideas Under Project -->
								{#if expandedProjects[projKey]}
									<div class="ideas-list">
										{#if proj.ideas.length === 0}
											<div class="empty-ideas-placeholder">
												<span>No ideas in this project yet.</span>
												<button
													class="btn btn-ghost btn-xs text-primary"
													onclick={() => onAddIdeaInProject(area.name, proj.name)}
												>
													<Plus size={12} /> Add First Idea
												</button>
											</div>
										{/if}

										{#each proj.ideas as idea (idea.id)}
											<div class="idea-item-card">
												<div class="idea-icon">
													<Lightbulb size={14} />
												</div>

												<div class="idea-main">
													<p class="idea-content-text">{idea.content}</p>
													<div class="idea-footer">
														<div class="tag-badges-row">
															{#each idea.tags as tag}
																<span class="badge badge-tag">
																	#{tag}
																</span>
															{/each}
														</div>
														<span class="idea-date">
															{idea.created_at ? idea.created_at.slice(0, 10) : ''}
														</span>
													</div>
												</div>

												<div class="idea-actions-row">
													<button
														class="btn btn-ghost btn-icon btn-sm"
														title="View in Graph"
														onclick={() => onLocateInGraph(`idea:${idea.id}`)}
													>
														<ExternalLink size={13} />
													</button>
													<button
														class="btn btn-ghost btn-icon btn-sm"
														title="Edit Idea"
														onclick={() => onEditIdea({
															id: idea.id,
															content: idea.content,
															created_at: idea.created_at,
															area: area.name,
															project: proj.name,
															tags: idea.tags
														})}
													>
														<Edit3 size={13} />
													</button>
													<button
														class="btn btn-ghost btn-icon btn-sm btn-danger-hover"
														title="Delete Idea"
														onclick={() => onDeleteIdea(idea.id)}
													>
														<Trash2 size={13} />
													</button>
												</div>
											</div>
										{/each}
									</div>
								{/if}
							</div>
						{/each}
					</div>
				{/if}
			</div>
		{/each}
	</div>
</div>

<style>
	.hierarchy-container {
		width: 100%;
		height: 100%;
		display: flex;
		flex-direction: column;
		background: var(--bg-canvas);
		overflow-y: auto;
		padding: 24px;
	}

	.tree-toolbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding-bottom: 16px;
		margin-bottom: 20px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.tree-summary {
		display: flex;
		align-items: center;
		gap: 8px;
		font-size: 13px;
		color: var(--text-secondary);
	}

	.dot-sep {
		color: var(--text-muted);
	}

	.btn-xs {
		padding: 4px 8px;
		font-size: 11px;
	}

	.tree-content {
		display: flex;
		flex-direction: column;
		gap: 16px;
		max-width: 960px;
		width: 100%;
		margin: 0 auto;
	}

	.tree-empty {
		text-align: center;
		padding: 48px;
		color: var(--text-muted);
	}

	.area-branch {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		overflow: hidden;
	}

	.node-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 12px 16px;
		cursor: pointer;
		user-select: none;
		transition: background-color var(--transition-fast);
	}

	.area-header {
		background: var(--bg-surface-elevated);
		border-bottom: 1px solid var(--border-subtle);
	}

	.area-header:hover {
		background: var(--bg-surface-hover);
	}

	.header-main {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.expand-btn {
		background: transparent;
		border: none;
		color: var(--text-secondary);
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 0;
	}

	.node-icon {
		display: flex;
		align-items: center;
		justify-content: center;
	}
	.area-icon { color: var(--node-area); }
	.project-icon { color: var(--node-project); }

	.area-title {
		font-size: 14px;
		font-weight: 700;
		text-transform: capitalize;
		color: var(--text-primary);
	}

	.header-actions {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.action-btn {
		background: transparent;
		border: 1px solid transparent;
		color: var(--text-muted);
		border-radius: var(--radius-sm);
		width: 26px;
		height: 26px;
		display: flex;
		align-items: center;
		justify-content: center;
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.action-btn:hover {
		background: var(--bg-surface-hover);
		color: var(--text-primary);
		border-color: var(--border-subtle);
	}

	.projects-list {
		padding: 12px 16px;
		display: flex;
		flex-direction: column;
		gap: 10px;
	}

	.project-branch {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		overflow: hidden;
	}

	.project-header {
		background: rgba(245, 158, 11, 0.04);
		padding: 10px 14px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.project-header:hover {
		background: rgba(245, 158, 11, 0.08);
	}

	.project-title {
		font-size: 13px;
		font-weight: 600;
		text-transform: capitalize;
		color: var(--text-primary);
	}

	.ideas-list {
		padding: 10px 14px;
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	.empty-ideas-placeholder {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 8px 12px;
		font-size: 12px;
		color: var(--text-muted);
	}

	.text-primary {
		color: var(--primary);
	}

	.idea-item-card {
		display: flex;
		align-items: flex-start;
		gap: 12px;
		padding: 10px 12px;
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		transition: border-color var(--transition-fast);
	}

	.idea-item-card:hover {
		border-color: var(--border-medium);
	}

	.idea-icon {
		color: var(--node-idea);
		margin-top: 2px;
		flex-shrink: 0;
	}

	.idea-main {
		flex: 1;
		min-width: 0;
	}

	.idea-content-text {
		font-size: 13px;
		color: var(--text-primary);
		line-height: 1.4;
		margin-bottom: 6px;
	}

	.idea-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		flex-wrap: wrap;
	}

	.tag-badges-row {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
	}

	.idea-date {
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.idea-actions-row {
		display: flex;
		align-items: center;
		gap: 2px;
	}

	.btn-sm {
		width: 28px;
		height: 28px;
	}
</style>
