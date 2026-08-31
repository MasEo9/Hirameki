<script lang="ts">
	import type { TaskItem, ProjectItem, Idea, Metadata, WorkflowStatus } from '$lib/types';
	import { appState } from '$lib/stores/app.svelte';
	import Badge from '$lib/components/common/Badge.svelte';
	import { 
		Layers, 
		Folder, 
		Lightbulb,
		Edit3,
		Trash2, 
		ExternalLink, 
		CheckCircle2, 
		CircleDot, 
		Inbox, 
		Zap, 
		X,
		ArrowRight,
		ArrowLeft,
		ChevronDown,
		ChevronRight,
		Hash,
		Rows,
		Columns
	} from 'lucide-svelte';

	interface Props {
		tasks?: TaskItem[];
		projects?: ProjectItem[];
		ideas?: Idea[];
		metadata?: Metadata;
		searchQuery?: string;
		collapsedSwimlanes?: Record<string, boolean>;
		layoutMode?: 'swimlanes' | 'projects';
		selectedArea?: string;
		selectedProject?: string;
		selectedTag?: string;
		onUpdateTaskStatus?: (taskId: string, status: WorkflowStatus) => Promise<void> | void;
		onUpdateProjectStatus?: (projectName: string, status: WorkflowStatus) => Promise<void> | void;
		onAddTask?: (task: { title: string; project: string; area?: string; status?: WorkflowStatus }) => Promise<void> | void;
		onEditTask?: (task: TaskItem) => void;
		onDeleteTask?: (taskId: string) => Promise<void> | void;
		onLocateInGraph?: (nodeId: string) => void;
	}

	let {
		tasks = [],
		projects = [],
		ideas = [],
		metadata = { areas: [], projects: [], tags: [] },
		searchQuery = '',
		collapsedSwimlanes = $bindable<Record<string, boolean>>({}),
		layoutMode = $bindable<'swimlanes' | 'projects'>('swimlanes'),
		selectedArea = $bindable<string>(''),
		selectedProject = $bindable<string>(''),
		selectedTag = $bindable<string>(''),
		onUpdateTaskStatus = async () => {},
		onUpdateProjectStatus = async () => {},
		onAddTask = async () => {},
		onEditTask = () => {},
		onDeleteTask = async () => {},
		onLocateInGraph = () => {}
	}: Props = $props();

	// State for drag and drop (tasks or projects)
	let draggedTaskId = $state<string | null>(null);
	let draggedProjectName = $state<string | null>(null);
	let dragOverTarget = $state<{ columnId: WorkflowStatus; projectName?: string } | null>(null);

	// Inline quick add input per swimlane / column
	let swimlaneNewTask = $state<Record<string, string>>({});
	let isSubmitting = $state<Record<string, boolean>>({});

	const columns: { id: WorkflowStatus; title: string; subtitle: string; icon: any; color: string; bg: string; border: string }[] = [
		{
			id: 'backlog',
			title: 'Backlog',
			subtitle: 'Queued & raw concepts',
			icon: Inbox,
			color: '#94a3b8',
			bg: 'rgba(148, 163, 184, 0.08)',
			border: 'rgba(148, 163, 184, 0.25)'
		},
		{
			id: 'todo',
			title: 'To Do',
			subtitle: 'Planned for execution',
			icon: CircleDot,
			color: '#f59e0b',
			bg: 'rgba(245, 158, 11, 0.08)',
			border: 'rgba(245, 158, 11, 0.25)'
		},
		{
			id: 'in_progress',
			title: 'In Progress',
			subtitle: 'Actively in flight (5 max)',
			icon: Zap,
			color: '#38bdf8',
			bg: 'rgba(56, 189, 248, 0.08)',
			border: 'rgba(56, 189, 248, 0.25)'
		},
		{
			id: 'done',
			title: 'Done',
			subtitle: 'Completed',
			icon: CheckCircle2,
			color: '#10b981',
			bg: 'rgba(16, 185, 129, 0.08)',
			border: 'rgba(16, 185, 129, 0.25)'
		}
	];

	// Filtered Tasks
	let filteredTasks = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		return tasks.filter((t) => {
			if (selectedArea && (t.area || '').toLowerCase() !== selectedArea.toLowerCase()) {
				return false;
			}
			if (selectedProject && (t.project || '').toLowerCase() !== selectedProject.toLowerCase()) {
				return false;
			}
			if (selectedTag && !t.tags.some(tag => tag.toLowerCase() === selectedTag.toLowerCase())) {
				return false;
			}
			if (q) {
				const matchTitle = t.title.toLowerCase().includes(q);
				const matchProject = (t.project || '').toLowerCase().includes(q);
				const matchArea = (t.area || '').toLowerCase().includes(q);
				const matchIdea = (t.idea || '').toLowerCase().includes(q);
				const matchTags = t.tags.some(tag => tag.toLowerCase() === q);
				return matchTitle || matchProject || matchArea || matchIdea || matchTags;
			}
			return true;
		});
	});

	// Filtered Projects
	let filteredProjects = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		return projects.filter((p) => {
			if (selectedArea && (p.area || '').toLowerCase() !== selectedArea.toLowerCase()) {
				return false;
			}
			if (selectedProject && p.name.toLowerCase() !== selectedProject.toLowerCase()) {
				return false;
			}
			if (selectedTag && !p.tags.some(tag => tag.toLowerCase() === selectedTag.toLowerCase())) {
				return false;
			}
			if (q) {
				const matchName = p.name.toLowerCase().includes(q);
				const matchArea = (p.area || '').toLowerCase().includes(q);
				const matchTags = p.tags.some(tag => tag.toLowerCase() === q);
				const matchIdea = p.ideas.some(i => i.toLowerCase().includes(q));
				return matchName || matchArea || matchTags || matchIdea;
			}
			return true;
		});
	});

	// List of Projects to render as swimlanes (from filtered tasks + projects list)
	let activeSwimlaneProjects = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		const projMap = new Map<string, { name: string; area: string | null; idea: string | null; tags: string[]; totalTasks: number; doneTasks: number }>();

		// Initialize from project list
		for (const p of projects) {
			if (selectedArea && (p.area || '').toLowerCase() !== selectedArea.toLowerCase()) continue;
			if (selectedProject && p.name.toLowerCase() !== selectedProject.toLowerCase()) continue;
			if (selectedTag && !p.tags.some(tag => tag.toLowerCase() === selectedTag.toLowerCase())) continue;

			projMap.set(p.name.toLowerCase(), {
				name: p.name,
				area: p.area || null,
				idea: p.ideas && p.ideas.length > 0 ? p.ideas[0] : null,
				tags: p.tags || [],
				totalTasks: p.tasks_count || 0,
				doneTasks: p.tasks_completed_count || 0
			});
		}

		// Supplement from tasks
		for (const t of filteredTasks) {
			if (!t.project) continue;
			const key = t.project.toLowerCase();
			if (!projMap.has(key)) {
				projMap.set(key, {
					name: t.project,
					area: t.area || null,
					idea: t.idea || null,
					tags: t.tags || [],
					totalTasks: 0,
					doneTasks: 0
				});
			}
		}

		let result = Array.from(projMap.values());

		// Search filtering
		if (q) {
			result = result.filter(p => {
				const matchName = p.name.toLowerCase().includes(q);
				const matchArea = (p.area || '').toLowerCase().includes(q);
				const matchIdea = (p.idea || '').toLowerCase().includes(q);
				const matchTasks = filteredTasks.some(t => t.project?.toLowerCase() === p.name.toLowerCase());
				return matchName || matchArea || matchIdea || matchTasks;
			});
		}

		return result.sort((a, b) => a.name.localeCompare(b.name));
	});

	function getTasksForSwimlaneColumn(projectName: string, status: WorkflowStatus) {
		return filteredTasks.filter((t) => (t.project || '').toLowerCase() === projectName.toLowerCase() && (t.status || 'backlog') === status);
	}

	function getProjectsForStatusColumn(status: WorkflowStatus) {
		return filteredProjects.filter((p) => (p.status || 'backlog') === status);
	}

	function toggleSwimlane(projectName: string) {
		const next = {
			...collapsedSwimlanes,
			[projectName]: !collapsedSwimlanes[projectName]
		};
		collapsedSwimlanes = next;
		appState.setKanbanCollapsedSwimlanes(next);
	}

	function expandAllSwimlanes() {
		collapsedSwimlanes = {};
		appState.setKanbanCollapsedSwimlanes({});
	}

	function collapseAllSwimlanes() {
		const next: Record<string, boolean> = {};
		for (const p of activeSwimlaneProjects) {
			next[p.name] = true;
		}
		collapsedSwimlanes = next;
		appState.setKanbanCollapsedSwimlanes(next);
	}

	// Task Drag & drop handlers
	function handleTaskDragStart(e: DragEvent, taskId: string) {
		draggedTaskId = taskId;
		draggedProjectName = null;
		if (e.dataTransfer) {
			e.dataTransfer.effectAllowed = 'move';
			e.dataTransfer.setData('text/plain', taskId);
		}
	}

	// Project Drag & drop handlers (for Project-Level view)
	function handleProjectDragStart(e: DragEvent, projectName: string) {
		draggedProjectName = projectName;
		draggedTaskId = null;
		if (e.dataTransfer) {
			e.dataTransfer.effectAllowed = 'move';
			e.dataTransfer.setData('text/plain', projectName);
		}
	}

	function handleDragOver(e: DragEvent, columnId: WorkflowStatus, projectName?: string) {
		e.preventDefault();
		if (e.dataTransfer) {
			e.dataTransfer.dropEffect = 'move';
		}
		dragOverTarget = { columnId, projectName };
	}

	function handleDragLeave(e: DragEvent) {
		const target = e.currentTarget as HTMLElement | null;
		const related = e.relatedTarget as HTMLElement | null;
		if (related && target && target.contains(related)) {
			return;
		}
		dragOverTarget = null;
	}

	async function handleDrop(e: DragEvent, targetColumnId: WorkflowStatus, targetProjectName?: string) {
		e.preventDefault();
		dragOverTarget = null;

		if (draggedTaskId) {
			const tid = draggedTaskId;
			draggedTaskId = null;
			await onUpdateTaskStatus(tid, targetColumnId);
		} else if (draggedProjectName) {
			const pName = draggedProjectName;
			draggedProjectName = null;
			await onUpdateProjectStatus(pName, targetColumnId);
		}
	}

	function getNextStatus(curr: WorkflowStatus): WorkflowStatus {
		switch (curr) {
			case 'backlog': return 'todo';
			case 'todo': return 'in_progress';
			case 'in_progress': return 'done';
			case 'done': return 'done';
		}
	}

	function getPrevStatus(curr: WorkflowStatus): WorkflowStatus {
		switch (curr) {
			case 'done': return 'in_progress';
			case 'in_progress': return 'todo';
			case 'todo': return 'backlog';
			case 'backlog': return 'backlog';
		}
	}

	async function submitQuickTask(projectName: string, columnId: WorkflowStatus) {
		const key = `${projectName}::${columnId}`;
		const text = (swimlaneNewTask[key] || '').trim();
		if (!text) return;

		isSubmitting[key] = true;
		try {
			await onAddTask({
				title: text,
				project: projectName,
				status: columnId
			});
			swimlaneNewTask[key] = '';
		} finally {
			isSubmitting[key] = false;
		}
	}
