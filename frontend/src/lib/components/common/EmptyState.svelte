<script lang="ts">
	import type { Component } from 'svelte';
	import { Inbox } from 'lucide-svelte';

	interface Props {
		icon?: any;
		title: string;
		description?: string;
		actionLabel?: string;
		onAction?: () => void;
	}

	let {
		icon = Inbox,
		title,
		description,
		actionLabel,
		onAction = () => {}
	}: Props = $props();

	const IconComponent = $derived(icon);
</script>

<div class="empty-state">
	<div class="icon-wrapper">
		<IconComponent size={32} />
	</div>
	<h3 class="title">{title}</h3>
	{#if description}
		<p class="description">{description}</p>
	{/if}
	{#if actionLabel}
		<button class="btn btn-primary" onclick={onAction}>
			{actionLabel}
		</button>
	{/if}
</div>

<style>
	.empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		padding: 48px 24px;
		text-align: center;
		background: var(--bg-surface);
		border: 1px dashed var(--border-medium);
		border-radius: var(--radius-lg);
		margin: 24px auto;
		max-width: 500px;
	}

	.icon-wrapper {
		width: 64px;
		height: 64px;
		border-radius: var(--radius-full);
		background: var(--bg-surface-elevated);
		border: 1px solid var(--border-subtle);
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--text-muted);
		margin-bottom: 16px;
	}

	.title {
		font-size: 16px;
		font-weight: 700;
		color: var(--text-primary);
		margin-bottom: 6px;
	}

	.description {
		font-size: 13px;
		color: var(--text-secondary);
		max-width: 360px;
		margin-bottom: 20px;
		line-height: 1.5;
	}
</style>
