import type {
	GraphData,
	GraphNode,
	Idea,
	HierarchyData,
	Metadata,
	HealthStatus,
	TaskItem,
	ProjectItem,
	IdeaInput,
	IdeaStatus,
	WorkflowStatus
} from '$lib/types';
import {
	fetchHealth,
	fetchGraph,
	fetchIdeas,
	fetchHierarchy,
	fetchMetadata,
	fetchTasks,
	fetchProjects,
	createProject,
	deleteProject,
	createIdea,
	updateIdea,
	updateIdeaStatus,
	attachProjectToIdea,
	detachProjectFromIdea,
	addIdeaEntry,
	updateIdeaEntry,
	consolidateIdeaEntries,
	deleteIdeaEntry,
	deleteIdea,
	createTask,
	updateTask,
	updateTaskStatus,
	updateProjectStatus,
	deleteTask,
	seedDemoData,
	clearDatabase
} from '$lib/api';
import { toastStore } from './toasts.svelte';

export type AppView = 'ideas' | 'kanban' | 'graph' | 'system';

function loadFromStorage<T>(key: string, fallback: T): T {
	if (typeof window === 'undefined') return fallback;
	try {
		const item = localStorage.getItem(`km_${key}`);
		return item ? JSON.parse(item) : fallback;
	} catch {
		return fallback;
	}
}

function saveToStorage<T>(key: string, value: T): void {
	if (typeof window === 'undefined') return;
	try {
		localStorage.setItem(`km_${key}`, JSON.stringify(value));
	} catch {}
}

class AppState {
	// Navigation & UI state (Ideas Matrix is primary first tab)
	activeView = $state<AppView>(loadFromStorage('active_view', 'ideas'));
	searchQuery = $state('');
	sidebarCollapsed = $state<boolean>(loadFromStorage('sidebar_collapsed', false));
	isCommandPaletteOpen = $state(false);

	// Persistent View State: Kanban Board
	kanbanCollapsedSwimlanes = $state<Record<string, boolean>>(
		loadFromStorage('kanban_collapsed_swimlanes', {})
	);
	kanbanLayoutMode = $state<'swimlanes' | 'projects'>(
		loadFromStorage('kanban_layout_mode', 'swimlanes')
	);
	maxInProgressProjects = 5;
	kanbanSelectedArea = $state<string>('');
	kanbanSelectedProject = $state<string>('');
	kanbanSelectedTag = $state<string>('');

	// Persistent View State: Ideas Matrix & Journal
	ideasTimelineGranularity = $state<'raw' | 'hour' | 'day' | 'week' | 'all'>(
		loadFromStorage('ideas_timeline_granularity', 'raw')
	);
	ideasExpandedTimelines = $state<Record<string, boolean>>(
		loadFromStorage('ideas_expanded_timelines', {})
	);
	ideasSelectedArea = $state<string>('');
	ideasSelectedTag = $state<string>('');
	ideasSelectedStatus = $state<string>('');
	ideasLayoutMode = $state<'both' | 'grid' | 'kanban'>(
		loadFromStorage('ideas_layout_mode', 'both')
	);

	// Persistent View State: Hierarchy Tree
	hierarchyExpandedAreas = $state<Record<string, boolean>>(
		loadFromStorage('hierarchy_expanded_areas', {})
	);
	hierarchyExpandedProjects = $state<Record<string, boolean>>(
		loadFromStorage('hierarchy_expanded_projects', {})
	);

	// Persistent View State: Graph Canvas
	graphVisibleTypes = $state<Record<string, boolean>>(
		loadFromStorage('graph_visible_types', {
			Area: true,
			Idea: true,
			Project: true,
			Task: true,
			Tag: true,
			Entry: true
		})
	);
	graphIsPaused = $state(false);

	// Data states
	loading = $state(false);
	error = $state<string | null>(null);
	health = $state<HealthStatus | null>(null);
	graphData = $state<GraphData>({ nodes: [], links: [] });
	ideas = $state<Idea[]>([]);
	tasks = $state<TaskItem[]>([]);
	projects = $state<ProjectItem[]>([]);
	hierarchy = $state<HierarchyData>({ areas: [] });
	metadata = $state<Metadata>({ areas: [], projects: [], tags: [] });