</script>

<div class="kanban-wrapper">
	<!-- Top Controls Toolbar -->
	<div class="kanban-toolbar">
		<div class="toolbar-left">
			<!-- Layout View Mode Switcher: Task Swimlanes vs Project Status Board -->
			<div class="view-mode-toggle">
				<button
					class="mode-btn {layoutMode === 'swimlanes' ? 'active' : ''}"
					onclick={() => {
						layoutMode = 'swimlanes';
						appState.setKanbanLayoutMode('swimlanes');
					}}
					title="Task Swimlanes grouped by Project"
				>
					<Rows size={14} />
					<span>Task Swimlanes</span>
				</button>
				<button
					class="mode-btn {layoutMode === 'projects' ? 'active' : ''}"
					onclick={() => {
						layoutMode = 'projects';
						appState.setKanbanLayoutMode('projects');
					}}
					title="Project Status Kanban Board"
				>
					<Columns size={14} />
					<span>Project Status Board</span>
				</button>
			</div>

			<!-- In-Progress 5 Projects WIP Limit Monitor -->
			<div class="wip-limit-indicator {appState.inProgressProjectsCount >= appState.maxInProgressProjects ? 'limit-reached' : ''}">
				<Zap size={13} class={appState.inProgressProjectsCount >= appState.maxInProgressProjects ? 'text-warning' : 'text-primary'} />
				<span class="wip-text">Active:</span>
				<span class="wip-count">{appState.inProgressProjectsCount}/{appState.maxInProgressProjects} max</span>
			</div>

			<!-- Area Filter Pills -->
			<div class="filter-pills-group">
				<span class="filter-label"><Layers size={12} /> Area:</span>
				<button
					class="pill-btn {selectedArea === '' ? 'active' : ''}"
					onclick={() => (selectedArea = '')}
				>
					All
				</button>
				{#each metadata.areas as a}
					<button
						class="pill-btn pill-area {selectedArea === a ? 'active' : ''}"
						onclick={() => (selectedArea = selectedArea === a ? '' : a)}
					>
						{a}
					</button>
				{/each}
			</div>

			<!-- Project Filter Dropdown -->
			{#if metadata.projects && metadata.projects.length > 0}
				<div class="select-wrapper">
					<Folder size={12} class="select-icon" />
					<select bind:value={selectedProject} class="filter-select">
						<option value="">All Projects ({metadata.projects.length})</option>
						{#each metadata.projects as p}
							<option value={p.name}>{p.name} {p.area ? `(${p.area})` : ''}</option>
						{/each}
					</select>
				</div>
			{/if}

			<!-- Tag Filter Tag Chip -->
			{#if selectedTag}
				<button class="active-tag-chip" onclick={() => (selectedTag = '')} title="Clear tag filter">
					<Hash size={11} />
					<span>{selectedTag}</span>
					<X size={11} />
				</button>
			{/if}

			{#if selectedArea || selectedProject || selectedTag}
				<button
					class="btn-reset-filters"
					onclick={() => {
						selectedArea = '';
						selectedProject = '';
						selectedTag = '';
					}}
				>
					Reset
				</button>
			{/if}
		</div>

		<!-- Toolbar Right Actions -->
		<div class="toolbar-right">
			{#if layoutMode === 'swimlanes'}
				<div class="expand-collapse-group">
					<button class="btn btn-ghost btn-xs" onclick={expandAllSwimlanes} title="Expand all swimlanes">
						Expand All
					</button>
					<button class="btn btn-ghost btn-xs" onclick={collapseAllSwimlanes} title="Collapse all swimlanes">
						Collapse All
					</button>
				</div>
			{/if}
		</div>
	</div>

	<!-- ========================================== -->
	<!-- VIEW 1: TASK SWIMLANES (Grouped by Project)-->
	<!-- ========================================== -->
	{#if layoutMode === 'swimlanes'}
		<div class="swimlanes-scroll-container">
			<div class="swimlanes-table">
				<!-- Header Row: 5 Columns -->
				<div class="swimlane-header-row">
					<div class="header-col-project">
						<div class="header-main-title">
							<Folder size={15} class="text-node-project" />
							<span>Projects</span>
							<span class="header-main-count">{activeSwimlaneProjects.length}</span>
						</div>
					</div>

					{#each columns as col (col.id)}
						{@const Icon = col.icon}
						<div class="header-col-status">
							<div class="status-badge-wrap" style="color: {col.color};">
								<Icon size={14} />
								<span class="col-title-text">{col.title}</span>
								{#if col.id === 'in_progress'}
									<span class="col-wip-pill {appState.inProgressProjectsCount >= appState.maxInProgressProjects ? 'full' : ''}">
										{appState.inProgressProjectsCount}/{appState.maxInProgressProjects}
									</span>
								{/if}
							</div>
							<span class="col-desc-text">{col.subtitle}</span>
						</div>
					{/each}
				</div>

				<!-- Swimlanes Body (1 Row per Project) -->
				<div class="swimlanes-body">
					{#if activeSwimlaneProjects.length === 0}
						<div class="empty-kanban-notice">
							<Folder size={32} class="text-muted mb-2" />
							<p class="empty-title">No projects or tasks match current filters</p>
							<p class="empty-subtitle">Try adjusting your search or area/tag filters above.</p>
						</div>
					{/if}

					{#each activeSwimlaneProjects as proj (proj.name)}
						{@const isCollapsed = !!collapsedSwimlanes[proj.name]}
						{@const projTasks = filteredTasks.filter(t => (t.project || '').toLowerCase() === proj.name.toLowerCase())}
						{@const doneTasks = projTasks.filter(t => (t.status || 'backlog') === 'done').length}
						{@const pct = projTasks.length > 0 ? Math.round((doneTasks / projTasks.length) * 100) : 0}
						{@const fullProj = projects.find((p) => p.name.toLowerCase() === proj.name.toLowerCase()) || { name: proj.name, area: proj.area, status: 'backlog', ideas_count: 0, tasks_count: projTasks.length, tasks_completed_count: doneTasks, tags: proj.tags, ideas: [] }}

						<!-- Swimlane Container -->
						<div class="swimlane-row-wrapper {isCollapsed ? 'collapsed' : ''}">
							{#if isCollapsed}
								<!-- Collapsed State: Single Compact Line -->
								<!-- svelte-ignore a11y_click_events_have_key_events -->
								<div class="collapsed-header-line" onclick={() => toggleSwimlane(proj.name)} role="button" tabindex="0">
									<div class="collapsed-title-left">
										<button class="caret-btn" aria-label="Expand {proj.name}">
											<ChevronRight size={15} />
										</button>
										<Folder size={14} class="text-node-project" />
										<span class="collapsed-proj-name">{proj.name}</span>
										{#if proj.area}
											<span class="badge badge-area"><Layers size={10} /> {proj.area}</span>
										{/if}
										<span class="collapsed-task-count">
											{projTasks.length} {projTasks.length === 1 ? 'task' : 'tasks'} ({doneTasks} done)
										</span>
									</div>

									<div class="collapsed-actions-right" onclick={(e) => e.stopPropagation()} role="presentation">
										<button
											class="action-btn"
											title="Edit Project"
											onclick={() => appState.openEditProjectModal(fullProj)}
										>
											<Edit3 size={12} />
										</button>
										<button
											class="action-btn"
											title="View Project in Graph"
											onclick={() => onLocateInGraph(`project:${proj.name}`)}
										>
											<ExternalLink size={12} />
										</button>
										<button
											class="action-btn danger"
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
							{:else}
								<!-- Expanded State: 5-Column Grid -->
								<div class="expanded-swimlane-grid">
									<!-- Left Project Details Card -->
									<div class="swimlane-project-card">
										<div class="proj-card-top">
											<!-- svelte-ignore a11y_click_events_have_key_events -->
											<div class="proj-title-group" onclick={() => toggleSwimlane(proj.name)} role="button" tabindex="0">
												<button class="caret-btn" aria-label="Collapse {proj.name}">
													<ChevronDown size={15} />
												</button>
												<Folder size={14} class="text-node-project" />
												<h4 class="proj-name-title">{proj.name}</h4>
											</div>

											<div class="proj-card-actions">
												<button
													class="action-btn"
													title="Edit Project"
													onclick={() => appState.openEditProjectModal(fullProj)}
												>
													<Edit3 size={12} />
												</button>
												<button
													class="action-btn"
													title="View Project in Graph"
													onclick={() => onLocateInGraph(`project:${proj.name}`)}
												>
													<ExternalLink size={12} />
												</button>
												<button
													class="action-btn danger"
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

										<!-- Area Badge & Idea Spark Snippet -->
										<div class="proj-meta-chips">
											{#if proj.area}
												<span class="badge badge-area"><Layers size={10} /> {proj.area}</span>
											{/if}
											{#if proj.idea}
												<div class="proj-idea-box" title="Originating Spark: {proj.idea}">
													<span class="text-node-idea"><Lightbulb size={10} /></span>
													<span class="idea-text-crop">{proj.idea}</span>
												</div>
											{/if}
										</div>

										<!-- Tasks Execution Progress Bar -->
										<div class="proj-progress-box">
											<div class="progress-labels">
												<span class="progress-lbl">{doneTasks}/{projTasks.length} Completed</span>
												<span class="progress-pct">{pct}%</span>
											</div>
											<div class="progress-bar-track">
												<div class="progress-bar-fill" style="width: {pct}%;"></div>
											</div>
										</div>
									</div>

									<!-- 4 Status Drop Zone Columns -->
									{#each columns as col (col.id)}
										{@const cellTasks = getTasksForSwimlaneColumn(proj.name, col.id)}
										{@const isDragOver = dragOverTarget?.columnId === col.id && dragOverTarget?.projectName === proj.name}
										{@const quickAddKey = `${proj.name}::${col.id}`}

										<div
											class="swimlane-column-cell {isDragOver ? 'drag-over' : ''}"
											ondragover={(e) => handleDragOver(e, col.id, proj.name)}
											ondragleave={handleDragLeave}
											ondrop={(e) => handleDrop(e, col.id, proj.name)}
											role="region"
											aria-label="{proj.name} {col.title} column"
										>
											<!-- Task Cards List -->
											<div class="cell-tasks-wrapper">
												{#each cellTasks as task (task.id)}
													{@const isDone = task.status === 'done'}

													<div
														class="task-card {draggedTaskId === task.id ? 'being-dragged' : ''} {isDone ? 'card-done' : ''}"
														draggable="true"
														ondragstart={(e) => handleTaskDragStart(e, task.id)}
														ondragend={() => {
															draggedTaskId = null;
															dragOverTarget = null;
														}}
														role="article"
													>
														<div class="task-card-main">
															<button
																class="task-checkbox"
																onclick={() => onUpdateTaskStatus(task.id, isDone ? 'todo' : 'done')}
																title={isDone ? 'Mark as to-do' : 'Mark as done'}
															>
																{#if isDone}
																	<CheckCircle2 size={14} class="icon-done" />
																{:else}
																	<CircleDot size={14} class="icon-todo" />
																{/if}
															</button>

															<button type="button" class="task-title-btn" onclick={() => onEditTask(task)} title="Click to edit task">
																{task.title}
															</button>
														</div>

														<!-- Task Description (if present) -->
														{#if task.description}
															<p class="task-card-desc">{task.description}</p>
														{/if}

														<!-- Card Footer: Tags & Quick Action Step Buttons -->
														<div class="task-card-footer">
															<div class="task-tags-row">
																{#each task.tags as tag}
																	<button
																		class="badge badge-tag clickable {selectedTag === tag ? 'active-tag' : ''}"
																		onclick={() => (selectedTag = selectedTag === tag ? '' : tag)}
																	>
																		#{tag}
																	</button>
																{/each}
															</div>

															<div class="task-actions-group">
																{#if col.id !== 'backlog'}
																	<button
																		class="step-btn"
																		title="Move left"
																		onclick={() => onUpdateTaskStatus(task.id, getPrevStatus(col.id))}
																	>
																		<ArrowLeft size={11} />
																	</button>
																{/if}
																{#if col.id !== 'done'}
																	<button
																		class="step-btn"
																		title="Move right"
																		onclick={() => onUpdateTaskStatus(task.id, getNextStatus(col.id))}
																	>
																		<ArrowRight size={11} />
																	</button>
																{/if}

																<button
																	class="step-btn btn-edit-task"
																	title="Edit Task"
																	onclick={() => onEditTask(task)}
																>
																	<Edit3 size={11} />
																</button>

																<button
																	class="step-btn btn-del-task"
																	title="Delete Task"
																	onclick={() => onDeleteTask(task.id)}
																>
																	<Trash2 size={11} />
																</button>
															</div>
														</div>
													</div>
												{/each}
											</div>
										</div>
									{/each}
								</div>
							{/if}
						</div>
					{/each}
				</div>
			</div>
		</div>

	<!-- ========================================== -->
	<!-- VIEW 2: PROJECT-LEVEL STATUS KANBAN BOARD  -->
	<!-- ========================================== -->
	{:else}
		<div class="project-board-container">
			<div class="project-board-grid">
				{#each columns as col (col.id)}
					{@const colProjects = getProjectsForStatusColumn(col.id)}
					{@const isDragOver = dragOverTarget?.columnId === col.id && !dragOverTarget?.projectName}
					{@const isOverWipLimit = col.id === 'in_progress' && colProjects.length >= appState.maxInProgressProjects}
					{@const Icon = col.icon}

					<div
						class="project-status-column {isDragOver ? 'drag-over' : ''}"
						ondragover={(e) => handleDragOver(e, col.id)}
						ondragleave={handleDragLeave}
						ondrop={(e) => handleDrop(e, col.id)}
						role="region"
						aria-label="{col.title} Projects Column"
					>
						<!-- Column Header -->
						<div class="proj-col-header" style="border-top-color: {col.color};">
							<div class="proj-col-title-row">
								<Icon size={16} color={col.color} />
								<h3 class="proj-col-title">{col.title}</h3>
								
								{#if col.id === 'in_progress'}
									<span class="proj-col-counter {isOverWipLimit ? 'wip-full' : ''}">
										{colProjects.length}/{appState.maxInProgressProjects}
									</span>
								{:else}
									<span class="proj-col-counter">{colProjects.length}</span>
								{/if}
							</div>
							<div class="proj-col-subtitle">
								{#if col.id === 'in_progress'}
									{isOverWipLimit ? 'WIP Limit Reached (5 max)' : `${colProjects.length} of ${appState.maxInProgressProjects} active projects`}
								{:else}
									{col.subtitle}
								{/if}
							</div>
						</div>

						<!-- Projects Cards List in Column -->
						<div class="proj-cards-list">
							{#if colProjects.length === 0}
								<div class="empty-column-placeholder">
									<span>No projects in {col.title}</span>
								</div>
							{/if}

							{#each colProjects as proj (proj.name)}
								{@const projTasks = tasks.filter(t => (t.project || '').toLowerCase() === proj.name.toLowerCase())}
								{@const doneTasks = projTasks.filter(t => (t.status || 'backlog') === 'done').length}
								{@const pct = projTasks.length > 0 ? Math.round((doneTasks / projTasks.length) * 100) : 0}

								<!-- Draggable Project Card -->
								<div
									class="project-kanban-card {draggedProjectName === proj.name ? 'being-dragged' : ''} {col.id === 'in_progress' ? 'is-active-project' : ''}"
									draggable="true"
									ondragstart={(e) => handleProjectDragStart(e, proj.name)}
									ondragend={() => {
										draggedProjectName = null;
										dragOverTarget = null;
									}}
									role="article"
								>
									<!-- Card Top: Area Badge & Action Buttons -->
									<div class="pcard-top">
										<div class="pcard-badges">
											{#if proj.area}
												<Badge variant="area" size="sm">
													<Layers size={10} />
													<span>{proj.area}</span>
												</Badge>
											{/if}
										</div>

										<div class="pcard-actions">
											{#if col.id !== 'backlog'}
												<button
													class="step-btn"
													title="Move back"
													onclick={() => onUpdateProjectStatus(proj.name, getPrevStatus(col.id))}
												>
													<ArrowLeft size={11} />
												</button>
											{/if}
											{#if col.id !== 'done'}
												<button
													class="step-btn"
													title="Advance status"
													onclick={() => onUpdateProjectStatus(proj.name, getNextStatus(col.id))}
												>
													<ArrowRight size={11} />
												</button>
											{/if}

											<button
												class="action-btn"
												title="Edit Project"
												onclick={() => appState.openEditProjectModal(proj)}
											>
												<Edit3 size={12} />
											</button>
											<button
												class="action-btn"
												title="Locate in Graph"
												onclick={() => onLocateInGraph(`project:${proj.name}`)}
											>
												<ExternalLink size={12} />
											</button>
											<button
												class="action-btn danger"
												title="Delete Project"
												onclick={() => {
													if (confirm(`Delete project "${proj.name}"?`)) {
														appState.removeProject(proj.name);
													}
												}}
											>
												<Trash2 size={12} />
											</button>
										</div>
									</div>

									<!-- Project Title -->
									<h4 class="pcard-title">
										<Folder size={15} class="text-node-project" />
										<span>{proj.name}</span>
									</h4>

									<!-- Originating Idea Spark (if any) -->
									{#if proj.ideas && proj.ideas.length > 0}
										<div class="pcard-spark-box" title="Originating Spark">
											<Lightbulb size={11} class="text-node-idea" />
											<span class="spark-snippet">{proj.ideas[0]}</span>
										</div>
									{/if}

									<!-- Tasks Progress Bar -->
									<div class="pcard-progress-section">
										<div class="pcard-progress-labels">
											<span class="prog-text">{doneTasks}/{projTasks.length} tasks</span>
											<span class="prog-pct">{pct}%</span>
										</div>
										<div class="prog-track">
											<div class="prog-fill" style="width: {pct}%;"></div>
										</div>
									</div>

									<!-- Tasks Preview List -->
									{#if projTasks.length > 0}
										<div class="pcard-tasks-preview">
											{#each projTasks.slice(0, 3) as task (task.id)}
												<div class="preview-task-row">
													<span class="prev-dot dot-{task.status}"></span>
													<span class="prev-title {task.status === 'done' ? 'strike' : ''}">{task.title}</span>
												</div>
											{/each}
											{#if projTasks.length > 3}
												<span class="preview-more-count">+{projTasks.length - 3} more tasks</span>
											{/if}
										</div>
									{/if}

									<!-- Card Footer: Tags -->
									<div class="pcard-footer">
										<div class="pcard-tags">
											{#each proj.tags as tag}
												<span class="badge badge-tag badge-sm">#{tag}</span>
											{/each}
										</div>
									</div>
								</div>
							{/each}
						</div>
					</div>
				{/each}
			</div>
		</div>
	{/if}
</div>

<style>
	.kanban-wrapper {
		width: 100%;
		height: 100%;
		display: flex;
		flex-direction: column;
		background: var(--bg-canvas);
		overflow: hidden;
	}

	/* Top Toolbar */
	.kanban-toolbar {
		padding: 12px 20px;
		background: var(--bg-surface);
		border-bottom: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
		flex-wrap: wrap;
		z-index: 10;
	}

	.toolbar-left, .toolbar-right {
		display: flex;
		align-items: center;
		gap: 10px;
		flex-wrap: wrap;
	}

	.view-mode-toggle {
		display: flex;
		align-items: center;
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 2px;
		gap: 2px;
	}

	.mode-btn {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 5px 10px;
		background: transparent;
		border: none;
		border-radius: var(--radius-sm);
		color: var(--text-muted);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.mode-btn:hover {
		color: var(--text-primary);
	}

	.mode-btn.active {
		background: var(--bg-surface-elevated);
		color: var(--primary);
		box-shadow: var(--shadow-sm);
	}

	/* In-Progress WIP Limit Monitor */
	.wip-limit-indicator {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		padding: 5px 10px;
		border-radius: var(--radius-md);
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		font-family: var(--font-sans);
		font-size: 11px;
		color: var(--text-secondary);
	}

	.wip-text {
		font-weight: 600;
	}

	.wip-count {
		font-family: var(--font-mono);
		font-weight: 700;
		color: var(--primary);
	}

	.wip-limit-indicator.limit-reached {
		border-color: rgba(245, 158, 11, 0.4);
		background: rgba(245, 158, 11, 0.08);
	}

	.wip-limit-indicator.limit-reached .wip-count {
		color: var(--warning);
	}

	.filter-pills-group {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.filter-label {
		font-size: 11px;
		font-weight: 700;
		color: var(--text-muted);
		display: flex;
		align-items: center;
		gap: 4px;
		margin-right: 2px;
	}

	.pill-btn {
		padding: 3px 9px;
		border-radius: var(--radius-full);
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		color: var(--text-secondary);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.pill-btn:hover {
		background: var(--bg-surface-elevated);
		color: var(--text-primary);
	}

	.pill-btn.active {
		background: rgba(56, 189, 248, 0.15);
		border-color: rgba(56, 189, 248, 0.4);
		color: var(--primary);
	}

	.select-wrapper {
		position: relative;
		display: flex;
		align-items: center;
	}

	.select-icon {
		position: absolute;
		left: 8px;
		color: var(--text-muted);
		pointer-events: none;
	}

	.filter-select {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 4px 8px 4px 26px;
		color: var(--text-secondary);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		outline: none;
		cursor: pointer;
	}

	.active-tag-chip {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		padding: 3px 8px;
		border-radius: var(--radius-full);
		background: var(--node-tag-bg);
		border: 1px solid var(--node-tag-border);
		color: var(--node-tag);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
	}

	.btn-reset-filters {
		background: transparent;
		border: none;
		color: var(--danger);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		padding: 2px 6px;
	}

	.expand-collapse-group {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	/* ========================================== */
	/* Swimlanes Layout Styles                    */
	/* ========================================== */
	.swimlanes-scroll-container {
		flex: 1;
		overflow: auto;
		padding: 16px 20px;
	}

	.swimlanes-table {
		min-width: 1050px;
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	.swimlane-header-row {
		display: grid;
		grid-template-columns: 240px repeat(4, 1fr);
		gap: 12px;
		padding-bottom: 8px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.header-col-project {
		display: flex;
		align-items: center;
	}

	.header-main-title {
		display: flex;
		align-items: center;
		gap: 8px;
		font-size: 13px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.header-main-count {
		background: var(--bg-surface-elevated);
		color: var(--text-muted);
		padding: 1px 6px;
		border-radius: var(--radius-full);
		font-size: 10px;
		font-family: var(--font-mono);
	}

	.header-col-status {
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	.status-badge-wrap {
		display: flex;
		align-items: center;
		gap: 6px;
		font-size: 13px;
		font-weight: 700;
	}

	.col-wip-pill {
		font-size: 10px;
		font-family: var(--font-mono);
		background: var(--bg-surface-elevated);
		color: var(--primary);
		padding: 1px 5px;
		border-radius: var(--radius-full);
	}

	.col-wip-pill.full {
		background: rgba(245, 158, 11, 0.2);
		color: var(--warning);
	}

	.col-desc-text {
		font-size: 10.5px;
		color: var(--text-muted);
	}

	.swimlanes-body {
		display: flex;
		flex-direction: column;
		gap: 10px;
	}

	.swimlane-row-wrapper {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		overflow: hidden;
		transition: all var(--transition-fast);
	}

	.swimlane-row-wrapper:hover {
		border-color: var(--border-medium);
	}

	.collapsed-header-line {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 10px 16px;
		cursor: pointer;
		user-select: none;
	}

	.collapsed-title-left {
		display: flex;
		align-items: center;
		gap: 10px;
	}

	.caret-btn {
		background: transparent;
		border: none;
		color: var(--text-muted);
		display: flex;
		align-items: center;
		cursor: pointer;
		padding: 0;
	}

	.collapsed-proj-name {
		font-size: 13.5px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.collapsed-task-count {
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.collapsed-actions-right {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.expanded-swimlane-grid {
		display: grid;
		grid-template-columns: 240px repeat(4, 1fr);
		gap: 12px;
		padding: 14px 16px;
	}

	.swimlane-project-card {
		display: flex;
		flex-direction: column;
		justify-content: space-between;
		gap: 10px;
		padding-right: 12px;
		border-right: 1px solid var(--border-subtle);
	}

	.proj-card-top {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		gap: 6px;
	}

	.proj-title-group {
		display: flex;
		align-items: center;
		gap: 8px;
		cursor: pointer;
		flex: 1;
		min-width: 0;
	}

	.proj-name-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
		line-height: 1.3;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.proj-card-actions {
		display: flex;
		align-items: center;
		gap: 3px;
	}

	.action-btn {
		background: transparent;
		border: none;
		color: var(--text-muted);
		cursor: pointer;
		padding: 3px;
		border-radius: var(--radius-sm);
		display: flex;
		align-items: center;
	}

	.action-btn:hover {
		color: var(--text-primary);
		background: var(--bg-surface-elevated);
	}

	.action-btn.danger:hover {
		color: var(--danger);
		background: var(--danger-bg);
	}

	.proj-meta-chips {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.proj-idea-box {
		display: flex;
		align-items: center;
		gap: 5px;
		font-size: 10.5px;
		color: var(--text-secondary);
		background: rgba(56, 189, 248, 0.05);
		border: 1px solid rgba(56, 189, 248, 0.15);
		border-radius: var(--radius-sm);
		padding: 3px 6px;
	}

	.idea-text-crop {
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.proj-progress-box {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.progress-labels {
		display: flex;
		align-items: center;
		justify-content: space-between;
		font-size: 10.5px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.progress-bar-track {
		width: 100%;
		height: 4px;
		background: var(--bg-canvas);
		border-radius: var(--radius-full);
		overflow: hidden;
	}

	.progress-bar-fill {
		height: 100%;
		background: var(--node-area);
		border-radius: var(--radius-full);
		transition: width 0.3s ease;
	}

	.btn-add-proj-task {
		width: 100%;
		justify-content: center;
		border: 1px dashed var(--border-medium);
	}

	.swimlane-column-cell {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 8px;
		display: flex;
		flex-direction: column;
		justify-content: space-between;
		min-height: 90px;
		gap: 8px;
		transition: background var(--transition-fast);
	}

	.swimlane-column-cell.drag-over {
		background: rgba(56, 189, 248, 0.08);
		border-color: var(--primary);
	}

	.cell-tasks-wrapper {
		display: flex;
		flex-direction: column;
		gap: 6px;
		flex: 1;
	}

	.task-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 8px 10px;
		display: flex;
		flex-direction: column;
		gap: 6px;
		cursor: grab;
		box-shadow: var(--shadow-sm);
		transition: all var(--transition-fast);
	}

	.task-card:hover {
		border-color: var(--border-medium);
		box-shadow: var(--shadow-md);
	}

	.task-card.being-dragged {
		opacity: 0.4;
	}

	.task-card.card-done {
		opacity: 0.7;
	}

	.task-card-main {
		display: flex;
		align-items: flex-start;
		gap: 8px;
	}

	.task-checkbox {
		background: transparent;
		border: none;
		padding: 0;
		cursor: pointer;
		display: flex;
		align-items: center;
		margin-top: 2px;
		flex-shrink: 0;
	}

	:global(.icon-done) { color: var(--success); }
	:global(.icon-todo) { color: var(--text-muted); }

	.task-title-btn {
		flex: 1;
		font-size: 12px;
		font-weight: 600;
		color: var(--text-primary);
		line-height: 1.4;
		background: transparent;
		border: none;
		padding: 0;
		text-align: left;
		cursor: pointer;
		word-break: break-word;
	}

	.task-card-desc {
		font-size: 11px;
		color: var(--text-secondary);
		line-height: 1.4;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
		margin-left: 22px;
	}

	.card-done .task-title-btn {
		text-decoration: line-through;
		color: var(--text-muted);
	}

	.task-card-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 6px;
		margin-top: 2px;
	}

	.task-tags-row {
		display: flex;
		flex-wrap: wrap;
		gap: 3px;
	}

	.task-actions-group {
		display: flex;
		align-items: center;
		gap: 2px;
		opacity: 0.6;
		transition: opacity var(--transition-fast);
	}

	.task-card:hover .task-actions-group {
		opacity: 1;
	}

	.step-btn {
		background: transparent;
		border: none;
		color: var(--text-muted);
		cursor: pointer;
		padding: 2px 4px;
		border-radius: var(--radius-sm);
		display: flex;
		align-items: center;
	}

	.step-btn:hover {
		color: var(--text-primary);
		background: var(--bg-surface-elevated);
	}

	.step-btn.btn-del-task:hover {
		color: var(--danger);
	}

	.cell-quick-add {
		display: flex;
		align-items: center;
		gap: 4px;
		padding-top: 4px;
		border-top: 1px dashed rgba(255, 255, 255, 0.05);
	}

	.quick-task-input {
		flex: 1;
		background: transparent;
		border: none;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 11px;
		outline: none;
	}
	.quick-task-input::placeholder {
		color: var(--text-muted);
	}

	.empty-kanban-notice {
		padding: 48px 24px;
		text-align: center;
		display: flex;
		flex-direction: column;
		align-items: center;
	}

	/* ========================================== */
	/* VIEW 2: Project-Level Status Board Styles  */
	/* ========================================== */
	.project-board-container {
		flex: 1;
		overflow: auto;
		padding: 16px 20px;
	}

	.project-board-grid {
		min-width: 900px;
		display: grid;
		grid-template-columns: repeat(4, 1fr);
		gap: 16px;
		height: 100%;
	}

	.project-status-column {
		background: #090e1a;
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		display: flex;
		flex-direction: column;
		height: 100%;
		overflow: hidden;
		transition: all var(--transition-fast);
	}

	.project-status-column.drag-over {
		border-color: var(--primary);
		background: rgba(56, 189, 248, 0.06);
	}

	.proj-col-header {
		padding: 14px 16px;
		background: var(--bg-surface);
		border-bottom: 1px solid var(--border-subtle);
		border-top: 3px solid transparent;
		display: flex;
		flex-direction: column;
		gap: 3px;
	}

	.proj-col-title-row {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.proj-col-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
		flex: 1;
	}

	.proj-col-counter {
		background: var(--bg-surface-elevated);
		color: var(--text-muted);
		padding: 1px 7px;
		border-radius: var(--radius-full);
		font-size: 11px;
		font-weight: 700;
		font-family: var(--font-mono);
	}

	.proj-col-counter.wip-full {
		background: rgba(245, 158, 11, 0.2);
		color: var(--warning);
	}

	.proj-col-subtitle {
		font-size: 11px;
		color: var(--text-muted);
	}

	.proj-cards-list {
		flex: 1;
		overflow-y: auto;
		padding: 12px;
		display: flex;
		flex-direction: column;
		gap: 12px;
	}

	.project-kanban-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 14px;
		display: flex;
		flex-direction: column;
		gap: 10px;
		cursor: grab;
		box-shadow: var(--shadow-sm);
		transition: all var(--transition-fast);
	}

	.project-kanban-card:hover {
		border-color: var(--border-medium);
		box-shadow: var(--shadow-md);
		transform: translateY(-1px);
	}

	.project-kanban-card.being-dragged {
		opacity: 0.3;
	}

	.project-kanban-card.is-active-project {
		border-left: 3px solid var(--primary);
	}

	.pcard-top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
	}

	.pcard-badges {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.pcard-actions {
		display: flex;
		align-items: center;
		gap: 3px;
	}

	.pcard-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
		display: flex;
		align-items: center;
		gap: 7px;
		line-height: 1.35;
	}

	.pcard-spark-box {
		display: flex;
		align-items: center;
		gap: 6px;
		background: rgba(56, 189, 248, 0.05);
		border: 1px solid rgba(56, 189, 248, 0.15);
		border-radius: var(--radius-sm);
		padding: 4px 8px;
		font-size: 11px;
		color: var(--text-secondary);
	}

	.spark-snippet {
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.pcard-progress-section {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.pcard-progress-labels {
		display: flex;
		align-items: center;
		justify-content: space-between;
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.prog-track {
		width: 100%;
		height: 4px;
		background: var(--bg-canvas);
		border-radius: var(--radius-full);
		overflow: hidden;
	}

	.prog-fill {
		height: 100%;
		background: var(--node-area);
		border-radius: var(--radius-full);
		transition: width 0.3s ease;
	}

	.pcard-tasks-preview {
		display: flex;
		flex-direction: column;
		gap: 4px;
		background: var(--bg-canvas);
		padding: 6px 8px;
		border-radius: var(--radius-sm);
		border: 1px solid rgba(255, 255, 255, 0.03);
	}

	.preview-task-row {
		display: flex;
		align-items: center;
		gap: 6px;
		font-size: 11px;
		color: var(--text-secondary);
	}

	.prev-dot {
		width: 5px;
		height: 5px;
		border-radius: var(--radius-full);
		flex-shrink: 0;
	}
	.prev-dot.dot-backlog { background: var(--status-backlog); }
	.prev-dot.dot-todo { background: var(--status-todo); }
	.prev-dot.dot-in_progress { background: var(--status-in_progress); }
	.prev-dot.dot-done { background: var(--status-done); }

	.prev-title {
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.prev-title.strike {
		text-decoration: line-through;
		color: var(--text-muted);
	}

	.preview-more-count {
		font-size: 10px;
		color: var(--text-muted);
		padding-top: 2px;
	}

	.pcard-footer {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 8px;
		padding-top: 6px;
		border-top: 1px solid var(--border-subtle);
	}

	.pcard-tags {
		display: flex;
		flex-wrap: wrap;
		gap: 3px;
	}

	.btn-add-task-pcard {
		display: inline-flex;
		align-items: center;
		gap: 3px;
		color: var(--text-muted);
	}
	.btn-add-task-pcard:hover {
		color: var(--text-primary);
	}

	.btn-column-add-proj {
		width: 100%;
		padding: 10px;
		border: 1px dashed var(--border-medium);
		background: transparent;
		color: var(--text-muted);
		border-radius: var(--radius-md);
		font-family: var(--font-sans);
		font-size: 12px;
		font-weight: 600;
		cursor: pointer;
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 6px;
		transition: all var(--transition-fast);
	}

	.btn-column-add-proj:hover {
		border-color: var(--primary);
		color: var(--primary);
		background: rgba(56, 189, 248, 0.05);
	}

	.empty-column-placeholder {
		padding: 32px 16px;
		text-align: center;
		color: var(--text-muted);
		font-size: 12px;
		font-style: italic;
	}

	.text-node-project { color: var(--node-project); }
	.text-node-idea { color: var(--node-idea); }
</style>
