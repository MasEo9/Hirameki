<script lang="ts">
	import { onMount } from 'svelte';
	import { appState, type AppView } from '$lib/stores/app.svelte';
	import { 
		Search, 
		Network, 
		Kanban, 
		Lightbulb, 
		Database, 
		Plus, 
		Sparkles, 
		Trash2, 
		CheckCircle2, 
		Folder, 
		CheckSquare,
		Zap,
		ArrowRight,
		X,
		SlidersHorizontal,
		Command
	} from 'lucide-svelte';

	let query = $state('');
	let selectedIndex = $state(0);
	let inputEl = $state<HTMLInputElement | null>(null);

	interface CommandItem {
		id: string;
		title: string;
		subtitle?: string;
		category: 'Quick Actions' | 'Navigation' | 'Ideas' | 'Tasks' | 'Projects';
		icon: any;
		action: () => void;
	}

	const baseCommands: CommandItem[] = [
		{
			id: 'action-new-idea',
			title: 'Capture New Idea',
			subtitle: 'Create a raw concept anchored to an Area',
			category: 'Quick Actions',
			icon: Lightbulb,
			action: () => { close(); appState.openNewIdeaModal(); }
		},
		{
			id: 'action-new-project',
			title: 'Create New Project',
			subtitle: 'Create a formal project node with area & tags',
			category: 'Quick Actions',
			icon: Folder,
			action: () => { close(); appState.openNewProjectModal(); }
		},
		{
			id: 'action-new-task',
			title: 'Create New Task',
			subtitle: 'Add an actionable task connected to a project',
			category: 'Quick Actions',
			icon: CheckSquare,
			action: () => { close(); appState.openNewTaskModal(); }
		},
		{
			id: 'nav-ideas',
			title: 'Go to Ideas Matrix',
			subtitle: 'Idea research journal & running doc logs',
			category: 'Navigation',
			icon: Lightbulb,
			action: () => { appState.setActiveView('ideas'); close(); }
		},
		{
			id: 'nav-kanban',
			title: 'Go to Task Board',
			subtitle: 'Task swimlanes & Project status board',
			category: 'Navigation',
			icon: Kanban,
			action: () => { appState.setActiveView('kanban'); close(); }
		},
		{
			id: 'nav-graph',
			title: 'Go to Graph Canvas',
			subtitle: 'Interactive force-directed knowledge visualizer',
			category: 'Navigation',
			icon: Network,
			action: () => { appState.setActiveView('graph'); close(); }
		},
		{
			id: 'nav-system',
			title: 'Go to System & Database',
			subtitle: 'Neo4j connection & project maintenance tools',
			category: 'Navigation',
			icon: Database,
			action: () => { appState.setActiveView('system'); close(); }
		},
		{
			id: 'action-seed',
			title: 'Seed Demo Database',
			subtitle: 'Populate sample ideas, tasks, areas, tags',
			category: 'Quick Actions',
			icon: Sparkles,
			action: () => { close(); appState.seedData(); }
		}
	];

	let dynamicCommands = $derived.by(() => {
		const list: CommandItem[] = [...baseCommands];
		const qTrim = query.trim();

		// Smart Prefix Commands: /idea, /project, /task
		if (qTrim.startsWith('/idea ') || qTrim.startsWith('/i ')) {
			const text = qTrim.replace(/^\/(idea|i)\s+/, '').trim();
			if (text) {
				list.unshift({
					id: 'direct-create-idea-prefix',
					title: `Capture Idea: "${text}"`,
					subtitle: 'Save idea directly to graph',
					category: 'Quick Actions',
					icon: Lightbulb,
					action: () => {
						const areaName = appState.metadata.areas[0] || 'hobby';
						appState.saveIdea({ content: text, area: areaName, status: 'backlog' });
						close();
					}
				});
			}
		} else if (qTrim.startsWith('/project ') || qTrim.startsWith('/p ')) {
			const text = qTrim.replace(/^\/(project|p)\s+/, '').trim();
			if (text) {
				list.unshift({
					id: 'direct-create-project-prefix',
					title: `Create Project: "${text}"`,
					subtitle: 'Create formal project in default area',
					category: 'Quick Actions',
					icon: Folder,
					action: () => {
						const areaName = appState.metadata.areas[0] || 'hobby';
						appState.saveProject({ name: text, area: areaName, status: 'backlog' });
						close();
					}
				});
			}
		} else if (qTrim.startsWith('/task ') || qTrim.startsWith('/t ')) {
			const text = qTrim.replace(/^\/(task|t)\s+/, '').trim();
			if (text) {
				const defaultProj = appState.projects[0]?.name || 'general';
				list.unshift({
					id: 'direct-create-task-prefix',
					title: `Create Task: "${text}"`,
					subtitle: `Create task under project "${defaultProj}"`,
					category: 'Quick Actions',
					icon: CheckSquare,
					action: () => {
						appState.saveTask({ title: text, project: defaultProj, status: 'todo' });
						close();
					}
				});
			}
		} else if (qTrim && !qTrim.startsWith('/') && qTrim.length > 2) {
			list.unshift({
				id: 'direct-create-idea',
				title: `Capture idea: "${qTrim}"`,
				subtitle: 'Press Enter to save to your default area immediately',
				category: 'Quick Actions',
				icon: Zap,
				action: () => {
					const areaName = appState.metadata.areas[0] || 'hobby';
					appState.saveIdea({
						content: qTrim,
						area: areaName,
						status: 'backlog'
					});
					close();
				}
			});
		}

		// Add matching ideas
		for (const idea of appState.ideas) {
			list.push({
				id: `idea-${idea.id}`,
				title: idea.content,
				subtitle: `Idea in ${idea.project || 'General'} (${idea.area || 'Domain'})`,
				category: 'Ideas',
				icon: Lightbulb,
				action: () => {
					close();
					appState.locateNodeInGraph(`idea:${idea.id}`);
				}
			});
		}

		// Add matching tasks
		for (const task of appState.tasks) {
			list.push({
				id: `task-${task.id}`,
				title: task.title,
				subtitle: `Task in ${task.project || 'General'} • ${task.status}`,
				category: 'Tasks',
				icon: CheckCircle2,
				action: () => {
					close();
					appState.locateNodeInGraph(`task:${task.id}`);
				}
			});
		}

		// Add matching projects
		for (const proj of appState.projects) {
			list.push({
				id: `proj-${proj.name}`,
				title: proj.name,
				subtitle: `Project in ${proj.area || 'General'} • ${proj.status} • ${proj.tasks_count} tasks`,
				category: 'Projects',
				icon: Folder,
				action: () => {
					close();
					appState.locateNodeInGraph(`project:${proj.name}`);
				}
			});
		}

		return list;
	});

	let filteredCommands = $derived.by(() => {
		const q = query.trim().toLowerCase();
		if (!q) return baseCommands;
		return dynamicCommands.filter(
			(cmd) =>
				cmd.title.toLowerCase().includes(q) ||
				(cmd.subtitle && cmd.subtitle.toLowerCase().includes(q)) ||
				cmd.category.toLowerCase().includes(q)
		).slice(0, 15);
	});

	function close() {
		appState.isCommandPaletteOpen = false;
		query = '';
		selectedIndex = 0;
	}

	function handleKeyDown(e: KeyboardEvent) {
		if (!appState.isCommandPaletteOpen) return;

		if (e.key === 'Escape') {
			e.preventDefault();
			close();
		} else if (e.key === 'ArrowDown') {
			e.preventDefault();
			selectedIndex = (selectedIndex + 1) % Math.max(1, filteredCommands.length);
		} else if (e.key === 'ArrowUp') {
			e.preventDefault();
			selectedIndex =
				(selectedIndex - 1 + filteredCommands.length) % Math.max(1, filteredCommands.length);
		} else if (e.key === 'Enter') {
			e.preventDefault();
			const cmd = filteredCommands[selectedIndex];
			if (cmd) cmd.action();
		}
	}

	$effect(() => {
		if (appState.isCommandPaletteOpen) {
			selectedIndex = 0;
			setTimeout(() => inputEl?.focus(), 50);
		}
	});

	onMount(() => {
		const handleGlobalKeyDown = (e: KeyboardEvent) => {
			const isModifier = e.metaKey || e.ctrlKey;
			const key = e.key.toLowerCase();
			// Supports Cmd+I / Win+I / Ctrl+I as well as Cmd+K
			if (isModifier && (key === 'i' || key === 'k')) {
				e.preventDefault();
				appState.isCommandPaletteOpen = !appState.isCommandPaletteOpen;
			}
		};
		window.addEventListener('keydown', handleGlobalKeyDown);
		return () => window.removeEventListener('keydown', handleGlobalKeyDown);
	});
