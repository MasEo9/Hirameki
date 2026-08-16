<script lang="ts">
	import { onMount } from 'svelte';
	import * as d3 from 'd3';
	import type { GraphData, GraphNode, GraphLink } from '$lib/types';
	import { 
		ZoomIn, 
		ZoomOut, 
		Maximize2, 
		Pause, 
		Play, 
		Eye, 
		EyeOff,
		Filter
	} from 'lucide-svelte';

	interface Props {
		graphData?: GraphData;
		searchQuery?: string;
		selectedNode?: GraphNode | null;
		onNodeSelect?: (node: GraphNode | null) => void;
	}

	let {
		graphData = { nodes: [], links: [] },
		searchQuery = '',
		selectedNode = null,
		onNodeSelect = () => {}
	}: Props = $props();

	let svgElement: SVGSVGElement;
	let simulation: d3.Simulation<GraphNode, GraphLink> | null = null;
	let zoomBehavior: d3.ZoomBehavior<SVGSVGElement, unknown> | null = null;
	let gElement: SVGGElement;

	let isPaused = $state(false);
	let hoveredNode = $state<GraphNode | null>(null);

	// Visibility filters for node types
	let visibleTypes = $state<Record<string, boolean>>({
		Area: true,
		Project: true,
		Idea: true,
		Tag: true
	});

	// Color palette for nodes
	const colorMap: Record<string, { fill: string; stroke: string; bg: string; text: string }> = {
		Area: { fill: '#10b981', stroke: '#059669', bg: 'rgba(16, 185, 129, 0.15)', text: '#6ee7b7' },
		Project: { fill: '#f59e0b', stroke: '#d97706', bg: 'rgba(245, 158, 11, 0.15)', text: '#fcd34d' },
		Idea: { fill: '#38bdf8', stroke: '#0284c7', bg: 'rgba(56, 189, 248, 0.15)', text: '#7dd3fc' },
		Tag: { fill: '#f43f5e', stroke: '#e11d48', bg: 'rgba(244, 63, 94, 0.15)', text: '#fda4af' }
	};

	function getNodeColor(label: string) {
		return colorMap[label] || { fill: '#94a3b8', stroke: '#64748b', bg: 'rgba(148, 163, 184, 0.15)', text: '#e2e8f0' };
	}

	function getNodeRadius(label: string) {
		switch (label) {
			case 'Area': return 28;
			case 'Project': return 22;
			case 'Idea': return 18;
			case 'Tag': return 14;
			default: return 16;
		}
	}

	// Filter nodes and links based on visibleTypes
	let filteredNodes = $derived(
		graphData.nodes.filter((n) => visibleTypes[n.label] !== false)
	);

	let filteredLinks = $derived.by(() => {
		const nodeIds = new Set(filteredNodes.map((n) => n.id));
		return graphData.links.filter((l) => {
			const src = typeof l.source === 'object' ? l.source.id : l.source;
			const tgt = typeof l.target === 'object' ? l.target.id : l.target;
			return nodeIds.has(src) && nodeIds.has(tgt);
		});
	});

	// Find connected node IDs for hover highlights
	let connectedNodeIds = $derived.by(() => {
		const targetNode = hoveredNode || selectedNode;
		if (!targetNode) return new Set<string>();
		const ids = new Set<string>([targetNode.id]);
		for (const link of filteredLinks) {
			const src = typeof link.source === 'object' ? link.source.id : link.source;
			const tgt = typeof link.target === 'object' ? link.target.id : link.target;
			if (src === targetNode.id) ids.add(tgt);
			if (tgt === targetNode.id) ids.add(src);
		}
		return ids;
	});

	function initGraph() {
		if (!svgElement) return;

		const width = svgElement.clientWidth || 800;
		const height = svgElement.clientHeight || 600;

		// Deep clone nodes and links to preserve simulation references
		const nodes: GraphNode[] = filteredNodes.map((d) => ({ ...d }));
		const links: GraphLink[] = filteredLinks.map((d) => ({
			...d,
			source: typeof d.source === 'object' ? d.source.id : d.source,
			target: typeof d.target === 'object' ? d.target.id : d.target
		}));

		// Stop previous simulation
		if (simulation) simulation.stop();

		const svg = d3.select(svgElement);
		svg.selectAll('*').remove();

		// Definitions (markers, glow filters)
		const defs = svg.append('defs');

		// Arrow marker for standard link
		defs.append('marker')
			.attr('id', 'arrow')
			.attr('viewBox', '0 -5 10 10')
			.attr('refX', 22)
			.attr('refY', 0)
			.attr('markerWidth', 6)
			.attr('markerHeight', 6)
			.attr('orient', 'auto')
			.append('path')
			.attr('d', 'M0,-5L10,0L0,5')
			.attr('fill', '#475569');

		// Arrow marker for active/highlighted link
		defs.append('marker')
			.attr('id', 'arrow-active')
			.attr('viewBox', '0 -5 10 10')
			.attr('refX', 22)
			.attr('refY', 0)
			.attr('markerWidth', 6)
			.attr('markerHeight', 6)
			.attr('orient', 'auto')
			.append('path')
			.attr('d', 'M0,-5L10,0L0,5')
			.attr('fill', '#38bdf8');

		// Setup zoom behavior
		const container = svg.append('g').attr('class', 'graph-container');
		gElement = container.node() as SVGGElement;

		zoomBehavior = d3.zoom<SVGSVGElement, unknown>()
			.scaleExtent([0.15, 3])
			.on('zoom', (event) => {
				container.attr('transform', event.transform);
			});

		svg.call(zoomBehavior);

		// D3 Force Simulation setup
		simulation = d3.forceSimulation<GraphNode>(nodes)
			.force('link', d3.forceLink<GraphNode, GraphLink>(links).id((d) => d.id).distance((l) => {
				const relType = l.type;
				if (relType === 'PART_OF') return 130;
				if (relType === 'BELONGS_TO') return 110;
				if (relType === 'HAS_TAG') return 75;
				return 100;
			}).strength(0.8))
			.force('charge', d3.forceManyBody().strength((d) => {
				const n = d as GraphNode;
				if (n.label === 'Area') return -600;
				if (n.label === 'Project') return -400;
				if (n.label === 'Idea') return -250;
				return -150;
			}))
			.force('center', d3.forceCenter(width / 2, height / 2).strength(0.05))
			.force('collide', d3.forceCollide<GraphNode>().radius((d) => getNodeRadius(d.label) + 16).iterations(2));

		// Draw Links
		const linkGroup = container.append('g').attr('class', 'links');
		const linkElements = linkGroup.selectAll<SVGLineElement, GraphLink>('line')
			.data(links)
			.enter()
			.append('line')
			.attr('stroke', '#334155')
			.attr('stroke-width', 1.5)
			.attr('stroke-opacity', 0.6)
			.attr('marker-end', 'url(#arrow)');

		// Link Labels (Relationship Types)
		const linkLabelGroup = container.append('g').attr('class', 'link-labels');
		const linkLabelElements = linkLabelGroup.selectAll<SVGTextElement, GraphLink>('text')
			.data(links)
			.enter()
			.append('text')
			.attr('text-anchor', 'middle')
			.attr('font-size', '9px')
			.attr('font-family', 'var(--font-mono)')
			.attr('fill', '#64748b')
			.text((d) => d.label);

		// Draw Nodes
		const nodeGroup = container.append('g').attr('class', 'nodes');
		const nodeElements = nodeGroup.selectAll<SVGGElement, GraphNode>('g')
			.data(nodes)
			.enter()
			.append('g')
			.attr('class', 'node-item')
			.attr('cursor', 'pointer')
			.call(
				d3.drag<SVGGElement, GraphNode>()
					.on('start', dragStarted)
					.on('drag', dragged)
					.on('end', dragEnded)
			);

		// Outer aura / pulse for matching search or active node
		nodeElements.append('circle')
			.attr('class', 'node-aura')
			.attr('r', (d) => getNodeRadius(d.label) + 6)
			.attr('fill', (d) => getNodeColor(d.label).bg)
			.attr('stroke', (d) => getNodeColor(d.label).fill)
			.attr('stroke-width', 1.5)
			.attr('stroke-opacity', 0.4);

		// Main Node Circle
		nodeElements.append('circle')
			.attr('class', 'node-circle')
			.attr('r', (d) => getNodeRadius(d.label))
			.attr('fill', '#0f172a')
			.attr('stroke', (d) => getNodeColor(d.label).fill)
			.attr('stroke-width', 2);

		// Inner icon or label badge
		nodeElements.append('text')
			.attr('class', 'node-icon-text')
			.attr('text-anchor', 'middle')
			.attr('dominant-baseline', 'central')
			.attr('font-size', (d) => (d.label === 'Area' ? '12px' : '10px'))
			.attr('font-weight', '700')
			.attr('fill', (d) => getNodeColor(d.label).fill)
			.text((d) => {
				if (d.label === 'Area') return 'A';
				if (d.label === 'Project') return 'P';
				if (d.label === 'Idea') return '💡';
				if (d.label === 'Tag') return '#';
				return '';
			});

		// Node Text Label below circle
		nodeElements.append('text')
			.attr('class', 'node-label')
			.attr('text-anchor', 'middle')
			.attr('dy', (d) => getNodeRadius(d.label) + 14)
			.attr('font-size', (d) => (d.label === 'Area' ? '12px' : '11px'))
			.attr('font-weight', (d) => (d.label === 'Area' ? '700' : '600'))
			.attr('fill', (d) => getNodeColor(d.label).text)
			.text((d) => {
				const maxLen = d.label === 'Idea' ? 24 : 18;
				const str = d.name || '';
				return str.length > maxLen ? str.slice(0, maxLen) + '…' : str;
			});

		// Events
		nodeElements
			.on('mouseenter', (event, d) => {
				hoveredNode = d;
			})
			.on('mouseleave', () => {
				hoveredNode = null;
			})
			.on('click', (event, d) => {
				event.stopPropagation();
				onNodeSelect(d);
			});

		svg.on('click', () => {
			onNodeSelect(null);
		});

		// Simulation tick
		simulation.on('tick', () => {
			linkElements
				.attr('x1', (d: any) => d.source.x)
				.attr('y1', (d: any) => d.source.y)
				.attr('x2', (d: any) => d.target.x)
				.attr('y2', (d: any) => d.target.y);

			linkLabelElements
				.attr('x', (d: any) => (d.source.x + d.target.x) / 2)
				.attr('y', (d: any) => (d.source.y + d.target.y) / 2 - 4);

			nodeElements.attr('transform', (d: any) => `translate(${d.x},${d.y})`);
		});

		// Drag helpers
		function dragStarted(event: d3.D3DragEvent<SVGGElement, GraphNode, GraphNode>, d: GraphNode) {
			if (!event.active && simulation) simulation.alphaTarget(0.3).restart();
			d.fx = d.x;
			d.fy = d.y;
		}

		function dragged(event: d3.D3DragEvent<SVGGElement, GraphNode, GraphNode>, d: GraphNode) {
			d.fx = event.x;
			d.fy = event.y;
		}

		function dragEnded(event: d3.D3DragEvent<SVGGElement, GraphNode, GraphNode>, d: GraphNode) {
			if (!event.active && simulation) simulation.alphaTarget(0);
			// Keep pinned position on drop
			d.fx = null;
			d.fy = null;
		}
	}

	// Update styles on hover/selection/search without full re-layout
	$effect(() => {
		if (!svgElement) return;
		const svg = d3.select(svgElement);
		const targetNode = hoveredNode || selectedNode;
		const searchLower = searchQuery.trim().toLowerCase();

		// Update nodes
		svg.selectAll<SVGGElement, GraphNode>('.node-item').each(function (d) {
			const isConnected = !targetNode || connectedNodeIds.has(d.id);
			const isSelected = selectedNode && selectedNode.id === d.id;
			const isHovered = hoveredNode && hoveredNode.id === d.id;
			const matchesSearch = searchLower && (
				d.name.toLowerCase().includes(searchLower) ||
				d.label.toLowerCase().includes(searchLower) ||
				(d.properties?.content && d.properties.content.toLowerCase().includes(searchLower))
			);

			const el = d3.select(this);
			el.transition()
				.duration(150)
				.attr('opacity', isConnected ? 1 : 0.2);

			const aura = el.select('.node-aura');
			if (isSelected || isHovered || matchesSearch) {
				aura
					.attr('stroke-opacity', 0.9)
					.attr('stroke-width', 2.5)
					.attr('transform', 'scale(1.2)');
			} else {
				aura
					.attr('stroke-opacity', 0.4)
					.attr('stroke-width', 1.5)
					.attr('transform', 'scale(1)');
			}
		});

		// Update links
		svg.selectAll<SVGLineElement, GraphLink>('.links line').each(function (l) {
			const src = typeof l.source === 'object' ? l.source.id : l.source;
			const tgt = typeof l.target === 'object' ? l.target.id : l.target;
			const isConnected = !targetNode || (
				(targetNode.id === src || targetNode.id === tgt)
			);

			d3.select(this)
				.transition()
				.duration(150)
				.attr('stroke-opacity', isConnected ? (targetNode ? 0.9 : 0.6) : 0.1)
				.attr('stroke', isConnected && targetNode ? '#38bdf8' : '#334155')
				.attr('stroke-width', isConnected && targetNode ? 2 : 1.5)
				.attr('marker-end', isConnected && targetNode ? 'url(#arrow-active)' : 'url(#arrow)');
		});

		// Update link labels
		svg.selectAll<SVGTextElement, GraphLink>('.link-labels text').each(function (l) {
			const src = typeof l.source === 'object' ? l.source.id : l.source;
			const tgt = typeof l.target === 'object' ? l.target.id : l.target;
			const isConnected = !targetNode || (
				(targetNode.id === src || targetNode.id === tgt)
			);

			d3.select(this)
				.transition()
				.duration(150)
				.attr('fill-opacity', isConnected ? 1 : 0.15)
				.attr('fill', isConnected && targetNode ? '#38bdf8' : '#64748b');
		});
	});

	// Re-run simulation when data or visibility toggles change
	$effect(() => {
		// Track dependencies
		const _ = [filteredNodes, filteredLinks];
		initGraph();
	});

	function zoomIn() {
		if (svgElement && zoomBehavior) {
			d3.select(svgElement).transition().duration(300).call(zoomBehavior.scaleBy, 1.3);
		}
	}

	function zoomOut() {
		if (svgElement && zoomBehavior) {
			d3.select(svgElement).transition().duration(300).call(zoomBehavior.scaleBy, 0.7);
		}
	}

	function resetView() {
		if (svgElement && zoomBehavior) {
			const width = svgElement.clientWidth;
			const height = svgElement.clientHeight;
			d3.select(svgElement).transition().duration(500).call(
				zoomBehavior.transform,
				d3.zoomIdentity.translate(0, 0).scale(1)
			);
		}
	}

	function togglePause() {
		if (!simulation) return;
		if (isPaused) {
			simulation.alphaTarget(0.3).restart();
			isPaused = false;
		} else {
			simulation.stop();
			isPaused = true;
		}
	}

	function toggleType(type: string) {
		visibleTypes[type] = !visibleTypes[type];
	}

	onMount(() => {
		initGraph();

		const resizeObserver = new ResizeObserver(() => {
			if (simulation && svgElement) {
				const w = svgElement.clientWidth;
				const h = svgElement.clientHeight;
				simulation.force('center', d3.forceCenter(w / 2, h / 2).strength(0.05));
				simulation.alpha(0.2).restart();
			}
		});

		resizeObserver.observe(svgElement);
		return () => resizeObserver.disconnect();
	});
