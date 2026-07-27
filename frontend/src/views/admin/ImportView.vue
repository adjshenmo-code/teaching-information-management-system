<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, type UploadFile, type UploadRequestOptions } from 'element-plus'
import { api, apiMessage } from '@/api/client'

const kind = ref<'users' | 'timetable'>('timetable')
const job = ref<any>(null)
const errors = ref<any[]>([])
const loading = ref(false)
async function upload(options: UploadRequestOptions) {
  loading.value = true
  const form = new FormData()
  form.append('file', options.file)
  try {
    const response = await api.post(`/admin/imports/${kind.value}`, form)
    job.value = response.data.data
    if (job.value.errors) {
      const detail = await api.get(`/admin/imports/${job.value.id}/errors`)
      errors.value = detail.data.data
    }
    ElMessage.success(job.value.status === 'READY' ? '校验通过，可以确认导入' : '校验完成，请处理错误')
  } catch (error) { ElMessage.error(apiMessage(error)) } finally { loading.value = false }
}
async function confirm() {
  try {
    await api.post(`/admin/imports/${job.value.id}/confirm`, { version: 1 })
    job.value.status = 'COMPLETED'
    ElMessage.success('正式数据已写入')
  } catch (error) { ElMessage.error(apiMessage(error)) }
}
</script>

<template>
  <div class="page">
    <div class="page-heading"><div><h1>Excel 导入</h1><p>先校验、后确认；任何错误都不会污染正式数据。</p></div></div>
    <section class="import-layout">
      <div class="surface uploader">
        <div class="surface-title">上传并校验</div>
        <el-radio-group v-model="kind"><el-radio-button value="timetable">课表</el-radio-button><el-radio-button value="users">用户</el-radio-button></el-radio-group>
        <el-upload drag :show-file-list="false" accept=".xlsx" :http-request="upload">
          <div class="upload-symbol">XLSX</div>
          <div class="el-upload__text">拖入文件，或<em>点击选择</em></div>
          <template #tip><div class="el-upload__tip">仅支持单个 .xlsx 文件，最大 5 MiB；禁止公式和外部链接。</div></template>
        </el-upload>
      </div>
      <div class="surface result">
        <div class="surface-title">校验结果</div>
        <el-empty v-if="!job" description="上传文件后显示校验结果" />
        <template v-else>
          <dl><dt>任务编号</dt><dd>{{ job.id }}</dd><dt>状态</dt><dd><span class="status" :class="`status--${job.status.toLowerCase()}`">{{ job.status }}</span></dd><dt>错误数</dt><dd>{{ job.errors }}</dd></dl>
          <el-button v-if="job.status === 'READY'" type="primary" :loading="loading" @click="confirm">确认写入正式数据</el-button>
          <div v-if="job.status === 'COMPLETED'" class="success">导入已完成，全部数据已在一个事务中写入。</div>
        </template>
      </div>
    </section>
    <section v-if="errors.length" class="surface error-table">
      <div class="surface-title">错误报告</div>
      <el-table :data="errors"><el-table-column prop="row_number" label="行号" width="90" /><el-table-column prop="field_name" label="字段" width="160" /><el-table-column prop="error_code" label="错误代码" width="180" /><el-table-column prop="message" label="原因" /></el-table>
    </section>
  </div>
</template>

<style scoped>
.import-layout { display: grid; grid-template-columns: 1.2fr .8fr; gap: 16px; }
.uploader, .result { padding-bottom: 20px; }
.el-radio-group { margin: 18px 20px; }
.el-upload { display: block; margin: 0 20px; }
.upload-symbol { display: grid; width: 56px; height: 56px; margin: 8px auto 16px; place-items: center; border: 2px solid var(--teal-600); color: var(--teal-700); font-size: 11px; font-weight: 800; }
dl { display: grid; grid-template-columns: 100px 1fr; gap: 16px; padding: 10px 20px; }
dt { color: var(--ink-600); } dd { margin: 0; word-break: break-all; }
.result > .el-button, .success { margin: 0 20px; }
.success { padding: 14px; border: 1px solid #b8dfbf; background: var(--green-100); color: #2f7a3c; }
.error-table { margin-top: 16px; }
@media (max-width: 850px) { .import-layout { grid-template-columns: 1fr; } }
</style>

