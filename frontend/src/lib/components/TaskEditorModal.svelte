<script lang="ts">
	import type { TaskItem, Metadata, WorkflowStatus } from '$lib/types';
	import { 
		X, 
		CheckSquare, 
		Folder, 
		Layers, 
		Hash, 
		Trash2, 
		Inbox, 
		CircleDot, 
		Zap, 
		CheckCircle2,
		Save
	} from 'lucide-svelte';

	interface Props {
		isOpen?: boolean;
		initialData?: TaskItem | null;
		presetProject?: string;
		metadata?: Metadata;
		onClose?: () => void;
		onSave?: (payload: { id?: string; title: string; description?: string; project: string; area?: string; status?: WorkflowStatus }) => Promise<void> | void;
		onDelete?: (id: string) => Promise<void> | void;
	}

	let {
		isOpen = false,
		initialData = null,
		presetProject = '',
		metadata = { areas: [], projects: [], tags: [] },
		onClose = () => {},
		onSave = async () => {},
		onDelete = async () => {}
	}: Props = $props();

	let title = $state('');
	let description = $state('');
	let project = $state('');
	let area = $state('');
	let status = $state<WorkflowStatus>('todo');
	let isSubmitting = $state(false);
	let errorMessage = $state('');

	$effect(() => {
		if (isOpen) {
			if (initialData) {
				title = initialData.title || '';
				description = initialData.description || '';
				project = initialData.project || '';
				area = initialData.area || '';
				status = initialData.status || 'todo';
			} else {
				title = '';
				description = '';
				project = presetProject || metadata.projects[0]?.name || '';
				area = metadata.areas[0] || '';
				status = 'todo';
			}
			errorMessage = '';
		}
	});

	// Auto-fill area when project changes
	function handleProjectChange(newProjectName: string) {
		project = newProjectName;
		const found = metadata.projects.find((p) => p.name.toLowerCase() === newProjectName.toLowerCase());
		if (found && found.area) {
			area = found.area;
		}
	}

	async function handleSubmit(e?: Event) {
		if (e) e.preventDefault();
		const cleanTitle = title.trim();
		const cleanProject = project.trim();

		if (!cleanTitle) {
			errorMessage = 'Task title is required.';
			return;
		}

		if (!cleanProject) {
			errorMessage = 'Project assignment is required.';
			return;
		}

		isSubmitting = true;
		errorMessage = '';
		try {
			await onSave({
				id: initialData?.id,
				title: cleanTitle,
				description: description.trim() || undefined,
				project: cleanProject,
				area: area.trim() || undefined,
				status
			});
			onClose();
		} catch (err: any) {
			errorMessage = err.message || 'Failed to save task';
		} finally {
			isSubmitting = false;
		}
	}

	async function handleDelete() {
		if (!initialData?.id) return;
		if (!confirm('Are you sure you want to delete this task?')) return;
		isSubmitting = true;
		try {
			await onDelete(initialData.id);
			onClose();
		} catch (err: any) {
			errorMessage = err.message || 'Failed to delete task';
		} finally {
			isSubmitting = false;
		}
	}

	function handleKeyDown(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			onClose();
		}
	}
</script>

<svelte:window onkeydown={handleKeyDown} />

