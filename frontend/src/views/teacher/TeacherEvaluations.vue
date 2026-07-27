<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const classes = ref<any[]>([])
const classId = ref('')
const rows = ref<any[]>([])
const average = computed(() => rows.value.length
  ? (rows.value.reduce((sum, item) => sum + item.rating, 0) / rows.value.length).toFixed(2)
  : '—')

async function loadRows() {
  if (!classId.value) {
    rows.value = []
    return
  }
  try {
    rows.value = (await api.get(`/teacher/me/classes/${classId.value}/evaluations`)).data.data
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
onMounted(async () => {
  classes.value = (await api.get('/teacher/me/classes')).data.data
  classId.value = classes.value[0]?.id ?? ''
  await loadRows()
})
</script>

<template>
  <div class="page">
    <div class="page-heading">
      <div><h1>匿名教学评价</h1><p>只展示本人课程的匿名反馈，不返回评价学生身份。</p></div>
      <el-select v-model="classId" style="width: 300px" @change="loadRows">
        <el-option v-for="item in classes" :key="item.id" :label="`${item.course_name} · ${item.class_code}`" :value="item.id" />
      </el-select>
    </div>
    <section class="summary surface">
      <div><span>已提交评价</span><strong>{{ rows.length }}</strong></div>
      <div><span>平均评分</span><strong>{{ average }}</strong></div>
      <div><span>隐私保护</span><strong class="privacy">匿名展示</strong></div>
    </section>
    <section class="surface">
      <el-table :data="rows" empty-text="当前教学班暂无已提交评价">
        <el-table-column prop="rating" label="总体评分" width="110" />
        <el-table-column prop="teaching_attitude" label="教学态度" width="110" />
        <el-table-column prop="teaching_content" label="教学内容" width="110" />
        <el-table-column prop="teaching_method" label="教学方法" width="110" />
        <el-table-column prop="comment" label="匿名评价内容" min-width="280" />
        <el-table-column prop="submitted_at" label="提交时间" min-width="180" />
      </el-table>
    </section>
  </div>
</template>

<style scoped>
.summary { display: grid; grid-template-columns: repeat(3, 1fr); margin-bottom: 16px; padding: 18px 0; }
.summary > div { padding: 0 24px; border-right: 1px solid var(--line); }
.summary > div:last-child { border: 0; }
.summary span,.summary strong { display: block; }
.summary span { color: var(--ink-600); }
.summary strong { margin-top: 8px; font-size: 24px; }
.summary .privacy { color: var(--teal-700); font-size: 16px; }
</style>
