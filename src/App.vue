<script setup>
import { computed, ref, watch, nextTick, onBeforeUnmount, onMounted } from 'vue'
import LoginForm from './components/LoginForm.vue'
import MobileNavigation from './components/MobileNavigation.vue'
import { api, apiEnabled } from './services/api.js'
import { locateOnce } from './services/geolocation.js'
import TaskCard from './components/TaskCard.vue'
import PublishTaskForm from './components/PublishTaskForm.vue'
import { Search, Plus, LayoutGrid, BriefcaseBusiness, Clock3, ShieldCheck, Bell, ChevronDown, MapPin, Users, Star, X, Check, BookOpen, ClipboardList, HeartHandshake, ShoppingBag, SlidersHorizontal, CalendarDays, GraduationCap, LogOut, CheckCheck, Download, CircleHelp, Leaf, Wallet, CheckCircle2, UserRound, Compass, CircleCheck, MessageCircle } from 'lucide-vue-next'

const icons = { 跑腿代辦: ShoppingBag, 活動支援: Users, 問卷研究: ClipboardList, 二手好物: BookOpen, 專業協助: GraduationCap }
const categories = ['全部任務', ...Object.keys(icons)]
const now = new Date()
const today = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
const seed = [
  { id: 1, title: '迎新活動徵場佈工讀生', category: '活動支援', description: '系上迎新需要 6 位同學幫忙搬桌椅、貼指示牌，活動結束後一起復原場地。不需要經驗，當天會有人說明工作。請穿方便活動的衣服，能全程配合再接單。', location: '中美堂', date: today, time: '13:00–16:00', duration: 3, reward: 600, total: 6, joined: 3, urgent: true, service: true, owner: '資管系學會', initials: '資', color: 'purple', rating: '4.9', posted: '10 分鐘前' },
  { id: 2, title: '徵人幫買食科冰，送到理工學院', category: '跑腿代辦', description: '下午要待在實驗室，想請剛好經過食科的同學幫買一杯香草冰，送到理工學院門口。跑腿費 60 元，冰的錢另外給。接單後再確認取貨時間。', location: '理工學院', date: today, time: '14:00–15:00', duration: 0.5, reward: 60, total: 1, joined: 0, urgent: true, service: false, owner: '陳同學', initials: '陳', color: 'green', rating: '5.0', posted: '18 分鐘前' },
  { id: 3, title: '徵問卷填答：大學生數位工具使用習慣', category: '問卷研究', description: '論文研究需要在校大學生幫忙填問卷，內容是平常使用數位工具的習慣，大約 5 分鐘。資料只用於學術研究，完整填答後提供 30 元酬謝。', location: '線上任務', date: today, time: '時間彈性', duration: 0.1, reward: 30, total: 30, joined: 18, urgent: false, service: false, owner: '心理系研究團隊', initials: '心', color: 'blue', rating: '4.8', posted: '30 分鐘前' },
  { id: 4, title: '售演算法、資料結構課本，兩本 350 元', category: '二手好物', description: '上學期的課本，九成新，有一些鉛筆筆記。兩本一起賣 350 元，可以約在濟時樓面交。有興趣可先預約看書。', location: '濟時樓', date: today, time: '時間彈性', duration: 0, reward: 350, total: 1, joined: 0, urgent: false, service: false, owner: '林同學', initials: '林', color: 'orange', rating: '4.9', posted: '45 分鐘前' },
  { id: 5, title: '研討會徵報到工作人員 4 名', category: '活動支援', description: '工作是協助來賓簽到、發資料袋和引導入場。請提早 15 分鐘到國璽樓集合，現場會說明分工。有供午餐，可登記服務時數。', location: '國璽樓', date: today, time: '09:00–12:00', duration: 3, reward: 570, total: 4, joined: 1, urgent: false, service: true, owner: '管理學院', initials: '管', color: 'blue', rating: '4.9', posted: '1 小時前' },
  { id: 6, title: '找同學協助履歷排版', category: '專業協助', description: '履歷文字已經寫好，想找會排版的同學幫忙整理成一頁。預算 500 元，希望能提供 PDF 和可編輯檔，並包含一次修改。接單前可以先討論版面。', location: '線上任務', date: today, time: '時間彈性', duration: 2, reward: 500, total: 1, joined: 0, urgent: false, service: false, owner: '王同學', initials: '王', color: 'purple', rating: '4.7', posted: '2 小時前' },
]
function readSaved(key, fallback) { try { return JSON.parse(localStorage.getItem(key)) ?? fallback } catch { return fallback } }
const tasks = ref(readSaved('campus-tasks-v1', seed).map(task => {
  const sample = seed.find(item => item.id === task.id)
  return sample && !task.mine ? { ...task, title: sample.title, description: sample.description } : task
}))
const assignments = ref(readSaved('campus-assignments-v1', []))
const profile = ref(readSaved('campus-profile-v1', null))
const view = ref('explore')
const category = ref('全部任務')
const query = ref('')
const location = ref('所有地點')
const availability = ref('不限時間')
const sort = ref('recommended')
const serviceOnly = ref(false)
const urgentOnly = ref(false)
const modal = ref(null)
const selected = ref(null)
const notificationOpen = ref(false)
const toast = ref('')
const activeTab = ref('accepted')
const rating = ref(5)
const draft = ref(emptyDraft())
const busy = ref(false)
const locatingTaskId = ref(null)
const serverError = ref('')
const applicants = ref([])
const submissionTarget = ref(null)
const submissionText = ref('')
const reviewTarget = ref(null)
let refreshVersion = 0
let refreshTimer
if (apiEnabled) {
  tasks.value = []
  assignments.value = []
  profile.value = null
}

