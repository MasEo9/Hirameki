<script lang="ts">
	interface Props {
		title: string;
		value: string | number;
		subtext?: string;
		icon?: any;
		color?: string;
	}

	let {
		title,
		value,
		subtext,
		icon,
		color = '#38bdf8'
	}: Props = $props();

	const IconComponent = $derived(icon);
</script>

<div class="stat-card">
	<div class="stat-header">
		<span class="stat-title">{title}</span>
		{#if icon}
			<div class="stat-icon" style="color: {color}; background: {color}1a; border-color: {color}33;">
				<IconComponent size={18} />
			</div>
		{/if}
	</div>
	<div class="stat-value">{value}</div>
	{#if subtext}
		<div class="stat-subtext">{subtext}</div>
	{/if}
</div>

<style>
	.stat-card {
		background: var(--bg-surface);
		border: 1px solid var(--border-subtle);
		border-radius: var(--radius-lg);
		padding: 18px 20px;
		display: flex;
		flex-direction: column;
		transition: all var(--transition-fast);
	}

	.stat-card:hover {
		border-color: var(--border-medium);
		transform: translateY(-2px);
		box-shadow: var(--shadow-md);
	}

	.stat-header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 8px;
	}

	.stat-title {
		font-size: 12px;
		font-weight: 600;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: var(--text-muted);
	}

	.stat-icon {
		width: 32px;
		height: 32px;
		border-radius: var(--radius-md);
		border: 1px solid;
		display: flex;
		align-items: center;
		justify-content: center;
	}

	.stat-value {
		font-size: 26px;
		font-weight: 800;
		color: var(--text-primary);
		letter-spacing: -0.02em;
		line-height: 1.2;
	}

	.stat-subtext {
		font-size: 12px;
		color: var(--text-secondary);
		margin-top: 4px;
	}
</style>
