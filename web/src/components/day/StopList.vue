<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import type { Gap, Stop } from '@/types/day'
import StopRow from './StopRow.vue'
import TravelGap from './TravelGap.vue'

/**
 * The day's stops, always in time order. Editors reorder by long-pressing a row,
 * dragging its time handle, or with the arrow keys on the handle. The parent saves
 * the new order; the server gives the moved stop a time that fits its new place.
 */
const props = defineProps<{ stops: Stop[]; gaps: Gap[]; canEdit: boolean }>()
const emit = defineEmits<{
  edit: [stop: Stop]
  react: [stop: Stop]
  reorder: [stopIds: string[], movedId: string]
}>()

const LONG_PRESS_MS = 350
const MOVE_TOLERANCE_PX = 8

const hintId = useId()
const order = ref<string[]>([])
const rowEls = new Map<string, HTMLElement>()

interface Drag {
  id: string
  pointerId: number
  /** Pointer Y that would put the row back in its slot. */
  anchorY: number
  offset: number
}
interface Pending {
  id: string
  pointerId: number
  x: number
  y: number
  el: HTMLElement
  timer: ReturnType<typeof setTimeout>
}

const drag = ref<Drag | null>(null)
let pending: Pending | null = null
let suppressClick = false

const serverOrder = computed(() => props.stops.map((s) => s.id))
const byId = computed(() => new Map(props.stops.map((s) => [s.id, s])))
const shown = computed(() => order.value.map((id) => byId.value.get(id)).filter((s): s is Stop => !!s))
/** Gaps belong to the server's order; hide them while the list is out of step with it. */
const inSync = computed(
  () => drag.value === null && order.value.length === serverOrder.value.length && order.value.every((id, i) => id === serverOrder.value[i]),
)

watch(
  serverOrder,
  (ids) => {
    if (!drag.value) order.value = [...ids]
  },
  { immediate: true },
)

function setRowEl(id: string, el: unknown): void {
  if (el instanceof HTMLElement) rowEls.set(id, el)
  else rowEls.delete(id)
}

// --- pointer drag -------------------------------------------------------------

function onRowDown(event: PointerEvent, stop: Stop): void {
  suppressClick = false
  if (!props.canEdit || event.button !== 0 || drag.value) return
  const target = event.target as HTMLElement
  if (target.closest('[data-no-drag]') || target.closest('[data-handle]')) return
  const el = event.currentTarget as HTMLElement
  cancelPending()
  pending = {
    id: stop.id,
    pointerId: event.pointerId,
    x: event.clientX,
    y: event.clientY,
    el,
    timer: setTimeout(() => {
      if (pending) startDrag(pending.id, pending.pointerId, pending.y, pending.el)
      pending = null
    }, LONG_PRESS_MS),
  }
}

function onHandleDown(event: PointerEvent, stop: Stop): void {
  if (!props.canEdit || event.button !== 0 || drag.value) return
  const row = rowEls.get(stop.id)
  if (!row) return
  cancelPending()
  startDrag(stop.id, event.pointerId, event.clientY, row)
}

function startDrag(id: string, pointerId: number, y: number, el: HTMLElement): void {
  drag.value = { id, pointerId, anchorY: y, offset: 0 }
  try {
    el.setPointerCapture(pointerId)
  } catch {
    // The pointer is already gone; pointerup will end the drag.
  }
  navigator.vibrate?.(10)
}

function cancelPending(): void {
  if (pending) clearTimeout(pending.timer)
  pending = null
}

let swapping = false

async function onPointerMove(event: PointerEvent): Promise<void> {
  if (pending && event.pointerId === pending.pointerId) {
    if (Math.hypot(event.clientX - pending.x, event.clientY - pending.y) > MOVE_TOLERANCE_PX) cancelPending()
    return
  }
  const d = drag.value
  if (!d || event.pointerId !== d.pointerId) return
  d.offset = event.clientY - d.anchorY
  if (swapping) return

  const ids = order.value
  const index = ids.indexOf(d.id)
  const self = rowEls.get(d.id)
  if (!self || index < 0) return
  const center = self.offsetTop + self.offsetHeight / 2 + d.offset
  const nextId = ids[index + 1]
  const prevId = ids[index - 1]
  const next = nextId ? rowEls.get(nextId) : undefined
  const prev = prevId ? rowEls.get(prevId) : undefined

  let target: number | null = null
  if (next && center > next.offsetTop + next.offsetHeight / 2) target = index + 1
  else if (prev && center < prev.offsetTop + prev.offsetHeight / 2) target = index - 1
  if (target === null) return

  // Swap, then move the anchor by however far the row's slot moved, so it stays under the finger.
  swapping = true
  const before = self.offsetTop
  order.value = swap(ids, index, target)
  await nextTick()
  d.anchorY += self.offsetTop - before
  d.offset = event.clientY - d.anchorY
  swapping = false
}

