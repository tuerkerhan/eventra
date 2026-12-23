<script lang="ts">
	import { page } from '$app/stores';

	const API = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';
	const token = $derived($page.params.token);
	const layoutId = $derived($page.url.searchParams.get('layout'));

	interface VenueTable {
		id: string;
		table_no: number;
		shape: string;
		rotation: number;
		x: number;
		y: number;
		width: number;
		height: number;
		capacity: number;
		label: string;
	}

	interface VenueLayout {
		id: string;
		name: string;
		canvas_width: number;
		canvas_height: number;
		stage: { x: number; y: number; width: number; height: number };
		walls: { x1: number; y1: number; x2: number; y2: number }[];
		tables: VenueTable[];
	}

	interface Seating {
		table_id: string;
		seat_no: number;
		guest_name: string;
	}

	let layout = $state<VenueLayout | null>(null);
	let seatings = $state<Seating[]>([]);
	let loading = $state(true);
	let saving = $state(false);
	let saveError = $state('');
	let editingSeat = $state<{ tableId: string; seatNo: number } | null>(null);
	let guestInput = $state('');
	let guestInputEl: HTMLInputElement | undefined = $state();
	let printMode = $state(false);

	$effect(() => {
		if (editingSeat) {
			setTimeout(() => guestInputEl?.focus(), 0);
		}
	});

	let selectedId = $state<string | null>(null);
	let viewport = $state<HTMLDivElement>();
	const selected = $derived(layout?.tables.find(t => t.id === selectedId));
	const rectangular = (t: VenueTable) => t.shape === 'rectangle' || t.shape === 'long';

	// A 32px minimum chord leaves space between adjacent 28px seats.
	const radii = (t: VenueTable) => {
		const minRadius = !rectangular(t) && t.capacity > 1 ? 16 / Math.sin(Math.PI / t.capacity) : 0;
		return {
			rx: Math.max(t.width / 2 + 24, minRadius),
			ry: Math.max(t.height / 2 + 24, minRadius)
		};
	};

	const angleOf = (t: VenueTable) => rectangular(t) ? (t.rotation ?? 0) : 0;

	const bounds = (t: VenueTable) => {
		const { rx, ry } = radii(t);
		const cx = t.x + t.width / 2, cy = t.y + t.height / 2;
		const a = angleOf(t) * Math.PI / 180;
		const w = rx * Math.abs(Math.cos(a)) + ry * Math.abs(Math.sin(a));
		const h = rx * Math.abs(Math.sin(a)) + ry * Math.abs(Math.cos(a));
		return { left: cx - w - 26, right: cx + w + 26, top: cy - h - 26, bottom: cy + h + 26 };
	};

	const planBounds = (plan: VenueLayout) => {
		let left = -52, top = -52, right = plan.canvas_width + 52, bottom = plan.canvas_height + 52;
		for (const t of plan.tables) {
			const b = bounds(t);
			left = Math.min(left, b.left);
			top = Math.min(top, b.top);
			right = Math.max(right, b.right);
			bottom = Math.max(bottom, b.bottom);
		}
		return { left, top, width: right - left, height: bottom - top };
	};
	const box = $derived(layout ? planBounds(layout) : null);

	function toggleTable(t: VenueTable) {
		selectedId = selectedId === t.id ? null : t.id;
		if (!selectedId || !viewport || !box) return;
		const b = bounds(t);
		const left = b.left - box.left, right = b.right - box.left;
		if (left < viewport.scrollLeft || right > viewport.scrollLeft + viewport.clientWidth) {
			viewport.scrollLeft = (left + right - viewport.clientWidth) / 2;
		}
	}

	const loadData = async () => {
		if (!token) return;
		loading = true;
		selectedId = null;
		try {
			if (layoutId) {
				// New per-layout endpoints
				const [layoutRes, seatingRes] = await Promise.all([
					fetch(`${API}/portal/${token}/layouts/${layoutId}`),
					fetch(`${API}/portal/${token}/layouts/${layoutId}/seatings`)
				]);
				if (layoutRes.ok) layout = await layoutRes.json();
				if (seatingRes.ok) seatings = await seatingRes.json();
			} else {
				// Legacy: single layout
				const [layoutRes, seatingRes] = await Promise.all([
					fetch(`${API}/portal/${token}/layout`),
					fetch(`${API}/portal/${token}/seatings`)
				]);
				if (layoutRes.ok) layout = await layoutRes.json();
				if (seatingRes.ok) seatings = await seatingRes.json();
			}
		} finally {
			loading = false;
		}
	};

	$effect(() => { if (token) loadData(); });

	const seatRadius = (t: VenueTable) => rectangular(t)
		? Math.min(14, Math.max(t.width, t.height) * 0.44 / Math.max(1, Math.ceil(t.capacity / 2)))
		: 14;

	const seatPositions = (t: VenueTable) => {
		const cx = t.x + t.width / 2, cy = t.y + t.height / 2;
		if (rectangular(t)) {
			const horizontal = t.width >= t.height;
			const length = Math.max(t.width, t.height);
			const offset = Math.min(t.width, t.height) / 2 + 24;
			const firstRow = Math.ceil(t.capacity / 2);
			const a = angleOf(t) * Math.PI / 180;
			return Array.from({ length: t.capacity }, (_, i) => {
				const side = i < firstRow ? -1 : 1;
				const count = side === -1 ? firstRow : t.capacity - firstRow;
				const index = side === -1 ? i : t.capacity - 1 - i;
				const along = ((index + 0.5) / count - 0.5) * length;
				const x = horizontal ? along : side * offset;
				const y = horizontal ? side * offset : along;
				return { x: cx + x * Math.cos(a) - y * Math.sin(a), y: cy + x * Math.sin(a) + y * Math.cos(a), seat: i + 1 };
			});
		}
		const { rx, ry } = radii(t);
		return Array.from({ length: t.capacity }, (_, i) => {
			const angle = (i / t.capacity) * 2 * Math.PI - Math.PI / 2;
			return { x: cx + rx * Math.cos(angle), y: cy + ry * Math.sin(angle), seat: i + 1 };
		});
	};

	const getGuest = (tableId: string, seatNo: number) =>
		seatings.find((s) => s.table_id === tableId && s.seat_no === seatNo)?.guest_name ?? '';

	const openEdit = (tableId: string, seatNo: number) => {
		saveError = '';
		editingSeat = { tableId, seatNo };
		guestInput = getGuest(tableId, seatNo);
	};

	const saveGuest = async () => {
		if (!editingSeat || saving) return;
		const { tableId, seatNo } = editingSeat;
		const url = layoutId
			? `${API}/portal/${token}/layouts/${layoutId}/seatings`
			: `${API}/portal/${token}/seatings`;
		saving = true;
		saveError = '';
		try {
			const response = await fetch(url, {
				method: 'PATCH',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify({ table_id: tableId, seat_no: seatNo, guest_name: guestInput.trim() })
			});
			if (!response.ok) {
				const data = await response.json().catch(() => null);
				saveError = typeof data?.detail === 'string' ? data.detail : 'Kaydedilemedi. Tekrar deneyin.';
				return;
			}
			seatings = await response.json();
			editingSeat = null;
			guestInput = '';
		} catch {
			saveError = 'Kaydedilemedi. Bağlantınızı kontrol edip tekrar deneyin.';
		} finally {
			saving = false;
		}
	};

	const printLayout = () => {
		printMode = true;
		setTimeout(() => window.print(), 300);
		setTimeout(() => (printMode = false), 1500);
	};

	// Group seatings by table for the print view
	const tableGroups = () => {
		if (!layout) return [];
		return layout.tables.map((t) => ({
			table: t,
			guests: seatings.filter((s) => s.table_id === t.id && s.guest_name).sort((a, b) => a.seat_no - b.seat_no)
		}));
	};
