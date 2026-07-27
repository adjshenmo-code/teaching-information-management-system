import { defineStore } from 'pinia'
import { api } from '@/api/client'

export type Role = 'SYSTEM_ADMIN' | 'TEACHER' | 'STUDENT'
export interface CurrentUser {
  id: string
  username: string
  role: Role
  must_change_password: boolean
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null as CurrentUser | null,
    ready: false,
  }),
  getters: {
    home: (state) =>
      state.user?.role === 'SYSTEM_ADMIN'
        ? '/admin/dashboard'
        : state.user?.role === 'TEACHER'
          ? '/teacher/dashboard'
          : '/student/dashboard',
  },
  actions: {
    async restore() {
      try {
        const response = await api.get('/auth/me')
        this.user = response.data.data
      } catch {
        this.user = null
      } finally {
        this.ready = true
      }
    },
    async login(username: string, password: string) {
      const response = await api.post('/auth/login', { username, password })
      this.user = response.data.data
    },
    async logout() {
      try {
        await api.post('/auth/logout')
      } finally {
        this.user = null
      }
    },
  },
})