// API 模式的資料來自伺服器，瀏覽器展示資料不會自動上傳。
async function refreshServer() {
  const version = ++refreshVersion
  const token = api.token
  try {
    const nextTasks = await api.request('/tasks')
    const [nextProfile, nextAssignments, nextApplicants] = token
      ? await Promise.all([api.request('/me'), api.request('/me/assignments'), api.request('/me/applicants')])
      : [null, [], []]
    if (version !== refreshVersion || token !== api.token) return
    tasks.value = nextTasks
    profile.value = nextProfile
    assignments.value = nextAssignments
    applicants.value = nextApplicants
    serverError.value = ''
  } catch (error) {
    if (version !== refreshVersion || token !== api.token) return
    if (error.status === 401) {
      api.token = null
      profile.value = null
      assignments.value = []
      applicants.value = []
      tasks.value = tasks.value.map(task => ({ ...task, mine: false }))
    }
    serverError.value = error.message
    throw error
  }
}

async function serverAction(action) {
  if (busy.value) return
  busy.value = true
  try {
    await action()
  } catch (error) {
    if (error.status === 401) {
      api.token = null
      profile.value = null
      modal.value = 'login'
    }
    tell(error.message)
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  if (!apiEnabled) return
  refreshServer().catch(() => {})
  refreshTimer = setInterval(() => {
    if (!busy.value && !modal.value && !document.hidden) refreshServer().catch(() => {})
  }, 15000)
})
onBeforeUnmount(() => clearInterval(refreshTimer))

async function logoutAccount() {
  activeTab.value = 'accepted'
  if (apiEnabled) {
    if (api.token) await api.request('/auth/logout', { method: 'POST' }).catch(() => {})
    api.token = null
    profile.value = null
    assignments.value = []
    applicants.value = []
    tasks.value = tasks.value.map(task => ({ ...task, mine: false }))
    refreshServer().catch(() => {})
  } else {
    profile.value = null
    persist()
  }
  modal.value = null
  tell('已登出')
}

async function submitResult() {
  await serverAction(async () => {
    await api.request('/assignments/' + submissionTarget.value.id + '/submit', {
      method: 'POST', body: { text: submissionText.value },
    })
    modal.value = null
    await refreshServer()
    tell('已提交成果，等待發案者驗收')
  })
}

async function approveApplicant(assignment) {
  await serverAction(async () => {
    await api.request('/assignments/' + assignment.id + '/approve', { method: 'POST' })
    await refreshServer()
    tell('已驗收，可為接單同學評價')
  })
}

function reviewWorker(assignment) {
  reviewTarget.value = assignment
  selected.value = assignment.task
  rating.value = 5
  modal.value = 'review'
}