	// Modals & Selected items
	selectedNode = $state<GraphNode | null>(null);
	isIdeaModalOpen = $state(false);
	editingIdea = $state<Idea | null>(null);
	presetIdeaStatus = $state<IdeaStatus | undefined>(undefined);

	isTaskModalOpen = $state(false);
	editingTask = $state<TaskItem | null>(null);
	presetTaskProject = $state<string | undefined>(undefined);

	isProjectModalOpen = $state(false);
	editingProject = $state<ProjectItem | null>(null);
	presetProjectArea = $state<string | undefined>(undefined);
	presetProjectIdeaId = $state<string | undefined>(undefined);

	// Computed Metrics
	totalNodes = $derived(this.graphData.nodes.length || (this.health?.node_count ?? 0));
	totalLinks = $derived(this.graphData.links.length || (this.health?.rel_count ?? 0));
	completedTasksCount = $derived(this.tasks.filter((t) => t.status === 'done').length);
	inProgressTasksCount = $derived(this.tasks.filter((t) => t.status === 'in_progress').length);
	inProgressProjectsCount = $derived(
		this.projects.filter((p) => (p.status || 'backlog') === 'in_progress').length
	);

	// Persistence helpers
	setKanbanCollapsedSwimlanes(val: Record<string, boolean>) {
		this.kanbanCollapsedSwimlanes = val;
		saveToStorage('kanban_collapsed_swimlanes', val);
	}

	toggleKanbanSwimlane(projectName: string) {
		const next = {
			...this.kanbanCollapsedSwimlanes,
			[projectName]: !this.kanbanCollapsedSwimlanes[projectName]
		};
		this.setKanbanCollapsedSwimlanes(next);
	}

	setKanbanLayoutMode(mode: 'swimlanes' | 'projects') {
		this.kanbanLayoutMode = mode;
		saveToStorage('kanban_layout_mode', mode);
	}

	setIdeasTimelineGranularity(val: 'raw' | 'hour' | 'day' | 'week' | 'all') {
		this.ideasTimelineGranularity = val;
		saveToStorage('ideas_timeline_granularity', val);
	}

	setIdeasExpandedTimelines(val: Record<string, boolean>) {
		this.ideasExpandedTimelines = val;
		saveToStorage('ideas_expanded_timelines', val);
	}

	toggleIdeaTimeline(ideaId: string) {
		const next = {
			...this.ideasExpandedTimelines,
			[ideaId]: !this.ideasExpandedTimelines[ideaId]
		};
		this.setIdeasExpandedTimelines(next);
	}

	setHierarchyExpandedAreas(val: Record<string, boolean>) {
		this.hierarchyExpandedAreas = val;
		saveToStorage('hierarchy_expanded_areas', val);
	}

	setHierarchyExpandedProjects(val: Record<string, boolean>) {
		this.hierarchyExpandedProjects = val;
		saveToStorage('hierarchy_expanded_projects', val);
	}

	setActiveView(view: AppView) {
		this.activeView = view;
		saveToStorage('active_view', view);
	}

	setSidebarCollapsed(collapsed: boolean) {
		this.sidebarCollapsed = collapsed;
		saveToStorage('sidebar_collapsed', collapsed);
	}

	async loadAllData() {
		this.loading = true;
		this.error = null;
		try {
			const [healthRes, graphRes, ideasRes, tasksRes, projsRes, hierRes, metaRes] =
				await Promise.all([
					fetchHealth().catch(() => null),
					fetchGraph().catch(() => ({ nodes: [], links: [] })),
					fetchIdeas().catch(() => []),
					fetchTasks().catch(() => []),
					fetchProjects().catch(() => []),
					fetchHierarchy().catch(() => ({ areas: [] })),
					fetchMetadata().catch(() => ({ areas: [], projects: [], tags: [] }))
				]);

			this.health = healthRes;
			this.graphData = graphRes;
			this.ideas = ideasRes;
			this.tasks = tasksRes;
			this.projects = projsRes;
			this.hierarchy = hierRes;
			this.metadata = metaRes;
		} catch (err: any) {
			this.error = err.message || 'Failed to connect to Neo4j backend';
			toastStore.error('Connection Error', this.error ?? undefined);
		} finally {
			this.loading = false;
		}
	}

