<script lang="ts">
	import type { Idea, Metadata, IdeaInput } from '$lib/types';
	import { X, Plus, Sparkles, Hash, Layers, Folder, ArrowRight } from 'lucide-svelte';

	interface Props {
		isOpen?: boolean;
		initialData?: Idea | null;
		metadata?: Metadata;
		onClose?: () => void;
		onSave?: (payload: IdeaInput) => Promise<void> | void;
	}

	let {
		isOpen = false,
		initialData = null,
		metadata = { areas: [], projects: [], tags: [] },
		onClose = () => {},
		onSave = async () => {}
	}: Props = $props();

	let content = $state('');
	let area = $state('');
	let project = $state('');
	let tags = $state<string[]>([]);
	let tagInput = $state('');
	let isSubmitting = $state(false);
	let errorMessage = $state('');

	// When initialData changes or modal opens, populate fields
	$effect(() => {
		if (isOpen) {
			if (initialData) {
				content = initialData.content || '';
				area = initialData.area || '';
				project = initialData.project || '';
				tags = [...(initialData.tags || [])];
			} else {
				content = '';
				area = metadata.areas[0] || 'hobby';
				project = '';
				tags = [];
			}
			tagInput = '';
			errorMessage = '';
		}
	});

	function handleAddTag() {
		const clean = tagInput.trim().toLowerCase().replace(/^#+/, '');
		if (clean && !tags.includes(clean)) {
			tags = [...tags, clean];
			tagInput = '';
		}
	}

	function handleTagKeyDown(e: KeyboardEvent) {
		if (e.key === 'Enter' || e.key === ',') {
			e.preventDefault();
			handleAddTag();
		} else if (e.key === 'Backspace' && !tagInput && tags.length > 0) {
			tags = tags.slice(0, -1);
		}
	}

	function removeTag(tagToRemove: string) {
		tags = tags.filter((t) => t !== tagToRemove);
	}

	function addSuggestedTag(tag: string) {
		if (!tags.includes(tag)) {
			tags = [...tags, tag];
		}
	}

	async function handleSubmit() {
		if (!content.trim()) {
			errorMessage = 'Please enter idea content.';
			return;
		}
		if (!area.trim()) {
			errorMessage = 'Please specify an Area (e.g., home, hobby, work).';
			return;
		}
		if (!project.trim()) {
			errorMessage = 'Please specify a Project name.';
			return;
		}

		isSubmitting = true;
		errorMessage = '';
		try {
			await onSave({
				id: initialData?.id,
				content: content.trim(),
				area: area.trim().toLowerCase(),
				project: project.trim().toLowerCase(),
				tags: tags
			});
			onClose();
		} catch (err: any) {
			errorMessage = err.message || 'Failed to save idea to Neo4j';
		} finally {
			isSubmitting = false;
		}
	}
</script>

{#if isOpen}
	<div class="modal-backdrop" onclick={onClose} role="presentation">
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<div class="modal-container" onclick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" tabindex="-1">
			<!-- Modal Header -->
			<div class="modal-header">
				<div class="header-title-group">
					<div class="modal-badge">
						<Sparkles size={16} />
					</div>
					<div>
						<h2 class="modal-title">{initialData ? 'Edit Idea' : 'New Graph Idea'}</h2>
						<p class="modal-subtitle">
							Creates or updates linked nodes in the Neo4j knowledge graph
						</p>
					</div>
				</div>
				<button class="btn-ghost btn-icon" onclick={onClose} aria-label="Close modal">
					<X size={18} />
				</button>
			</div>

			<!-- Modal Body -->
			<div class="modal-body">
				{#if errorMessage}
					<div class="error-banner">
						{errorMessage}
					</div>
				{/if}

				<!-- Idea Content -->
				<div class="form-group">
					<label for="idea-content" class="input-label">Idea Description / Content *</label>
					<textarea
						id="idea-content"
						bind:value={content}
						rows="3"
						placeholder="What is the core concept or plan? (e.g., setup self-hosted auth service)"
						class="input-textarea"
						required
					></textarea>
				</div>

				<!-- Area & Project Inputs Grid -->
				<div class="grid-2-cols">
					<!-- Area -->
					<div class="form-group">
						<label for="idea-area" class="input-label">
							<Layers size={13} class="inline-icon" /> Area *
						</label>
						<input
							id="idea-area"
							type="text"
							bind:value={area}
							placeholder="e.g. home, hobby, work"
							class="input-text"
							list="area-suggestions"
							required
						/>
						<datalist id="area-suggestions">
							{#each metadata.areas as a}
								<option value={a}>{a}</option>
							{/each}
						</datalist>
						
						<!-- Existing Area Pills -->
						{#if metadata.areas.length > 0}
							<div class="quick-chips">
								{#each metadata.areas as a}
									<button
										type="button"
										class="mini-chip {area.toLowerCase() === a.toLowerCase() ? 'selected-chip' : ''}"
										onclick={() => (area = a)}
									>
										{a}
									</button>
								{/each}
							</div>
						{/if}
					</div>

					<!-- Project -->
					<div class="form-group">
						<label for="idea-project" class="input-label">
							<Folder size={13} class="inline-icon" /> Project *
						</label>
						<input
							id="idea-project"
							type="text"
							bind:value={project}
							placeholder="e.g. security system, hyprland"
							class="input-text"
							list="project-suggestions"
							required
						/>
						<datalist id="project-suggestions">
							{#each metadata.projects as p}
								<option value={p.name}>{p.name} ({p.area || 'unassigned'})</option>
							{/each}
						</datalist>

						<!-- Existing Project Pills matching current area -->
						{#if metadata.projects.length > 0}
							<div class="quick-chips">
								{#each metadata.projects.filter(p => !area || p.area === area.toLowerCase()).slice(0, 4) as p}
									<button
										type="button"
										class="mini-chip {project.toLowerCase() === p.name.toLowerCase() ? 'selected-chip' : ''}"
										onclick={() => {
											project = p.name;
											if (p.area) area = p.area;
										}}
									>
										{p.name}
									</button>
								{/each}
							</div>
						{/if}
					</div>
				</div>

				<!-- Tags Input -->
				<div class="form-group">
					<label for="idea-tags" class="input-label">
						<Hash size={13} class="inline-icon" /> Tags
					</label>
					<div class="tag-input-container">
						{#each tags as tag}
							<span class="tag-pill">
								#{tag}
								<button type="button" class="tag-remove-btn" onclick={() => removeTag(tag)}>
									<X size={12} />
								</button>
							</span>
						{/each}
						<input
							id="idea-tags"
							type="text"
							placeholder={tags.length === 0 ? "Type tag & hit Enter (e.g. homelab, lua)" : "Add tag..."}
							bind:value={tagInput}
							onkeydown={handleTagKeyDown}
							class="tag-inline-input"
						/>
					</div>

					<!-- Tag Suggestions -->
					{#if metadata.tags.length > 0}
						<div class="tag-suggestions-box">
							<span class="suggestions-label">Popular tags:</span>
							<div class="suggestions-list">
								{#each metadata.tags.slice(0, 8) as t}
									<button
										type="button"
										class="suggestion-chip {tags.includes(t.name) ? 'already-added' : ''}"
										onclick={() => addSuggestedTag(t.name)}
										disabled={tags.includes(t.name)}
									>
										#{t.name}
										<span class="chip-count">({t.count})</span>
									</button>
								{/each}
							</div>
						</div>
					{/if}
				</div>

				<!-- Graph Structure Preview Blueprint -->
				<div class="graph-blueprint">
					<div class="blueprint-label">Neo4j Cypher Structure Preview</div>
					<div class="blueprint-chain">
						<span class="bp-node bp-area">Area: {area || '...'}</span>
						<span class="bp-arrow">&larr;[:PART_OF]&minus;</span>
						<span class="bp-node bp-project">Project: {project || '...'}</span>
						<span class="bp-arrow">&larr;[:BELONGS_TO]&minus;</span>
						<span class="bp-node bp-idea">Idea</span>
						{#if tags.length > 0}
							<span class="bp-arrow">&minus;[:HAS_TAG]&rarr;</span>
							<span class="bp-node bp-tag">[{tags.map(t => '#' + t).join(', ')}]</span>
						{/if}
					</div>
				</div>
			</div>

			<!-- Modal Footer -->
			<div class="modal-footer">
				<button class="btn btn-secondary" onclick={onClose} disabled={isSubmitting}>
					Cancel
				</button>
				<button class="btn btn-primary" onclick={handleSubmit} disabled={isSubmitting}>
					{#if isSubmitting}
						Saving to Neo4j...
					{:else}
						{initialData ? 'Save Changes' : 'Insert into Graph'}
					{/if}
				</button>
			</div>
		</div>
	</div>
{/if}

<style>
	.modal-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 18px 24px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.header-title-group {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.modal-badge {
		width: 34px;
		height: 34px;
		background: var(--node-idea-bg);
		border: 1px solid var(--node-idea-border);
		border-radius: var(--radius-md);
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--primary);
	}

	.modal-title {
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
		line-height: 1.2;
	}

	.modal-subtitle {
		font-size: 12px;
		color: var(--text-muted);
	}

	.modal-body {
		padding: 20px 24px;
		display: flex;
		flex-direction: column;
		gap: 16px;
	}

	.error-banner {
		background: var(--danger-bg);
		border: 1px solid var(--danger-border);
		color: #fca5a5;
		padding: 10px 14px;
		border-radius: var(--radius-md);
		font-size: 13px;
		font-weight: 500;
	}

	.grid-2-cols {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 16px;
	}

	.form-group {
		display: flex;
		flex-direction: column;
	}

	:global(.inline-icon) {
		vertical-align: -2px;
		margin-right: 2px;
	}

	.quick-chips {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
		margin-top: 6px;
	}

	.mini-chip {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 2px 6px;
		font-size: 11px;
		color: var(--text-secondary);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.mini-chip:hover {
		background: var(--bg-surface-hover);
		color: var(--text-primary);
	}

	.mini-chip.selected-chip {
		border-color: var(--primary);
		color: var(--primary);
	}

	.tag-input-container {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
		background: var(--bg-input);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 6px 10px;
		min-height: 42px;
		transition: border-color var(--transition-fast);
	}

	.tag-input-container:focus-within {
		border-color: var(--border-focus);
		box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.2);
	}

	.tag-pill {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		background: var(--node-tag-bg);
		border: 1px solid var(--node-tag-border);
		color: #fda4af;
		border-radius: var(--radius-full);
		padding: 2px 8px;
		font-size: 12px;
		font-weight: 600;
	}

	.tag-remove-btn {
		background: transparent;
		border: none;
		color: inherit;
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 0;
		opacity: 0.7;
	}

	.tag-remove-btn:hover {
		opacity: 1;
	}

	.tag-inline-input {
		flex: 1;
		min-width: 120px;
		background: transparent;
		border: none;
		outline: none;
		color: var(--text-primary);
		font-size: 13px;
	}

	.tag-suggestions-box {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
		margin-top: 8px;
	}

	.suggestions-label {
		font-size: 11px;
		color: var(--text-muted);
	}

	.suggestions-list {
		display: flex;
		flex-wrap: wrap;
		gap: 4px;
	}

	.suggestion-chip {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 2px 6px;
		font-size: 11px;
		color: var(--text-secondary);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.suggestion-chip:hover:not(:disabled) {
		background: var(--node-tag-bg);
		border-color: var(--node-tag-border);
		color: #fda4af;
	}

	.suggestion-chip.already-added {
		opacity: 0.4;
		cursor: not-allowed;
	}

	.chip-count {
		font-family: var(--font-mono);
		font-size: 10px;
		opacity: 0.7;
	}

	.graph-blueprint {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 12px 14px;
	}

	.blueprint-label {
		font-size: 10px;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: var(--text-muted);
		margin-bottom: 8px;
	}

	.blueprint-chain {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
		font-size: 11px;
		font-family: var(--font-mono);
	}

	.bp-node {
		padding: 3px 8px;
		border-radius: var(--radius-sm);
		font-weight: 600;
	}

	.bp-area { background: var(--node-area-bg); color: #6ee7b7; border: 1px solid var(--node-area-border); }
	.bp-project { background: var(--node-project-bg); color: #fcd34d; border: 1px solid var(--node-project-border); }
	.bp-idea { background: var(--node-idea-bg); color: #7dd3fc; border: 1px solid var(--node-idea-border); }
	.bp-tag { background: var(--node-tag-bg); color: #fda4af; border: 1px solid var(--node-tag-border); }

	.bp-arrow {
		color: var(--text-muted);
		font-size: 11px;
	}

	.modal-footer {
		padding: 16px 24px;
		border-top: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: flex-end;
		gap: 12px;
	}

	@media (max-width: 600px) {
		.grid-2-cols {
			grid-template-columns: 1fr;
		}
	}
</style>
