<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const rows = ref<any[]>([])
const classes = ref<any[]>([])
const students = ref<any[]>([])
const dialog = ref(false)
const editing = ref<any>(null)
const classId = ref('')
const form = reactive({
  student_id: '',
  learning_attitude: '',
  class_performance: '',
  homework_completion: '',
  comment: '',
  reason: '',
})

async function load() {
  const [commentResponse, classResponse] = await Promise.all([
    api.get('/teacher/me/student-comments'),
    api.get('/teacher/me/classes'),
  ])
  rows.value = commentResponse.data.data
  classes.value = classResponse.data.data
}
function classLabel(id: string) {
  const item = classes.value.find((entry) => entry.id === id)
  return item ? `${item.course_name} · ${item.class_code}` : id
}
async function loadStudents() {
  if (!classId.value) return
  students.value = (await api.get(`/teacher/me/classes/${classId.value}/students`)).data.data
}
async function openCreate() {
  editing.value = null
  classId.value = classes.value[0]?.id ?? ''
  Object.assign(form, {
    student_id: '',
    learning_attitude: '',
    class_performance: '',
    homework_completion: '',
    comment: '',
    reason: '',
  })
  await loadStudents()
  dialog.value = true
}
async function openEdit(row: any) {
  editing.value = row
  classId.value = row.teaching_class_id
  Object.assign(form, {
    student_id: row.student_id,
    learning_attitude: row.learning_attitude ?? '',
    class_performance: row.class_performance ?? '',
    homework_completion: row.homework_completion ?? '',
    comment: row.comment,
    reason: '',
  })
  await loadStudents()
  dialog.value = true
}
async function save() {
  try {
    const content = {
      learning_attitude: form.learning_attitude || null,
      class_performance: form.class_performance || null,
      homework_completion: form.homework_completion || null,
      comment: form.comment,
    }
    if (editing.value) {
      await api.patch(
        `/teacher/me/classes/${classId.value}/student-comments/${editing.value.id}`,
        { ...content, reason: form.reason, version: editing.value.version },
      )
    } else {
      await api.post(
        `/teacher/me/classes/${classId.value}/student-comments`,
        { ...content, student_id: form.student_id },
      )
    }
    ElMessage.success(editing.value ? '评语与修改历史已保存' : '评语已创建')
    dialog.value = false
    await load()
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
onMounted(load)
</script>

<template>
  <div class="page">
    <div class="page-heading">
      <div><h1>学生评语</h1><p>只能评价本人教学班中的学生，每次修改都会保留历史。</p></div>
      <el-button type="primary" @click="openCreate">填写评语</el-button>
    </div>
    <section class="surface">
      <el-table :data="rows" empty-text="尚未填写学生评语">
        <el-table-column label="课程与教学班" min-width="210"><template #default="{ row }">{{ classLabel(row.teaching_class_id) }}</template></el-table-column>
        <el-table-column prop="student_no" label="学号" min-width="130" />
        <el-table-column prop="student_name" label="姓名" min-width="100" />
        <el-table-column prop="learning_attitude" label="学习态度" min-width="180" show-overflow-tooltip />
        <el-table-column prop="comment" label="教师评语" min-width="240" show-overflow-tooltip />
        <el-table-column prop="updated_at" label="更新时间" min-width="170" />
        <el-table-column label="操作" width="90"><template #default="{ row }"><el-button link type="primary" @click="openEdit(row)">修改</el-button></template></el-table-column>
      </el-table>
    </section>
    <el-dialog v-model="dialog" :title="editing ? '修改学生评语' : '填写学生评语'" width="680px">
      <el-form label-position="top">
        <div class="form-grid">
          <el-form-item label="教学班">
            <el-select v-model="classId" :disabled="Boolean(editing)" style="width: 100%" @change="loadStudents">
              <el-option v-for="item in classes" :key="item.id" :label="`${item.course_name} · ${item.class_code}`" :value="item.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="学生">
            <el-select v-model="form.student_id" :disabled="Boolean(editing)" filterable style="width: 100%">
              <el-option v-for="item in students" :key="item.id" :label="`${item.student_no} · ${item.name}`" :value="item.id" />
            </el-select>
          </el-form-item>
        </div>
        <el-form-item label="学习态度"><el-input v-model="form.learning_attitude" maxlength="500" /></el-form-item>
        <el-form-item label="课堂表现"><el-input v-model="form.class_performance" maxlength="500" /></el-form-item>
        <el-form-item label="作业完成情况"><el-input v-model="form.homework_completion" maxlength="500" /></el-form-item>
        <el-form-item label="教师评语"><el-input v-model="form.comment" type="textarea" :rows="4" maxlength="2000" show-word-limit /></el-form-item>
        <el-form-item v-if="editing" label="修改原因（必填）"><el-input v-model="form.reason" maxlength="500" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialog = false">取消</el-button><el-button type="primary" @click="save">保存评语</el-button></template>
    </el-dialog>
  </div>
</template>

<style scoped>
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
@media (max-width: 620px) { .form-grid { grid-template-columns: 1fr; } }
</style>
