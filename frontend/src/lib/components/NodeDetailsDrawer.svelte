<script lang="ts">
	import type { GraphNode, GraphData, Idea, IdeaStatus, TaskStatus, ProjectItem } from '$lib/types';
	import { appState } from '$lib/stores/app.svelte';
	import { 
		X, 
		Layers, 
		Folder, 
		Lightbulb, 
		Hash, 
		Sparkles,
		Clock,
		Send,
		Edit3, 
		Trash2, 
		CheckSquare,
		CheckCircle2,
		CircleDot
	} from 'lucide-svelte';

	interface Props {
		node?: GraphNode | null;
		graphData?: GraphData;
		onClose?: () => void;
		onSelectNode?: (node: GraphNode) => void;
		onEditIdea?: (idea: Idea) => void;
		onDeleteIdea?: (id: string) => void;
		onAddEntry?: (ideaId: string, content: string) => Promise<void> | void;
		onDeleteEntry?: (ideaId: string, entryId: string) => Promise<void> | void;
		onUpdateStatus?: (ideaId: string, status: IdeaStatus) => Promise<void> | void;
		onUpdateTaskStatus?: (taskId: string, status: TaskStatus) => Promise<void> | void;
		onDeleteTask?: (taskId: string) => Promise<void> | void;
	}

	let {
		node = null,
		graphData = { nodes: [], links: [] },
		onClose = () => {},
		onSelectNode = () => {},
		onEditIdea = () => {},
		onDeleteIdea = () => {},
		onAddEntry = async () => {},
		onDeleteEntry = async () => {},
		onUpdateStatus = async () => {},
		onUpdateTaskStatus = async () => {},
		onDeleteTask = async () => {}
	}: Props = $props();

	let newEntryInput = $state('');
	let isSubmitting = $state(false);

	// Calculate incoming and outgoing connections
	let connections = $derived.by(() => {
		if (!node) return { incoming: [], outgoing: [] };

		const incoming: { link: any; targetNode: GraphNode | null }[] = [];
		const outgoing: { link: any; targetNode: GraphNode | null }[] = [];

		for (const link of graphData.links) {
			const srcId = typeof link.source === 'object' ? link.source.id : link.source;
			const tgtId = typeof link.target === 'object' ? link.target.id : link.target;

			if (srcId === node.id) {
				const tgtNode = graphData.nodes.find((n) => n.id === tgtId) || null;
				outgoing.push({ link, targetNode: tgtNode });
			} else if (tgtId === node.id) {
				const srcNode = graphData.nodes.find((n) => n.id === srcId) || null;
				incoming.push({ link, targetNode: srcNode });
			}
		}

		return { incoming, outgoing };
	});

	// Find connected entry nodes for Idea
	let entryNodes = $derived.by(() => {
		if (!node || node.label !== 'Idea') return [];
		return connections.outgoing
			.filter((c) => c.link.type === 'HAS_ENTRY' && c.targetNode)
			.map((c) => c.targetNode as GraphNode)
			.sort((a, b) => {
				const timeA = a.properties?.created_at || '';
				const timeB = b.properties?.created_at || '';
				return timeA.localeCompare(timeB);
			});
	});

	// Find connected task nodes for Project
	let taskNodes = $derived.by(() => {
		if (!node || node.label !== 'Project') return [];
		return connections.outgoing
			.filter((c) => c.link.type === 'HAS_TASK' && c.targetNode)
			.map((c) => c.targetNode as GraphNode)
			.sort((a, b) => {
				const timeA = a.properties?.created_at || '';
				const timeB = b.properties?.created_at || '';
				return timeA.localeCompare(timeB);
			});
	});

	async function handleQuickAddEntry() {
		if (!node || node.label !== 'Idea') return;
		const text = newEntryInput.trim();
		if (!text) return;

		const ideaId = node.properties.id || node.id.replace('idea:', '');
		isSubmitting = true;
		try {
			await onAddEntry(ideaId, text);
			newEntryInput = '';
		} finally {
			isSubmitting = false;
		}
	}

	function formatTimestamp(isoStr: string) {
		if (!isoStr) return '';
		try {
			const d = new Date(isoStr);
			return d.toLocaleDateString(undefined, {
				month: 'short',
				day: 'numeric',
				hour: '2-digit',
				minute: '2-digit'
			});
		} catch {
			return isoStr.slice(0, 16).replace('T', ' ');
		}
	}
</script>

