<script lang="ts">
	import type { Idea, IdeaStatus, Metadata, TaskItem, WorkflowStatus } from '$lib/types';
	import { appState } from '$lib/stores/app.svelte';
	import Badge from '$lib/components/common/Badge.svelte';
	import { 
		Lightbulb, 
		Layers, 
		Folder, 
		Hash, 
		Calendar, 
		Edit3, 
		Trash2, 
		ExternalLink, 
		Plus, 
		CheckCircle2, 
		CircleDot, 
		Zap, 
		Inbox, 
		BookOpen, 
		FileText, 
		CheckSquare, 
		Clock, 
		Send, 
		Check, 
		X,
		Sparkles,
		SlidersHorizontal,
		Save
	} from 'lucide-svelte';

	interface Props {
		ideas?: Idea[];
		tasks?: TaskItem[];
		metadata?: Metadata;
		searchQuery?: string;
		selectedIdeaId?: string | null;
		selectedArea?: string;
		selectedTag?: string;
		selectedStatus?: string;
		onEditIdea?: (idea: Idea) => void;
		onDeleteIdea?: (id: string) => void;
		onLocateInGraph?: (nodeId: string) => void;
		onUpdateStatus?: (ideaId: string, status: IdeaStatus) => Promise<void> | void;
		onAddEntry?: (ideaId: string, content: string) => Promise<void> | void;
		onDeleteEntry?: (ideaId: string, entryId: string) => Promise<void> | void;
		onEditEntry?: (ideaId: string, entryId: string, content: string) => Promise<void> | void;
		onMergeEntries?: (ideaId: string, entryIds: string[], content: string) => Promise<void> | void;
		onUpdateTaskStatus?: (taskId: string, status: WorkflowStatus) => Promise<void> | void;
	}

	let {
		ideas = [],
		tasks = [],
		metadata = { areas: [], projects: [], tags: [] },
		searchQuery = '',
		selectedIdeaId = $bindable<string | null>(null),
		selectedArea = $bindable<string>(''),
		selectedTag = $bindable<string>(''),
		selectedStatus = $bindable<string>(''),
		onEditIdea = () => {},
		onDeleteIdea = () => {},
		onLocateInGraph = () => {},
		onUpdateStatus = async () => {},
		onAddEntry = async () => {},
		onDeleteEntry = async () => {},
		onEditEntry = async () => {},
		onMergeEntries = async () => {},
		onUpdateTaskStatus = async () => {}
	}: Props = $props();

	// Timeline granularity scale: 'raw' | 'hour' | 'day' | 'week' | 'all'
	type Granularity = 'raw' | 'hour' | 'day' | 'week' | 'all';
	let timelineGranularity = $derived(appState.ideasTimelineGranularity);

	// Running document append state
	let docAppendContent = $state('');
	let isSubmittingEntry = $state(false);
	let appendInputEl = $state<HTMLTextAreaElement | null>(null);

	// Inline Block Editor state (Vim-style block editing)
	let editingBlockKey = $state<string | null>(null);
	let editingBlockContent = $state('');
	let isSavingBlock = $state(false);

	// Project attach / create popover state
	let isAttachingProject = $state(false);
	let newProjectNameInput = $state('');
	let isSubmittingAttachProject = $state(false);

	// Selected project tab for tasks (when multiple projects attached)
	let activeTaskProjectTab = $state<string | null>(null);

	// Quick tag input in doc header
	let isAddingTag = $state(false);
	let newTagInput = $state('');

	// Filtered ideas list
	let filteredIdeas = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		return ideas.filter((idea) => {
			if (selectedArea && idea.area?.toLowerCase() !== selectedArea.toLowerCase()) {
				return false;
			}
			if (selectedTag && !idea.tags.includes(selectedTag.toLowerCase())) {
				return false;
			}
			if (selectedStatus && (idea.status || 'backlog') !== selectedStatus) {
				return false;
			}
			if (q) {
				const matchContent = idea.content.toLowerCase().includes(q);
				const matchArea = idea.area?.toLowerCase().includes(q);
				const matchProject = idea.project?.toLowerCase().includes(q);
				const matchProjects = idea.projects?.some((p) => p.toLowerCase().includes(q));
				const matchTags = idea.tags.some((t) => t.toLowerCase().includes(q));
				const matchEntries = idea.entries?.some((e) => e.content.toLowerCase().includes(q));
				return matchContent || matchArea || matchProject || matchProjects || matchTags || matchEntries;
			}
			return true;
		});
	});

	// Active idea selection
	let activeIdea = $derived.by(() => {
		if (selectedIdeaId) {
			const found = ideas.find((i) => i.id === selectedIdeaId);
			if (found) return found;
		}
		return filteredIdeas[0] || null;
	});

	// Synchronize selectedIdeaId
	$effect(() => {
		if (!selectedIdeaId && filteredIdeas.length > 0) {
			selectedIdeaId = filteredIdeas[0].id;
		}
	});

	// Attached projects for active idea (One-to-Many support)
	let attachedProjects = $derived.by<string[]>(() => {
		if (!activeIdea) return [];
		const set = new Set<string>();
		if (activeIdea.projects) {
			for (const p of activeIdea.projects) {
				if (p && p.trim()) set.add(p.trim().toLowerCase());
			}
		}
		if (activeIdea.project && activeIdea.project.trim()) {
			set.add(activeIdea.project.trim().toLowerCase());
		}
		return Array.from(set);
	});

	// Ensure activeTaskProjectTab stays valid
	$effect(() => {
		if (attachedProjects.length > 0) {
			if (!activeTaskProjectTab || !attachedProjects.includes(activeTaskProjectTab)) {
				activeTaskProjectTab = attachedProjects[0];
			}
		} else {
			activeTaskProjectTab = null;
		}
	});

	// Related project tasks for active idea (filtered by activeTaskProjectTab or all attached projects)
	let activeProjectTasks = $derived.by(() => {
		if (!activeIdea || attachedProjects.length === 0) return [];
		if (activeTaskProjectTab) {
			return tasks.filter((t) => (t.project || '').toLowerCase() === activeTaskProjectTab);
		}
		return tasks.filter((t) => attachedProjects.includes((t.project || '').toLowerCase()));
	});

	// Interface for a grouped / scaled journal block
	interface JournalBlock {
		id: string;
		entryIds: string[];
		key: string;
		timestampLabel: {
			primary: string;
			secondary: string;
			iso: string;
		};
		content: string;
		count: number;
		isSingle: boolean;
	}

	// Dynamic Granularity Grouping & Concatenation
	let journalBlocks = $derived.by<JournalBlock[]>(() => {
		if (!activeIdea?.entries || activeIdea.entries.length === 0) return [];
		const entries = [...activeIdea.entries].sort((a, b) =>
			(a.created_at || '').localeCompare(b.created_at || '')
		);

		if (timelineGranularity === 'raw') {
			return entries.map((e) => {
				const stamp = formatTimestampGutter(e.created_at);
				return {
					id: e.id,
					entryIds: [e.id],
					key: e.id,
					timestampLabel: {
						primary: stamp.time || '00:00',
						secondary: stamp.date,
						iso: e.created_at
					},
					content: e.content,
					count: 1,
					isSingle: true
				};
			});
		}

		if (timelineGranularity === 'all') {
			const first = entries[0];
			const last = entries[entries.length - 1];
			const firstDate = formatShortDate(first.created_at);
			const lastDate = formatShortDate(last.created_at);
			const dateRange = firstDate === lastDate ? firstDate : `${firstDate} - ${lastDate}`;
			const mergedContent = entries.map((e) => e.content.trim()).join('\n\n');

			return [
				{
					id: first.id,
					entryIds: entries.map((e) => e.id),
					key: 'all_entries',
					timestampLabel: {
						primary: 'Full Doc',
						secondary: dateRange,
						iso: first.created_at
					},
					content: mergedContent,
					count: entries.length,
					isSingle: entries.length === 1
				}
			];
		}

		const groups: Map<
			string,
			{ key: string; entries: typeof entries; stamp: { primary: string; secondary: string; iso: string } }
		> = new Map();

		for (const e of entries) {
			const d = new Date(e.created_at || Date.now());
			let groupKey = '';
			let primary = '';
			let secondary = '';

			if (timelineGranularity === 'hour') {
				const yyyy = d.getFullYear();
				const mm = String(d.getMonth() + 1).padStart(2, '0');
				const dd = String(d.getDate()).padStart(2, '0');
				const hh = String(d.getHours()).padStart(2, '0');
				groupKey = `${yyyy}-${mm}-${dd}T${hh}`;
				primary = `${hh}:00`;
				secondary = d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
			} else if (timelineGranularity === 'day') {
				const yyyy = d.getFullYear();
				const mm = String(d.getMonth() + 1).padStart(2, '0');
				const dd = String(d.getDate()).padStart(2, '0');
				groupKey = `${yyyy}-${mm}-${dd}`;
				primary = d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
				secondary = String(yyyy);
			} else if (timelineGranularity === 'week') {
				const target = new Date(d.valueOf());
				const dayNr = (d.getDay() + 6) % 7;
				target.setDate(target.getDate() - dayNr + 3);
				const firstThursday = target.valueOf();
				target.setMonth(0, 1);
				if (target.getDay() !== 4) {
					target.setMonth(0, 1 + ((4 - target.getDay() + 7) % 7));
				}
				const weekNum = 1 + Math.ceil((firstThursday - target.valueOf()) / 604800000);
				groupKey = `${d.getFullYear()}-W${weekNum}`;
				primary = `Wk ${weekNum}`;
				secondary = d.toLocaleDateString(undefined, { month: 'short', year: 'numeric' });
			}

			if (!groups.has(groupKey)) {
				groups.set(groupKey, {
					key: groupKey,
					entries: [],
					stamp: { primary, secondary, iso: e.created_at }
				});
			}
			groups.get(groupKey)!.entries.push(e);
		}

		const result: JournalBlock[] = [];
		for (const g of groups.values()) {
			const mergedContent = g.entries.map((e) => e.content.trim()).join('\n\n');
			result.push({
				id: g.entries[0].id,
				entryIds: g.entries.map((e) => e.id),
				key: g.key,
				timestampLabel: g.stamp,
				content: mergedContent,
				count: g.entries.length,
				isSingle: g.entries.length === 1
			});
		}

		return result;
	});

	// Seed timestamp for active idea inception
	let activeIdeaSeedStamp = $derived(formatTimestampGutter(activeIdea?.created_at || ''));

	function setGranularity(g: Granularity) {
		appState.setIdeasTimelineGranularity(g);
		editingBlockKey = null;
	}

	function startEditBlock(block: JournalBlock) {
		editingBlockKey = block.key;
		editingBlockContent = block.content;
	}

	function cancelEditBlock() {
		editingBlockKey = null;
		editingBlockContent = '';
	}

	async function saveEditBlock(block: JournalBlock) {
		if (!activeIdea) return;
		const clean = editingBlockContent.trim();
		if (!clean) return;

		isSavingBlock = true;
		try {
			if (block.isSingle) {
				await onEditEntry(activeIdea.id, block.entryIds[0], clean);
			} else {
				await onMergeEntries(activeIdea.id, block.entryIds, clean);
			}
			editingBlockKey = null;
			editingBlockContent = '';
		} finally {
			isSavingBlock = false;
		}
	}

	function handleBlockEditorKeyDown(e: KeyboardEvent, block: JournalBlock) {
		if (e.key === 'Escape') {
			e.preventDefault();
			cancelEditBlock();
		} else if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
			e.preventDefault();
			saveEditBlock(block);
		}
	}

	async function submitDocEntry() {
		if (!activeIdea) return;
		const text = docAppendContent.trim();
		if (!text) return;

		isSubmittingEntry = true;
		try {
			await onAddEntry(activeIdea.id, text);
			docAppendContent = '';
			setTimeout(() => {
				appendInputEl?.focus();
			}, 50);
		} finally {
			isSubmittingEntry = false;
		}
	}

	function handleAppendKeyDown(e: KeyboardEvent) {
		if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
			e.preventDefault();
			submitDocEntry();
		}
	}

	// Handle Attach / Create project from Idea (One-to-Many)
	async function handleAttachProject() {
		if (!activeIdea) return;
		const clean = newProjectNameInput.trim().toLowerCase();
		if (!clean) return;

		isSubmittingAttachProject = true;
		try {
			await appState.attachProject(activeIdea.id, clean);
			newProjectNameInput = '';
			isAttachingProject = false;
			activeTaskProjectTab = clean;
		} finally {
			isSubmittingAttachProject = false;
		}
	}

	async function handleDetachProject(projectName: string) {
		if (!activeIdea) return;
		await appState.detachProject(activeIdea.id, projectName);
	}

	async function handleAddTagToActiveIdea() {
		if (!activeIdea) return;
		const clean = newTagInput.trim().toLowerCase().replace(/^#+/, '');
		if (clean && !activeIdea.tags.includes(clean)) {
			const updatedTags = [...activeIdea.tags, clean];
			await appState.saveIdea({
				id: activeIdea.id,
				content: activeIdea.content,
				area: activeIdea.area || 'hobby',
				project: activeIdea.project || undefined,
				projects: attachedProjects,
				tags: updatedTags,
				status: activeIdea.status
			});
			newTagInput = '';
			isAddingTag = false;
		}
	}

	async function handleRemoveTagFromActiveIdea(tagToRemove: string) {
		if (!activeIdea) return;
		const updatedTags = activeIdea.tags.filter((t) => t !== tagToRemove);
		await appState.saveIdea({
			id: activeIdea.id,
			content: activeIdea.content,
			area: activeIdea.area || 'hobby',
			project: activeIdea.project || undefined,
			projects: attachedProjects,
			tags: updatedTags,
			status: activeIdea.status
		});
	}

	function formatTimestampGutter(isoStr: string) {
		if (!isoStr) return { date: '', time: '' };
		try {
			const d = new Date(isoStr);
			const date = d.toLocaleDateString(undefined, {
				month: 'short',
				day: 'numeric'
			});
			const time = d.toLocaleTimeString(undefined, {
				hour: '2-digit',
				minute: '2-digit',
				hour12: false
			});
			return { date, time };
		} catch {
			return { date: isoStr.slice(5, 10), time: isoStr.slice(11, 16) };
		}
	}

	function formatFullDate(isoStr: string) {
		if (!isoStr) return '';
		try {
			const d = new Date(isoStr);
			return d.toLocaleDateString(undefined, {
				year: 'numeric',
				month: 'short',
				day: 'numeric',
				hour: '2-digit',
				minute: '2-digit'
			});
		} catch {
			return isoStr;
		}
	}

	function formatShortDate(isoStr: string) {
		if (!isoStr) return '';
		try {
			const d = new Date(isoStr);
			return d.toLocaleDateString(undefined, {
				month: 'short',
				day: 'numeric'
			});
		} catch {
			return isoStr.slice(0, 10);
		}
	}
</script>

<div class="ideas-doc-container">
	<!-- ========================================== -->
	<!-- LEFT PANE: Idea Stream & Quick Filter      -->
	<!-- ========================================== -->
	<aside class="ideas-sidebar">
		<!-- Sidebar Header -->
		<div class="sidebar-header">
			<div class="header-title-box">
				<div class="title-row">
					<h3 class="sidebar-title">Ideas Stream</h3>
					<span class="stream-counter">{filteredIdeas.length}</span>
				</div>
				<span class="sidebar-subtext">Select an idea to open its running journal</span>
			</div>
		</div>

		<!-- Area & Status Filter Bar -->
		<div class="sidebar-filter-bar">
			<div class="area-pill-track">
				<button
					class="area-chip {selectedArea === '' ? 'active' : ''}"
					onclick={() => (selectedArea = '')}
				>
					All Areas
				</button>
				{#each metadata.areas as area}
					<button
						class="area-chip {selectedArea === area ? 'active' : ''}"
						onclick={() => (selectedArea = selectedArea === area ? '' : area)}
					>
						{area}
					</button>
				{/each}
			</div>

			<div class="status-chip-row">
				<button
					class="status-chip {selectedStatus === '' ? 'active' : ''}"
					onclick={() => (selectedStatus = '')}
				>
					All
				</button>
				<button
					class="status-chip chip-backlog {selectedStatus === 'backlog' ? 'active' : ''}"
					onclick={() => (selectedStatus = selectedStatus === 'backlog' ? '' : 'backlog')}
				>
					Backlog
				</button>
				<button
					class="status-chip chip-todo {selectedStatus === 'todo' ? 'active' : ''}"
					onclick={() => (selectedStatus = selectedStatus === 'todo' ? '' : 'todo')}
				>
					To Do
				</button>
				<button
					class="status-chip chip-in_progress {selectedStatus === 'in_progress' ? 'active' : ''}"
					onclick={() => (selectedStatus = selectedStatus === 'in_progress' ? '' : 'in_progress')}
				>
					Active
				</button>
				<button
					class="status-chip chip-done {selectedStatus === 'done' ? 'active' : ''}"
					onclick={() => (selectedStatus = selectedStatus === 'done' ? '' : 'done')}
				>
					Done
				</button>
			</div>
		</div>

		<!-- List of Idea Stream Items -->
		<div class="ideas-stream-list">
			{#if filteredIdeas.length === 0}
				<div class="empty-stream-box">
					<Lightbulb size={24} class="empty-icon" />
					<p class="empty-msg">No matching ideas found</p>
					<span class="empty-cmd-hint mt-2">
						Press <kbd>⌘</kbd><kbd>I</kbd> to capture
					</span>
				</div>
			{:else}
				{#each filteredIdeas as idea (idea.id)}
					{@const isSelected = activeIdea?.id === idea.id}
					{@const projs = idea.projects && idea.projects.length > 0 ? idea.projects : (idea.project ? [idea.project] : [])}
					<!-- svelte-ignore a11y_click_events_have_key_events -->
					<!-- svelte-ignore a11y_no_static_element_interactions -->
					<div
						class="stream-item {isSelected ? 'selected' : ''} status-{idea.status || 'backlog'}"
						onclick={() => (selectedIdeaId = idea.id)}
					>
						<div class="item-meta-top">
							<div class="item-tags-badges">
								{#if idea.area}
									<span class="pill-badge pill-area">{idea.area}</span>
								{/if}
								{#each projs.slice(0, 2) as pName}
									<span class="pill-badge pill-project">{pName}</span>
								{/each}
								{#if projs.length > 2}
									<span class="pill-badge pill-more">+{projs.length - 2}</span>
								{/if}
							</div>
							<span class="item-date">{formatShortDate(idea.created_at)}</span>
						</div>

						<h4 class="item-concept">{idea.content}</h4>

						<div class="item-meta-bottom">
							<span class="entry-count-tag">
								<BookOpen size={11} />
								<span>{idea.entries ? idea.entries.length : 0} logs</span>
							</span>

							<span class="status-dot dot-{idea.status || 'backlog'}"></span>
						</div>
					</div>
				{/each}
			{/if}
		</div>
	</aside>

	<!-- ========================================== -->
	<!-- RIGHT PANE: The Continuous Running Doc     -->
	<!-- ========================================== -->
	<main class="running-doc-pane">
		{#if !activeIdea}
			<div class="doc-empty-state">
				<FileText size={42} class="empty-doc-icon" />
				<h3>No Idea Selected</h3>
				<p>Select an idea from the stream on the left or press <strong>⌘+I</strong> to capture a new idea.</p>
				<button class="btn btn-secondary btn-sm" onclick={() => (appState.isCommandPaletteOpen = true)}>
					<span>Open Command Bar (⌘I)</span>
				</button>
			</div>
		{:else}
			<div class="doc-viewport">
				<!-- 1. Running Document Header & Meta Strip -->
				<header class="doc-meta-header">
					<div class="meta-header-top">
						<!-- Breadcrumb Navigation: Area / Projects (One-to-Many) -->
						<div class="doc-breadcrumbs">
							{#if activeIdea.area}
								<button
									class="area-btn-clickable"
									onclick={() => onEditIdea(activeIdea)}
									title="Click to edit idea or change Area"
								>
									<Badge variant="area" size="md">
										<Layers size={11} />
										<span>{activeIdea.area}</span>
										<Edit3 size={10} class="crumb-edit-icon" />
									</Badge>
								</button>
							{/if}

							<span class="crumb-separator">/</span>

							<!-- List of Attached Projects -->
							<div class="attached-projects-row">
								{#each attachedProjects as pName}
									{@const projObj = appState.projects.find((p) => p.name.toLowerCase() === pName.toLowerCase())}
									<span class="project-badge-wrap">
										<button
											class="proj-btn-inline"
											onclick={() => {
												if (projObj) {
													appState.openEditProjectModal(projObj);
												} else {
													appState.openNewProjectModal(activeIdea.area || undefined, activeIdea.id);
												}
											}}
											title="View/Edit project details"
										>
											<Badge variant="project" size="md">
												<Folder size={11} />
												<span>{pName}</span>
											</Badge>
										</button>
										<button
											class="btn-detach-project"
											title={`Detach project "${pName}" from this idea`}
											onclick={() => handleDetachProject(pName)}
										>
											<X size={10} />
										</button>
									</span>
								{/each}
							</div>
						</div>

						<!-- Action Controls -->
						<div class="doc-control-bar">
							<!-- Status Dropdown -->
							<select
								class="doc-status-dropdown status-style-{activeIdea.status || 'backlog'}"
								value={activeIdea.status || 'backlog'}
								onchange={(e) => onUpdateStatus(activeIdea.id, e.currentTarget.value as IdeaStatus)}
								title="Change Idea Status"
							>
								<option value="backlog">Backlog</option>
								<option value="todo">To Do</option>
								<option value="in_progress">In Progress</option>
								<option value="done">Done</option>
							</select>

							<button
								class="btn-icon"
								title="Locate in Knowledge Graph"
								onclick={() => onLocateInGraph(`idea:${activeIdea.id}`)}
							>
								<ExternalLink size={14} />
							</button>

							<button
								class="btn-icon"
								title="Edit Idea details"
								onclick={() => onEditIdea(activeIdea)}
							>
								<Edit3 size={14} />
							</button>

							<button
								class="btn-icon danger"
								title="Delete Idea"
								onclick={() => onDeleteIdea(activeIdea.id)}
							>
								<Trash2 size={14} />
							</button>
						</div>
					</div>

					<!-- Tags & Creation Timestamp -->
					<div class="meta-header-bottom">
						<div class="doc-tags-wrap">
							{#each activeIdea.tags as tag}
								<span class="badge badge-tag badge-sm tag-bubble">
									#{tag}
									<button
										class="tag-del-btn"
										title="Remove tag"
										onclick={() => handleRemoveTagFromActiveIdea(tag)}
									>
										<X size={10} />
									</button>
								</span>
							{/each}

							{#if !isAddingTag}
								<button
									class="btn-tag-adder"
									onclick={() => (isAddingTag = true)}
									title="Add tag"
								>
									<Plus size={11} />
									<span>tag</span>
								</button>
							{:else}
								<div class="inline-tag-form">
									<input
										type="text"
										placeholder="new tag..."
										bind:value={newTagInput}
										onkeydown={(e) => e.key === 'Enter' && (e.preventDefault(), handleAddTagToActiveIdea())}
										class="inline-tag-text"
									/>
									<button class="btn btn-primary btn-xs" onclick={handleAddTagToActiveIdea}>
										<Check size={11} />
									</button>
									<button class="btn btn-ghost btn-xs" onclick={() => (isAddingTag = false)}>
										<X size={11} />
									</button>
								</div>
							{/if}
						</div>

						<div class="doc-created-pill">
							<Clock size={11} />
							<span>Captured {formatFullDate(activeIdea.created_at)}</span>
						</div>
					</div>
				</header>

				<!-- 2. Core Hypothesis / Thesis Document Heading -->
				<section class="doc-thesis-headline">
					<div class="headline-tag">
						<Lightbulb size={13} />
						<span>CORE CONCEPT</span>
					</div>
					<h1 class="headline-text">{activeIdea.content}</h1>
				</section>

				<!-- 3. The Continuous Running Document / Log -->
				<section class="running-log-flow">
					<!-- Timeline Granularity / Zoom Control Bar -->
					<div class="log-flow-header">
						<div class="log-title-group">
							<BookOpen size={15} class="text-entry" />
							<h3 class="log-flow-title">Running Journal & Evolution</h3>
							<span class="log-counter-tag">{activeIdea.entries?.length || 0} logs</span>
						</div>

						<!-- Timeline Zoom / Granularity Switcher -->
						<div class="granularity-toolbar">
							<span class="granularity-label">
								<SlidersHorizontal size={11} />
								<span>Scale:</span>
							</span>
							<div class="granularity-btn-group">
								<button
									class="gran-tab {timelineGranularity === 'raw' ? 'active' : ''}"
									onclick={() => setGranularity('raw')}
									title="View exact individual entries"
								>
									Raw
								</button>
								<button
									class="gran-tab {timelineGranularity === 'hour' ? 'active' : ''}"
									onclick={() => setGranularity('hour')}
									title="Concatenate entries by hour"
								>
									1h
								</button>
								<button
									class="gran-tab {timelineGranularity === 'day' ? 'active' : ''}"
									onclick={() => setGranularity('day')}
									title="Concatenate entries by day"
								>
									Day
								</button>
								<button
									class="gran-tab {timelineGranularity === 'week' ? 'active' : ''}"
									onclick={() => setGranularity('week')}
									title="Concatenate entries by week"
								>
									Week
								</button>
								<button
									class="gran-tab {timelineGranularity === 'all' ? 'active' : ''}"
									onclick={() => setGranularity('all')}
									title="Concatenate all entries into full continuous document"
								>
									Full Doc
								</button>
							</div>
						</div>
					</div>

					{#if timelineGranularity !== 'raw' && journalBlocks.length > 0}
						<div class="granularity-summary-banner">
							<span>
								Scaled to <strong>{timelineGranularity.toUpperCase()}</strong>: {activeIdea.entries?.length || 0} logs combined into {journalBlocks.length} running block{journalBlocks.length === 1 ? '' : 's'}. Edit directly or switch back to Raw.
							</span>
						</div>
					{/if}

					<!-- The Continuous Document Timeline Gutter + Paragraphs -->
					<div class="document-stream-gutter">
						<!-- Initial Seed Entry (Idea capture point) -->
						<article class="doc-log-row seed-row">
							<div class="gutter-col">
								<div class="gutter-stamp">
									<span class="stamp-time">{activeIdeaSeedStamp.time || '00:00'}</span>
									<span class="stamp-date">{activeIdeaSeedStamp.date}</span>
								</div>
								<div class="gutter-node seed-node"></div>
							</div>

							<div class="content-col">
								<div class="doc-entry-bubble seed-bubble">
									<div class="entry-header-info">
										<span class="entry-label seed-label">Idea Inception</span>
									</div>
									<p class="entry-paragraph">
										Idea initialized in area <strong>{activeIdea.area}</strong>{#if attachedProjects.length > 0} with project{attachedProjects.length > 1 ? 's' : ''} <strong>{attachedProjects.join(', ')}</strong>{/if}.
									</p>
								</div>
							</div>
						</article>

						<!-- Dynamic Scaled / Grouped Blocks -->
						{#each journalBlocks as block (block.key)}
							<article class="doc-log-row">
								<!-- Gutter with Sidebar Timestamp -->
								<div class="gutter-col">
									<div class="gutter-stamp">
										<span class="stamp-time">{block.timestampLabel.primary}</span>
										<span class="stamp-date">{block.timestampLabel.secondary}</span>
										{#if block.count > 1}
											<span class="merged-count-badge">{block.count} notes</span>
										{/if}
									</div>
									<div class="gutter-node"></div>
								</div>

								<!-- Content Column: Read View OR Vim-Style Block Editor -->
								<div class="content-col">
									{#if editingBlockKey === block.key}
										<!-- Inline Block Editor (Vim-Style) -->
										<div class="vim-block-editor">
											<div class="editor-top-bar">
												<div class="editor-mode-indicator">
													<span class="vim-mode-pill">-- EDIT --</span>
													<span class="editor-block-info">
														Editing {block.isSingle ? 'Entry' : `Block (${block.count} merged notes)`}
													</span>
												</div>

												<div class="editor-hints">
													<kbd>⌘↵</kbd> save • <kbd>Esc</kbd> cancel
												</div>
											</div>

											<textarea
												bind:value={editingBlockContent}
												onkeydown={(e) => handleBlockEditorKeyDown(e, block)}
												rows={Math.max(4, block.content.split('\n').length + 2)}
												class="vim-textarea"
											></textarea>

											<div class="editor-bottom-bar">
												<span class="editor-note">
													{#if !block.isSingle}
														Saving will consolidate these {block.count} entries into one updated log.
													{:else}
														Updates this entry directly.
													{/if}
												</span>

												<div class="editor-actions">
													<button
														class="btn btn-secondary btn-xs"
														onclick={cancelEditBlock}
													>
														Cancel
													</button>
													<button
														class="btn btn-primary btn-xs"
														onclick={() => saveEditBlock(block)}
														disabled={isSavingBlock || !editingBlockContent.trim()}
													>
														<Save size={12} />
														<span>{isSavingBlock ? 'Saving...' : 'Save Block'}</span>
													</button>
												</div>
											</div>
										</div>
									{:else}
										<!-- Normal Bubble View with Hover Action Buttons -->
										<!-- svelte-ignore a11y_no_static_element_interactions -->
										<div
											class="doc-entry-bubble"
											ondblclick={() => startEditBlock(block)}
										>
											<div class="entry-hover-actions">
												<button
													class="btn-entry-action"
													title="Edit block (or double click)"
													onclick={() => startEditBlock(block)}
												>
													<Edit3 size={12} />
												</button>

												{#if block.isSingle}
													<button
														class="btn-entry-action danger"
														title="Delete entry"
														onclick={() => onDeleteEntry(activeIdea.id, block.entryIds[0])}
													>
														<Trash2 size={12} />
													</button>
												{/if}
											</div>

											<div class="entry-body-text">
												<p class="entry-paragraph">{block.content}</p>
											</div>
										</div>
									{/if}
								</div>
							</article>
						{/each}

						<!-- Inline Prompt / Neovim Quick Append Bar -->
						<div class="doc-log-row append-row">
							<div class="gutter-col">
								<div class="gutter-stamp current">
									<span class="stamp-time">Now</span>
									<span class="stamp-date">Append</span>
								</div>
								<div class="gutter-node active-node"></div>
							</div>

							<div class="content-col">
								<div class="neovim-append-card">
									<div class="append-prompt-header">
										<span class="prompt-symbol">❯</span>
										<span class="prompt-label">Append note to running doc</span>
										<span class="prompt-shortcut"><kbd>⌘</kbd>+<kbd>↵</kbd></span>
									</div>

									<textarea
										bind:this={appendInputEl}
										bind:value={docAppendContent}
										onkeydown={handleAppendKeyDown}
										placeholder="Write research finding, test result, link, paper note, command output..."
										rows={3}
										class="append-textarea font-doc"
									></textarea>

									<div class="append-footer-bar">
										<span class="append-hint">
											Appends timestamped entry to the knowledge graph
										</span>

										<button
											class="btn btn-primary btn-sm btn-append-submit"
											onclick={submitDocEntry}
											disabled={isSubmittingEntry || !docAppendContent.trim()}
										>
											<Send size={12} />
											<span>{isSubmittingEntry ? 'Appending...' : 'Append Entry'}</span>
										</button>
									</div>
								</div>
							</div>
						</div>
					</div>
				</section>

				<!-- 4. Connected Project Tasks (One-to-Many Project support) -->
				{#if attachedProjects.length > 0}
					<section class="doc-tasks-box">
						<div class="tasks-box-header">
							<div class="tasks-title-group">
								<CheckSquare size={15} class="text-project" />
								<h4 class="tasks-title">Emerging Project Tasks ({activeProjectTasks.length})</h4>
							</div>
							
							<!-- Project Tabs if multiple projects attached -->
							{#if attachedProjects.length > 1}
								<div class="project-tabs-strip">
									{#each attachedProjects as pName}
										<button
											class="proj-task-tab {activeTaskProjectTab === pName ? 'active' : ''}"
											onclick={() => (activeTaskProjectTab = pName)}
										>
											<Folder size={11} />
											<span>{pName}</span>
										</button>
									{/each}
								</div>
							{:else}
								<span class="tasks-subtitle">Project <strong>{attachedProjects[0]}</strong></span>
							{/if}
						</div>

						<div class="tasks-interactive-list">
							<!-- Tasks Rows -->
							{#if activeProjectTasks.length === 0}
								<div class="no-tasks-placeholder">
									No tasks assigned yet for project "{activeTaskProjectTab || attachedProjects[0]}". Press <strong>⌘+I</strong> to add a task.
								</div>
							{:else}
								<div class="tasks-items-stack">
									{#each activeProjectTasks as task (task.id)}
										<div class="task-item-row status-{task.status}">
											<button
												class="btn-task-toggle {task.status === 'done' ? 'done' : ''}"
												onclick={() => onUpdateTaskStatus(task.id, task.status === 'done' ? 'todo' : 'done')}
												title="Toggle status"
											>
												{#if task.status === 'done'}
													<CheckCircle2 size={15} class="text-success" />
												{:else if task.status === 'in_progress'}
													<Zap size={15} class="text-primary" />
												{:else}
													<CircleDot size={15} class="text-muted" />
												{/if}
											</button>

											<span class="task-name {task.status === 'done' ? 'strike' : ''}">
												{task.title}
											</span>

											<span class="task-badge-status badge-st-{task.status}">
												{task.status.replace('_', ' ')}
											</span>
										</div>
									{/each}
								</div>
							{/if}
						</div>
					</section>
				{/if}
			</div>
		{/if}
	</main>
</div>

<style>
	.ideas-doc-container {
		width: 100%;
		height: 100%;
		display: flex;
		background: var(--bg-canvas);
		overflow: hidden;
	}

	/* ========================================== */
	/* Left Pane (Idea Stream)                    */
	/* ========================================== */
	.ideas-sidebar {
		width: 350px;
		height: 100%;
		background: var(--bg-sidebar);
		border-right: 1px solid var(--border-subtle);
		display: flex;
		flex-direction: column;
		flex-shrink: 0;
	}

	.sidebar-header {
		padding: 16px;
		display: flex;
		align-items: center;
		justify-content: space-between;
		border-bottom: 1px solid var(--border-subtle);
		background: var(--bg-surface-elevated);
	}

	.header-title-box {
		display: flex;
		flex-direction: column;
	}

	.title-row {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.sidebar-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.stream-counter {
		background: rgba(56, 189, 248, 0.15);
		color: var(--primary);
		padding: 1px 7px;
		border-radius: var(--radius-full);
		font-size: 11px;
		font-weight: 700;
		font-family: var(--font-mono);
	}

	.sidebar-subtext {
		font-size: 11px;
		color: var(--text-muted);
		margin-top: 2px;
	}

	.sidebar-filter-bar {
		padding: 10px 14px;
		display: flex;
		flex-direction: column;
		gap: 8px;
		border-bottom: 1px solid var(--border-subtle);
		background: var(--bg-surface);
	}

	.area-pill-track {
		display: flex;
		align-items: center;
		gap: 5px;
		overflow-x: auto;
		padding-bottom: 2px;
	}

	.area-chip {
		padding: 3px 9px;
		border-radius: var(--radius-full);
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		color: var(--text-secondary);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		white-space: nowrap;
		transition: all var(--transition-fast);
		text-transform: capitalize;
	}

	.area-chip:hover {
		background: var(--bg-surface-elevated);
		color: var(--text-primary);
	}

	.area-chip.active {
		background: rgba(56, 189, 248, 0.15);
		border-color: rgba(56, 189, 248, 0.4);
		color: var(--primary);
	}

	.status-chip-row {
		display: flex;
		align-items: center;
		gap: 2px;
		background: var(--bg-canvas);
		padding: 2px;
		border-radius: var(--radius-md);
		border: 1px solid var(--border-subtle);
	}

	.status-chip {
		flex: 1;
		padding: 3px 4px;
		border-radius: var(--radius-sm);
		background: transparent;
		border: none;
		color: var(--text-muted);
		font-family: var(--font-sans);
		font-size: 10px;
		font-weight: 600;
		cursor: pointer;
		text-align: center;
		transition: all var(--transition-fast);
	}

	.status-chip.active {
		background: var(--bg-surface-elevated);
		color: var(--text-primary);
		box-shadow: var(--shadow-sm);
	}

	.status-chip.chip-backlog.active { color: var(--status-backlog); }
	.status-chip.chip-todo.active { color: var(--status-todo); }
	.status-chip.chip-in_progress.active { color: var(--status-in_progress); }
	.status-chip.chip-done.active { color: var(--status-done); }

	.ideas-stream-list {
		flex: 1;
		overflow-y: auto;
		padding: 8px;
		display: flex;
		flex-direction: column;
		gap: 6px;
	}

	.empty-stream-box {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 40px 16px;
		text-align: center;
		color: var(--text-muted);
	}

	.empty-icon {
		margin-bottom: 8px;
	}

	.empty-msg {
		font-size: 13px;
		font-weight: 600;
	}

	.empty-cmd-hint {
		font-size: 11px;
		color: var(--text-muted);
		display: flex;
		align-items: center;
		gap: 3px;
	}

	.empty-cmd-hint kbd {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 1px 4px;
		font-family: var(--font-mono);
		font-size: 10px;
	}

	.stream-item {
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 10px 12px;
		display: flex;
		flex-direction: column;
		gap: 6px;
		cursor: pointer;
		transition: all var(--transition-fast);
		border-left: 3px solid transparent;
	}

	.stream-item:hover {
		background: var(--bg-surface-elevated);
		border-color: var(--border-medium);
	}

	.stream-item.selected {
		background: rgba(56, 189, 248, 0.08);
		border-color: rgba(56, 189, 248, 0.35);
		box-shadow: 0 0 16px rgba(56, 189, 248, 0.1);
	}

	.stream-item.status-backlog { border-left-color: var(--status-backlog); }
	.stream-item.status-todo { border-left-color: var(--status-todo); }
	.stream-item.status-in_progress { border-left-color: var(--status-in_progress); }
	.stream-item.status-done { border-left-color: var(--status-done); }

	.item-meta-top {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.item-tags-badges {
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.pill-badge {
		font-size: 9.5px;
		font-weight: 700;
		padding: 1px 5px;
		border-radius: var(--radius-sm);
		text-transform: capitalize;
	}
	.pill-area {
		background: var(--node-area-bg);
		color: var(--node-area);
		border: 1px solid var(--node-area-border);
	}
	.pill-project {
		background: var(--node-project-bg);
		color: var(--node-project);
		border: 1px solid var(--node-project-border);
	}
	.pill-more {
		background: var(--bg-surface-elevated);
		color: var(--text-muted);
		border: 1px solid var(--border-subtle);
	}

	.item-date {
		font-size: 10px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.item-concept {
		font-size: 12.5px;
		font-weight: 600;
		color: var(--text-primary);
		line-height: 1.35;
		display: -webkit-box;
		-webkit-line-clamp: 2;
		line-clamp: 2;
		-webkit-box-orient: vertical;
		overflow: hidden;
	}

	.item-meta-bottom {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding-top: 3px;
	}

	.entry-count-tag {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: 10.5px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.status-dot {
		width: 6px;
		height: 6px;
		border-radius: var(--radius-full);
	}
	.dot-backlog { background: var(--status-backlog); }
	.dot-todo { background: var(--status-todo); }
	.dot-in_progress { background: var(--status-in_progress); }
	.dot-done { background: var(--status-done); }

	/* ========================================== */
	/* Right Pane (The Continuous Running Doc)    */
	/* ========================================== */
	.running-doc-pane {
		flex: 1;
		height: 100%;
		background: #090d16;
		overflow-y: auto;
		position: relative;
	}

	.doc-empty-state {
		height: 100%;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 40px;
		text-align: center;
		gap: 12px;
	}

	.empty-doc-icon {
		color: var(--text-muted);
		margin-bottom: 6px;
	}

	.doc-empty-state h3 {
		font-size: 18px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.doc-empty-state p {
		font-size: 13px;
		color: var(--text-secondary);
		max-width: 400px;
		margin-bottom: 8px;
	}

	.doc-viewport {
		max-width: 900px;
		margin: 0 auto;
		padding: 24px 36px 64px 36px;
		display: flex;
		flex-direction: column;
		gap: 28px;
	}

	/* Document Header */
	.doc-meta-header {
		display: flex;
		flex-direction: column;
		gap: 12px;
		padding-bottom: 16px;
		border-bottom: 1px solid var(--border-subtle);
	}

	.meta-header-top {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
	}

	.doc-breadcrumbs {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 8px;
	}

	.crumb-separator {
		color: var(--text-muted);
		font-weight: 600;
	}

	.area-btn-clickable {
		background: transparent;
		border: none;
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 0;
	}
	.area-btn-clickable:hover :global(.badge-area) {
		filter: brightness(1.2);
		box-shadow: 0 0 10px rgba(16, 185, 129, 0.3);
	}

	.crumb-edit-icon {
		margin-left: 2px;
		opacity: 0.6;
	}

	.proj-btn-inline {
		background: transparent;
		border: none;
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 0;
	}

	.attached-projects-row {
		display: flex;
		align-items: center;
		flex-wrap: wrap;
		gap: 6px;
	}

	.project-badge-wrap {
		display: inline-flex;
		align-items: center;
		gap: 2px;
		background: var(--node-project-bg);
		border: 1px solid var(--node-project-border);
		border-radius: var(--radius-full);
		padding-right: 6px;
	}

	.btn-detach-project {
		background: transparent;
		border: none;
		color: var(--node-project);
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 1px;
		opacity: 0.7;
		transition: opacity var(--transition-fast);
	}
	.btn-detach-project:hover {
		opacity: 1;
		color: var(--danger);
	}

	.btn-attach-project {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		padding: 3px 8px;
		background: var(--bg-surface-elevated);
		border: 1px dashed var(--border-medium);
		border-radius: var(--radius-md);
		color: var(--text-muted);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
	}
	.btn-attach-project:hover {
		border-color: var(--node-project);
		color: var(--node-project);
	}

	.inline-attach-popover {
		display: flex;
		align-items: center;
		gap: 4px;
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-full);
		padding: 2px 6px 2px 8px;
	}

	.attach-project-input {
		background: transparent;
		border: none;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 11px;
		outline: none;
		width: 120px;
	}

	.doc-control-bar {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.doc-status-dropdown {
		background: var(--bg-surface);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-md);
		padding: 5px 10px;
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 700;
		text-transform: uppercase;
		cursor: pointer;
		outline: none;
	}
	.doc-status-dropdown.status-style-backlog { color: var(--status-backlog); }
	.doc-status-dropdown.status-style-todo { color: var(--status-todo); }
	.doc-status-dropdown.status-style-in_progress { color: var(--status-in_progress); }
	.doc-status-dropdown.status-style-done { color: var(--status-done); }

	.meta-header-bottom {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 16px;
	}

	.doc-tags-wrap {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 6px;
	}

	.tag-bubble {
		display: inline-flex;
		align-items: center;
		gap: 4px;
	}

	.tag-del-btn {
		background: transparent;
		border: none;
		color: inherit;
		cursor: pointer;
		padding: 0;
		display: flex;
		align-items: center;
		opacity: 0.7;
	}
	.tag-del-btn:hover {
		opacity: 1;
	}

	.btn-tag-adder {
		display: inline-flex;
		align-items: center;
		gap: 3px;
		background: transparent;
		border: 1px dashed var(--border-medium);
		border-radius: var(--radius-full);
		padding: 2px 8px;
		color: var(--text-muted);
		font-size: 11px;
		cursor: pointer;
		transition: all var(--transition-fast);
	}
	.btn-tag-adder:hover {
		color: var(--text-primary);
		border-color: var(--border-focus);
	}

	.inline-tag-form {
		display: flex;
		align-items: center;
		gap: 3px;
	}

	.inline-tag-text {
		background: var(--bg-input);
		border: 1px solid var(--border-focus);
		border-radius: var(--radius-full);
		padding: 2px 8px;
		font-size: 11px;
		color: var(--text-primary);
		outline: none;
		width: 85px;
	}

	.doc-created-pill {
		display: flex;
		align-items: center;
		gap: 5px;
		font-size: 11px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	/* Thesis Section */
	.doc-thesis-headline {
		background: #0d1322;
		border: 1px solid var(--border-subtle);
		border-left: 4px solid var(--node-idea);
		border-radius: var(--radius-lg);
		padding: 20px 24px;
		box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
	}

	.headline-tag {
		display: inline-flex;
		align-items: center;
		gap: 6px;
		color: var(--node-idea);
		font-size: 10.5px;
		font-weight: 700;
		letter-spacing: 0.08em;
		text-transform: uppercase;
		margin-bottom: 8px;
	}

	.headline-text {
		font-size: 19px;
		font-weight: 700;
		color: var(--text-primary);
		line-height: 1.45;
		letter-spacing: -0.01em;
	}

	/* Continuous Running Log Flow */
	.running-log-flow {
		display: flex;
		flex-direction: column;
		gap: 16px;
	}

	.log-flow-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding-bottom: 10px;
		border-bottom: 1px solid var(--border-subtle);
		gap: 12px;
		flex-wrap: wrap;
	}

	.log-title-group {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.log-flow-title {
		font-size: 14px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.log-counter-tag {
		background: var(--bg-surface-elevated);
		color: var(--node-entry);
		font-size: 11px;
		font-weight: 700;
		font-family: var(--font-mono);
		padding: 1px 7px;
		border-radius: var(--radius-full);
	}

	.granularity-toolbar {
		display: flex;
		align-items: center;
		gap: 8px;
		background: #0c1322;
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 3px 6px;
	}

	.granularity-label {
		display: flex;
		align-items: center;
		gap: 4px;
		font-size: 10.5px;
		font-weight: 700;
		color: var(--text-muted);
		text-transform: uppercase;
		letter-spacing: 0.05em;
		padding-left: 4px;
	}

	.granularity-btn-group {
		display: flex;
		align-items: center;
		gap: 2px;
	}

	.gran-tab {
		background: transparent;
		border: 1px solid transparent;
		color: var(--text-muted);
		font-family: var(--font-mono);
		font-size: 10.5px;
		font-weight: 600;
		padding: 3px 8px;
		border-radius: var(--radius-sm);
		cursor: pointer;
		transition: all var(--transition-fast);
	}

	.gran-tab:hover {
		color: var(--text-primary);
		background: var(--bg-surface-elevated);
	}

	.gran-tab.active {
		background: var(--bg-surface-elevated);
		border-color: rgba(56, 189, 248, 0.4);
		color: var(--primary);
		font-weight: 700;
	}

	.granularity-summary-banner {
		background: rgba(56, 189, 248, 0.06);
		border: 1px solid rgba(56, 189, 248, 0.2);
		border-radius: var(--radius-md);
		padding: 8px 14px;
		font-size: 11.5px;
		color: var(--text-secondary);
	}

	/* Gutter + Stream */
	.document-stream-gutter {
		display: flex;
		flex-direction: column;
		gap: 0;
		position: relative;
	}

	.doc-log-row {
		display: grid;
		grid-template-columns: 110px 1fr;
		gap: 20px;
		position: relative;
		min-height: 48px;
	}

	/* The Gutter Line and Timestamp Sidebar */
	.gutter-col {
		display: flex;
		justify-content: flex-end;
		position: relative;
		padding-right: 18px;
		padding-top: 4px;
	}

	/* Continuous Vertical Line down the margin */
	.gutter-col::after {
		content: '';
		position: absolute;
		right: 0;
		top: 10px;
		bottom: -10px;
		width: 2px;
		background: #1e293b;
	}

	.doc-log-row:last-child .gutter-col::after {
		display: none;
	}

	.gutter-stamp {
		display: flex;
		flex-direction: column;
		align-items: flex-end;
		font-family: var(--font-mono);
		user-select: none;
	}

	.stamp-time {
		font-size: 11px;
		font-weight: 600;
		color: var(--text-secondary);
		line-height: 1.2;
	}

	.stamp-date {
		font-size: 9.5px;
		color: var(--text-muted);
		text-transform: uppercase;
	}

	.merged-count-badge {
		font-size: 9px;
		font-weight: 700;
		background: var(--bg-surface-elevated);
		color: var(--node-entry);
		padding: 1px 4px;
		border-radius: var(--radius-sm);
		margin-top: 2px;
	}

	.gutter-stamp.current .stamp-time {
		color: var(--primary);
	}
	.gutter-stamp.current .stamp-date {
		color: var(--primary);
		font-weight: 700;
	}

	.gutter-node {
		position: absolute;
		right: -4px;
		top: 8px;
		width: 10px;
		height: 10px;
		border-radius: var(--radius-full);
		background: #0f172a;
		border: 2px solid var(--node-entry);
		z-index: 2;
	}

	.gutter-node.seed-node {
		border-color: var(--node-idea);
	}

	.gutter-node.active-node {
		border-color: var(--primary);
		background: var(--primary);
		box-shadow: 0 0 10px var(--primary);
	}

	/* Content Column */
	.content-col {
		padding-bottom: 20px;
		min-width: 0;
	}

	.doc-entry-bubble {
		background: #0f172a;
		border: 1px solid #1e293b;
		border-radius: var(--radius-md);
		padding: 14px 16px;
		position: relative;
		transition: all var(--transition-fast);
	}

	.doc-entry-bubble:hover {
		border-color: var(--border-medium);
		background: #131c33;
	}

	.doc-entry-bubble.seed-bubble {
		background: rgba(56, 189, 248, 0.04);
		border-color: rgba(56, 189, 248, 0.2);
	}

	.entry-header-info {
		display: flex;
		align-items: center;
		margin-bottom: 4px;
	}

	.entry-label {
		font-size: 10px;
		font-weight: 700;
		text-transform: uppercase;
		letter-spacing: 0.06em;
	}
	.seed-label {
		color: var(--node-idea);
	}

	.entry-paragraph {
		font-size: 13.5px;
		color: #e2e8f0;
		line-height: 1.6;
		white-space: pre-wrap;
		word-break: break-word;
	}

	.entry-hover-actions {
		position: absolute;
		top: 8px;
		right: 8px;
		opacity: 0;
		display: flex;
		align-items: center;
		gap: 4px;
		transition: opacity var(--transition-fast);
	}

	.doc-entry-bubble:hover .entry-hover-actions {
		opacity: 1;
	}

	.btn-entry-action {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		color: var(--text-muted);
		cursor: pointer;
		padding: 4px 6px;
		border-radius: var(--radius-sm);
		display: flex;
		align-items: center;
		transition: all var(--transition-fast);
	}
	.btn-entry-action:hover {
		color: var(--text-primary);
		border-color: var(--border-medium);
	}
	.btn-entry-action.danger:hover {
		color: var(--danger);
		background: var(--danger-bg);
		border-color: var(--danger-border);
	}

	/* Vim-Style Block Editor */
	.vim-block-editor {
		background: #0b1120;
		border: 1px solid var(--primary);
		border-radius: var(--radius-md);
		padding: 12px 14px;
		display: flex;
		flex-direction: column;
		gap: 10px;
		box-shadow: 0 0 16px rgba(56, 189, 248, 0.2);
	}

	.editor-top-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.editor-mode-indicator {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.vim-mode-pill {
		font-family: var(--font-mono);
		font-size: 10px;
		font-weight: 800;
		background: var(--primary);
		color: #090d16;
		padding: 2px 6px;
		border-radius: var(--radius-sm);
		letter-spacing: 0.05em;
	}

	.editor-block-info {
		font-size: 11px;
		color: var(--text-muted);
	}

	.editor-hints {
		font-size: 10.5px;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}
	.editor-hints kbd {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 1px 4px;
	}

	.vim-textarea {
		background: #080d18;
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 10px 12px;
		color: var(--text-primary);
		font-family: var(--font-mono);
		font-size: 13px;
		line-height: 1.55;
		resize: vertical;
		outline: none;
		min-height: 90px;
	}
	.vim-textarea:focus {
		border-color: var(--border-focus);
	}

	.editor-bottom-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.editor-note {
		font-size: 11px;
		color: var(--text-muted);
	}

	.editor-actions {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	/* Neovim Append Prompt Box */
	.neovim-append-card {
		background: #0c1322;
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-lg);
		padding: 14px 16px;
		display: flex;
		flex-direction: column;
		gap: 10px;
		box-shadow: 0 4px 20px rgba(0, 0, 0, 0.4);
	}

	.append-prompt-header {
		display: flex;
		align-items: center;
		gap: 8px;
		color: var(--primary);
	}

	.prompt-symbol {
		font-family: var(--font-mono);
		font-size: 14px;
		font-weight: 700;
	}

	.prompt-label {
		font-size: 11.5px;
		font-weight: 700;
		color: var(--text-secondary);
		letter-spacing: 0.02em;
	}

	.prompt-shortcut {
		margin-left: auto;
		font-size: 10px;
		color: var(--text-muted);
	}
	.prompt-shortcut kbd {
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 1px 4px;
		font-family: var(--font-mono);
	}

	.append-textarea {
		background: #080d18;
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 10px 12px;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 13px;
		line-height: 1.55;
		resize: vertical;
		outline: none;
		min-height: 70px;
		transition: border-color var(--transition-fast);
	}

	.append-textarea:focus {
		border-color: var(--border-focus);
	}

	.append-footer-bar {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}

	.append-hint {
		font-size: 11px;
		color: var(--text-muted);
	}

	.btn-append-submit {
		padding: 6px 14px;
	}

	/* Tasks Box */
	.doc-tasks-box {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 18px 20px;
		display: flex;
		flex-direction: column;
		gap: 14px;
	}

	.tasks-box-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		flex-wrap: wrap;
		gap: 10px;
	}

	.tasks-title-group {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.tasks-title {
		font-size: 13.5px;
		font-weight: 700;
		color: var(--text-primary);
	}

	.tasks-subtitle {
		font-size: 11.5px;
		color: var(--text-muted);
	}

	.project-tabs-strip {
		display: flex;
		align-items: center;
		gap: 4px;
		background: var(--bg-canvas);
		padding: 2px;
		border-radius: var(--radius-md);
		border: 1px solid var(--border-subtle);
	}

	.proj-task-tab {
		display: flex;
		align-items: center;
		gap: 5px;
		padding: 3px 8px;
		border-radius: var(--radius-sm);
		background: transparent;
		border: none;
		color: var(--text-muted);
		font-family: var(--font-sans);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
		text-transform: capitalize;
	}

	.proj-task-tab:hover {
		color: var(--text-primary);
	}

	.proj-task-tab.active {
		background: var(--bg-surface-elevated);
		color: var(--node-project);
		box-shadow: var(--shadow-sm);
	}

	.tasks-interactive-list {
		display: flex;
		flex-direction: column;
		gap: 10px;
	}

	.task-add-bar {
		display: flex;
		align-items: center;
		gap: 8px;
	}

	.task-text-input {
		flex: 1;
		background: var(--bg-input);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-md);
		padding: 7px 12px;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 12px;
		outline: none;
	}
	.task-text-input:focus {
		border-color: var(--border-focus);
	}

	.tasks-items-stack {
		display: flex;
		flex-direction: column;
		gap: 4px;
	}

	.no-tasks-placeholder {
		font-size: 12px;
		color: var(--text-muted);
		font-style: italic;
		padding: 4px 0;
	}

	.task-item-row {
		display: flex;
		align-items: center;
		gap: 10px;
		padding: 7px 10px;
		border-radius: var(--radius-md);
		background: var(--bg-canvas);
		border: 1px solid var(--border-subtle);
		transition: all var(--transition-fast);
	}

	.task-item-row:hover {
		background: var(--bg-surface-elevated);
		border-color: var(--border-medium);
	}

	.btn-task-toggle {
		background: transparent;
		border: none;
		cursor: pointer;
		display: flex;
		align-items: center;
		padding: 0;
	}

	.task-name {
		flex: 1;
		font-size: 12.5px;
		color: var(--text-primary);
		line-height: 1.35;
	}
	.task-name.strike {
		text-decoration: line-through;
		color: var(--text-muted);
	}

	.task-badge-status {
		font-size: 9.5px;
		font-weight: 700;
		text-transform: uppercase;
		padding: 2px 6px;
		border-radius: var(--radius-sm);
	}

	.badge-st-backlog { background: var(--status-backlog-bg); color: var(--status-backlog); }
	.badge-st-todo { background: var(--status-todo-bg); color: var(--status-todo); }
	.badge-st-in_progress { background: var(--status-in_progress-bg); color: var(--status-in_progress); }
	.badge-st-done { background: var(--status-done-bg); color: var(--status-done); }

	.text-entry { color: var(--node-entry); }
	.text-project { color: var(--node-project); }
	.text-success { color: var(--success); }
	.text-muted { color: var(--text-muted); }
	.mt-2 { margin-top: 8px; }
	.font-doc { font-family: var(--font-sans); }
</style>
