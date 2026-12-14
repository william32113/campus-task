import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  // GitHub Pages 的專案網址位於 /campus-task/。
  base: '/campus-task/',
})
