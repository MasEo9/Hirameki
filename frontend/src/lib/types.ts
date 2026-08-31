export type NodeLabel = 'Area' | 'Project' | 'Idea' | 'Task' | 'Tag' | 'Entry' | string;

export interface GraphNode {
	id: string;
	label: NodeLabel;
	name: string;
	subtext: string;
	properties: Record<string, any>;
	x?: number;
	y?: number;
	vx?: number;
	vy?: number;
	fx?: number | null;
	fy?: number | null;
	index?: number;
}

export interface GraphLink {
	id: string;
	source: string | GraphNode;
	target: string | GraphNode;
	type: string;
	label: string;
	index?: number;
}

export interface GraphData {
	nodes: GraphNode[];
	links: GraphLink[];
}

export type IdeaStatus = 'backlog' | 'todo' | 'in_progress' | 'done';
export type WorkflowStatus = 'backlog' | 'todo' | 'in_progress' | 'done';
export type TaskStatus = 'backlog' | 'todo' | 'in_progress' | 'done';

export interface TaskItem {
	id: string;
	title: string;
	description?: string | null;
	status: WorkflowStatus;
	created_at: string;
	project?: string | null;
	area?: string | null;
	idea?: string | null;
	idea_id?: string | null;
	tags: string[];
}

export interface ProjectItem {
	name: string;
	status: WorkflowStatus;
	area?: string | null;
	ideas_count: number;
	tasks_count: number;
	tasks_completed_count: number;
	tags: string[];
	ideas: string[];
}

export interface ProjectTask {
	id: string;
	title: string;
	description?: string | null;
	status: WorkflowStatus;
	created_at: string;
	project?: string | null;
}

export interface IdeaEntry {
	id: string;
	content: string;
	created_at: string;
}

export interface Idea {
	id: string;
	content: string;
	created_at: string;
	status: IdeaStatus;
	area?: string | null;
	project?: string | null;
	projects?: string[];
	tags: string[];
	entries: IdeaEntry[];
}

export interface HierarchyIdea {
	id: string;
	content: string;
	created_at: string;
	status: IdeaStatus;
	tags: string[];
	entries: IdeaEntry[];
}

export interface HierarchyProject {
	name: string;
	ideas: HierarchyIdea[];
	tasks?: ProjectTask[];
}

export interface HierarchyArea {
	name: string;
	projects: HierarchyProject[];
}

export interface HierarchyData {
	areas: HierarchyArea[];
}

export interface MetadataProject {
	name: string;
	area: string | null;
}

export interface MetadataTag {
	name: string;
	count: number;
}

export interface Metadata {
	areas: string[];
	projects: MetadataProject[];
	tags: MetadataTag[];
}

export interface HealthStatus {
	status: string;
	uri: string;
	node_count: number;
	rel_count: number;
}

export interface IdeaInput {
	id?: string;
	area: string;
	content: string;
	project?: string | null;
	projects?: string[];
	tags?: string[];
	status?: IdeaStatus;
	created_at?: string;
	entries?: { content: string; created_at?: string }[];
}

export interface ProjectInput {
	name: string;
	area?: string;
	status?: WorkflowStatus;
	tags?: string[];
	idea_id?: string;
}

