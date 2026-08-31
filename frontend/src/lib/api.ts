import type {
	GraphData,
	Idea,
	HierarchyData,
	Metadata,
	HealthStatus,
	IdeaInput,
	IdeaEntry,
	IdeaStatus,
	ProjectTask,
	TaskStatus,
	TaskItem,
	ProjectItem,
	WorkflowStatus
} from './types';

const API_BASE = '/api/v1';

export async function fetchHealth(): Promise<HealthStatus> {
	const res = await fetch(`${API_BASE}/health`);
	if (!res.ok) throw new Error('Failed to fetch Neo4j health status');
	return res.json();
}

export async function fetchGraph(): Promise<GraphData> {
	const res = await fetch(`${API_BASE}/graph`);
	if (!res.ok) throw new Error('Failed to fetch graph data');
	return res.json();
}

export async function fetchIdeas(filters?: {
	tag?: string;
	area?: string;
	project?: string;
	status?: string;
	search?: string;
}): Promise<Idea[]> {
	const params = new URLSearchParams();
	if (filters?.tag) params.set('tag', filters.tag);
	if (filters?.area) params.set('area', filters.area);
	if (filters?.project) params.set('project', filters.project);
	if (filters?.status) params.set('status', filters.status);
	if (filters?.search) params.set('search', filters.search);

	const url = `${API_BASE}/ideas${params.toString() ? '?' + params.toString() : ''}`;
	const res = await fetch(url);
	if (!res.ok) throw new Error('Failed to fetch ideas');
	return res.json();
}

export async function createIdea(payload: IdeaInput): Promise<Idea> {
	const res = await fetch(`${API_BASE}/ideas`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to create idea');
	}
	return res.json();
}

export async function updateIdea(id: string, payload: Omit<IdeaInput, 'id'>): Promise<Idea> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(id)}`, {
		method: 'PUT',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to update idea');
	}
	return res.json();
}

export async function updateIdeaStatus(id: string, status: IdeaStatus): Promise<Idea> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(id)}/status`, {
		method: 'PATCH',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ status })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to update status');
	}
	return res.json();
}

export async function attachProjectToIdea(ideaId: string, projectName: string): Promise<Idea> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(ideaId)}/projects`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ project_name: projectName })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to attach project');
	}
	return res.json();
}

export async function detachProjectFromIdea(ideaId: string, projectName: string): Promise<Idea> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(ideaId)}/projects/${encodeURIComponent(projectName)}`, {
		method: 'DELETE'
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to detach project');
	}
	return res.json();
}

export async function addIdeaEntry(id: string, content: string, createdAt?: string): Promise<IdeaEntry> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(id)}/entries`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ content, created_at: createdAt })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to add entry to idea');
	}
	return res.json();
}

export async function updateIdeaEntry(ideaId: string, entryId: string, content: string): Promise<IdeaEntry> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(ideaId)}/entries/${encodeURIComponent(entryId)}`, {
		method: 'PUT',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ content })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to update entry');
	}
	return res.json();
}

export async function consolidateIdeaEntries(
	ideaId: string,
	entryIds: string[],
	content: string,
	createdAt?: string
): Promise<IdeaEntry> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(ideaId)}/entries/consolidate`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ entry_ids: entryIds, content, created_at: createdAt })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to consolidate entries');
	}
	return res.json();
}

export async function deleteIdeaEntry(ideaId: string, entryId: string): Promise<{ status: string; idea_id: string; entry_id: string }> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(ideaId)}/entries/${encodeURIComponent(entryId)}`, {
		method: 'DELETE'
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to delete entry');
	}
	return res.json();
}

