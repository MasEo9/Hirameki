<script lang="ts">
	import type { Idea, Metadata } from '$lib/types';
	import { 
		Lightbulb, 
		Layers, 
		Folder, 
		Hash, 
		Calendar, 
		Edit3, 
		Trash2, 
		ExternalLink,
		Filter,
		X
	} from 'lucide-svelte';

	interface Props {
		ideas?: Idea[];
		metadata?: Metadata;
		searchQuery?: string;
		onEditIdea?: (idea: Idea) => void;
		onDeleteIdea?: (id: string) => void;
		onLocateInGraph?: (nodeId: string) => void;
	}

	let {
		ideas = [],
		metadata = { areas: [], projects: [], tags: [] },
		searchQuery = '',
		onEditIdea = () => {},
		onDeleteIdea = () => {},
		onLocateInGraph = () => {}
	}: Props = $props();

	let selectedArea = $state<string>('');
	let selectedTag = $state<string>('');

	// Filter ideas
	let filteredIdeas = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		return ideas.filter((idea) => {
			if (selectedArea && idea.area?.toLowerCase() !== selectedArea.toLowerCase()) {
				return false;
			}
			if (selectedTag && !idea.tags.includes(selectedTag.toLowerCase())) {
				return false;
			}
			if (q) {
				const matchContent = idea.content.toLowerCase().includes(q);
				const matchArea = idea.area?.toLowerCase().includes(q);
				const matchProject = idea.project?.toLowerCase().includes(q);
				const matchTags = idea.tags.some((t) => t.toLowerCase().includes(q));
				return matchContent || matchArea || matchProject || matchTags;
			}
			return true;
		});
	});
</script>

<div class="ideas-board-container">
	<!-- Filter Toolbar -->
	<div class="board-filters">
		<!-- Area Filter Pills -->
		<div class="filter-group">
			<span class="filter-title"><Layers size={13} /> Area:</span>
			<button
				class="filter-pill {selectedArea === '' ? 'active' : ''}"
				onclick={() => (selectedArea = '')}
			>
				All
			</button>
			{#each metadata.areas as area}
				<button
					class="filter-pill {selectedArea === area ? 'active' : ''}"
					onclick={() => (selectedArea = selectedArea === area ? '' : area)}
				>
					{area}
				</button>
			{/each}
		</div>

		<!-- Tag Filter Pills -->
		{#if metadata.tags.length > 0}
			<div class="filter-group">
				<span class="filter-title"><Hash size={13} /> Tag:</span>
				<button
					class="filter-pill {selectedTag === '' ? 'active' : ''}"
					onclick={() => (selectedTag = '')}
				>
					All
				</button>
				{#each metadata.tags.slice(0, 10) as tag}
					<button
						class="filter-pill {selectedTag === tag.name ? 'active' : ''}"
						onclick={() => (selectedTag = selectedTag === tag.name ? '' : tag.name)}
					>
						#{tag.name}
					</button>
				{/each}
			</div>
		{/if}

		{#if selectedArea || selectedTag}
			<button
				class="btn btn-ghost btn-xs clear-filters-btn"
				onclick={() => {
					selectedArea = '';
					selectedTag = '';
				}}
			>
				<X size={12} /> Clear Filters
			</button>
		{/if}
	</div>

	<!-- Ideas Grid -->
	<div class="cards-grid">
		{#if filteredIdeas.length === 0}
			<div class="empty-state">
				<p class="empty-text">No ideas found matching the current criteria.</p>
			</div>
		{/if}

		{#each filteredIdeas as idea (idea.id)}
			<div class="idea-card">
				<!-- Header with Area & Project badges -->
				<div class="card-header">
					<div class="meta-badges">
						{#if idea.area}
							<button
								class="badge badge-area clickable"
								onclick={() => (selectedArea = idea.area || '')}
								title="Filter by this area"
							>
								<Layers size={11} />
								{idea.area}
							</button>
						{/if}

						{#if idea.project}
							<span class="badge badge-project">
								<Folder size={11} />
								{idea.project}
							</span>
						{/if}
					</div>

					<div class="card-actions">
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
							onclick={() => onEditIdea(idea)}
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

				<!-- Content -->
				<div class="card-body">
					<p class="card-text">{idea.content}</p>
				</div>

				<!-- Footer with Tags and Date -->
				<div class="card-footer">
					<div class="tags-container">
						{#each idea.tags as tag}
							<button
								class="badge badge-tag clickable {selectedTag === tag ? 'active-tag' : ''}"
								onclick={() => (selectedTag = selectedTag === tag ? '' : tag)}
								title="Filter by #{tag}"
							>
								#{tag}
							</button>
						{/each}
					</div>

					<div class="card-date">
						<Calendar size={11} />
						<span>{idea.created_at ? idea.created_at.slice(0, 10) : ''}</span>
					</div>
				</div>
			</div>
		{/each}
	</div>
</div>

<style>
	.ideas-board-container {
		width: 100%;
		height: 100%;
		display: flex;
		flex-direction: column;
		background: var(--bg-canvas);
		overflow-y: auto;
		padding: 24px;
	}

	.board-filters {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 16px;
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 12px 18px;
		margin-bottom: 24px;
	}

	.filter-group {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
	}

	.filter-title {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: 11px;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: var(--text-muted);
		margin-right: 2px;
	}

	.filter-pill {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-full);
		padding: 3px 9px;
		font-size: 11px;
		font-weight: 600;
		color: var(--text-secondary);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.filter-pill:hover {
		background: var(--bg-surface-hover);
		color: var(--text-primary);
	}

	.filter-pill.active {
		background: var(--primary);
		color: var(--primary-contrast);
		border-color: var(--primary);
	}

	.clear-filters-btn {
		color: var(--text-muted);
	}

	.cards-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
		gap: 18px;
	}

	.empty-state {
		grid-column: 1 / -1;
		text-align: center;
		padding: 60px 0;
		color: var(--text-muted);
	}

	.idea-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 16px;
		display: flex;
		flex-direction: column;
		justify-content: space-between;
		gap: 14px;
		box-shadow: var(--shadow-sm);
		transition: transform var(--transition-fast), border-color var(--transition-fast);
	}

	.idea-card:hover {
		border-color: var(--border-medium);
		transform: translateY(-2px);
	}

	.card-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 10px;
	}

	.meta-badges {
		display: flex;
		flex-wrap: wrap;
		gap: 6px;
		align-items: center;
	}

	.clickable {
		cursor: pointer;
		transition: opacity var(--transition-fast);
	}

	.clickable:hover {
		opacity: 0.8;
	}

	.active-tag {
		box-shadow: 0 0 0 2px var(--node-tag);
	}

	.card-actions {
		display: flex;
		align-items: center;
		gap: 2px;
	}

	.btn-sm {
		width: 26px;
		height: 26px;
	}

	.card-body {
		flex: 1;
	}

	.card-text {
		font-size: 14px;
		line-height: 1.5;
		color: var(--text-primary);
		font-weight: 500;
	}

	.card-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 12px;
		border-top: 1px solid var(--border-subtle);
		padding-top: 10px;
		flex-wrap: wrap;
	}

	.tags-container {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
	}

	.card-date {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}
</style>