let toastTimer
let previousFocus
function dialogKeyboard(event) {
  if (!modal.value) return
  if (event.key === 'Escape') { if (!busy.value) modal.value = null; return }
  if (event.key !== 'Tab') return
  const controls = [...document.querySelectorAll('.modal button:not(:disabled), .modal input, .modal select, .modal textarea, .modal a[href]')].filter(el => el.offsetParent !== null)
  const first = controls[0], last = controls.at(-1)
  if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus() }
  if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus() }
}
watch(modal, async (value, oldValue) => {
  if (value && !oldValue) previousFocus = document.activeElement
  document.body.style.overflow = value ? 'hidden' : ''
  if (value) { document.addEventListener('keydown', dialogKeyboard); await nextTick(); document.querySelector('.modal-close')?.focus() }
  else { document.removeEventListener('keydown', dialogKeyboard); previousFocus?.focus() }
})
onBeforeUnmount(() => { clearTimeout(toastTimer); document.removeEventListener('keydown', dialogKeyboard); document.body.style.overflow = '' })
function emptyDraft() { return { title: '', category: '跑腿代辦', description: '', location: '中美堂', date: today, time: '時間彈性', duration: 1, reward: 100, total: 1, service: false, urgent: false } }
function persist() {
  if (apiEnabled) return
  localStorage.setItem('campus-tasks-v1', JSON.stringify(tasks.value))
  localStorage.setItem('campus-assignments-v1', JSON.stringify(assignments.value))
  localStorage.setItem('campus-profile-v1', JSON.stringify(profile.value))
}
function tell(message) { toast.value = message; clearTimeout(toastTimer); toastTimer = setTimeout(() => toast.value = '', 4500) }
function navigate(next) {
  view.value = next
  notificationOpen.value = false
  window.scrollTo({ top: 0, behavior: 'instant' })
}
function openTask(task) { selected.value = task; modal.value = 'detail' }
function requireLogin() { if (profile.value) return true; modal.value = 'login'; return false }
async function login(credentials) {
  if (apiEnabled) {
    await serverAction(async () => {
      const { mode, ...body } = credentials
      const result = await api.request('/auth/' + mode, { method: 'POST', body })
      api.token = result.token
      await refreshServer()
      modal.value = null
      tell('已登入')
    })
    return
  }
  profile.value = { name: '體驗同學', department: '輔仁大學・體驗帳號' }
  persist()
  modal.value = null
  tell('已進入體驗帳號')
}
function publishOpen() { if (!requireLogin()) return; draft.value = emptyDraft(); modal.value = 'publish' }
async function publish() {
  if (apiEnabled) {
    await serverAction(async () => {
      await api.request('/tasks', { method: 'POST', body: draft.value })
      modal.value = null
      navigate('my')
      activeTab.value = 'published'
      await refreshServer()
      tell('任務已發布')
    })
    return
  }
  tasks.value.unshift({ ...draft.value, id: Date.now(), owner: profile.value.name, initials: '我', color: 'green', rating: '新用戶', posted: '剛剛', joined: 0, mine: true })
  persist()
  modal.value = null
  navigate('my')
  activeTab.value = 'published'
  tell('任務已發布！可在「我發布的」查看')
}
function suggest() { if (!draft.value.title.trim()) { tell('先輸入任務名稱，就能產生文案範例'); return } draft.value.description = `【${draft.value.title}】\n招募 ${draft.value.total} 位同學協助，地點為${draft.value.location}，預計需要 ${draft.value.duration} 小時。\n\n工作內容：請補充具體事項及完成標準。\n集合方式：接單後確認集合位置與注意事項。\n報酬：每人 NT$${draft.value.reward}，驗收完成後結算。`; tell('已套用本機文案範本，可繼續修改（未串接 AI 服務）') }
function assignmentFor(id) { return assignments.value.find(a => a.taskId === id) }
async function accept() {
  if (!requireLogin()) return
  if (selected.value.mine || assignmentFor(selected.value.id) || selected.value.joined >= selected.value.total) return
  if (apiEnabled) {
    await serverAction(async () => {
      await api.request('/tasks/' + selected.value.id + '/accept', { method: 'POST' })
      activeTab.value = 'accepted'
      modal.value = null
      await refreshServer()
      tell('接單成功，可到我的任務查看')
    })
    return
  }
  assignments.value.push({ taskId: selected.value.id, status: '待執行', startedAt: null, finishedAt: null, rating: null })
  selected.value.joined++
  persist()
  modal.value = null
  tell('已加入任務，可到我的任務查看')
}
async function advance(assignment) {
  if (apiEnabled) {
    if (assignment.status === '待執行') {
      await serverAction(async () => {
        const task = tasks.value.find(item => item.id === assignment.taskId) || assignment.task
        let position
        if (task.location !== '線上任務') {
          locatingTaskId.value = assignment.id
          try {
            position = await locateOnce()
          } finally {
            locatingTaskId.value = null
          }
        }
        await api.request('/assignments/' + assignment.id + '/start', { method: 'POST', body: position })
        await refreshServer()
        tell(position ? '到點打卡成功，已開始任務' : '線上任務已開始，無需定位')
      })
    } else if (assignment.status === '執行中') {
      submissionTarget.value = assignment
      submissionText.value = ''
      modal.value = 'submit'
    } else if (assignment.status === '待評價') {
      reviewTarget.value = null
      selected.value = tasks.value.find(task => task.id === assignment.taskId) || assignment.task
      rating.value = 5
      modal.value = 'review'
    }
    return
  }
  if (assignment.status === '待執行') {
    assignment.status = '執行中'
    assignment.startedAt = new Date().toISOString()
  } else if (assignment.status === '執行中') {
    assignment.status = '待驗收'
    assignment.finishedAt = new Date().toISOString()
  } else if (assignment.status === '待驗收') {
    assignment.status = '待評價'
  } else if (assignment.status === '待評價') {
    reviewTarget.value = null
    selected.value = tasks.value.find(task => task.id === assignment.taskId)
    rating.value = 5
    modal.value = 'review'
  }
  persist()
}
async function submitReview() {
  if (apiEnabled) {
    const assignment = reviewTarget.value || assignmentFor(selected.value.id)
    await serverAction(async () => {
      await api.request('/assignments/' + assignment.id + '/reviews', {
        method: 'POST', body: { rating: rating.value },
      })
      modal.value = null
      reviewTarget.value = null
      await refreshServer()
      tell('評價已送出')
    })
    return
  }
  const assignment = assignmentFor(selected.value.id)
  assignment.status = '已完成'
  assignment.rating = rating.value
  persist()
  modal.value = null
  tell('評價已送出，體驗紀錄已更新')
}
const completed = computed(() => assignments.value.filter(a => a.status === '已完成').map(a => tasks.value.find(t => t.id === a.taskId)).filter(Boolean))
const hours = computed(() => completed.value.filter(t => t.service).reduce((sum, t) => sum + Number(t.duration), 0))
const earnings = computed(() => completed.value.filter(t => t.category !== '二手好物').reduce((sum, t) => sum + Number(t.reward), 0))
const activeCount = computed(() => assignments.value.filter(a => a.status !== '已完成').length)
const filtered = computed(() => { let result = tasks.value.filter(t => (category.value === '全部任務' || t.category === category.value) && (!query.value || `${t.title} ${t.description} ${t.owner} ${t.location}`.toLowerCase().includes(query.value.toLowerCase())) && (location.value === '所有地點' || t.location === location.value) && (availability.value === '不限時間' || (availability.value === '1 小時以內' ? t.duration <= 1 : t.time === '時間彈性')) && (!serviceOnly.value || t.service) && (!urgentOnly.value || t.urgent)); if (sort.value === 'reward') result = [...result].sort((a,b) => b.reward-a.reward); if (sort.value === 'latest') result = [...result].sort((a,b) => b.id-a.id); return result })
const myAssignments = computed(() => assignments.value.map(a => ({ ...a, task: tasks.value.find(t => t.id === a.taskId) })).filter(a => a.task))
const published = computed(() => tasks.value.filter(t => t.mine))
const spots = computed(() => tasks.value.reduce((sum,t) => sum + t.total-t.joined, 0))
function checkInText(assignment) {
  const record = assignment.checkIn
  const time = assignment.startedAt ? new Date(assignment.startedAt).toLocaleString('zh-TW', { hour12: false }) : ''
  return record.method === 'online' ? '線上任務・開始於 ' + time : '定位打卡・距離 ' + record.distanceMeters + ' 公尺，誤差約 ' + record.accuracyMeters + ' 公尺・' + time
}
function money(value) { return Number(value).toLocaleString('zh-TW') }
function exportHours() {
  const rows = [
    ['校內派工－服務時數紀錄（非校方正式證明）'],
    ['任務名稱', '地點', '服務時數', '完成日期'],
    ...completed.value.filter(task => task.service).map(task => [
      task.title, task.location, task.duration,
      assignmentFor(task.id).finishedAt?.slice(0, 10) || today,
    ]),
  ]
  function csvCell(value) {
    const text = String(value)
    // 使用者輸入的標題以純文字匯出，避免試算表將它當成公式。
    const safe = /^[=+\-@\t\r\n]/.test(text) ? "'" + text : text
    return '"' + safe.replaceAll('"', '""') + '"'
  }
  const csv = '\uFEFF' + rows.map(row => row.map(csvCell).join(',')).join('\r\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8;' }))
  const link = document.createElement('a')
  link.href = url
  link.download = '校內派工_服務時數.csv'
  link.click()
  URL.revokeObjectURL(url)
  tell('已匯出時數紀錄，正式證明需由校方核發')
}
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <a class="brand" href="#" @click.prevent="navigate('explore')"><span class="brand-icon"><GraduationCap :size="25" /></span><span>校內派工<small>CAMPUS TASK</small></span></a>
      <div class="campus-select"><span class="campus-dot"></span>輔仁大學 <span class="campus-tag">校園專區</span></div>
      <div class="nav-caption">你的校園工作站</div>
      <nav aria-label="主要導覽">
        <button :class="{active:view==='explore'}" @click="navigate('explore')"><Compass :size="21" />探索任務<span class="nav-count">{{ tasks.length }}</span></button>
        <button :class="{active:view==='my'}" @click="navigate('my')"><BriefcaseBusiness :size="21" />我的任務<span v-if="activeCount" class="nav-count">{{ activeCount }}</span></button>
        <button :class="{active:view==='hours'}" @click="navigate('hours')"><Clock3 :size="21" />時數與收入</button>
        <button :class="{active:view==='credit'}" @click="navigate('credit')"><ShieldCheck :size="21" />信用與評價</button>
      </nav>
      <div class="sidebar-note"><span class="note-icon"><Leaf :size="22" /></span><strong>第一次使用？</strong><p>先看看任務內容、時間和地點，<br>有空再接單。</p><button @click="modal='guide'">查看使用說明 <CircleHelp :size="15" /></button></div>
      <div class="sidebar-bottom"><div class="demo-label"><span></span>專題展示・互動原型</div><button class="profile" @click="profile ? modal='account' : modal='login'"><span class="avatar avatar-user">{{ profile ? '我' : '訪' }}</span><span><strong>{{ profile?.name || '訪客同學' }}</strong><small>{{ profile ? (apiEnabled ? '專題測試帳號' : '體驗帳號') : '登入，開始校園任務' }}</small></span><ChevronDown :size="16" /></button></div>
    </aside>

    <div class="workspace">
      <header class="topbar"><div class="breadcrumb"><span class="mobile-brand" aria-hidden="true"><GraduationCap :size="24" /></span><span>校園工作站</span><span class="slash">/</span><strong>{{ {explore:'探索任務',my:'我的任務',hours:'時數與收入',credit:'信用與評價'}[view] }}</strong></div><div class="header-actions"><span class="school-verified"><ShieldCheck :size="16" /> 輔大校園專區</span><div class="notification-wrap"><button class="icon-button" aria-label="通知" @click="notificationOpen=!notificationOpen"><Bell :size="21" /><span class="notification-dot"></span></button><div v-if="notificationOpen" class="notification-panel"><strong>校園通知</strong><p>歡迎來到校內派工！接單與任務更新會在這裡提醒你。</p><small>目前為展示模式，沒有外部即時通知。</small></div></div><span class="header-divider"></span><button class="avatar avatar-user" aria-label="帳號" @click="profile ? modal='account' : modal='login'">{{ profile ? '我' : '訪' }}</button></div></header>

      <main>
        <div v-if="apiEnabled" class="connection-banner" role="status">
          <span>{{ serverError || '共用資料模式・每 15 秒更新任務' }}</span>
          <button class="text-button" :disabled="busy" @click="refreshServer().catch(error => tell(error.message))">重新整理</button>
        </div>
        <template v-if="view==='explore'">
          <section class="page-heading"><div><div class="eyebrow">CAMPUS TASK</div><h1>探索任務<span class="heading-dot">.</span></h1><p>找校內工讀、跑腿代辦，也可以刊登二手書。</p></div><button class="button primary" @click="publishOpen"><Plus :size="19" />發布任務</button></section>

          <section class="hero"><div class="hero-copy"><div class="hero-kicker"><span></span>輔大校內任務平台</div><h2>有事找人幫，<br>有空<span>接個任務。</span></h2><p>活動缺人、文件代領、問卷找受試者，<br>先把時間、地點和報酬說清楚。</p><button class="hero-link" @click="modal='guide'">第一次使用？看操作說明 <span><Plus :size="16" /></span></button></div><div class="campus-art" aria-hidden="true"><div class="art-orbit orbit-one"></div><div class="art-orbit orbit-two"></div><div class="art-dot dot-one"></div><div class="art-dot dot-two"></div><div class="floating-tag tag-top"><span class="mini-icon"><Check :size="16" /></span>校內任務，集中查看</div><svg class="campus-svg" viewBox="0 0 440 270" fill="none"><ellipse cx="229" cy="231" rx="164" ry="21" fill="#285344"/><path d="m77 213 151-66 151 66-151 58z" fill="#507665"/><path d="m101 185 67-24v53l-67 26z" fill="#A9C3A4"/><path d="m168 161 54 23v53l-54-23z" fill="#739A7E"/><path d="m96 184 72-31 60 27-71 31z" fill="#E2E9C2"/><path d="m190 117 76-31v131l-76 31z" fill="#E8EBC9"/><path d="m266 86 66 29v130l-66-28z" fill="#AAC49C"/><path d="m183 113 82-35 76 33-83 36z" fill="#C4D598"/><path d="m211 71 55-23 42 19-55 24z" fill="#EFF2CE"/><path d="m211 71 42 20v41l-42-18z" fill="#D7E2B7"/><path d="m253 91 55-24v43l-55 22z" fill="#9EBB8D"/><path d="m211 71 55-44 42 40-55 24z" fill="#B2CD8B"/><path d="M266 27V7" stroke="#E4ECC5" stroke-width="3"/><path d="m267 8 25 8-25 7z" fill="#D8EF91"/><path d="m223 152 19-8v26l-19 8zM223 192l19-8v26l-19 8zM278 135l16 7v24l-16-7zM304 147l16 7v24l-16-7zM278 178l16 7v25l-16-7zM304 190l16 7v25l-16-7z" fill="#477261"/><path d="m116 196 13-5v17l-13 5zM141 186l13-5v17l-13 5z" fill="#527D67"/><path d="m164 231 25-10v22l-25 10z" fill="#355D4B"/><path d="m237 233 29-12 45 20-29 12z" fill="#789A72"/><path d="m249 244 18-7 30 13-18 7z" fill="#B7C8A2"/><path d="m123 229 61 28M332 218l-37 18" stroke="#C5D49D" stroke-width="4"/><path d="M77 197v31M354 192v34" stroke="#B8C591" stroke-width="5"/><ellipse cx="77" cy="181" rx="20" ry="30" fill="#9AB575"/><ellipse cx="354" cy="176" rx="21" ry="31" fill="#9AB575"/><ellipse cx="365" cy="190" rx="13" ry="20" fill="#B1CA83"/></svg><div class="floating-tag tag-bottom"><span class="avatar mini-avatar">林</span><div><strong>我下午沒課，可以幫忙。</strong><small>確認時間後再接單</small></div><HeartHandshake :size="21" /></div><span class="art-spark spark-one">✧</span><span class="art-spark spark-two">✦</span></div></section>

          <section class="overview" aria-label="任務概況"><div><span class="stat-icon mint"><BriefcaseBusiness :size="21" /></span><span><small>開放中的任務</small><strong>{{ tasks.filter(t=>t.joined<t.total).length }}<em>筆</em></strong></span><span class="stat-note">等你來幫忙</span></div><div><span class="stat-icon peach"><Users :size="21" /></span><span><small>還有這些好機會</small><strong>{{ spots }}<em>個名額</em></strong></span></div><div><span class="stat-icon lavender"><Clock3 :size="21" /></span><span><small>我的累積服務時數</small><strong>{{ hours }}<em>小時</em></strong></span><button class="text-button" @click="navigate('hours')">查看紀錄</button></div></section>

          <section class="task-browser"><div class="section-heading"><h2>找到適合你的任務 <span>FIND YOUR NEXT THING</span></h2><div class="live-caption"><span></span>校園任務持續更新</div></div><div class="category-tabs" role="tablist" aria-label="任務分類"><button v-for="c in categories" :key="c" role="tab" :aria-selected="category===c" :class="{selected:category===c}" @click="category=c"><LayoutGrid v-if="c==='全部任務'" :size="17" /><component v-else :is="icons[c]" :size="17" />{{ c }}<span v-if="c==='全部任務'">{{ tasks.length }}</span></button></div><div class="filter-row"><label class="search-box"><Search :size="19" /><input v-model="query" placeholder="搜尋任務、關鍵字或發案人…" aria-label="搜尋任務" /><button v-if="query" class="icon-button" aria-label="清除搜尋" @click="query=''"><X :size="16" /></button></label><label class="select-wrap"><MapPin :size="17" /><select v-model="location" aria-label="任務地點"><option>所有地點</option><option v-for="l in [...new Set(tasks.map(t=>t.location))]" :key="l">{{ l }}</option></select><ChevronDown :size="14" /></label><label class="select-wrap"><CalendarDays :size="17" /><select v-model="availability" aria-label="可用時間"><option>不限時間</option><option>1 小時以內</option><option>時間彈性</option></select><ChevronDown :size="14" /></label><button class="filter-toggle" :class="{enabled:serviceOnly}" :aria-pressed="serviceOnly" @click="serviceOnly=!serviceOnly"><SlidersHorizontal :size="17" />服務時數</button></div><div class="results-row"><div>共 <strong>{{ filtered.length }}</strong> 筆任務 <button class="urgent-filter" :class="{enabled:urgentOnly}" :aria-pressed="urgentOnly" @click="urgentOnly=!urgentOnly"><span class="checkbox"><Check v-if="urgentOnly" :size="11" /></span>只看急件</button></div><label>排序：<select v-model="sort" aria-label="任務排序"><option value="recommended">為你推薦</option><option value="latest">最新發布</option><option value="reward">金額由高到低</option></select><ChevronDown :size="13" /></label></div>

          <div v-if="filtered.length" class="task-grid">
            <TaskCard
              v-for="task in filtered"
              :key="task.id"
              :task="task"
              :category-icon="icons[task.category]"
              @open="openTask"
            />
          </div>
          <div v-else class="empty-state"><Search :size="34" /><h3>還沒有符合的任務</h3><p>換個關鍵字，或調整地點和時間再試試。</p><button class="button secondary" @click="query='';category='全部任務';location='所有地點';availability='不限時間';serviceOnly=false;urgentOnly=false">清除篩選條件</button></div>
          <div class="list-end"><span></span>每一份幫忙，都讓校園更好一點。<span></span></div></section>
        </template>

        <template v-else-if="view==='my'"><section class="page-heading"><div><div class="eyebrow">YOUR CAMPUS JOURNEY</div><h1>我的任務<span class="heading-dot">.</span></h1><p>從接單到完成，每一步都在這裡。</p></div><button class="button primary" @click="publishOpen"><Plus :size="18" />發布任務</button></section><div class="page-tabs"><button :class="{selected:activeTab==='accepted'}" @click="activeTab='accepted'">我接的任務 <span>{{ myAssignments.length }}</span></button><button :class="{selected:activeTab==='published'}" @click="activeTab='published'">我發布的 <span>{{ published.length }}</span></button></div><div v-if="!profile" class="info-banner"><ShieldCheck :size="20" />{{ apiEnabled ? '登入後即可發布與接單。' : '目前使用訪客模式。登入體驗帳號即可操作任務。' }}<button class="text-button" @click="modal='login'">開始體驗</button></div><template v-if="activeTab==='accepted' && myAssignments.length"><article v-for="a in myAssignments" :key="a.taskId" class="my-task"><div class="my-task-main"><span class="category-badge" :class="a.task.color">{{ a.task.category }}</span><h3><button @click="openTask(a.task)">{{ a.task.title }}</button></h3><p><MapPin :size="15" />{{ a.task.location }}<span>NT$ {{ money(a.task.reward) }}</span></p><p v-if="apiEnabled && a.status === '待執行' && a.task.location !== '線上任務'" class="check-in-record">按下打卡時定位一次，需在地點周圍 150 公尺內。只保存距離、精度及時間，不保存原始座標。</p><p v-if="a.checkIn" class="check-in-record">{{ checkInText(a) }}</p></div><div class="my-task-action"><span class="status-pill" :class="{done:a.status==='已完成'}">{{ a.status }}</span><button v-if="a.status!=='已完成'" class="button secondary" :disabled="busy || (apiEnabled && a.status === '待驗收')" @click="advance(assignments.find(item=>item.taskId===a.taskId))">{{ {'待執行':apiEnabled?(locatingTaskId===a.id?'定位中…':a.task.location==='線上任務'?'開始任務':'到點打卡'):'體驗到點打卡','執行中':'提交完成','待驗收':apiEnabled?'等待發案者驗收':'模擬發案者驗收','待評價':'評價並結算'}[a.status] }}</button><span v-else class="subtle"><CircleCheck :size="16" />已完成結算</span></div></article><p class="prototype-note">{{ apiEnabled ? '接單 → 到點打卡（線上任務免定位）→ 提交成果 → 發案者驗收 → 雙方評價。服務時數非校方正式證明，金額非線上付款。' : '展示流程：接單 → 體驗打卡 → 提交完成 → 模擬驗收 → 評價結算。金額與時數僅作原型演示。' }}</p></template><template v-else-if="activeTab==='published' && published.length"><article v-for="task in published" :key="task.id" class="my-task"><div class="my-task-main"><span class="category-badge green">{{ task.category }}</span><h3>{{ task.title }}</h3><p><MapPin :size="15" />{{ task.location }}<span>接單 {{ task.joined }} / {{ task.total }} 人</span></p></div><button class="button secondary" @click="openTask(task)">查看詳情</button>
          <div v-if="apiEnabled" class="applicant-list">
            <p v-if="!applicants.some(a => a.taskId === task.id)" class="prototype-note">尚無同學接單。</p>
            <section v-for="applicant in applicants.filter(a => a.taskId === task.id)" :key="applicant.id" class="applicant-row">
              <div><strong>{{ applicant.workerName }}</strong><span class="status-pill">{{ applicant.status }}</span><p v-if="applicant.checkIn" class="check-in-record">{{ checkInText(applicant) }}</p><p v-if="applicant.submission">成果：{{ applicant.submission }}</p></div>
              <button v-if="applicant.status === '待驗收'" class="button primary" :disabled="busy" @click="approveApplicant(applicant)">確認驗收</button>
              <button v-if="['待評價','已完成'].includes(applicant.status) && !applicant.ownerRating" class="button secondary" :disabled="busy" @click="reviewWorker(applicant)">評價接單者</button>
              <span v-if="applicant.ownerRating" class="subtle">已評價 {{ applicant.ownerRating }} 星</span>
            </section>
          </div></article></template><div v-else class="empty-state large-empty"><BriefcaseBusiness :size="40" /><h3>{{ activeTab==='accepted'?'你的下一個小小成就，從這裡開始':'把你的需要，交給校園裡的夥伴' }}</h3><p>{{ activeTab==='accepted'?'挑一個適合空堂的任務，開始累積校園經驗。':'發布任務，清楚設定地點、報酬和需要的人數。' }}</p><button class="button primary" @click="activeTab==='accepted'?navigate('explore'):publishOpen()">{{ activeTab==='accepted'?'探索任務':'發布第一個任務' }}</button></div></template>

        <template v-else-if="view==='hours'"><section class="page-heading"><div><div class="eyebrow">EVERY LITTLE EFFORT COUNTS</div><h1>時數與收入<span class="heading-dot">.</span></h1><p>每一份付出，都值得好好記錄。</p></div><button class="button secondary" @click="exportHours"><Download :size="18" />匯出時數紀錄</button></section><div class="ledger-stats"><div><span class="stat-icon mint"><Leaf :size="24" /></span><p>累積服務時數</p><strong>{{ hours }}<small>小時</small></strong></div><div><span class="stat-icon peach"><Wallet :size="24" /></span><p>累積任務收入</p><strong><small>NT$</small> {{ money(earnings) }}</strong></div><div><span class="stat-icon lavender"><CheckCheck :size="24" /></span><p>已完成任務</p><strong>{{ completed.length }}<small>筆</small></strong></div></div><div class="info-banner"><CircleHelp :size="20" />{{ apiEnabled ? '這裡記錄已完成任務的時數與約定報酬。服務時數需另經校方認可，報酬尚未串接金流。' : '這是體驗帳本。正式服務時數需經發案單位與校方認可，報酬尚未串接金流。' }}</div><h2 class="content-title">完成紀錄</h2><div v-if="!completed.length" class="empty-state"><Clock3 :size="36" /><h3>準備累積第一份紀錄</h3><p>完成任務並經過驗收評價後，紀錄就會出現在這裡。</p><button class="button secondary" @click="navigate('explore')">看看有哪些任務</button></div><div v-else class="record-list"><article v-for="task in completed" :key="task.id"><span class="stat-icon mint"><Check :size="20" /></span><div><strong>{{ task.title }}</strong><small>{{ assignmentFor(task.id).finishedAt?.slice(0,10) }} · {{ task.location }}</small></div><span>{{ task.service ? `${task.duration} 小時 / ` : '' }}{{ task.category === '二手好物' ? '二手交易' : `NT$ ${money(task.reward)}` }}</span></article></div></template>

        <template v-else-if="view==='credit'"><section class="page-heading"><div><div class="eyebrow">GOOD WORK BUILDS TRUST</div><h1>信用與評價<span class="heading-dot">.</span></h1><p>把每一次認真，累積成值得信賴的你。</p></div></section><div class="trust-card"><span class="trust-symbol"><ShieldCheck :size="46" /></span><div><span class="eyebrow">我的校園信用</span><h2>{{ completed.length ? '正在累積好評' : '從第一個任務開始' }}</h2><p>已完成 {{ completed.length }} 筆任務・已送出 {{ assignments.filter(a=>a.rating).length }} 則評價</p></div><span class="trust-badge">{{ profile ? (apiEnabled ? '專題測試帳號' : '體驗帳號') : '尚未登入' }}</span></div><div class="feature-grid"><article><UserRound :size="26" /><h3>校園身分認證</h3><p>規劃透過輔大 M365 驗證在校身分。目前原型僅提供體驗帳號。</p></article><article><Star :size="26" /><h3>雙向互評</h3><p>發案者與接案者完成後相互評價，讓每一次合作都有依據。</p></article><article><MapPin :size="26" /><h3>執行過程留紀錄</h3><p>實體任務在地點周圍 150 公尺內定位打卡，線上任務免定位。定位結果仍需配合成果驗收。</p></article></div><h2 class="content-title">我送出的評價</h2><div v-if="!completed.length" class="empty-state"><MessageCircle :size="36" /><h3>認真的合作，值得一個好評</h3><p>完成第一筆任務後，就能留下你的合作評價。</p></div><div v-else class="record-list"><article v-for="task in completed" :key="task.id"><span class="avatar" :class="'avatar-'+task.color">{{ task.initials }}</span><div><strong>{{ task.owner }}</strong><small>{{ task.title }}</small></div><span class="review-stars">{{ '★'.repeat(assignmentFor(task.id).rating) }}</span></article></div></template>
        <footer class="site-footer"><span><GraduationCap :size="17" /> CAMPUS TASK</span><span>串起每一個校園需要。</span><button @click="modal='about'">關於校內派工</button></footer>
      </main>
    </div>

    <MobileNavigation :active-view="view" @navigate="navigate" />

    <div v-if="modal" class="modal-backdrop" @click.self="!busy && (modal=null)" @keydown.esc="!busy && (modal=null)"><section class="modal" :class="{'wide-modal':modal==='publish'}" role="dialog" aria-modal="true" :aria-label="{detail:'任務詳情',publish:'發布任務',login:apiEnabled?'登入帳號':'登入體驗帳號',review:'任務評價',guide:'使用指南',about:'關於校內派工',account:'我的帳號',submit:'提交成果'}[modal]"><button class="modal-close icon-button" :disabled="busy" aria-label="關閉視窗" @click="modal=null"><X :size="22" /></button>
      <template v-if="modal==='detail' && selected"><span class="category-badge" :class="selected.color"><component :is="icons[selected.category]" :size="15" />{{ selected.category }}</span><h2>{{ selected.title }}</h2><div class="detail-owner"><span class="avatar" :class="'avatar-'+selected.color">{{ selected.initials }}</span><span>{{ selected.owner }}</span><span class="rating"><Star :size="14" fill="currentColor" />{{ selected.rating }}</span></div><div class="detail-facts"><div><MapPin :size="18" /><span>任務地點<strong>{{ selected.location }}</strong></span></div><div><CalendarDays :size="18" /><span>日期與時間<strong>{{ selected.date }}<br>{{ selected.time }}</strong></span></div><div><Users :size="18" /><span>任務名額<strong>{{ selected.joined }} / {{ selected.total }} 人</strong></span></div><div><Wallet :size="18" /><span>{{ selected.category==='二手好物'?'商品售價':'每人報酬' }}<strong>NT$ {{ money(selected.reward) }}</strong></span></div></div><p v-if="apiEnabled" class="prototype-note">{{ selected.location === '線上任務' ? '線上任務可直接開始，無需定位。' : '開始任務時需允許定位：距離地點 150 公尺內、定位誤差 100 公尺內可打卡。只保存打卡距離、精度與時間，不保存原始座標。' }}</p><h3 class="detail-section-title">任務內容</h3><p class="detail-description">{{ selected.description }}</p><div v-if="selected.service" class="info-banner"><Leaf :size="18" />完成可累積 {{ selected.duration }} 小時體驗服務紀錄</div><p v-if="selected.category==='二手好物'" class="prototype-note">這是一筆二手商品交易，金額為售價，並非接案收入。</p><div class="modal-actions"><button class="button secondary" @click="modal=null">再看看</button><button class="button primary" :disabled="busy || selected.mine || !!assignmentFor(selected.id) || selected.joined>=selected.total" @click="accept">{{ selected.mine?'這是我發布的任務':assignmentFor(selected.id)?'已加入這個任務':selected.joined>=selected.total?'名額已滿':selected.category==='二手好物'?'預約商品':'我要接單' }}</button></div></template>
      <LoginForm v-else-if="modal === 'login' && apiEnabled" :busy="busy" @login="login" />
      <template v-else-if="modal==='login'"><span class="login-mark"><GraduationCap :size="34" /></span><div class="eyebrow">WELCOME TO CAMPUS TASK</div><h2>校園裡，互相幫一把。</h2><p class="modal-intro">登入後，就能發布任務、接單，<br>累積屬於你的校園經驗。</p><div class="auth-note"><ShieldCheck :size="22" /><div><strong>校內 M365 認證・規劃中</strong><p>正式登入需串接校方 Microsoft Entra ID。此版本不收集學號或密碼。</p></div></div><button class="button primary full-width" @click="login">使用體驗帳號</button><p class="prototype-note">資料只儲存在目前瀏覽器，不會傳送至校方。</p></template>
      <PublishTaskForm
        v-else-if="modal === 'publish'"
        v-model="draft"
        :categories="Object.keys(icons)"
        :min-date="today"
        :busy="busy"
        @publish="publish"
        @suggest="suggest"
        @cancel="modal = null"
      >
        <template v-if="apiEnabled" #storage-note>
          <p class="prototype-note">任務將發布到共用平台。服務時數須另經校方認可，報酬由雙方自行結算。</p>
        </template>
      </PublishTaskForm>
      <template v-else-if="modal === 'submit'">
        <h2>提交任務成果</h2>
        <p class="modal-intro">說明已完成的工作，送出後由發案者驗收。</p>
        <form @submit.prevent="submitResult">
          <label class="form-field">完成說明<textarea v-model="submissionText" required maxlength="2000" rows="5"></textarea></label>
          <div class="modal-actions"><button class="button primary" type="submit" :disabled="busy">送出成果</button></div>
        </form>
      </template>
      <template v-else-if="modal==='review'"><span class="login-mark"><Star :size="32" /></span><h2>這次合作還順利嗎？</h2><p class="modal-intro">為「{{ reviewTarget ? reviewTarget.workerName : selected.owner }}」留下評價。</p><div class="star-picker"><button v-for="n in 5" :key="n" :aria-label="n+' 顆星'" @click="rating=n"><Star :size="34" :fill="n<=rating?'currentColor':'none'" /></button></div><p class="centered">{{ rating }} / 5 顆星</p><button class="button primary full-width" :disabled="busy" @click="submitReview">送出評價並完成結算</button></template>
      <template v-else-if="modal==='guide'"><span class="eyebrow">HOW IT WORKS</span><h2>把空堂，變成一點可能。</h2><div class="guide-steps"><div><span><UserRound :size="22" /></span><section><h3>先認識彼此</h3><p>{{ apiEnabled ? '註冊專題測試帳號，尚未串接校方 M365 認證。' : '使用體驗帳號開始；正式版規劃串接輔大 M365 校內認證。' }}</p></section></div><div><span><Search :size="22" /></span><section><h3>找到剛剛好的任務</h3><p>依地點、空堂與興趣篩選，確認報酬和人數後接單。</p></section></div><div><span><CheckCircle2 :size="22" /></span><section><h3>完成幫忙，累積信任</h3><p>打卡、提交成果、驗收互評，將每一次付出記入帳本。</p></section></div></div><button class="button primary full-width" @click="modal=null;navigate('explore')">開始探索</button></template>
      <template v-else-if="modal==='about'"><span class="login-mark"><GraduationCap :size="34" /></span><h2>校內派工 Campus Task</h2><p class="detail-description">從校園裡的真實需要出發，串起跑腿代辦、活動支援、問卷研究、二手書交易與專長分享。讓徵人進度更透明，讓空堂時間更有價值。</p><div class="auth-note"><Leaf :size="24" /><div><strong>校園專題互動原型</strong><p>{{ apiEnabled ? '使用 Vue、FastAPI 與 MariaDB。已支援共用任務、帳號及驗收流程；已加入定位打卡；M365 與金流尚未串接。' : '依校內派工提案製作的前端展示模式，任務資料只儲存在目前瀏覽器。' }}</p></div></div><p class="prototype-note">{{ apiEnabled ? '任務由使用者發布，帳號尚未經校方認證。文案範本未呼叫 AI 模型。' : '初始任務、人物與評分皆為展示資料；文案範本未呼叫 AI 模型。' }}</p></template>
      <template v-else-if="modal==='account'"><span class="avatar avatar-user account-avatar">我</span><h2>{{ profile.name }}</h2><p class="modal-intro">{{ profile.department }}</p><div class="auth-note"><ShieldCheck :size="24" /><div><strong>{{ apiEnabled ? '專題測試帳號' : '目前是體驗帳號' }}</strong><p>{{ apiEnabled ? '帳號與任務資料保存在專題伺服器，尚未經過校方身分認證。' : '尚未經過校方身分認證。任務資料僅存於此瀏覽器。' }}</p></div></div><button class="button secondary full-width" @click="logoutAccount"><LogOut :size="18" />{{ apiEnabled ? '登出' : '登出體驗帳號' }}</button></template>
    </section></div>
    <Transition name="toast"><div v-if="toast" class="toast-message" role="status"><CheckCircle2 :size="20" />{{ toast }}</div></Transition>
  </div>
</template>
