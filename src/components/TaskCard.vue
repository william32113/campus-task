<script setup>
import { Clock3, Leaf, MapPin, Star } from 'lucide-vue-next'

defineProps({
  task: { type: Object, required: true },
  categoryIcon: { type: [Object, Function], required: true },
})

// 卡片只顯示資料；開啟詳情交給上層處理。
const emit = defineEmits(['open'])

function formatMoney(value) {
  return Number(value).toLocaleString('zh-TW')
}
</script>

<template>
  <article
    class="task-card"
    tabindex="0"
    role="button"
    :aria-label="'查看任務：' + task.title"
    @click="emit('open', task)"
    @keydown.enter="emit('open', task)"
    @keydown.space.prevent="emit('open', task)"
  >
    <div class="card-top">
      <span class="category-badge" :class="task.color">
        <component :is="categoryIcon" :size="14" />
        {{ task.category }}
      </span>
      <span v-if="task.urgent" class="urgent-badge">急件</span>
      <span class="posted">{{ task.posted }}</span>
    </div>

    <h3>{{ task.title }}</h3>
    <p class="task-excerpt">{{ task.description }}</p>

    <div class="task-meta">
      <span><MapPin :size="15" />{{ task.location }}</span>
      <span><Clock3 :size="15" />{{ task.time }}</span>
    </div>

    <div class="card-reward">
      <div>
        <small>{{ task.category === '二手好物' ? '售價' : '任務報酬' }}</small>
        <strong>
          <span>NT$</span> {{ formatMoney(task.reward) }}
          <em>{{ task.category === '二手好物' ? '/ 組' : '/ 人' }}</em>
        </strong>
      </div>
      <span v-if="task.service" class="service-badge">
        <Leaf :size="13" />服務 {{ task.duration }} 小時
      </span>
    </div>

    <div class="capacity">
      <div>
        <span>
          已{{ task.category === '二手好物' ? '預約' : '接單' }}
          <strong>{{ task.joined }}</strong> / {{ task.total }} 人
        </span>
        <span :class="{ 'almost-full': task.total - task.joined <= 2 }">
          {{ task.joined >= task.total ? '名額已滿' : `剩 ${task.total - task.joined} 個名額` }}
        </span>
      </div>
      <div class="progress-track">
        <span :style="{ width: (task.joined / task.total * 100) + '%' }"></span>
      </div>
    </div>

    <footer class="card-footer">
      <span class="owner">
        <span class="avatar" :class="'avatar-' + task.color">{{ task.initials }}</span>
        {{ task.owner }}
      </span>
      <span class="rating"><Star :size="13" fill="currentColor" />{{ task.rating }}</span>
    </footer>
  </article>
</template>
