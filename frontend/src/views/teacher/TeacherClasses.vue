<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api/client'
const router = useRouter()
const rows = ref<any[]>([])
onMounted(async () => { rows.value = (await api.get('/teacher/me/classes')).data.data })
</script>
<template>
  <div class="page">
    <div class="page-heading"><div><h1>我的教学班</h1><p>只能查看本人负责的教学班及其学生。</p></div></div>
    <section class="surface">
      <el-table :data="rows">
        <el-table-column prop="course_code" label="课程编号" /><el-table-column prop="course_name" label="课程名称" />
        <el-table-column prop="class_code" label="教学班" /><el-table-column prop="academic_year" label="学年" /><el-table-column prop="semester" label="学期" />
        <el-table-column label="操作" width="150"><template #default="{ row }"><el-button type="primary" link @click="router.push(`/teacher/classes/${row.id}/grades`)">成绩管理</el-button></template></el-table-column>
      </el-table>
    </section>
  </div>
</template>