	async saveIdea(payload: IdeaInput) {
		try {
			if (payload.id) {
				await updateIdea(payload.id, {
					content: payload.content,
					area: payload.area,
					project: payload.project,
					tags: payload.tags,
					status: payload.status
				});
				toastStore.success('Idea updated', `Updated "${payload.content.slice(0, 30)}..."`);
			} else {
				await createIdea(payload);
				toastStore.success('Idea created', `Added "${payload.content.slice(0, 30)}..." to graph`);
			}
			this.isIdeaModalOpen = false;
			this.editingIdea = null;
			this.presetIdeaStatus = undefined;
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Save failed', err.message);
		}
	}

	async attachProject(ideaId: string, projectName: string) {
		try {
			await attachProjectToIdea(ideaId, projectName);
			toastStore.success('Project attached', `Linked project "${projectName}" to idea`);
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to attach project', err.message);
		}
	}

	async detachProject(ideaId: string, projectName: string) {
		try {
			await detachProjectFromIdea(ideaId, projectName);
			toastStore.info('Project detached', `Removed project link "${projectName}"`);
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to detach project', err.message);
		}
	}

	async changeIdeaStatus(ideaId: string, status: IdeaStatus) {
		try {
			await updateIdeaStatus(ideaId, status);
			toastStore.success('Status updated', `Idea moved to ${status.replace('_', ' ')}`);
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to update status', err.message);
		}
	}

	async appendIdeaEntry(ideaId: string, content: string) {
		try {
			await addIdeaEntry(ideaId, content);
			toastStore.success('Log entry added');
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to add entry', err.message);
		}
	}

	async editIdeaEntry(ideaId: string, entryId: string, content: string) {
		try {
			await updateIdeaEntry(ideaId, entryId, content);
			toastStore.success('Log entry updated');
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to update entry', err.message);
		}
	}

	async mergeIdeaEntries(ideaId: string, entryIds: string[], content: string) {
		try {
			await consolidateIdeaEntries(ideaId, entryIds, content);
			toastStore.success('Entries consolidated into single log');
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to consolidate entries', err.message);
		}
	}

	async removeIdeaEntry(ideaId: string, entryId: string) {
		try {
			await deleteIdeaEntry(ideaId, entryId);
			toastStore.info('Log entry deleted');
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to delete entry', err.message);
		}
	}

	async removeIdea(id: string) {
		try {
			await deleteIdea(id);
			toastStore.info('Idea removed from graph');
			if (this.selectedNode && this.selectedNode.id === `idea:${id}`) {
				this.selectedNode = null;
			}
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to delete idea', err.message);
		}
	}

	async saveTask(payload: { id?: string; title: string; description?: string; project: string; area?: string; status?: WorkflowStatus }) {
		try {
			if (payload.id) {
				await updateTask(payload.id, {
					title: payload.title,
					description: payload.description,
					project: payload.project,
					status: payload.status
				});
				toastStore.success('Task updated', payload.title);
			} else {
				await createTask(payload as { title: string; description?: string; project: string; area?: string; status?: WorkflowStatus });
				toastStore.success('Task created', payload.title);
			}
			this.isTaskModalOpen = false;
			this.editingTask = null;
			this.presetTaskProject = undefined;
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to save task', err.message);
		}
	}

	async changeTaskStatus(taskId: string, status: WorkflowStatus) {
		try {
			await updateTaskStatus(taskId, status);
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to update task status', err.message);
		}
	}

