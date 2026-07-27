<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Calendar, Reading, School, User } from '@element-plus/icons-vue'
import { api } from '@/api/client'
import ActivityChart from '@/components/ActivityChart.vue'

const summary = ref({ teaching_classes: 0, timetable_entries: 0, teachers: 0, students: 0, pending_imports: 0 })
const audits = ref<any[]>([])
const router = useRouter()
const auditDialog = ref(false)
const selectedAudit = ref<any>(null)
function showAudit(row: any) {
  selectedAudit.value = row
  auditDialog.value = true
}
onMounted(async () => {
  const [summaryResponse, auditResponse] = await Promise.all([
    api.get('/admin/dashboard/summary'),
    api.get('/admin/audit-logs', { params: { page_size: 6 } }),
  ])
  summary.value = summaryResponse.data.data
  audits.value = auditResponse.data.data
})
const metrics = [
  ['开课教学班', 'teaching_classes', School, '较昨日 +2'],
  ['今日排课', 'timetable_entries', Reading, '覆盖一周课表'],
  ['授课教师', 'teachers', User, '全部账号有效'],
  ['在校学生', 'students', Calendar, '虚构演示数据'],
]
const tasks = [
  ['课表冲突待处理', '6', 'warning'],
  ['教师课表确认', '12', 'teal'],
  ['成绩录入待审核', '8', 'blue'],
  ['教学评价待发布', '10', 'violet'],
]
</script>

<template>
  <div class="page">
    <div class="page-heading">
      <div><h1>早上好，管理员</h1><p>这里是本学期教学运行的最新状态。</p></div>
      <div class="toolbar"><el-button @click="router.push('/admin/teaching-classes')">新建教学班</el-button><el-button type="primary" @click="router.push('/admin/import-jobs')">导入课表</el-button></div>
    </div>
    <section class="overview surface">
      <div class="surface-title">今日概览</div>
      <div class="metrics">
        <div v-for="[label, key, icon, note] in metrics" :key="key as string" class="metric">
          <el-icon :size="27"><component :is="icon" /></el-icon>
          <div><span>{{ label }}</span><strong>{{ summary[key as keyof typeof summary] }}</strong><small>{{ note }}</small></div>
        </div>
      </div>
    </section>
    <div class="dashboard-grid">
      <section class="surface">
        <div class="surface-title"><span>教学运行 <small>本周教学活动分布</small></span><el-button text @click="router.push('/admin/timetable')">按周查看</el-button></div>
        <ActivityChart />
      </section>
      <section class="surface tasks">
        <div class="surface-title"><span>演示提醒</span><a @click="router.push('/admin/import-jobs')">查看导入任务</a></div>
        <div v-for="[label, count, tone] in tasks" :key="label" class="task">
          <span class="task-icon" :class="`task-icon--${tone}`">!</span>
          <div><strong>{{ label }}</strong><small>需要管理员确认</small></div>
          <b>{{ count }}</b>
        </div>
      </section>
    </div>
    <section class="surface audit">
      <div class="surface-title">最近操作</div>
      <el-table :data="audits" style="width: 100%">
        <el-table-column prop="occurred_at" label="时间" min-width="170" />
        <el-table-column prop="actor_role" label="操作角色" min-width="130" />
        <el-table-column prop="action" label="操作类型" min-width="180" />
        <el-table-column prop="target_type" label="对象类型" min-width="130" />
        <el-table-column prop="result" label="结果" min-width="100" />
        <el-table-column label="操作" width="90"><template #default="{ row }"><el-button link type="primary" @click="showAudit(row)">查看</el-button></template></el-table-column>
      </el-table>
    </section>
    <el-dialog v-model="auditDialog" title="审计事件详情" width="560px">
      <el-descriptions v-if="selectedAudit" :column="1" border>
        <el-descriptions-item label="请求编号">{{ selectedAudit.request_id }}</el-descriptions-item>
        <el-descriptions-item label="操作">{{ selectedAudit.action }}</el-descriptions-item>
        <el-descriptions-item label="对象">{{ selectedAudit.target_type }} / {{ selectedAudit.target_id || '—' }}</el-descriptions-item>
        <el-descriptions-item label="请求">{{ selectedAudit.request_method }} {{ selectedAudit.request_path }}</el-descriptions-item>
        <el-descriptions-item label="结果">{{ selectedAudit.result }} ({{ selectedAudit.status_code }})</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<style scoped>
.overview { margin-bottom: 16px; }
.metrics { display: grid; grid-template-columns: repeat(4, 1fr); padding: 16px 0; }
.metric { display: flex; align-items: center; gap: 17px; padding: 4px 24px; border-right: 1px solid var(--line); }
.metric:last-child { border-right: 0; }
.metric .el-icon { color: var(--ink-800); }
.metric span, .metric strong, .metric small { display: block; }
.metric span { color: var(--ink-600); }
.metric strong { margin: 3px 0; font-size: 24px; }
.metric small { color: var(--teal-700); }
.dashboard-grid { display: grid; grid-template-columns: minmax(0, 1.9fr) minmax(280px, .85fr); gap: 16px; }
.surface-title small { margin-left: 8px; color: var(--ink-400); font-size: 12px; font-weight: 400; }
.surface-title a { color: var(--teal-700); font-size: 13px; }
.task { display: grid; grid-template-columns: 36px 1fr auto; align-items: center; gap: 10px; padding: 16px; border-bottom: 1px solid var(--line-soft); }
.task:last-child { border-bottom: 0; }
.task div strong, .task div small { display: block; }
.task div small { margin-top: 4px; color: var(--ink-400); }
.task b { color: var(--teal-700); font-size: 19px; }
.task-icon { display: grid; width: 34px; height: 34px; place-items: center; border-radius: 7px; background: var(--amber-100); color: var(--amber-600); font-weight: 800; }
.task-icon--teal { color: var(--teal-700); background: var(--teal-100); }
.task-icon--blue { color: #3c78ca; background: var(--blue-100); }
.task-icon--violet { color: #7153bc; background: #f0eafd; }
.audit { margin-top: 16px; }
@media (max-width: 1050px) { .metrics { grid-template-columns: repeat(2, 1fr); row-gap: 20px; } .metric:nth-child(2) { border-right: 0; } .dashboard-grid { grid-template-columns: 1fr; } }
@media (max-width: 620px) { .metrics { grid-template-columns: 1fr; } .metric { border-right: 0; } }
</style>
