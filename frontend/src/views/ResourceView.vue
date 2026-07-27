<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const route = useRoute()
const loading = ref(false)
const rows = ref<Record<string, any>[]>([])
const keyword = ref('')
const page = ref(1)
const total = ref(0)
const columns = computed(() => route.meta.columns ?? [])
const createDialog = ref(false)
const enrollmentDialog = ref(false)
const selectedClass = ref<Record<string, any> | null>(null)
const courses = ref<any[]>([])
const teachers = ref<any[]>([])
const students = ref<any[]>([])
const selectedStudentIds = ref<string[]>([])
const courseForm = reactive({ course_code: '', name: '', credit: 3, total_hours: 48, department: '计算机学院' })
const classForm = reactive({ class_code: '', course_id: '', teacher_id: '', academic_year: '2025-2026', semester: 'SPRING', capacity: 45 })
const resourceType = computed(() =>
  route.path === '/admin/courses' ? 'course'
    : route.path === '/admin/teaching-classes' ? 'class'
      : null,
)

function display(value: unknown) {
  if (typeof value === 'string' && /^\d{4}-\d{2}-\d{2}T/.test(value)) {
    return value.replace('T', ' ').slice(0, 19)
  }
  return value ?? '—'
}
async function load() {
  if (!route.meta.endpoint) return
  loading.value = true
  try {
    const response = await api.get(route.meta.endpoint, { params: { page: page.value, page_size: 20, keyword: keyword.value || undefined } })
    const data = response.data.data
    rows.value = Array.isArray(data) ? data : [data]
    total.value = response.data.meta?.total ?? rows.value.length
  } catch (error) {
    ElMessage.error(apiMessage(error))
  } finally {
    loading.value = false
  }
}
async function loadLookups(includeStudents = false) {
  const requests = [
    api.get('/admin/courses', { params: { page_size: 100 } }),
    api.get('/admin/users', { params: { role: 'TEACHER', page_size: 100 } }),
  ]
  if (includeStudents) {
    requests.push(api.get('/admin/users', { params: { role: 'STUDENT', page_size: 100 } }))
  }
  const [courseResponse, teacherResponse, studentResponse] = await Promise.all(requests)
  courses.value = courseResponse.data.data
  teachers.value = teacherResponse.data.data
  if (studentResponse) students.value = studentResponse.data.data
}
async function openCreate() {
  if (resourceType.value === 'class') await loadLookups()
  createDialog.value = true
}
async function createResource() {
  try {
    if (resourceType.value === 'course') {
      await api.post('/admin/courses', courseForm)
    } else {
      await api.post('/admin/teaching-classes', classForm)
    }
    ElMessage.success('数据已创建')
    createDialog.value = false
    await load()
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
async function openEnrollment(row: Record<string, any>) {
  selectedClass.value = row
  selectedStudentIds.value = []
  await loadLookups(true)
  enrollmentDialog.value = true
}
async function assignStudents() {
  if (!selectedClass.value || selectedStudentIds.value.length === 0) return
  try {
    await api.post(`/admin/teaching-classes/${selectedClass.value.id}/students`, {
      student_ids: selectedStudentIds.value,
    })
    ElMessage.success('学生已分配到教学班')
    enrollmentDialog.value = false
  } catch (error) {
    ElMessage.error(apiMessage(error))
  }
}
onMounted(load)
watch(() => route.fullPath, () => { page.value = 1; load() })
</script>

<template>
  <div class="page">
    <div class="page-heading">
      <div><h1>{{ route.meta.title }}</h1><p>{{ route.meta.description ?? '查看和管理当前范围内的数据' }}</p></div>
      <div class="toolbar">
        <el-button @click="load">刷新数据</el-button>
        <el-button v-if="resourceType" type="primary" @click="openCreate">
          {{ resourceType === 'course' ? '新建课程' : '新建教学班' }}
        </el-button>
      </div>
    </div>
    <section class="surface">
      <div class="resource-toolbar">
        <el-input v-model="keyword" placeholder="输入关键词查询" clearable style="width: 260px" @keyup.enter="load" />
        <el-button @click="load">查询</el-button>
      </div>
      <el-table v-loading="loading" :data="rows" empty-text="暂无数据">
        <el-table-column v-for="[prop, label] in columns" :key="prop" :prop="prop" :label="label" min-width="120">
          <template #default="{ row }">
            <span v-if="prop === 'status'" class="status" :class="`status--${String(row[prop]).toLowerCase()}`">{{ display(row[prop]) }}</span>
            <span v-else>{{ display(row[prop]) }}</span>
          </template>
        </el-table-column>
        <el-table-column v-if="resourceType === 'class'" label="操作" width="130">
          <template #default="{ row }">
            <el-button link type="primary" @click="openEnrollment(row)">分配学生</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div class="pager"><span class="muted">共 {{ total }} 条</span><el-pagination v-model:current-page="page" :total="total" :page-size="20" layout="prev, pager, next" @current-change="load" /></div>
    </section>
    <el-dialog v-model="createDialog" :title="resourceType === 'course' ? '新建课程' : '新建教学班'" width="600px">
      <el-form v-if="resourceType === 'course'" label-position="top">
        <div class="form-grid">
          <el-form-item label="课程编号"><el-input v-model="courseForm.course_code" /></el-form-item>
          <el-form-item label="课程名称"><el-input v-model="courseForm.name" /></el-form-item>
          <el-form-item label="学分"><el-input-number v-model="courseForm.credit" :min="0.5" :max="20" :step="0.5" /></el-form-item>
          <el-form-item label="总学时"><el-input-number v-model="courseForm.total_hours" :min="1" :max="500" /></el-form-item>
          <el-form-item label="开课单位"><el-input v-model="courseForm.department" /></el-form-item>
        </div>
      </el-form>
      <el-form v-else label-position="top">
        <div class="form-grid">
          <el-form-item label="教学班编号"><el-input v-model="classForm.class_code" /></el-form-item>
          <el-form-item label="课程">
            <el-select v-model="classForm.course_id" style="width: 100%">
              <el-option v-for="item in courses" :key="item.id" :label="`${item.course_code} · ${item.name}`" :value="item.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="任课教师">
            <el-select v-model="classForm.teacher_id" style="width: 100%">
              <el-option v-for="item in teachers" :key="item.id" :label="`${item.identifier} · ${item.display_name}`" :value="item.profile_id" />
            </el-select>
          </el-form-item>
          <el-form-item label="学年"><el-input v-model="classForm.academic_year" /></el-form-item>
          <el-form-item label="学期">
            <el-select v-model="classForm.semester" style="width: 100%">
              <el-option label="春季学期" value="SPRING" /><el-option label="秋季学期" value="AUTUMN" />
            </el-select>
          </el-form-item>
          <el-form-item label="容量"><el-input-number v-model="classForm.capacity" :min="1" :max="500" /></el-form-item>
        </div>
      </el-form>
      <template #footer><el-button @click="createDialog = false">取消</el-button><el-button type="primary" @click="createResource">确认创建</el-button></template>
    </el-dialog>
    <el-dialog v-model="enrollmentDialog" title="分配学生" width="620px">
      <p class="muted">{{ selectedClass?.class_code }} · 可一次选择多名学生</p>
      <el-select v-model="selectedStudentIds" multiple filterable collapse-tags style="width: 100%" placeholder="按姓名或学号选择">
        <el-option v-for="item in students" :key="item.id" :label="`${item.identifier} · ${item.display_name}`" :value="item.profile_id" />
      </el-select>
      <template #footer><el-button @click="enrollmentDialog = false">取消</el-button><el-button type="primary" :disabled="selectedStudentIds.length === 0" @click="assignStudents">确认分配</el-button></template>
    </el-dialog>
  </div>
</template>

<style scoped>
.resource-toolbar { display: flex; gap: 10px; padding: 14px 16px; border-bottom: 1px solid var(--line-soft); }
.pager { display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
@media (max-width: 620px) { .form-grid { grid-template-columns: 1fr; } }
</style>