export async function deleteIdea(id: string): Promise<{ status: string; id: string }> {
	const res = await fetch(`${API_BASE}/ideas/${encodeURIComponent(id)}`, {
		method: 'DELETE'
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to delete idea');
	}
	return res.json();
}

export async function fetchTasks(filters?: {
	project?: string;
	area?: string;
	tag?: string;
	status?: string;
	search?: string;
}): Promise<TaskItem[]> {
	const params = new URLSearchParams();
	if (filters?.project) params.set('project', filters.project);
	if (filters?.area) params.set('area', filters.area);
	if (filters?.tag) params.set('tag', filters.tag);
	if (filters?.status) params.set('status', filters.status);
	if (filters?.search) params.set('search', filters.search);

	const url = `${API_BASE}/tasks${params.toString() ? '?' + params.toString() : ''}`;
	const res = await fetch(url);
	if (!res.ok) throw new Error('Failed to fetch tasks');
	return res.json();
}

export async function createTask(payload: {
	title: string;
	description?: string;
	project: string;
	area?: string;
	status?: WorkflowStatus;
}): Promise<TaskItem> {
	const res = await fetch(`${API_BASE}/tasks`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to create task');
	}
	return res.json();
}

export async function updateTask(id: string, payload: {
	title: string;
	description?: string;
	project?: string;
	status?: WorkflowStatus;
}): Promise<TaskItem> {
	const res = await fetch(`${API_BASE}/tasks/${encodeURIComponent(id)}`, {
		method: 'PUT',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to update task');
	}
	return res.json();
}

export async function fetchProjects(): Promise<ProjectItem[]> {
	const res = await fetch(`${API_BASE}/projects`);
	if (!res.ok) throw new Error('Failed to fetch projects');
	return res.json();
}

export async function createProject(payload: {
	name: string;
	area?: string;
	status?: WorkflowStatus;
	tags?: string[];
	idea_id?: string;
}): Promise<ProjectItem> {
	const res = await fetch(`${API_BASE}/projects`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify(payload)
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to create project');
	}
	return res.json();
}

export async function deleteProject(projectName: string): Promise<{ status: string; name: string }> {
	const res = await fetch(`${API_BASE}/projects/${encodeURIComponent(projectName)}`, {
		method: 'DELETE'
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to delete project');
	}
	return res.json();
}

export async function updateProjectStatus(projectName: string, status: WorkflowStatus): Promise<{ name: string; status: string }> {
	const res = await fetch(`${API_BASE}/projects/${encodeURIComponent(projectName)}/status`, {
		method: 'PATCH',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ status })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to update project status');
	}
	return res.json();
}

export async function fetchProjectTasks(projectName: string): Promise<TaskItem[]> {
	const res = await fetch(`${API_BASE}/projects/${encodeURIComponent(projectName)}/tasks`);
	if (!res.ok) throw new Error('Failed to fetch project tasks');
	return res.json();
}

export async function createProjectTask(
	projectName: string,
	title: string,
	status: WorkflowStatus = 'todo',
	description?: string
): Promise<TaskItem> {
	const res = await fetch(`${API_BASE}/projects/${encodeURIComponent(projectName)}/tasks`, {
		method: 'POST',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ title, status, description })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to create task');
	}
	return res.json();
}

export async function updateTaskStatus(taskId: string, status: WorkflowStatus): Promise<TaskItem> {
	const res = await fetch(`${API_BASE}/tasks/${encodeURIComponent(taskId)}/status`, {
		method: 'PATCH',
		headers: { 'Content-Type': 'application/json' },
		body: JSON.stringify({ status })
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to update task status');
	}
	return res.json();
}

export async function deleteTask(taskId: string): Promise<{ status: string; id: string }> {
	const res = await fetch(`${API_BASE}/tasks/${encodeURIComponent(taskId)}`, {
		method: 'DELETE'
	});
	if (!res.ok) {
		const err = await res.json().catch(() => ({}));
		throw new Error(err.detail || 'Failed to delete task');
	}
	return res.json();
}

export async function fetchHierarchy(): Promise<HierarchyData> {
	const res = await fetch(`${API_BASE}/hierarchy`);
	if (!res.ok) throw new Error('Failed to fetch hierarchy');
	return res.json();
}

export async function fetchMetadata(): Promise<Metadata> {
	const res = await fetch(`${API_BASE}/meta`);
	if (!res.ok) throw new Error('Failed to fetch metadata');
	return res.json();
}

export async function seedDemoData(): Promise<{ status: string; message: string }> {
	const res = await fetch(`${API_BASE}/seed`, { method: 'POST' });
	if (!res.ok) throw new Error('Failed to seed demo data');
	return res.json();
}

export async function clearDatabase(): Promise<{ status: string; message: string }> {
	const res = await fetch(`${API_BASE}/clear`, { method: 'POST' });
	if (!res.ok) throw new Error('Failed to clear database');
	return res.json();
}
