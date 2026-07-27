<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import BrandMark from '@/components/BrandMark.vue'
import { apiMessage } from '@/api/client'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const demos = [
  ['管理员', 'admin01'],
  ['教师', 'teacher01'],
  ['学生', 'student001'],
]

function choose(username: string) {
  form.username = username
  form.password = ''
}

async function submit() {
  if (!form.username || !form.password) return
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    const redirect = auth.user?.must_change_password
      ? '/change-password'
      : typeof route.query.redirect === 'string' ? route.query.redirect : auth.home
    await router.replace(redirect)
  } catch (error) {
    ElMessage.error(apiMessage(error))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="login-page">
    <section class="story">
      <div class="story-inner">
        <div class="wordmark"><BrandMark /><strong>知序教务</strong></div>
        <h1>让每一次教学记录，<br />清晰、可信、可追溯。</h1>
        <p>面向高校管理员、教师和学生的课表与成绩管理系统。</p>
        <div class="schedule-art" aria-hidden="true">
          <span v-for="i in 15" :key="i" :class="{ active: [2, 5, 8, 9, 13].includes(i) }" />
        </div>
      </div>
    </section>
    <section class="login-panel">
      <form class="login-form" @submit.prevent="submit">
        <h2>登录系统</h2>
        <p>使用演示账号体验不同角色的数据范围。</p>
        <label>用户名</label>
        <el-input v-model="form.username" size="large" autocomplete="username" />
        <label>密码</label>
        <el-input v-model="form.password" size="large" type="password" show-password autocomplete="current-password" />
        <el-button type="primary" size="large" native-type="submit" :loading="loading">安全登录</el-button>
        <div class="demo-title">快速选择演示角色</div>
        <div class="demo-list">
          <button v-for="[label, username] in demos" :key="username" type="button" @click="choose(username)">
            <span>{{ label }}</span><strong>{{ username }}</strong>
          </button>
        </div>
        <small>演示密码见 README；前端构建产物不包含默认密码。</small>
      </form>
    </section>
  </main>
</template>

<style scoped>
.login-page { display: grid; min-height: 100vh; grid-template-columns: minmax(420px, 1.2fr) minmax(420px, .8fr); background: white; }
.story { position: relative; overflow: hidden; padding: 64px 72px; background: #f3f8f8; }
.story::after { position: absolute; width: 430px; height: 430px; right: -180px; bottom: -130px; content: ""; border: 1px solid #c7e5e4; border-radius: 50%; }
.story-inner { position: relative; z-index: 1; max-width: 660px; }
.wordmark { display: flex; align-items: center; gap: 9px; font-size: 21px; letter-spacing: .05em; }
h1 { margin: 150px 0 24px; font-size: clamp(42px, 4.7vw, 66px); line-height: 1.18; letter-spacing: -.04em; color: var(--ink-950); }
.story p { max-width: 470px; color: var(--ink-600); font-size: 17px; line-height: 1.8; }
.schedule-art { display: grid; width: 430px; margin-top: 72px; grid-template-columns: repeat(5, 1fr); gap: 8px; transform: rotate(-4deg); }
.schedule-art span { height: 48px; border: 1px solid #cbdcde; background: rgba(255,255,255,.72); }
.schedule-art span.active { border-color: #86c5c3; background: #d8efee; }
.login-panel { display: grid; place-items: center; padding: 48px; }
.login-form { width: min(400px, 100%); }
.login-form h2 { margin: 0; font-size: 30px; }
.login-form > p { margin: 10px 0 34px; color: var(--ink-600); }
label { display: block; margin: 18px 0 8px; color: var(--ink-800); font-weight: 600; }
.el-button { width: 100%; margin-top: 24px; }
.demo-title { display: flex; align-items: center; gap: 14px; margin: 34px 0 14px; color: var(--ink-600); font-size: 12px; }
.demo-title::before, .demo-title::after { height: 1px; flex: 1; content: ""; background: var(--line); }
.demo-list { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.demo-list button { padding: 10px 8px; border: 1px solid var(--line); border-radius: 8px; background: white; cursor: pointer; }
.demo-list button:hover { border-color: var(--teal-600); background: var(--teal-050); }
.demo-list span, .demo-list strong { display: block; }
.demo-list span { color: var(--ink-600); font-size: 12px; }
.demo-list strong { margin-top: 4px; font-size: 12px; }
small { display: block; margin-top: 18px; color: var(--ink-400); text-align: center; line-height: 1.6; }
@media (max-width: 880px) {
  .login-page { grid-template-columns: 1fr; }
  .story { min-height: 260px; padding: 30px; }
  h1 { margin: 55px 0 14px; font-size: 36px; }
  .schedule-art { display: none; }
  .login-panel { padding: 36px 24px; }
}
</style>
