<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const loading = ref(false)
const users = ref<any[]>([])
const total = ref(0)
const keyword = ref('')
const role = ref('')
const dialog = ref(false)
const resetDialog = ref(false)
const resetTarget = ref<any>(null)
const resetPassword = ref('')
const createRole = ref<'TEACHER' | 'STUDENT'>('TEACHER')
const form = reactive({
  username: '', initial_password: '', identifier: '', name: '', department_or_major: '',
  cohort_year: 2026, class_name: '', title: '',
})

async function load() {
  loading.value = true
  try {
    const response = await api.get('/admin/users', { params: { keyword: keyword.value || undefined, role: role.value || undefined, page_size: 100 } })
    users.value = response.data.data
    total.value = response.data.meta.total
  } catch (error) { ElMessage.error(apiMessage(error)) } finally { loading.value = false }
}
function openCreate(nextRole: 'TEACHER' | 'STUDENT') {
  createRole.value = nextRole
  Object.assign(form, { username: '', initial_password: '', identifier: '', name: '', department_or_major: '', cohort_year: 2026, class_name: '', title: '' })
  dialog.value = true
}
async function create() {
  const payload = createRole.value === 'TEACHER'
    ? { username: form.username, initial_password: form.initial_password, employee_no: form.identifier, name: form.name, department: form.department_or_major, title: form.title || null }
    : { username: form.username, initial_password: form.initial_password, student_no: form.identifier, name: form.name, major: form.department_or_major, cohort_year: form.cohort_year, class_name: form.class_name || null }
  try {
    await api.post(`/admin/users/${createRole.value === 'TEACHER' ? 'teachers' : 'students'}`, payload)
    ElMessage.success('账号创建成功')
    dialog.value = false
    await load()
  } catch (error) { ElMessage.error(apiMessage(error)) }
}
async function toggle(row: any) {
  try {
    const status = row.status === 'ACTIVE' ? 'DISABLED' : 'ACTIVE'
    await api.put(`/admin/users/${row.id}/status`, { status })
    ElMessage.success('账号状态已更新')
    await load()
  } catch (error) { ElMessage.error(apiMessage(error)) }
}
function openReset(row: any) {
  resetTarget.value = row
  resetPassword.value = ''
  resetDialog.value = true
}
async function confirmReset() {
  if (!resetTarget.value || resetPassword.value.length < 10) {
    ElMessage.warning('新密码至少 10 位')
    return
  }
  try {
    await api.post(`/admin/users/${resetTarget.value.id}/reset-password`, {
      new_password: resetPassword.value,
    })
    ElMessage.success('密码已重置，用户下次登录必须修改密码')
    resetDialog.value = false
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
      <div><h1>用户管理</h1><p>创建教师与学生账号，维护账号启用状态。</p></div>
      <div class="toolbar"><el-button @click="openCreate('STUDENT')">新建学生</el-button><el-button type="primary" @click="openCreate('TEACHER')">新建教师</el-button></div>
    </div>
    <section class="surface">
      <div class="filters">
        <el-input v-model="keyword" placeholder="用户名、姓名、学号或工号" clearable style="width: 280px" @keyup.enter="load" />
        <el-select v-model="role" placeholder="全部角色" clearable style="width: 150px">
          <el-option label="系统管理员" value="SYSTEM_ADMIN" /><el-option label="教师" value="TEACHER" /><el-option label="学生" value="STUDENT" />
        </el-select>
        <el-button @click="load">查询</el-button>
      </div>
      <el-table v-loading="loading" :data="users">
        <el-table-column prop="username" label="用户名" min-width="140" />
        <el-table-column prop="display_name" label="姓名" min-width="110" />
        <el-table-column prop="identifier" label="学号 / 工号" min-width="150" />
        <el-table-column prop="role" label="角色" min-width="130" />
        <el-table-column label="状态" width="110"><template #default="{ row }"><span class="status" :class="row.status === 'ACTIVE' ? 'status--active' : 'status--disabled'">{{ row.status }}</span></template></el-table-column>
        <el-table-column label="账号属性" min-width="130"><template #default="{ row }">{{ row.is_system_account ? '系统保护账号' : '普通账号' }}</template></el-table-column>
        <el-table-column label="操作" width="190"><template #default="{ row }"><el-button link :disabled="row.is_system_account" :type="row.status === 'ACTIVE' ? 'danger' : 'primary'" @click="toggle(row)">{{ row.status === 'ACTIVE' ? '禁用' : '启用' }}</el-button><el-button link type="primary" :disabled="row.is_system_account" @click="openReset(row)">重置密码</el-button></template></el-table-column>
      </el-table>
      <div class="footer">共 {{ total }} 个账号</div>
    </section>
    <el-dialog v-model="dialog" :title="createRole === 'TEACHER' ? '新建教师账号' : '新建学生账号'" width="560px">
      <el-form label-position="top">
        <div class="form-grid">
          <el-form-item label="用户名"><el-input v-model="form.username" /></el-form-item>
          <el-form-item label="初始密码"><el-input v-model="form.initial_password" type="password" show-password /></el-form-item>
          <el-form-item :label="createRole === 'TEACHER' ? '工号' : '学号'"><el-input v-model="form.identifier" /></el-form-item>
          <el-form-item label="姓名"><el-input v-model="form.name" /></el-form-item>
          <el-form-item :label="createRole === 'TEACHER' ? '院系' : '专业'"><el-input v-model="form.department_or_major" /></el-form-item>
          <el-form-item v-if="createRole === 'TEACHER'" label="职称"><el-input v-model="form.title" /></el-form-item>
          <el-form-item v-else label="入学年份"><el-input-number v-model="form.cohort_year" :min="2000" :max="2100" /></el-form-item>
        </div>
      </el-form>
      <template #footer><el-button @click="dialog = false">取消</el-button><el-button type="primary" @click="create">确认创建</el-button></template>
    </el-dialog>
    <el-dialog v-model="resetDialog" title="重置普通账号密码" width="460px">
      <p class="muted">账号：{{ resetTarget?.username }}。重置后旧会话立即失效，用户下次登录必须修改密码。</p>
      <el-form label-position="top">
        <el-form-item label="新初始密码（至少 10 位）"><el-input v-model="resetPassword" type="password" show-password /></el-form-item>
      </el-form>
      <template #footer><el-button @click="resetDialog = false">取消</el-button><el-button type="primary" @click="confirmReset">确认重置</el-button></template>
    </el-dialog>
  </div>
</template>

<style scoped>
.filters { display: flex; gap: 10px; padding: 14px 16px; border-bottom: 1px solid var(--line-soft); }
.footer { padding: 14px 16px; color: var(--ink-600); }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
@media (max-width: 620px) { .form-grid { grid-template-columns: 1fr; } .filters { flex-wrap: wrap; } }
</style>
