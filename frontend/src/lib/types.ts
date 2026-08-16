export type NodeLabel = 'Area' | 'Project' | 'Idea' | 'Tag' | string;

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

export interface Idea {
	id: string;
	content: string;
	created_at: string;
	area?: string | null;
	project?: string | null;
	tags: string[];
}

export interface HierarchyIdea {
	id: string;
	content: string;
	created_at: string;
	tags: string[];
}

export interface HierarchyProject {
	name: string;
	ideas: HierarchyIdea[];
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
	project: string;
	content: string;
	tags: string[];
	created_at?: string;
}
