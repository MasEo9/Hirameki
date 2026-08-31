<script lang="ts">
	import { toastStore } from '$lib/stores/toasts.svelte';
	import { CheckCircle2, AlertTriangle, AlertCircle, Info, X } from 'lucide-svelte';
</script>

<div class="toast-container" aria-live="polite" aria-atomic="true">
	{#each toastStore.toasts as toast (toast.id)}
		<div class="toast-card toast-{toast.type}">
			<div class="toast-icon">
				{#if toast.type === 'success'}
					<CheckCircle2 size={18} class="icon-success" />
				{:else if toast.type === 'error'}
					<AlertCircle size={18} class="icon-error" />
				{:else if toast.type === 'warning'}
					<AlertTriangle size={18} class="icon-warning" />
				{:else}
					<Info size={18} class="icon-info" />
				{/if}
			</div>

			<div class="toast-body">
				<div class="toast-title">{toast.title}</div>
				{#if toast.message}
					<div class="toast-msg">{toast.message}</div>
				{/if}
			</div>

			<button
				class="toast-close"
				onclick={() => toastStore.remove(toast.id)}
				aria-label="Close notification"
			>
				<X size={14} />
			</button>
		</div>
	{/each}
</div>

<style>
	.toast-container {
		position: fixed;
		bottom: 24px;
		right: 24px;
		z-index: 9999;
		display: flex;
		flex-direction: column;
		gap: 10px;
		max-width: 380px;
		width: calc(100vw - 48px);
		pointer-events: none;
	}

	.toast-card {
		pointer-events: auto;
		display: flex;
		align-items: flex-start;
		gap: 12px;
		padding: 12px 14px;
		background: #111a2e;
		border: 1px solid var(--border-medium);
		border-radius: var(--radius-lg);
		box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5), 0 0 1px rgba(255, 255, 255, 0.1);
		backdrop-filter: blur(12px);
		animation: slideIn 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards;
		transition: all var(--transition-fast);
	}

	.toast-card:hover {
		transform: translateY(-2px);
		border-color: rgba(255, 255, 255, 0.2);
	}

	.toast-success {
		border-left: 3px solid var(--success);
	}
	.toast-error {
		border-left: 3px solid var(--danger);
	}
	.toast-warning {
		border-left: 3px solid var(--warning);
	}
	.toast-info {
		border-left: 3px solid var(--primary);
	}

	.toast-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		margin-top: 1px;
		flex-shrink: 0;
	}

	:global(.icon-success) { color: #34d399; }
	:global(.icon-error) { color: #f87171; }
	:global(.icon-warning) { color: #fbbf24; }
	:global(.icon-info) { color: #38bdf8; }

	.toast-body {
		flex: 1;
		min-width: 0;
	}

	.toast-title {
		font-size: 13px;
		font-weight: 600;
		color: var(--text-primary);
		line-height: 1.4;
	}

	.toast-msg {
		font-size: 12px;
		color: var(--text-secondary);
		margin-top: 2px;
		line-height: 1.4;
		word-break: break-word;
	}

	.toast-close {
		background: transparent;
		border: none;
		color: var(--text-muted);
		cursor: pointer;
		padding: 2px;
		border-radius: var(--radius-sm);
		display: flex;
		align-items: center;
		justify-content: center;
		transition: color var(--transition-fast);
	}
	.toast-close:hover {
		color: var(--text-primary);
	}

	@keyframes slideIn {
		from {
			opacity: 0;
			transform: translateX(40px) scale(0.95);
		}
		to {
			opacity: 1;
			transform: translateX(0) scale(1);
		}
	}
</style>
