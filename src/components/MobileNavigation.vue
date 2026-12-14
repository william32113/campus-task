<script setup>
import { Compass, BriefcaseBusiness, Clock3, ShieldCheck } from 'lucide-vue-next'

defineProps({
  activeView: { type: String, required: true },
})

defineEmits(['navigate'])

const pages = [
  { view: 'explore', label: '探索任務', icon: Compass },
  { view: 'my', label: '我的任務', icon: BriefcaseBusiness },
  { view: 'hours', label: '時數與收入', icon: Clock3 },
  { view: 'credit', label: '信用與評價', icon: ShieldCheck },
]
</script>

<template>
  <nav class="mobile-navigation" aria-label="手機主要導覽">
    <button
      v-for="page in pages"
      :key="page.view"
      :aria-current="activeView === page.view ? 'page' : undefined"
      @click="$emit('navigate', page.view)"
    >
      <component :is="page.icon" :size="21" aria-hidden="true" />
      <span>{{ page.label }}</span>
    </button>
  </nav>
</template>
