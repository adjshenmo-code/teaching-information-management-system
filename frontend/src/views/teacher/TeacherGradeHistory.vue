<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const classes = ref<any[]>([])
const classId = ref('')
const grades = ref<any[]>([])
const histories = ref<any[]>([])
const selected = ref<any>(null)

async function loadGrades() {
  histories.value = []
  selected.value = null
  if (!classId.value) return
  grades.value = (await api.get(`/teacher/me/classes/${classId.value}/grades`)).data.data
}
async function loadHistory(row: any) {
  if (!row) return
  try {
    selected.value = row
    histories.value = (
      await api.get(`/teacher/me/classes/${classId.value}/grades/${row.id}/history`)
    ).data.data
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
onMounted(async () => {
  classes.value = (await api.get('/teacher/me/classes')).data.data
  classId.value = classes.value[0]?.id ?? ''
  await loadGrades()
})
</script>

<template>
  <div class="page">
    <div class="page-heading">
      <div><h1>成绩历史</h1><p>查询本人操作范围内的成绩版本与修改原因。</p></div>
      <el-select v-model="classId" style="width: 300px" @change="loadGrades">
        <el-option v-for="item in classes" :key="item.id" :label="`${item.course_name} · ${item.class_code}`" :value="item.id" />
      </el-select>
    </div>
    <div class="history-grid">
      <section class="surface">
        <div class="surface-title">选择学生成绩</div>
        <el-table :data="grades" highlight-current-row @current-change="loadHistory">
          <el-table-column prop="student_no" label="学号" min-width="130" />
          <el-table-column prop="student_name" label="姓名" min-width="100" />
          <el-table-column prop="final_score" label="总评" width="90" />
          <el-table-column prop="version" label="版本" width="80" />
        </el-table>
      </section>
      <section class="surface">
        <div class="surface-title">{{ selected ? `${selected.student_name} 的修改记录` : '修改记录' }}</div>
        <el-table :data="histories" empty-text="选择左侧成绩查看历史">
          <el-table-column label="版本" width="90"><template #default="{ row }">v{{ row.from_version }} → v{{ row.to_version }}</template></el-table-column>
          <el-table-column label="总评变化" width="120"><template #default="{ row }">{{ row.old_final_score }} → {{ row.new_final_score }}</template></el-table-column>
          <el-table-column prop="reason" label="修改原因" min-width="160" />
          <el-table-column prop="created_at" label="时间" min-width="170" />
        </el-table>
      </section>
    </div>
  </div>
</template>

<style scoped>
.history-grid { display: grid; grid-template-columns: minmax(420px, .9fr) minmax(500px, 1.1fr); gap: 16px; }
@media (max-width: 1050px) { .history-grid { grid-template-columns: 1fr; } }
</style>
