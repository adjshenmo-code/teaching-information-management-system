<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api/client'

const router = useRouter()
const summary = ref({ classes: 0, students: 0, draft_grades: 0 })
const classes = ref<any[]>([])
onMounted(async () => {
  const [summaryResponse, classResponse] = await Promise.all([
    api.get('/teacher/dashboard/summary'), api.get('/teacher/me/classes'),
  ])
  summary.value = summaryResponse.data.data
  classes.value = classResponse.data.data
})
</script>

<template>
  <div class="page">
    <div class="page-heading"><div><h1>教师工作台</h1><p>聚焦本人任课班级、学生和成绩待办。</p></div></div>
    <section class="summary-rail surface">
      <div><span>任课教学班</span><strong>{{ summary.classes }}</strong></div>
      <div><span>在班学生</span><strong>{{ summary.students }}</strong></div>
      <div><span>待发布成绩</span><strong>{{ summary.draft_grades }}</strong></div>
      <div><span>成绩构成</span><strong class="formula">平时 40% · 考试 60%</strong></div>
    </section>
    <section class="surface class-section">
      <div class="surface-title">本学期教学班</div>
      <el-table :data="classes">
        <el-table-column prop="course_code" label="课程编号" />
        <el-table-column prop="course_name" label="课程名称" />
        <el-table-column prop="class_code" label="教学班" />
        <el-table-column prop="academic_year" label="学年" />
        <el-table-column label="操作" width="150"><template #default="{ row }"><el-button link type="primary" @click="router.push(`/teacher/classes/${row.id}/grades`)">进入成绩管理</el-button></template></el-table-column>
      </el-table>
    </section>
  </div>
</template>

<style scoped>
.summary-rail { display: grid; grid-template-columns: repeat(4,1fr); padding: 20px 0; }
.summary-rail > div { padding: 0 24px; border-right: 1px solid var(--line); }
.summary-rail > div:last-child { border: 0; }
.summary-rail span, .summary-rail strong { display: block; }
.summary-rail span { color: var(--ink-600); }.summary-rail strong { margin-top: 8px; font-size: 28px; }
.summary-rail .formula { font-size: 16px; color: var(--teal-700); }
.class-section { margin-top: 16px; }
@media (max-width: 760px) { .summary-rail { grid-template-columns: 1fr 1fr; gap: 24px 0; } }
</style>

