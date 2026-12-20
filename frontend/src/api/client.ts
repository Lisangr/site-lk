import type { OrderData } from '../types/order'

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, {
      headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
      ...init,
    })
  } catch {
    throw new ApiError('Сервер недоступен. Проверьте подключение и повторите попытку.')
  }
  if (!res.ok) {
    let detail = `Ошибка ${res.status}`
    try {
      const body = await res.json()
      if (body?.detail) detail = String(body.detail)
    } catch {
      // ignore
    }
    throw new ApiError(detail, res.status)
  }
  return res.json() as Promise<T>
}

export const api = {
  getCurrentOrder: () => request<OrderData>('/api/orders/current'),

  updateStatus: (id: string | number, status: string, comment?: string) =>
    request<{ ok: boolean; status: string }>(`/api/orders/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status, comment: comment || undefined }),
    }),

  resetDemo: () =>
    request<{ ok: boolean }>('/api/orders/reset', { method: 'POST' }),
}

export function invoicePdfUrl(id: string | number): string {
  return `/api/orders/${id}/invoice.pdf`
}

export function reportUrl(id: string | number): string {
  return `/api/orders/${id}/report`
}