	async saveProject(payload: { name: string; area?: string; status?: WorkflowStatus; tags?: string[]; idea_id?: string }) {
		if (payload.status === 'in_progress') {
			const activeCount = this.projects.filter(
				(p) => p.name.toLowerCase() !== payload.name.trim().toLowerCase() && (p.status || 'backlog') === 'in_progress'
			).length;

			if (activeCount >= this.maxInProgressProjects) {
				toastStore.warning(
					'In-Progress Limit Reached',
					`You can have at most ${this.maxInProgressProjects} projects In Progress at once to maintain focus. Set status to Backlog or To Do.`
				);
				return;
			}
		}

		try {
			await createProject(payload);
			toastStore.success('Project created', `Created project "${payload.name}"`);
			this.isProjectModalOpen = false;
			this.editingProject = null;
			this.presetProjectArea = undefined;
			this.presetProjectIdeaId = undefined;
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to create project', err.message);
		}
	}

	async removeProject(projectName: string) {
		try {
			await deleteProject(projectName);
			toastStore.info('Project deleted', `Deleted project "${projectName}"`);
			if (this.selectedNode && this.selectedNode.id === `project:${projectName}`) {
				this.selectedNode = null;
			}
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to delete project', err.message);
		}
	}

	async changeProjectStatus(projectName: string, status: WorkflowStatus) {
		const clean = projectName.trim().toLowerCase();
		if (status === 'in_progress') {
			const activeCount = this.projects.filter(
				(p) => p.name.toLowerCase() !== clean && (p.status || 'backlog') === 'in_progress'
			).length;

			if (activeCount >= this.maxInProgressProjects) {
				toastStore.warning(
					'In-Progress Limit Reached',
					`You can have at most ${this.maxInProgressProjects} projects In Progress at once. Complete or move an active project first.`
				);
				return;
			}
		}

		try {
			await updateProjectStatus(projectName, status);
			toastStore.success('Project status updated', `${projectName} -> ${status.replace('_', ' ')}`);
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to update project status', err.message);
		}
	}

	async removeTask(taskId: string) {
		try {
			await deleteTask(taskId);
			toastStore.info('Task deleted');
			if (this.selectedNode && this.selectedNode.id === `task:${taskId}`) {
				this.selectedNode = null;
			}
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Failed to delete task', err.message);
		}
	}

	async seedData() {
		try {
			const res = await seedDemoData();
			toastStore.success('Database seeded', res.message);
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Seeding failed', err.message);
		}
	}

	async clearData() {
		try {
			const res = await clearDatabase();
			toastStore.warning('Database cleared', res.message);
			this.selectedNode = null;
			await this.loadAllData();
		} catch (err: any) {
			toastStore.error('Clear failed', err.message);
		}
	}

	locateNodeInGraph(nodeId: string) {
		const node = this.graphData.nodes.find((n) => n.id === nodeId);
		if (node) {
			this.selectedNode = node;
			this.setActiveView('graph');
		}
	}

	openNewIdeaModal(presetStatus?: IdeaStatus) {
		this.editingIdea = null;
		this.presetIdeaStatus = presetStatus;
		this.isIdeaModalOpen = true;
	}

	openEditIdeaModal(idea: Idea) {
		this.editingIdea = idea;
		this.presetIdeaStatus = idea.status;
		this.isIdeaModalOpen = true;
	}

	openNewTaskModal(presetProject?: string) {
		this.editingTask = null;
		this.presetTaskProject = presetProject;
		this.isTaskModalOpen = true;
	}

	openEditTaskModal(task: TaskItem) {
		this.editingTask = task;
		this.presetTaskProject = task.project || undefined;
		this.isTaskModalOpen = true;
	}

	openNewProjectModal(presetArea?: string, presetIdeaId?: string) {
		this.editingProject = null;
		this.presetProjectArea = presetArea;
		this.presetProjectIdeaId = presetIdeaId;
		this.isProjectModalOpen = true;
	}

	openEditProjectModal(project: ProjectItem) {
		this.editingProject = project;
		this.presetProjectArea = project.area || undefined;
		this.presetProjectIdeaId = undefined;
		this.isProjectModalOpen = true;
	}
}

export const appState = new AppState();
