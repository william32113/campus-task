<script setup>
import { ref } from 'vue'
import { GraduationCap } from 'lucide-vue-next'

defineProps({ busy: Boolean })
const emit = defineEmits(['login'])
const registering = ref(false)
const username = ref('')
const password = ref('')
const name = ref('')

function submit() {
  emit('login', {
    mode: registering.value ? 'register' : 'login',
    username: username.value,
    password: password.value,
    ...(registering.value ? { name: name.value } : {}),
  })
}
</script>

<template>
  <span class="login-mark"><GraduationCap :size="34" /></span>
  <h2>{{ registering ? '建立帳號' : '登入校內派工' }}</h2>
  <p class="modal-intro">目前提供專題測試帳號，尚未串接校方 M365 認證。</p>
  <form @submit.prevent="submit">
    <label class="form-field">
      帳號
      <input v-model="username" required minlength="3" maxlength="32" pattern="[a-zA-Z0-9_]+" autocomplete="username" placeholder="3–32 字，英數字或底線" :disabled="busy" />
    </label>
    <label v-if="registering" class="form-field">
      顯示名稱
      <input v-model="name" required maxlength="30" autocomplete="nickname" :disabled="busy" />
    </label>
    <label class="form-field">
      密碼
      <input v-model="password" type="password" required minlength="8" maxlength="128" :autocomplete="registering ? 'new-password' : 'current-password'" :disabled="busy" />
    </label>
    <button class="button primary full-width" type="submit" :disabled="busy">
      {{ busy ? '處理中…' : registering ? '建立帳號並登入' : '登入' }}
    </button>
  </form>
  <button class="button full-width" :disabled="busy" @click="registering = !registering; password = ''">
    {{ registering ? '已有帳號？登入' : '還沒有帳號？註冊' }}
  </button>
</template>