</script>

<div class="graph-canvas-container">
	<!-- Interactive SVG Viewport -->
	<svg bind:this={svgElement} class="graph-svg"></svg>

	<!-- Floating Graph Controls Toolbar -->
	<div class="graph-floating-controls">
		<!-- Zoom & Layout Controls -->
		<div class="control-panel">
			<button class="tool-btn" onclick={zoomIn} title="Zoom In" aria-label="Zoom In">
				<ZoomIn size={16} />
			</button>
			<button class="tool-btn" onclick={zoomOut} title="Zoom Out" aria-label="Zoom Out">
				<ZoomOut size={16} />
			</button>
			<button class="tool-btn" onclick={resetView} title="Reset View" aria-label="Reset View">
				<Maximize2 size={16} />
			</button>
			<div class="tool-divider"></div>
			<button
				class="tool-btn {isPaused ? 'active' : ''}"
				onclick={togglePause}
				title={isPaused ? 'Resume Physics' : 'Pause Physics'}
				aria-label={isPaused ? 'Resume Physics' : 'Pause Physics'}
			>
				{#if isPaused}
					<Play size={16} />
				{:else}
					<Pause size={16} />
				{/if}
			</button>
		</div>

		<!-- Category Filter Badges -->
		<div class="legend-panel">
			<span class="legend-label">Node Layers:</span>
			
			<button
				class="filter-chip chip-area {visibleTypes.Area ? 'active' : 'inactive'}"
				onclick={() => toggleType('Area')}
			>
				<span class="chip-dot area-dot"></span>
				<span>Area</span>
				<span class="chip-count">{graphData.nodes.filter(n => n.label === 'Area').length}</span>
			</button>

			<button
				class="filter-chip chip-project {visibleTypes.Project ? 'active' : 'inactive'}"
				onclick={() => toggleType('Project')}
			>
				<span class="chip-dot project-dot"></span>
				<span>Project</span>
				<span class="chip-count">{graphData.nodes.filter(n => n.label === 'Project').length}</span>
			</button>

			<button
				class="filter-chip chip-idea {visibleTypes.Idea ? 'active' : 'inactive'}"
				onclick={() => toggleType('Idea')}
			>
				<span class="chip-dot idea-dot"></span>
				<span>Idea</span>
				<span class="chip-count">{graphData.nodes.filter(n => n.label === 'Idea').length}</span>
			</button>

			<button
				class="filter-chip chip-tag {visibleTypes.Tag ? 'active' : 'inactive'}"
				onclick={() => toggleType('Tag')}
			>
				<span class="chip-dot tag-dot"></span>
				<span>Tag</span>
				<span class="chip-count">{graphData.nodes.filter(n => n.label === 'Tag').length}</span>
			</button>
		</div>
	</div>

	<!-- Empty State -->
	{#if graphData.nodes.length === 0}
		<div class="empty-graph-state">
			<p class="empty-title">Graph is Empty</p>
			<p class="empty-desc">Create your first idea or seed sample payloads to view the Neo4j knowledge graph.</p>
		</div>
	{/if}
</div>

<style>
	.graph-canvas-container {
		position: relative;
		width: 100%;
		height: 100%;
		background-color: var(--bg-canvas);
		overflow: hidden;
	}

	.graph-svg {
		width: 100%;
		height: 100%;
		cursor: grab;
	}

	.graph-svg:active {
		cursor: grabbing;
	}

	.graph-floating-controls {
		position: absolute;
		bottom: 24px;
		left: 24px;
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 12px;
		z-index: 20;
		pointer-events: none;
	}

	.control-panel, .legend-panel {
		pointer-events: auto;
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(8px);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-md);
		padding: 4px;
		display: flex;
		align-items: center;
		gap: 4px;
		box-shadow: var(--shadow-md);
	}

	.legend-panel {
		padding: 4px 10px;
		gap: 8px;
	}

	.legend-label {
		font-size: 11px;
		font-weight: 700;
		color: var(--text-muted);
		text-transform: uppercase;
		letter-spacing: 0.04em;
		margin-right: 2px;
	}

	.tool-btn {
		width: 32px;
		height: 32px;
		display: flex;
		align-items: center;
		justify-content: center;
		background: transparent;
		border: none;
		border-radius: var(--radius-sm);
		color: var(--text-secondary);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.tool-btn:hover {
		background: var(--bg-surface-hover);
		color: var(--text-primary);
	}

	.tool-btn.active {
		background: var(--primary);
		color: var(--primary-contrast);
	}

	.tool-divider {
		width: 1px;
		height: 20px;
		background: var(--border-subtle);
		margin: 0 2px;
	}

	.filter-chip {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 3px 8px;
		font-size: 11px;
		font-weight: 600;
		border-radius: var(--radius-full);
		border: 1px solid transparent;
		background: var(--bg-surface-elevated);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.chip-dot {
		width: 8px;
		height: 8px;
		border-radius: 50%;
	}
	.area-dot { background-color: var(--node-area); }
	.project-dot { background-color: var(--node-project); }
	.idea-dot { background-color: var(--node-idea); }
	.tag-dot { background-color: var(--node-tag); }

	.chip-area.active {
		background: var(--node-area-bg);
		border-color: var(--node-area-border);
		color: #6ee7b7;
	}

	.chip-project.active {
		background: var(--node-project-bg);
		border-color: var(--node-project-border);
		color: #fcd34d;
	}

	.chip-idea.active {
		background: var(--node-idea-bg);
		border-color: var(--node-idea-border);
		color: #7dd3fc;
	}

	.chip-tag.active {
		background: var(--node-tag-bg);
		border-color: var(--node-tag-border);
		color: #fda4af;
	}

	.filter-chip.inactive {
		opacity: 0.45;
		text-decoration: line-through;
	}

	.chip-count {
		font-family: var(--font-mono);
		font-size: 10px;
		opacity: 0.8;
	}

	.empty-graph-state {
		position: absolute;
		top: 50%;
		left: 50%;
		transform: translate(-50%, -50%);
		text-align: center;
		pointer-events: none;
	}

	.empty-title {
		font-size: 18px;
		font-weight: 700;
		color: var(--text-primary);
		margin-bottom: 6px;
	}

	.empty-desc {
		font-size: 13px;
		color: var(--text-muted);
		max-width: 320px;
	}
</style>
