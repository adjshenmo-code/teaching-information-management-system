<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'
const rows = ref<any[]>([])
const classes = ref<any[]>([])
const dialog = ref(false)
const editing = ref<any>(null)
const form = reactive({ teaching_class_id: '', rating: 5, teaching_attitude: 5, teaching_content: 5, teaching_method: 5, comment: '' })
async function load() {
  const [evaluations, timetable] = await Promise.all([api.get('/student/me/evaluations'), api.get('/student/me/timetable')])
  rows.value = evaluations.data.data
  classes.value = Array.from(new Map(timetable.data.data.map((item:any) => [item.teaching_class_id, item])).values())
}
async function submit() {
  try {
    if (editing.value) {
      const { teaching_class_id: _classId, ...content } = form
      await api.patch(`/student/me/evaluations/${editing.value.id}`, content)
    } else {
      await api.post('/student/me/evaluations', { ...form, submit: true })
    }
    ElMessage.success(editing.value ? '匿名教学评价已更新' : '匿名教学评价已提交')
    dialog.value = false
    await load()
  } catch (error) { ElMessage.error(apiMessage(error)) }
}
function openCreate() {
  editing.value = null
  Object.assign(form, { teaching_class_id: '', rating: 5, teaching_attitude: 5, teaching_content: 5, teaching_method: 5, comment: '' })
  dialog.value = true
}
function openEdit(row: any) {
  editing.value = row
  Object.assign(form, {
    teaching_class_id: row.teaching_class_id,
    rating: row.rating,
    teaching_attitude: row.teaching_attitude,
    teaching_content: row.teaching_content,
    teaching_method: row.teaching_method,
    comment: row.comment ?? '',
  })
  dialog.value = true
}
onMounted(load)
</script>
<template>
  <div class="page">
    <div class="page-heading"><div><h1>教学评价</h1><p>只能评价本人真实修读的课程；教师查看时默认匿名。</p></div><el-button type="primary" @click="openCreate">填写评价</el-button></div>
    <section class="surface">
      <el-table :data="rows" empty-text="尚未提交教学评价"><el-table-column prop="teaching_class_id" label="教学班" min-width="220" /><el-table-column prop="rating" label="总体评分" /><el-table-column prop="teaching_attitude" label="教学态度" /><el-table-column prop="teaching_content" label="教学内容" /><el-table-column prop="teaching_method" label="教学方法" /><el-table-column label="状态"><template #default="{row}"><span class="status status--submitted">{{ row.status }}</span></template></el-table-column><el-table-column label="操作" width="90"><template #default="{row}"><el-button link type="primary" :disabled="row.status === 'LOCKED'" @click="openEdit(row)">修改</el-button></template></el-table-column></el-table>
    </section>
    <el-dialog v-model="dialog" :title="editing ? '修改教学评价' : '填写教学评价'" width="560px">
      <el-form label-position="top">
        <el-form-item label="课程"><el-select v-model="form.teaching_class_id" :disabled="Boolean(editing)" style="width:100%"><el-option v-for="item in classes" :key="item.teaching_class_id" :label="`${item.course_name} · ${item.class_code}`" :value="item.teaching_class_id" /></el-select></el-form-item>
        <div class="ratings"><el-form-item label="总体评分"><el-rate v-model="form.rating" /></el-form-item><el-form-item label="教学态度"><el-rate v-model="form.teaching_attitude" /></el-form-item><el-form-item label="教学内容"><el-rate v-model="form.teaching_content" /></el-form-item><el-form-item label="教学方法"><el-rate v-model="form.teaching_method" /></el-form-item></div>
        <el-form-item label="评价内容"><el-input v-model="form.comment" type="textarea" :rows="5" maxlength="2000" show-word-limit placeholder="请客观描述课程体验，不要填写个人敏感信息。" /></el-form-item>
      </el-form>
      <template #footer><el-button @click="dialog=false">取消</el-button><el-button type="primary" @click="submit">{{ editing ? '保存修改' : '匿名提交' }}</el-button></template>
    </el-dialog>
  </div>
</template>
<style scoped>.ratings{display:grid;grid-template-columns:1fr 1fr;gap:0 24px}@media(max-width:600px){.ratings{grid-template-columns:1fr}}</style>
