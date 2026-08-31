<script lang="ts">
	import type { Snippet } from 'svelte';

	interface Props {
		variant?: 'primary' | 'area' | 'project' | 'idea' | 'task' | 'tag' | 'entry' | 'backlog' | 'todo' | 'in_progress' | 'done' | 'muted';
		size?: 'sm' | 'md';
		clickable?: boolean;
		children?: Snippet;
		onclick?: () => void;
	}

	let {
		variant = 'primary',
		size = 'sm',
		clickable = false,
		children,
		onclick = () => {}
	}: Props = $props();
</script>

<!-- svelte-ignore a11y_click_events_have_key_events -->
<!-- svelte-ignore a11y_no_static_element_interactions -->
<span
	class="badge badge-{variant} badge-{size} {clickable ? 'clickable' : ''}"
	onclick={clickable ? onclick : undefined}
>
	{#if children}
		{@render children()}
	{/if}
</span>

<style>
	.badge {
		display: inline-flex;
		align-items: center;
		gap: 4px;
		font-weight: 600;
		border-radius: var(--radius-full);
		border: 1px solid transparent;
		white-space: nowrap;
		line-height: 1;
		font-family: var(--font-sans);
		user-select: none;
		transition: all var(--transition-fast);
	}

	.badge-sm {
		padding: 3px 8px;
		font-size: 11px;
	}

	.badge-md {
		padding: 4px 10px;
		font-size: 12px;
	}

	.clickable {
		cursor: pointer;
	}
	.clickable:hover {
		transform: translateY(-1px);
		filter: brightness(1.15);
	}

	.badge-area {
		background: var(--node-area-bg);
		color: var(--node-area);
		border-color: var(--node-area-border);
	}
	.badge-project {
		background: var(--node-project-bg);
		color: var(--node-project);
		border-color: var(--node-project-border);
	}
	.badge-idea {
		background: var(--node-idea-bg);
		color: var(--node-idea);
		border-color: var(--node-idea-border);
	}
	.badge-task {
		background: var(--node-task-bg);
		color: var(--node-task);
		border-color: var(--node-task-border);
	}
	.badge-tag {
		background: var(--node-tag-bg);
		color: var(--node-tag);
		border-color: var(--node-tag-border);
	}
	.badge-entry {
		background: var(--node-entry-bg);
		color: var(--node-entry);
		border-color: var(--node-entry-border);
	}

	.badge-backlog {
		background: var(--status-backlog-bg);
		color: var(--status-backlog);
		border-color: var(--status-backlog-border);
	}
	.badge-todo {
		background: var(--status-todo-bg);
		color: var(--status-todo);
		border-color: var(--status-todo-border);
	}
	.badge-in_progress {
		background: var(--status-in_progress-bg);
		color: var(--status-in_progress);
		border-color: var(--status-in_progress-border);
	}
	.badge-done {
		background: var(--status-done-bg);
		color: var(--status-done);
		border-color: var(--status-done-border);
	}

	.badge-primary {
		background: rgba(56, 189, 248, 0.12);
		color: var(--primary);
		border-color: rgba(56, 189, 248, 0.3);
	}

	.badge-muted {
		background: var(--bg-surface-elevated);
		color: var(--text-muted);
		border-color: var(--border-subtle);
	}
</style>
