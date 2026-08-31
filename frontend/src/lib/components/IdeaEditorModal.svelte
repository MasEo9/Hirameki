<script lang="ts">
	import type { Idea, IdeaStatus, Metadata, IdeaInput, IdeaEntry } from '$lib/types';
	import Badge from '$lib/components/common/Badge.svelte';
	import { 
		X, 
		Plus, 
		Sparkles, 
		Layers, 
		Folder, 
		Hash, 
		BookOpen, 
		ChevronDown, 
		ChevronUp, 
		Check, 
		Zap,
		Send
	} from 'lucide-svelte';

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
	let isAddingNewArea = $state(false);
	let newAreaInput = $state('');

	// Initial research note
	let initialResearch = $state('');

	// Optional evolution properties (collapsed by default for new ideas)
	let showAdvanced = $state(false);
	let project = $state('');
	let status = $state<IdeaStatus>('backlog');
	let tags = $state<string[]>([]);
	let tagInput = $state('');

	let isSubmitting = $state(false);
	let errorMessage = $state('');
	let textareaEl = $state<HTMLTextAreaElement | null>(null);

	// Default available areas
	let availableAreas = $derived.by(() => {
		const list = new Set<string>(['hobby', 'home', 'work', ...metadata.areas]);
		return Array.from(list).filter(Boolean);
	});

	$effect(() => {
		if (isOpen) {
			if (initialData) {
				content = initialData.content || '';
				area = initialData.area || availableAreas[0] || 'hobby';
				project = initialData.project || '';
				status = initialData.status || 'backlog';
				tags = [...(initialData.tags || [])];
				showAdvanced = !!(initialData.project || (initialData.tags && initialData.tags.length > 0));
				initialResearch = '';
			} else {
				content = '';
				area = availableAreas[0] || 'hobby';
				project = '';
				status = 'backlog';
				tags = [];
				showAdvanced = false;
				initialResearch = '';
			}
			isAddingNewArea = false;
			newAreaInput = '';
			tagInput = '';
			errorMessage = '';

			setTimeout(() => {
				textareaEl?.focus();
			}, 50);
		}
	});

	function selectArea(selected: string) {
		area = selected.trim().toLowerCase();
		isAddingNewArea = false;
	}

	function handleAddNewArea() {
		const clean = newAreaInput.trim().toLowerCase();
		if (clean) {
			area = clean;
			isAddingNewArea = false;
			newAreaInput = '';
		}
	}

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

	async function handleSubmit() {
		const cleanContent = content.trim();
		const cleanArea = area.trim().toLowerCase();

		if (!cleanContent) {
			errorMessage = 'Please describe your idea.';
			return;
		}

		if (!cleanArea) {
			errorMessage = 'Please select or enter an area.';
			return;
		}

		isSubmitting = true;
		errorMessage = '';

		try {
			const entriesList: { content: string; created_at?: string }[] = [];
			if (initialResearch.trim()) {
				entriesList.push({
					content: initialResearch.trim()
				});
			}

			await onSave({
				id: initialData?.id,
				content: cleanContent,
				area: cleanArea,
				project: project.trim() ? project.trim().toLowerCase() : undefined,
				tags: tags,
				status: status,
				entries: entriesList.length > 0 ? entriesList : undefined
			});
			onClose();
		} catch (err: any) {
			errorMessage = err.message || 'Failed to save idea';
		} finally {
			isSubmitting = false;
		}
	}

	function handleKeyDown(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			onClose();
		} else if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
			handleSubmit();
		}
	}
</script>

<svelte:window onkeydown={handleKeyDown} />

