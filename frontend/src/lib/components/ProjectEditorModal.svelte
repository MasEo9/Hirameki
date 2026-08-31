<script lang="ts">
	import type { ProjectItem, Metadata, WorkflowStatus, Idea } from '$lib/types';
	import { 
		X, 
		Folder, 
		Layers, 
		Hash, 
		Trash2, 
		Check, 
		Plus, 
		Lightbulb,
		Save
	} from 'lucide-svelte';

	interface Props {
		isOpen?: boolean;
		initialData?: ProjectItem | null;
		presetArea?: string;
		presetIdeaId?: string;
		ideas?: Idea[];
		metadata?: Metadata;
		onClose?: () => void;
		onSave?: (payload: { name: string; area?: string; status?: WorkflowStatus; tags?: string[]; idea_id?: string }) => Promise<void> | void;
		onDelete?: (name: string) => Promise<void> | void;
	}

	let {
		isOpen = false,
		initialData = null,
		presetArea = '',
		presetIdeaId = '',
		ideas = [],
		metadata = { areas: [], projects: [], tags: [] },
		onClose = () => {},
		onSave = async () => {},
		onDelete = async () => {}
	}: Props = $props();

	let name = $state('');
	let area = $state('');
	let status = $state<WorkflowStatus>('backlog');
	let linkedIdeaId = $state('');
	let tags = $state<string[]>([]);
	let tagInput = $state('');

	let isSubmitting = $state(false);
	let errorMessage = $state('');
	let nameInputEl = $state<HTMLInputElement | null>(null);

	let availableAreas = $derived.by(() => {
		const list = new Set<string>(['hobby', 'home', 'work', ...metadata.areas]);
		return Array.from(list).filter(Boolean);
	});

	$effect(() => {
		if (isOpen) {
			if (initialData) {
				name = initialData.name || '';
				area = initialData.area || presetArea || availableAreas[0] || 'hobby';
				status = initialData.status || 'backlog';
				tags = [...(initialData.tags || [])];
				linkedIdeaId = presetIdeaId || '';
			} else {
				name = '';
				area = presetArea || availableAreas[0] || 'hobby';
				status = 'backlog';
				tags = [];
				linkedIdeaId = presetIdeaId || '';
			}
			tagInput = '';
			errorMessage = '';

			setTimeout(() => {
				nameInputEl?.focus();
			}, 50);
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

	async function handleSubmit() {
		const cleanName = name.trim().toLowerCase();
		if (!cleanName) {
			errorMessage = 'Please enter a project name.';
			return;
		}

		isSubmitting = true;
		errorMessage = '';

		try {
			await onSave({
				name: cleanName,
				area: area.trim() ? area.trim().toLowerCase() : undefined,
				status: status,
				tags: tags,
				idea_id: linkedIdeaId.trim() ? linkedIdeaId.trim() : undefined
			});
			onClose();
		} catch (err: any) {
			errorMessage = err.message || 'Failed to save project';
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
						<Folder size={18} class="text-project" />
						<span>{initialData ? 'Edit Project' : 'Create New Project'}</span>
					</h3>
					<span class="modal-subtitle">
						Anchor tasks, ideas, and hardware execution under a formal project node.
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

				<!-- 1. Project Name -->
				<div class="form-group">
					<label for="project-name-input" class="field-label">
						<span>Project Name</span>
						<span class="required">*</span>
					</label>
					<input
						id="project-name-input"
						bind:this={nameInputEl}
						type="text"
						bind:value={name}
						placeholder="e.g. security system, wallpaper engine, pomodoro timer"
						class="text-input font-bold"
						disabled={!!initialData}
					/>
				</div>

				<!-- 2. Related Area -->
				<div class="form-group">
					<label class="field-label">
						<Layers size={13} class="text-area" />
						<span>Related Area</span>
					</label>

					<div class="area-pill-row">
						{#each availableAreas as aName}
							<button
								type="button"
								class="area-pill {area === aName ? 'active' : ''}"
								onclick={() => (area = aName)}
							>
								{#if area === aName}
									<Check size={12} />
								{/if}
								<span>{aName}</span>
							</button>
						{/each}
					</div>
				</div>

				<!-- 3. Workflow Status -->
				<div class="form-group">
					<label for="project-status-select" class="field-label">
						<span>Project Workflow Status</span>
					</label>
					<select id="project-status-select" bind:value={status} class="text-input select-input">
						<option value="backlog">Backlog (Queued)</option>
						<option value="todo">To Do (Planned)</option>
						<option value="in_progress">In Progress (Active execution)</option>
						<option value="done">Done (Completed)</option>
					</select>
				</div>

				<!-- 4. Link to Originating Idea (Optional) -->
				{#if !initialData && ideas.length > 0}
					<div class="form-group">
						<label for="project-link-idea" class="field-label">
							<Lightbulb size={13} class="text-idea" />
							<span>Originating Idea (Optional)</span>
						</label>
						<select id="project-link-idea" bind:value={linkedIdeaId} class="text-input select-input">
							<option value="">-- No linked idea (standalone project) --</option>
							{#each ideas as idea}
								<option value={idea.id}>
									{idea.content.slice(0, 50)}{idea.content.length > 50 ? '...' : ''} ({idea.area || 'idea'})
								</option>
							{/each}
						</select>
					</div>
				{/if}

				<!-- 5. Semantic Tags -->
				<div class="form-group">
					<label class="field-label">
						<Hash size={13} class="text-tag" />
						<span>Project Tags</span>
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
							placeholder={tags.length === 0 ? 'Add tag and press Enter...' : 'Add tag...'}
							class="tag-inline-input"
						/>
					</div>
				</div>
			</div>

			<!-- Footer -->
			<div class="modal-footer">
				{#if initialData}
					<button
						type="button"
						class="btn btn-danger btn-sm"
						onclick={() => {
							if (initialData) onDelete(initialData.name);
							onClose();
						}}
					>
						<Trash2 size={13} />
						<span>Delete Project</span>
					</button>
				{:else}
					<div class="footer-hint">
						<kbd>⌘</kbd> + <kbd>↵</kbd> to create
					</div>
				{/if}

				<div class="footer-actions">
					<button type="button" class="btn btn-secondary" onclick={onClose}>
						Cancel
					</button>

					<button
						type="button"
						class="btn btn-primary"
						onclick={handleSubmit}
						disabled={isSubmitting || !name.trim()}
					>
						<Save size={14} />
						<span>{isSubmitting ? 'Saving...' : initialData ? 'Save Changes' : 'Create Project'}</span>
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
		max-width: 520px;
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
		gap: 3px;
	}

	.modal-title {
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
		display: flex;
		align-items: center;
		gap: 8px;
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
		gap: 16px;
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

	.font-bold {
		font-weight: 600;
	}

	.select-input {
		cursor: pointer;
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
		color: var(--text-primary);
	}

	.area-pill.active {
		background: var(--node-area-bg);
		color: var(--node-area);
		border-color: var(--node-area-border);
		box-shadow: 0 0 12px rgba(16, 185, 129, 0.2);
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
		margin-left: auto;
	}

	:global(.text-project) { color: var(--node-project); }
	:global(.text-area) { color: var(--node-area); }
	:global(.text-idea) { color: var(--node-idea); }
	:global(.text-tag) { color: var(--node-tag); }
</style>