</script>

<svelte:head>
	<title>Oturma Düzeni</title>
</svelte:head>

<main class="seating-shell" class:print-mode={printMode}>
	<header class="seating-header no-print">
		<a class="back-link" href="/{token}">
			<img src="/ikon.png" alt="" class="back-logo" />
			← Portale Dön
		</a>
		<h1>🪑 Oturma Düzeni</h1>
		<div class="header-actions">
			<button type="button" onclick={printLayout} class="print-btn">🖨 Yazdır</button>
		</div>
	</header>

	{#if loading}
		<div class="loading">Yükleniyor…</div>
	{:else if !layout || !box}
		<div class="error-box">
			<p>Bu etkinlik için oturma düzeni tanımlanmamış.</p>
			<a href="/{token}">Portale Dön</a>
		</div>
	{:else}
		<div class="canvas-help no-print">
			<span>Koltukları görmek için bir masaya, misafir adı girmek için koltuğa tıklayın. Aynı masaya tekrar tıklayarak koltukları gizleyebilirsiniz.</span>
		</div>

		<div class="svg-wrap" bind:this={viewport}>
			<svg
				width={box.width}
				height={box.height}
				viewBox={`${box.left} ${box.top} ${box.width} ${box.height}`}
				class="salon-svg"
				role="group"
				aria-label="Salon oturma düzeni"
			>
				<rect width={layout.canvas_width} height={layout.canvas_height} rx="8" fill="#1a2540" />
				{#each Array.from({ length: Math.floor(layout.canvas_width / 40) }, (_, i) => (i + 1) * 40) as gx}
					<line x1={gx} y1="0" x2={gx} y2={layout.canvas_height} stroke="rgba(255,255,255,0.04)" stroke-width="1" />
				{/each}
				{#each Array.from({ length: Math.floor(layout.canvas_height / 40) }, (_, i) => (i + 1) * 40) as gy}
					<line x1="0" y1={gy} x2={layout.canvas_width} y2={gy} stroke="rgba(255,255,255,0.04)" stroke-width="1" />
				{/each}

				{#each layout.walls as w}
					<line x1={w.x1} y1={w.y1} x2={w.x2} y2={w.y2} stroke="#6b7280" stroke-width="6" stroke-linecap="round" />
				{/each}

				<g>
					<rect x={layout.stage.x} y={layout.stage.y} width={layout.stage.width} height={layout.stage.height} rx="6" fill="#1e3a5f" stroke="#3b82f6" stroke-width="2" />
					<text x={layout.stage.x + layout.stage.width / 2} y={layout.stage.y + layout.stage.height / 2 + 5} text-anchor="middle" fill="#93c5fd" font-size="13" font-weight="900" letter-spacing="3">SAHNE</text>
				</g>

				{#each layout.tables as t (t.id)}
					<g role="button" tabindex="0" aria-pressed={selectedId === t.id}
						aria-label="Masa {t.table_no}, {t.capacity} kişi" class="table"
						onclick={() => toggleTable(t)}
						onkeydown={(e) => {
							if (e.key === 'Enter' || e.key === ' ') {
								e.preventDefault();
								toggleTable(t);
							}
						}}>
						<rect transform="rotate({angleOf(t)} {t.x + t.width / 2} {t.y + t.height / 2})" x={t.x} y={t.y} width={t.width} height={t.height}
							rx={rectangular(t) ? 6 : t.width / 2} ry={rectangular(t) ? 6 : t.height / 2}
							fill={selectedId === t.id ? '#854d0e' : '#1e40af'}
							stroke={selectedId === t.id ? '#facc15' : '#3b82f6'} stroke-width="2" />
						<text x={t.x + t.width / 2} y={t.y + t.height / 2 - 3} text-anchor="middle" fill="#fff" font-size="12" font-weight="900">Masa {t.table_no}</text>
						<text x={t.x + t.width / 2} y={t.y + t.height / 2 + 12} text-anchor="middle" fill="#e2e8f0" font-size="10">{t.capacity} kişi</text>
					</g>
				{/each}

				{#if selected}
					{@const t = selected}
					{#each seatPositions(t) as sp}
						{@const guest = getGuest(t.id, sp.seat)}
						{@const isAssigned = Boolean(guest)}
						<g
							onclick={() => openEdit(t.id, sp.seat)}
							onkeydown={(e) => {
								if (e.key === 'Enter' || e.key === ' ') {
									e.preventDefault();
									openEdit(t.id, sp.seat);
								}
							}}
							style="cursor: pointer"
							role="button"
							aria-label="Koltuk {sp.seat}: {guest || 'boş'}"
							tabindex="0"
						>
							<circle cx={sp.x} cy={sp.y} r={seatRadius(t)} fill={isAssigned ? '#16a34a' : '#334155'} stroke={isAssigned ? '#4ade80' : '#94a3b8'} stroke-width="1.5" />
							<title>Koltuk {sp.seat} · {guest || 'Boş'}</title>
							<text x={sp.x} y={sp.y + seatRadius(t) * 0.29} text-anchor="middle" fill="#fff" font-size={seatRadius(t) * 0.8} font-weight="800">{isAssigned ? guest.trim().split(/\s+/).slice(0, 2).map(part => part[0]).join('').toLocaleUpperCase('tr') : sp.seat}</text>
						</g>
					{/each}
				{/if}
			</svg>
		</div>

		<!-- Seat edit modal -->
		{#if editingSeat}
			<div class="modal-backdrop" onclick={(e) => {
				if (!saving && e.target === e.currentTarget) editingSeat = null;
			}} onkeydown={(e) => {
				if (!saving && e.key === 'Escape') editingSeat = null;
			}} role="dialog" aria-modal="true" aria-label="Koltuk düzenle" tabindex="-1">
				<div class="modal" role="document">
					<h3>Koltuk {editingSeat.seatNo} – Misafir</h3>
					<input
						bind:this={guestInputEl} disabled={saving}
						type="text"
						placeholder="Misafir adı soyadı"
						bind:value={guestInput}
						onkeydown={(e) => e.key === 'Enter' && !e.isComposing && !e.repeat && saveGuest()}
					/>
					{#if saveError}<p role="alert">{saveError}</p>{/if}
					<div class="modal-actions">
						<button type="button" class="modal-save" disabled={saving} onclick={saveGuest}>{saving ? 'Kaydediliyor…' : 'Kaydet'}</button>
						<button type="button" class="modal-cancel" disabled={saving} onclick={() => (editingSeat = null)}>İptal</button>
					</div>
				</div>
			</div>
		{/if}

		<!-- Print view -->
		<section class="print-table-list print-only">
			<h2>Oturma Düzeni – Masa Listesi</h2>
			{#each tableGroups() as { table, guests }}
				{#if guests.length > 0}
					<div class="print-table">
						<h3>Masa {table.table_no} ({table.capacity} kişilik)</h3>
						<ol>
							{#each guests as s}
								<li>{s.seat_no}. {s.guest_name}</li>
							{/each}
						</ol>
					</div>
				{/if}
			{/each}
		</section>
	{/if}
</main>

<style>
	.seating-shell {
		max-width: 1100px; margin: 0 auto; padding: 1.5rem 1rem;
		display: flex; flex-direction: column; gap: 1rem;
		min-height: 100vh;
		background:
			radial-gradient(ellipse 80% 40% at 50% -5%, rgba(197,155,49,0.1) 0%, transparent 60%),
			linear-gradient(160deg, #080e1c 0%, #0d1526 100%);
	}

	.seating-header { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; }
	h1 { margin: 0; font-size: 1.4rem; flex: 1; }

	.back-link {
		display: flex; align-items: center; gap: 0.5rem;
		color: #c59b31; text-decoration: none; font-weight: 800; white-space: nowrap;
	}
	.back-logo { width: 26px; height: 26px; object-fit: contain; filter: drop-shadow(0 0 6px rgba(197,155,49,0.5)); }
	.header-actions { display: flex; gap: 0.65rem; }

	.modal [role="alert"] { margin: 0; color: #fca5a5; }
	.modal button:disabled { opacity: 0.65; cursor: wait; }

	.print-btn {
		border: 1px solid rgba(226,232,240,0.15); border-radius: 8px; padding: 0.65rem 1.1rem;
		background: rgba(226,232,240,0.08); color: #f8fafc; font-weight: 800; cursor: pointer;
	}

	.canvas-help { font-size: 0.82rem; color: #b6c4d9; text-align: center; }

	.loading { text-align: center; padding: 4rem; color: #64748b; }
	.error-box { text-align: center; padding: 3rem; color: #94a3b8; }

	.svg-wrap { overflow-x: auto; border-radius: 8px; border: 1px solid rgba(226,232,240,0.1); }
	.salon-svg { display: block; max-width: none; margin: auto; background: #121c32; }
	.table { cursor: pointer; }
	.table:hover rect, .table:focus-visible rect { stroke: #fde68a; }
	.salon-svg text { user-select: none; }

	.modal-backdrop {
		position: fixed; inset: 0; background: rgba(0,0,0,0.65);
		display: flex; align-items: center; justify-content: center; z-index: 100;
	}
	.modal {
		background: #172033; border: 1px solid rgba(226,232,240,0.12); border-radius: 12px;
		padding: 1.75rem; width: min(380px, 92vw); display: flex; flex-direction: column; gap: 1rem;
	}
	.modal h3 { margin: 0; font-size: 1.1rem; }
	.modal input {
		width: 100%; min-height: 42px; border: 1px solid rgba(226,232,240,0.15); border-radius: 8px;
		padding: 0.6rem 0.75rem; background: #101827; color: #f8fafc; font: inherit;
	}
	.modal-actions { display: flex; gap: 0.65rem; }
	.modal-save { flex: 1; border: 0; border-radius: 8px; padding: 0.7rem; background: #c59b31; color: #fff; font-weight: 900; cursor: pointer; }
	.modal-cancel { border: 1px solid rgba(226,232,240,0.15); border-radius: 8px; padding: 0.7rem 1rem; background: transparent; color: #94a3b8; font-weight: 800; cursor: pointer; }

	/* Print styles */
	.print-only { display: none; }

	@media print {
		.no-print { display: none !important; }
		.print-only { display: block; }
		.svg-wrap { display: none; }
		.seating-shell { padding: 0; max-width: 100%; }
		.print-table-list h2 { font-size: 1.3rem; margin-bottom: 1rem; }
		.print-table { break-inside: avoid; margin-bottom: 1.2rem; }
		.print-table h3 { font-size: 1rem; margin: 0 0 0.3rem; }
		.print-table ol { margin: 0; padding-left: 1.2rem; }
		.print-table ol li { font-size: 0.9rem; margin-bottom: 0.15rem; }
	}
</style>
