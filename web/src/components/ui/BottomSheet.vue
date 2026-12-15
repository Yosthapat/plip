<script setup lang="ts">
import { onMounted, ref, useId } from 'vue'
import Icon from './Icon.vue'

/** A modal sheet from the bottom of the app column. Mount it to open it; it emits close. */
defineProps<{ title: string }>()
const emit = defineEmits<{ close: [] }>()

const dialog = ref<HTMLDialogElement | null>(null)
const titleId = useId()

onMounted(() => dialog.value?.showModal())

function onBackdrop(event: MouseEvent): void {
  if (event.target === dialog.value) emit('close')
}
</script>

<template>
  <dialog
    ref="dialog"
    class="sheet"
    :aria-labelledby="titleId"
    @cancel.prevent="emit('close')"
    @click="onBackdrop"
  >
    <div class="body">
      <header class="head">
        <h2 :id="titleId">{{ title }}</h2>
        <button type="button" class="close" aria-label="Close" @click="emit('close')">
          <Icon name="close" :size="20" />
        </button>
      </header>
      <slot />
    </div>
  </dialog>
</template>

<style scoped>
.sheet {
  width: 100%;
  max-width: 480px;
  max-height: 92dvh;
  margin: auto auto 0;
  padding: 0;
  border: 0;
  border-radius: 26px 26px 0 0;
  background: var(--bg);
  color: var(--ink);
}

.sheet::backdrop {
  background: rgba(20, 20, 20, 0.45);
}

.body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 20px 20px 28px;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--s3);
}

.head h2 {
  font-size: 30px;
}

.close {
  display: grid;
  place-items: center;
  flex: none;
  width: 44px;
  height: 44px;
  margin-right: -10px;
  border: 0;
  background: transparent;
}
</style>
