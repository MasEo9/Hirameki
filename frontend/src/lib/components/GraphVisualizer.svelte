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
		Layers,
		Sparkles,
		RotateCcw,
		SlidersHorizontal,
		Network,
		GitMerge,
		CircleDot
	} from 'lucide-svelte';

	interface Props {
		graphData?: GraphData;
		searchQuery?: string;
		selectedNode?: GraphNode | null;
		visibleTypes?: Record<string, boolean>;
		isPaused?: boolean;
		onNodeSelect?: (node: GraphNode | null) => void;
	}

	let {
		graphData = { nodes: [], links: [] },
		searchQuery = '',
		selectedNode = null,
		visibleTypes = $bindable<Record<string, boolean>>({
			Area: true,
			Idea: true,
			Project: true,
			Tag: true,
			Task: false,
			Entry: false
		}),
		isPaused = $bindable(false),
		onNodeSelect = () => {}
	}: Props = $props();

	type LayoutMode = 'orbital' | 'hierarchy' | 'organic';
	let layoutMode = $state<LayoutMode>('orbital');
	let activeAreaFilter = $state<string>('');

	let svgElement: SVGSVGElement;
	let simulation: d3.Simulation<GraphNode, GraphLink> | null = null;
	let zoomBehavior: d3.ZoomBehavior<SVGSVGElement, unknown> | null = null;
	let gElement: SVGGElement;

	let hoveredNode = $state<GraphNode | null>(null);

	// Color palette for nodes
	const colorMap: Record<string, { fill: string; stroke: string; bg: string; text: string; halo: string }> = {
		Area: { fill: '#10b981', stroke: '#059669', bg: 'rgba(16, 185, 129, 0.15)', text: '#6ee7b7', halo: '#064e3b' },
		Idea: { fill: '#38bdf8', stroke: '#0284c7', bg: 'rgba(56, 189, 248, 0.15)', text: '#7dd3fc', halo: '#0c4a6e' },
		Project: { fill: '#f59e0b', stroke: '#d97706', bg: 'rgba(245, 158, 11, 0.15)', text: '#fcd34d', halo: '#78350f' },
		Task: { fill: '#ec4899', stroke: '#db2777', bg: 'rgba(236, 72, 153, 0.15)', text: '#f472b6', halo: '#831843' },
		Tag: { fill: '#8b5cf6', stroke: '#7c3aed', bg: 'rgba(139, 92, 246, 0.15)', text: '#c4b5fd', halo: '#4c1d95' },
		Entry: { fill: '#06b6d4', stroke: '#0891b2', bg: 'rgba(6, 182, 212, 0.15)', text: '#67e8f9', halo: '#164e63' }
	};

	function getNodeColor(label: string) {
		return colorMap[label] || { fill: '#94a3b8', stroke: '#64748b', bg: 'rgba(148, 163, 184, 0.15)', text: '#e2e8f0', halo: '#1e293b' };
	}

	function getNodeRadius(label: string) {
		switch (label) {
			case 'Area': return 30;
			case 'Project': return 22;
			case 'Idea': return 20;
			case 'Tag': return 15;
			case 'Task': return 14;
			case 'Entry': return 11;
			default: return 16;
		}
	}

	// Available Areas in graph
	let areaNames = $derived.by<string[]>(() => {
		const list: string[] = [];
		for (const n of graphData.nodes) {
			if (n.label === 'Area') {
				list.push(n.properties?.name || n.name);
			}
		}
		return Array.from(new Set(list)).sort();
	});

	// Filter nodes based on visibleTypes and activeAreaFilter
	let filteredNodes = $derived.by(() => {
		return graphData.nodes.filter((n) => {
			if (visibleTypes[n.label] === false) return false;
			if (activeAreaFilter) {
				if (n.label === 'Area') {
					return (n.properties?.name || n.name).toLowerCase() === activeAreaFilter.toLowerCase();
				}
				if (n.properties?.area) {
					return n.properties.area.toLowerCase() === activeAreaFilter.toLowerCase();
				}
			}
			return true;
		});
	});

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

		const width = svgElement.clientWidth || 900;
		const height = svgElement.clientHeight || 650;
		const centerX = width / 2;
		const centerY = height / 2;

		// Deep clone nodes and links to preserve simulation references
		const nodes: GraphNode[] = filteredNodes.map((d) => ({ ...d }));
		const links: GraphLink[] = filteredLinks.map((d) => ({
			...d,
			source: typeof d.source === 'object' ? d.source.id : d.source,
			target: typeof d.target === 'object' ? d.target.id : d.target
		}));

		// Area cluster anchors calculation (for clean orbital placement)
		const areaNodes = nodes.filter((n) => n.label === 'Area');
		const areaPositions = new Map<string, { x: number; y: number }>();

		if (areaNodes.length > 0) {
			const orbitRadius = Math.min(width, height) * 0.32;
			areaNodes.forEach((areaNode, index) => {
				const angle = (index / areaNodes.length) * 2 * Math.PI - Math.PI / 2;
				const ax = centerX + Math.cos(angle) * orbitRadius;
				const ay = centerY + Math.sin(angle) * orbitRadius;
				const aName = (areaNode.properties?.name || areaNode.name).toLowerCase();
				areaPositions.set(aName, { x: ax, y: ay });

				// Initial hint placement
				if (layoutMode === 'orbital') {
					areaNode.x = ax;
					areaNode.y = ay;
				}
			});
		}

		// Stop previous simulation
		if (simulation) simulation.stop();

		const svg = d3.select(svgElement);
		svg.selectAll('*').remove();

		// Definitions (markers, glow filters)
		const defs = svg.append('defs');

		defs.append('marker')
			.attr('id', 'arrow')
			.attr('viewBox', '0 -5 10 10')
			.attr('refX', 24)
			.attr('refY', 0)
			.attr('markerWidth', 6)
			.attr('markerHeight', 6)
			.attr('orient', 'auto')
			.append('path')
			.attr('d', 'M0,-5L10,0L0,5')
			.attr('fill', '#334155');

		defs.append('marker')
			.attr('id', 'arrow-active')
			.attr('viewBox', '0 -5 10 10')
			.attr('refX', 24)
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

		// D3 Force Simulation configuration
		simulation = d3.forceSimulation<GraphNode>(nodes);

		// 1. Link Force
		simulation.force(
			'link',
			d3.forceLink<GraphNode, GraphLink>(links)
				.id((d) => d.id)
				.distance((l) => {
					if (layoutMode === 'hierarchy') return 110;
					if (l.type === 'HAS_IDEA') return 120;
					if (l.type === 'BELONGS_TO') return 95;
					if (l.type === 'HAS_TAG') return 70;
					return 85;
				})
				.strength(layoutMode === 'hierarchy' ? 0.9 : 0.7)
		);

		// 2. Many-Body Charge Repulsion
		simulation.force(
			'charge',
			d3.forceManyBody().strength((d) => {
				const n = d as GraphNode;
				if (n.label === 'Area') return -800;
				if (n.label === 'Project') return -450;
				if (n.label === 'Idea') return -350;
				if (n.label === 'Tag') return -220;
				return -180;
			})
		);

		// 3. Strict Collision Detection to prevent overlapping nodes & labels
		simulation.force(
			'collide',
			d3.forceCollide<GraphNode>().radius((d) => getNodeRadius(d.label) + 26).iterations(3)
		);

		// 4. Custom Layout Positioning Forces
		if (layoutMode === 'orbital') {
			// Pull nodes towards their parent Area cluster center
			simulation.force('center', d3.forceCenter(centerX, centerY).strength(0.04));

			simulation.force('clusterX', d3.forceX<GraphNode>((d) => {
				if (d.label === 'Area') {
					const pos = areaPositions.get((d.properties?.name || d.name).toLowerCase());
					return pos ? pos.x : centerX;
				}
				if (d.properties?.area) {
					const pos = areaPositions.get(d.properties.area.toLowerCase());
					if (pos) return pos.x;
				}
				return centerX;
			}).strength(0.2));

			simulation.force('clusterY', d3.forceY<GraphNode>((d) => {
				if (d.label === 'Area') {
					const pos = areaPositions.get((d.properties?.name || d.name).toLowerCase());
					return pos ? pos.y : centerY;
				}
				if (d.properties?.area) {
					const pos = areaPositions.get(d.properties.area.toLowerCase());
					if (pos) return pos.y;
				}
				return centerY;
			}).strength(0.2));
		} else if (layoutMode === 'hierarchy') {
			// Top-down tiered flow: Area (15%) -> Project (38%) -> Idea (62%) -> Tag/Task (85%)
			simulation.force('center', d3.forceCenter(centerX, centerY).strength(0.02));

			simulation.force('tierY', d3.forceY<GraphNode>((d) => {
				if (d.label === 'Area') return height * 0.15;
				if (d.label === 'Project') return height * 0.38;
				if (d.label === 'Idea') return height * 0.62;
				if (d.label === 'Tag') return height * 0.82;
				if (d.label === 'Task') return height * 0.90;
				return height * 0.5;
			}).strength(0.6));

			simulation.force('distributeX', d3.forceX(centerX).strength(0.03));
		} else {
			// Organic Force Mode
			simulation.force('center', d3.forceCenter(centerX, centerY).strength(0.06));
		}

		// Draw Links
		const linkGroup = container.append('g').attr('class', 'links');
		const linkElements = linkGroup.selectAll<SVGLineElement, GraphLink>('line')
			.data(links)
			.enter()
			.append('line')
			.attr('stroke', '#1e293b')
			.attr('stroke-width', 1.5)
			.attr('stroke-opacity', 0.7)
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
			.attr('fill', '#475569')
			.attr('dy', -3)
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

		// Outer Halo Ring
		nodeElements.append('circle')
			.attr('class', 'node-aura')
			.attr('r', (d) => getNodeRadius(d.label) + 5)
			.attr('fill', (d) => getNodeColor(d.label).bg)
			.attr('stroke', (d) => getNodeColor(d.label).fill)
			.attr('stroke-width', 1.5)
			.attr('stroke-opacity', 0.4);

		// Main Node Base Circle
		nodeElements.append('circle')
			.attr('class', 'node-circle')
			.attr('r', (d) => getNodeRadius(d.label))
			.attr('fill', '#090d16')
			.attr('stroke', (d) => getNodeColor(d.label).fill)
			.attr('stroke-width', 2);

		// Inner Glyphs / Icons
		nodeElements.append('text')
			.attr('class', 'node-glyph')
			.attr('text-anchor', 'middle')
			.attr('dominant-baseline', 'central')
			.attr('font-size', (d) => (d.label === 'Area' ? '13px' : '11px'))
			.attr('font-weight', '700')
			.attr('fill', (d) => getNodeColor(d.label).fill)
			.text((d) => {
				if (d.label === 'Area') return '⬡';
				if (d.label === 'Project') return '📁';
				if (d.label === 'Idea') return '💡';
				if (d.label === 'Tag') return '#';
				if (d.label === 'Task') return '☑';
				if (d.label === 'Entry') return '📝';
				return '●';
			});

		// Node Label Text with Readability Halo
		nodeElements.append('text')
			.attr('class', 'node-label')
			.attr('text-anchor', 'middle')
			.attr('dy', (d) => getNodeRadius(d.label) + 14)
			.attr('font-size', (d) => (d.label === 'Area' ? '12px' : '11px'))
			.attr('font-weight', (d) => (d.label === 'Area' ? '700' : '600'))
			.attr('fill', (d) => getNodeColor(d.label).text)
			.attr('paint-order', 'stroke fill')
			.attr('stroke', '#090d16')
			.attr('stroke-width', '4px')
			.attr('stroke-linejoin', 'round')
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
				.attr('y', (d: any) => (d.source.y + d.target.y) / 2 - 3);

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
			d.fx = null;
			d.fy = null;
		}
	}

	// Update styles on hover/selection/search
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
				.attr('opacity', isConnected ? 1 : 0.15);

			const aura = el.select('.node-aura');
			if (isSelected || isHovered || matchesSearch) {
				aura
					.attr('stroke-opacity', 0.9)
					.attr('stroke-width', 2.5)
					.attr('transform', 'scale(1.25)');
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
				targetNode.id === src || targetNode.id === tgt
			);

			d3.select(this)
				.transition()
				.duration(150)
				.attr('stroke-opacity', isConnected ? (targetNode ? 0.9 : 0.6) : 0.08)
				.attr('stroke', isConnected && targetNode ? '#38bdf8' : '#27354f')
				.attr('stroke-width', isConnected && targetNode ? 2 : 1.5)
				.attr('marker-end', isConnected && targetNode ? 'url(#arrow-active)' : 'url(#arrow)');
		});

		// Update link labels
		svg.selectAll<SVGTextElement, GraphLink>('.link-labels text').each(function (l) {
			const src = typeof l.source === 'object' ? l.source.id : l.source;
			const tgt = typeof l.target === 'object' ? l.target.id : l.target;
			const isConnected = !targetNode || (
				targetNode.id === src || targetNode.id === tgt
			);

			d3.select(this)
				.transition()
				.duration(150)
				.attr('fill-opacity', isConnected ? 1 : 0.08)
				.attr('fill', isConnected && targetNode ? '#38bdf8' : '#475569');
		});
	});

	// Re-run simulation when data, layoutMode, or visibility changes
	$effect(() => {
		const _ = [filteredNodes, filteredLinks, layoutMode, activeAreaFilter];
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
			d3.select(svgElement).transition().duration(500).call(
				zoomBehavior.transform,
				d3.zoomIdentity.translate(0, 0).scale(1)
			);
		}
	}

	function organizeLayout() {
		if (!simulation) return;
		simulation.alpha(0.8).restart();
		if (isPaused) {
			isPaused = false;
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
		visibleTypes = {
			...visibleTypes,
			[type]: !visibleTypes[type]
		};
	}

	onMount(() => {
		initGraph();

		const resizeObserver = new ResizeObserver(() => {
			if (simulation && svgElement) {
				const w = svgElement.clientWidth;
				const h = svgElement.clientHeight;
				simulation.force('center', d3.forceCenter(w / 2, h / 2).strength(0.04));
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

	<!-- Top Overlay Toolbar: Area Isolators & Layout Mode -->
	<div class="graph-top-bar">
		<!-- Area Cluster Filter Pills -->
		<div class="area-isolator-group">
			<span class="isolator-label">
				<Layers size={11} />
				<span>Cluster:</span>
			</span>
			<button
				class="area-chip {activeAreaFilter === '' ? 'active' : ''}"
				onclick={() => (activeAreaFilter = '')}
			>
				All
			</button>
			{#each areaNames as aName}
				<button
					class="area-chip {activeAreaFilter === aName ? 'active' : ''}"
					onclick={() => (activeAreaFilter = activeAreaFilter === aName ? '' : aName)}
				>
					{aName}
				</button>
			{/each}
		</div>

		<!-- Layout Mode Selector -->
		<div class="layout-mode-group">
			<button
				class="layout-mode-btn {layoutMode === 'orbital' ? 'active' : ''}"
				onclick={() => (layoutMode = 'orbital')}
				title="Orbital Clusters: Groups nodes around their domain Area"
			>
				<CircleDot size={12} />
				<span>Orbital</span>
			</button>
			<button
				class="layout-mode-btn {layoutMode === 'hierarchy' ? 'active' : ''}"
				onclick={() => (layoutMode = 'hierarchy')}
				title="Hierarchy Flow: Top-down structured flow from Area to Projects & Ideas"
			>
				<GitMerge size={12} />
				<span>Hierarchy</span>
			</button>
			<button
				class="layout-mode-btn {layoutMode === 'organic' ? 'active' : ''}"
				onclick={() => (layoutMode = 'organic')}
				title="Organic Force: Standard physics simulation"
			>
				<Network size={12} />
				<span>Organic</span>
			</button>
		</div>

		<!-- Quick Organize Button -->
		<button class="btn-organize" onclick={organizeLayout} title="Clean up and align node layout">
			<Sparkles size={12} />
			<span>Organize</span>
		</button>
	</div>

	<!-- Floating Graph Controls (Bottom-Right) -->
	<div class="graph-floating-controls">
		<!-- Zoom & Physics Controls -->
		<div class="control-panel">
			<button class="tool-btn" onclick={zoomIn} title="Zoom In" aria-label="Zoom In">
				<ZoomIn size={15} />
			</button>
			<button class="tool-btn" onclick={zoomOut} title="Zoom Out" aria-label="Zoom Out">
				<ZoomOut size={15} />
			</button>
			<button class="tool-btn" onclick={resetView} title="Reset Camera" aria-label="Reset View">
				<Maximize2 size={15} />
			</button>
			<div class="tool-divider"></div>
			<button
				class="tool-btn {isPaused ? 'active' : ''}"
				onclick={togglePause}
				title={isPaused ? 'Resume Physics' : 'Pause Physics'}
				aria-label={isPaused ? 'Resume Physics' : 'Pause Physics'}
			>
				{#if isPaused}
					<Play size={15} />
				{:else}
					<Pause size={15} />
				{/if}
			</button>
		</div>

		<!-- Entity Layer Filter Pills -->
		<div class="legend-panel">
			<button
				class="legend-tag tag-area {visibleTypes.Area !== false ? 'active' : 'dim'}"
				onclick={() => toggleType('Area')}
			>
				<span class="legend-dot" style="background: var(--node-area);"></span>
				<span>Area</span>
			</button>
			<button
				class="legend-tag tag-project {visibleTypes.Project !== false ? 'active' : 'dim'}"
				onclick={() => toggleType('Project')}
			>
				<span class="legend-dot" style="background: var(--node-project);"></span>
				<span>Project</span>
			</button>
			<button
				class="legend-tag tag-idea {visibleTypes.Idea !== false ? 'active' : 'dim'}"
				onclick={() => toggleType('Idea')}
			>
				<span class="legend-dot" style="background: var(--node-idea);"></span>
				<span>Idea</span>
			</button>
			<button
				class="legend-tag tag-tag {visibleTypes.Tag !== false ? 'active' : 'dim'}"
				onclick={() => toggleType('Tag')}
			>
				<span class="legend-dot" style="background: var(--node-tag);"></span>
				<span>Tag</span>
			</button>
			<button
				class="legend-tag tag-task {visibleTypes.Task === true ? 'active' : 'dim'}"
				onclick={() => toggleType('Task')}
			>
				<span class="legend-dot" style="background: var(--node-task);"></span>
				<span>Task</span>
			</button>
			<button
				class="legend-tag tag-entry {visibleTypes.Entry === true ? 'active' : 'dim'}"
				onclick={() => toggleType('Entry')}
			>
				<span class="legend-dot" style="background: var(--node-entry);"></span>
				<span>Notes</span>
			</button>
		</div>
	</div>

	<!-- Graph Stats Counter Overlay (Bottom-Left) -->
	<div class="graph-stats-overlay">
		<span class="stat-bubble">
			<strong>{filteredNodes.length}</strong> nodes • <strong>{filteredLinks.length}</strong> links
		</span>
	</div>
</div>

<style>
	.graph-canvas-container {
		width: 100%;
		height: 100%;
		position: relative;
		overflow: hidden;
		background: radial-gradient(circle at center, #0f172a 0%, #090d16 100%);
	}

	.graph-svg {
		width: 100%;
		height: 100%;
		display: block;
		cursor: grab;
	}

	.graph-svg:active {
		cursor: grabbing;
	}

	/* Top Overlay Bar */
	.graph-top-bar {
		position: absolute;
		top: 14px;
		left: 16px;
		display: flex;
		align-items: center;
		gap: 12px;
		z-index: 10;
		flex-wrap: wrap;
	}

	.area-isolator-group {
		display: flex;
		align-items: center;
		gap: 4px;
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(12px);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-full);
		padding: 3px 6px;
		box-shadow: var(--shadow-sm);
	}

	.isolator-label {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: 10.5px;
		font-weight: 700;
		color: var(--text-muted);
		text-transform: uppercase;
		letter-spacing: 0.05em;
		padding: 0 4px;
	}

	.area-chip {
		padding: 3px 9px;
		border-radius: var(--radius-full);
		background: transparent;
		border: 1px solid transparent;
		color: var(--text-secondary);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		text-transform: capitalize;
		transition: all var(--transition-fast);
	}

	.area-chip:hover {
		background: var(--bg-surface-elevated);
		color: var(--text-primary);
	}

	.area-chip.active {
		background: var(--node-area-bg);
		border-color: var(--node-area-border);
		color: var(--node-area);
		font-weight: 700;
	}

	.layout-mode-group {
		display: flex;
		align-items: center;
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(12px);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-full);
		padding: 2px;
		gap: 2px;
		box-shadow: var(--shadow-sm);
	}

	.layout-mode-btn {
		display: flex;
		align-items: center;
		gap: 5px;
		padding: 4px 10px;
		border-radius: var(--radius-full);
		background: transparent;
		border: none;
		color: var(--text-muted);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.layout-mode-btn:hover {
		color: var(--text-primary);
	}

	.layout-mode-btn.active {
		background: var(--bg-surface-elevated);
		color: var(--primary);
		box-shadow: var(--shadow-sm);
	}

	.btn-organize {
		display: flex;
		align-items: center;
		gap: 5px;
		padding: 5px 12px;
		border-radius: var(--radius-full);
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(12px);
		border: 1px solid rgba(56, 189, 248, 0.3);
		color: var(--primary);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 700;
		cursor: pointer;
		box-shadow: var(--shadow-sm);
		transition: all var(--transition-fast);
	}

	.btn-organize:hover {
		background: rgba(56, 189, 248, 0.15);
		box-shadow: 0 0 14px rgba(56, 189, 248, 0.3);
	}

	/* Floating Controls (Bottom-Right) */
	.graph-floating-controls {
		position: absolute;
		bottom: 20px;
		right: 20px;
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		gap: 10px;
		z-index: 10;
	}

	.control-panel {
		display: flex;
		align-items: center;
		gap: 4px;
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(12px);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 4px;
		box-shadow: var(--shadow-md);
	}

	.tool-btn {
		width: 30px;
		height: 30px;
		border-radius: var(--radius-sm);
		background: transparent;
		border: none;
		color: var(--text-muted);
		display: flex;
		align-items: center;
		justify-content: center;
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.tool-btn:hover {
		background: var(--bg-surface-elevated);
		color: var(--text-primary);
	}

	.tool-btn.active {
		background: rgba(56, 189, 248, 0.15);
		color: var(--primary);
	}

	.tool-divider {
		width: 1px;
		height: 16px;
		background: var(--border-subtle);
		margin: 0 2px;
	}

	.legend-panel {
		display: flex;
		align-items: center;
		gap: 6px;
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(12px);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-full);
		padding: 4px 8px;
		box-shadow: var(--shadow-md);
	}

	.legend-tag {
		display: flex;
		align-items: center;
		gap: 5px;
		padding: 3px 8px;
		border-radius: var(--radius-full);
		background: transparent;
		border: 1px solid transparent;
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		color: var(--text-secondary);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.legend-tag:hover {
		background: var(--bg-surface-elevated);
		color: var(--text-primary);
	}

	.legend-tag.dim {
		opacity: 0.35;
	}

	.legend-dot {
		width: 7px;
		height: 7px;
		border-radius: var(--radius-full);
	}

	/* Stats Overlay (Bottom-Left) */
	.graph-stats-overlay {
		position: absolute;
		bottom: 20px;
		left: 20px;
		z-index: 10;
	}

	.stat-bubble {
		font-size: 11px;
		color: var(--text-muted);
		background: rgba(15, 23, 42, 0.85);
		backdrop-filter: blur(12px);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-full);
		padding: 4px 12px;
		font-family: var(--font-mono);
	}

	.stat-bubble strong {
		color: var(--text-primary);
	}
</style>
