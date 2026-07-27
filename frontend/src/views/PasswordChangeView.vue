<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import BrandMark from '@/components/BrandMark.vue'
import { api, apiMessage } from '@/api/client'
import { useAuthStore } from '@/stores/auth'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(false)
const form = reactive({ old_password: '', new_password: '', confirm_password: '' })

async function submit() {
  if (form.new_password.length < 10) {
    ElMessage.warning('新密码至少 10 位')
    return
  }
  if (form.new_password !== form.confirm_password) {
    ElMessage.warning('两次输入的新密码不一致')
    return
  }
  loading.value = true
  try {
    await api.post('/auth/change-password', {
      old_password: form.old_password,
      new_password: form.new_password,
    })
    auth.user = null
    ElMessage.success('密码已更新，请使用新密码重新登录')
    await router.replace('/login')
  } catch (error) {
    ElMessage.error(apiMessage(error))
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="password-page">
    <section class="password-card">
      <div class="brand"><BrandMark /><strong>知序教务</strong></div>
      <h1>首次登录，请修改密码</h1>
      <p>完成密码更新后，当前会话会立即失效，需要重新登录。</p>
      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item label="当前初始密码">
          <el-input v-model="form.old_password" type="password" show-password autocomplete="current-password" />
        </el-form-item>
        <el-form-item label="新密码（至少 10 位）">
          <el-input v-model="form.new_password" type="password" show-password autocomplete="new-password" />
        </el-form-item>
        <el-form-item label="确认新密码">
          <el-input v-model="form.confirm_password" type="password" show-password autocomplete="new-password" />
        </el-form-item>
        <el-button type="primary" native-type="submit" :loading="loading">更新密码并退出</el-button>
      </el-form>
    </section>
  </main>
</template>

<style scoped>
.password-page { display: grid; min-height: 100vh; padding: 24px; place-items: center; background: var(--surface); }
.password-card { width: min(460px, 100%); padding: 34px; border: 1px solid var(--line); border-radius: 12px; background: white; box-shadow: var(--shadow); }
.brand { display: flex; align-items: center; gap: 8px; margin-bottom: 34px; font-size: 18px; }
h1 { margin: 0; font-size: 26px; }
p { margin: 10px 0 28px; color: var(--ink-600); line-height: 1.7; }
.el-button { width: 100%; margin-top: 8px; }
</style>
