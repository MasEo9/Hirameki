<script lang="ts">
	import type { GraphNode, GraphData, Idea } from '$lib/types';
	import { 
		X, 
		Layers, 
		Folder, 
		Lightbulb, 
		Hash, 
		ArrowRight, 
		ArrowLeft, 
		Edit3, 
		Trash2, 
		Plus 
	} from 'lucide-svelte';

interface Props {
		node?: GraphNode | null;
		graphData?: GraphData;
		onClose?: () => void;
		onSelectNode?: (node: GraphNode) => void;
		onEditIdea?: (idea: Idea) => void;
		onDeleteIdea?: (id: string) => void;
		onAddIdeaInProject?: (area: string, project: string) => void;
	}

	let {
		node = null,
		graphData = { nodes: [], links: [] },
		onClose = () => {},
		onSelectNode = () => {},
		onEditIdea = () => {},
		onDeleteIdea = () => {},
		onAddIdeaInProject = () => {}
	}: Props = $props();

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
				<!-- Node Title -->
				<div class="node-hero">
					<h3 class="node-hero-title">{node.name}</h3>
					<span class="node-id-text">{node.id}</span>
				</div>

				<!-- Action Buttons for Idea / Project -->
				<div class="quick-actions-bar">
					{#if node.label === 'Idea'}
						<button
							class="btn btn-secondary btn-sm"
							onclick={() => {
								const ideaId = node.properties.id || node.id.replace('idea:', '');
								// Find parent project and area from outgoing links
								let projName = '';
								let areaName = '';
								const projLink = connections.outgoing.find((c) => c.link.type === 'BELONGS_TO');
								if (projLink && projLink.targetNode) {
									projName = projLink.targetNode.properties.name || projLink.targetNode.name;
								}
								const tagLinks = connections.outgoing.filter((c) => c.link.type === 'HAS_TAG');
								const tagNames = tagLinks.map((t) => (t.targetNode?.properties.name || t.targetNode?.name || '').replace('#', ''));

								onEditIdea({
									id: ideaId,
									content: node.properties.content || node.name,
									created_at: node.properties.created_at || '',
									project: projName,
									area: areaName,
									tags: tagNames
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
						<button
							class="btn btn-primary btn-sm"
							onclick={() => {
								let areaName = '';
								const areaLink = connections.outgoing.find((c) => c.link.type === 'PART_OF');
								if (areaLink && areaLink.targetNode) {
									areaName = areaLink.targetNode.properties.name || areaLink.targetNode.name;
								}
								onAddIdeaInProject(areaName, node.properties.name || node.name);
							}}
						>
							<Plus size={14} /> Add Idea to Project
						</button>
					{:else if node.label === 'Area'}
						<button
							class="btn btn-primary btn-sm"
							onclick={() => {
								onAddIdeaInProject(node.properties.name || node.name, '');
							}}
						>
							<Plus size={14} /> Add Idea in Area
						</button>
					{/if}
				</div>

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
		max-width: 420px;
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
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
		line-height: 1.4;
		margin-bottom: 4px;
		word-break: break-word;
	}

	.node-id-text {
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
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
