<script setup>
import { Plus, Sparkles } from 'lucide-vue-next'

const props = defineProps({
  modelValue: { type: Object, required: true },
  categories: { type: Array, required: true },
  minDate: { type: String, required: true },
  busy: Boolean,
})

const emit = defineEmits(['update:modelValue', 'publish', 'suggest', 'cancel'])
const locations = ['中美堂', '理工學院', '濟時樓', '國璽樓', '食科系館', '校門口', '線上任務']

// 回傳更新後的草稿，不直接修改上層傳入的物件。
function updateField(field, value) {
  emit('update:modelValue', { ...props.modelValue, [field]: value })
}
</script>

<template>
  <span class="eyebrow">SHARE A NEED, MAKE A CONNECTION</span>
  <h2>發布你的校園任務</h2>
  <p class="modal-intro">說清楚需要的幫忙，讓合適的同學找到你。</p>

  <form @submit.prevent="emit('publish')">
    <label class="form-field">
      任務名稱
      <input
        :value="modelValue.title"
        required
        maxlength="50"
        placeholder="例如：週五講座需要兩位報到小幫手"
        @input="updateField('title', $event.target.value)"
      />
    </label>

    <div class="form-grid">
      <label class="form-field">
        任務類型
        <select :value="modelValue.category" @change="updateField('category', $event.target.value)">
          <option v-for="category in categories" :key="category">{{ category }}</option>
        </select>
      </label>
      <label class="form-field">
        校園地點
        <select :value="modelValue.location" @change="updateField('location', $event.target.value)">
          <option v-for="location in locations" :key="location">{{ location }}</option>
        </select>
      </label>
    </div>

    <p class="prototype-note">
      {{ modelValue.location === '線上任務'
        ? '線上任務免定位，可直接開始。'
        : '實體任務需在地點周圍 150 公尺內定位打卡，定位誤差須在 100 公尺內。' }}
    </p>

    <div class="form-field">
      <div class="label-row">
        <label for="task-description">任務內容</label>
        <button type="button" class="suggest-button" @click="emit('suggest')">
          <Sparkles :size="14" />套用文案範本
        </button>
      </div>
      <textarea
        id="task-description"
        :value="modelValue.description"
        required
        minlength="10"
        maxlength="2000"
        rows="4"
        placeholder="請說明工作內容、集合地點與完成標準（至少 10 字）"
        @input="updateField('description', $event.target.value)"
      ></textarea>
    </div>

    <div class="form-grid">
      <label class="form-field">
        日期
        <input
          :value="modelValue.date"
          type="date"
          :min="minDate"
          required
          @input="updateField('date', $event.target.value)"
        />
      </label>
      <label class="form-field">
        時間
        <input
          :value="modelValue.time"
          required
          maxlength="40"
          placeholder="例如 13:00–16:00"
          @input="updateField('time', $event.target.value)"
        />
      </label>
    </div>

    <div class="form-grid three-col">
      <label class="form-field">
        {{ modelValue.category === '二手好物' ? '商品售價（NT$）' : '每人報酬（NT$）' }}
        <input
          :value="modelValue.reward"
          type="number"
          required
          min="0"
          max="100000"
          @input="updateField('reward', $event.target.value === '' ? '' : Number($event.target.value))"
        />
      </label>
      <label class="form-field">
        需求人數
        <input
          :value="modelValue.total"
          type="number"
          required
          min="1"
          max="100"
          @input="updateField('total', $event.target.value === '' ? '' : Number($event.target.value))"
        />
      </label>
      <label class="form-field">
        預計時數
        <input
          :value="modelValue.duration"
          type="number"
          required
          min="0"
          max="24"
          step="0.5"
          @input="updateField('duration', $event.target.value === '' ? '' : Number($event.target.value))"
        />
      </label>
    </div>

    <div class="form-checks">
      <label>
        <input
          :checked="modelValue.service"
          type="checkbox"
          @change="updateField('service', $event.target.checked)"
        />提供服務時數
      </label>
      <label>
        <input
          :checked="modelValue.urgent"
          type="checkbox"
          @change="updateField('urgent', $event.target.checked)"
        />標記為急件
      </label>
    </div>

    <slot name="storage-note">
      <p class="prototype-note">發布後儲存在此瀏覽器，其他使用者暫時無法看見。</p>
    </slot>
    <div class="modal-actions">
      <button type="button" class="button secondary" :disabled="busy" @click="emit('cancel')">取消</button>
      <button type="submit" class="button primary" :disabled="busy"><Plus :size="17" />{{ busy ? '發布中…' : '確認發布' }}</button>
    </div>
  </form>
</template>
