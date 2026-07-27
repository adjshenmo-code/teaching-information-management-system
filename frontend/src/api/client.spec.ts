import type { AxiosRequestConfig } from 'axios'
import { describe, expect, it } from 'vitest'
import { api, apiMessage } from './client'

describe('API client security behavior', () => {
  it('adds the decoded CSRF token to state-changing requests', async () => {
    document.cookie = 'campus_csrf=test%20token'
    let captured: AxiosRequestConfig | undefined
    await api.post('/test', {}, {
      adapter: async (config) => {
        captured = config
        return { data: {}, status: 200, statusText: 'OK', headers: {}, config }
      },
    })
    expect(captured?.headers?.['X-CSRF-Token']).toBe('test token')
  })

  it('returns safe user-facing error messages', () => {
    expect(apiMessage({ isAxiosError: true, response: { data: { error: { message: '无权执行此操作' } } } }))
      .toBe('无权执行此操作')
    expect(apiMessage(new Error('internal detail'))).toBe('发生未知错误')
  })
})
