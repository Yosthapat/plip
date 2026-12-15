<script setup lang="ts">
import { computed } from 'vue'
import Icon from '@/components/ui/Icon.vue'
import { stopMapsUrl } from '@/composables/maps'
import { CATEGORY_LABELS, type Stop } from '@/types/day'

const props = defineProps<{ stop: Stop; canEdit: boolean; hintId: string }>()
defineEmits<{
  edit: []
  react: []
  /** Keyboard reorder from the time handle: -1 up, +1 down. */
  move: [step: -1 | 1]
  handleDown: [event: PointerEvent]
}>()

const meta = computed(() => {
  const category = CATEGORY_LABELS[props.stop.category]
  return props.stop.temperature === null ? category : `${category} · ${props.stop.temperature}°`
})
</script>

<template>
  <div class="row">
    <button
      v-if="canEdit"
      type="button"
      class="time handle"
      data-handle
      :aria-label="`Move ${stop.name}, ${stop.time}`"
      :aria-describedby="hintId"
      @pointerdown="$emit('handleDown', $event)"
      @keydown.up.prevent="$emit('move', -1)"
      @keydown.down.prevent="$emit('move', 1)"
    >
      {{ stop.time }}
    </button>
    <span v-else class="time">{{ stop.time }}</span>

    <component
      :is="canEdit ? 'button' : 'div'"
      :type="canEdit ? 'button' : undefined"
      class="main"
      :aria-label="canEdit ? `Edit ${stop.name}` : undefined"
      @click="canEdit && $emit('edit')"
    >
      <span class="thumb" :style="{ background: `var(--cat-${stop.category})` }">
        <Icon :name="stop.category" :size="26" :stroke-width="1.6" />
      </span>
      <span class="text">
        <span class="name">{{ stop.name }}</span>
        <span class="meta">{{ meta }}</span>
      </span>
    </component>

    <button
      v-if="canEdit"
      type="button"
      class="react"
      :class="{ mine: stop.my_reaction }"
      data-no-drag
      :aria-label="`React to ${stop.name}`"
      :aria-pressed="stop.my_reaction !== null"
      @click="$emit('react')"
    >
      <Icon name="smile" :size="18" :stroke-width="1.8" />
      <span v-if="stop.reaction_count > 0">{{ stop.reaction_count }}</span>
    </button>
    <span
      v-else
      class="react"
      :class="{ empty: stop.reaction_count === 0 }"
      role="img"
      :aria-label="`${stop.reaction_count} reactions`"
    >
      <Icon name="smile" :size="18" :stroke-width="1.8" />
      <span v-if="stop.reaction_count > 0" aria-hidden="true">{{ stop.reaction_count }}</span>
    </span>

    <a
      class="maps"
      :href="stopMapsUrl(stop)"
      target="_blank"
      rel="noopener"
      data-no-drag
      :aria-label="`Open ${stop.name} in Google Maps`"
    >
      <Icon name="external" :size="18" :stroke-width="2" />
    </a>
  </div>
</template>

<style scoped>
.row {
  display: grid;
  grid-template-columns: 46px 52px minmax(0, 1fr) auto 44px;
  gap: var(--s2);
  align-items: center;
  padding: var(--s2) 0;
  border-bottom: 1px solid var(--line);
}

.time {
  font-size: 13px;
  font-weight: 600;
}

.handle {
  min-height: 44px;
  padding: 0;
  border: 0;
  border-radius: 10px;
  background: transparent;
  text-align: left;
  cursor: grab;
  touch-action: none;
}

.main {
  display: grid;
  grid-column: 2 / 4;
  grid-template-columns: 52px minmax(0, 1fr);
  gap: var(--s2);
  align-items: center;
  min-width: 0;
  padding: 0;
  border: 0;
  background: transparent;
  text-align: left;
}

.thumb {
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border-radius: var(--radius-tile);
}

.text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.name {
  overflow: hidden;
  font-size: 15px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meta {
  font-size: 12px;
  color: var(--muted);
}

.react {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-width: 44px;
  height: 44px;
  padding: 0 var(--s2);
  border: var(--border-thin);
  border-radius: var(--radius-pill);
  background: var(--surface);
  color: var(--ink);
  font-size: 13px;
  font-weight: 600;
}

.react.mine {
  background: var(--plan);
}

.react.empty {
  visibility: hidden;
}

.maps {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  color: var(--ink);
}
</style>
