<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const route = useRoute()
const router = useRouter()
const rows = ref<any[]>([])
const classes = ref<any[]>([])
const loading = ref(false)
const dialog = ref(false)
const historyDialog = ref(false)
const historyRows = ref<any[]>([])
const selected = ref<any>(null)
const keyword = ref('')
const statusFilter = ref('')
const form = reactive({ usual_score: 0, exam_score: 0, reason: '' })
const classId = computed(() => route.params.id as string)
const currentClass = computed(() => classes.value.find((item) => item.id === classId.value))
const finalScore = computed(() => (Number(form.usual_score) * .4 + Number(form.exam_score) * .6).toFixed(2))
const filteredRows = computed(() => rows.value.filter((row) => {
  const matchesKeyword = !keyword.value
    || row.student_no.includes(keyword.value)
    || row.student_name.includes(keyword.value)
  const matchesStatus = !statusFilter.value || row.status === statusFilter.value
  return matchesKeyword && matchesStatus
}))

async function load() {
  loading.value = true
  try {
    const [gradeResponse, classResponse, studentResponse] = await Promise.all([
      api.get(`/teacher/me/classes/${classId.value}/grades`),
      api.get('/teacher/me/classes'),
      api.get(`/teacher/me/classes/${classId.value}/students`),
    ])
    const gradeMap = new Map(gradeResponse.data.data.map((item: any) => [item.student_id, item]))
    rows.value = studentResponse.data.data.map((student: any) => gradeMap.get(student.id) ?? {
      id: null,
      student_id: student.id,
      student_no: student.student_no,
      student_name: student.name,
      usual_score: '—',
      exam_score: '—',
      final_score: '—',
      status: 'NOT_RECORDED',
      version: 0,
      updated_at: null,
    })
    classes.value = classResponse.data.data
  } catch (error) { ElMessage.error(apiMessage(error)) } finally { loading.value = false }
}
function edit(row: any) {
  selected.value = row
  Object.assign(form, {
    usual_score: row.id ? Number(row.usual_score) : 0,
    exam_score: row.id ? Number(row.exam_score) : 0,
    reason: '',
  })
  dialog.value = true
}
async function save() {
  if (!selected.value) return
  try {
    if (selected.value.id) {
      await api.patch(`/teacher/me/classes/${classId.value}/grades/${selected.value.id}`, {
        usual_score: form.usual_score, exam_score: form.exam_score, reason: form.reason, version: selected.value.version,
      })
    } else {
      await api.post(`/teacher/me/classes/${classId.value}/grades`, {
        student_id: selected.value.student_id,
        usual_score: form.usual_score,
        exam_score: form.exam_score,
      })
    }
    ElMessage.success('成绩与修改历史已保存')
    dialog.value = false
    await load()
  } catch (error) { ElMessage.error(apiMessage(error)) }
}
async function showHistory(row: any) {
  try {
    const response = await api.get(`/teacher/me/classes/${classId.value}/grades/${row.id}/history`)
    historyRows.value = response.data.data
    selected.value = row
    historyDialog.value = true
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
async function publish(row: any) {
  try {
    await api.post(`/teacher/me/classes/${classId.value}/grades/${row.id}/publish`, {
      version: row.version,
      reason: '教师确认发布成绩',
    })
    ElMessage.success('成绩已发布，学生现在可以查询')
    await load()
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
onMounted(load)
</script>

<template>
  <div class="page grade-page">
    <div class="page-heading">
      <div><h1>{{ currentClass?.course_name ?? '教学班成绩' }} · {{ currentClass?.class_code }}</h1><p>总评成绩由后端按平时 40% + 考试 60% 自动计算。</p></div>
      <el-button @click="router.push('/teacher/classes')">返回教学班</el-button>
    </div>
    <section class="summary surface">
      <div><span>学生人数</span><strong>{{ rows.length }}</strong></div>
      <div><span>已发布</span><strong>{{ rows.filter(r => r.status === 'PUBLISHED').length }}</strong></div>
      <div><span>草稿</span><strong>{{ rows.filter(r => r.status === 'DRAFT').length }}</strong></div>
      <div><span>已锁定</span><strong>{{ rows.filter(r => r.status === 'LOCKED').length }}</strong></div>
      <div><span>成绩构成</span><strong class="rule">平时 40%　考试 60%</strong></div>
    </section>
    <section class="surface table">
      <div class="table-tools"><el-input v-model="keyword" placeholder="学号或姓名" style="width: 220px" /><el-select v-model="statusFilter" clearable placeholder="全部状态" style="width: 160px"><el-option label="未录入" value="NOT_RECORDED" /><el-option label="草稿" value="DRAFT" /><el-option label="已发布" value="PUBLISHED" /><el-option label="已锁定" value="LOCKED" /></el-select><span /><el-button @click="load">刷新</el-button></div>
      <el-table v-loading="loading" :data="filteredRows">
        <el-table-column prop="student_no" label="学号" min-width="130" /><el-table-column prop="student_name" label="姓名" min-width="100" />
        <el-table-column prop="usual_score" label="平时成绩（40%）" min-width="130" /><el-table-column prop="exam_score" label="考试成绩（60%）" min-width="130" />
        <el-table-column prop="final_score" label="总评成绩" min-width="110" />
        <el-table-column label="状态" width="100"><template #default="{ row }"><span class="status" :class="`status--${row.status.toLowerCase()}`">{{ row.status }}</span></template></el-table-column>
        <el-table-column prop="updated_at" label="更新时间" min-width="170" />
        <el-table-column label="操作" width="220"><template #default="{ row }"><el-button link type="primary" :disabled="row.status === 'LOCKED'" @click="edit(row)">{{ row.id ? '编辑' : '录入' }}</el-button><el-button v-if="row.status === 'DRAFT'" link type="success" @click="publish(row)">发布</el-button><el-button v-if="row.id" link @click="showHistory(row)">历史</el-button></template></el-table-column>
      </el-table>
    </section>
    <el-drawer v-model="dialog" :title="selected?.id ? '修改成绩' : '录入成绩'" size="410px">
      <template v-if="selected">
        <div class="student-info"><span>学生信息</span><strong>{{ selected.student_no }}　{{ selected.student_name }}</strong></div>
        <h3>{{ selected.id ? '成绩对比' : '成绩预览' }}</h3>
        <table class="compare">
          <thead><tr><th>项目</th><th v-if="selected.id">原成绩</th><th>新成绩</th></tr></thead>
          <tbody>
            <tr><td>平时成绩</td><td v-if="selected.id">{{ selected.usual_score }}</td><td>{{ form.usual_score }}</td></tr>
            <tr><td>考试成绩</td><td v-if="selected.id">{{ selected.exam_score }}</td><td>{{ form.exam_score }}</td></tr>
            <tr><td>总评成绩</td><td v-if="selected.id">{{ selected.final_score }}</td><td class="new">{{ finalScore }}</td></tr>
          </tbody>
        </table>
        <el-form label-position="top">
          <el-form-item label="平时成绩"><el-input-number v-model="form.usual_score" :min="0" :max="100" /></el-form-item>
          <el-form-item label="考试成绩"><el-input-number v-model="form.exam_score" :min="0" :max="100" /></el-form-item>
          <el-form-item v-if="selected.id" label="修改原因（必填）"><el-input v-model="form.reason" type="textarea" :rows="4" maxlength="500" show-word-limit /></el-form-item>
        </el-form>
        <div v-if="selected.id" class="version-note">当前版本 v{{ selected.version }}；若已被他人更新，保存将被安全拒绝。</div>
      </template>
      <template #footer><el-button @click="dialog = false">取消</el-button><el-button type="primary" @click="save">确认保存</el-button></template>
    </el-drawer>
    <el-dialog v-model="historyDialog" title="成绩修改历史" width="760px">
      <p class="muted">{{ selected?.student_no }} · {{ selected?.student_name }}</p>
      <el-table :data="historyRows" empty-text="暂无修改历史">
        <el-table-column prop="from_version" label="原版本" width="90" />
        <el-table-column prop="to_version" label="新版本" width="90" />
        <el-table-column prop="old_final_score" label="原总评" width="100" />
        <el-table-column prop="new_final_score" label="新总评" width="100" />
        <el-table-column prop="reason" label="修改原因" min-width="180" />
        <el-table-column prop="created_at" label="时间" min-width="170" />
      </el-table>
    </el-dialog>
  </div>
</template>

<style scoped>
.summary { display: grid; grid-template-columns: repeat(5,1fr); margin-bottom: 16px; padding: 20px 0; }
.summary > div { padding: 0 22px; border-right: 1px solid var(--line); }.summary > div:last-child { border: 0; }
.summary span,.summary strong { display:block }.summary span{color:var(--ink-600)}.summary strong{margin-top:8px;font-size:24px}.summary .rule{font-size:14px;color:var(--teal-700)}
.table-tools { display:grid;grid-template-columns:auto auto 1fr auto;gap:10px;padding:14px 16px;border-bottom:1px solid var(--line-soft) }
.student-info { display:flex;flex-direction:column;gap:8px;padding:14px;background:var(--surface);border:1px solid var(--line);border-radius:8px }
.student-info span{color:var(--ink-600)}h3{margin-top:28px}.compare{width:100%;border-collapse:collapse}.compare th,.compare td{padding:12px;border:1px solid var(--line);text-align:center}.compare th{background:var(--surface);color:var(--ink-600)}.compare .new{color:var(--teal-700);font-weight:700}.el-form{margin-top:24px}.version-note{padding:12px;border:1px solid #b8dfe0;background:var(--teal-050);color:var(--teal-700);line-height:1.6}
@media(max-width:900px){.summary{grid-template-columns:1fr 1fr}.table-tools{grid-template-columns:1fr 1fr}.table-tools span{display:none}}
</style>