{#if node}
	<div class="drawer-backdrop" onclick={onClose} role="presentation">
		<!-- svelte-ignore a11y_click_events_have_key_events -->
		<div class="drawer-panel" onclick={(e) => e.stopPropagation()} role="dialog" aria-modal="true" tabindex="-1">
			<!-- Drawer Header -->
			<div class="drawer-header">
				<div class="header-type-badge">
					{#if node.label === 'Area'}
						<span class="badge badge-area"><Layers size={13} /> Area</span>
					{:else if node.label === 'Project'}
						<span class="badge badge-project"><Folder size={13} /> Project</span>
					{:else if node.label === 'Idea'}
						<span class="badge badge-idea"><Lightbulb size={13} /> Idea</span>
					{:else if node.label === 'Tag'}
						<span class="badge badge-tag"><Hash size={13} /> Tag</span>
					{:else if node.label === 'Task'}
						<span class="badge badge-task"><CheckSquare size={13} /> Task</span>
					{:else if node.label === 'Entry'}
						<span class="badge badge-entry"><Sparkles size={13} /> Evolution Log</span>
					{:else}
						<span class="badge">{node.label}</span>
					{/if}
				</div>

				<button class="btn-ghost btn-icon" onclick={onClose} aria-label="Close details">
					<X size={18} />
				</button>
			</div>

			<!-- Drawer Body -->
			<div class="drawer-body">
				<!-- Node Hero -->
				<div class="node-hero">
					<h3 class="node-hero-title">{node.name}</h3>
					<div class="hero-meta-row">
						<span class="node-id-text">{node.id}</span>
						{#if node.label === 'Idea' && node.properties?.status}
							<span class="badge badge-status-{node.properties.status}">
								{node.properties.status.replace('_', ' ').toUpperCase()}
							</span>
						{/if}
					</div>
				</div>

				<!-- Action Buttons for Idea / Project / Area -->
				<div class="quick-actions-bar">
					{#if node.label === 'Idea'}
						<button
							class="btn btn-secondary btn-sm"
							onclick={() => {
								const ideaId = node.properties.id || node.id.replace('idea:', '');
								let projName = '';
								let areaName = '';
								const projLink = connections.outgoing.find((c) => c.link.type === 'BELONGS_TO');
								if (projLink && projLink.targetNode) {
									projName = projLink.targetNode.properties.name || projLink.targetNode.name;
								}
								const areaLink = connections.incoming.find((c) => c.link.type === 'HAS_IDEA');
								if (areaLink && areaLink.targetNode) {
									areaName = areaLink.targetNode.properties.name || areaLink.targetNode.name;
								}
								
								// Find tags attached to the project
								let tagNames: string[] = [];
								if (projLink && projLink.targetNode) {
									const projTargetId = projLink.targetNode.id;
									tagNames = graphData.links
										.filter((l) => {
											const src = typeof l.source === 'object' ? l.source.id : l.source;
											return src === projTargetId && l.type === 'HAS_TAG';
										})
										.map((l) => {
											const tgtId = typeof l.target === 'object' ? l.target.id : l.target;
											const tgtNode = graphData.nodes.find((n) => n.id === tgtId);
											return (tgtNode?.properties.name || tgtNode?.name || '').replace('#', '');
										});
								}

								onEditIdea({
									id: ideaId,
									content: node.properties.content || node.name,
									created_at: node.properties.created_at || '',
									status: node.properties.status || 'backlog',
									project: projName,
									area: areaName,
									tags: tagNames,
									entries: entryNodes.map(e => ({ id: e.properties.id || e.id, content: e.name, created_at: e.properties.created_at || '' }))
								});
							}}
						>
							<Edit3 size={14} /> Edit Idea
						</button>
						<button
							class="btn btn-danger btn-sm"
							onclick={() => {
								const ideaId = node.properties.id || node.id.replace('idea:', '');
								onDeleteIdea(ideaId);
								onClose();
							}}
						>
							<Trash2 size={14} /> Delete
						</button>
					{:else if node.label === 'Project'}
						{@const projName = node.properties.name || node.name}
						{@const projObj = appState.projects.find((p) => p.name.toLowerCase() === projName.toLowerCase())}
						<button
							class="btn btn-secondary btn-sm"
							onclick={() => {
								if (projObj) {
									appState.openEditProjectModal(projObj);
								} else {
									appState.openNewProjectModal(node.properties.area || undefined);
								}
							}}
						>
							<Edit3 size={14} /> Edit Project
						</button>
						<button
							class="btn btn-danger btn-sm"
							onclick={() => {
								if (confirm(`Are you sure you want to delete project "${projName}"?`)) {
									appState.removeProject(projName);
									onClose();
								}
							}}
						>
							<Trash2 size={14} /> Delete
						</button>
					{:else if node.label === 'Task'}
						{@const taskId = node.properties.id || node.id.replace('task:', '')}
						{@const taskObj = appState.tasks.find((t) => t.id === taskId)}
						<button
							class="btn btn-secondary btn-sm"
							onclick={() => {
								if (taskObj) {
									appState.openEditTaskModal(taskObj);
								}
							}}
						>
							<Edit3 size={14} /> Edit Task
						</button>
						<button
							class="btn btn-danger btn-sm"
							onclick={() => {
								if (confirm(`Delete task "${node.name}"?`)) {
									appState.removeTask(taskId);
									onClose();
								}
							}}
						>
							<Trash2 size={14} /> Delete
						</button>
					{/if}
				</div>

				<!-- Description block for Task Node -->
				{#if node.label === 'Task' && node.properties?.description}
					<div class="section-box">
						<h4 class="section-heading">Description</h4>
						<p class="node-desc-text">{node.properties.description}</p>
					</div>
				{/if}

				<!-- Tasks Section for Project Nodes -->
				{#if node.label === 'Project'}
					<div class="section-box">
						<h4 class="section-heading">
							<CheckSquare size={13} class="inline-icon text-node-task" /> Project Tasks ({taskNodes.length})
						</h4>

						<div class="drawer-tasks-list">
							{#if taskNodes.length === 0}
								<div class="drawer-empty-entries">No tasks created yet for this project.</div>
							{:else}
								{#each taskNodes as taskItem (taskItem.id)}
									{@const taskId = taskItem.properties?.id || taskItem.id.replace('task:', '')}
									{@const taskStatus = taskItem.properties?.status || 'todo'}
									{@const isDone = taskStatus === 'done'}
									<div class="drawer-task-item {isDone ? 'task-done' : ''}">
										<button
											class="task-checkbox-btn {isDone ? 'checked' : ''}"
											onclick={() => onUpdateTaskStatus(taskId, isDone ? 'todo' : 'done')}
											title={isDone ? 'Mark as To Do' : 'Mark as Done'}
										>
											{#if isDone}
												<CheckCircle2 size={16} class="check-icon-done" />
											{:else}
												<CircleDot size={16} class="check-icon-todo" />
											{/if}
										</button>

										<div class="task-info-wrap">
											<span class="task-title-text">{taskItem.properties?.title || taskItem.name}</span>
											{#if taskItem.properties?.description}
												<span class="task-sub-desc">{taskItem.properties.description}</span>
											{/if}
										</div>

										<div class="task-actions-row">
											<select
												class="task-status-pill badge-task-status-{taskStatus}"
												value={taskStatus}
												onchange={(e) => onUpdateTaskStatus(taskId, e.currentTarget.value as TaskStatus)}
												title="Change task status"
											>
												<option value="todo">To Do</option>
												<option value="in_progress">In Progress</option>
												<option value="done">Done</option>
											</select>

											<button
												class="btn-del-entry"
												title="Delete task"
												onclick={() => onDeleteTask(taskId)}
											>
												<Trash2 size={12} />
											</button>
										</div>
									</div>
								{/each}
							{/if}
						</div>
					</div>
				{/if}

				<!-- Research & Evolution Section for Idea Nodes -->
				{#if node.label === 'Idea'}
					<div class="section-box">
						<h4 class="section-heading">
							<Sparkles size={13} class="inline-icon text-node-entry" /> Research & Evolution Notes ({entryNodes.length})
						</h4>

						<div class="drawer-entries-list">
							{#if entryNodes.length === 0}
								<div class="drawer-empty-entries">No research notes or findings logged yet for this idea.</div>
							{:else}
								{#each entryNodes as entry (entry.id)}
									<div class="drawer-entry-card">
										<div class="entry-header-row">
											<span class="entry-time-pill">
												<Clock size={10} />
												{formatTimestamp(entry.properties?.created_at)}
											</span>
											<button
												class="btn-del-entry"
												title="Delete entry"
												onclick={() => {
													const ideaId = node.properties.id || node.id.replace('idea:', '');
													const entryId = entry.properties.id || entry.id.replace('entry:', '');
													onDeleteEntry(ideaId, entryId);
												}}
											>
												<Trash2 size={11} />
											</button>
										</div>
										<p class="entry-text-p">{entry.properties?.content || entry.name}</p>
									</div>
								{/each}
							{/if}

							<!-- Quick inline entry form in drawer -->
							<div class="drawer-add-entry-row">
								<input
									type="text"
									placeholder="Add research finding, link, or note..."
									bind:value={newEntryInput}
									onkeydown={(e) => {
										if (e.key === 'Enter') {
											e.preventDefault();
											handleQuickAddEntry();
										}
									}}
									class="drawer-entry-input"
								/>
								<button
									class="btn btn-primary btn-icon btn-xs"
									title="Save research note"
									onclick={handleQuickAddEntry}
									disabled={isSubmitting || !newEntryInput.trim()}
								>
									<Send size={12} />
								</button>
							</div>
						</div>
					</div>
				{/if}

				<!-- Properties Table -->
				<div class="section-box">
					<h4 class="section-heading">Properties</h4>
					<div class="properties-list">
						{#each Object.entries(node.properties || {}) as [key, value]}
							<div class="prop-row">
								<span class="prop-key">{key}</span>
								<span class="prop-val">{typeof value === 'object' ? JSON.stringify(value) : String(value)}</span>
							</div>
						{/each}
					</div>
				</div>

				<!-- Connected Graph Neighbors -->
				<div class="section-box">
					<h4 class="section-heading">Connected Nodes ({connections.incoming.length + connections.outgoing.length})</h4>

					<!-- Outgoing Links -->
					{#if connections.outgoing.length > 0}
						<div class="conn-group">
							<span class="conn-direction">Outgoing Relationships</span>
							{#each connections.outgoing as conn}
								{#if conn.targetNode}
									<button
										class="conn-item"
										onclick={() => conn.targetNode && onSelectNode(conn.targetNode)}
									>
										<span class="rel-label">&minus;[:{conn.link.type}]&rarr;</span>
										<span class="conn-node-name">{conn.targetNode.name}</span>
										<span class="badge badge-sm">{conn.targetNode.label}</span>
									</button>
								{/if}
							{/each}
						</div>
					{/if}

					<!-- Incoming Links -->
					{#if connections.incoming.length > 0}
						<div class="conn-group">
							<span class="conn-direction">Incoming Relationships</span>
							{#each connections.incoming as conn}
								{#if conn.targetNode}
									<button
										class="conn-item"
										onclick={() => conn.targetNode && onSelectNode(conn.targetNode)}
									>
										<span class="rel-label">&larr;[:{conn.link.type}]&minus;</span>
										<span class="conn-node-name">{conn.targetNode.name}</span>
										<span class="badge badge-sm">{conn.targetNode.label}</span>
									</button>
								{/if}
							{/each}
						</div>
					{/if}
				</div>
			</div>
		</div>
	</div>
{/if}

<style>
	.drawer-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(4, 7, 13, 0.4);
		backdrop-filter: blur(2px);
		z-index: 100;
		display: flex;
		justify-content: flex-end;
	}

	.drawer-panel {
		width: 100%;
		max-width: 440px;
		height: 100%;
		background: var(--bg-surface);
		border-left: 1px solid var(--border-medium);
		box-shadow: var(--shadow-lg);
		display: flex;
		flex-direction: column;
		animation: drawerSlideIn 0.25s cubic-bezier(0.16, 1, 0.3, 1);
		overflow-y: auto;
	}

	@keyframes drawerSlideIn {
		from { transform: translateX(100%); }
		to { transform: translateX(0); }
	}

	.drawer-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 20px;
		border-bottom: 1px solid var(--border-subtle);
		position: sticky;
		top: 0;
		background: var(--bg-surface);
		z-index: 10;
	}

	.drawer-body {
		padding: 20px;
		display: flex;
		flex-direction: column;
		gap: 20px;
	}

	.node-hero {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 14px 16px;
	}

	.node-hero-title {
		font-size: 15px;
		font-weight: 700;
		color: var(--text-primary);
		line-height: 1.4;
		margin-bottom: 6px;
		word-break: break-word;
	}

	.hero-meta-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}

	.node-id-text {
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.node-desc-text {
		font-size: 13px;
		color: var(--text-secondary);
		line-height: 1.5;
		white-space: pre-wrap;
	}

	.task-info-wrap {
		display: flex;
		flex-direction: column;
		flex: 1;
		min-width: 0;
	}

	.task-sub-desc {
		font-size: 11px;
		color: var(--text-muted);
		line-height: 1.35;
		margin-top: 2px;
	}

	.quick-actions-bar {
		display: flex;
		gap: 8px;
	}

	.section-box {
		display: flex;
		flex-direction: column;
		gap: 10px;
	}

	.section-heading {
		font-size: 11px;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: var(--text-muted);
	}

	.text-node-entry {
		color: var(--node-entry);
	}

	:global(.inline-icon) {
		vertical-align: -2px;
		margin-right: 2px;
	}

	.drawer-entries-list {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 12px;
		display: flex;
		flex-direction: column;
		gap: 8px;
	}

	.drawer-empty-entries {
		font-size: 12px;
		color: var(--text-muted);
		padding: 4px 0;
	}

	.drawer-entry-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 8px 10px;
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.entry-header-row {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.entry-time-pill {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: 10px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.btn-del-entry {
		background: transparent;
		border: none;
		color: var(--text-muted);
		cursor: pointer;
		padding: 0 2px;
	}

	.btn-del-entry:hover {
		color: var(--danger);
	}

	.entry-text-p {
		font-size: 12px;
		color: var(--text-primary);
		line-height: 1.4;
	}

	.drawer-add-entry-row {
		display: flex;
		align-items: center;
		gap: 6px;
		margin-top: 4px;
	}

	.drawer-entry-input {
		flex: 1;
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 6px 10px;
		font-size: 12px;
		color: var(--text-primary);
		outline: none;
	}

	.drawer-entry-input:focus {
		border-color: var(--border-focus);
	}

	.properties-list {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		overflow: hidden;
	}

	.prop-row {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		padding: 8px 12px;
		font-size: 12px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.prop-row:last-child {
		border-bottom: none;
	}

	.prop-key {
		color: var(--text-secondary);
		font-weight: 600;
		font-family: var(--font-mono);
		font-size: 11px;
	}

	.prop-val {
		color: var(--text-primary);
		max-width: 220px;
		word-break: break-word;
		text-align: right;
	}

	.conn-group {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.conn-direction {
		font-size: 10px;
		font-weight: 600;
		text-transform: uppercase;
		color: var(--text-muted);
		letter-spacing: 0.04em;
		margin-top: 4px;
	}

	.conn-item {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
		padding: 8px 10px;
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		cursor: pointer;
		text-align: left;
		transition: all var(--transition-fast);
	}

	.drawer-tasks-list {
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.drawer-task-item {
		display: flex;
		align-items: center;
		gap: 8px;
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 7px 10px;
		transition: all var(--transition-fast);
	}

	.drawer-task-item.task-done {
		opacity: 0.7;
	}

	.drawer-task-item.task-done .task-title-text {
		text-decoration: line-through;
		color: var(--text-muted);
	}

	.task-checkbox-btn {
		background: transparent;
		border: none;
		padding: 0;
		cursor: pointer;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.check-icon-done {
		color: var(--success);
	}

	.check-icon-todo {
		color: var(--text-muted);
	}

	.task-title-text {
		flex: 1;
		font-size: 12px;
		color: var(--text-primary);
		line-height: 1.3;
	}

	.task-actions-row {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.task-status-pill {
		font-size: 10px;
		font-weight: 600;
		padding: 2px 6px;
		border-radius: var(--radius-full);
		border: 1px solid var(--border-subtle);
		background: var(--bg-surface);
		color: var(--text-secondary);
		cursor: pointer;
		outline: none;
	}

	.badge-task-status-todo {
		border-color: rgba(245, 158, 11, 0.3);
		color: #fcd34d;
	}

	.badge-task-status-in_progress {
		border-color: rgba(56, 189, 248, 0.3);
		color: #7dd3fc;
	}

	.badge-task-status-done {
		border-color: rgba(16, 185, 129, 0.3);
		color: #6ee7b7;
	}

	.badge-task {
		background: rgba(236, 72, 153, 0.15);
		border: 1px solid rgba(236, 72, 153, 0.3);
		color: #f472b6;
	}

	.text-node-task {
		color: #ec4899;
	}

	.conn-item:hover {
		background: var(--bg-surface-hover);
		border-color: var(--border-focus);
	}

	.rel-label {
		font-family: var(--font-mono);
		font-size: 10px;
		color: var(--text-muted);
		flex-shrink: 0;
	}

	.conn-node-name {
		flex: 1;
		font-size: 12px;
		font-weight: 600;
		color: var(--text-primary);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.badge-sm {
		font-size: 9px;
		padding: 1px 6px;
	}
</style>