{#if isOpen}
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div class="modal-backdrop" onclick={onClose}>
		<div class="modal-card" onclick={(e) => e.stopPropagation()}>
			<!-- Header -->
			<div class="modal-header">
				<div class="header-titles">
					<h3 class="modal-title">
						{initialData ? 'Edit Idea' : 'Capture Idea'}
					</h3>
					<span class="modal-subtitle">
						Anchor raw thoughts to an Area. Research, projects, and tasks can evolve later.
					</span>
				</div>
				<button class="btn-icon" onclick={onClose} aria-label="Close modal">
					<X size={16} />
				</button>
			</div>

			<!-- Form Body -->
			<div class="modal-body">
				{#if errorMessage}
					<div class="error-banner">
						{errorMessage}
					</div>
				{/if}

				<!-- 1. The Idea Content -->
				<div class="form-group">
					<label for="idea-content" class="field-label">
						<span>Idea / Raw Concept</span>
						<span class="required">*</span>
					</label>
					<textarea
						id="idea-content"
						bind:this={textareaEl}
						bind:value={content}
						placeholder="What is your idea, spark, or hypothesis?"
						rows={3}
						class="text-input textarea"
					></textarea>
				</div>

				<!-- 2. The Area Selection (1-Click Pills) -->
				<div class="form-group">
					<label class="field-label">
						<Layers size={13} class="text-area" />
						<span>Related Area</span>
						<span class="required">*</span>
					</label>

					<div class="area-pill-row">
						{#each availableAreas as aName}
							<button
								type="button"
								class="area-pill {area === aName ? 'active' : ''}"
								onclick={() => selectArea(aName)}
							>
								{#if area === aName}
									<Check size={12} class="check-icon" />
								{/if}
								<span>{aName}</span>
							</button>
						{/each}

						{#if !isAddingNewArea}
							<button
								type="button"
								class="area-pill add-new"
								onclick={() => (isAddingNewArea = true)}
							>
								<Plus size={12} />
								<span>New Area</span>
							</button>
						{:else}
							<div class="new-area-box">
								<input
									type="text"
									bind:value={newAreaInput}
									placeholder="Area name..."
									class="new-area-input"
									onkeydown={(e) => e.key === 'Enter' && (e.preventDefault(), handleAddNewArea())}
								/>
								<button type="button" class="btn btn-primary btn-xs" onclick={handleAddNewArea}>
									Add
								</button>
								<button type="button" class="btn btn-ghost btn-xs" onclick={() => (isAddingNewArea = false)}>
									<X size={12} />
								</button>
							</div>
						{/if}
					</div>
				</div>

				<!-- 3. Initial Research / Findings (First-Class Feature) -->
				{#if !initialData}
					<div class="form-group research-group">
						<label for="idea-research" class="field-label">
							<BookOpen size={13} class="text-entry" />
							<span>Initial Research / Findings (Optional)</span>
						</label>
						<textarea
							id="idea-research"
							bind:value={initialResearch}
							placeholder="Add any initial findings, links, benchmarks, or notes..."
							rows={2}
							class="text-input textarea research-textarea"
						></textarea>
					</div>
				{/if}

				<!-- 4. Collapsible Evolution Section (Project, Tags, Status) -->
				<div class="advanced-section">
					<button
						type="button"
						class="advanced-toggle-btn"
						onclick={() => (showAdvanced = !showAdvanced)}
					>
						<div class="advanced-left">
							<span>Evolve & Categorize (Project, Tags, Status)</span>
						</div>
						{#if showAdvanced}
							<ChevronUp size={14} />
						{:else}
							<ChevronDown size={14} />
						{/if}
					</button>

					{#if showAdvanced}
						<div class="advanced-content">
							<!-- Project Attachment -->
							<div class="form-group">
								<label for="idea-project" class="field-label">
									<Folder size={13} class="text-project" />
									<span>Target Project (Optional)</span>
								</label>
								<input
									id="idea-project"
									type="text"
									bind:value={project}
									placeholder="e.g. security system, wallpaper engine"
									class="text-input"
									list="projects-list"
								/>
								<datalist id="projects-list">
									{#each metadata.projects as p}
										<option value={p.name}></option>
									{/each}
								</datalist>
							</div>

							<!-- Workflow Status -->
							<div class="form-group">
								<label for="idea-status" class="field-label">
									<span>Status</span>
								</label>
								<select id="idea-status" bind:value={status} class="text-input select-input">
									<option value="backlog">Backlog (Idea stage)</option>
									<option value="todo">To Do (Ready for work)</option>
									<option value="in_progress">In Progress (Active)</option>
									<option value="done">Done (Completed)</option>
								</select>
							</div>

							<!-- Tags -->
							<div class="form-group">
								<label class="field-label">
									<Hash size={13} class="text-tag" />
									<span>Semantic Tags (Optional)</span>
								</label>

								<div class="tags-input-box">
									{#each tags as tag}
										<span class="badge badge-tag badge-sm">
											#{tag}
											<button type="button" class="tag-del-btn" onclick={() => removeTag(tag)}>
												<X size={10} />
											</button>
										</span>
									{/each}

									<input
										type="text"
										bind:value={tagInput}
										onkeydown={handleTagKeyDown}
										placeholder={tags.length === 0 ? 'Type tag and press Enter...' : 'Add tag...'}
										class="tag-inline-input"
									/>
								</div>
							</div>
						</div>
					{/if}
				</div>
			</div>

			<!-- Footer Actions -->
			<div class="modal-footer">
				<div class="footer-hint">
					<kbd>⌘</kbd> + <kbd>↵</kbd> to save
				</div>

				<div class="footer-actions">
					<button type="button" class="btn btn-secondary" onclick={onClose}>
						Cancel
					</button>

					<button
						type="button"
						class="btn btn-primary"
						onclick={handleSubmit}
						disabled={isSubmitting || !content.trim()}
					>
						<Zap size={14} />
						<span>{isSubmitting ? 'Saving...' : initialData ? 'Save Changes' : 'Capture Idea'}</span>
					</button>
				</div>
			</div>
		</div>
	</div>
{/if}

<style>
	.modal-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(4, 7, 13, 0.75);
		backdrop-filter: blur(8px);
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 20px;
		z-index: 1000;
		animation: fadeIn 0.15s ease-out;
	}

	.modal-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-xl);
		box-shadow: 0 24px 64px rgba(0, 0, 0, 0.7);
		width: 100%;
		max-width: 540px;
		max-height: 90vh;
		display: flex;
		flex-direction: column;
		overflow: hidden;
	}

	.modal-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		padding: 20px 24px;
		border-bottom: 1px solid var(--border-subtle);
		background: var(--bg-surface-elevated);
	}

	.header-titles {
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	.modal-title {
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.modal-subtitle {
		font-size: 12px;
		color: var(--text-muted);
	}

	.modal-body {
		padding: 20px 24px;
		overflow-y: auto;
		display: flex;
		flex-direction: column;
		gap: 18px;
	}

	.error-banner {
		background: var(--danger-bg);
		border: 1px solid var(--danger-border);
		color: #fca5a5;
		padding: 8px 12px;
		border-radius: var(--radius-md);
		font-size: 12px;
	}

	.form-group {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.field-label {
		font-size: 12px;
		font-weight: 600;
		color: var(--text-secondary);
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.required {
		color: var(--danger);
	}

	.text-input {
		background: var(--bg-input);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 9px 12px;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 13px;
		outline: none;
		transition: border-color var(--transition-fast);
		width: 100%;
	}

	.text-input:focus {
		border-color: var(--border-focus);
	}

	.textarea {
		resize: vertical;
		min-height: 80px;
		line-height: 1.5;
	}

	.research-group {
		background: rgba(6, 182, 212, 0.05);
		border: 1px dashed rgba(6, 182, 212, 0.25);
		border-radius: var(--radius-md);
		padding: 12px;
	}

	.research-textarea {
		background: var(--bg-surface);
	}

	.area-pill-row {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 8px;
	}

	.area-pill {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		padding: 6px 14px;
		border-radius: var(--radius-full);
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		color: var(--text-secondary);
		font-family: var(--font-sans);
		font-size: 12px;
		font-weight: 600;
		cursor: pointer;
		text-transform: capitalize;
		transition: all var(--transition-fast);
	}

	.area-pill:hover {
		background: var(--bg-surface-hover);
		border-color: var(--border-medium);
		color: var(--text-primary);
	}

	.area-pill.active {
		background: var(--node-area-bg);
		color: var(--node-area);
		border-color: var(--node-area-border);
		box-shadow: 0 0 12px rgba(16, 185, 129, 0.2);
	}

	.area-pill.add-new {
		border-style: dashed;
		color: var(--text-muted);
	}
	.area-pill.add-new:hover {
		color: var(--text-primary);
		border-color: var(--primary);
	}

	.new-area-box {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.new-area-input {
		background: var(--bg-input);
		border: 1px solid var(--border-focus);
		border-radius: var(--radius-full);
		padding: 4px 10px;
		font-size: 12px;
		color: var(--text-primary);
		outline: none;
		width: 110px;
	}

	.advanced-section {
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		background: var(--bg-surface-elevated);
		overflow: hidden;
	}

	.advanced-toggle-btn {
		width: 100%;
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 10px 14px;
		background: transparent;
		border: none;
		color: var(--text-secondary);
		font-family: var(--font-sans);
		font-size: 12px;
		font-weight: 600;
		cursor: pointer;
		transition: background var(--transition-fast);
	}

	.advanced-toggle-btn:hover {
		background: var(--bg-surface-hover);
		color: var(--text-primary);
	}

	.advanced-content {
		padding: 14px;
		border-top: 1px solid var(--border-subtle);
		display: flex;
		flex-direction: column;
		gap: 14px;
		background: var(--bg-surface);
	}

	.tags-input-box {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
		background: var(--bg-input);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 6px 10px;
		min-height: 40px;
	}

	.tag-del-btn {
		background: transparent;
		border: none;
		color: inherit;
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 0;
		margin-left: 2px;
		opacity: 0.7;
	}
	.tag-del-btn:hover {
		opacity: 1;
	}

	.tag-inline-input {
		flex: 1;
		min-width: 100px;
		background: transparent;
		border: none;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 12px;
		outline: none;
	}

	.modal-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 24px;
		border-top: 1px solid var(--border-subtle);
		background: var(--bg-surface-elevated);
	}

	.footer-hint {
		font-size: 11px;
		color: var(--text-muted);
		display: flex;
		align-items: center;
		gap: 3px;
	}

	.footer-hint kbd {
		background: var(--bg-input);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 2px 5px;
		font-size: 10px;
		font-family: var(--font-mono);
	}

	.footer-actions {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	:global(.text-area) { color: var(--node-area); }
	:global(.text-project) { color: var(--node-project); }
	:global(.text-tag) { color: var(--node-tag); }
	:global(.text-entry) { color: var(--node-entry); }

	.btn-xs {
		padding: 3px 8px;
		font-size: 11px;
	}
</style>
