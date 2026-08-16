import type {
	GraphData,
	Idea,
	HierarchyData,
	Metadata,
	HealthStatus,
	IdeaInput
} from './types';

const API_BASE = '/api';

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
	search?: string;
}): Promise<Idea[]> {
	const params = new URLSearchParams();
	if (filters?.tag) params.set('tag', filters.tag);
	if (filters?.area) params.set('area', filters.area);
	if (filters?.project) params.set('project', filters.project);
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