function onPointerUp(event: PointerEvent): void {
  if (pending && event.pointerId === pending.pointerId) cancelPending()
  const d = drag.value
  if (!d || event.pointerId !== d.pointerId) return
  drag.value = null
  suppressClick = true
  commit(d.id)
}

function onPointerCancel(event: PointerEvent): void {
  if (pending && event.pointerId === pending.pointerId) cancelPending()
  if (drag.value && event.pointerId === drag.value.pointerId) {
    drag.value = null
    order.value = [...serverOrder.value]
  }
}

/** While dragging on touch screens, the page must not scroll. */
function onTouchMove(event: TouchEvent): void {
  if (drag.value && event.cancelable) event.preventDefault()
}

function onClickCapture(event: MouseEvent): void {
  if (!suppressClick) return
  suppressClick = false
  event.stopPropagation()
  event.preventDefault()
}

onMounted(() => {
  window.addEventListener('pointermove', onPointerMove)
  window.addEventListener('pointerup', onPointerUp)
  window.addEventListener('pointercancel', onPointerCancel)
  window.addEventListener('touchmove', onTouchMove, { passive: false })
})

onBeforeUnmount(() => {
  cancelPending()
  window.removeEventListener('pointermove', onPointerMove)
  window.removeEventListener('pointerup', onPointerUp)
  window.removeEventListener('pointercancel', onPointerCancel)
  window.removeEventListener('touchmove', onTouchMove)
})

// --- keyboard -----------------------------------------------------------------

async function onMove(stop: Stop, step: -1 | 1): Promise<void> {
  const index = order.value.indexOf(stop.id)
  const target = index + step
  if (index < 0 || target < 0 || target >= order.value.length) return
  order.value = swap(order.value, index, target)
  commit(stop.id)
  await nextTick()
  rowEls.get(stop.id)?.querySelector<HTMLElement>('[data-handle]')?.focus()
}

// --- helpers ------------------------------------------------------------------

function swap(ids: string[], a: number, b: number): string[] {
  const next = [...ids]
  const first = next[a]
  const second = next[b]
  if (first === undefined || second === undefined) return ids
  next[a] = second
  next[b] = first
  return next
}

function commit(movedId: string): void {
  const changed = order.value.some((id, i) => id !== serverOrder.value[i])
  if (changed) emit('reorder', [...order.value], movedId)
}
</script>

<template>
  <div class="list">
    <p v-if="canEdit && stops.length > 1" :id="hintId" class="visually-hidden">
      Use the up and down arrow keys to move this stop. Its time changes to fit its new place.
    </p>
    <ol class="stops" aria-label="Stops">
      <li
        v-for="(stop, i) in shown"
        :key="stop.id"
        :ref="(el) => setRowEl(stop.id, el)"
        class="item"
        :class="{ dragging: drag?.id === stop.id, editable: canEdit }"
        :style="drag?.id === stop.id ? { transform: `translateY(${drag.offset}px)` } : undefined"
        @pointerdown="onRowDown($event, stop)"
        @click.capture="onClickCapture"
        @contextmenu="canEdit && $event.preventDefault()"
      >
        <div v-if="i > 0" class="gap-slot">
          <TravelGap v-if="inSync && gaps[i - 1]" :gap="gaps[i - 1]!" />
        </div>
        <StopRow
          :stop="stop"
          :can-edit="canEdit"
          :hint-id="hintId"
          @edit="emit('edit', stop)"
          @react="emit('react', stop)"
          @move="onMove(stop, $event)"
          @handle-down="onHandleDown($event, stop)"
        />
      </li>
    </ol>
  </div>
</template>

<style scoped>
.list {
  position: relative;
}

.stops {
  position: relative;
  margin: 0;
  padding: 0;
  list-style: none;
}

.item {
  position: relative;
}

.item.editable {
  -webkit-touch-callout: none;
  -webkit-user-select: none;
  user-select: none;
}

/* Same height with or without a label, so rows don't jump while one is dragged. */
.gap-slot {
  min-height: 22px;
}

.dragging {
  z-index: 2;
  cursor: grabbing;
}

/* Only the row is lifted, not its gap slot. Horizontal padding only, so the height doesn't change. */
.dragging > :deep(.row) {
  margin: 0 calc(-1 * var(--s2));
  padding-inline: var(--s2);
  border-radius: var(--radius-tile);
  outline: var(--border);
  background: var(--surface);
}
</style>
