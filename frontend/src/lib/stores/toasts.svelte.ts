export interface Toast {
	id: string;
	type: 'success' | 'error' | 'info' | 'warning';
	title: string;
	message?: string;
	duration?: number;
}

class ToastStore {
	toasts = $state<Toast[]>([]);

	add(toast: Omit<Toast, 'id'>) {
		const id = `toast_${Date.now()}_${Math.random().toString(36).substring(2, 6)}`;
		const duration = toast.duration ?? 4000;
		const newToast: Toast = { ...toast, id, duration };
		this.toasts.push(newToast);

		if (duration > 0) {
			setTimeout(() => {
				this.remove(id);
			}, duration);
		}
		return id;
	}

	success(title: string, message?: string) {
		return this.add({ type: 'success', title, message });
	}

	error(title: string, message?: string) {
		return this.add({ type: 'error', title, message });
	}

	info(title: string, message?: string) {
		return this.add({ type: 'info', title, message });
	}

	warning(title: string, message?: string) {
		return this.add({ type: 'warning', title, message });
	}

	remove(id: string) {
		const idx = this.toasts.findIndex((t) => t.id === id);
		if (idx !== -1) {
			this.toasts.splice(idx, 1);
		}
	}

	clear() {
		this.toasts = [];
	}
}

export const toastStore = new ToastStore();