{#if isOpen}
	<div class="modal-backdrop" onclick={onClose} role="presentation">
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<div class="modal-card" onclick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" tabindex="-1">
			<!-- Header -->
			<div class="modal-header">
				<div class="modal-title-group">
					<div class="modal-icon-badge">
						<CheckSquare size={18} class="text-primary" />
					</div>
					<div>
						<h3 class="modal-title">{initialData ? 'Edit Task' : 'New Task'}</h3>
						<p class="modal-subtitle">
							{initialData ? `Task ID: ${initialData.id}` : 'Create an actionable task linked to a project'}
						</p>
					</div>
				</div>

				<button class="btn btn-ghost btn-icon" onclick={onClose} aria-label="Close modal">
					<X size={18} />
				</button>
			</div>

			<!-- Error Alert -->
			{#if errorMessage}
				<div class="modal-error">
					{errorMessage}
				</div>
			{/if}

			<!-- Form Body -->
			<form class="modal-body" onsubmit={handleSubmit}>
				<!-- Task Title Input -->
				<div class="form-group">
					<label for="task-title-input" class="form-label">
						Task Title <span class="required">*</span>
					</label>
					<input
						id="task-title-input"
						type="text"
						placeholder="e.g. Purchase Frigate NVR Coral TPU accelerator"
						bind:value={title}
						class="form-input text-lg"
						required
					/>
				</div>

				<!-- Task Description (Optional) -->
				<div class="form-group">
					<label for="task-desc-input" class="form-label">
						Description / Acceptance Criteria <span class="text-muted">(Optional)</span>
					</label>
					<textarea
						id="task-desc-input"
						bind:value={description}
						placeholder="Add details, steps, links, or notes..."
						rows={3}
						class="form-input textarea-desc"
					></textarea>
				</div>

				<!-- Workflow Status Selector -->
				<div class="form-group">
					<span class="form-label">Workflow Status</span>
					<div class="status-options-grid">
						<button
							type="button"
							class="status-option-btn status-backlog {status === 'backlog' ? 'active' : ''}"
							onclick={() => (status = 'backlog')}
						>
							<Inbox size={14} />
							<span>Backlog</span>
						</button>
						<button
							type="button"
							class="status-option-btn status-todo {status === 'todo' ? 'active' : ''}"
							onclick={() => (status = 'todo')}
						>
							<CircleDot size={14} />
							<span>To Do</span>
						</button>
						<button
							type="button"
							class="status-option-btn status-in_progress {status === 'in_progress' ? 'active' : ''}"
							onclick={() => (status = 'in_progress')}
						>
							<Zap size={14} />
							<span>In Progress</span>
						</button>
						<button
							type="button"
							class="status-option-btn status-done {status === 'done' ? 'active' : ''}"
							onclick={() => (status = 'done')}
						>
							<CheckCircle2 size={14} />
							<span>Done</span>
						</button>
					</div>
				</div>

				<!-- Project & Area Assignment Row -->
				<div class="form-row">
					<!-- Project -->
					<div class="form-group flex-1">
						<label for="task-project-input" class="form-label">
							<Folder size={12} class="inline-icon text-node-project" /> Project <span class="required">*</span>
						</label>
						<div class="input-with-datalist">
							<input
								id="task-project-input"
								type="text"
								placeholder="e.g. security system"
								bind:value={project}
								oninput={(e) => handleProjectChange(e.currentTarget.value)}
								list="projects-datalist"
								class="form-input"
								required
							/>
							<datalist id="projects-datalist">
								{#each metadata.projects as p}
									<option value={p.name}>{p.name} {p.area ? `(${p.area})` : ''}</option>
								{/each}
							</datalist>
						</div>
					</div>

					<!-- Area -->
					<div class="form-group flex-1">
						<label for="task-area-input" class="form-label">
							<Layers size={12} class="inline-icon text-node-area" /> Area
						</label>
						<div class="input-with-datalist">
							<input
								id="task-area-input"
								type="text"
								placeholder="e.g. home, hobby, work"
								bind:value={area}
								list="areas-datalist"
								class="form-input"
							/>
							<datalist id="areas-datalist">
								{#each metadata.areas as a}
									<option value={a}>{a}</option>
								{/each}
							</datalist>
						</div>
					</div>
				</div>

				<!-- Originating Idea Info (Readonly Context if Editing) -->
				{#if initialData && initialData.idea}
					<div class="origin-idea-card">
						<span class="origin-idea-label">Connected Spark Idea:</span>
						<p class="origin-idea-text">{initialData.idea}</p>
					</div>
				{/if}

				<!-- Footer Actions -->
				<div class="modal-footer">
					{#if initialData}
						<button
							type="button"
							class="btn btn-danger"
							onclick={handleDelete}
							disabled={isSubmitting}
						>
							<Trash2 size={14} />
							<span>Delete Task</span>
						</button>
					{:else}
						<div></div>
					{/if}

					<div class="footer-btn-group">
						<button type="button" class="btn btn-secondary" onclick={onClose} disabled={isSubmitting}>
							Cancel
						</button>
						<button type="submit" class="btn btn-primary" disabled={isSubmitting || !title.trim()}>
							<Save size={14} />
							<span>{isSubmitting ? 'Saving...' : initialData ? 'Save Changes' : 'Create Task'}</span>
						</button>
					</div>
				</div>
			</form>
		</div>
	</div>
{/if}

<style>
	.modal-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.75);
		backdrop-filter: blur(4px);
		z-index: 1000;
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 16px;
		animation: fadeIn 0.15s ease-out;
	}

	.modal-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-lg);
		width: 100%;
		max-width: 540px;
		max-height: 90vh;
		display: flex;
		flex-direction: column;
		box-shadow: var(--shadow-xl);
		animation: scaleIn 0.2s cubic-bezier(0.16, 1, 0.3, 1);
		overflow: hidden;
	}

	.modal-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 20px;
		border-bottom: 1px solid var(--border-subtle);
		background: var(--bg-surface-elevated);
	}

	.modal-title-group {
		display: flex;
		align-items: center;
		gap: 12px;
	}

	.modal-icon-badge {
		width: 36px;
		height: 36px;
		border-radius: var(--radius-md);
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.modal-title {
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.modal-subtitle {
		font-size: 11px;
		color: var(--text-muted);
	}

	.modal-error {
		padding: 10px 20px;
		background: rgba(239, 68, 68, 0.12);
		border-bottom: 1px solid rgba(239, 68, 68, 0.3);
		color: #f87171;
		font-size: 12px;
		font-weight: 500;
	}

	.modal-body {
		padding: 20px;
		display: flex;
		flex-direction: column;
		gap: 16px;
		overflow-y: auto;
	}

	.form-group {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.form-row {
		display: flex;
		gap: 12px;
	}

	.flex-1 {
		flex: 1;
	}

	.form-label {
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

	.form-input {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 8px 12px;
		font-size: 13px;
		color: var(--text-primary);
		outline: none;
		transition: border-color var(--transition-fast);
		width: 100%;
	}

	.form-input:focus {
		border-color: var(--border-focus);
	}

	.form-input.text-lg {
		font-size: 14px;
		font-weight: 600;
		padding: 10px 14px;
	}

	.textarea-desc {
		resize: vertical;
		min-height: 70px;
		line-height: 1.5;
		font-family: var(--font-sans);
	}

	.status-options-grid {
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 8px;
	}

	.status-option-btn {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 6px;
		padding: 10px 6px;
		border-radius: var(--radius-md);
		border: 1px solid var(--border-subtle);
		background: var(--bg-canvas);
		color: var(--text-muted);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.status-option-btn:hover {
		border-color: var(--border-medium);
		color: var(--text-primary);
	}

	.status-option-btn.status-backlog.active {
		border-color: #94a3b8;
		background: rgba(148, 163, 184, 0.15);
		color: #e2e8f0;
	}

	.status-option-btn.status-todo.active {
		border-color: #f59e0b;
		background: rgba(245, 158, 11, 0.15);
		color: #fcd34d;
	}

	.status-option-btn.status-in_progress.active {
		border-color: #38bdf8;
		background: rgba(56, 189, 248, 0.15);
		color: #7dd3fc;
	}

	.status-option-btn.status-done.active {
		border-color: #10b981;
		background: rgba(16, 185, 129, 0.15);
		color: #6ee7b7;
	}

	.origin-idea-card {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 10px 12px;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.origin-idea-label {
		font-size: 10px;
		font-weight: 700;
		text-transform: uppercase;
		color: var(--text-muted);
	}

	.origin-idea-text {
		font-size: 12px;
		color: var(--text-secondary);
		line-height: 1.4;
	}

	.modal-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding-top: 12px;
		border-top: 1px solid var(--border-subtle);
		margin-top: 8px;
	}

	.footer-btn-group {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	@keyframes fadeIn {
		from { opacity: 0; }
		to { opacity: 1; }
	}

	@keyframes scaleIn {
		from { transform: scale(0.96); opacity: 0; }
		to { transform: scale(1); opacity: 1; }
	}
</style>