</script>

<svelte:window onkeydown={handleKeyDown} />

{#if appState.isCommandPaletteOpen}
	<!-- svelte-ignore a11y_click_events_have_key_events -->
	<!-- svelte-ignore a11y_no_static_element_interactions -->
	<div class="palette-backdrop" onclick={close}>
		<div class="palette-modal" onclick={(e) => e.stopPropagation()}>
			<!-- Input Header -->
			<div class="palette-input-wrap">
				<Search size={18} class="search-icon" />
				<input
					bind:this={inputEl}
					type="text"
					bind:value={query}
					placeholder="Type a command, search nodes, or write an idea..."
					class="palette-input"
				/>
				<div class="input-actions">
					<button class="close-btn" onclick={close}>
						<kbd>ESC</kbd>
					</button>
				</div>
			</div>

			<!-- Quick Category Chips -->
			<div class="quick-chips-row">
				<button class="quick-chip" onclick={() => (query = 'idea')}>
					<Lightbulb size={11} />
					<span>Ideas</span>
				</button>
				<button class="quick-chip" onclick={() => (query = 'project')}>
					<Folder size={11} />
					<span>Projects</span>
				</button>
				<button class="quick-chip" onclick={() => (query = 'task')}>
					<CheckSquare size={11} />
					<span>Tasks</span>
				</button>
			</div>

			<!-- Results List -->
			<div class="palette-results">
				{#if filteredCommands.length === 0}
					<div class="empty-results">
						No results found for "{query}"
					</div>
				{:else}
					{#each filteredCommands as cmd, index (cmd.id)}
						{@const Icon = cmd.icon}
						<button
							class="cmd-item {index === selectedIndex ? 'selected' : ''}"
							onclick={() => cmd.action()}
							onmouseenter={() => (selectedIndex = index)}
						>
							<div class="cmd-icon">
								<Icon size={16} />
							</div>
							<div class="cmd-info">
								<div class="cmd-title">{cmd.title}</div>
								{#if cmd.subtitle}
									<div class="cmd-subtitle">{cmd.subtitle}</div>
								{/if}
							</div>
							<div class="cmd-category">
								{cmd.category}
							</div>
						</button>
					{/each}
				{/if}
			</div>

			<!-- Footer -->
			<div class="palette-footer">
				<div class="footer-hint">
					<kbd>↑</kbd><kbd>↓</kbd> navigate
				</div>
				<div class="footer-hint">
					<kbd>↵</kbd> select
				</div>
				<div class="footer-hint">
					<kbd>⌘</kbd><kbd>I</kbd> toggle
				</div>
				<div class="footer-hint">
					<kbd>esc</kbd> close
				</div>
			</div>
		</div>
	</div>
{/if}

<style>
	.palette-backdrop {
		position: fixed;
		inset: 0;
		background: rgba(3, 7, 18, 0.75);
		backdrop-filter: blur(20px);
		-webkit-backdrop-filter: blur(20px);
		display: flex;
		align-items: center;
		justify-content: center;
		padding: 20px;
		z-index: 10000;
		animation: fadeIn 0.15s ease-out;
	}

	.palette-modal {
		background: #0f172a;
		border: 1px solid rgba(255, 255, 255, 0.12);
		border-radius: var(--radius-xl);
		box-shadow: 0 24px 64px rgba(0, 0, 0, 0.8), 0 0 1px rgba(255, 255, 255, 0.2);
		width: 100%;
		max-width: 620px;
		overflow: hidden;
		display: flex;
		flex-direction: column;
		animation: scaleUp 0.18s cubic-bezier(0.16, 1, 0.3, 1);
	}

	.palette-input-wrap {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 16px 20px;
		border-bottom: 1px solid var(--border-subtle);
		background: #131d36;
	}

	:global(.search-icon) {
		color: var(--primary);
		flex-shrink: 0;
	}

	.palette-input {
		flex: 1;
		background: transparent;
		border: none;
		outline: none;
		color: var(--text-primary);
		font-family: var(--font-sans);
		font-size: 15px;
		font-weight: 500;
	}
	.palette-input::placeholder {
		color: var(--text-muted);
	}

	.input-actions {
		display: flex;
		align-items: center;
		gap: 6px;
	}

	.close-btn kbd {
		background: var(--bg-input);
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-sm);
		padding: 2px 6px;
		font-size: 10px;
		font-weight: 600;
		color: var(--text-muted);
		font-family: var(--font-mono);
	}

	.close-btn {
		background: transparent;
		border: none;
		cursor: pointer;
	}

	.quick-chips-row {
		display: flex;
		align-items: center;
		gap: 6px;
		padding: 8px 16px;
		background: #0c1322;
		border-bottom: 1px solid var(--border-subtle);
	}

	.quick-chip {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-full);
		padding: 3px 9px;
		color: var(--text-secondary);
		font-size: 11px;
		font-weight: 600;
		cursor: pointer;
		transition: all var(--transition-fast);
	}
	.quick-chip:hover {
		border-color: var(--primary);
		color: var(--primary);
		background: rgba(56, 189, 248, 0.1);
	}

	.palette-results {
		max-height: 380px;
		overflow-y: auto;
		padding: 8px;
		display: flex;
		flex-direction: column;
		gap: 2px;
	}

	.empty-results {
		padding: 32px 20px;
		text-align: center;
		color: var(--text-muted);
		font-size: 13px;
	}

	.cmd-item {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 10px 14px;
		border-radius: var(--radius-md);
		background: transparent;
		border: 1px solid transparent;
		color: var(--text-primary);
		cursor: pointer;
		text-align: left;
		transition: all var(--transition-fast);
		width: 100%;
	}

	.cmd-item:hover, .cmd-item.selected {
		background: var(--bg-surface-hover);
		border-color: var(--border-medium);
	}

	.cmd-item.selected {
		background: rgba(56, 189, 248, 0.12);
		border-color: rgba(56, 189, 248, 0.35);
	}

	.cmd-icon {
		color: var(--text-secondary);
		display: flex;
		align-items: center;
		justify-content: center;
	}
	.cmd-item.selected .cmd-icon {
		color: var(--primary);
	}

	.cmd-info {
		flex: 1;
		min-width: 0;
	}

	.cmd-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--text-primary);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.cmd-subtitle {
		font-size: 11px;
		color: var(--text-muted);
		margin-top: 1px;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.cmd-category {
		font-size: 10px;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: var(--text-muted);
		background: var(--bg-surface-elevated);
		padding: 3px 8px;
		border-radius: var(--radius-sm);
	}

	.palette-footer {
		padding: 10px 16px;
		border-top: 1px solid var(--border-subtle);
		background: #090d16;
		display: flex;
		align-items: center;
		gap: 16px;
	}

	.footer-hint {
		font-size: 11px;
		color: var(--text-muted);
		display: flex;
		align-items: center;
		gap: 4px;
	}

	.footer-hint kbd {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-sm);
		padding: 1px 5px;
		font-size: 10px;
		font-family: var(--font-mono);
	}

	@keyframes scaleUp {
		from { opacity: 0; transform: scale(0.96); }
		to { opacity: 1; transform: scale(1); }
	}
</style>
