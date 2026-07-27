<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/api/client'
const summary = ref({ courses: 0, published_grades: 0, submitted_evaluations: 0 })
const grades = ref<any[]>([])
onMounted(async () => {
  const [summaryResponse, gradeResponse] = await Promise.all([
    api.get('/student/dashboard/summary'), api.get('/student/me/grades'),
  ])
  summary.value = summaryResponse.data.data
  grades.value = gradeResponse.data.data.slice(0, 5)
})
</script>
<template>
  <div class="page">
    <div class="page-heading"><div><h1>我的学习概览</h1><p>查看本学期课程、成绩和教学评价状态。</p></div></div>
    <section class="student-summary surface">
      <div><span>本学期课程</span><strong>{{ summary.courses }}</strong><small>门</small></div>
      <div><span>已发布成绩</span><strong>{{ summary.published_grades }}</strong><small>项</small></div>
      <div><span>已提交评价</span><strong>{{ summary.submitted_evaluations }}</strong><small>门</small></div>
    </section>
    <div class="student-grid">
      <section class="surface"><div class="surface-title">最近成绩 <RouterLink to="/student/grades">查看全部</RouterLink></div>
        <el-table :data="grades"><el-table-column prop="course_name" label="课程" /><el-table-column prop="usual_score" label="平时" /><el-table-column prop="exam_score" label="考试" /><el-table-column prop="final_score" label="总评" /></el-table>
      </section>
      <section class="surface notices"><div class="surface-title">学习提醒</div><p><strong>教学评价开放中</strong><span>请在截止日期前完成本学期课程评价。</span></p><p><strong>成绩信息可追溯</strong><span>如发现疑问，请联系任课教师复核。</span></p></section>
    </div>
  </div>
</template>
<style scoped>
.student-summary{display:grid;grid-template-columns:repeat(3,1fr);padding:22px 0}.student-summary>div{padding:0 28px;border-right:1px solid var(--line)}.student-summary>div:last-child{border:0}.student-summary span{display:block;color:var(--ink-600)}.student-summary strong{display:inline-block;margin-top:8px;font-size:32px}.student-summary small{margin-left:6px;color:var(--ink-600)}.student-grid{display:grid;grid-template-columns:1.6fr .7fr;gap:16px;margin-top:16px}.surface-title a{color:var(--teal-700);font-size:13px}.notices p{margin:0;padding:18px;border-bottom:1px solid var(--line-soft)}.notices strong,.notices span{display:block}.notices span{margin-top:6px;color:var(--ink-600);line-height:1.6}@media(max-width:800px){.student-grid{grid-template-columns:1fr}.student-summary{grid-template-columns:1fr}.student-summary>div{border:0;margin-bottom:18px}}
</style>

