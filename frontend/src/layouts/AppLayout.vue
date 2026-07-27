<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Calendar,
  DataAnalysis,
  DocumentChecked,
  Files,
  Grid,
  HomeFilled,
  Reading,
  School,
  Star,
  User,
} from '@element-plus/icons-vue'
import BrandMark from '@/components/BrandMark.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const collapsed = ref(false)

const menus = computed(() => {
  if (auth.user?.role === 'SYSTEM_ADMIN') {
    return [
      ['工作台', '/admin/dashboard', HomeFilled],
      ['用户管理', '/admin/users', User],
      ['课程管理', '/admin/courses', Reading],
      ['教学班', '/admin/teaching-classes', School],
      ['课表管理', '/admin/timetable', Calendar],
      ['成绩管理', '/admin/grades', DocumentChecked],
      ['教学评价', '/admin/evaluations', Star],
      ['导入任务', '/admin/import-jobs', Files],
      ['审计日志', '/admin/audit-logs', DataAnalysis],
    ]
  }
  if (auth.user?.role === 'TEACHER') {
    return [
      ['工作台', '/teacher/dashboard', HomeFilled],
      ['我的教学班', '/teacher/classes', School],
      ['学生评语', '/teacher/student-comments', User],
      ['教学评价', '/teacher/evaluations', Star],
      ['成绩历史', '/teacher/grade-history', DocumentChecked],
    ]
  }
  return [
    ['工作台', '/student/dashboard', HomeFilled],
    ['我的课表', '/student/timetable', Calendar],
    ['我的成绩', '/student/grades', DocumentChecked],
    ['教师评语', '/student/comments', User],
    ['教学评价', '/student/evaluations', Star],
  ]
})

async function signOut() {
  await auth.logout()
  await router.push('/login')
}
</script>

<template>
  <div class="app-shell" :class="{ 'is-collapsed': collapsed }">
    <aside class="sidebar">
      <div class="brand">
        <BrandMark />
        <strong>知序教务</strong>
      </div>
      <nav aria-label="主导航">
        <RouterLink
          v-for="[label, path, icon] in menus"
          :key="path as string"
          :to="path as string"
          class="nav-item"
          :class="{ active: route.path.startsWith(path as string) }"
        >
          <el-icon :size="19"><component :is="icon" /></el-icon>
          <span>{{ label }}</span>
        </RouterLink>
      </nav>
      <button class="collapse" type="button" @click="collapsed = !collapsed">
        <el-icon><Grid /></el-icon><span>收起侧边栏</span>
      </button>
    </aside>
    <main class="main">
      <header class="topbar">
        <button class="mobile-menu" type="button" aria-label="切换导航" @click="collapsed = !collapsed">
          <el-icon><Grid /></el-icon>
        </button>
        <div class="topbar-title">{{ route.meta.title ?? '知序教务' }}</div>
        <div class="topbar-actions">
          <el-select model-value="2025-2026学年 第二学期" style="width: 210px" aria-label="当前学期">
            <el-option label="2025-2026学年 第二学期" value="2025-2026学年 第二学期" />
          </el-select>
          <el-dropdown trigger="click">
            <button class="user-button" type="button">
              <span class="avatar">{{ auth.user?.username.slice(0, 1).toUpperCase() }}</span>
              <span>{{ auth.user?.username }}</span>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="signOut">安全退出</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app-shell { min-height: 100vh; padding-left: var(--sidebar); background: var(--white); transition: padding .2s ease; }
.sidebar {
  position: fixed; inset: 0 auto 0 0; z-index: 20; display: flex; width: var(--sidebar); flex-direction: column;
  border-right: 1px solid var(--line); background: var(--white); transition: width .2s ease;
}
.brand { display: flex; height: 66px; align-items: center; gap: 8px; padding: 0 20px; border-bottom: 1px solid var(--line); font-size: 19px; letter-spacing: .04em; white-space: nowrap; }
nav { flex: 1; padding: 12px 10px; }
.nav-item {
  display: flex; height: 46px; align-items: center; gap: 13px; margin: 3px 0; padding: 0 16px;
  border-left: 3px solid transparent; border-radius: 7px; color: var(--ink-800); font-weight: 550;
}
.nav-item:hover { background: var(--surface); }
.nav-item.active { border-left-color: var(--teal-600); background: var(--teal-050); color: var(--teal-700); }
.collapse { display: flex; height: 52px; align-items: center; gap: 10px; padding: 0 22px; border: 0; border-top: 1px solid var(--line); background: white; color: var(--ink-600); cursor: pointer; }
.topbar { display: flex; height: 66px; align-items: center; justify-content: space-between; padding: 0 26px; border-bottom: 1px solid var(--line); background: rgba(255,255,255,.97); }
.topbar-title { font-size: 18px; font-weight: 700; }
.topbar-actions { display: flex; align-items: center; gap: 20px; }
.user-button { display: flex; align-items: center; gap: 9px; border: 0; background: transparent; color: var(--ink-800); cursor: pointer; }
.avatar { display: grid; width: 34px; height: 34px; place-items: center; border-radius: 50%; background: var(--teal-600); color: white; font-weight: 700; }
.mobile-menu { display: none; border: 0; background: transparent; }
.is-collapsed { padding-left: 72px; }
.is-collapsed .sidebar { width: 72px; }
.is-collapsed .brand { padding: 0 18px; }
.is-collapsed .brand strong, .is-collapsed .nav-item span, .is-collapsed .collapse span { display: none; }
.is-collapsed .nav-item { justify-content: center; padding: 0; }
.is-collapsed .collapse { justify-content: center; padding: 0; }
@media (max-width: 780px) {
  .app-shell, .is-collapsed { padding-left: 0; }
  .sidebar { transform: translateX(-100%); width: var(--sidebar); box-shadow: var(--shadow); }
  .is-collapsed .sidebar { width: var(--sidebar); transform: translateX(0); }
  .is-collapsed .brand { padding: 0 20px; }
  .is-collapsed .brand strong, .is-collapsed .nav-item span, .is-collapsed .collapse span { display: inline; }
  .is-collapsed .nav-item { justify-content: flex-start; padding: 0 16px; }
  .mobile-menu { display: inline-grid; }
  .topbar { padding: 0 16px; }
  .topbar-title, .topbar-actions .el-select { display: none; }
}
</style>

